# ABOUTME: Tests that every task lives inside its plan: the status record's plans list, the plan tag and the Plans tab.
# ABOUTME: Covers plan blocks and older one-line plans, acceptance and review lines, Needs a plan and Maintenance tasks.

import re
import unittest
from pathlib import Path

from test_hub_rework import HubWrites, hs
from test_hub_round2 import panel, project_view
from test_language_tracker import load_tracker

ROOT = Path(__file__).resolve().parents[1]

PLANS = """## Plans

### Launch the shop
- Goal: Open the online shop by March
- Definition: Orders arrive and are paid
- Tags: product, design
- State: active
- Owner: Test Session
- Started: 2026-11-01
- Target: 2026-12-15

### Photos
- Goal: Photograph every glaze
- State: proposed

"""

TASKS = """## Tasks

- [ ] [P1] [plan: Launch the shop] Build the cart: Customers need it (doing; owner: Test Session)
  - Accept: Adds and removes items
  - Accept: Keeps the cart after a reload
  - Review: requested
- [ ] [P2] [plan: Launch the shop] Pick a payment provider: Fees matter (blocked: waiting for quotes)
  - Review: failed by Reviewer, 2026-11-20
- [x] [P2] [plan: Launch the shop] Write the terms: Required by law (done 2026-11-10)
  - Review: passed by Reviewer, 2026-11-11
- [ ] [P2] [epic: Kiln log] Log the firing: Keep the history (todo)
- [ ] [P2] Order clay: Before the next firing (todo)
"""


def status_text(old, plans=PLANS, tasks=TASKS):
    """The fixture's status record with its tasks replaced, and a plans list above them when plans is given."""
    head, rest = old.split("## Tasks", 1)
    tail = rest[rest.index("\n## "):] if "\n## " in rest else ""
    return head + plans + tasks + tail


class TestParsing(unittest.TestCase):
    def setUp(self):
        self.trail = load_tracker()

    def test_plan_blocks_one_line_plans_and_task_lines_are_read(self):
        text = "# Status\n\n" + PLANS + "- Maintenance: Keep the records tidy (paused)\n\n" + TASKS
        st = self.trail.parse_status(".", text)
        self.assertEqual([p["name"] for p in st["plans"]], ["Launch the shop", "Photos", "Maintenance"])
        launch = st["plans"][0]
        self.assertEqual((launch["goal"], launch["definition"], launch["tags"], launch["owner"], launch["started"], launch["target"]),
                         ("Open the online shop by March", "Orders arrive and are paid", "product, design", "Test Session", "2026-11-01", "2026-12-15"))
        self.assertEqual([self.trail.plan_state(p) for p in st["plans"]], ["active", "proposed", "parked"])
        cart, pay, terms, log, clay = st["tasks"]
        self.assertEqual(cart["epic"], "Launch the shop")
        self.assertEqual(cart["accept"], ["Adds and removes items", "Keeps the cart after a reload"])
        self.assertEqual(cart["review"]["state"], "requested")
        self.assertEqual((pay["review"]["state"], pay["review"]["by"], pay["review"]["date"]), ("failed", "Reviewer", "2026-11-20"))
        self.assertEqual(terms["review"]["state"], "passed")
        # An older record tags a task with [epic: Name]; it names the plan the same way.
        self.assertEqual(log["epic"], "Kiln log")
        self.assertEqual((clay["epic"], clay["accept"], clay["review"]), ("", [], None))

    def test_the_template_names_no_plan_and_no_task(self):
        st = self.trail.parse_status(".", (ROOT / "project-template" / "docs" / "STATUS.md").read_text(encoding="utf-8"))
        self.assertEqual((st["plans"], st["tasks"]), ([], []))

    def test_a_pack_reads_its_plan_words_back_as_english(self):
        pack = self.trail.parse_pack("# Test (zz)\n\n## Status record\n\n- Plans = Planoj\n- Tasks = Taskoj\n- Goal = Celo\n- State = Stato\n"
                                     "- Accept = Akcepto\n- Review = Revizio\n- active = aktiva\n- parked = parkita\n- requested = petita\n"
                                     "- passed by = trapasis ĉe\n- doing = farata\n", "zz")
        text = ("## Planoj\n\n### Lanĉo\n- Celo: Malfermi la butikon\n- Stato: parkita\n\n## Taskoj\n\n"
                "- [ ] [P1] [plan: Lanĉo] Ĉaro: Bezonata (farata)\n  - Akcepto: Aldonas erojn\n  - Revizio: trapasis ĉe Ana, 2026-11-20\n")
        view = self.trail.english_view(text, "STATUS.md", pack)
        self.assertEqual(len(view.splitlines()), len(text.splitlines()))
        st = self.trail.parse_status(".", view)
        self.assertEqual([(p["name"], p["goal"], self.trail.plan_state(p)) for p in st["plans"]], [("Lanĉo", "Malfermi la butikon", "parked")])
        (task,) = st["tasks"]
        self.assertEqual((task["epic"], task["accept"], task["review"]["state"], task["review"]["by"]), ("Lanĉo", ["Aldonas erojn"], "passed", "Ana"))


