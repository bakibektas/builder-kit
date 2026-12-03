# ABOUTME: Checks Settings as a view of the hub header: the breadcrumb, the close button, the logo and the settings search.
# ABOUTME: Runs the page's note and search code in Node, then walks the rendered hub in a headless browser.

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_language_tracker import install_tracker, write_project
from test_settings_rows import find_browser

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
SCRIPTS = TRACKER / "templates" / "scripts"
HEADER = TRACKER / "templates" / "components" / "header.html"
BASE_CSS = TRACKER / "templates" / "styles" / "base.css"
NODE = shutil.which("node")


def core(name, script):
    """Return the code between /*name*/ and /*/name*/ in one of the page's scripts."""
    text = (SCRIPTS / script).read_text(encoding="utf-8")
    return re.search(r"/\*%s\*/(.*?)/\*/%s\*/" % (name, name), text, re.S).group(1)


def run_node(code):
    res = subprocess.run([NODE, "-e", code], capture_output=True, text=True, encoding="utf-8", timeout=60)
    if res.returncode:
        raise AssertionError(res.stderr)
    return json.loads(res.stdout)


class TestHeaderTemplate(unittest.TestCase):
    """The header holds the breadcrumb and the close icon, hidden until Settings opens."""

    def setUp(self):
        self.header = HEADER.read_text(encoding="utf-8")

    def test_breadcrumb_separator_is_decoration_and_the_place_is_current(self):
        crumb = re.search(r'<span class="kcrumb" id="kit-crumb" hidden>(.*?)</span></span>', self.header, re.S)
        self.assertIsNotNone(crumb, "the header has no hidden breadcrumb")
        self.assertIn('<span class="kcrumb-sep" aria-hidden="true">|</span>', crumb.group(1))
        self.assertIn('aria-current="page"', crumb.group(1))
        self.assertLess(self.header.index('class="kname'), self.header.index('id="kit-crumb"'))
        self.assertLess(self.header.index('id="kit-crumb"'), self.header.index('class="ksearch"'))

    def test_the_gear_carries_a_close_icon(self):
        gear = self.header[self.header.index('id="kit-gear"'):]
        self.assertIn('class="gear-ico"', gear)
        self.assertIn('class="gear-x"', gear)

    def test_settings_page_builds_no_back_link_or_visible_heading(self):
        js = (SCRIPTS / "settings.js").read_text(encoding="utf-8")
        build = js[js.index("function build(){"):js.index("function show(c,focus)")]
        self.assertNotIn("backlink", build)
        self.assertNotIn('kitT("all projects")', build)
        self.assertIn('el("h1","vh",kitT("settings"))', build)

    def test_a_faded_note_has_a_transition_that_reduced_motion_turns_off(self):
        css = BASE_CSS.read_text(encoding="utf-8")
        self.assertRegex(css, r"\.sp-st\{[^}]*transition:opacity")
        self.assertIn(".sp-st.sp-fade{opacity:0}", css)
        # The two rules that stop every transition for reduced motion cover the note as well.
        self.assertIn(':root[data-motion="on"] *{transition:none!important', css)
        self.assertIn("@media (prefers-reduced-motion:reduce){:root:not([data-motion=\"off\"]) *{transition:none!important", css)


@unittest.skipUnless(NODE, "Node is needed to run the page's scripts")
class TestSavedNoteFades(unittest.TestCase):
    """A saved note fades four seconds after it shows and is then emptied; errors and questions stay."""

    HARNESS = r"""
var timers=[],now=0;function setTimeout(fn,ms){timers.push({at:now+ms,fn:fn,id:timers.length+1});return timers.length}
function clearTimeout(id){timers.forEach(function(t){if(t.id===id)t.fn=null})}
function advance(ms){var end=now+ms;for(;;){var due=timers.filter(function(t){return t.fn&&t.at<=end}).sort(function(a,b){return a.at-b.at})[0];
if(!due)break;now=due.at;var f=due.fn;due.fn=null;f()}now=end}
function node(){var cls={};return{textContent:"",className:"",classList:{add:function(c){cls[c]=1},remove:function(c){delete cls[c]},contains:function(c){return!!cls[c]}},
get faded(){return!!cls["sp-fade"]}}}
"""

    def run_case(self, steps):
        code = self.HARNESS + core("note-core", "settings.js") + steps
        return run_node(code)

    def test_saved_note_is_gone_after_four_seconds(self):
        out = self.run_case(r"""
var m=node(),seen=[];kitNote(m,"Saved","ok","sp-st");
advance(3999);seen.push([m.textContent,m.faded]);
advance(1);seen.push([m.textContent,m.faded]);
advance(KIT_NOTE_FADE_MS);seen.push([m.textContent,m.faded]);
process.stdout.write(JSON.stringify(seen))""")
        self.assertEqual(out, [["Saved", False], ["Saved", True], ["", False]])

    def test_errors_and_questions_stay(self):
        out = self.run_case(r"""
var e=node(),q=node();kitNote(e,"Not saved","err","sp-st");kitNote(q,"Keep 3 days?","","sp-st");advance(60000);
process.stdout.write(JSON.stringify([e.textContent,e.className,q.textContent]))""")
        self.assertEqual(out, ["Not saved", "sp-st err", "Keep 3 days?"])

    def test_a_later_note_cancels_the_fade_of_the_earlier(self):
        out = self.run_case(r"""
var m=node();kitNote(m,"Saved","ok","sp-st");advance(3000);kitNote(m,"Not saved","err","sp-st");advance(10000);
var n=node();kitNote(n,"Saved","ok","sp-st");advance(3000);kitNote(n,"Saved","ok","sp-st");advance(3000);var mid=n.textContent;advance(1400);
process.stdout.write(JSON.stringify([m.textContent,mid,n.textContent]))""")
        self.assertEqual(out, ["Not saved", "Saved", ""])


