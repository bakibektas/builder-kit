# ABOUTME: Checks the hub page's live refresh: a change on disk updates the page in place and never reloads it.
# ABOUTME: Runs service.js in Node (live_harness.js) and checks what the page shows and what it left alone.

import json
import shutil
import subprocess
import unittest
from pathlib import Path

HARNESS = Path(__file__).resolve().parent / "live_harness.js"
NODE = shutil.which("node")


def run(scenario):
    res = subprocess.run([NODE, str(HARNESS), scenario], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if res.returncode:
        raise AssertionError(res.stderr)
    return json.loads(res.stdout)


@unittest.skipUnless(NODE, "Node is needed to run the page's scripts")
class TestMerge(unittest.TestCase):
    """kitMerge applies what changed between two renders of a view, and keeps what a script or the person set."""

    def test_a_changed_text_is_written_into_the_node_on_screen(self):
        r = run("text")
        self.assertIn("Weigh the glaze twice", r["out"])
        self.assertEqual(r["kept"], {"e1": True, "e2": True})
        self.assertTrue(r["changed"])

    def test_an_opened_section_stays_open_while_its_contents_change(self):
        r = run("open")
        self.assertIn("<details data-plan=\"kiln\" open>", r["out"])
        self.assertIn("Three tasks", r["out"])
        self.assertIn("<span class=\"cnt\">3</span>", r["out"])

    def test_a_class_a_script_added_stays_beside_the_servers_change(self):
        self.assertEqual(run("classes")["cls"], "row hit st-done")

    def test_rows_are_added_and_removed_and_unchanged_rows_are_the_same_nodes(self):
        r = run("rows")
        self.assertEqual(r["order"], ["e1", "e3", "e4"])
        self.assertEqual(r["kept"], {"e1": True, "e3": True, "e4": False})
        self.assertEqual(r["added"], 1)

    def test_the_persons_sort_order_is_kept(self):
        r = run("user_sort")
        order = r["order"]
        self.assertLess(order.index("e3"), order.index("e1"))
        self.assertLess(order.index("e1"), order.index("e2"))
        self.assertIn("e4", order)
        self.assertEqual(r["first"], "one!")

    def test_the_servers_order_is_taken_when_the_person_did_not_reorder(self):
        r = run("server_order")
        self.assertEqual(r["order"], ["e2", "e1"])
        self.assertEqual(r["kept"], {"e1": True, "e2": True})

    def test_a_node_a_script_added_stays_and_its_neighbours_still_update(self):
        out = run("script_added")["out"]
        self.assertIn('<p class="ahelp">help</p><textarea class="acomment"></textarea><p class="asnote">new</p>', out)
        self.assertIn("A B C", out)

    def test_a_part_holding_an_edit_waits_and_takes_the_change_when_the_edit_ends(self):
        r = run("held")
        self.assertEqual(r["during"], {"e1": "one!", "e2": "two", "defer": 1, "typed": "my words"})
        self.assertEqual(r["after"], {"e1": "one!", "e2": "two!", "rows": 2, "defer": 0, "typed": "my words", "same": True})

    def test_a_part_holding_an_edit_is_not_removed_until_the_edit_ends(self):
        self.assertEqual(run("held_removed"), {"during": 2, "after": 1})

    def test_a_value_the_person_changed_stays_and_an_untouched_one_follows_the_file(self):
        self.assertEqual(run("controls"), {"days": "45", "name": "Kiln room"})

    def test_a_changed_settings_row_is_replaced_by_the_fresh_one_and_an_unchanged_row_stays(self):
        self.assertEqual(run("atomic"), {"count": 3, "first_taken": True, "second_kept": True, "third_taken": True, "value": "60"})

    def test_new_content_a_script_must_wire_up_asks_for_a_reload(self):
        self.assertTrue(run("wired")["reload"])

    def test_a_project_template_takes_the_fresh_content(self):
        self.assertEqual(run("template")["content"], "<p>new</p>")


@unittest.skipUnless(NODE, "Node is needed to run the page's scripts")
class TestPageRefresh(unittest.TestCase):
    """The change check: one fetch per change, merged in place, never a reload."""

    def test_news_updates_home_and_the_open_project_in_place(self):
        r = run("page")
        self.assertEqual(r["first_fetches"], 0)
        self.assertEqual(r["page_fetches"], 1)
        self.assertEqual(r["reloads"], 0)
        self.assertEqual(r["events"], 1)
        self.assertEqual(r["home"], "Fire the tiles again")
        self.assertEqual(r["rows"], 2)
        self.assertTrue(r["more_open"])
        self.assertTrue(r["plan_open"])
        self.assertEqual(r["task"], "Weigh the glaze twice")
        self.assertTrue(r["same_row"])
        self.assertIn("Fire the tiles again", r["data"])
        self.assertEqual(r["template"], "Weigh the glaze twice")

    def test_the_pages_own_save_fetches_nothing(self):
        self.assertEqual(run("own_save"), {"page_fetches": 0, "reloads": 0})

    def test_a_hidden_page_asks_nothing(self):
        self.assertEqual(run("hidden"), {"asked": 0, "reloads": 0})

    def test_the_row_being_typed_in_waits_and_the_rest_updates(self):
        r = run("typing")
        self.assertEqual(r["during"], {"e1": "Weigh the glaze twice", "e2": "Mix the slip", "typed": "half a sentence"})
        self.assertEqual(r["after"], {"e2": "Mix the slip thinner", "typed": "half a sentence"})
        self.assertEqual(r["page_fetches"], 1)
        self.assertEqual(r["reloads"], 0)

    def test_a_kit_update_offers_a_reload_and_changes_nothing(self):
        self.assertEqual(run("structure"), {"home": "Fire the tiles", "note": "new version reload", "reloads": 0})

    def test_open_settings_take_the_fresh_state_and_the_page_follows_when_they_close(self):
        r = run("settings")
        self.assertEqual(r["during"], {"states": 2, "pages": 0, "seen": [[1, 2]]})
        self.assertEqual(r["pages_after"], 1)
        self.assertEqual(r["reloads"], 0)

    def test_open_settings_keep_the_breadcrumb_close_button_and_search_text(self):
        r = run("header_settings")
        self.assertEqual((r["refreshed"], r["pages"]), (1, 0))
        self.assertEqual(r["header"], {"crumb": True, "gear": ["gear is-close", "Close settings"],
                                       "search": ["Search settings", "language"], "product": "Kit hub"})

    def test_a_page_update_changes_the_header_only_where_the_page_changed(self):
        r = run("header_page")
        self.assertEqual(r["home"], "Fire the tiles again")
        self.assertEqual(r["header"], {"crumb": True, "gear": ["gear is-close", "Close settings"],
                                       "search": ["Search settings", "language"], "product": "Pottery hub"})


if __name__ == "__main__":
    unittest.main()
