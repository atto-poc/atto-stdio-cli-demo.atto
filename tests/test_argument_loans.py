"""The native workflow also executes every entry point against real fixtures."""
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"


class ArgumentLoans(unittest.TestCase):
    def test_filter_does_not_consume_its_row(self):
        support = (SRC / "pipeline_support.atto").read_text()
        self.assertIn("keep(borrow! EnrichedEvent row, bool matched_only)", support)
        for variant in ("flow", "functional", "rx", "actor_pipeline"):
            with self.subTest(variant=variant):
                text = (SRC / (variant + ".atto")).read_text()
                flag = "refs.matched_only" if variant == "actor_pipeline" else "matched_only"
                self.assertIn(f"support.keep(row, {flag})", text)
                self.assertLess(text.index("support.keep(row,"), text.index("take! row"))

    def test_writable_arguments_retain_explicit_loan(self):
        for variant in ("select", "select-plan"):
            with self.subTest(variant=variant):
                text = (SRC / (variant + ".atto")).read_text()
                self.assertIn("hosted.seed(borrow! recent, tail)", text)
                self.assertIn("borrow! db, take!", text)
        self.assertIn("json_text.append_quoted(borrow! self.output, text)",
                      (SRC / "common.atto").read_text())
