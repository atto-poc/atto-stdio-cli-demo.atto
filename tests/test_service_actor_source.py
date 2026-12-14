"""Source-contract guards, not proof of Atto compilation."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ServiceActorSource(unittest.TestCase):
    def test_single_receive_and_sealed_state_per_actor(self):
        source = (ROOT / "src/services.atto").read_text()
        actors = re.findall(r"(?ms)^define serial actor (\w+) receives (\w+) as\n(.*?)^end$", source)
        self.assertEqual([(name, msg) for name, msg, _ in actors],
                         [("LogTailActor", "LogRequest"), ("SQLiteActor", "UserRequest")])
        for name, msg, body in actors:
            self.assertEqual(len(re.findall(r"(?m)^  state \{", body)), 1, name)
            self.assertEqual(len(re.findall(r"(?m)^  (?:susp )?mtd receive\(ActorMail<" + msg + r"> mail\)", body)), 1, name)
            self.assertNotRegex(body, r"(?m)^  (?:pub|external)\s")
            for line in body.splitlines():
                if re.match(r"^  .*\bmtd\b", line) and "mtd receive(" not in line:
                    self.assertTrue(line.startswith("  private "), line)
            self.assertNotRegex(body, r"(?m)^  (?:val|let) ")
            self.assertNotRegex(body, r"handle_state\([^\n]*\bawait\b")

    def test_all_existing_adapter_operations_have_message_arms(self):
        source = (ROOT / "src/services.atto").read_text()
        for variant in ("Append", "FindAll", "FindGrouped", "FindUser", "FindUsers"):
            self.assertEqual(len(re.findall(r"\bon " + variant + r" \{", source)), 1)
        self.assertEqual(source.count("reply.complete("), 5)
        self.assertEqual(source.count(".clone_ref()"), 2)
        self.assertIn("max_keys = 32", source)

if __name__ == "__main__":
    unittest.main()
