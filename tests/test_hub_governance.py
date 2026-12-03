# ABOUTME: Tests the task governance in the kit hub: the review state, review findings from the journal, and warnings.
# ABOUTME: Covers done tasks without a passed review, helpers without a task in their brief, and the task rules rail.

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_hub_rework import KIT_GLOBAL, HubWrites, hs
from test_hub_round2 import panel, project_view
from test_hub_round3 import PLANS, status_text
from test_hub_service import Home
from test_language_tracker import load_tracker

TASKS = """## Tasks

- [ ] [P1] [plan: Launch the shop] Build the cart: Customers need it (review; owner: Test Session)
  - Accept: Adds and removes items
  - Review: requested
  - Worked: 2026-11-20 Test Session (orchestrator)
  - Worked: 2026-11-21 Quick Fox (helper)
- [x] [P2] [plan: Launch the shop] Write the terms: Required by law (done 2026-11-10)
  - Accept: Covers refunds
  - Review: passed by Calm Owl, 2026-11-11
- [x] [P2] [plan: Launch the shop] Pick a font: Brand look (done 2026-11-12)
  - Review: requested
- [ ] [P2] [plan: Launch the shop] Plan the photos: Needed for the shop (todo)
"""

REVIEW_ENTRY = """
### 2026-11-11: Review: Write the terms, Calm Owl
- **Task:** Launch the shop / Write the terms, Calm Owl (reviewer)
- **Result:** passed
- **Findings:**
  - Covers refunds: met, section 4 of terms.md says how refunds work.
"""


def transcript(folder, content):
    """A helper's log whose first line is the brief, in the shape Claude Code writes it."""
    path = Path(folder) / "agent-a1.jsonl"
    path.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n"
                    + json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "ok"}]}}) + "\n",
                    encoding="utf-8")
    return str(path)


class TestReviewState(unittest.TestCase):
    def setUp(self):
        self.trail = load_tracker()
        self.st = self.trail.parse_status(".", "# Status\n\n" + PLANS + TASKS)

    def test_review_is_a_state_of_its_own_and_worked_lines_are_read(self):
        cart, terms, font, photos = self.st["tasks"]
        self.assertEqual([self.trail.task_state(t) for t in self.st["tasks"]], ["review", "done", "done", "todo"])
        self.assertEqual(cart["worked"], ["2026-11-20 Test Session (orchestrator)", "2026-11-21 Quick Fox (helper)"])
        doing = self.trail.parse_status(".", "## Tasks\n\n- [ ] [plan: X] Y: z (doing)\n  - Review: requested\n")["tasks"][0]
        self.assertEqual(self.trail.task_state(doing), "review")
        blocked = self.trail.parse_status(".", "## Tasks\n\n- [ ] [plan: X] Y: z (blocked: no key)\n  - Review: requested\n")["tasks"][0]
        self.assertEqual(self.trail.task_state(blocked), "blocked")

    def test_a_done_task_without_a_passed_review_is_flagged_only_where_the_record_uses_reviews(self):
        self.assertEqual([t["title"] for t in self.trail.unreviewed_done(self.st["tasks"])], ["Pick a font"])
        older = self.trail.parse_status(".", "## Tasks\n\n- [x] [P1] Old work: before reviews (done 2026-01-01)\n")
        self.assertEqual(self.trail.unreviewed_done(older["tasks"]), [])

    def test_the_review_entry_of_a_task_is_found_in_the_journal(self):
        entries = self.trail.parse_records("# Journal\n" + REVIEW_ENTRY + "\n### 2026-11-12: opus, Test Session\n- **Summary:** Wrote the terms.\n")
        found = self.trail.review_entries(entries, "Write the terms")
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]["result"], found[0]["by"]), ("passed", "Calm Owl"))
        self.assertIn("Covers refunds: met", found[0]["findings"])
        self.assertEqual(self.trail.review_entries(entries, "Build the cart"), [])

    def test_findings_written_inside_a_session_entry_that_names_the_task_are_found_too(self):
        entries = self.trail.parse_records("# Journal\n\n### 2026-11-29: haiku, Quiet Anvil\n"
                                           "- **Task:** Shop / Receipt footer, Quiet Anvil (orchestrator)\n"
                                           "- **Summary:** Added the footer.\n"
                                           "- **Review:** Self review. Accept 1 met (line 26). Result: passed.\n")
        (found,) = self.trail.review_entries(entries, "Receipt footer")
        self.assertEqual(found["result"], "passed")
        self.assertIn("Accept 1 met (line 26)", found["findings"])
        unrelated = self.trail.parse_records("# Journal\n\n### 2026-11-29: haiku, Quiet Anvil\n"
                                             "- **Task:** Shop / Receipt footer, Quiet Anvil (orchestrator)\n- **Summary:** Started.\n")
        self.assertEqual(self.trail.review_entries(unrelated, "Receipt footer"), [])

    def test_a_translated_status_word_for_review_reads_back_as_english(self):
        pack = self.trail.parse_pack("# Test (zz)\n\n## Status record\n\n- Tasks = Taskoj\n- review = revizio\n- Worked = Laboris\n", "zz")
        view = self.trail.english_view("## Taskoj\n\n- [ ] [plan: X] Ĉaro: Bezonata (revizio)\n  - Laboris: 2026-11-20 Ana (helper)\n", "STATUS.md", pack)
        (task,) = self.trail.parse_status(".", view)["tasks"]
        self.assertEqual((self.trail.task_state(task), task["worked"]), ("review", ["2026-11-20 Ana (helper)"]))


