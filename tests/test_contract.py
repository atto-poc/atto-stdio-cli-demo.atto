"""HOST_ONLY: SQL + deterministic admission model, not Atto guest execution."""
import itertools
import json
import sqlite3
import sys
import unittest
import uuid
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "fixtures"
A = "550e8400-e29b-41d4-a716-446655440000"
B = "660e8400-e29b-41d4-a716-446655440000"

def canonical(value):
    if not isinstance(value, str) or len(value) != 36:
        raise ValueError("invalid UUID")
    result = str(uuid.UUID(value))
    if result != value.lower():
        raise ValueError("invalid UUID")
    return result

def parse(line, fields):
    if len(line.encode("utf-8")) > 65536:
        raise ValueError("oversize")
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("duplicate key")
            result[k] = v
        return result
    row = json.loads(line, object_pairs_hook=unique)
    if not isinstance(row, dict) or set(row) != set(fields):
        raise ValueError("wrong fields")
    if any(not isinstance(v, str) for v in row.values()):
        raise ValueError("wrong type")
    # JSON escape sequences may decode to lone surrogates even from valid UTF-8.
    for value in row.values():
        value.encode("utf-8", errors="strict")
    row["uuid"] = canonical(row["uuid"])
    return row

def lookup(db, ident):
    # Check SQLite storage class and byte length before transferring large fields.
    row = db.execute("""SELECT uuid,
        CASE WHEN typeof(name) = 'text' AND length(CAST(name AS BLOB)) <= 65536 THEN name END,
        CASE WHEN typeof(email) = 'text' AND length(CAST(email AS BLOB)) <= 65536 THEN email END
        FROM users WHERE uuid = ?1""", (ident,)).fetchone()
    if row is None:
        return None
    if any(not isinstance(value, str) for value in row) or canonical(row[0]) != ident:
        raise ValueError("invalid or oversized database field")
    return dict(zip(("uuid","name","email"), row))

def snapshot(cache, ident):
    return [dict(row) for row in cache if row["uuid"] == ident]

def run(db, logs, events, window=100, matched_only=False, level="error"):
    if not 1 <= window <= 10000:
        raise ValueError("window")
    cache = deque(maxlen=window)
    for line in logs:
        cache.append(parse(line, ("uuid","timestamp","message")))
    for line in events:
        event = parse(line, ("uuid","level","message"))
        if event["level"] != level:
            continue
        recent = snapshot(cache, event["uuid"])
        user = lookup(db, event["uuid"])
        if not matched_only or user is not None or recent:
            yield dict(event=event, user=user, recent_logs=recent)

