# ABOUTME: Checks Settings > Instructions as a weighted table and the Kit setup wording that says what each step does.
# ABOUTME: Covers token weights, group filtering, instruction origins, sorting and the installer's check report.

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_language_tracker import load_tracker

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
KIT_GLOBAL = ROOT / "global"
SETTINGS_JS = TRACKER / "templates" / "scripts" / "settings.js"
NODE = shutil.which("node")
sys.path.insert(0, str(TRACKER))

import hub_kit  # noqa: E402
import hub_service as hs  # noqa: E402
import hub_theme as ht  # noqa: E402

GROUP_TOKENS = ["--kh-chart-instr-" + k for k in ("global", "orchestrator", "helper", "reviewer", "any")]


def interface(code):
    text = (ROOT / "languages" / "interface" / (code + ".md")).read_text(encoding="utf-8").replace("\r\n", "\n")
    if text.startswith("## Interface\n"):
        text = text.split("\n", 1)[1]
    elif "\n## Interface\n" in text:
        text = text.split("\n## Interface\n", 1)[1]
    return dict(re.findall(r"(?m)^- (.+?) = (.*)$", text))


def pack_files():
    """Every pack file the assistant or the hub reads, so a removed key cannot linger in either."""
    folders = (ROOT / "languages", ROOT / "languages" / "interface")
    return [p for folder in folders for p in sorted(folder.glob("*.md")) if p.name != "README.md"]


class TestTokenEstimate(unittest.TestCase):
    """An instruction's weight uses the estimate of the project page's session start context, so the two agree."""

    def test_the_same_divisor_and_rounding_as_the_session_start_context(self):
        trail = load_tracker()
        self.assertEqual(hub_kit.TOKEN_DIV, trail.CTX_DIV)
        for text in ("", "a", "abcd", "x" * 1000, "Ünïcödé text, " * 37):
            with self.subTest(n=len(text)):
                self.assertEqual(hub_kit.estimate_tokens(text), int(round(len(text) / trail.CTX_DIV)))
        self.assertEqual(hub_kit.estimate_tokens(None), 0)


