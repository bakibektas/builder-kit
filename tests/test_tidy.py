# ABOUTME: Tests the compaction mechanics: the per-turn count that tells the orchestrator a compaction is due,
# ABOUTME: and trail.py tidy-check, which proves checks 1, 2, 5, 6 and 8 of the tidy-records skill on real records.

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_language_tracker import load_tracker

ROOT = Path(__file__).resolve().parents[1]
TRAIL = ROOT / "tracker" / "trail.py"
BAKERY = Path(__file__).resolve().parent / "fixtures" / "tidy-bakery"
FOUR = ("DECISIONS.md", "LESSONS.md", "decisions-archive.md", "lessons-archive.md")


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-tidy-")
        self.addCleanup(tmp.cleanup)
        self.sandbox = Path(tmp.name).resolve()
        self.trail = load_tracker()
        self.trail.HOME = str(self.sandbox / "home")
        self.trail.configure_host("claude")
        self.trail.HOST_HOME = str(self.sandbox / "home" / ".claude")
        self.trail.STATE = str(self.sandbox / "state")

    def project(self, side, name=None):
        """A copy of the bakery's records as they were before or after its compaction, as a registered project."""
        root = self.sandbox / (name or side)
        docs = root / "docs"
        docs.mkdir(parents=True)
        for f in (BAKERY / side).iterdir():
            text = f.read_text(encoding="utf-8")
            if f.name == "STATUS.md":
                text = text.replace("{root}", str(root))
            (docs / f.name).write_text(text, encoding="utf-8", newline="\n")
        return root

    def edit(self, root, name, old, new):
        path = root / "docs" / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")

    def reply(self, host, event, data, st):
        return self.trail.hook_reply(host, event, data, False, st)


def context(out):
    if out is None:
        return ""
    if "injectSteps" in out:
        return " ".join(s["systemMessage"]["systemMessage"] for s in out["injectSteps"])
    return (out.get("hookSpecificOutput") or {}).get("additionalContext", "")


