"""HOST_ONLY: SQL + deterministic admission model, not Atto guest execution."""
import itertools
import json
import sqlite3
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
    row["uuid"] = canonical(row["uuid"])
    return row

def lookup(db, ident):
    row = db.execute("SELECT uuid, name, email FROM users WHERE uuid = ?1", (ident,)).fetchone()
    return dict(zip(("uuid","name","email"), row)) if row else None

def snapshot(cache, ident):
    return [dict(row) for row in cache if row["uuid"] == ident]

def run(db, logs, events, window=100, matched_only=False):
    if not 1 <= window <= 10000:
        raise ValueError("window")
    cache = deque(maxlen=window)
    for line in logs:
        cache.append(parse(line, ("uuid","timestamp","message")))
    for line in events:
        event = parse(line, ("uuid","level","message"))
        if event["level"] != "error":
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
        self.assertRegex(source, r"(?m)^\s*select\s*\{")
        self.assertNotRegex(source, r"(?m)^\s*do\s+select\b")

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
