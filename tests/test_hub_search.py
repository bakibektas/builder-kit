# ABOUTME: Tests the kit hub's search box and each project's By area views of the decisions and lessons in force.
# ABOUTME: Renders one fixture project in English and once under a language pack, then queries the page's index.

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from test_language_tracker import TEST_PACK, install_test_pack, install_tracker, load_tracker, pack_words

TRACKER_SOURCE = Path(__file__).resolve().parents[1] / "tracker"
NODE = shutil.which("node")

# The test pack translates only design; these lines add two more tag words and the lessons' Tags label.
PACK = (TEST_PACK.replace("- design = dezajno", "- design = dezajno\n- process = procezo\n- data = datumoj")
        .replace("- Mitigation = Mildigo", "- Mitigation = Mildigo\n- Tags = Etikedoj"))
WORDS = pack_words(PACK)
HTML_TEXT = "Keep every test tile <labelled> & dated"


def records(words, root):
    """One small project with every kind of entry the hub searches, written with the given words."""
    def w(key):
        return words.get(key, key)

    def d(n):
        return "%s%d" % (w("D"), n)

    def q(label):
        return w("Q") + "-" + label

    def tags(*keys):
        return "%s: %s" % (w("TAGS"), ", ".join(w(k) for k in keys))

    decisions = [
        f"2026-10-01 | {w('OPEN')} | {q('7')}: Which glaze colour for the mugs? | {w('WHY ASKED')}: Order the glaze "
        f"| {w('OPTIONS')}: {q('7-A')}) Blue; {q('7-B')}) Green | {tags('design')}",
        f"2026-10-06 | {w('agent-decision')} | Tidy: 2 tagged, 0 shortened, 0 merged, 0 archived | {w('WHY')}: tidy | {tags('process')}",
        f"2026-10-05 | {w('agent-decision')} | Consistency check: user rulings through 2026-10-05: 0 conflicts, none "
        f"| {w('WHY')}: consistency check | {tags('process')}",
        f"2026-10-04 | {w('agent-decision')} | {w('Batch review')} {d(1)}-{d(4)} (self review only): 4 kept, 0 improved, "
        f"0 changed, 0 pending | {w('WHY')}: batch review",
        f"2026-10-03 | {w('joint')} | {d(4)}: Fire the kiln at 1240 degrees | {w('WHY')}: The new clay body needs it "
        f"| {tags('process', 'cost')} | {w('REVISES')}: {d(2)}",
        f"2026-10-02 | {w('user-request')} | {HTML_TEXT} | {w('WHY')}: Tiles get mixed up | {tags('content')}",
        f"2026-10-02 | {w('agent-decision')} | {d(3)}: Store glaze recipes as CSV | {w('WHY')}: The scale exports CSV "
        f"| {tags('data', 'code')}",
        f"2026-10-02 | {w('agent-decision')} | {d(5)}: Put the shelf by the window | {w('WHY')}: Space",
        f"2026-10-01 | {w('agent-decision')} | {d(2)}: Fire the kiln at 1220 degrees | {w('WHY')}: The old clay body "
        f"| {tags('process')}",
        f"2026-10-01 | {w('agent-decision')} | {d(9)}, {d(10)}: Mugs use the matte glaze | {w('WHY')}: Fewer returns "
        f"| {tags('design')} | {w('COMPACTED')}: archive 2026-10-05",
    ]
    lesson = w("Mitigation")
    tag_label = w("Tags")
    docs = w("docs")
    return {
        (docs, w("STATUS.md")): f"""# {w('Status')}

## {w('Project')}

**{w('Project id')}:** kiln-notes-2026-10-01
**{w('Project root')}:** {root}
**{w('Name')}:** Kiln notes
**{w('About')}:** Record the firings.
**{w('Works with')}:** none

## {w('Now')}

**{w('Focus')}:** Test the glaze.

## {w('Tasks')}

- [ ] [P1] Weigh the porcelain batch: Check the recipe ({w('doing')}; owner: Test Session)
- [x] [P2] Clean the kiln shelves: Before firing ({w('done')} 2026-10-02)
""",
        (docs, w("DECISIONS.md")): f"# {w('Decisions')}\n\n" + "\n".join(decisions) + "\n",
        (docs, w("decisions-archive.md")): (
            f"# Archive\n\n2026-09-20 | {w('agent-decision')} | {d(1)}: Buy a second kiln shelf | {w('WHY')}: More space "
            f"| {tags('cost')}\n"
            f"2026-09-21 | {w('agent-decision')} | {d(9)}: Mugs use the matte glaze outside | {w('WHY')}: Grip | {tags('design')}\n"),
        (docs, w("LESSONS.md")): f"""# {w('Lessons')}

### Let the clay cool: 2026-09-21
- **{lesson}:** Wait an hour before measuring.
- **{tag_label}:** {w('process')}

### Label the shelves: 2026-09-25
- **{lesson}:** Write the date on every shelf.
- **{tag_label}:** {w('design')}, content

Superseded 2026-10-01 by: Let the clay cool
### Measure while hot: 2026-09-20
- **{lesson}:** Measure straight from the kiln.
- **{tag_label}:** {w('process')}
""",
        (docs, w("lessons-archive.md")): (
            f"# {w('Lessons')}\n\n### Old firing habit: 2026-09-01\n- **{lesson}:** Archived advice.\n- **{tag_label}:** cost\n"),
        (docs, w("JOURNAL.md")): f"""# {w('Journal')}

### 2026-10-03: Test model, Test Session
- **{w('Summary')}:** Fired the bisque load twice.
""",
        (docs, w("RESEARCH.md")): f"# {w('Research')}\n\n### 2026-10-02: Cone temperature chart\n"
                                  f"- **{w('Verdict')}:** Cone six suits the stoneware.\n",
    }