class Contract(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript((FIX / "schema.sql").read_text())
        self.addCleanup(self.db.close)

    def fixture(self, name):
        return (FIX / name).read_text().splitlines()

    def test_select_source_uses_suspending_form(self):
        # Source-only guard; does not prove compiler suspension lowering.
        source = (ROOT / "src" / "select.atto").read_text()
        self.assertRegex(source, r"await select<Result<Option<Option<String>>, String>> fair over")
        self.assertEqual(source.count("when readch "), 2)
        self.assertNotIn("SelectPlan.from_list", source)
        self.assertNotRegex(source, r"(?m)^\s*do\s+select\b")

    def test_diagnostics_use_buffered_stdio_target(self):
        # Source guard only; real guest execution must verify exit drain.
        for variant in ("functional", "actors", "tasks", "rx", "select", "select-plan", "flow", "actor_pipeline", "batched"):
            with self.subTest(variant=variant):
                source = (ROOT / "src" / (variant + ".atto")).read_text()
                if variant in ("select", "select-plan"):
                    self.assertIn("if action.is_err() do", source)
                    self.assertIn('stdio.err.write_line("enrichment failed");', source)
                    self.assertRegex(source, r"set outcome <- 2;\s*break;")
                elif variant in ("actors", "tasks"):
                    self.assertIn("if encoded.is_err() do", source)
                    self.assertIn('stdio.err.write_line("actor enrichment failed");', source)
                    self.assertRegex(source, r"set outcome <- 2;\s*break;")
                else:
                    self.assertIn("trap! await run(logs, db, level, matched_only)", source)
                    self.assertIn("val result = await run_scoped(logs, db, level, matched_only, take! follower_done);", source)
                    self.assertIn('stdio.err.write_line("enrichment pipeline failed");', source)
                self.assertNotRegex(source, r"await\s+stdio\.err\.write_line")
        source = (ROOT / "src" / "functional.atto").read_text()
        self.assertIn("await stream.write_lines(output, stdio.out);", source)


    def test_buffered_stdout_and_explicit_pipeline_completion(self):
        # Source-only guard, not a compiler or reactor test.
        common = (ROOT / "src" / "common.atto").read_text()
        self.assertRegex(common, r"(?m)^\s*pub fnc encode\(")
        self.assertNotIn("stdio.out", common)
        for variant in ("select", "select-plan", "actors", "tasks"):
            with self.subTest(variant=variant):
                source = (ROOT / "src" / (variant + ".atto")).read_text()
                self.assertEqual(source.count("stdio.out.write_line(output.unwrap());"), 1)
                self.assertIn("if output.is_some() do", source)
                self.assertNotRegex(source, r"await\s+stdio\.out\.write_line")
        for variant in ("flow", "batched"):
            with self.subTest(variant=variant):
                source = (ROOT / "src" / (variant + ".atto")).read_text()
                self.assertEqual(source.count("stdio.out.write_line("), 1)
                self.assertNotRegex(source, r"await\s+stdio\.out\.write_line")
        for variant, barrier in (
            ("functional", "await stream.write_lines("),
            ("rx", "await output.write_to("),
            ("actor_pipeline", "await graph.get_done();"),
        ):
            with self.subTest(variant=variant):
                self.assertIn(barrier, (ROOT / "src" / (variant + ".atto")).read_text())
        tasks = (ROOT / "src" / "tasks.atto").read_text()
        self.assertIn("await user_task;", tasks)
        self.assertIn("await log_task;", tasks)

    def test_canonical_entrypoint_return_annotations(self):
        for variant in ("select", "select-plan", "actors", "tasks", "rx", "functional", "flow", "actor_pipeline", "batched"):
            with self.subTest(variant=variant):
                source = (ROOT / "src" / (variant + ".atto")).read_text()
                self.assertRegex(source, r"(?m)^pub susp(?:ends)? fnc main\(\)(?::| ->) int \{")

    def test_select_plan_source_contract(self):
        source = (ROOT / "src" / "select-plan.atto").read_text()
        self.assertEqual(source.count("SelectPlan.from_list("), 1)
        self.assertEqual(source.count("SelectCase.read("), 2)
        self.assertLess(source.index("tail.release_initial();"), source.index("SelectPlan.from_list("))
        self.assertLess(source.index("SelectCase.read(tail)"), source.index("SelectCase.read(stdio.in)"))
        self.assertLess(source.index("SelectPlan.from_list("), source.index("loop {"))
        self.assertEqual(source.count("await select fair from plan"), 1)
        self.assertNotRegex(source, r"(?m)^\s*(?:do|try|nb)\s+select\b")
        self.assertIn("hosted.on_selected(selected.index", source)
        self.assertIn("take! selected.value", source)
        self.assertIn("if action.is_err() do", source)
        self.assertRegex(source, r"if next\.is_none\(\) do\s+break;\s+fi")
        self.assertLess(source.index("plan.close();"), source.index("tail.close();"))
        hosted = (ROOT / "src" / "hosted.atto").read_text()
        self.assertIn("if index == 0 do return on_log(", hosted)
        self.assertIn("if index == 1 do return on_input(", hosted)
        self.assertIn('return Err("invalid select plan ordinal");', hosted)
        self.assertIn('return Err("log stream ended before stdin EOF");', hosted)

    def test_entrypoints_use_trap_and_no_finally(self):
        for variant in ("select", "select-plan", "actors", "tasks", "rx", "functional", "flow", "actor_pipeline", "batched"):
            with self.subTest(variant=variant):
                source = (ROOT / "src" / (variant + ".atto")).read_text()
                self.assertNotRegex(source, r"(?m)^\s*try\s*\{|\}\s*(?:catch|finally)\b")
                if variant in ("select", "select-plan"):
                    self.assertIn("if action.is_err() do", source)
                    self.assertIn("set outcome <- 2;", source)
                    self.assertIn("val tail_closed = tail.close();", source)
                    self.assertIn("val db_closed = db.close();", source)
                    self.assertIn("return outcome;", source)
                elif variant in ("actors", "tasks"):
                    self.assertIn("if encoded.is_err() do", source)
                    self.assertIn("writech stop_signal, true;", source)
                    self.assertIn("await follower_done;", source)
                    self.assertIn("await services.stop_services(cache, db);", source)
                    self.assertIn("return outcome;", source)
                else:
                    self.assertEqual(source.count("trap! await "), 1)
                    self.assertIn("if result.is_err() do return 2; fi", source)
                    self.assertIn("val result = await run_scoped(logs, db, level, matched_only, take! follower_done);", source)
                    self.assertIn("when await follower_done", source)
                    self.assertIn("work.cancel_task();", source)
                    self.assertIn("Some(take! follower_done)", source)
                    self.assertNotIn("trap! await work_done", source)
                    self.assertIn("await services.stop_services(logs, db);", source)

    def test_golden(self):
        expected = [json.loads(x) for x in self.fixture("expected.jsonl")]
        self.assertEqual(list(run(self.db, self.fixture("application.log"),
                                  self.fixture("events.jsonl"))), expected)

    def test_matched_only(self):
        rows = list(run(self.db, self.fixture("application.log"),
                        self.fixture("events.jsonl"), matched_only=True))
        self.assertEqual(len(rows), 2)

    def test_database_only(self):
        rows = list(run(self.db, [], self.fixture("events.jsonl")))
        self.assertEqual(rows[0]["user"]["name"], "Alice")
        self.assertEqual(rows[0]["recent_logs"], [])

    def test_filter_before_database(self):
        self.db.execute("DROP TABLE users")
        line = json.dumps(dict(uuid=A, level="info", message="skip"))
        self.assertEqual(list(run(self.db, [], [line])), [])
        with self.assertRaises(sqlite3.OperationalError):
            list(run(self.db, [], self.fixture("events.jsonl")))

    def test_parameter_binding(self):
        self.assertIsNone(lookup(self.db, "' OR 1=1 --"))
        self.assertEqual(lookup(self.db, A)["name"], "Alice")

    def test_index(self):
        plan = self.db.execute("EXPLAIN QUERY PLAN SELECT * FROM users WHERE uuid=?1",(A,)).fetchall()
        self.assertIn("PRIMARY KEY", str(plan))

    def test_window_100(self):
        logs = [json.dumps(dict(uuid=A, timestamp=str(i), message="x")) for i in range(101)]
        rows = list(run(self.db, logs, self.fixture("events.jsonl")))
        self.assertEqual(len(rows[0]["recent_logs"]), 100)
        self.assertEqual(rows[0]["recent_logs"][0]["timestamp"], "1")

    def test_snapshot_stable(self):
        cache = deque([dict(uuid=A, message="old")], maxlen=1)
        old = snapshot(cache,A)
        cache.append(dict(uuid=B, message="new"))
        self.assertEqual(old, [dict(uuid=A, message="old")])

    def test_strict_input(self):
        for line in ["{", '{"uuid":"bad","level":"error","message":"x"}',
                     '{"uuid":1,"level":"error","message":"x"}',
                     '{"uuid":"'+A+'","uuid":"'+A+'","level":"error","message":"x"}',
                     json.dumps(dict(uuid=A,level="error",message="x"*65536))]:
            with self.subTest(line=line[:80]), self.assertRaises(ValueError):
                list(run(self.db, [], [line]))
        self.assertEqual(canonical(A.upper()),A)

    def test_unicode_scalar_validation(self):
        for message in ("\ud800", "\udfff"):
            line = json.dumps(dict(uuid=A, level="error", message=message))
            with self.subTest(message=repr(message)), self.assertRaises(ValueError):
                list(run(self.db, [], [line]))
            log = json.dumps(dict(uuid=A, timestamp="now", message=message))
            with self.assertRaises(ValueError):
                list(run(self.db, [log], []))
        line = json.dumps(dict(uuid=A, level="error", message="😀"))
        self.assertEqual(list(run(self.db, [], [line]))[0]["event"]["message"], "😀")

    def test_database_byte_limit(self):
        for field in ("name", "email"):
            for value in ("é" * 32768, "x" * 65536):
                self.db.execute(f"UPDATE users SET {field} = ? WHERE uuid = ?", (value, A))
                self.assertEqual(lookup(self.db, A)[field], value)
            for value in ("é" * 32769, "x" * 65537, "x\0" + "x" * 65535, b"not text"):
                self.db.execute(f"UPDATE users SET {field} = ? WHERE uuid = ?", (value, A))
                with self.subTest(field=field, length=len(value)), self.assertRaises(ValueError):
                    lookup(self.db, A)
            self.db.execute(f"UPDATE users SET {field} = 'reset' WHERE uuid = ?", (A,))

    def test_level_override(self):
        rows = list(run(self.db, [], self.fixture("events.jsonl"), level="info"))
        self.assertEqual([row["event"]["level"] for row in rows], ["info"])

    def test_probe_all_fixtures_with_host_reference(self):
        # A synthetic child proves the probe wiring, not an Atto implementation.
        from guest_probe import probe
        code = """import argparse, json, sqlite3, sys
from pathlib import Path
sys.path.insert(0, sys.argv.pop(1))
from test_contract import run
p = argparse.ArgumentParser()
p.add_argument('--db'); p.add_argument('--tail'); p.add_argument('--window', type=int)
p.add_argument('--level'); p.add_argument('--matched-only', action='store_true')
a = p.parse_args()
try:
    with sqlite3.connect(Path(a.db).as_uri() + '?mode=ro', uri=True) as db:
        with open(a.tail, encoding='utf-8') as logs:
            for row in run(db, logs, sys.stdin, a.window, a.matched_only, a.level):
                print(json.dumps(row), flush=True)
except Exception as exc:
    print(str(exc), file=sys.stderr)
    sys.exit(1)
"""
        self.assertEqual(probe([sys.executable, "-c", code, str(ROOT / "tests")]), 5)

    def test_invalid_window(self):
        for n in (0, -1, 10001):
            with self.assertRaises(ValueError):
                list(run(self.db, [], [], window=n))

    def test_exhaustive_window_model(self):
        count = 0
        for cap in (1,2,3):
            for length in range(7):
                for trace in itertools.product(range(4), repeat=length):
                    history = []
                    cache = deque(maxlen=cap)
                    for seq, op in enumerate(trace):
                        if op < 2:
                            row = dict(uuid=(A,B)[op], message=str(seq))
                            history.append(row)
                            cache.append(row)
                        else:
                            ident = (A,B)[op-2]
                            self.assertEqual(snapshot(cache,ident),
                                [r for r in history[-cap:] if r["uuid"] == ident])
                        self.assertEqual(list(cache), history[-cap:])
                        self.assertLessEqual(len(cache), cap)
                    count += 1
        self.assertEqual(count, 16383)

if __name__ == "__main__":
    unittest.main()