class TestCount(Base):
    def test_batch_review_and_rulings_since_the_consistency_check_make_tidy_due(self):
        root = self.project("after")
        path = root / "docs" / "DECISIONS.md"
        path.write_text("2026-12-01 | agent-decision | Batch review: D1-D10 | WHY: checked\n"
                        "2026-11-30 | agent-decision | Tidy: finished | WHY: tidy\n", encoding="utf-8")
        self.assertIn("batch review", context(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {})))
        path.write_text("2026-12-01 | agent-decision | Tidy: finished | WHY: tidy\n" +
                        "2026-11-30 | user-request | A ruling | WHY: checked\n" * 10 +
                        "2026-11-29 | agent-decision | Consistency check: checked | WHY: consistency\n", encoding="utf-8")
        self.assertIn("10 user rulings since the last Consistency check",
                      context(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {})))

    def test_both_lesson_counts_recognize_the_same_multiline_tidy_mark(self):
        text = "### First lesson: 2026-12-01\n\n<!-- TIDY-MARK\n2026-11-30 -->\n\n### Earlier lesson: 2026-11-29\n"
        lessons, index = self.trail.lesson_entries(text)
        self.assertEqual(len(lessons), 2)
        self.assertEqual(index, 1)
        self.assertEqual(self.trail.new_lessons(text, 2), 1)

    def test_record_and_filename_text_cannot_supply_interface_markers(self):
        root = self.project("after")
        marks = "".join(chr(n) for n in range(0xe000, 0xe005))
        path = root / "docs" / "LESSONS.md"
        path.write_text("before " + marks + " after\n", encoding="utf-8")
        self.assertEqual(self.trail.read_record(root, "LESSONS.md"), "before  after\n")
        self.assertEqual(self.trail.nfc("file" + marks + ".md"), "file.md")
    def test_before_the_compaction_the_orchestrator_is_told_once_in_one_line(self):
        root = self.project("before")
        for host in ("claude", "codex"):
            with self.subTest(host=host):
                st = {}
                text = context(self.reply(host, "UserPromptSubmit", {"cwd": str(root), "session_id": "s"}, st))
                self.assertNotIn("\n", text)
                for words in ("16 decisions and user rulings", "11 lessons", "docs/DECISIONS.md", "docs/LESSONS.md",
                              "Compact decisions", "tidy-records", "helper"):
                    self.assertIn(words, text)
                self.assertIsNone(self.reply(host, "UserPromptSubmit", {"cwd": str(root), "session_id": "s"}, st))

    def test_helpers_and_reviewers_never_get_it(self):
        root = self.project("before")
        for host, kind in (("claude", "builder-helper"), ("codex", "builder_reviewer"), ("codex", "worker")):
            with self.subTest(host=host, kind=kind):
                data = {"cwd": str(root), "session_id": "s", "agent_id": "a1", "agent_type": kind}
                self.assertIsNone(self.reply(host, "UserPromptSubmit", data, {}))

    def test_antigravity_hears_it_before_the_next_model_call_once(self):
        root = self.project("before")
        st = {}
        text = context(self.reply("antigravity", "PreInvocation", {"cwd": str(root)}, st))
        self.assertIn("tidy-records", text)
        self.assertIn("orchestrator", text)
        self.assertNotIn("tidy-records", context(self.reply("antigravity", "PreInvocation", {"cwd": str(root)}, st)))

    def test_after_the_compaction_it_is_silent_until_ten_new_entries(self):
        root = self.project("after")
        self.assertIsNone(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {}))
        mark = "2026-11-30 | agent-decision | Tidy:"
        lines = "".join("2026-12-%02d | agent-decision | D%d: Rule %d | WHY: test | TAGS: code\n" % (n, 13 + n, n)
                        for n in range(9, 0, -1))
        self.edit(root, "DECISIONS.md", mark, lines + mark)
        self.assertIsNone(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {}))
        self.edit(root, "DECISIONS.md", lines, "2026-12-10 | user-request | No pop-ups | WHY: the owner says so\n" + lines)
        text = context(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {}))
        self.assertIn("10 decisions and user rulings", text)
        self.assertNotIn("lessons", text.split("by the tidy-records")[0].split("due:")[1])

    def test_ten_lessons_above_the_mark_a_long_record_or_an_open_task_make_it_due(self):
        mark = "<!-- tidy-mark 2026-11-30"
        root = self.project("after", "lessons")
        block = "### Lesson %d: 2026-12-01\n- **Context:** c\n- **What failed:** n/a\n- **What worked:** w\n- **Mitigation:** m\n- **Tags:** code\n\n"
        self.edit(root, "LESSONS.md", mark, "".join(block % n for n in range(10)) + mark)
        self.assertIn("10 lessons", context(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {})))
        root = self.project("after", "long")
        path = root / "docs" / "DECISIONS.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n" * 1000, encoding="utf-8", newline="\n")
        self.assertIn("passed 1,000 lines", context(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {})))
        root = self.project("after", "task")
        self.edit(root, "STATUS.md", "- [x] [P1] [plan: Maintenance] Compact decisions and lessons",
                  "- [ ] [P2] [plan: Maintenance] Compact lessons: asked (todo; owner: none)\n"
                  "- [x] [P1] [plan: Maintenance] Compact decisions and lessons")
        text = context(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {}))
        self.assertIn("is open", text)
        self.assertIn("Compact lessons", text)

    def test_the_counts_in_the_preference_are_the_ones_the_hook_uses(self):
        home = Path(self.trail.HOST_HOME)
        home.mkdir(parents=True, exist_ok=True)
        (home / "CLAUDE.md").write_text(
            "<!-- PERSONALIZE: example -->\n"
            "- Decision review: every 15, no blind reviewer\n"
            "- Lesson compaction: every 12\n"
            "<!-- /PERSONALIZE -->\n", encoding="utf-8")
        root = self.project("after", "counted")
        mark = "2026-11-30 | agent-decision | Tidy:"
        ten = "".join("2026-12-%02d | agent-decision | D%d: Rule %d | WHY: test | TAGS: code\n" % (n, 30 + n, n)
                      for n in range(10, 0, -1))
        self.edit(root, "DECISIONS.md", mark, ten + mark)
        self.assertIsNone(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {}))
        extra = "".join("2026-12-%02d | agent-decision | D%d: More %d | WHY: test | TAGS: code\n" % (n, 50 + n, n)
                        for n in range(5, 0, -1))
        self.edit(root, "DECISIONS.md", ten, extra + ten)
        self.assertIn("15 decisions and user rulings", context(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {})))
        root = self.project("after", "lessons-counted")
        block = ("### Lesson %d: 2026-12-01\n- **Context:** c\n- **What failed:** n/a\n"
                 "- **What worked:** w\n- **Mitigation:** m\n- **Tags:** code\n\n")
        lmark = "<!-- tidy-mark 2026-11-30"
        self.edit(root, "LESSONS.md", lmark, "".join(block % n for n in range(10)) + lmark)
        self.assertIsNone(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {}))
        self.edit(root, "LESSONS.md", "### Lesson 0:", "".join(block % n for n in range(10, 12)) + "### Lesson 0:")
        self.assertIn("12 lessons", context(self.reply("claude", "UserPromptSubmit", {"cwd": str(root)}, {})))
        ledger = self.trail.decision_ledger(root)
        self.assertEqual(self.trail.batch_maint(root, ledger, "every 15, no blind reviewer")["at"], 15)
        self.assertEqual(self.trail.batch_maint(root, ledger, self.trail.REVIEW_BLIND)["at"], 10)

    def test_outside_a_project_nothing_is_said(self):
        (self.sandbox / "elsewhere").mkdir()
        self.assertIsNone(self.reply("claude", "UserPromptSubmit", {"cwd": str(self.sandbox / "elsewhere")}, {}))


