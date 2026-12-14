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
            self.assertEqual(len(re.findall(r"(?m)^  (?:susp )?mtd receive\(ActorMail<" + re.escape(msg) + r"> mail\)", body)), 1, name)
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

    def test_pipeline_uses_only_receive_and_guarded_state(self):
        source = (ROOT / "src/actor_pipeline.atto").read_text()
        actors = re.findall(r"(?ms)^define serial actor (\w+) receives [^\n]+ as\n(.*?)^end$", source)
        self.assertEqual([name for name, _ in actors],
                         ["JsonDecoder", "EventFilter", "UUIDEnricher", "JsonEncoder"])
        for name, body in actors:
            self.assertEqual(body.count("mtd receive("), 1, name)
            self.assertEqual(body.count("  state {"),
                             int(name in ("EventFilter", "UUIDEnricher")), name)
            self.assertNotRegex(body, r"(?m)^  (?:pub|external)\s")
            self.assertNotRegex(body, r"self\.(?:level|logs|db|matched_only)\b")
            self.assertNotRegex(body, r"handle_state\([^\n]*\bawait\b")
        self.assertEqual(source.count("using state.write"), 2)
        self.assertEqual(source.count("using state.read"), 2)

if __name__ == "__main__":
    unittest.main()