@unittest.skipUnless(NODE, "Node is needed to run the page's scripts")
class TestSettingsSearchMatches(unittest.TestCase):
    """The settings search finds rows by their label, help text and value, every word required, label hits first."""

    ENTRIES = [
        {"cat": "appearance", "where": "Appearance", "label": "Text size", "help": "The size of the hub's text.", "value": "15 px"},
        {"cat": "language", "where": "Language", "label": "Interface language", "help": "The language of the hub's own words.", "value": "English"},
        {"cat": "language", "where": "Language", "label": "Records language", "help": "The language new records are written in.", "value": "Deutsch"},
        {"cat": "data", "where": "Data and privacy", "label": "Keep chats (days)", "help": "Claude Code deletes older chats.", "value": "30"},
        {"cat": "appearance", "where": "Appearance", "label": "Density", "help": "How much fits on a screen, for any language.", "value": "Compact"},
    ]

    def find(self, q):
        code = (core("search-core", "search.js") + core("find-core", "settings.js")
                + "\nprocess.stdout.write(JSON.stringify(kitSettingsFind(%s,%s,50)))" % (json.dumps(self.ENTRIES), json.dumps(q)))
        return run_node(code)

    def test_label_matches_come_before_help_matches(self):
        out = self.find("language")
        self.assertEqual(out["n"], 3)
        self.assertEqual([i["label"] for i in out["items"]], ["Interface language", "Records language", "Density"])

    def test_every_word_must_match_across_label_help_and_value(self):
        self.assertEqual([i["label"] for i in self.find("records deutsch")["items"]], ["Records language"])
        self.assertEqual([i["label"] for i in self.find("keep 30")["items"]], ["Keep chats (days)"])
        self.assertEqual(self.find("keep 31")["n"], 0)

    def test_letters_fold_as_in_the_project_search(self):
        self.assertEqual([i["label"] for i in self.find("ＤＥＮＳＩＴＹ")["items"]], ["Density"])

    def test_an_empty_query_matches_nothing(self):
        self.assertEqual(self.find("   "), {"n": 0, "items": []})

    def test_an_item_keeps_its_place_and_category(self):
        item = self.find("chats")["items"][0]
        self.assertEqual((item["cat"], item["where"], item["k"]), ("data", "Data and privacy", 3))


