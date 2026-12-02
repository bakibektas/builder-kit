# ABOUTME: Tests which Settings pages and Instructions rows a kit text change notice concerns, running the page's code.
# ABOUTME: Also checks that the side menu and the instruction rows show the change icon, linking to the review.

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS_JS = ROOT / "tracker" / "templates" / "scripts" / "settings.js"
NODE = shutil.which("node")

ENTRY = "C:/h/.claude/builder-kit-entry.md"
APPROVED = "# Builder Kit instructions\n\n**Your role first.** Read it.\n\n**Before your first edit.** Read the protocol.\n"
ITEMS = [
    {"id": "claude:skill:checkpoint", "kind": "skills", "host": "claude", "key": "C:/h/.claude/skills/checkpoint/SKILL.md"},
    {"id": "claude:skill:review-task", "kind": "roles", "host": "claude", "key": "C:/h/.claude/skills/review-task/SKILL.md"},
    {"id": "claude:role:builder-helper.md", "kind": "roles", "host": "claude", "key": "C:/h/.claude/agents/builder-helper.md"},
    {"id": "codex:hooks:hooks.json", "kind": "hooks", "host": "codex", "key": "C:/h/.codex/hooks.json"},
    {"id": "claude:language:de", "kind": "language", "host": "claude", "key": "C:/h/.claude/builder-languages/de.md"},
    {"id": "claude:entry:builder-kit-entry.md", "kind": "core", "host": "claude", "key": ENTRY, "approved": APPROVED},
    {"id": "theme:default:theme.css", "kind": "theme", "host": "claude", "key": "C:/h/.builder/themes/default/theme.css"},
]
COPIES = [
    {"id": "kit:skill:checkpoint:", "kind": "kit", "key": "",
     "copies": {"claude": {"path": "C:\\h\\.claude\\skills\\checkpoint\\SKILL.md", "text": "x"},
                "codex": {"path": "C:/h/.agents/skills/checkpoint/SKILL.md", "text": "x"}}},
    {"id": "core:your role first", "kind": "core", "key": "your role first",
     "copies": {"claude": {"path": ENTRY, "text": "**Your role first.** Read it."}}},
    {"id": "core:before your first edit", "kind": "core", "key": "before your first edit",
     "copies": {"claude": {"path": ENTRY, "tref": "t1"}}},
    {"id": "kit:hooks:", "kind": "kit", "key": "", "copies": {"codex": {"path": "C:/h/.codex/hooks.json", "text": "{}"}}},
]
TEXTS = {"t1": "**Before your first edit.** Read the protocol and   the status."}


class TestNoticeMapping(unittest.TestCase):
    def run_page(self, code):
        if not NODE:
            self.skipTest("Node.js is not installed; the page's settings code runs only in a browser here")
        script = SETTINGS_JS.read_text(encoding="utf-8")
        core = re.search(r"/\*prefs-core\*/(.*?)/\*/prefs-core\*/", script, re.S).group(1)
        with tempfile.TemporaryDirectory(prefix="builder-notice-") as tmp:
            runner = Path(tmp) / "page.js"
            runner.write_text("var ITEMS=%s,COPIES=%s,TEXTS=%s;\n%s\n%s" % (json.dumps(ITEMS), json.dumps(COPIES), json.dumps(TEXTS), core, code),
                              encoding="utf-8")
            out = subprocess.run([NODE, str(runner)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_each_kind_of_change_concerns_its_pages_and_every_change_kit_setup(self):
        pages = self.run_page("process.stdout.write(JSON.stringify(ITEMS.map(kitNoticePages)))")
        self.assertEqual(pages, [["skills", "setup"], ["skills", "setup"], ["assistants", "setup"],
                                 ["hooks", "setup"], ["instructions", "setup"], ["instructions", "setup"],
                                 ["appearance", "setup"]])

    def test_the_side_menu_counts_the_changes_of_each_page(self):
        counts = self.run_page("process.stdout.write(JSON.stringify(kitNoticeCounts(ITEMS)))")
        self.assertEqual(counts, {"skills": 2, "assistants": 1, "hooks": 1, "instructions": 2, "appearance": 1, "setup": 7})
        self.assertEqual(self.run_page("process.stdout.write(JSON.stringify(kitNoticeCounts([])))"), {})

    def test_an_instruction_row_concerns_the_changes_of_its_file_and_of_its_own_paragraph(self):
        # The changed paragraph is the only global paragraph on Instructions. The skill and the hook belong to their pages.
        rows = self.run_page("process.stdout.write(JSON.stringify(kitNoticeRows(ITEMS,COPIES,"
                             "function(c){return c.tref?TEXTS[c.tref]:c.text})))")
        self.assertEqual(rows, {"core:before your first edit": ["claude:entry:builder-kit-entry.md"]})
        skills = self.run_page("process.stdout.write(JSON.stringify(kitNoticeRows(ITEMS,COPIES,"
                               "function(c){return c.tref?TEXTS[c.tref]:c.text},'skills')))")
        self.assertEqual(skills, {"kit:skill:checkpoint:": ["claude:skill:checkpoint"]})
        hooks = self.run_page("process.stdout.write(JSON.stringify(kitNoticeRows(ITEMS,COPIES,"
                              "function(c){return c.tref?TEXTS[c.tref]:c.text},'hooks')))")
        self.assertEqual(hooks, {"kit:hooks:": ["codex:hooks:hooks.json"]})


class TestNoticeIcons(unittest.TestCase):
    def test_every_side_menu_item_carries_a_change_icon_place_and_rows_link_to_the_review(self):
        js = SETTINGS_JS.read_text(encoding="utf-8")
        # Every side menu item has a place for the icon, filled with that page's own count.
        self.assertTrue('a.appendChild(el("span","nbadge"))' in js)
        self.assertTrue("var per=kitNoticeCounts((st.integrity||{}).items)" in js)
        link = re.search(r"function noticeLink\(id\)\{(.*?)return a\}", js, re.S).group(1)
        self.assertTrue('a.href="#settings/setup"' in link)
        self.assertTrue('kitT("changes to review in setup"' in link)
        self.assertTrue("noticeOpen[x]=true" in link)
        row = re.search(r"function instRow\([^)]*\)\{.*?\n(?=function )", js, re.S).group(0)
        self.assertTrue("noticeLink(e.id)" in row)
        self.assertTrue("kitNoticeRows((st.integrity||{}).items,copies,copyText,page)" in js)
