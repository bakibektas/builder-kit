# ABOUTME: The decision-review and lesson-compaction counts, old lines and new, missing and broken.
# ABOUTME: A read of a broken count is 10; a count the hub or the installer would write outside 3 to 50 is refused.

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tracker"))
sys.path.insert(0, str(ROOT))
import review_count  # noqa: E402
import install  # noqa: E402


class TestParse(unittest.TestCase):
    def test_the_stored_forms_and_a_changed_count(self):
        self.assertEqual(review_count.parse_review("every 10, with a blind reviewer"), (10, "blind"))
        self.assertEqual(review_count.parse_review("every 10, no blind reviewer"), (10, "self"))
        self.assertEqual(review_count.parse_review("every 15, no blind reviewer"), (15, "self"))
        self.assertEqual(review_count.parse_review("  Every  20,  With a blind reviewer. "), (20, "blind"))
        self.assertEqual(review_count.parse_lessons("every 12"), 12)
        self.assertEqual(review_count.parse_lessons("Every 3."), 3)
        self.assertEqual(review_count.parse_lessons("every 50"), 50)

    def test_a_missing_or_broken_line_means_10_and_keeps_a_named_mode(self):
        for value in (None, "", "off", "per decision", "every 10", "every ten", "karar başına", "every ten, no blind reviewer"):
            self.assertEqual(review_count.parse_review(value), (10, "blind"), value)
        self.assertEqual(review_count.parse_review("every 99, no blind reviewer"), (10, "self"))
        self.assertEqual(review_count.parse_review("every 2, with a blind reviewer"), (10, "blind"))
        self.assertEqual(review_count.parse_review("every 2, no blind reviewer"), (10, "self"))
        for value in (None, "", "every ten", "every 2", "every 100", "off", "ten"):
            self.assertEqual(review_count.parse_lessons(value), 10, value)

    def test_the_canonical_lines_and_what_the_hub_may_save(self):
        self.assertEqual(review_count.review_text(15, "self"), "every 15, no blind reviewer")
        self.assertEqual(review_count.review_text(10, "blind"), "every 10, with a blind reviewer")
        self.assertEqual(review_count.lesson_text(12), "every 12")
        for good in (3, 10, 50, "15", " 12 "):
            self.assertEqual(review_count.accept_count(good), int(str(good).strip()), good)
        for bad in (2, 51, 0, 100, "ten", 15.5, True, False, "", None, "15.0"):
            self.assertIsNone(review_count.accept_count(bad), bad)


class TestInstallAnswers(unittest.TestCase):
    def test_an_update_keeps_a_count_and_drops_a_broken_one(self):
        packs = {"en": {"native": "English", "english": "English", "path": ""}}
        block = "\n".join([
            "- Decision review: every 15, no blind reviewer",
            "- Lesson compaction: every 12",
        ])
        vals, own = install.map_preferences(block, packs)
        self.assertEqual(vals["Decision review"], "every 15, no blind reviewer")
        self.assertEqual(vals["Lesson compaction"], "every 12")
        self.assertEqual(own, [])
        broken, _own = install.map_preferences(
            "- Decision review: every 99, no blind reviewer\n- Lesson compaction: every ten\n", packs)
        self.assertEqual(broken["Decision review"], "auto")
        self.assertEqual(broken["Lesson compaction"], "every 10")
        bare, _own = install.map_preferences("- Decision review: every 15\n", packs)
        self.assertEqual(bare["Decision review"], "auto")

    def test_the_installer_accepts_a_count_and_refuses_one_outside_the_range(self):
        self.assertEqual(install.canonical_review_answer("auto", solo=False), "every 10, with a blind reviewer")
        self.assertEqual(install.canonical_review_answer("auto", solo=True), "every 10, no blind reviewer")
        self.assertEqual(install.canonical_review_answer("every 15, no blind reviewer"), "every 15, no blind reviewer")
        self.assertEqual(install.canonical_review_answer("Every 20, With a blind reviewer."), "every 20, with a blind reviewer")
        self.assertEqual(install.canonical_lesson_answer("every 12"), "every 12")
        for bad in ("every 2, with a blind reviewer", "every 100, no blind reviewer", "every 15", "off"):
            with self.assertRaises(install.Refused):
                install.canonical_review_answer(bad)
        for bad in ("every 2", "every 100", "every ten", ""):
            with self.assertRaises(install.Refused):
                install.canonical_lesson_answer(bad)


if __name__ == "__main__":
    unittest.main()
