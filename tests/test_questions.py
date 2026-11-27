# ABOUTME: Checks that the tracker reads numbered questions and tagged decision lines.
# ABOUTME: Covers Q-<n> option labels, RECOMMEND and CHOSE letters, and a TAGS field.

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

TRACKER = Path(__file__).resolve().parents[1] / "tracker" / "trail.py"


def load_tracker():
    spec = importlib.util.spec_from_file_location("trail_under_test", TRACKER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestQuestions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trail = load_tracker()

    def test_numbered_options_and_recommendation(self):
        segs = ["Q-31: Which mode holds?", "OPTIONS: Q-31-A) newer: all dark; Q-31-B) older: print light; "
                "Q-31-C) both", "RECOMMEND: Q-31-C", "WHY ASKED: the print stylesheet is next", "TAGS: design"]
        item = self.trail.open_item("2026-11-27", segs, " | ".join(segs))
        self.assertEqual([o["letter"] for o in item["options"]], ["A", "B", "C"])
        self.assertEqual(item["rec"], "C")
        self.assertEqual(item["why"], "the print stylesheet is next")
        self.assertEqual([o["letter"] for o in item["options"] if o["rec"]], ["C"])

    def test_plain_letters_still_work(self):
        segs = ["Which finish?", "OPTIONS: A) Matte; B) Gloss", "RECOMMEND: B"]
        item = self.trail.open_item("2026-09-20", segs, " | ".join(segs))
        self.assertEqual([o["letter"] for o in item["options"]], ["A", "B"])
        self.assertEqual(item["rec"], "B")

    def test_tags_field_stays_out_of_the_reason(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "DECISIONS.md")
            Path(path).write_text(
                "# Decisions\n\n"
                "2026-11-27 | agent-decision | D14: Use the existing CSV export | WHY: the deadline is Friday "
                "| TAGS: code, data\n"
                "2026-11-27 | joint | D15: DECIDED to keep dark mode | WHY: user choice | CHOSE: Q-31-C | TAGS: design\n",
                encoding="utf-8")
            originals = self.trail._dec_file(path, "decisions", {})[0]
        by_text = {d["text"].split(":")[0]: d for d in originals}
        self.assertEqual(by_text["D14"]["why"], "the deadline is Friday")
        self.assertEqual(by_text["D15"]["chose"], "C")


if __name__ == "__main__":
    unittest.main()
