# ABOUTME: Keeps every Settings row in the one layout of tracker/DESIGN.md ("Settings rows"), so sections cannot drift.
# ABOUTME: Reads settings.js for rows built by hand, then renders the hub in a browser and checks each row it draws.

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_language_tracker import install_tracker, write_project

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
SETTINGS_JS = TRACKER / "templates" / "scripts" / "settings.js"
KIT_GLOBAL = ROOT / "global"

# The only helpers allowed to build the parts of a row: the row itself and the labelled pair of switches.
ROW_BUILDERS = ("row", "pair")
# Text fields come only from these helpers, which give them the full-width class.
FIELD_BUILDERS = ("input", "area")
# Inputs that are not text fields: a hidden file picker, a check box, a choice button, a colour swatch, a number of
# days, which keeps the width of a number.
NOT_TEXT = ("file", "checkbox", "radio", "color", "number")


def strip_comments(js):
    """The script without its /* */ comments, which may name classes they do not create."""
    return re.sub(r"/\*.*?\*/", "", js, flags=re.S)


def matching(js, start, open_ch, close_ch):
    """The index just after the bracket that closes the one at `start`, skipping string literals."""
    depth, i, quote = 0, start, None
    while i < len(js):
        ch = js[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise AssertionError("unbalanced %s at %d" % (open_ch, start))


def function_span(js, name):
    """(start, end) of `function name(...){...}` in the script."""
    m = re.search(r"function %s\(" % re.escape(name), js)
    if not m:
        raise AssertionError("settings.js has no function %s" % name)
    body = js.index("{", matching(js, m.end() - 1, "(", ")"))
    return m.start(), matching(js, body, "{", "}")


def call_args(js, open_paren):
    """The top-level arguments of the call whose ( is at `open_paren`."""
    end = matching(js, open_paren, "(", ")")
    inner, args, depth, quote, cur = js[open_paren + 1:end - 1], [], 0, None, ""
    for i, ch in enumerate(inner):
        if quote:
            cur += ch
            if ch == quote and inner[i - 1] != "\\":
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            args.append(cur)
            cur = ""
            continue
        cur += ch
    if cur.strip():
        args.append(cur)
    return args


class TestSettingsSource(unittest.TestCase):
    def test_release_checks_require_the_rendered_browser_suite_before_packaging(self):
        workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn('KIT_REQUIRE_BROWSER: "1"', workflow)
        self.assertLess(workflow.index("unittest discover -s tests"), workflow.index("release/build_packages.py"))

    """settings.js builds rows only through row() and pair(), so a section cannot place a help line its own way."""

    @classmethod
    def setUpClass(cls):
        cls.js = strip_comments(SETTINGS_JS.read_text(encoding="utf-8"))

    def outside(self, names):
        """The script with the named helpers cut out."""
        spans = sorted(function_span(self.js, n) for n in names)
        out, last = "", 0
        for a, b in spans:
            out += self.js[last:a]
            last = b
        return out + self.js[last:]

    def test_only_row_and_pair_create_row_parts(self):
        rest = self.outside(ROW_BUILDERS)
        creates = re.compile(r"""(?:\bel\(\s*"[a-z0-9]+"\s*,\s*"|className\s*=\s*"|classList\.add\(\s*")[^"]*\b(sp-(?:help|row|lab|ctl))\b""")
        found = sorted({m.group(1) + " at char %d" % m.start() for m in creates.finditer(rest)})
        self.assertEqual(found, [], "build these through row() or pair() instead")

    def test_toggle_takes_no_label(self):
        start, _end = function_span(self.js, "toggle")
        params = call_args(self.js, self.js.index("(", start))
        self.assertEqual(len(params), 2, "toggle(on, fn): what a switch does goes in its row's help line")
        bad = []
        for m in re.finditer(r"(?<![\w.])toggle\(", self.js):
            if self.js[max(0, m.start() - 9):m.start()] == "function ":
                continue
            args = call_args(self.js, m.end() - 1)
            if len(args) > 2:
                bad.append(self.js[m.start():m.start() + 80])
        self.assertEqual(bad, [])

    def test_text_fields_are_full_width(self):
        for name in FIELD_BUILDERS:
            a, b = function_span(self.js, name)
            self.assertIn("sp-full", self.js[a:b], "%s() gives its field the full-width class" % name)
        a, b = function_span(self.js, "area")
        rest = self.js[:a] + self.js[b:]
        self.assertNotIn('el("textarea"', rest, "every text area comes from area()")
        rest = self.outside(FIELD_BUILDERS + ("toggle", "colourCtl"))
        bad = []
        for m in re.finditer(r'el\("input"[,)]', rest):
            near = rest[m.end():m.end() + 160]
            if not re.search(r'\.type\s*=\s*"(%s)"' % "|".join(NOT_TEXT), near):
                bad.append(rest[max(0, m.start() - 40):m.end() + 60])
        self.assertEqual(bad, [], "a text field comes from input() or area()")

    def test_no_line_per_control_about_the_file_copy(self):
        self.assertNotIn('"open from shortcut to change"', self.js)

    def test_a_kit_text_is_edited_only_in_the_one_edit_view(self):
        # tracker/DESIGN.md, "Editing a kit text": instRow() builds the only edit view of a text with a kit original.
        rest = self.outside(("instRow",))
        found = sorted(set(re.findall(r'"[^"]*\b(sp-(?:idiff|itools|itext|iacts))\b', rest)))
        self.assertEqual(found, [], "build the edit view of a kit text in instRow()")
        a, b = function_span(self.js, "instRow")
        self.assertNotIn("show difference", self.js[a:b], "the difference is open in the edit view, with no toggle")
        self.assertNotIn("reset to kit", self.js, "Restore kit version and Restore all are the ways back to the kit's original")

    def test_the_info_popup_is_built_in_one_place(self):
        rest = self.outside(("infoButton",))
        self.assertNotIn("sp-infobox", rest)
        a, b = function_span(self.js, "infoButton")
        self.assertIn("sp-infobox", self.js[a:b])


def find_browser():
    for name in ("chrome", "google-chrome", "chromium", "chromium-browser", "msedge"):
        path = shutil.which(name)
        if path:
            return path
    for path in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if os.path.isfile(path):
            return path
    return None


# Runs inside the rendered hub: opens the project's settings dialog and every Settings section, checks each row
# and writes what it found into the page, where the dumped page carries it back.
CHECKER = r"""
(function(){var out={sections:{},count:{},dialog:[],copy:{},kind:null,mail:null},cats=[];
function txt(n){return(n&&n.textContent||"").replace(/\s+/g," ").trim().slice(0,50)}
function rows(scope,where){var bad=[];
[].forEach.call(scope.querySelectorAll(".sp-row"),function(r,i){var k=[].slice.call(r.children),name=where+" row "+(i+1)+" "+txt(k[0]);
var labs=k.filter(function(c){return c.tagName==="LABEL"||c.classList.contains("sp-lab")}),ctls=k.filter(function(c){return c.classList.contains("sp-ctl")});
if(k.length!==2||labs.length!==1||ctls.length!==1||k[0]!==labs[0]){bad.push(name+": not a label then a control column");return}
var kids=[].slice.call(ctls[0].children),seen=false;if(!kids.length||kids[0].classList.contains("sp-help"))bad.push(name+": the control does not come first");
kids.forEach(function(x){if(x.classList.contains("sp-help"))seen=true;else if(seen)bad.push(name+": a help line above part of the control")})});
[].forEach.call(scope.querySelectorAll(".sp-help"),function(h){if(!h.parentNode.classList.contains("sp-ctl"))bad.push(where+": a help line outside a control column: "+txt(h))});
[].forEach.call(scope.querySelectorAll("textarea,input"),function(f){var t=(f.getAttribute("type")||"text").toLowerCase();
if((f.tagName==="TEXTAREA"||["text","search","email","url"].indexOf(t)>=0)&&!f.closest(".kh-colour")&&!f.classList.contains("sp-full"))bad.push(where+": a text field that is not full width")});
[].forEach.call(scope.querySelectorAll("input.kh-switch"),function(s){var p=s.parentNode;if(!p.classList.contains("sp-ctl")&&!p.classList.contains("sp-pair-item"))bad.push(where+": a switch with a label of its own")});
[].forEach.call(scope.querySelectorAll(".sp-sub"),function(h){var n=h.nextElementSibling;if(!n||!n.classList.contains("sp-lede"))bad.push(where+": sub-heading without its intro line: "+txt(h))});
return bad}
function head(page,where){var k=[].slice.call(page.children),bad=[];
if(!k[0]||k[0].tagName!=="H2")bad.push(where+": does not start with its heading");
if(!k[1]||!k[1].classList.contains("sp-lede"))bad.push(where+": no intro line under the heading");
else if(page.querySelector(".sp-row")){var third=k[2],group=third&&third.classList.contains("sp-group")&&third.querySelector(".sp-row");
if(!(third&&(third.classList.contains("sp-row")||group)))bad.push(where+": something other than a row under the intro: "+(third?third.className||third.tagName:"nothing"))}
return bad}
var pv=document.getElementById("pview"),b=pv&&pv.querySelector("[data-psettings]");
if(b){b.click();var pg=document.querySelector("#kit-psettings .sp-page");if(pg){out.dialog=rows(pg,"project settings");out.copy.dialog=document.querySelectorAll("#kit-psettings .sp-copy").length}
else out.dialog=["the project settings dialog did not open"];document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape"}))}
else out.dialog=["no project settings button"];
[].forEach.call(document.querySelectorAll("#kit-settings .sp-nav a[data-cat]"),function(a){cats.push(a.getAttribute("data-cat"))});
if(!cats.length&&window.kitSettings){window.kitSettings.show("appearance");[].forEach.call(document.querySelectorAll("#kit-settings .sp-nav a[data-cat]"),function(a){cats.push(a.getAttribute("data-cat"))})}
cats.forEach(function(c){window.kitSettings.show(c);var page=document.querySelector("#kit-settings .sp-page");
out.sections[c]=head(page,c).concat(rows(page,c));out.count[c]=page.querySelectorAll(".sp-row").length;out.copy[c]=document.querySelectorAll("#kit-settings .sp-copy").length;
if(c==="assistants"){out.assistants={tabs:[].map.call(page.querySelectorAll("[role=tab]"),txt),panel:page.querySelectorAll(".sp-aspanel").length,rows:[].map.call(page.querySelectorAll(".sp-row>:first-child"),txt),selects:[].map.call(page.querySelectorAll(".sp-row select"),function(s){
return{value:s.value,options:[].map.call(s.options,function(o){return o.textContent}),groups:s.querySelectorAll("optgroup").length}})}}
if(c==="decisions")out.decisions=[].map.call(page.querySelectorAll(".sp-row>:first-child"),txt);
if(c==="instructions"){var yg=page.querySelector("#sp-you");out.you={title:txt(yg&&yg.querySelector(".sp-sub")),info:!!(yg&&yg.querySelector("button.sp-info")),rows:yg?[].map.call(yg.querySelectorAll(".sp-row>:first-child"),txt):[]};
var li=page.querySelector('li.sp-inst[data-mark="edited"]'),ins={pills:[],differs:page.querySelectorAll(".sp-differs").length,same:/make them the same/i.test(page.textContent)};
if(li){ins.pills=[].map.call(li.querySelectorAll(".sp-ihead .imark"),txt);ins.origin=txt(li.querySelector(".sp-iorigin"));ins.tags=[].map.call(li.querySelectorAll(".sp-ihead .sp-iadots [aria-label]"),function(n){return n.getAttribute("aria-label")||""});ins.hosttabs=page.querySelectorAll("[role=tab]").length;var eb=li.querySelector(".sp-edit");if(eb)eb.click();var ed=li.querySelector(".sp-ibody");
if(ed&&!ed.hidden){ins.order=[].map.call(ed.children,function(k){return k.hidden?"":k.classList.contains("sp-idiff")?"diff":k.classList.contains("sp-itools")?"tools":k.classList.contains("sp-itext")?"text":k.classList.contains("sp-iacts")?"actions":k.className}).filter(Boolean);
var dk=ed.querySelector(".sp-idiff .kdiff");ins.diff=dk?{del:dk.querySelectorAll(".kd-del.kd").length,add:dk.querySelectorAll(".kd-add.kd").length,sum:txt(dk.querySelector(".kdiff-sum")),toggle:!!ed.querySelector(".sp-idiff .kx-btn")}:null;
ins.tools=[].map.call(ed.querySelectorAll(".sp-itools button"),txt);ins.cols=[].map.call(ed.querySelectorAll(".sp-col"),function(c){var h=c.querySelector(".sp-colhead .htag"),q=c.querySelector(".sp-colhead .sp-colpath"),r=c.querySelector(":scope>button");return[txt(h),!!q,r?txt(r):""]});var ac=ed.querySelector(".sp-iacts");ins.acts=ac?[].map.call(ac.querySelectorAll("button"),function(b){return[txt(b),b.disabled]}):[];
var tb=ed.querySelector(".sp-itools button");if(tb){tb.disabled=false;tb.click();ins.opened=[txt(tb),!ed.querySelector(".sp-itext").hidden]}}}out.instructions=ins}
if(c==="feedback"){out.kind=page.querySelectorAll('.seg button[aria-pressed="true"]').length;var m=page.querySelector("button.primary");out.mail=m?m.disabled:null}});
var res=document.createElement("pre");res.id="rows-check";res.textContent=JSON.stringify(out);document.body.appendChild(res)})();
"""


class TestRenderedRows(unittest.TestCase):
    """The hub as a person sees it: every row a label, then a control column whose help lines come after the control."""

    @classmethod
    def setUpClass(cls):
        cls.browser = find_browser()
        if not cls.browser:
            if os.environ.get("KIT_REQUIRE_BROWSER") == "1":
                raise AssertionError("The release checks need Chrome, Chromium or Edge.")
            raise unittest.SkipTest("no Chrome, Chromium or Edge here to render the hub")
        tmp = tempfile.TemporaryDirectory(prefix="builder-settings-rows-")
        cls.addClassCleanup(tmp.cleanup)
        sandbox = Path(tmp.name).resolve()
        profile = sandbox / "profile"
        (profile / ".builder").mkdir(parents=True)
        (profile / ".claude").mkdir()
        # A plan above the base tier and a pinned model id that is no longer a choice, as an older file may hold.
        own = (KIT_GLOBAL / "CLAUDE.md").read_text(encoding="utf-8").replace("Plans: Claude Code=unknown", "Plans: Claude Code=Max 20x")
        own = own.replace("Reviewer=auto", "Reviewer=claude-opus-5-5")
        own = own.replace("skip the rest of this file,", "skip the rest of this file at once,")
        (profile / ".claude" / "CLAUDE.md").write_text(own, encoding="utf-8")
        installed = profile / ".claude" / "builder-kit" / "tracker-3.0.0"
        install_tracker(installed)
        # The kit's original texts beside the tracker, as the install puts them, so a changed paragraph shows as changed.
        shutil.copytree(KIT_GLOBAL, installed / "global")
        root = sandbox / "kiln"
        write_project(root, {})
        env = {k: v for k, v in os.environ.items() if k not in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR")}
        env.update(HOME=str(profile), USERPROFILE=str(profile), CODEX_HOME=str(profile / ".codex"), CLAUDE_CONFIG_DIR=str(profile / ".claude"),
                   BUILDER_PROJECTS_LIST=str(profile / ".builder" / "projects.md"), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
        import sys
        done = subprocess.run([sys.executable, str(installed / "trail.py"), "--host", "claude", "render", str(root)], cwd=sandbox, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=120)
        if done.returncode:
            raise AssertionError(done.stdout + done.stderr)
        html = (profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        key = re.search(r'<template data-project="([^"]+)"', html).group(1)
        end = html.rindex("</script>")
        page = sandbox / "hub-check.html"
        page.write_text(html[:end] + CHECKER + html[end:], encoding="utf-8")
        shot = subprocess.run([cls.browser, "--headless=new", "--no-first-run", "--disable-extensions", "--user-data-dir=" + str(sandbox / "browser"),
                               "--dump-dom", page.as_uri() + "#project/" + key], capture_output=True, text=True, encoding="utf-8", timeout=120)
        m = re.search(r'<pre id="rows-check">(.*?)</pre>', shot.stdout, re.S)
        if not m:
            raise AssertionError("the checker did not run: " + shot.stderr[-2000:])
        cls.out = json.loads(m.group(1).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))

    def test_every_section_has_heading_intro_and_rows_in_the_one_layout(self):
        self.assertGreaterEqual(len(self.out["sections"]), 10)
        # Skills and Hooks are the shared table. Their rows are not settings rows, so a closed page can have none.
        self.assertEqual([c for c, n in self.out["count"].items() if not n and c not in ("skills", "hooks")], [])
        problems = [p for c in self.out["sections"].values() for p in c]
        self.assertEqual(problems, [])

    def test_project_settings_use_the_same_rows(self):
        self.assertEqual(self.out["dialog"], [])

    def test_a_file_copy_says_once_that_it_cannot_save(self):
        self.assertEqual(set(self.out["copy"].values()), {1})

    def test_assistant_rows_in_the_owners_order(self):
        self.assertEqual(self.out["assistants"]["rows"], ["Assistant", "Builder Kit for Claude Code", "Subscription plan",
                                                          "Orchestrator mode", "Orchestrator model", "Helper model", "Reviewer model",
                                                          "Decision and lesson audit model"])

    def test_every_supported_assistant_has_a_tab_with_its_on_or_off_mark(self):
        self.assertEqual(self.out["assistants"]["tabs"], ["Claude Code On", "Codex Off", "Antigravity (App and CLI) Off", "Grok Build Off"])
        # The place under the switch where its answers open, empty until the switch is used.
        self.assertEqual(self.out["assistants"]["panel"], 1)

    def test_plan_is_a_dropdown_and_models_are_families_with_recommendations(self):
        plan, orch, helper, reviewer, audit = self.out["assistants"]["selects"]
        self.assertEqual(plan["options"], ["Not set", "Free", "Pro ($20 a month)", "Max ($100 a month, 5x Pro)",
                                           "Ultra ($200 a month, 10x Pro a week, no 5-hour limit)", "Team Standard ($25 a seat a month)",
                                           "Team Premium ($125 a seat a month)", "Enterprise ($20 a seat a month plus usage at API rates)"])
        # The fixture's file says Max 20x, the plan's earlier name: the list selects Ultra.
        self.assertEqual(plan["value"], "Ultra")
        own = ["Use the assistant's own setting", "Let the assistant choose"]
        self.assertEqual(orch["options"], own + ["Fable (recommended)", "Opus (recommended)", "Sonnet", "Haiku"])
        # On a plan above the base tier the helper is recommended Opus.
        self.assertEqual(helper["options"], own + ["Fable", "Opus (recommended)", "Sonnet", "Haiku"])
        self.assertEqual(audit["options"], own + ["Fable", "Opus (recommended)", "Sonnet", "Haiku"])
        self.assertEqual([s["groups"] for s in (orch, helper, reviewer, audit)], [0, 0, 0, 0])

    def test_a_value_that_is_no_choice_stays_shown_from_the_file(self):
        reviewer = self.out["assistants"]["selects"][3]
        self.assertEqual(reviewer["value"], "claude-opus-5-5")
        self.assertEqual(reviewer["options"][-1], "claude-opus-5-5 (from your file)")

    def test_a_changed_kit_text_has_custom_origin_and_a_customized_mark(self):
        ins = self.out["instructions"]
        self.assertEqual(ins["pills"], ["Customized"])
        self.assertEqual(ins["origin"], "Custom")
        # Each instruction names the assistants where it is active; the Instructions page has no assistant tabs.
        self.assertEqual(ins["tags"], ["Claude Code"])
        self.assertEqual(ins["hosttabs"], 0)
        self.assertEqual((ins["differs"], ins["same"]), (0, False))

    def test_the_edit_view_shows_the_difference_then_the_tools_then_the_actions(self):
        ins = self.out["instructions"]
        self.assertEqual(ins["order"], ["diff", "tools", "actions"])
        # Open by default, with no toggle to show it: a summary line and the changed line in red and green.
        self.assertEqual(ins["diff"]["toggle"], False)
        self.assertGreaterEqual(ins["diff"]["del"], 1)
        self.assertGreaterEqual(ins["diff"]["add"], 1)
        self.assertEqual(ins["diff"]["sum"], "1 line changed")
        self.assertEqual(ins["tools"], ["Edit the text", "Restore all"])
        # One column per enabled assistant: its name, its file and its own way back to the kit's original.
        self.assertEqual(ins["cols"], [["Claude Code", True, "Restore kit version"]])
        # Cancel at the bottom left, Save at the bottom right, off until the text changed.
        self.assertEqual(ins["acts"], [["Cancel", False], ["Save", True]])
        self.assertEqual(ins["opened"], ["Hide the text", True])

    def test_the_review_counts_and_personalization_sit_in_the_one_layout(self):
        self.assertEqual(self.out["decisions"], ["Decisions before a review", "Reviewer", "Lessons before a compaction"])
        you = self.out["you"]
        self.assertTrue(you["title"].startswith("User personalization"))
        self.assertTrue(you["info"])
        self.assertEqual(you["rows"], ["Name", "Role", "Tone"])

    def test_feedback_kind_starts_unchosen_and_the_email_waits_for_it(self):
        self.assertEqual(self.out["kind"], 0)
        self.assertIs(self.out["mail"], True)




class TestFeedbackAssistantLine(unittest.TestCase):
    """The global file's version is the kit's; the feedback email must not present it as the assistant's version."""

    def test_the_assistant_line_names_the_assistant_only(self):
        src = (Path(__file__).resolve().parents[1] / "tracker" / "templates" / "scripts" / "settings.js").read_text(encoding="utf-8")
        line = src[src.index('"assistant: "'):src.index('"os: "')]
        self.assertNotIn("version", line)


class TestOpenInstruction(unittest.TestCase):
    """An opened instruction is marked on its row, eases in and out, and shows its file path as a tag by the assistant."""

    def test_open_state_animation_and_path_tag(self):
        root = Path(__file__).resolve().parents[1] / "tracker"
        js = (root / "templates" / "scripts" / "settings.js").read_text(encoding="utf-8")
        css = (root / "templates" / "styles" / "base.css").read_text(encoding="utf-8")
        self.assertIn('li.classList.toggle("sp-open",on)', js)
        self.assertIn('hd.appendChild(lit("code","sp-colpath"', js)
        self.assertIn(".sp-inst.sp-open{", css)
        self.assertIn("@keyframes kh-instr-close", css)

if __name__ == "__main__":
    unittest.main()