# Runs inside the rendered hub, opened on a project's Decisions tab. Each step waits for the hub to react; the
# browser runs the waits in virtual time, so the four seconds of a saved note pass at once.
CHECKER = r"""
(function(){var out={steps:[]},q=document.getElementById("kit-q"),gear=document.getElementById("kit-gear"),crumb=document.getElementById("kit-crumb");
function wait(ms){return new Promise(function(r){setTimeout(r,ms)})}
function txt(n){return(n&&n.textContent||"").replace(/\s+/g," ").trim()}
function head(){var here=crumb&&crumb.querySelector("[aria-current]");return{hash:location.hash,crumb:!crumb.hidden,here:txt(here),current:here?here.getAttribute("aria-current"):null,
sep:crumb?crumb.querySelector(".kcrumb-sep").getAttribute("aria-hidden"):null,x:gear.classList.contains("is-close"),gear:gear.getAttribute("aria-label"),
place:q.placeholder,label:q.getAttribute("aria-label"),value:q.value,home:!document.getElementById("home").hidden,
project:!document.getElementById("pview").hidden,settings:!document.getElementById("kit-settings").hidden,y:Math.round(window.scrollY)}}
function type(v){q.value=v;q.dispatchEvent(new Event("input"))}
function key(target,k){target.dispatchEvent(new KeyboardEvent("keydown",{key:k,bubbles:true,cancelable:true}))}
function results(){var r=document.getElementById("kit-results");return{shown:!r.hidden,count:txt(r.querySelector(".kcount")),
links:[].map.call(r.querySelectorAll("a"),function(a){return a.getAttribute("href")}),first:txt(r.querySelector("a"))}}
async function go(){
document.body.style.minHeight="6000px";await wait(100);window.scrollTo(0,300);await wait(100);
type("kiln");await wait(200);out.start=head();
gear.click();await wait(200);out.open=head();
var sp=document.getElementById("kit-settings");out.backlinks=sp.querySelectorAll(".backlink").length;
var h1=sp.querySelector("h1");out.h1=h1?[txt(h1),h1.className]:null;
type("language");await wait(300);out.search=results();
var hit=document.querySelector('#kit-results a[href="#settings/language"]');if(hit){hit.click();await wait(300)}
out.reveal={hash:location.hash,hit:txt(document.querySelector("#kit-settings .hit>:first-child")).replace(/ Saved.*$/,"")};
type("zzqqxx");await wait(300);out.none=results();type("");await wait(200);
location.hash="#settings/appearance";await wait(200);
var b=document.querySelector('#kit-settings .seg button[aria-pressed="false"]');var row=b.closest(".sp-row");b.click();await wait(100);
var st=function(){var s=row.querySelector(".sp-st");return s?[txt(s),s.className]:null};out.note=[st()];
await wait(3800);out.note.push(st());await wait(400);out.note.push(st());await wait(800);out.note.push(st());
var field=document.createElement("input");sp.querySelector(".sp-page").appendChild(field);field.focus();key(field,"Escape");await wait(200);out.fieldEsc=head().settings;field.remove();
key(document.body,"Escape");await wait(300);out.closed=head();
gear.click();await wait(200);history.back();await wait(300);out.back=head();
gear.click();await wait(200);gear.click();await wait(300);out.xclick=head();
gear.click();await wait(200);document.querySelector(".kname").click();await wait(300);out.logo=head();
location.hash="#settings/assistants";await wait(300);
var ib=document.querySelector("#kit-settings .sp-info");if(ib){var pop=ib.parentNode.querySelector(".sp-infobox");ib.scrollIntoView({block:"center"});await wait(400);for(var n=0;n<3&&!pop.matches(":popover-open");n++){ib.click();await wait(200)}var nv=document.querySelector("#kit-settings .sp-nav");if(nv)nv.dispatchEvent(new Event("scroll"));await wait(50);var r=pop.getBoundingClientRect();
out.pop={open:pop.matches(":popover-open"),inside:r.left>=0&&r.top>=0&&r.right<=window.innerWidth&&r.bottom<=window.innerHeight&&r.width>0}}else out.pop=null;
}
go().catch(function(e){out.error=String(e&&e.stack||e)}).then(function(){var res=document.createElement("pre");res.id="view-check";res.textContent=JSON.stringify(out);document.body.appendChild(res)})})();
"""


