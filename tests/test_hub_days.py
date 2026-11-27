# ABOUTME: Tests how the kit hub names dates: an entry that carries only a date counts in calendar days, at any hour.
# ABOUTME: Checks the tracker's when_text and day_tag, and the page's own rel() under Node with a fixed clock.

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from test_language_tracker import load_tracker

TEMPLATES = Path(__file__).resolve().parents[1] / "tracker" / "templates"
NODE = shutil.which("node")
# (date of the entry, words expected on 27 November 2026); the hour of the day must not matter.
DAY_CASES = [("2026-11-27", "today"), ("2026-11-26", "yesterday"), ("2026-11-24", "3 days ago"), ("2026-11-20", "7 days ago"),
             ("2026-11-19", "19 Nov"), ("2025-11-19", "19 Nov 2025")]
HOURS = [(0, 30), (9, 0), (11, 59), (23, 30)]


class TestHubDays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trail = load_tracker()

    def test_dates_without_a_time_count_calendar_days_at_any_hour(self):
        for hour, minute in HOURS:
            now = datetime(2026, 11, 27, hour, minute).timestamp()
            for day, words in DAY_CASES:
                with self.subTest(hour=hour, day=day):
                    self.assertEqual(self.trail.when_text(day, True, now), words)
                    self.assertEqual(self.trail.when_text(date.fromisoformat(day), True, now), words)

    def test_timestamps_use_minutes_and_hours_only_on_the_same_day(self):
        now = datetime(2026, 11, 27, 0, 30).timestamp()
        when = self.trail.when_text
        self.assertEqual(when(now - 20, False, now), "just now")
        self.assertEqual(when(now - 5 * 60, False, now), "5 min ago")
        self.assertEqual(when(datetime(2026, 11, 26, 23, 0).timestamp(), False, now), "yesterday")
        later = datetime(2026, 11, 27, 18, 0).timestamp()
        self.assertEqual(when(datetime(2026, 11, 27, 9, 0).timestamp(), False, later), "9 h ago")
        self.assertEqual(when(datetime(2026, 11, 2, 9, 0).timestamp(), False, later), "2 Nov")
        self.assertEqual(when("not a time", False, now), "")

    def test_day_tag_marks_the_date_for_the_page(self):
        tag = self.trail.day_tag("2026-11-24")
        self.assertIn('data-day="2026-11-24"', tag)
        self.assertIn('title="24 November 2026"', tag)
        self.assertEqual(self.trail.day_tag("someday"), "someday")

    def test_page_script_counts_the_same_calendar_days(self):
        if not NODE:
            self.skipTest("Node.js is not installed; the page's date code runs only in a browser here")
        script = (TEMPLATES / "dashboard_scripts.html").read_text(encoding="utf-8")
        rel = re.search(r"(var MON=.*?)function lsGet", script, re.S).group(1)
        results = {}
        with tempfile.TemporaryDirectory(prefix="builder-days-") as tmp:
            for hour, minute in HOURS:
                runner = Path(tmp) / "rel.js"
                runner.write_text("""
const RealDate = Date, FIXED = new RealDate(2026, 10, 27, %d, %d).getTime();
class FixedDate extends RealDate { constructor(...a) { if (a.length) super(...a); else super(FIXED); } static now() { return FIXED; } }
globalThis.Date = FixedDate;
%s
process.stdout.write(JSON.stringify(%s.map(c => rel(c[0] + "T12:00:00", c[0]))));
""" % (hour, minute, rel, json.dumps([[c[0]] for c in DAY_CASES])),
                                  encoding="utf-8")
                out = subprocess.run([NODE, str(runner)], capture_output=True, text=True, encoding="utf-8", timeout=60)
                self.assertEqual(out.returncode, 0, out.stderr)
                results[hour] = json.loads(out.stdout)
        for hour, words in results.items():
            with self.subTest(hour=hour):
                self.assertEqual(words, [c[1] for c in DAY_CASES])


if __name__ == "__main__":
    unittest.main()