class TestPlansTab(HubWrites):
    def setUp(self):
        super().setUp()
        self.status.write_text(status_text(self.status.read_text(encoding="utf-8")), encoding="utf-8")
        self.view = project_view(self.render(), self.key)
        self.plans = panel(self.view, "proj", "plans")

    def plan(self, key):
        return re.search(r'<details class="plan [^"]*" data-plan="%s">(.*?)</details>(?=<details class="plan |</div></section>)' % re.escape(key), self.plans, re.S).group(1)

    def test_there_is_no_tasks_tab_and_the_sessions_sit_beside_the_journal(self):
        self.assertNotIn('id="proj-tab-tasks"', self.view)
        journal = panel(self.view, "proj", "journal")
        self.assertEqual(re.findall(r'role="tab" id="jrn-tab-([a-z]+)"', journal), ["entries", "sessions"])

    def test_a_listed_plan_shows_its_goal_facts_and_tasks_in_one_table(self):
        launch = self.plan("launch the shop")
        self.assertRegex(launch, r'<span class="pname"><b><span[^>]*>Launch the shop</span></b><span class="pgoal"[^>]*>Open the online shop by March</span></span>')
        self.assertIn("1 of 3 done", launch)
        info = re.search(r'<dl class="pinfo">(.*?)</dl>', launch).group(1)
        for label, value in (("Definition", "Orders arrive and are paid"), ("Tags", "product, design"), ("State", "Active"), ("Owner", "Test Session")):
            self.assertRegex(info, r"<dt>%s</dt><dd>(?:<span[^>]*>)?%s" % (label, value))
        self.assertIn("<dt>Started</dt><dd><time", info)
        self.assertIn("<dt>Target</dt><dd><time", info)
        # The chips: all open first and chosen, Done last; a plan with review lines has a Review column and chip.
        chips = re.findall(r'data-tag="([a-z]+)" aria-pressed="(true|false)"', launch)
        self.assertEqual(chips, [("open", "true"), ("doing", "false"), ("blocked", "false"), ("todo", "false"), ("review", "false"), ("done", "false")])
        heads = re.findall(r'<button type="button" data-sort="([a-z]+)">', launch)
        self.assertEqual(heads, ["state", "prio", "task", "owner", "review", "last"])
        self.assertIn('<td class="trv">Requested</td>', launch)
        self.assertIn('<td class="trv warn">Failed</td>', launch)
        # A row opens to its acceptance items and its review.
        self.assertRegex(launch, r'<div class="tacc"><b>Accepted when</b><ul[^>]*><li>Adds and removes items</li><li>Keeps the cart after a reload</li></ul></div>')
        self.assertIn("<b>Review:</b> Passed by <span translate=\"no\">Reviewer</span>, <time", launch)
        # A task whose review is requested is in review, a state of its own.
        self.assertIn('data-tags="open|review"', launch)

    def test_plans_without_tasks_untagged_tasks_and_older_tags_each_have_their_place(self):
        photos = self.plan("photos")
        self.assertIn('<span class="tag">Proposed</span>', photos)
        self.assertIn("No tasks yet", photos)
        # A plan that only a task names, not the list, shows with a note to add it there.
        kiln = self.plan("kiln log")
        self.assertIn("Log the firing", kiln)
        self.assertIn('<p class="note">This plan is not in the plans list of', kiln)
        # A plan without review lines has neither the Review column nor the chip.
        self.assertNotIn('data-sort="review"', kiln)
        needs = re.search(r'<details class="plan pneeds" data-plan="">(.*?)</details></div></section>', self.plans, re.S).group(1)
        self.assertIn("<b>Needs a plan</b>", needs)
        self.assertIn("Order clay", needs)
        self.assertNotIn("Build the cart", needs)
        # No task here has an owner or a date, so those columns, which would stay empty, are left out.
        self.assertEqual(re.findall(r'data-sort="([a-z]+)"', needs), ["state", "prio", "task"])
        # Open work first: the plans order is Launch the shop, Kiln log, Photos, then Needs a plan.
        self.assertEqual(re.findall(r'<details class="plan [^"]*" data-plan="([^"]*)">', self.plans), ["launch the shop", "kiln log", "photos", ""])

    def test_a_search_result_opens_the_task_in_its_plan(self):
        index = self.trail.search_rows({"tasks": self.trail.parse_status(str(self.root))["tasks"]}, None)
        self.assertTrue(index)
        for anchor in re.findall(r'data-entry="(e[0-9a-f]{10})"', self.plans):
            self.assertEqual(self.view.count('data-entry="%s"' % anchor), 1)