class TestRenderedSettingsView(unittest.TestCase):
    """The hub as a person uses it: Settings opened from a project page, searched, changed and closed again."""

    @classmethod
    def setUpClass(cls):
        cls.browser = find_browser()
        if not cls.browser:
            if os.environ.get("KIT_REQUIRE_BROWSER") == "1":
                raise AssertionError("The release checks need Chrome, Chromium or Edge.")
            raise unittest.SkipTest("no Chrome, Chromium or Edge here to render the hub")
        tmp = tempfile.TemporaryDirectory(prefix="builder-settings-view-")
        cls.addClassCleanup(tmp.cleanup)
        sandbox = Path(tmp.name).resolve()
        profile = sandbox / "profile"
        (profile / ".builder").mkdir(parents=True)
        (profile / ".claude").mkdir()
        (profile / ".claude" / "CLAUDE.md").write_text((ROOT / "global" / "CLAUDE.md").read_text(encoding="utf-8"), encoding="utf-8")
        installed = profile / ".claude" / "builder-kit" / "tracker"
        install_tracker(installed)
        root = sandbox / "kiln"
        write_project(root, {})
        env = {k: v for k, v in os.environ.items() if k not in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR")}
        env.update(HOME=str(profile), USERPROFILE=str(profile), CODEX_HOME=str(profile / ".codex"), CLAUDE_CONFIG_DIR=str(profile / ".claude"),
                   BUILDER_PROJECTS_LIST=str(profile / ".builder" / "projects.md"), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
        done = subprocess.run([sys.executable, str(installed / "trail.py"), "--host", "claude", "render", str(root)], cwd=sandbox, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=120)
        if done.returncode:
            raise AssertionError(done.stdout + done.stderr)
        html = (profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        cls.key = re.search(r'<template data-project="([^"]+)"', html).group(1)
        end = html.rindex("</script>")
        page = sandbox / "hub-view.html"
        page.write_text(html[:end] + CHECKER + html[end:], encoding="utf-8")
        shot = subprocess.run([cls.browser, "--headless=new", "--no-first-run", "--disable-extensions", "--user-data-dir=" + str(sandbox / "browser"),
                               "--virtual-time-budget=60000", "--dump-dom", page.as_uri() + "#project/" + cls.key + "/decisions"],
                              capture_output=True, text=True, encoding="utf-8", timeout=180)
        m = re.search(r'<pre id="view-check">(.*?)</pre>', shot.stdout, re.S)
        if not m:
            raise AssertionError("the checker did not run: " + shot.stderr[-2000:])
        cls.out = json.loads(m.group(1).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
        if cls.out.get("error"):
            raise AssertionError(cls.out["error"])

    def test_no_breadcrumb_outside_settings(self):
        start = self.out["start"]
        self.assertTrue(start["project"])
        self.assertEqual((start["crumb"], start["x"], start["gear"]), (False, False, "Settings"))
        self.assertEqual(start["place"], "Search this project")

    def test_settings_shows_the_breadcrumb_and_the_close_button(self):
        o = self.out["open"]
        self.assertTrue(o["settings"])
        self.assertEqual((o["crumb"], o["here"], o["current"], o["sep"]), (True, "Settings", "page", "true"))
        self.assertEqual((o["x"], o["gear"]), (True, "Close settings"))
        self.assertEqual(self.out["backlinks"], 0)
        self.assertEqual(self.out["h1"], ["Settings", "vh"])

    def test_the_search_box_searches_settings_with_its_own_text(self):
        o = self.out["open"]
        self.assertEqual((o["place"], o["value"]), ("Search settings", ""))
        self.assertNotEqual(o["label"], self.out["start"]["label"])
        s = self.out["search"]
        self.assertTrue(s["shown"])
        self.assertIn("#settings/language", s["links"])
        self.assertEqual(self.out["reveal"]["hash"], "#settings/language")
        self.assertRegex(self.out["reveal"]["hit"], "(?i)language")
        self.assertEqual(self.out["none"]["count"], "No setting matches.")
        self.assertEqual(self.out["none"]["links"], [])

    def test_a_saved_note_fades_after_four_seconds(self):
        first, at_39, at_43, at_51 = self.out["note"]
        self.assertEqual(first[1], "sp-st ok")
        self.assertEqual(at_39[0], first[0])
        self.assertIn("sp-fade", at_43[1])
        self.assertEqual(at_51[0], "")

    def test_escape_in_a_field_leaves_settings_open(self):
        self.assertTrue(self.out["fieldEsc"])

    def test_escape_returns_to_the_view_settings_opened_from(self):
        c = self.out["closed"]
        self.assertEqual(c["hash"], "#project/%s/decisions" % self.key)
        self.assertTrue(c["project"])
        self.assertEqual((c["crumb"], c["x"], c["gear"]), (False, False, "Settings"))
        self.assertEqual((c["place"], c["value"]), ("Search this project", "kiln"))
        self.assertEqual(c["y"], self.out["start"]["y"])

    def test_the_browser_back_button_leaves_settings(self):
        b = self.out["back"]
        self.assertEqual(b["hash"], "#project/%s/decisions" % self.key)
        self.assertEqual((b["settings"], b["crumb"], b["x"]), (False, False, False))

    def test_the_close_button_returns_to_the_opening_view(self):
        x = self.out["xclick"]
        self.assertEqual(x["hash"], "#project/%s/decisions" % self.key)
        self.assertEqual((x["settings"], x["project"], x["x"]), (False, True, False))

    def test_the_logo_goes_home_from_settings(self):
        lg = self.out["logo"]
        self.assertTrue(lg["home"])
        self.assertEqual((lg["settings"], lg["crumb"], lg["x"], lg["place"]), (False, False, False, "Search all projects"))

    def test_an_info_popover_opens_on_top_inside_the_window(self):
        self.assertEqual(self.out["pop"], {"open": True, "inside": True})


if __name__ == "__main__":
    unittest.main()
