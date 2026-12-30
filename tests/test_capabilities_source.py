"""Source checks for the target syntax in capabilities.atto."""
import unittest
from pathlib import Path


class CapabilitiesSource(unittest.TestCase):
    def test_lifetime_binds_request_and_returned_field(self):
        source = (Path(__file__).resolve().parents[1] / "src/capabilities.atto").read_text()
        code = "\n".join(line.partition("//")[0] for line in source.splitlines())
        self.assertNotRegex(code, r"\b(?:lt|lifetime)!\s*\(")
        self.assertRegex(
            code,
            r"fnc line_of<lt! (\w+)>\(Borrow<ValidateLine, lt=\1> request\)"
            r"\s*->\s*Borrow<string, lt=\1>\s*\{\s*\^ request\.line;\s*\}",
        )