class TestMaintenancePlan(HubWrites):
    def write_status(self, plans):
        self.status.write_text(status_text(self.status.read_text(encoding="utf-8"), plans), encoding="utf-8")

    def test_a_utility_task_goes_under_maintenance_and_the_plans_list_gains_it_once(self):
        self.write_status(PLANS)
        self.apply({"kind": "utility", "project": self.key, "task": "compact-decisions"})
        self.apply({"kind": "utility", "project": self.key, "task": "compact-lessons"})
        text = self.status.read_text(encoding="utf-8")
        # The block goes at the end of the list, after the last plan.
        self.assertIn("- State: proposed\n\n### Maintenance\n- Goal: Keep the project records short and tidy\n- State: active\n\n## Tasks", text)
        self.assertEqual(text.count("### Maintenance"), 1)
        self.assertIn("- [ ] [P2] [plan: Maintenance] Compact the decisions record (asked from the kit hub):", text)
        st = self.trail.parse_status(str(self.root))
        self.assertIn("Maintenance", [p["name"] for p in st["plans"]])
        self.assertEqual({t["epic"] for t in st["tasks"] if "Compact" in t["title"]}, {"Maintenance"})
        plans = panel(project_view(self.render(), self.key), "proj", "plans")
        self.assertIn('data-plan="maintenance"', plans)

    def test_an_older_one_line_list_gets_one_line_and_a_record_without_a_list_none(self):
        self.write_status("## Plans\n\n- Launch the shop: Open the shop (active)\n\n")
        self.apply({"kind": "utility", "project": self.key, "task": "compact-decisions"})
        self.assertIn("- Launch the shop: Open the shop (active)\n- Maintenance: Keep the project records short and tidy (active)\n",
                      self.status.read_text(encoding="utf-8"))

    def test_a_record_without_a_plans_list_only_gets_the_tagged_task(self):
        self.apply({"kind": "utility", "project": self.key, "task": "compact-decisions"})
        text = self.status.read_text(encoding="utf-8")
        self.assertNotIn("## Plans", text)
        self.assertIn("[plan: Maintenance] Compact the decisions record", text)


if __name__ == "__main__":
    unittest.main()
