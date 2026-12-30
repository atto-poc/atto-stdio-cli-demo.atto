"""Source-contract guards, not proof of Atto compilation."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ServiceActorSource(unittest.TestCase):
    def test_explicit_service_and_stage_supervisors(self):
        for name in ("actors", "tasks", "rx", "functional", "flow", "batched", "actor_pipeline"):
            source = (ROOT / f"src/{name}.atto").read_text()
            spawns = [line for line in source.splitlines() if re.search(r"\bspawn\s", line)]
            self.assertEqual(len(spawns), 6 if name == "actor_pipeline" else 2, name)
            for line in spawns:
                if "spawn services." in line:
                    self.assertTrue(line.endswith(" under workers;"), line)
                else:
                    self.assertIn("with { supervisor = workers; resources { mailbox_capacity = 1; } }", line)

    def test_single_receive_and_sealed_state_per_actor(self):
        source = (ROOT / "src/services.atto").read_text()
        actors = re.findall(r"(?ms)^  define pub serial actor (\w+) receives (.*?) sends .*? as\n(.*?)^  end$", source)
        self.assertEqual([(name, msg) for name, msg, _ in actors],
                         [("LogCache", "AppendLog | FindLogs | FindGrouped"), ("SQLiteService", "FindUser | FindUsers")])
        for name, msg, body in actors:
            self.assertEqual(len(re.findall(r"(?m)^    state \{", body)), 1, name)
            self.assertEqual(len(re.findall(r"(?m)^    (?:susp )?receive\(ActorMail<" + re.escape(msg) + r"> mail\)", body)), 1, name)
            self.assertNotRegex(body, r"(?m)^    (?:pub|external)\s")
            self.assertNotRegex(body, r"(?m)^    (?:val|let) ")
            self.assertNotRegex(body, r"handle_state\([^\n]*\bawait\b")

    def test_all_existing_adapter_operations_have_message_arms(self):
        source = (ROOT / "src/services.atto").read_text()
        self.assertEqual(source.count("do match mail.value over"), 2)
        for variant in ("AppendLog", "FindLogs", "FindGrouped", "FindUser", "FindUsers"):
            self.assertEqual(len(re.findall(r"\bon is " + variant + r" as val request ->", source)), 1)
        self.assertGreaterEqual(source.count("mail.respond_with("), 5)
        self.assertNotIn("ReplyPort", source)
        self.assertEqual(source.count("implements UnaryRequest<"), 5)
        self.assertIn("request.ids.size > 32", source)
        batch = (ROOT / "src/batch_data.atto").read_text()
        self.assertIn("ids.size > 32", batch)
        self.assertIn("FROM users WHERE uuid IN (", batch)
        self.assertIn("statement.bind_text(index + 1, ids.get(index))", batch)

    def test_native_service_protocol_and_scope_targets(self):
        source = (ROOT / "src/services.atto").read_text()
        self.assertIn("define pub serial actor LogCache receives AppendLog | FindLogs", source)
        self.assertIn("define pub serial actor SQLiteService receives FindUser", source)
        self.assertEqual(source.count("implements UnaryRequest<"), 5)
        self.assertIn("await cache.request(new AppendLog(line))", source)
        self.assertIn("await cache.request(new FindLogs(id))", source)
        self.assertIn("await db.request(new FindUser(id))", source)
        self.assertIn("await cache.request(new FindGrouped(take! ids))", source)
        self.assertIn("await db.request(new FindUsers(take! ids))", source)
        self.assertIn("batch_data.group_logs(borrow! s.recent, borrow! request.ids)", source)
        self.assertIn("batch_data.find_users(borrow! connection, borrow! request.ids)", source)
        self.assertIn("val current = take! s.connection;", source)
        self.assertIn("set s.connection <- None;", source)
        self.assertIn("hosted.find_user(borrow! connection, request.id)", source)
        self.assertIn("tail.release_initial();", source)
        self.assertLess(source.index("tail.release_initial();"), source.index("writech seeded, Ok(true);"))
        self.assertIn("when readch stop_signal", source)
        self.assertIn("stop! cache;", source)
        self.assertIn("await cache.get_done();", source)
        self.assertIn("stop! db;", source)
        self.assertIn("await db.get_done();", source)
        for variant in ("actors", "tasks"):
            main = (ROOT / "src" / (variant + ".atto")).read_text()
            self.assertIn("val seed_result = readch seeded;", main)
            self.assertIn("when await follower_done", main)
            self.assertIn("writech stop_signal, true;", main)
            self.assertIn("await follower_done;", main)
        tasks = (ROOT / "src/tasks.atto").read_text()
        self.assertLess(tasks.index("val user_task = task<"), tasks.index("val log_task = task<"))
        self.assertLess(tasks.index("val log_task = task<"), tasks.index("await user_task;"))
        self.assertIn("log_task.cancel_task();", tasks)
        self.assertNotIn("trap! await log_task;", tasks)
        self.assertIn('return Err("database lookup failed");', tasks)

    def test_pipeline_uses_only_receive_and_guarded_state(self):
        source = (ROOT / "src/actor_pipeline.atto").read_text()
        actors = re.findall(r"(?ms)^define serial actor (\w+) receives [^\n]+ as\n(.*?)^end$", source)
        self.assertEqual([name for name, _ in actors],
                         ["JsonDecoder", "EventFilter", "UUIDEnricher", "JsonEncoder"])
        for name, body in actors:
            self.assertEqual(body.count("receive("), 1, name)
            self.assertEqual(body.count("  state {"),
                             int(name in ("EventFilter", "UUIDEnricher")), name)
            self.assertNotRegex(body, r"(?m)^  (?:pub|external)\s")
            self.assertNotRegex(body, r"self\.(?:level|logs|db|matched_only)\b")
            self.assertNotRegex(body, r"handle_state\([^\n]*\bawait\b")
        self.assertEqual(source.count("using state.write"), 2)
        self.assertEqual(source.count("using state.read"), 2)

if __name__ == "__main__":
    unittest.main()
