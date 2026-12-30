"""Source-contract guards, not proof of Atto compilation."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ServiceActorSource(unittest.TestCase):
    def test_single_receive_and_sealed_state_per_actor(self):
        source = (ROOT / "src/services.atto").read_text()
        actors = re.findall(r"(?ms)^define serial actor (\w+) receives ([^\n]+) as\n(.*?)^end$", source)
        self.assertEqual([(name, msg) for name, msg, _ in actors],
                         [("LogTailActor", "Append | FindAll | FindGrouped"), ("SQLiteActor", "FindUser | FindUsers")])
        for name, msg, body in actors:
            self.assertEqual(len(re.findall(r"(?m)^  state \{", body)), 1, name)
            self.assertEqual(len(re.findall(r"(?m)^  (?:susp )?receive\(ActorMail<" + re.escape(msg) + r"> mail\)", body)), 1, name)
            self.assertNotRegex(body, r"(?m)^  (?:pub|external)\s")
            for line in body.splitlines():
                if re.match(r"^  .*\bmtd\b", line) and "mtd receive(" not in line:
                    self.assertTrue(line.startswith("  private "), line)
            self.assertNotRegex(body, r"(?m)^  (?:val|let) ")
            self.assertNotRegex(body, r"handle_state\([^\n]*\bawait\b")

    def test_all_existing_adapter_operations_have_message_arms(self):
        source = (ROOT / "src/services.atto").read_text()
        for variant in ("Append", "FindAll", "FindGrouped", "FindUser", "FindUsers"):
            self.assertEqual(len(re.findall(r"\bis " + variant + r" as request ->", source)), 1)
        self.assertEqual(source.count("mail.respond_with("), 5)
        self.assertNotIn("ReplyPort", source)
        self.assertEqual(source.count("implements actors.UnaryRequest<"), 5)
        self.assertEqual(source.count(".clone_ref()"), 2)
        self.assertIn("max_keys = 32", source)

    def test_native_service_protocol_and_scope_targets(self):
        source = (ROOT / "src/services-native.atto").read_text()
        self.assertIn("define pub serial actor LogCache receives AppendLog | FindLogs", source)
        self.assertIn("define pub serial actor SQLiteService receives FindUser", source)
        self.assertEqual(source.count("implements UnaryRequest<"), 3)
        self.assertIn("await cache.request(new AppendLog(line))", source)
        self.assertIn("await cache.request(new FindLogs(id))", source)
        self.assertIn("await db.request(new FindUser(id))", source)
        self.assertIn("val current = take! s.connection;", source)
        self.assertIn("set s.connection <- None;", source)
        self.assertIn("hosted.find_user(borrow! mut connection, mail.value.id)", source)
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
        self.assertIn("trap! await log_task;", tasks)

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
