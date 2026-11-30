# ABOUTME: Tests how the decision trail finds the decision a REVISES field names.
# ABOUTME: The records template allows a D number or a date with opening words; both must find the replaced decision.
import unittest

from test_language_tracker import load_tracker


def cand(date, text):
    return ({"date": date, "text": text}, {"full": text})


class FindOldDecision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trail = load_tracker()

    def setUp(self):
        self.cands = [cand("2026-11-05", "D3: The menu lives in one CSV file"),
                      cand("2026-11-06", "D4: Export the menu CSV with semicolons"),
                      cand("2026-11-13", "D9: The contact form runs on Netlify Forms")]

    def test_a_d_number_finds_its_decision(self):
        self.assertIs(self.trail.find_old_decision("D4", self.cands), self.cands[1])
        self.assertIs(self.trail.find_old_decision(" D9 ", self.cands), self.cands[2])

    def test_a_d_number_that_is_not_on_the_trail_finds_nothing(self):
        self.assertIsNone(self.trail.find_old_decision("D40", self.cands))

    def test_a_date_and_opening_words_still_work(self):
        self.assertIs(self.trail.find_old_decision("2026-11-06 Export the menu", self.cands), self.cands[1])


if __name__ == "__main__":
    unittest.main()