def write_project(root, words):
    for (folder, name), text in records(words, root).items():
        path = root / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def tags_panel(view):
    """Return the By area views of a project: the decisions' one, then the lessons' one."""
    out = []
    for gid in ("dec", "les"):
        m = re.search(r'<section class="tabpanel" role="tabpanel" id="%s-panel-area"(.*?)(?=<section class="tabpanel|$)' % gid, view, re.S)
        out.append(m.group(1) if m else "")
    return "".join(out) if all(out) else ""


class TestHubSearch(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-hub-search-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.profile = self.sandbox / "profile"
        (self.profile / ".builder").mkdir(parents=True)
        self.env = os.environ.copy()
        for name in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR"):
            self.env.pop(name, None)
        self.env.update(HOME=str(self.profile), USERPROFILE=str(self.profile), CODEX_HOME=str(self.profile / ".codex"),
                        CLAUDE_CONFIG_DIR=str(self.profile / ".claude"),
                        BUILDER_PROJECTS_LIST=str(self.profile / ".builder" / "projects.md"),
                        BUILDER_TEMPLATE=str(self.sandbox / "unused template"), PYTHONDONTWRITEBYTECODE="1",
                        PYTHONUTF8="1", TRAIL_STATS="1")
        self.english = self.sandbox / "kiln english"
        self.local = self.sandbox / "kiln translated"
        write_project(self.english, {})
        write_project(self.local, WORDS)
        installed = self.profile / ".codex" / "builder-kit" / "tracker-3.0.1"
        install_tracker(installed)
        install_test_pack(self.profile / ".codex", PACK)
        self.script = installed / "trail.py"
        self.hub = self.profile / ".builder" / "kit-hub.html"

    def render(self, root):
        result = subprocess.run([sys.executable, str(self.script), "--host", "codex", "render", str(root)], cwd=self.sandbox,
                                env=self.env, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        stats = json.loads(next(line[6:] for line in result.stdout.splitlines() if line.startswith("STATS ")))
        html = self.hub.read_text(encoding="utf-8")
        view = re.search(r'<template data-project="%s"[^>]*>(.*?)</template>' % re.escape(stats["key"]), html, re.S).group(1)
        return stats, view

    def index(self):
        html = self.hub.read_text(encoding="utf-8")
        raw = re.search(r'<script type="application/json" id="kit-index">(.*?)</script>', html, re.S).group(1)
        return raw, json.loads(raw)

    def search(self, queries):
        """Run the page's own search code under Node: queries are (text, project key or None)."""
        if not NODE:
            self.skipTest("Node.js is not installed; the page's search code runs only in a browser here")
        html = self.hub.read_text(encoding="utf-8")
        core = re.search(r"/\*search-core\*/(.*?)/\*/search-core\*/", html, re.S).group(1)
        raw, _ = self.index()
        (self.sandbox / "index.json").write_text(raw, encoding="utf-8")
        (self.sandbox / "queries.json").write_text(json.dumps(queries), encoding="utf-8")
        runner = self.sandbox / "run-search.js"
        runner.write_text(core + """
const fs = require("fs");
const idx = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
kitPrep(idx);
const qs = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
process.stdout.write(JSON.stringify(qs.map(q => kitSearch(idx, q[0], q[1] === null ? -1 : idx.p.findIndex(p => p[0] === q[1]), 50))));
""", encoding="utf-8")
        out = subprocess.run([NODE, str(runner), str(self.sandbox / "index.json"), str(self.sandbox / "queries.json")],
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    @staticmethod
    def found(result, kind, ident=None, text=None):
        for item in result["items"]:
            whole = "".join(seg[0] for seg in item["s"])
            if item["t"] == kind and (ident is None or item["i"] == ident) and (text is None or text in whole):
                return item
        return None

    def test_grouped_view_counts_only_active_entries(self):
        expected = {"design": {"decisions": 1, "lessons": 1}, "content": {"decisions": 1, "lessons": 0},
                    "data": {"decisions": 1, "lessons": 0}, "process": {"decisions": 1, "lessons": 1},
                    "untagged": {"decisions": 1, "lessons": 0}}
        for root, words in ((self.english, {}), (self.local, WORDS)):
            with self.subTest(project=root.name):
                stats, view = self.render(root)
                self.assertEqual(stats["by_tag"], expected)
                panel = tags_panel(view)
                self.assertTrue(panel)
                for kept in ("Fire the kiln at 1240 degrees", "Store glaze recipes as CSV", "Mugs use the matte glaze",
                             "Keep every test tile &lt;labelled&gt; &amp; dated", "Put the shelf by the window",
                             "Wait an hour before measuring.", "Write the date on every shelf."):
                    self.assertIn(kept, panel)
                for left_out in ("1220 degrees", "Buy a second kiln shelf", "matte glaze outside", "Tidy:",
                                 "Consistency check", "batch review", "Measure straight from the kiln", "Archived advice",
                                 "Which glaze colour"):
                    self.assertNotIn(left_out, panel)
                # Groups follow the fixed tag order and end with the untagged entries. Tag and field names show in
                # the interface language, English here, whatever language the project's records use.
                heads = re.findall(r'<tr class="gh"><th colspan="\d+" scope="rowgroup">([^<]+?) <span class="cnt">', panel)
                self.assertEqual(heads, ["Design", "Data", "Content", "Process", "Untagged", "Design", "Process"])
                # Decisions and lessons by area use the decisions' table style: why, or the mitigation, in its own column.
                self.assertIn('<th class="c-why">Why</th>', panel)
                self.assertIn(">The new clay body needs it", panel)
                self.assertIn('<th class="c-why">Mitigation</th>', panel)
                # IDs show as the project writes them.
                self.assertIn("%s4" % words.get("D", "D"), panel)
                self.assertIn('<td class="did"><bdi translate="no">{0}9, {0}10</bdi></td>'.format(words.get("D", "D")), panel)

    def test_pack_question_ids_show_on_home_and_in_the_questions_tab(self):
        for root, words in ((self.english, {}), (self.local, WORDS)):
            with self.subTest(project=root.name):
                stats, view = self.render(root)
                qid = "%s-7" % words.get("Q", "Q")
                home = self.hub.read_text(encoding="utf-8").split('<div id="pview"', 1)[0]
                # Both fixture projects share the hub, so only this project's row of the waiting list counts.
                row = next(r for r in re.findall(r"<tr[ >].*?</tr>", home, re.S) if "#project/%s/" % stats["key"] in r)
                self.assertIn('<td class="qid"><bdi translate="no">%s</bdi></td>' % qid, row)
                self.assertIn('<bdi class="an" data-qid translate="no">%s</bdi>' % qid, view)

    def test_search_finds_entries_of_every_kind_in_both_languages(self):
        # Both fixture folders carry the same Project id, as a copied project does.
        english_key = self.render(self.english)[0]["key"]
        local_key = self.render(self.local)[0]["key"]
        self.assertNotEqual(english_key, local_key)
        _, idx = self.index()
        self.assertEqual(sorted(p[1] for p in idx["p"]), ["Kiln notes", "Kiln notes"])
        english_at = [p[0] for p in idx["p"]].index(english_key)
        queries = [("CSV recipes", english_key), ("D3", english_key), ("data", english_key), ("hour", english_key),
                   ("Q-7", english_key), ("porcelain", english_key), ("cone six", english_key), ("bisque", english_key),
                   ("CSV recipes", local_key), ("K3", local_key), ("datumoj", local_key), ("hour", local_key),
                   ("S-7", local_key), ("CSV", None), ("D3", local_key)]
        r = self.search(queries)
        self.assertTrue(self.found(r[0], "decision", "D3", "Store glaze recipes as CSV"))
        self.assertEqual(r[1]["items"][0]["i"], "D3")
        self.assertTrue(self.found(r[2], "decision", "D3"))
        self.assertTrue(self.found(r[3], "lesson", None, "Let the clay cool"))
        self.assertTrue(self.found(r[4], "question", "Q-7", "Which glaze colour"))
        self.assertTrue(self.found(r[5], "task", None, "Weigh the porcelain batch"))
        self.assertTrue(self.found(r[6], "research", None, "Cone temperature chart"))
        self.assertTrue(self.found(r[7], "journal", None, "Fired the bisque load twice"))
        self.assertTrue(self.found(r[8], "decision", "K3"))
        self.assertEqual(r[9]["items"][0]["i"], "K3")
        self.assertTrue(self.found(r[10], "decision", "K3"))
        self.assertTrue(self.found(r[11], "lesson", None, "Let the clay cool"))
        self.assertTrue(self.found(r[12], "question", "S-7"))
        # From the home view the search covers every project; from a project view only that project.
        self.assertEqual({item["p"] for item in r[13]["items"]}, {0, 1})
        self.assertTrue(all(item["p"] == english_at for item in r[0]["items"]))
        self.assertTrue(self.found(r[14], "decision", "K3"))
        # The matched words are marked, and a click opens the entry in its project and tab.
        marked = [seg[0] for seg in self.found(r[0], "decision", "D3")["s"] if seg[1]]
        self.assertIn("CSV", marked)
        self.assertTrue(self.found(r[0], "decision", "D3")["h"].startswith("find/e"))
        self.assertTrue(self.found(r[6], "research")["h"].startswith("research/"))
        anchor = self.found(r[0], "decision", "D3")["h"].split("/")[1]
        self.assertIn('data-entry="%s"' % anchor, self.hub.read_text(encoding="utf-8"))
        # Newest first.
        dates = [item["d"] for item in r[13]["items"]]
        self.assertEqual(dates, sorted(dates, reverse=True))

    def test_search_escapes_html_in_queries_and_records(self):
        self.render(self.english)
        raw, idx = self.index()
        self.assertNotIn("<labelled>", raw)
        self.assertNotIn("</", raw)
        self.assertTrue(any(HTML_TEXT in row[4] for row in idx["r"]))
        page = self.hub.read_text(encoding="utf-8")
        script = page[page.index("/*search-core*/"):]
        self.assertNotIn("innerHTML", script.split("</script>", 1)[0])
        result = self.search([("<labelled> &", None), ("<script>alert(1)</script>", None)])[0]
        item = self.found(result, "decision", None, HTML_TEXT)
        self.assertTrue(item)
        self.assertIn(["<labelled>", True], item["s"])
        self.assertIn(["&", True], item["s"])

    def test_index_stays_small_and_fast_with_thirty_large_projects(self):
        trail = load_tracker()
        decisions = [{"date": "2026-10-%02d" % (1 + n % 28), "who": "agent-decision", "text": "D%d: Choose option %d for the glaze "
                      "recipe and the kiln schedule of batch %d" % (n, n, n), "why": "Reason %d for the firing plan" % n,
                      "tags": "design, code", "src": "active", "key": "k%d" % n, "revises": "", "options": []} for n in range(1, 1001)]
        lessons = [{"date": "2026-09-%02d" % (1 + n % 28), "title": "Lesson %d about measuring the clay" % n, "body": "",
                    "fields": {"mitigation": "Wait %d minutes before measuring the clay body" % n, "tags": "process"},
                    "order": ["mitigation", "tags"], "prose": False, "sup": ""} for n in range(200)]
        rows = trail.search_rows({"decisions": decisions, "summaries": [], "lessons": lessons, "lessons_archive": [],
                                  "tasks": [], "asks": [], "research": [], "journal": []}, None)
        per_project = len(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
        self.assertLess(per_project, 400 * 1024)
        if not NODE:
            return
        script = (TRACKER_SOURCE / "templates" / "scripts" / "search.js").read_text(encoding="utf-8")
        core = re.search(r"/\*search-core\*/(.*?)/\*/search-core\*/", script, re.S).group(1)
        big = {"p": [["p%d" % i, "Project %d" % i] for i in range(30)], "r": [[i] + row for i in range(30) for row in rows]}
        (self.sandbox / "big.json").write_text(json.dumps(big, ensure_ascii=False), encoding="utf-8")
        runner = self.sandbox / "bench.js"
        runner.write_text(core + """
const fs = require("fs");
const idx = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
let t0 = Date.now(); kitPrep(idx); const prep = Date.now() - t0;
let worst = 0;
for (const q of ["glaze", "batch 999", "measuring clay", "zzz nothing", "d500"]) {
  const t = Date.now(); kitSearch(idx, q, -1, 100); worst = Math.max(worst, Date.now() - t);
}
process.stdout.write(JSON.stringify({prep, worst, rows: idx.r.length}));
""", encoding="utf-8")
        out = subprocess.run([NODE, str(runner), str(self.sandbox / "big.json")], capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr)
        timing = json.loads(out.stdout)
        self.assertEqual(timing["rows"], 30 * len(rows))
        # One keystroke searches everything well inside the page's typing delay.
        self.assertLess(timing["worst"], 150, timing)


if __name__ == "__main__":
    unittest.main()