class TestCheck(Base):
    def run_check(self, *args):
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.sandbox / "cfg"), PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, str(TRAIL), "tidy-check", *[str(a) for a in args]], capture_output=True,
                              text=True, encoding="utf-8", env=env, timeout=120)

    def test_the_bakery_compaction_passes_every_check(self):
        root = self.project("after")
        out = self.run_check(root, "--before", BAKERY / "before")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        for row in ("| 1 Nothing lost | yes |", "| 2 Every number | yes |", "| 5 User rulings | yes |",
                    "| 6 Open work | yes |", "| 8 Format | yes |"):
            self.assertIn(row, out.stdout)
        self.assertIn("6 decisions and 5 lessons left the records", out.stdout)

    def assert_fails(self, root, check, *words):
        out = self.run_check(root, "--before", BAKERY / "before")
        self.assertEqual(out.returncode, 3, out.stdout + out.stderr)
        self.assertIn("| %s | no |" % check, out.stdout)
        for w in words:
            self.assertIn(w, out.stdout)
        return out

    def test_a_lost_or_changed_archive_copy_fails_check_1(self):
        root = self.project("after", "lost")
        self.edit(root, "decisions-archive.md", "2026-11-06 | agent-decision | D4: Export the menu CSV with semicolons | WHY: German Excel opens semicolon files with a double click | TAGS: data\n", "")
        self.assert_fails(root, "1 Nothing lost", "D4: Export the menu CSV")
        root = self.project("after", "changed")
        self.edit(root, "lessons-archive.md", "arrived after two minutes", "arrived after three minutes")
        self.assert_fails(root, "1 Nothing lost", "Test the contact form from a phone on mobile data")

    def test_a_number_nobody_names_fails_check_2(self):
        root = self.project("after", "number")
        self.edit(root, "DECISIONS.md", " | REVISES: D9", "")
        self.assert_fails(root, "2 Every number", "D9")

    def test_a_reworded_user_ruling_fails_check_5_but_an_added_tag_does_not(self):
        root = self.project("after", "ruling")
        self.edit(root, "DECISIONS.md", "No cookie banner and no tracking of any kind", "No cookie banner and no tracking")
        self.assert_fails(root, "5 User rulings", "No cookie banner")

    def test_a_changed_open_entry_fails_check_6_but_a_tag_does_not(self):
        root = self.project("after", "open")
        self.edit(root, "DECISIONS.md", "D12: Add an allergen filter to the menu page", "D12: Add a filter to the menu page")
        self.assert_fails(root, "6 Open work", "D12")
        root = self.project("after", "recent")
        self.edit(root, "LESSONS.md", "- **Tags:** code, netlify, deploy", "- **Tags:** code, deploy")
        self.assertEqual(self.run_check(root, "--before", BAKERY / "before").returncode, 0)
        self.edit(root, "LESSONS.md", "Setting NODE_VERSION in netlify.toml.", "Setting the version.")
        self.assert_fails(root, "6 Open work", "Pin the Node version")

    def test_a_line_tools_cannot_read_fails_check_8(self):
        root = self.project("after", "format")
        self.edit(root, "DECISIONS.md", "D13: Netlify builds with Node 22 | WHY:", "D13: Netlify builds with Node 22 because")
        self.assert_fails(root, "8 Format", "D13")

    def test_save_keeps_the_four_records_for_the_check(self):
        root = self.project("before", "saved")
        folder = self.sandbox / "kept"
        out = self.run_check(root, "--save", folder)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["DECISIONS.md", "LESSONS.md"])
        self.assertEqual((folder / "DECISIONS.md").read_bytes(), (root / "docs" / "DECISIONS.md").read_bytes())
        self.assertIn(str(folder).replace("\\", "/"), out.stdout.replace("\\", "/"))
        # Without a folder, the copy goes to the kit's own state, and the check finds it there by itself.
        out = self.run_check(root, "--save")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn(str(self.sandbox / "cfg").replace("\\", "/"), out.stdout.replace("\\", "/"))
        out = self.run_check(root)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("0 decisions and 0 lessons left the records", out.stdout)

    def test_a_folder_that_is_not_a_project_or_no_before_copy_exits_1(self):
        (self.sandbox / "empty").mkdir()
        self.assertEqual(self.run_check(self.sandbox / "empty", "--before", BAKERY / "before").returncode, 1)
        root = self.project("after", "nobefore")
        out = self.run_check(root)
        self.assertEqual(out.returncode, 1)
        self.assertIn("--save", out.stdout + out.stderr)


class TestSkill(unittest.TestCase):
    def test_the_skill_saves_first_runs_the_check_and_the_reviewer_runs_it_again(self):
        text = (ROOT / "skills" / "tidy-records" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("tidy-check <project folder> --save", text)
        self.assertIn("tidy-check <project folder>", text.split("9. **Check.**", 1)[1].split("10.", 1)[0])
        self.assertIn("re-runs `trail.py tidy-check", text)


if __name__ == "__main__":
    unittest.main()
