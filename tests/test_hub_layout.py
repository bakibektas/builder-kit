# ABOUTME: Checks how the kit hub lays out and behaves where a person first looks: the Trail map legend, the projects
# ABOUTME: table's columns, a language change and the stylesheet rules that keep labels and figures readable.

import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
SCRIPTS = ROOT / "tracker" / "templates" / "scripts"
BASE_CSS = ROOT / "tracker" / "templates" / "styles" / "base.css"
NODE = shutil.which("node")

# Loads the named page scripts, in the hub's order, into a Node context whose document is the markup given, then runs
# the test's code there; whatever the code prints is the result.
RUNNER = r"""
const vm = require("vm"), fs = require("fs"), path = require("path");
const { parse } = require(%(minidom)s);
const doc = parse(%(page)s);
const ctx = { document: doc, console, process, Intl, JSON, Math, Date, setTimeout: () => 0, clearTimeout: () => {},
  getComputedStyle: () => ({ direction: "ltr", getPropertyValue: () => "" }), location: { hash: "", reloads: 0, reload() { this.reloads++; } } };
ctx.window = ctx; ctx.listeners = {};
ctx.addEventListener = (n, fn) => { (ctx.listeners[n] = ctx.listeners[n] || []).push(fn); };
vm.createContext(ctx);
for (const name of %(scripts)s) vm.runInContext(fs.readFileSync(path.join(%(dir)s, name), "utf8"), ctx, { filename: name });
vm.runInContext(%(code)s, ctx);
"""