class TestStateWeights(unittest.TestCase):
    """The state gives every instruction and every own skill its weight, also when its text travels once by reference."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-weights-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        (self.home / ".codex").mkdir()
        shutil.copy(KIT_GLOBAL / "CLAUDE.md", self.home / ".claude" / "CLAUDE.md")
        shutil.copy(KIT_GLOBAL / "AGENTS.md", self.home / ".codex" / "AGENTS.md")
        self.skill = (ROOT / "skills" / "checkpoint" / "SKILL.md").read_text(encoding="utf-8")
        self.claude_copy = self.skill + "\n" + "A longer line of Claude's own. " * 20 + "\n"
        for path, text in ((self.home / ".claude" / "skills" / "checkpoint" / "SKILL.md", self.claude_copy),
                           (self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md", self.skill)):
            path.parent.mkdir(parents=True)
            path.write_bytes(text.encode("utf-8"))
        own = self.home / ".claude" / "skills" / "release-notes" / "SKILL.md"
        own.parent.mkdir(parents=True)
        self.own_text = hs.skill_text("release-notes", "When a release is cut.", "Write the notes.")
        own.write_bytes(self.own_text.encode("utf-8"))
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(KIT_GLOBAL))
        self.st = hs.state(self.paths)

    def test_every_instruction_has_a_weight(self):
        self.assertTrue(self.st["copies"])
        for e in self.st["copies"]:
            with self.subTest(id=e["id"]):
                self.assertIsInstance(e["tokens"], int)
                for c in e["copies"].values():
                    self.assertIsInstance(c["tokens"], int)

    def test_a_copy_weighs_its_own_text_and_the_instruction_its_largest_active_copy(self):
        e = next(x for x in self.st["copies"] if ":skill:checkpoint:" in x["id"])
        # A copy this long travels once in the state's shared texts; its weight is the estimate of that text.
        text = {k: self.st["texts"][c["tref"]] if c["tref"] else c["text"] for k, c in e["copies"].items()}
        self.assertIn("A longer line of Claude's own.", text["claude"])
        self.assertEqual(e["copies"]["claude"]["tokens"], hub_kit.estimate_tokens(text["claude"]))
        self.assertEqual(e["copies"]["codex"]["tokens"], hub_kit.estimate_tokens(text["codex"]))
        self.assertEqual(e["tokens"], e["copies"]["claude"]["tokens"])
        self.assertGreater(e["tokens"], e["copies"]["codex"]["tokens"])

    def test_a_paragraph_of_the_global_file_weighs_its_text(self):
        e = next(x for x in self.st["copies"] if x["kind"] == "core")
        c = e["copies"]["claude"]
        self.assertEqual(c["tokens"], hub_kit.estimate_tokens(c["text"]))
        self.assertGreater(c["tokens"], 0)

    def test_an_own_skill_has_its_weight(self):
        own = self.st["hosts"][0]["own_skills"][0]
        self.assertEqual((own["name"], own["tokens"]), ("release-notes", hub_kit.estimate_tokens(self.own_text)))

    def test_a_removed_copy_weighs_nothing(self):
        self.assertEqual(hub_kit.copy_weight({"status": "removed", "tokens": 50}), 0)
        self.assertEqual(hub_kit.copy_weight({"status": "changed", "tokens": 50}), 50)


class TestRoleGroups(unittest.TestCase):
    """Each text belongs to the roles that load it: the skills say so in their front matter, the rest by what loads them."""

    def test_every_kit_skill_names_its_roles(self):
        for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
            with self.subTest(skill=path.parent.name):
                roles = hub_kit.front_matter_roles(path.read_text(encoding="utf-8"))
                self.assertTrue(roles)
                self.assertEqual([r for r in roles if r not in hub_kit.ROLE_GROUPS], [])

    def test_front_matter_roles_reads_one_or_more(self):
        text = "---\nname: x\ndescription: y\nroles: orchestrator, helper\n---\n\n# x\n\nroles: reviewer\n"
        self.assertEqual(hub_kit.front_matter_roles(text), ["orchestrator", "helper"])
        # A roles line below the front matter is part of the text, not a role.
        self.assertEqual(hub_kit.front_matter_roles("---\nname: x\n---\n\nroles: helper\n"), [])
        self.assertEqual(hub_kit.front_matter_roles("---\r\nname: x\r\nroles: on-request\r\n---\r\n"), ["any"])
        self.assertEqual(hub_kit.front_matter_roles("---\nroles: any\n---\n"), ["any"])
        self.assertEqual(hub_kit.front_matter_roles("---\nroles: helper, nobody\n---\n"), ["helper"])

    def test_texts_without_front_matter_go_by_what_loads_them(self):
        r = hub_kit.instruction_roles
        self.assertEqual(r("core", "", "", "load protocol"), (["global"], True))
        self.assertEqual(r("core", "", "folder check", "find the folder"), (["global"], True))
        self.assertEqual(r("core", "", "", "language"), (["orchestrator"], True))
        self.assertEqual(r("protocol", "protocol", "", ""), (["orchestrator"], True))
        self.assertEqual(r("hooks", "hooks", "task rules", ""), (["global"], True))
        self.assertEqual(r("language", "language:en", "", ""), (["any"], False))
        self.assertEqual(r("roles", "role:builder-helper", "task rules", ""), (["helper"], True))
        self.assertEqual(r("roles", "role:builder-reviewer", "task rules", ""), (["reviewer"], True))
        # A role skill is what its role reads first; any other skill loads when it is needed.
        self.assertEqual(r("roles", "skill:role-helper", "", "", ["helper"]), (["helper"], True))
        self.assertEqual(r("skills", "skill:checkpoint", "", "", ["orchestrator"]), (["orchestrator"], False))
        self.assertEqual(r("skills", "skill:mine", "", "", []), (["any"], False))

    def test_the_state_carries_the_roles(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-roles-")
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve() / "home"
        (home / ".builder").mkdir(parents=True)
        (home / ".claude").mkdir()
        shutil.copy(KIT_GLOBAL / "CLAUDE.md", home / ".claude" / "CLAUDE.md")
        for name in ("checkpoint", "role-helper", "create-theme"):
            dest = home / ".claude" / "skills" / name / "SKILL.md"
            dest.parent.mkdir(parents=True)
            shutil.copy(ROOT / "skills" / name / "SKILL.md", dest)
        own = home / ".claude" / "skills" / "release-notes" / "SKILL.md"
        own.parent.mkdir(parents=True)
        own.write_bytes(hs.skill_text("release-notes", "When a release is cut.", "Write the notes.").encode("utf-8"))
        st = hs.state(hs.Paths(str(home), {"HOME": str(home), "USERPROFILE": str(home)}, str(KIT_GLOBAL)))
        by = {e["id"].split(":")[2] if e["id"].startswith("kit:skill:") else e["id"]: e for e in st["copies"]}
        self.assertEqual((by["checkpoint"]["roles"], by["checkpoint"]["start"]), (["orchestrator"], False))
        self.assertEqual((by["role-helper"]["roles"], by["role-helper"]["start"]), (["helper"], True))
        self.assertEqual(by["create-theme"]["roles"], ["any"])
        self.assertEqual(by["core:your role first"]["roles"], ["global"])
        self.assertEqual(by["core:your language"]["roles"], ["orchestrator"])
        self.assertEqual(st["hosts"][0]["own_skills"][0]["roles"], ["any"])


class TestTableCore(unittest.TestCase):
    """Run the table's grouping, row labels and sort orders in Node."""

    ROWS = [
        {"id": "core:switch", "roles": ["global"], "start": True, "title": "Your role first", "tokens": 160, "mark": "kit", "order": 0},
        {"id": "core:rail", "roles": ["global"], "start": True, "title": "No task, no work", "tokens": 70, "mark": "edited", "order": 1},
        {"id": "core:lang", "roles": ["orchestrator"], "start": True, "title": "Your language", "tokens": 40, "mark": "kit", "order": 2},
        {"id": "core:own", "roles": ["global"], "start": True, "title": "always answer briefly", "tokens": 20, "mark": "yours", "order": 3},
        {"id": "kit:skill:role-orchestrator", "roles": ["orchestrator"], "start": True, "title": "Role orchestrator", "tokens": 1700, "mark": "kit", "order": 4},
        {"id": "kit:protocol:1", "roles": ["orchestrator"], "start": True, "title": "Records", "tokens": 900, "mark": "kit", "order": 5},
        {"id": "kit:skill:checkpoint", "roles": ["orchestrator"], "start": False, "title": "Checkpoint", "tokens": 1100, "mark": "edited", "order": 6},
        {"id": "kit:skill:role-helper", "roles": ["helper"], "start": True, "title": "Role helper", "tokens": 420, "mark": "kit", "order": 7},
        {"id": "kit:skill:tidy", "roles": ["orchestrator", "helper"], "start": False, "title": "Tidy records", "tokens": 3600, "mark": "kit", "order": 8},
        {"id": "kit:skill:role-reviewer", "roles": ["reviewer"], "start": True, "title": "Role reviewer", "tokens": 510, "mark": "kit", "order": 9},
        {"id": "kit:skill:theme", "roles": ["any"], "start": False, "title": "Create theme", "tokens": 990, "mark": "kit", "order": 10},
        {"id": "own:release-notes", "roles": ["any"], "start": False, "title": "release-notes", "tokens": 60, "mark": "yours", "order": 11},
    ]

    def run_core(self, code):
        if not NODE:
            self.skipTest("Node.js is not installed; the page's table code runs only in a browser here")
        script = SETTINGS_JS.read_text(encoding="utf-8")
        core = re.search(r"/\*instr-core\*/(.*?)/\*/instr-core\*/", script, re.S).group(1)
        with tempfile.TemporaryDirectory(prefix="builder-table-") as tmp:
            runner = Path(tmp) / "table.js"
            runner.write_text("var ROWS=%s;\n%s\nprocess.stdout.write(JSON.stringify(%s))" % (json.dumps(self.ROWS), core, code), encoding="utf-8")
            out = subprocess.run([NODE, str(runner)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_role_groups_in_order_with_their_weight_and_count(self):
        groups = self.run_core("kitInstrGroups(ROWS)")
        self.assertEqual([(g["kind"], g["tokens"], g["count"]) for g in groups],
                         [("global", 250, 3), ("orchestrator", 7340, 5), ("helper", 4020, 2), ("reviewer", 510, 1), ("any", 1050, 2)])

    def test_a_text_of_two_roles_counts_once_in_the_total(self):
        self.assertEqual(self.run_core("kitInstrTotal(ROWS)"), sum(r["tokens"] for r in self.ROWS))

    def test_a_group_with_no_instruction_is_left_out(self):
        groups = self.run_core("kitInstrGroups(ROWS.filter(r=>r.roles.indexOf('reviewer')<0))")
        self.assertNotIn("reviewer", [g["kind"] for g in groups])

    def test_group_selection_keeps_every_origin_in_the_group(self):
        ids = self.run_core("[null,'global','helper'].map(group=>kitInstrForGroup(ROWS,group).map(r=>r.id))")
        self.assertEqual(ids[0], [r["id"] for r in self.ROWS])
        self.assertEqual(ids[1], ["core:switch", "core:rail", "core:own"])
        self.assertEqual(ids[2], ["kit:skill:role-helper", "kit:skill:tidy"])

    def test_origin_labels_unchanged_edited_and_owner_texts(self):
        en = json.dumps({k: v for k, v in interface("en").items() if k.startswith("origin ")})
        labels = self.run_core(f"(globalThis.kitT=k=>({en})[k],[0,1,3,11].map(i=>kitInstrOrigin(ROWS[i])))")
        self.assertEqual(labels, ["Kit default", "Custom", "Custom", "Custom"])

    def test_origin_reverses_the_groups_and_keeps_heavier_rows_first_within_each(self):
        asc, desc, default = self.run_core(
            "['ascending','descending',undefined].map(dir=>kitInstrSort(ROWS,'origin','en',dir).map(r=>r.id))"
        )
        kit = ["kit:skill:tidy", "kit:skill:role-orchestrator", "kit:skill:theme", "kit:protocol:1",
               "kit:skill:role-reviewer", "kit:skill:role-helper", "core:switch", "core:lang"]
        custom = ["kit:skill:checkpoint", "core:rail", "own:release-notes", "core:own"]
        self.assertEqual(asc, kit + custom)
        self.assertEqual(desc, custom + kit)
        self.assertEqual(default, asc)

    def test_weight_sorts_in_both_directions(self):
        asc, desc, default = self.run_core(
            "['ascending','descending',undefined].map(dir=>kitInstrSort(ROWS,'weight','en',dir).map(r=>r.tokens))"
        )
        weights = sorted(r["tokens"] for r in self.ROWS)
        self.assertEqual(asc, weights)
        self.assertEqual(desc, weights[::-1])
        self.assertEqual(default, desc)

    def test_a_to_z_ignores_letter_case(self):
        asc, desc = self.run_core("['ascending','descending'].map(dir=>kitInstrSort(ROWS,'az','en',dir).map(r=>r.title))")
        titles = ["always answer briefly", "Checkpoint", "Create theme", "No task, no work", "Records", "release-notes",
                  "Role helper", "Role orchestrator", "Role reviewer", "Tidy records", "Your language", "Your role first"]
        self.assertEqual(asc, titles)
        self.assertEqual(desc, titles[::-1])

    def test_priority_is_the_order_the_texts_reach_an_assistant(self):
        asc, desc = self.run_core("['ascending','descending'].map(dir=>kitInstrSort(ROWS,'prio','en',dir).map(r=>r.id))")
        self.assertEqual(asc, ["core:switch", "core:rail", "core:own", "core:lang", "kit:skill:role-orchestrator", "kit:protocol:1",
                               "kit:skill:role-helper", "kit:skill:role-reviewer", "kit:skill:checkpoint", "kit:skill:tidy",
                               "kit:skill:theme", "own:release-notes"])
        self.assertEqual(desc, ["kit:skill:theme", "own:release-notes", "kit:skill:checkpoint", "kit:skill:tidy", "kit:skill:role-reviewer",
                                "kit:skill:role-helper", "core:lang", "kit:skill:role-orchestrator", "kit:protocol:1", "core:switch",
                                "core:rail", "core:own"])

    def test_priority_label_matches_the_stage_for_every_role(self):
        en = json.dumps({k: v for k, v in interface("en").items() if k.startswith("priority ")})
        labels = self.run_core(f"(globalThis.kitT=k=>({en})[k],globalThis.kitNum=String,ROWS.map(kitInstrPriority))")
        self.assertEqual(labels, ["1 Always", "1 Always", "2 At start", "1 Always", "2 At start", "2 At start",
                                  "3 Kit ritual", "2 At start", "3 Kit ritual", "2 At start", "4 On request", "4 On request"])

    def test_the_sort_leaves_the_rows_given_unchanged(self):
        self.assertEqual(self.run_core("(kitInstrSort(ROWS,'weight','en'),ROWS.map(r=>r.id))"), [r["id"] for r in self.ROWS])

    def test_a_row_with_no_weight_sorts_last(self):
        order = self.run_core("kitInstrSort(ROWS.concat([{id:'h',roles:['global'],start:true,title:'Stop check',tokens:null,mark:'kit',order:20,event:'Stop'}]),'weight','en').map(r=>r.id)")
        self.assertEqual(order[-1], "h")
        self.assertNotEqual(order[0], "h")

    def test_hook_priority_and_weight(self):
        en = json.dumps({k: v for k, v in interface("en").items() if k.startswith("priority ")})
        got = self.run_core(
            "(globalThis.kitT=k=>(%s)[k],globalThis.kitNum=String,"
            "{start:kitHookPriority('SessionStart'),before:kitHookPriority('PreToolUse'),after:kitHookPriority('PostToolUse'),stop:kitHookPriority('Stop'),"
            "text:kitHookTokens('SessionStart',()=>80),help:kitHookTokens('SubagentStart',()=>40),none:kitHookTokens('PreToolUse',()=>80),"
            "floor:kitHookTokens('SessionStart',()=>0)})" % en)
        self.assertEqual(got, {"start": "1 Session start", "before": "2 Before a tool", "after": "3 After a tool", "stop": "4 Stop",
                               "text": 80, "help": 40, "none": None, "floor": 12})

    def test_rows_land_on_their_pages(self):
        pages = self.run_core("({skill:kitTextPage('skills','kit:skill:checkpoint:'),roleSkill:kitTextPage('roles','kit:skill:role-helper:'),"
                              "own:kitRowPage('own:release-notes'),roleFile:kitRowPage('kit:role:builder-helper'),hook:kitRowPage('kit:hooks:'),"
                              "entry:kitRowPage('hook:claude:SessionStart:0'),core:kitRowPage('core:your role first'),"
                              "lang:kitTextPage('language','kit:language:en:')})")
        self.assertEqual(pages, {"skill": "skills", "roleSkill": "skills", "own": "skills", "roleFile": "instructions",
                                 "hook": "hooks", "entry": "hooks", "core": "instructions", "lang": "instructions"})


class TestCheckReport(unittest.TestCase):
    """Check the setup says what it checked, read from the installer's own report."""

    def test_a_clean_check_counts_the_files(self):
        out = "All 54 installed files match what you approved (kit 3.0.0, last update on 2026-11-30)."
        self.assertEqual(hs.check_summary(out), {"checked": 54, "differ": 0, "problems": []})

    def test_differences_are_listed_and_counted(self):
        out = ("Changed: skill:checkpoint (Checkpoint). Review it in the kit hub, or run `install.py repair x accept|approved|kit`.\n"
               "Missing: /home/a/.claude/skills/x/SKILL.md (the plan installed it, and it is gone).\n"
               "52 file(s) match, 2 problem(s). A changed kit text may be your own edit: accept it, or put back the "
               "approved version or the kit's text. Nothing was changed.")
        got = hs.check_summary(out)
        self.assertEqual((got["checked"], got["differ"]), (54, 2))
        self.assertEqual(len(got["problems"]), 2)
        self.assertTrue(got["problems"][1].startswith("Missing: "))

    def test_an_unknown_report_gives_no_summary(self):
        self.assertIsNone(hs.check_summary("No manifest at x, so there is nothing to check against."))

    def test_the_installer_still_writes_the_lines_the_summary_reads(self):
        src = (ROOT / "install.py").read_text(encoding="utf-8")
        self.assertIn('"All %d installed files match what you approved', src)
        self.assertIn('"%d file(s) match, %d problem(s).', src)


class TestWording(unittest.TestCase):
    """The owner's words for the Instructions table and Kit setup, in every pack."""

    KEYS = ("add instruction", "add skill", "weight heading", "all roles", "no instructions yet", "no skills yet", "no hooks yet",
            "weight of", "weight aria", "about tokens", "tokens of", "tokens about n", "weight none",
            "col instruction", "col name", "col role", "col origin", "col priority", "col weight",
            "origin kit", "origin custom",
            "priority always", "priority at start", "priority kit ritual", "priority kit ritual help", "priority on request",
            "priority session start", "priority before tool", "priority after tool", "priority stop",
            "cat skills", "cat hooks", "skills lede", "hooks lede", "instructions lede",
            "hook off now", "hook off confirm", "hook session start", "hook prompt", "hook helper start",
            "hook before tool", "hook before run", "hook after tool", "hook helper stop", "hook stop",
            "update kit files", "update kit help", "updating kit", "kit updated", "update refused",
            "plan waiting install", "plan waiting update", "plan waiting upgrade", "plan waiting migrate", "setup checked n",
            "setup differs n", "check refused", "group selected", "add instruction help", "add skill help", "optional off help",
            "group global", "group orchestrator", "group helper", "group reviewer", "group any", "group global help",
            "group orchestrator help", "group helper help", "group reviewer help", "group any help",
            "shared roles", "group selected one")

    def test_english_says_what_the_owner_asked(self):
        en = interface("en")
        self.assertEqual(en["add instruction"], "+ Instruction")
        self.assertEqual(en["add skill"], "+ Skill")
        self.assertEqual(en["weight heading"], "Token counts")
        self.assertEqual(en["hooks lede"], "Hooks are small checks the assistant runs by itself.")
        self.assertEqual((en["cat skills"], en["cat hooks"]), ("Skills", "Hooks"))
        self.assertEqual((en["col origin"], en["origin kit"], en["origin custom"]), ("Origin", "Kit default", "Custom"))
        self.assertEqual(en["col priority"], "Priority")
        self.assertEqual(en["priority kit ritual"], "Kit ritual")
        self.assertEqual(en["priority kit ritual help"], "A skill of the kit's own routine that a role runs when its task needs it.")
        self.assertEqual(en["update kit files"], "Update the kit files")
        self.assertEqual(en["update kit help"], "The installer listed above exactly what it would change. This backs up each file "
                                                "first, then makes those changes.")
        self.assertEqual(en["plan waiting update"], "Update to kit {version}, planned {when}: the changes below are waiting for you.")
        self.assertEqual(en["setup checked n"], "Checked {n} kit files: all match the kit's text or your approved versions.")
        self.assertEqual([en["group " + g] for g in ("global", "orchestrator", "helper", "reviewer", "any")],
                         ["Global", "Orchestrator", "Helper", "Reviewer", "Any role"])
        self.assertEqual(en["optional off help"], "Optional; turned off in your install answers. Turn them on in Kit setup or answer "
                                                  "yes at the next update.")

    def test_every_pack_has_every_key_and_the_keys_wait_for_translation(self):
        for pack in sorted((ROOT / "languages").glob("*.md")):
            if pack.name == "README.md":
                continue
            words = interface(pack.stem)
            with self.subTest(pack=pack.name):
                self.assertFalse(set(self.KEYS).difference(words))
        self.assertEqual([k for k in self.KEYS if k not in hs.UI_PENDING], [])

    def test_removed_instructions_keys_are_gone_from_all_packs(self):
        removed = {"sort prio help", "weight help", "all match kit", "some match kit", "rail explained",
                   "sort by", "sort weight", "sort az", "sort prio", "show texts", "show all n", "show kit n",
                   "show custom n", "no texts of mark", "mark kit", "all groups", "group on-request",
                   "group on-request help", "priority when needed"}
        for pack in sorted((ROOT / "languages").glob("*.md")):
            if pack.name != "README.md":
                with self.subTest(pack=pack.name):
                    self.assertFalse(removed.intersection(interface(pack.stem)))
        self.assertFalse(removed.intersection(hs.UI_PENDING))

    def test_the_old_words_are_gone(self):
        js = SETTINGS_JS.read_text(encoding="utf-8")
        for key in ("apply plan", "apply help", "add own instruction", "add own help", "own what", "plan made", "setup checked", "plan applied", "kind core", "kind core help", "kind own skills"):
            with self.subTest(key=key):
                self.assertNotIn('"%s"' % key, js)
                for pack in pack_files():
                    self.assertIsNone(re.search(r"(?m)^- %s = " % re.escape(key), pack.read_text(encoding="utf-8")), pack.name)
                self.assertNotIn(key, hs.UI_PENDING)


class TestGroupColours(unittest.TestCase):
    """Each instruction group has its own chart colour, and the theme check tells neighbours apart in both modes."""

    def test_the_group_tokens_exist_and_are_checked(self):
        css = (TRACKER / "themes" / "default" / "theme.css").read_text(encoding="utf-8")
        doc = (TRACKER / "THEMING.md").read_text(encoding="utf-8")
        for token in GROUP_TOKENS:
            with self.subTest(token=token):
                self.assertIn(token + ":", css)
                self.assertIn("`%s`" % token, doc)
        self.assertEqual(ht.INSTRUCTION_GROUPS, GROUP_TOKENS)

    def test_the_page_paints_each_group_with_its_token(self):
        css = (TRACKER / "templates" / "styles" / "base.css").read_text(encoding="utf-8")
        for token in GROUP_TOKENS:
            kind = token[len("--kh-chart-instr-"):]
            self.assertRegex(css, r"\.sw-instr-%s\{[^}]*var\(%s\)" % (kind, re.escape(token)))


class TestTableSource(unittest.TestCase):
    """The table keeps the owner's layout: two add buttons, one form open at a time, a sticky header with the sort."""

    def setUp(self):
        self.js = SETTINGS_JS.read_text(encoding="utf-8")
        self.css = (TRACKER / "templates" / "styles" / "base.css").read_text(encoding="utf-8")

    def test_no_expander_for_adding(self):
        self.assertNotIn("function ownForm", self.js)
        self.assertIn('"add instruction"', self.js)
        self.assertIn('"add skill"', self.js)

    def test_the_header_is_sticky(self):
        self.assertRegex(self.css, r"\.sp-ithead\{[^}]*position:sticky")

    def test_instructions_have_no_show_control_or_state(self):
        page = self.js.split("instructions:function(p){", 1)[1].split("\nskills:function", 1)[0]
        self.assertNotRegex(page, r'PAGES\._show\b|\bseg\(|"show (?:texts|all n|kit n|custom n)"')
        self.assertNotIn("kitInstrCounts", self.js)

    def test_the_three_pages_draw_their_lists_only_through_the_shared_table(self):
        edges = (("instructions", "skills"), ("skills", "hooks"), ("hooks", "decisions"))
        for name, nxt in edges:
            body = self.js.split(name + ":function(p){", 1)[1].split("\n" + nxt + ":function", 1)[0]
            with self.subTest(page=name):
                self.assertIn("listTable(", body)
                for banned in ("instRow(", "ownSkillRow(", "weightBlock(", "instTable(", "addBlock("):
                    self.assertNotIn(banned, body)
        self.assertIn('["instructions","cat instructions"],["skills","cat skills"],["hooks","cat hooks"]', self.js)

    def test_an_old_instruction_link_opens_the_rows_page(self):
        router = (TRACKER / "templates" / "scripts" / "router.js").read_text(encoding="utf-8")
        self.assertIn("kitRowPage(row)", router)
        self.assertIn("kitOpenRow", router)
        self.assertIn('p.slice(2).join("/")', router)

    def test_decisions_settings_omit_global_file_paths(self):
        page = self.js.split("decisions:function(p){", 1)[1].split("\nprojects:function", 1)[0]
        self.assertIn('kitT("reviewer")', page)
        self.assertNotIn("hostFiles()", page)


if __name__ == "__main__":
    unittest.main()
