# ABOUTME: Tests what the kit hub writes by itself: answers to open questions, utility tasks and view preferences.
# ABOUTME: Also covers the project-root limits, refusal of a changed file, the time window sums and the two settings.

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

from test_language_tracker import WORDS, install_test_pack, install_tracker, load_tracker, write_project

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
TEMPLATES = TRACKER / "templates"
KIT_GLOBAL = ROOT / "global"
NODE = shutil.which("node")
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402

# A Needs from you item with options, so the status record has a question of its own as well as the OPEN line.
NEEDS = "\n1. Which glaze should the shop stock? A) Clear B) Satin\n"


def snapshot(folder):
    return {str(p.relative_to(folder)): p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}


class HubWrites(unittest.TestCase):
    """A profile with one rendered project, and the tracker loaded in this process with the profile as its home."""

    words = {}

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-hub-rework-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.profile = self.sandbox / "profile"
        (self.profile / ".builder").mkdir(parents=True)
        self.codex = self.profile / ".codex"
        self.installed = self.codex / "builder-kit" / "tracker-3.0.0"
        install_tracker(self.installed)
        if self.words:
            install_test_pack(self.codex)
        self.root = self.sandbox / "kiln"
        write_project(self.root, self.words)
        self.status = self.root / self.words.get("docs", "docs") / self.words.get("STATUS.md", "STATUS.md")
        self.decisions = self.root / self.words.get("docs", "docs") / self.words.get("DECISIONS.md", "DECISIONS.md")
        text = self.status.read_text(encoding="utf-8")
        self.status.write_text(text.replace("- %s-4: Which finish should the team use?\n" % self.words.get("Q", "Q"), NEEDS.lstrip("\n")),
                               encoding="utf-8")
        self.env = {k: v for k, v in os.environ.items() if k not in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR")}
        self.env.update(HOME=str(self.profile), USERPROFILE=str(self.profile), CODEX_HOME=str(self.codex),
                        CLAUDE_CONFIG_DIR=str(self.profile / ".claude"), BUILDER_PROJECTS_LIST=str(self.profile / ".builder" / "projects.md"),
                        PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", TRAIL_STATS="1")
        self.render()
        patches = [mock.patch.dict(os.environ, self.env, clear=True)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.trail = load_tracker()
        self.trail.HOME = str(self.profile)
        self.trail.configure_host("codex")
        self.trail.ProjectRecords._cache.clear()
        self.paths = self.trail.hub_paths()
        self.writer = hs.Writer(self.paths)
        (self.key,) = self.paths.project_list()

    def render(self):
        result = subprocess.run([sys.executable, str(self.installed / "trail.py"), "--host", "codex", "render", str(self.root)],
                                cwd=self.sandbox, env=self.env, capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return (self.profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")

    def base(self):
        return hs.state(self.paths)["hashes"]

    def apply(self, change, base=None):
        info = {}
        hashes = self.writer.apply(change, self.base() if base is None else base, info)
        return hashes, info

    def open_line(self, prefix):
        opens = self.trail.parse_decision_sets(str(self.root))["opens"]
        return next(o["line"] for o in opens if o["text"].startswith(prefix))

    def answers(self):
        return hs.parse_answers((self.profile / ".builder" / "hub-answers.md").read_text(encoding="utf-8"))


class TestAnswers(HubWrites):
    def test_an_answer_becomes_a_decided_entry_and_a_line_in_hub_answers(self):
        line = self.open_line("Q-4")
        before = self.decisions.read_text(encoding="utf-8")
        _h, info = self.apply({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": line},
                               "choice": "A", "comment": "Matte | reads better"})
        today = date.today().isoformat()
        entry = ("%s | user-request | DECIDED Q-4: Matte | CHOSE: Q-4-A | WHY: Matte / reads better | "
                 "OPEN: 2026-09-21 Q-4: Which finish should the team use? | TAGS: design" % today)
        after = self.decisions.read_text(encoding="utf-8")
        # Newest first: the entry goes above the first entry and nothing else changes.
        self.assertEqual(after, before.replace("\n2026-09-21 | OPEN", "\n" + entry + "\n2026-09-21 | OPEN", 1))
        self.assertNotIn("Q-4: Which finish", " ".join(o["text"] for o in self.trail.parse_decision_sets(str(self.root))["opens"]))
        (logged,) = self.answers()
        self.assertEqual(logged, {"date": today, "project": "lang-demo-2026-11-27", "question": "Q-4: Which finish should the team use?",
                                  "asked": "2026-09-21", "choice": "Q-4-A Matte", "comment": "Matte / reads better",
                                  "record": hs.file_hash(str(self.decisions)), "undone": False})
        self.assertEqual(info["answer"]["key"], hs.answer_key("2026-09-21", "Q-4: Which finish should the team use?"))
        self.assertIn(info["answer"]["key"], hs.state(self.paths)["live"][self.key]["answered"])
        # The record was backed up before its first change.
        self.assertTrue(any(p.name.endswith("DECISIONS.md") for p in (self.profile / ".builder" / "backups").rglob("*")))

    def test_a_question_answered_meanwhile_is_refused_and_nothing_is_written(self):
        line = self.open_line("Q-4")
        self.apply({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": line}, "choice": "B"})
        files = snapshot(self.root), (self.profile / ".builder" / "hub-answers.md").read_bytes()
        with self.assertRaises(hs.Refused) as caught:
            self.apply({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": line}, "choice": "A"})
        self.assertEqual(caught.exception.status, 409)
        self.assertEqual((snapshot(self.root), (self.profile / ".builder" / "hub-answers.md").read_bytes()), files)

    def test_an_answer_needs_an_offered_option_or_a_comment(self):
        line = self.open_line("Q-4")
        for change, status in (({"choice": "C"}, 400), ({}, 400)):
            with self.subTest(change=change), self.assertRaises(hs.Refused) as caught:
                self.apply(dict({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": line}}, **change))
            self.assertEqual(caught.exception.status, status)
        self.assertFalse((self.profile / ".builder" / "hub-answers.md").exists())

    def test_a_needs_from_you_question_is_answered_and_shows_as_answered(self):
        ask = next(a for a in self.trail.parse_status(str(self.root))["asks"] if a["n"] == "1")
        self.apply({"kind": "answer", "project": self.key, "question": {"src": "status", "n": "1", "lead": ask["lead"]}, "choice": "B",
                    "comment": "It sells better"})
        first = next(l for l in self.decisions.read_text(encoding="utf-8").splitlines() if l.startswith(date.today().isoformat()))
        self.assertEqual(first.split(" | ", 1)[1], "user-request | DECIDED Which glaze should the shop stock: Satin | CHOSE: B | WHY: It sells better")
        (logged,) = self.answers()
        self.assertEqual((logged["asked"], logged["choice"]), ("", "B Satin"))
        # The status record keeps the item until the assistant tidies it; the hub shows it answered, not waiting.
        html = self.render()
        view = re.search(r'<template data-project="%s"[^>]*>(.*?)</template>' % re.escape(self.key), html, re.S).group(1)
        self.assertRegex(view, r'<div class="askcard answered"[^>]*data-src="status"')
        self.assertIn("Answered in the kit hub: B Satin.", view)
        self.assertEqual(json.loads(re.search(r'<script type="application/json" id="kit-settings-data">(.*?)</script>', html, re.S).group(1)
                                    )["live"][self.key]["answered"], [hs.answer_key("", "Which glaze should the shop stock?")])

    def test_a_record_changed_since_the_page_read_it_is_refused(self):
        base = self.base()
        with self.decisions.open("a", encoding="utf-8") as f:
            f.write("2026-09-22 | user-request | Keep the old kiln | WHY: an assistant wrote this meanwhile\n")
        changed = self.decisions.read_bytes()
        with self.assertRaises(hs.Refused) as caught:
            self.apply({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": self.open_line("Q-4")}, "choice": "A"},
                       base)
        self.assertEqual((caught.exception.status, caught.exception.extra.get("file")), (409, "decisions:" + self.key))
        self.assertEqual(self.decisions.read_bytes(), changed)
        # Read again, the same answer goes through.
        self.apply({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": self.open_line("Q-4")}, "choice": "A"})


class TestAnswersInAPack(HubWrites):
    words = WORDS

    def test_the_entry_is_written_in_the_records_words_and_closes_the_question(self):
        line = self.open_line("Q-4")
        self.apply({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": line}, "choice": "B", "comment": "Brilla"})
        first = self.decisions.read_text(encoding="utf-8").splitlines()[2]
        self.assertEqual(first.split(" | ", 1)[1], "uzanta-peto | DECIDITA S-4: Gloss | ELEKTIS: S-4-B | ΓΙΑΤΙ: Brilla | "
                                                   "MALFERMA: 2026-09-21 S-4: Which finish should the team use? | ETIKEDOJ: dezajno")
        self.assertEqual([o["text"] for o in self.trail.parse_decision_sets(str(self.root))["opens"]], [])


class TestUtilityTasks(HubWrites):
    def test_one_task_is_added_and_a_second_request_points_at_it(self):
        _h, info = self.apply({"kind": "utility", "project": self.key, "task": "compact-decisions"})
        title = "Compact the decisions record (asked from the kit hub)"
        self.assertEqual(info["utility"], {"kind": "compact-decisions", "title": title, "added": True})
        lines = self.status.read_text(encoding="utf-8").splitlines()
        added = "- [ ] [P2] [plan: Maintenance] %s: run the tidy-records skill on the decisions record (todo; owner: none)" % title
        # It goes on top of the task list, in the status record's own task format.
        self.assertEqual(lines[lines.index("## Tasks") + 2], added)
        self.assertEqual([t["title"] for t in self.trail.parse_status(str(self.root))["tasks"] if "Compact" in t["title"]], [title])
        before = self.status.read_bytes()
        hashes, info = self.apply({"kind": "utility", "project": self.key, "task": "compact-decisions"})
        self.assertEqual(info["utility"], {"kind": "compact-decisions", "title": title, "added": False})
        self.assertEqual((hashes, self.status.read_bytes()), ({}, before))
        self.assertEqual(hs.state(self.paths)["live"][self.key]["utility"], [{"kind": "compact-decisions", "title": title}])

    def test_an_unknown_task_or_project_is_refused(self):
        with self.assertRaises(hs.Refused) as caught:
            self.apply({"kind": "utility", "project": self.key, "task": "delete everything"})
        self.assertEqual(caught.exception.status, 400)
        with self.assertRaises(hs.Refused) as caught:
            self.apply({"kind": "utility", "project": "someone-else", "task": "compact-decisions"})
        self.assertEqual(caught.exception.status, 404)


class TestProjectRootLimits(HubWrites):
    def test_a_project_without_its_identity_is_never_written(self):
        text = self.status.read_text(encoding="utf-8")
        self.status.write_text(text.replace("**Project root:** %s" % self.root, "**Project root:** %s" % (self.sandbox / "elsewhere")), encoding="utf-8")
        files = snapshot(self.root)
        with self.assertRaises(hs.Refused) as caught:
            self.apply({"kind": "utility", "project": self.key, "task": "compact-decisions"})
        self.assertEqual(caught.exception.status, 400)
        self.assertEqual(snapshot(self.root), files)

    def test_a_record_reached_through_a_link_is_never_written(self):
        line = self.open_line("Q-4")
        outside = self.sandbox / "outside"
        outside.mkdir()
        shutil.move(str(self.decisions), str(outside / "DECISIONS.md"))
        try:
            os.symlink(outside / "DECISIONS.md", self.decisions)
        except (OSError, NotImplementedError):
            self.skipTest("This system does not let the test make a link")
        self.trail.ProjectRecords._cache.clear()
        before = (outside / "DECISIONS.md").read_bytes()
        with self.assertRaises(hs.Refused):
            self.apply({"kind": "answer", "project": self.key, "question": {"src": "decisions", "line": line}, "choice": "A"})
        self.assertEqual((outside / "DECISIONS.md").read_bytes(), before)

    def test_inside_root_refuses_paths_outside_and_links(self):
        root = str(self.root)
        self.assertTrue(hs.inside_root(os.path.join(root, "docs", "DECISIONS.md"), root))
        self.assertTrue(hs.inside_root(os.path.join(root, "docs", "not yet there.md"), root))
        self.assertFalse(hs.inside_root(os.path.join(root, "..", "elsewhere", "DECISIONS.md"), root))
        self.assertFalse(hs.inside_root(str(self.sandbox / "kiln-copy" / "docs" / "DECISIONS.md"), root))
        self.assertFalse(hs.inside_root(root, root))

    def test_the_service_writes_project_files_only_inside_their_root(self):
        """A project access that names a record outside its folder is refused by the writer itself."""
        stray = self.sandbox / "stray.md"
        stray.write_text("# Not a record\n", encoding="utf-8")

        class Loose:
            def list(_self):
                return {"kiln": {"key": "kiln", "root": str(self.root), "pid": "kiln", "decisions": str(stray), "status": str(self.status)}}

            def answer(_self, proj, text, *a):
                return text + "2026-11-27 | user-request | DECIDED x\n", {"question": "x", "asked": "", "choice": "A", "comment": "", "key": "|x"}

            def open_utility(_self, proj, text):
                return []

        paths = hs.Paths(str(self.profile), self.env, str(KIT_GLOBAL), projects=Loose())
        with self.assertRaises(hs.Refused) as caught:
            hs.Writer(paths).apply({"kind": "answer", "project": "kiln", "question": {}, "choice": "A"}, hs.state(paths)["hashes"])
        self.assertEqual(caught.exception.status, 403)
        self.assertEqual(stray.read_text(encoding="utf-8"), "# Not a record\n")


class TestViewAndWindow(unittest.TestCase):
    def test_time_window_values(self):
        for value, days in (("7", 7), ("45", 45), ("all", "all"), ("All", "all"), ("3650", 3650), ("0", None), ("3651", None),
                            ("007", None), ("-3", None), ("two", None), ("", None)):
            with self.subTest(value=value):
                self.assertEqual(hs.window_days(value), days)
        text = hs.set_section_value(hs.default_settings_text(), "Dashboard", "Time window", "all")
        self.assertEqual(hs.parse_hub_settings(text)["Dashboard"]["Time window"], "all")
        text = hs.set_section_value(text, "Dashboard", "Time window", "0")
        self.assertEqual(hs.parse_hub_settings(text)["Dashboard"]["Time window"], "30")

    def test_window_sums_count_today_and_the_days_before_it(self):
        days = {"2026-11-27": 1, "2026-11-21": 2, "2026-11-20": 4, "2026-08-30": 8, "2025-01-01": 16, "2026-11-28": 32}
        today = date(2026, 11, 27)
        self.assertEqual(hs.window_start(today, 7), "2026-11-21")
        self.assertEqual(hs.window_start("2026-03-01", 1), "2026-03-01")
        self.assertEqual(hs.window_start("2026-03-01", 2), "2026-02-28")
        for n, total in ((1, 33), (7, 35), (8, 39), (90, 47), ("all", 63)):
            with self.subTest(n=n):
                self.assertEqual(hs.window_total(days, n, today), total)

    def run_page(self, code):
        script = "".join((TEMPLATES / "scripts" / n).read_text(encoding="utf-8") for n in ("window.js", "settings.js"))
        cores = "".join(re.search(r"/\*%s\*/(.*?)/\*/%s\*/" % (name, name), script, re.S).group(1) for name in ("window-core", "prefs-core"))
        with tempfile.TemporaryDirectory(prefix="builder-page-") as tmp:
            runner = Path(tmp) / "page.js"
            runner.write_text(cores + "\n" + code, encoding="utf-8")
            out = subprocess.run([NODE, str(runner)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_the_page_sums_windows_as_the_tracker_does(self):
        if not NODE:
            self.skipTest("Node.js is not installed; the page's window code runs only in a browser here")
        days = {"2026-11-27": 1, "2026-11-21": 2, "2026-11-20": 4, "2026-08-30": 8, "2025-01-01": 16, "2026-03-01": 64}
        cases = [1, 2, 7, 8, 30, 90, 400, "all"]
        values = ["7", "45", "all", "All", "3650", "0", "3651", "007", "two", ""]
        page = self.run_page("process.stdout.write(JSON.stringify({sums:%s.map(n=>kitWinSum(%s,n,'2026-11-27')),parsed:%s.map(kitWinParse),"
                             "leap:kitWinStart('2028-03-01',2)}))" % (json.dumps(cases), json.dumps(days), json.dumps(values)))
        self.assertEqual(page["sums"], [hs.window_total(days, n, "2026-11-27") for n in cases])
        self.assertEqual(page["parsed"], [hs.window_days(v) for v in values])
        self.assertEqual(page["leap"], "2028-02-29")

    def test_view_preferences_never_become_text_to_paste(self):
        if not NODE:
            self.skipTest("Node.js is not installed; the page's settings code runs only in a browser here")
        prefs = [list(p) for p in hs.VIEW_PREFERENCES]
        page = self.run_page("""
process.stdout.write(JSON.stringify({view:KIT_VIEW,file:%s.map(p=>kitPrefRoute(p[0],p[1],false)),live:%s.map(p=>kitPrefRoute(p[0],p[1],true)),
kit:kitPrefRoute("Data and privacy","Read tokens from Codex",false),paste:typeof kitPasteText}))""" % (json.dumps(prefs), json.dumps(prefs)))
        self.assertEqual(page["view"], ["%s|%s" % p for p in hs.VIEW_PREFERENCES])
        self.assertEqual(set(page["file"]), {"browser"})
        self.assertEqual(set(page["live"]), {"service"})
        # Without the service a kit setting is off; there is no text to paste anywhere.
        self.assertEqual(page["kit"], "off")
        self.assertEqual(page["paste"], "undefined")

    def test_model_choices_and_difference_counts(self):
        if not NODE:
            self.skipTest("Node.js is not installed; the page's settings code runs only in a browser here")
        models = hs.model_lists()["claude"]
        page = self.run_page("""var M=%s;
process.stdout.write(JSON.stringify({c:["","host default","auto","opus latest","claude-fable-5-2","claude-opus-9-1","gpt-6"].map(v=>kitModelChoice(v,M)),
d:kitDiffCount([[" ","a"],["-","b"],["+","B"],["+","new"],[" ","c"],["-","gone"]])}))""" % json.dumps(models))
        types = [(c["type"], c.get("known")) for c in page["c"]]
        # The assistant's own setting, its own choice, a family, a pin, then two other names: one of Claude's form, one not.
        self.assertEqual(types, [("host", None), ("host", None), ("auto", None), ("family", None), ("pin", None), ("other", True), ("other", False)])
        self.assertEqual(page["c"][3]["name"], "Opus")
        self.assertEqual(page["d"], {"added": 1, "removed": 1, "changed": 1})


class TestTwoSettingsAndTasks(HubWrites):
    def test_the_project_header_has_its_own_settings_and_no_records_language_control(self):
        html = (self.profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        view = re.search(r'<template data-project="%s"[^>]*>(.*?)</template>' % re.escape(self.key), html, re.S).group(1)
        header = re.search(r'<header class="phead">(.*?)</header>', view, re.S).group(1)
        self.assertIn('<button type="button" class="psetbtn" data-psettings aria-haspopup="dialog">Project settings</button>', header)
        self.assertNotIn("Next action", header)
        self.assertNotIn("data-plang", view)
        self.assertRegex(view, r'<div data-pset hidden data-pid="lang-demo-2026-11-27" data-have="en" data-want="en" data-folder="[^"]+" data-listed="0">')
        # The hub settings stay behind the gear, with their own dialog; project settings open in another.
        self.assertIn('id="kit-gear"', html)
        self.assertIn('<div id="kit-psettings" class="sp-ov" hidden></div>', html)
        # Every figure that counts over time can show another window, by the figures on home and on the project.
        home = re.search(r'<div id="home">(.*?)<div id="pview"', html, re.S).group(1)
        self.assertEqual(len(re.findall(r'data-wctl="home"', home)), 1)
        self.assertIn('data-wctl="project"', view)

    def test_the_plans_tab_holds_every_task_with_the_next_action_on_top(self):
        html = (self.profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        view = re.search(r'<template data-project="%s"[^>]*>(.*?)</template>' % re.escape(self.key), html, re.S).group(1)
        self.assertIn('data-tabgroup="proj" data-default="plans"', view)
        self.assertNotIn('id="proj-tab-tasks"', view)
        plans = re.search(r'id="proj-panel-plans"[^>]*>(.*?)</section><section class="tabpanel', view, re.S).group(1)
        self.assertRegex(plans, r'^<h2 class="ph">Plans</h2><p class="tnext pnext"><span class="lb">Next action</span> <span[^>]*>Render both\.</span></p>')
        # Each task of the status record is a row of exactly one plan, and opens to its details.
        for title in ("Measure the sample", "Write the summary", "Order clay", "Check the clay"):
            self.assertEqual(len(re.findall(r'class="xt" aria-expanded="false" title="%s">%s</button>' % (title, title), plans)), 1, title)
        self.assertEqual(len(re.findall(r'<tr class="xr xm" data-card data-tags="[^"]*" data-entry="e[0-9a-f]{10}">', plans)), 4)
        self.assertRegex(plans, r'<tr class="xd" hidden><td class="xdl" colspan="2"></td><td class="xdm"><p[^>]*>Confirm the tolerance</p>')


class TestInstructionCatalogue(unittest.TestCase):
    def test_every_kit_paragraph_has_a_title_summary_and_category(self):
        english = (ROOT / "languages" / "en.md").read_text(encoding="utf-8").split("\n## Interface\n", 1)[1]
        interface = set(re.findall(r"^- (.+?) = ", english, re.M))
        for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md"):
            text = (KIT_GLOBAL / name).read_text(encoding="utf-8")
            for item in hs.instruction_items(text, text):
                with self.subTest(file=name, key=item["key"]):
                    self.assertNotEqual(item["cat"], "own")
                    self.assertIn(item["cat"], hs.INSTRUCTION_CATEGORIES)
                    self.assertIn("instr " + item["item"], interface)
                    self.assertIn("instr %s summary" % item["item"], interface)
                    self.assertIn("instr cat " + item["cat"], interface)

    def test_a_changed_paragraph_keeps_its_place_and_an_added_one_is_your_own(self):
        text = (KIT_GLOBAL / "CLAUDE.md").read_text(encoding="utf-8")
        mine = text.replace("**Your language.** Say everything", "**Your language.** Speak plainly and say everything") + "\nAlways answer in haiku.\n"
        items = {it["key"]: it for it in hs.instruction_items(mine, text)}
        changed = next(it for it in items.values() if it["status"] == "changed")
        self.assertEqual((changed["item"], changed["cat"]), ("language", "language"))
        added = next(it for it in items.values() if it["status"] == "added")
        self.assertEqual((added["item"], added["cat"]), ("", "own"))


if __name__ == "__main__":
    unittest.main()