class TestHelperBrief(unittest.TestCase):
    def setUp(self):
        self.trail = load_tracker()
        temporary = tempfile.TemporaryDirectory(prefix="builder-brief-")
        self.addCleanup(temporary.cleanup)
        self.folder = temporary.name

    def test_the_task_and_role_lines_of_a_brief_are_read_from_the_helpers_log(self):
        path = transcript(self.folder, "Task: Launch the shop / Build the cart\nRole: helper\n\nAccept: Adds and removes items\n")
        self.assertEqual(self.trail.brief_of(path), {"task": "Launch the shop / Build the cart", "role": "helper"})
        blocks = transcript(self.folder, [{"type": "text", "text": "Task: Photos / Shoot the glazes\nRole: reviewer\n"}])
        self.assertEqual(self.trail.brief_of(blocks), {"task": "Photos / Shoot the glazes", "role": "reviewer"})
        bare = transcript(self.folder, "Look around the code and tell me what you find.")
        self.assertEqual(self.trail.brief_of(bare), {"task": "", "role": ""})

    def test_helpers_without_a_task_are_counted_and_older_entries_are_left_alone(self):
        entries = [{"kind": "helper", "brief": {"task": "", "role": ""}}, {"kind": "helper", "brief": {"task": "A / B", "role": "helper"}},
                   {"kind": "helper"}, {"kind": "turn"}]
        self.assertEqual(len(self.trail.helpers_without_task(entries)), 1)