def run_page(page, scripts, code):
    """Run code after the given page scripts inside page; returns the JSON the code wrote."""
    src = RUNNER % {"minidom": json.dumps(str(TESTS / "minidom.js")), "page": json.dumps(page), "scripts": json.dumps(scripts),
                    "dir": json.dumps(str(SCRIPTS)), "code": json.dumps(code)}
    res = subprocess.run([NODE, "-e", src], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if res.returncode:
        raise AssertionError(res.stderr)
    return json.loads(res.stdout)


TRAIL = """<html><body><div id="pview"><div id="trailbox" class="trailbox"><div class="tools">
<button type="button" data-z="out">-</button><span class="zl">100%</span><button type="button" data-z="in">+</button>
<button type="button" data-z="reset">Reset zoom</button><button type="button" data-ob="" hidden>Top to bottom</button></div>
<div class="legend"><span><svg width="30" height="18" class="sv mm"></svg> project</span><span><svg width="30" height="18" class="sv mm"></svg> decision</span></div>
<div class="svgwrap" tabindex="0"><svg class="sv mm" data-o="lr" width="800" height="400"></svg><svg class="sv mm" data-o="tb" width="400" height="800"></svg></div>
<div id="mmpop" class="mmpop"></div></div></div></body></html>"""


@unittest.skipUnless(NODE, "Node is needed to run the page's scripts")
class TestTrailLegend(unittest.TestCase):
    """The map legend shows its samples at their own size whichever way the map is drawn or zoomed."""

    def test_legend_samples_stay_visible_and_unzoomed(self):
        out = run_page(TRAIL, ["search.js", "core.js"], r"""
var pv=document.getElementById("pview");kitInit(pv,null,{sel:{},cur:{}});
function state(){return [].map.call(pv.querySelectorAll("svg.mm"),function(s){return [s.getAttribute("data-o")||"legend",s.classList.contains("mmh"),s.getAttribute("width")]})}
var first=state();pv.querySelector("[data-z=in]").click();var zoomed=state();pv.querySelector("[data-ob]").click();
process.stdout.write(JSON.stringify({first:first,zoomed:zoomed,turned:state()}))""")
        self.assertEqual(out["first"], [["legend", False, "30"], ["legend", False, "30"], ["lr", False, "800"], ["tb", True, "400"]])
        self.assertEqual(out["zoomed"], [["legend", False, "30"], ["legend", False, "30"], ["lr", False, "1000"], ["tb", True, "500"]])
        self.assertEqual([s[:2] for s in out["turned"]], [["legend", False], ["legend", False], ["lr", True], ["tb", False]])


def projects_page(assistants):
    """A home page with three projects; assistants[i] is the third project row's assistants cell content."""
    rows = []
    for i, (name, dots) in enumerate(zip(["Kiln", "Glaze", "Shelves"], assistants)):
        rows.append('<tr data-key="p%d" data-active="1" data-v-project="%s"><td class="c-project"><a class="plink">%s</a></td>'
                    '<td class="c-now"><span class="clip">Fire the test tiles</span></td><td class="c-waiting n"><span>0</span></td>'
                    '<td class="c-assistants"><span class="adots" role="img" aria-label="none">%s</span></td></tr>' % (i, name.lower(), name, dots))
    return ('<html><body><script type="application/json" id="kit-home">{"series":[],"p":{},"window":30,"sort":"project",'
            '"columns":["now","waiting","assistants"],"show":"all"}</script><div id="home"><section class="projects">'
            '<table class="ptable" id="ptable"><thead><tr><th class="c-project"><button data-sort="project">Project</button></th>'
            '<th class="c-now">Now</th><th class="c-waiting n"><button data-sort="waiting">Waiting</button></th>'
            '<th class="c-assistants">Assistants</th></tr></thead><tbody>%s</tbody></table></section></div></body></html>' % "".join(rows))


@unittest.skipUnless(NODE, "Node is needed to run the page's scripts")
class TestEmptyColumns(unittest.TestCase):
    """A projects column with nothing in any shown row takes no room; it comes back once a row has something to show."""

    CODE = r"""
function empty(){return [].map.call(document.querySelectorAll(".c-assistants,.c-now,.c-waiting"),function(c){return c.className.split(" ")[0]+":"+c.hasAttribute("data-empty")})}
var before=empty();%s
process.stdout.write(JSON.stringify({before:before,after:empty()}))"""

    def test_a_column_empty_in_every_row_is_hidden(self):
        out = run_page(projects_page(["", "", ""]), ["search.js", "window.js", "core.js", "home.js"], self.CODE % "")
        self.assertTrue(all(x.endswith("true") for x in out["before"] if x.startswith("c-assistants")))
        self.assertTrue(all(x.endswith("false") for x in out["before"] if not x.startswith("c-assistants")))

    def test_one_filled_cell_keeps_the_column(self):
        out = run_page(projects_page(["", "", '<span class="htag"><i class="dot"></i><span>Claude Code</span></span>']),
                       ["search.js", "window.js", "core.js", "home.js"], self.CODE % "")
        self.assertFalse(any(x.endswith("true") for x in out["before"]))

    def test_the_live_refresh_shows_a_column_again_once_it_has_content(self):
        out = run_page(projects_page(["", "", ""]), ["search.js", "window.js", "core.js", "home.js"], self.CODE % r"""
var cell=document.querySelectorAll("td.c-assistants .adots")[1];var t=document.createElement("span");t.textContent="Codex";cell.appendChild(t);
(document.listeners["kit-live"]||[]).forEach(function(f){f({})});""")
        self.assertTrue(all(x.endswith("false") for x in out["after"]))


def settings_core(name):
    text = (SCRIPTS / "settings.js").read_text(encoding="utf-8")
    return re.search(r"/\*%s\*/(.*?)/\*/%s\*/" % (name, name), text, re.S).group(1)


@unittest.skipUnless(NODE, "Node is needed to run the page's scripts")
class TestLanguageChange(unittest.TestCase):
    """A saved interface language shows at once: the page is built again in it, on the same address."""

    def test_a_saved_language_reloads_the_page_and_a_refused_one_does_not(self):
        code = settings_core("language-core") + r"""
var loc={reloads:0,reload:function(){this.reloads++}};kitLanguageSaved(false,loc);var refused=loc.reloads;kitLanguageSaved(true,loc);
process.stdout.write(JSON.stringify([refused,loc.reloads]))"""
        res = subprocess.run([NODE, "-e", code], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(json.loads(res.stdout), [0, 1], res.stderr)

    def test_the_language_row_reloads_after_its_save(self):
        js = (SCRIPTS / "settings.js").read_text(encoding="utf-8")
        row = js[js.index("language:function(p)"):js.index("dashboard:function(p)")]
        self.assertRegex(row, r'send\(\{kind:"language",value:v\},function\(ok\)\{kitLanguageSaved\(ok,location\)\}\)')
        # The help line names what happens, not when the page is next built.
        self.assertIn('kitT("language row help now")', row)
        self.assertNotIn('kitT("language row help")', row)


class TestStylesheet(unittest.TestCase):
    """Rules that keep long labels, names and figures readable in every language."""

    @classmethod
    def setUpClass(cls):
        cls.css = BASE_CSS.read_text(encoding="utf-8")

    def rule(self, selector):
        m = re.search(r"(?:^|[}\n])%s\{([^}]*)\}" % re.escape(selector), self.css)
        self.assertIsNotNone(m, "no rule for " + selector)
        return m.group(1)

    def test_settings_labels_wrap(self):
        body = self.rule(".sp-row>label,.sp-row>.sp-lab")
        self.assertNotIn("nowrap", body)
        self.assertNotIn("ellipsis", body)
        self.assertIn("overflow-wrap:anywhere", body)

    def test_figure_details_wrap(self):
        body = self.rule(".fsub")
        self.assertIn("white-space:normal", body)
        self.assertNotIn("ellipsis", body)

    def test_an_empty_projects_column_takes_no_room(self):
        self.assertIn("display:none", self.rule(".ptable [data-empty]"))

    def test_on_a_phone_the_search_hint_gives_way_to_the_placeholder(self):
        phone = self.css[self.css.index("@media (max-width:640px){\n.kfile"):]
        self.assertRegex(phone, r"\.ksearch kbd\{display:none\}")
        self.assertRegex(phone, r"\.ksearch input\{[^}]*text-overflow:ellipsis")


if __name__ == "__main__":
    unittest.main()
