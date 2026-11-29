# ABOUTME: Tests the kit hub's second round: undoing an answer, the Plans tab, the project strip and compact buttons.
# ABOUTME: Also checks the home chart sits in the totals strip and that hub answers read as answers in the Decisions list.

import re
import unittest
from datetime import date

from test_hub_rework import HubWrites, hs
from test_hub_theming import Home
from test_language_tracker import WORDS


def project_view(html, key):
    return re.search(r'<template data-project="%s"[^>]*>(.*?)</template>' % re.escape(key), html, re.S).group(1)


class UndoBase(HubWrites):
    def answer_q4(self, choice="A"):
        return self.apply({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": self.open_line("Q-4")}, "choice": choice})

    def akey(self):
        return hs.answer_key("2026-09-21", "Q-4: Which finish should the team use?")

    def open_texts(self):
        return [o["text"] for o in self.trail.parse_decision_sets(str(self.root))["opens"]]


class TestUndoAnswer(UndoBase):
    def test_undo_of_an_unchanged_record_removes_exactly_the_hubs_line(self):
        before = self.decisions.read_bytes()
        self.answer_q4()
        self.assertNotIn("Q-4: Which finish should the team use?", self.open_texts())
        _h, info = self.apply({"kind": "undo", "project": self.key, "akey": self.akey()})
        self.assertEqual(info["undo"], {"key": self.akey(), "how": "removed"})
        self.assertEqual(self.decisions.read_bytes(), before)
        self.assertIn("Q-4: Which finish should the team use?", self.open_texts())
        first, undone = self.answers()
        self.assertFalse(first["undone"])
        self.assertTrue(undone["undone"])
        self.assertEqual((undone["question"], undone["choice"]), (first["question"], first["choice"]))
        self.assertTrue((self.profile / ".builder" / "hub-answers.md").read_text(encoding="utf-8").rstrip().endswith("| Undone: yes"))
        self.assertEqual(hs.given_answers(self.answers()), [])
        self.assertEqual(hs.state(self.paths)["live"][self.key]["answered"], [])

    def test_undo_after_the_record_changed_adds_a_withdrawal_and_keeps_history(self):
        self.answer_q4()
        decided = next(l for l in self.decisions.read_text(encoding="utf-8").splitlines() if "DECIDED Q-4" in l)
        with self.decisions.open("a", encoding="utf-8") as f:
            f.write("2026-09-22 | user-request | Keep the old kiln | WHY: an assistant wrote this meanwhile\n")
        _h, info = self.apply({"kind": "undo", "project": self.key, "akey": self.akey()})
        self.assertEqual(info["undo"]["how"], "withdrawn")
        lines = self.decisions.read_text(encoding="utf-8").splitlines()
        today = date.today().isoformat()
        withdrawal = ("%s | WITHDRAWN | Answer withdrawn: Q-4-A Matte | WHY: the user undid this answer in the kit hub | "
                      "REVISES: %s DECIDED Q-4" % (today, today))
        # The withdrawal goes on top, the answer stays below it word for word, and the question is open again.
        self.assertEqual(lines[lines.index(decided) - 1], withdrawal)
        self.assertIn(decided, lines)
        self.assertIn("Q-4: Which finish should the team use?", self.open_texts())
        sets = self.trail.parse_decision_sets(str(self.root))
        self.assertNotIn("DECIDED Q-4: Matte", [d["text"] for d in sets["originals"]])
        self.assertIn("Answer withdrawn: Q-4-A Matte", [w["title"] for w in sets["withdrawn"]])
        # A new answer above the withdrawal closes the question again.
        self.answer_q4("B")
        self.assertNotIn("Q-4: Which finish should the team use?", self.open_texts())
        self.assertEqual([a["choice"] for a in hs.given_answers(self.answers())], ["Q-4-B Gloss"])

    def test_undo_of_an_answer_that_is_not_given_is_refused(self):
        with self.assertRaises(hs.Refused) as caught:
            self.apply({"kind": "undo", "project": self.key, "akey": self.akey()})
        self.assertEqual(caught.exception.status, 409)
        self.answer_q4()
        self.apply({"kind": "undo", "project": self.key, "akey": self.akey()})
        with self.assertRaises(hs.Refused):
            self.apply({"kind": "undo", "project": self.key, "akey": self.akey()})

    def test_an_answered_question_keeps_its_card_with_undo_after_a_render(self):
        self.answer_q4()
        view = project_view(self.render(), self.key)
        card = re.search(r'<div class="askcard answered"[^>]*data-src="decisions"[^>]*>.*?</div></div>', view, re.S)
        self.assertIsNotNone(card)
        self.assertIn("data-undo-answer hidden>Undo answer</button>", card.group(0))
        self.apply({"kind": "undo", "project": self.key, "akey": self.akey()})
        view = project_view(self.render(), self.key)
        self.assertNotRegex(view, r'<div class="askcard answered"[^>]*data-src="decisions"')
        self.assertRegex(view, r'<div class="askcard"[^>]*data-src="decisions"')

    def test_a_needs_from_you_answer_is_undone_from_hub_answers(self):
        ask = next(a for a in self.trail.parse_status(str(self.root))["asks"] if a["n"] == "1")
        self.apply({"kind": "answer", "project": self.key, "question": {"src": "status", "n": "1", "lead": ask["lead"]}, "choice": "B"})
        key = hs.answer_key("", "Which glaze should the shop stock?")
        self.assertIn(key, hs.state(self.paths)["live"][self.key]["answered"])
        self.apply({"kind": "undo", "project": self.key, "akey": key})
        self.assertNotIn(key, hs.state(self.paths)["live"][self.key]["answered"])
        view = project_view(self.render(), self.key)
        self.assertNotRegex(view, r'<div class="askcard answered"[^>]*data-src="status"')

    def test_given_answers_follow_the_latest_line_per_question(self):
        rec = {"project": "p", "question": "Q-1: Colour?", "asked": "2026-01-01", "choice": "Q-1-A Red", "comment": ""}
        text = hs.append_answer("", "2026-01-02", rec)
        self.assertEqual(len(hs.given_answers(hs.parse_answers(text))), 1)
        text = hs.append_answer(text, "2026-01-03", rec, undone=True)
        self.assertEqual(hs.given_answers(hs.parse_answers(text)), [])
        text = hs.append_answer(text, "2026-01-04", dict(rec, choice="Q-1-B Blue"))
        self.assertEqual([a["choice"] for a in hs.given_answers(hs.parse_answers(text))], ["Q-1-B Blue"])


class TestUndoInAPack(UndoBase):
    words = WORDS

    def test_the_withdrawal_is_written_in_the_records_words_and_reopens_the_question(self):
        self.answer_q4("B")
        with self.decisions.open("a", encoding="utf-8") as f:
            f.write("2026-09-22 | uzanta-peto | Keep the old kiln | ΓΙΑΤΙ: meanwhile\n")
        _h, info = self.apply({"kind": "undo", "project": self.key, "akey": self.akey()})
        self.assertEqual(info["undo"]["how"], "withdrawn")
        top = next(l for l in self.decisions.read_text(encoding="utf-8").splitlines() if l.startswith(date.today().isoformat()))
        self.assertRegex(top, r"^\S+ \| %s \| .+ \| %s: .+ \| %s: \S+ %s S-4$" % (
            re.escape(WORDS.get("WITHDRAWN", "WITHDRAWN")), re.escape(WORDS["WHY"]), re.escape(WORDS["REVISES"]), re.escape(WORDS["DECIDED"])))
        self.assertIn("Q-4: Which finish should the team use?", self.open_texts())


class TestDecisionsListWording(UndoBase):
    def test_a_hub_answer_reads_as_answered_not_as_the_keyword(self):
        self.answer_q4()
        view = project_view(self.render(), self.key)
        self.assertIn('<bdi translate="no">Q-4</bdi> answered: Matte', view)
        self.assertNotRegex(view, r'<td class="x"[^>]*><button[^>]*>DECIDED Q-4')


def panel(view, group, tab):
    m = re.search(r'<section class="tabpanel[^"]*" role="tabpanel" id="%s-panel-%s".*?(?=<section class="tabpanel[^"]*" role="tabpanel" id="%s-panel-)' % (group, tab, group), view, re.S)
    return m.group(0) if m else re.search(r'<section class="tabpanel[^"]*" role="tabpanel" id="%s-panel-%s".*' % (group, tab), view, re.S).group(0)


class TestPlansAndStrip(HubWrites):
    def view(self):
        return project_view((self.profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8"), self.key)

    def test_the_project_opens_on_plans_and_each_plan_opens_to_its_tasks(self):
        view = self.view()
        self.assertIn('data-tabgroup="proj" data-default="plans"', view)
        tabs = re.findall(r'role="tab" id="proj-tab-([a-z]+)"', view)
        self.assertEqual(tabs[:2], ["plans", "questions"])
        plans = panel(view, "proj", "plans")
        rows = re.findall(r'<details class="plan ([^"]*)" data-plan="[^"]*"><summary>(.*?)</summary>', plans, re.S)
        self.assertEqual(len(rows), 2)
        self.assertIn("Ledger", rows[0][1])
        self.assertIn("0 of 1 done", rows[0][1])
        self.assertIn("1 in progress", rows[0][1])
        # Tasks that name no plan wait in the last row, drawn as a warning.
        self.assertEqual(rows[1][0], "pneeds")
        self.assertIn("<b>Needs a plan</b>", rows[1][1])
        self.assertIn("2 open tasks", rows[1][1])
        self.assertIn("Measure the sample", plans)
        self.assertIn("Write the summary", plans)
        # No empty figures and no Maintenance plan without tasks.
        for empty in ("n/a", ">0 tokens", "0 helpers", "Maintenance"):
            self.assertNotIn(empty, plans)
        self.assertNotIn('data-tab="epics"', view)
        self.assertNotIn('data-tab="usage"', view)

    def test_the_strip_holds_the_usage_figures_and_about_sits_under_the_name(self):
        view = self.view()
        header = re.search(r'<header class="phead">(.*?)</header>', view, re.S).group(1)
        self.assertRegex(header, r'<h1[^>]*>Language demo</h1>.*<div class="pabout"><p class="desc"[^>]*>Compare two notebooks\.</p>')
        strip = re.search(r'<section class="strip pstrip"[^>]*>(.*?)</section>', view, re.S).group(1)
        # The fixture's decisions are older than the window, so that figure starts hidden; the page shows it for a
        # window that holds some.
        self.assertRegex(strip, r'<div hidden class="fig fwin" data-fig="decisions">')
        self.assertIn('data-fig="context"', strip)
        for empty in ("n/a", 'data-fig="sessions"', 'data-fig="cost"', 'data-fig="assistants"'):
            self.assertNotIn(empty, strip)
        self.assertNotIn("About this project", view)

    def test_each_record_has_its_own_compact_button_that_stops_once_its_task_is_open(self):
        view = self.view()
        dec = panel(view, "proj", "decisions")
        les = panel(view, "proj", "lessons")
        self.assertRegex(dec, r'<div class="cmpbar"><button type="button" class="cmpbtn" data-utility="compact-decisions"[^>]*>Compact decisions</button>')
        self.assertRegex(les, r'<div class="cmpbar"><button type="button" class="cmpbtn" data-utility="compact-lessons"[^>]*>Compact lessons</button>')
        self.assertNotIn("tidy the records", view.lower())
        self.apply({"kind": "utility", "project": self.key, "task": "compact-decisions"})
        view = project_view(self.render(), self.key)
        dec = panel(view, "proj", "decisions")
        les = panel(view, "proj", "lessons")
        self.assertRegex(dec, r'data-utility="compact-decisions"[^>]* disabled>Compaction is in the Maintenance plan</button><span class="cmpnote"[^>]*>'
                              r'The task is open already\. <a href="#" data-show-task="Compact the decisions record \(asked from the kit hub\)">Show the task</a>')
        self.assertRegex(les, r'data-utility="compact-lessons"[^>]*>Compact lessons</button>')
        # The lessons task is its own: adding it leaves the decisions task alone.
        self.apply({"kind": "utility", "project": self.key, "task": "compact-lessons"})
        titles = [t["title"] for t in self.trail.parse_status(str(self.root))["tasks"] if "Compact" in t["title"]]
        self.assertEqual(sorted(titles), ["Compact the decisions record (asked from the kit hub)", "Compact the lessons record (asked from the kit hub)"])

    def test_the_home_chart_is_the_second_row_of_the_totals_strip(self):
        html = (self.profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        home = re.search(r'<div id="home">(.*?)<div id="pview"', html, re.S).group(1)
        strip = re.search(r'<section class="strip"[^>]*>(.*?)</section>', home, re.S).group(1)
        self.assertRegex(strip, r'<div class="schart"[^>]*><div class="shead"><h2 id="chart-h">Tokens per day, <span data-wlabel>30 days</span>, by assistant</h2>'
                                r'<button type="button" class="quiet" data-chart-table aria-pressed="false">Show as table</button></div><div id="kit-chart" class="chart">')
        self.assertNotIn("tchart", html)
        self.assertNotIn("kit-trend", html)
        self.assertRegex(html, r"--kh-chart-height:\s*85px")


class TestDefaultLogo(Home):
    def look(self, theme):
        settings = hs.parse_hub_settings("## Appearance\n\n- Theme: %s\n" % theme)
        return hs.page_theme(hs.Paths(str(self.home), {}), settings)

    def test_the_default_theme_and_a_theme_without_a_logo_show_the_kits_b(self):
        kit = self.look("default")
        self.assertIn("M6 2H18V38H32", kit["logo"])
        self.assertTrue(kit["show_logo"])
        self.user_theme("plain-user", ":root{--kh-accent:#0b6e4f}\n")
        self.assertEqual(self.look("plain-user")["logo"], kit["logo"])


if __name__ == "__main__":
    unittest.main()