class TestGovernanceInTheHub(HubWrites):
    def setUp(self):
        super().setUp()
        self.status.write_text(status_text(self.status.read_text(encoding="utf-8"), PLANS, TASKS), encoding="utf-8")
        journal = self.status.parent / "JOURNAL.md"
        journal.write_text(journal.read_text(encoding="utf-8") + REVIEW_ENTRY, encoding="utf-8")
        self.html = self.render()
        self.view = project_view(self.html, self.key)
        self.plans = panel(self.view, "proj", "plans")
        self.launch = re.search(r'<details class="plan [^"]*" data-plan="launch the shop">(.*?)</details>', self.plans, re.S).group(1)

    def row(self, title):
        return re.search(r'<tr class="xr xm[^"]*" data-card data-tags="[^"]*"[^>]*>(?:(?!</tr>).)*%s.*?</tr><tr class="xd" hidden>.*?</tr>' % re.escape(title),
                         self.launch, re.S).group(0)

    def test_the_review_state_has_its_word_its_chip_and_its_count(self):
        self.assertIn('<span class="st st-review">In review</span>', self.row("Build the cart"))
        self.assertIn('data-tags="open|review"', self.row("Build the cart"))
        chips = dict(re.findall(r'data-tag="([a-z]+)" aria-pressed="(?:true|false)"[^>]*>[^<]*<span class="cnt">(\d+)</span>', self.launch))
        self.assertEqual((chips["review"], chips["open"], chips["done"]), ("1", "2", "2"))
        summary = re.search(r"<summary>(.*?)</summary>", self.launch, re.S).group(1)
        self.assertIn("1 in review", summary)

    def test_a_done_task_without_a_passed_review_is_a_warning_in_its_row_and_its_plan(self):
        font = self.row("Pick a font")
        self.assertIn('<tr class="xr xm unrev"', font)
        self.assertIn("Done without a passed review", font)
        self.assertNotIn("Done without a passed review", self.row("Write the terms"))
        summary = re.search(r"<summary>(.*?)</summary>", self.launch, re.S).group(1)
        self.assertIn('<span class="warn">1 done without a passed review</span>', summary)
        self.assertIn("1 done without a passed review", panel(self.view, "proj", "plans").split('<div class="plans">')[0])

    def test_the_review_findings_show_in_the_tasks_details_with_a_link_to_the_journal_entry(self):
        terms = self.row("Write the terms")
        self.assertIn("Review findings", terms)
        self.assertIn("Covers refunds: met, section 4 of terms.md says how refunds work.", terms)
        link = re.search(r'<a href="#project/%s/find/(e[0-9a-f]{10})">' % re.escape(self.key), terms)
        self.assertIsNotNone(link)
        journal = panel(self.view, "proj", "journal")
        self.assertIn('data-entry="%s"' % link.group(1), journal)

    def test_the_worked_lines_list_who_worked_on_the_task(self):
        cart = self.row("Build the cart")
        self.assertIn("Worked on by", cart)
        # The date and the role read as everywhere else in the hub: a date element and the role's interface name.
        self.assertRegex(cart, r'<li><time data-ts="[0-9-]+T12:00:00"[^>]*>[^<]*</time> <span translate="no">Quick Fox</span> \(Helper\)</li>')

    def test_home_counts_tasks_in_review_and_done_tasks_without_a_review(self):
        home = self.html.split("<template", 1)[0]
        tasks_fig = re.search(r'<div class="fig" data-fig="tasks">(.*?)</div>', home, re.S).group(1)
        self.assertIn("1 in review", tasks_fig)
        self.assertIn("1 done without a passed review", tasks_fig)
        self.assertIn('<i class="treview"', home)

    def test_the_render_command_prints_the_warning(self):
        result = subprocess.run([sys.executable, str(self.installed / "trail.py"), "--host", "codex", "render", str(self.root)],
                                cwd=self.sandbox, env=self.env, capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Warning: Pick a font is marked done without a passed review.", result.stdout)
        self.assertNotIn("Write the terms is marked done", result.stdout)


class TestStopNotice(unittest.TestCase):
    def setUp(self):
        self.trail = load_tracker()

    def test_the_stop_hook_says_each_warning_once(self):
        st = {}
        first = self.trail.stop_notice(st, "/p", ["Warning: A is marked done without a passed review."])
        self.assertIn("A is marked done without a passed review", first)
        self.assertIsNone(self.trail.stop_notice(st, "/p", ["Warning: A is marked done without a passed review."]))
        self.assertIsNotNone(self.trail.stop_notice(st, "/p", ["Warning: B is marked done without a passed review."]))
        self.assertIsNone(self.trail.stop_notice(st, "/p", []))


class TestTaskRulesRail(Home):
    def test_the_task_rules_paragraph_is_a_safety_rail_in_every_global_file(self):
        for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md"):
            with self.subTest(file=name):
                text = (KIT_GLOBAL / name).read_text(encoding="utf-8")
                item = next(it for it in hs.instruction_items(text, text) if it["key"].startswith("no task no work"))
                self.assertEqual((item["rail"], item["item"], item["cat"]), ("task rules", "task rules", "safety"))
        self.assertIn("task rules", hs.RAIL_TEXT)

    def test_changing_it_needs_a_confirmation(self):
        w = hs.Writer(self.paths)
        items = hs.state(self.paths)["hosts"][0]["items"]
        rail = next(it for it in items if it["rail"] == "task rules")
        with self.assertRaises(hs.Refused) as cm:
            w.apply({"kind": "item", "host": "claude", "key": rail["key"], "text": "Work however you like."}, hs.state(self.paths)["hashes"])
        self.assertEqual(cm.exception.status, 428)


if __name__ == "__main__":
    unittest.main()
