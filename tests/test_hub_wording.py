# ABOUTME: Checks the words the kit hub shows: field names keep their capitals, journal links, list separators per
# ABOUTME: language, one form for dates and roles, plain names for plans and projects, and texts that depend on a shortcut.

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_hub_languages import HubRun, views
from test_hub_scripts import interface_text, set_interface
from test_language_tracker import load_tracker, pack_words, write_project

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
SCRIPTS = TRACKER / "templates" / "scripts"
NODE = shutil.which("node")
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402


def core(script, name):
    return re.search(r"/\*%s\*/(.*?)/\*/%s\*/" % (name, name), (SCRIPTS / script).read_text(encoding="utf-8"), re.S).group(1)


def translator(code):
    """JavaScript for kitT over the interface pack of code, with English for a key the pack lacks."""
    words = pack_words(interface_text("en"))
    words.update(pack_words(interface_text(code)))
    return ("var KIT_WORDS=%s;function kitT(k,a){var s=KIT_WORDS[k]||k;return s.replace(/\\{(\\w+)\\}/g,"
            "function(m,x){return a&&x in a?String(a[x]):m})}\n" % json.dumps(words, ensure_ascii=False))


class NodeCase(unittest.TestCase):
    def run_js(self, source):
        if not NODE:
            self.skipTest("Node.js is not installed; the page's code runs only in a browser here")
        box = tempfile.TemporaryDirectory(prefix="builder-wording-js-")
        self.addCleanup(box.cleanup)
        path = Path(box.name) / "run.js"
        path.write_text(source, encoding="utf-8")
        out = subprocess.run([NODE, str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)


class TestTrackerWords(unittest.TestCase):
    """The tracker's own helpers, called directly."""

    @classmethod
    def setUpClass(cls):
        cls.trail = load_tracker()

    def test_a_field_name_keeps_its_capitals_unless_it_is_all_capitals(self):
        sentence = self.trail.sentence
        self.assertEqual([sentence(w) for w in ("WHY", "SCHLAGWÖRTER", "Nächster Schritt", "Next action", "Files/assets")],
                         ["Why", "Schlagwörter", "Nächster Schritt", "Next action", "Files/assets"])

    def test_a_worked_line_shows_its_date_and_role_the_way_the_hub_does(self):
        html = self.trail.worked_html("2026-12-02 Amber Finch (orchestrator)", {"orchestrator": "ROLE"})
        self.assertIn('<time data-ts="2026-12-02T12:00:00" data-day="2026-12-02"', html)
        self.assertIn('<span translate="no">Amber Finch</span> (ROLE)', html)
        self.assertNotIn("orchestrator", html)
        # A line in another form is shown as written, escaped.
        self.assertEqual(self.trail.worked_html("Amber <Finch>", {}), "Amber &lt;Finch&gt;")

    def test_a_trail_map_date_is_named_by_the_page_script(self):
        from datetime import datetime
        day = self.trail.map_day(datetime(2026, 11, 20, 15, 0).timestamp())
        self.assertTrue(day.startswith('<tspan data-ts="2026-11-20T12:00:00" data-day="2026-11-20">'), day)
        self.assertNotIn("20.11.26", day)
        self.assertIn('tspan[data-ts]', (SCRIPTS / "core.js").read_text(encoding="utf-8"))


class TestRenderedWords(HubRun):
    """A small English project rendered by the installed tracker."""

    def project(self, interface="en"):
        set_interface(self.profile, interface)
        root = self.sandbox / "kiln"
        write_project(root, {})
        stats, html = self.render(root)
        return html, views(html)[stats["key"]]

    def test_a_journal_link_is_shown_as_a_link(self):
        _html, view = self.project()
        self.assertNotIn("[Notes](", view)
        self.assertRegex(view, r'<a [^>]*href="[^"]*notes\.md"[^>]*>Notes</a>')

    def test_an_info_popup_says_where_its_records_are_kept_on_a_second_line(self):
        _html, view = self.project()
        self.assertRegex(view, r'<br><span class="ikept">Kept in <code translate="no">docs/DECISIONS\.md</code>\.</span>')
        self.assertIn("Kept in <code translate=\"no\">docs/DECISIONS.md</code> and <code translate=\"no\">docs/STATUS.md</code>.", view)
        self.assertNotIn("{file}", view)

    def test_the_trail_map_dates_and_the_index_rows(self):
        html, view = self.project()
        self.assertIn("<tspan data-ts=", view)
        index = json.loads(re.search(r'<script type="application/json" id="kit-index">(.*?)</script>', html, re.S).group(1))
        row = index["p"][0]
        # [key, name, records language, folder]: Settings, Projects finds a project's name by its folder.
        self.assertEqual(len(row), 4)
        self.assertEqual((row[1], Path(row[3]).name), ("Language demo", "kiln"))

    def test_the_antigravity_note_shows_only_when_the_kit_is_on_for_it(self):
        # The page also carries every interface string for its scripts, so the note is looked for where it is shown.
        note = '<p class="empty">Antigravity app conversations are not counted yet'
        html, _view = self.project()
        self.assertNotIn(note, html)
        (self.profile / ".gemini").mkdir()
        (self.profile / ".gemini" / "GEMINI.md").write_text("# Builder Kit\n\nKit version 3.0.1\n", encoding="utf-8")
        html, _view = self.project()
        self.assertIn(note, html)
        self.assertNotIn("agy logs", html)

    def test_list_parts_are_joined_with_the_separator_of_the_language(self):
        html, _view = self.project("ar")
        strip = re.search(r'data-fig="tasks".*?<span class="fsub">(.*?)</span></span>', html, re.S).group(1)
        self.assertIn("، ", strip)
        self.assertNotIn(", ", re.sub(r"<[^>]+>", "", strip))


class TestShortcutRecorded(unittest.TestCase):
    """The settings page and the refusal page point to the Kit hub shortcut only when the installer recorded one."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-wording-shortcut-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        self.paths = hs.Paths(str(self.home), env, str(ROOT / "global"), languages={"en": "English"})
        self.manifest = self.home / ".builder" / hs.hub_kit.MANIFEST_NAME

    def test_the_state_says_whether_a_shortcut_is_there(self):
        self.assertFalse(hs.state(self.paths)["shortcut"])
        shortcut = self.home / "Kit hub.lnk"
        self.manifest.write_text(json.dumps({"shortcut": {"path": str(shortcut), "host": "codex"}}), encoding="utf-8")
        # Recorded, but removed since: the texts must not send the person to it.
        self.assertFalse(hs.state(self.paths)["shortcut"])
        shortcut.write_text("shortcut", encoding="utf-8")
        self.assertTrue(hs.state(self.paths)["shortcut"])
        self.manifest.write_text("not json", encoding="utf-8")
        self.assertFalse(hs.shortcut_recorded(self.paths))

    def test_the_settings_texts_without_a_shortcut_name_the_assistant(self):
        en = pack_words(interface_text("en"))
        for key in ("copy cannot save", "copy cannot save project", "service help"):
            self.assertIn("shortcut", en[key])
            self.assertNotIn("shortcut", en[key + " no shortcut"])
            self.assertIn("ask your assistant to open the Kit hub", en[key + " no shortcut"])
        for key in ("copy cannot save", "copy cannot save project", "service not running", "saving live help"):
            self.assertNotIn("trail.py", en[key])


class TestSettingsTextCore(NodeCase):
    """The settings page's text helpers (settings.js text-core), run under Node with a pack's words."""

    def run_core(self, code, body):
        return self.run_js(translator(code) + core("settings.js", "text-core") + "process.stdout.write(JSON.stringify(" + body + "))")

    def test_plan_names_are_said_in_words_of_the_pack(self):
        labels = ["Free", "Max ($100 a month, 5x Pro)", "Ultra ($200 a month, 10x Pro a week, no 5-hour limit)",
                  "Enterprise ($20 a seat a month plus usage at API rates)", "Google AI Pro trial", "Enterprise (price on request)",
                  "Google AI Pro (paid)", "Odd (something new)"]
        en = self.run_core("en", "%s.map(function(l){return kitPlanLabel(l,kitT)})" % json.dumps(labels))
        self.assertEqual(en, ["Free", "Max ($100 a month, 5 times the Pro allowance)",
                              "Ultra ($200 a month, 10 times the Pro allowance a week, no 5-hour limit)",
                              "Enterprise ($20 per person a month, plus usage paid as you go)", "Google AI Pro trial",
                              "Enterprise (price on request)", "Google AI Pro (paid)", "Odd (something new)"])
        de = self.run_core("de", "%s.map(function(l){return kitPlanLabel(l,kitT)})" % json.dumps(labels[:2]))
        self.assertEqual(de, ["Kostenlos", "Max ($100 im Monat, das 5-Fache des Kontingents von Pro)"])

    def test_lists_use_the_separator_of_the_language(self):
        out = self.run_core("ar", '[kitJoin(["a","b","c"],kitT),kitJoin(["a"],kitT),kitJoin([],kitT)]')
        self.assertEqual(out, ["a، b، c", "a", ""])
        self.assertEqual(self.run_core("zh", 'kitJoin(["a","b"],kitT)'), "a、b")

    def test_a_skipped_answer_shows_as_an_empty_field(self):
        out = self.run_core("en", '["not given","Not given.","  not given ","Designer",""].map(kitBlankAnswer)')
        self.assertEqual(out, [True, True, True, False, False])

    def test_projects_are_listed_by_name_with_id_and_folder_second(self):
        out = self.run_core("en", """[
kitProjectLabel({id:"garden-2026-10-04",folder:"C:\\\\work\\\\garden\\\\"},[["k1","Garden irrigation","en","c:/work/garden"]]),
kitProjectLabel({id:"kiln-2026-01-01",folder:"/elsewhere"},[["kiln-2026-01-01","Kiln","en",""]]),
kitProjectLabel({id:"lost-2026-01-01",folder:"/lost"},[])]""")
        self.assertEqual(out, [{"name": "Garden irrigation", "id": "garden-2026-10-04", "folder": "C:\\work\\garden\\"},
                               {"name": "Kiln", "id": "kiln-2026-01-01", "folder": "/elsewhere"},
                               {"name": "lost-2026-01-01", "id": "", "folder": "/lost"}])

    def test_token_counts_are_offered_only_for_installed_assistants(self):
        out = self.run_core("en", '[kitTokenHosts([{key:"claude"},{key:"grok-desktop"},{key:"grok"}]),kitTokenHosts([])]')
        self.assertEqual(out[0], [["claude", "Claude Code"], ["grok", "Grok Build"]])
        self.assertEqual([k for k, _n in out[1]], ["claude", "codex", "antigravity", "grok"])


class TestSearchSentences(NodeCase):
    def test_a_task_result_reads_as_sentences(self):
        row =["kiln", "task", "", "find/1", "Replace the relay", "\x1f".join(
            ["the third relay sticks", "blocked", "waiting for the board", "P0", "Watering"]), "", ""]
        plain = ["kiln", "decision", "", "D1", "Keep it", "Because", "", ""]
        out = self.run_js(translator("en") + core("search.js", "search-core") +
                          "process.stdout.write(JSON.stringify([kitRowText(%s),kitRowText(%s)]))" % (json.dumps(row), json.dumps(plain)))
        self.assertEqual(out, ["The third relay sticks. Blocked: waiting for the board. Priority P0. Plan: Watering.", "Because"])


if __name__ == "__main__":
    unittest.main()
