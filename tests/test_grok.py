# ABOUTME: Tests Grok Build as the kit's fourth assistant: installer, hooks, start text, log reader and hub tables.
# ABOUTME: Every Grok payload and log here follows xAI's documented fields or a local sample; nothing runs Grok itself.

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import quote

from log_fixtures import compact, iso
from test_install import Scratch
from test_language_tracker import load_tracker
from test_task_hooks import GOOD_BRIEF, Base, project

ROOT = Path(__file__).resolve().parents[1]
TRAIL = ROOT / "tracker" / "trail.py"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tracker"))
import install  # noqa: E402

try:
    import tomllib
except ImportError:  # Python before 3.11 has no TOML reader; those checks fall back to text.
    tomllib = None


def frontmatter(path):
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    head, body = text.split("---\n", 2)[1:]
    fields = dict(re.findall(r"(?m)^([A-Za-z_-]+):[ \t]*(.*?)\s*$", head))
    return fields, body.strip()


def role_body(role):
    text = (ROOT / "roles" / "claude" / ("builder-%s.md" % role)).read_text(encoding="utf-8").replace("\r\n", "\n")
    return text.split("---\n", 2)[2].strip()


class TestGrokInstall(Scratch):
    def setUp(self):
        super().setUp()
        self.grok = self.home / ".grok"

    def config(self):
        text = (self.grok / "config.toml").read_text(encoding="utf-8")
        return text, (tomllib.loads(text) if tomllib else None)

    def test_grok_gets_its_entry_roles_hooks_and_the_shared_skills(self):
        self.answers(Assistants="Grok Build", Role_files="yes", Hooks="yes",
                     Role_models_Grok_Build="Orchestrator=host default, Helper=grok-build-0.1, Reviewer=Grok latest, Decision audit=auto")
        self.plan()
        self.apply()
        entry = (self.grok / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Builder for Grok Build", entry)
        self.assertIn("- Role models: Grok Build (Orchestrator=host default, Helper=grok-build-0.1", entry)
        self.assertIn("- Plans: Grok Build=unknown", entry)
        self.assertTrue((self.grok / "builder-protocol.md").is_file())
        # Grok Build reads user skills from ~/.agents/skills as well as its own folder; the kit keeps one copy there.
        self.assertTrue((self.home / ".agents" / "skills" / "start-helper" / "SKILL.md").is_file())
        self.assertFalse((self.grok / "skills").exists())
        helper = (self.grok / "agents" / "builder-helper.md").read_text(encoding="utf-8")
        self.assertIn("\nmodel: grok-build-0.1\n", helper)
        reviewer = (self.grok / "agents" / "builder-reviewer.md").read_text(encoding="utf-8")
        self.assertNotIn("\nmodel:", reviewer)
        hooks = json.loads((self.grok / "hooks" / "builder-kit.json").read_text(encoding="utf-8"))
        self.assertEqual(set(hooks), {"hooks"})
        self.assertEqual(set(hooks["hooks"]), {"SessionStart", "PreToolUse", "Stop"})
        for event, groups in hooks["hooks"].items():
            self.assertIn("hook grok %s" % event, groups[0]["hooks"][0]["command"])
        self.assertTrue((self.grok / "builder-kit" / "tracker-3.0.0" / "trail.py").is_file())
        # Without Claude Code's skills or a projects list there is nothing to set in Grok Build's own settings.
        self.assertFalse((self.grok / "config.toml").exists())
        self.assertEqual(self.run_cmd("verify")[0], 0)
        self.assertEqual(self.run_cmd("check")[0], 0)
        self.assertEqual(self.plan()["actions"], [])

    def test_the_grok_entry_says_its_own_name_and_paths(self):
        text = (ROOT / "global" / "GROK.md").read_text(encoding="utf-8")
        self.assertIn("~/.grok/builder-protocol.md", text)
        # Claude Code is named once: Grok Build also loads Claude Code's files, and this paragraph says which wins.
        named = [p for p in install.paragraphs(text) if "Claude Code" in p]
        self.assertEqual(len(named), 1)
        self.assertTrue(named[0].startswith("**This file is yours.**"))
        self.assertNotIn(".gemini", text)
        self.assertIn("`Task:` and `Role:`", text)
        self.assertLess(len(text.encode("utf-8")), 3600)
        for other in ("CLAUDE.md", "AGENTS.md", "GEMINI.md"):
            same = [p for p in install.paragraphs((ROOT / "global" / other).read_text(encoding="utf-8")) if p.startswith("**No task, no work.**")]
            self.assertTrue(same and same[0] in install.paragraphs(text), other)

    def test_an_answers_file_without_the_grok_line_still_plans(self):
        path = self.answers()
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"(?m)^- Role models Grok Build:.*\n(  Why:.*\n)?", "", text), encoding="utf-8")
        data = self.plan()
        self.assertTrue(data["actions"])

    def test_grok_is_named_in_the_answers_by_its_label_or_short_name(self):
        for word in ("Grok Build", "grok", "Grok CLI"):
            with self.subTest(word=word):
                self.assertEqual(install.host_from_word(word), "grok")

    def test_beside_claude_code_grok_is_told_to_skip_claudes_skills(self):
        self.grok.mkdir()
        own = "# my Grok settings\n[ui]\ntheme = \"auto\"\n"
        (self.grok / "config.toml").write_text(own, encoding="utf-8")
        self.answers(Assistants="Claude Code, Grok Build")
        data = self.plan()
        act = next(a for a in data["actions"] if a["target"] == install.fwd(self.grok / "config.toml"))
        self.assertIn("Claude Code", act["reason"])
        self.apply()
        text, parsed = self.config()
        self.assertTrue(text.startswith(own))
        self.assertIn("[compat.claude]\nskills = false\n", text)
        if parsed is not None:
            self.assertIs(parsed["compat"]["claude"]["skills"], False)
            self.assertEqual(parsed["ui"]["theme"], "auto")
        self.assertEqual(self.plan()["actions"], [])

    def test_kit_skills_left_by_an_earlier_claude_install_count_too(self):
        skill = self.claude / "skills" / "session-start" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_bytes((ROOT / "skills" / "session-start" / "SKILL.md").read_bytes())
        self.answers(Assistants="Grok Build")
        self.plan()
        self.apply()
        self.assertIn("skills = false", self.config()[0])

    def test_the_owners_own_claude_skills_setting_stays(self):
        self.grok.mkdir()
        (self.grok / "config.toml").write_text("[compat.claude]\nskills = true\n", encoding="utf-8")
        self.answers(Assistants="Claude Code, Grok Build")
        data = self.plan()
        self.assertNotIn(install.fwd(self.grok / "config.toml"), {a["target"] for a in data["actions"]})
        self.assertTrue(any("skills = true" in n for n in data["notes"]), data["notes"])

    def test_a_config_the_kit_cannot_read_is_left_alone(self):
        self.grok.mkdir()
        (self.grok / "config.toml").write_text("[compat]\nclaude = { rules = false }\n", encoding="utf-8")
        self.answers(Assistants="Claude Code, Grok Build")
        data = self.plan()
        self.assertNotIn(install.fwd(self.grok / "config.toml"), {a["target"] for a in data["actions"]})
        self.assertTrue(any("compat.claude" in n for n in data["notes"]), data["notes"])

    def test_with_codex_the_skills_are_installed_once(self):
        self.answers(Assistants="Codex, Grok Build")
        data = self.plan()
        targets = [a["target"] for a in data["actions"]]
        self.assertEqual(len(targets), len(set(targets)))
        skill = install.fwd(self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md")
        self.assertEqual(targets.count(skill), 1)
        self.apply()
        self.assertEqual(self.run_cmd("verify")[0], 0)
        self.assertEqual(self.plan()["actions"], [])

    def test_the_projects_list_is_the_one_folder_grok_may_edit_without_asking(self):
        self.answers(Assistants="Grok Build", Projects_list="yes")
        self.plan()
        self.apply()
        text, parsed = self.config()
        grant = "Edit(%s/**)" % install.fwd(self.builder / "projects")
        self.assertIn(grant, text)
        if parsed is not None:
            self.assertEqual(parsed["permission"]["allow"], [grant])
        self.assertEqual(self.plan()["actions"], [])

    def test_an_existing_allow_list_keeps_the_owners_rules(self):
        self.grok.mkdir()
        (self.grok / "config.toml").write_text('[permission]\nallow = ["Bash(git *)"]\n', encoding="utf-8")
        self.answers(Assistants="Grok Build", Projects_list="yes")
        self.plan()
        self.apply()
        text, parsed = self.config()
        if parsed is not None:
            self.assertEqual(parsed["permission"]["allow"], ["Bash(git *)", "Edit(%s/**)" % install.fwd(self.builder / "projects")])
        else:
            self.assertIn('"Bash(git *)"', text)

    def test_the_owners_own_grok_instructions_are_kept(self):
        self.grok.mkdir()
        (self.grok / "AGENTS.md").write_text("# My Grok rules\n\nAlways cite the source of a fact.\n", encoding="utf-8")
        self.answers(Assistants="Grok Build")
        data = self.plan()
        self.choose_all(data)
        self.apply()
        found = [p for p in self.grok.rglob("*.md") if "Always cite the source of a fact." in p.read_text(encoding="utf-8")]
        self.assertTrue(any(p.parent == self.grok for p in found), found)

    def test_an_own_skill_in_the_shared_folder_is_recorded_for_the_installed_assistant(self):
        self.answers(Assistants="Grok Build")
        self.plan()
        self.apply()
        mine = self.home / ".agents" / "skills" / "my-notes" / "SKILL.md"
        mine.parent.mkdir(parents=True)
        mine.write_text("---\nname: my-notes\ndescription: mine\n---\n", encoding="utf-8")
        key = install.record_yours(install.Profile(home=str(self.home), env={}), str(mine))
        rec = json.loads((self.builder / install.MANIFEST).read_text(encoding="utf-8"))["files"][key]
        self.assertEqual((rec["host"], rec["kind"], rec["source"]), ("grok", "skills", "yours"))

    def test_the_profile_takes_grok_home_only_for_the_owners_own_home(self):
        own = install.Profile(env={"GROK_HOME": str(self.box / "gh")})
        self.assertEqual(own.dirs["grok"], (self.box / "gh").resolve())
        scratch = install.Profile(home=str(self.home), env={"GROK_HOME": str(self.box / "gh")})
        self.assertEqual(scratch.dirs["grok"], self.grok.resolve())
        old = install.Profile.from_record({"home": str(self.home), "claude": str(self.claude), "codex": str(self.home / ".codex"),
                                           "antigravity": str(self.home / ".gemini")})
        self.assertEqual(old.dirs["grok"], self.grok.resolve())


class TestGrokHooks(Base):
    def payload(self, root, event, **extra):
        # The documented fields of every Grok Build hook event (docs.x.ai/build/features/hooks, "The script contract").
        return dict({"hookEventName": event, "sessionId": "g-1", "cwd": root, "workspaceRoot": root}, **extra)

    def spawn(self, root, prompt, kind="builder-helper", tool="spawn_subagent"):
        return self.payload(root, "PreToolUse", toolName=tool,
                            toolInput={"description": "Build the cart", "prompt": prompt, "subagent_type": kind, "background": False})

    def test_session_start_text_lets_the_first_message_decide_the_role(self):
        root = project(self.sandbox / "p")
        out = self.reply("grok", "SessionStart", self.payload(root, "SessionStart"))
        text = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("`Task:` line and a `Role:` line", text)
        self.assertIn("role-orchestrator", text)
        self.assertNotIn("Claude Code", text)

    def test_session_start_checks_the_model_only_when_the_payload_names_one(self):
        root = project(self.sandbox / "p")
        grok = Path(self.trail.HOME) / ".grok"
        grok.mkdir(parents=True)
        entry = (ROOT / "global" / "GROK.md").read_text(encoding="utf-8").replace("Orchestrator=host default", "Orchestrator=grok-build-0.1")
        (grok / "AGENTS.md").write_text(entry, encoding="utf-8")
        self.trail.configure_host("grok")
        self.trail.HOST_HOME = str(grok)
        self.trail.STATE = str(self.sandbox / "state")
        # Grok Build documents no model field in a hook's input, so nothing is said without one.
        quiet = self.reply("grok", "SessionStart", self.payload(root, "SessionStart"))
        self.assertNotIn("model check", quiet["hookSpecificOutput"]["additionalContext"])
        told = self.reply("grok", "SessionStart", self.payload(root, "SessionStart", model="grok-4.7"))
        text = told["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Builder Kit model check: this session runs grok-4.7", text)
        self.assertIn("grok-build-0.1", text)

    def test_a_good_helper_start_passes_and_a_bad_one_is_refused_only_when_blocking(self):
        root = project(self.sandbox / "p")
        self.assertIsNone(self.reply("grok", "PreToolUse", self.spawn(root, GOOD_BRIEF)))
        self.assertIsNone(self.reply("grok", "PreToolUse", self.payload(root, "PreToolUse", toolName="read_file", toolInput={"path": "x"})))
        st = {}
        # Grok Build has no way to ask the person from a hook and passes no hook text to the model, so warn lets it go.
        self.assertIsNone(self.reply("grok", "PreToolUse", self.spawn(root, "Do the cart."), st=st))
        self.assertTrue(st.get("spawn_warnings"))
        out = self.reply("grok", "PreToolUse", self.spawn(root, "Do the cart."), block=True)
        self.assertEqual(out["decision"], "deny")
        self.assertIn("Task:", out["reason"])
        out = self.reply("grok", "PreToolUse", self.spawn(root, GOOD_BRIEF, kind="general-purpose"), block=True)
        self.assertIn("builder-helper", out["reason"])

    def test_a_tool_input_of_an_unknown_shape_is_never_refused(self):
        # The argument names come from a local session, not from xAI's documentation: other names mean no judgement.
        root = project(self.sandbox / "p")
        odd = self.payload(root, "PreToolUse", toolName="spawn_subagent", toolInput={"agent": "x", "message": "go"})
        self.assertIsNone(self.reply("grok", "PreToolUse", odd, block=True))
        typed_only = self.payload(root, "PreToolUse", toolName="spawn_subagent", toolInput={"subagent_type": "builder-helper"})
        self.assertIsNone(self.reply("grok", "PreToolUse", typed_only, block=True))

    def test_the_claude_names_of_the_helper_tool_count_too(self):
        root = project(self.sandbox / "p")
        for tool in ("Task", "Agent"):
            with self.subTest(tool=tool):
                out = self.reply("grok", "PreToolUse", self.spawn(root, "no brief", tool=tool), block=True)
                self.assertEqual(out["decision"], "deny")

    def test_stop_asks_for_one_more_step_once_when_blocking(self):
        root = project(self.sandbox / "p")
        self.assertIsNone(self.reply("grok", "Stop", self.payload(root, "Stop")))
        st = {}
        first = self.reply("grok", "Stop", self.payload(root, "Stop"), block=True, st=st)
        self.assertEqual(first["decision"], "block")
        self.assertIsNone(self.reply("grok", "Stop", self.payload(root, "Stop"), block=True, st=st))

    def test_the_project_is_found_from_the_workspace_root(self):
        root = project(self.sandbox / "p")
        data = {"hookEventName": "PreToolUse", "sessionId": "g-1", "workspaceRoot": root, "toolName": "spawn_subagent",
                "toolInput": {"prompt": "Task: Launch the shop / Unknown task\nRole: helper", "subagent_type": "builder-helper"}}
        out = self.reply("grok", "PreToolUse", data, block=True)
        self.assertIn("not in docs/STATUS.md", out["reason"])


class TestGrokHookProcesses(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-grok-hooks-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()

    def run_hook(self, *args, stdin="{}", **env):
        full = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.sandbox / "cfg"), CODEX_HOME=str(self.sandbox / "codex"),
                    GROK_HOME=str(self.sandbox / "grok"), **env)
        for name in ("GROK_HOOK_EVENT", "GROK_SESSION_ID"):
            if name not in env:
                full.pop(name, None)
        return subprocess.run([sys.executable, str(TRAIL), *args], input=stdin, capture_output=True, text=True,
                              encoding="utf-8", env=full, timeout=120)

    def test_the_claude_hooks_step_aside_when_grok_runs_them(self):
        root = project(self.sandbox / "p")
        data = json.dumps({"cwd": root, "session_id": "c-1"})
        alone = self.run_hook("hook", "claude", "SessionStart", stdin=data)
        self.assertEqual(alone.returncode, 0, alone.stderr)
        self.assertIn("additionalContext", alone.stdout)
        # Grok Build sets GROK_HOOK_EVENT for every hook it runs, Claude Code's settings file included.
        for args in (("hook", "claude", "SessionStart"), ("hook", "claude", "Stop", "--block"), ("hook", "claude", "PreToolUse", "--block"),
                     ("stop",), ("subagent",)):
            with self.subTest(args=args):
                out = self.run_hook(*args, stdin=data, GROK_HOOK_EVENT="SessionStart")
                self.assertEqual((out.returncode, out.stdout, out.stderr), (0, "", ""))

    def test_grok_hooks_fail_open_and_print_nothing_on_bad_input(self):
        for event in ("PreToolUse", "Stop"):
            with self.subTest(event=event):
                out = self.run_hook("hook", "grok", event, "--block", stdin="not json at all")
                self.assertEqual((out.returncode, out.stdout), (0, ""))
        # The start text needs no input: it lets the first message decide the role in any session.
        out = self.run_hook("hook", "grok", "SessionStart", stdin="not json at all")
        self.assertEqual(out.returncode, 0)
        self.assertIn("`Task:` line", json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"])

    def test_the_session_id_comes_from_the_payload_or_the_environment(self):
        root = project(self.sandbox / "p")
        for stdin, env in ((json.dumps({"cwd": root, "sessionId": "from-payload"}), {}),
                           (json.dumps({"cwd": root}), {"GROK_SESSION_ID": "from-env"})):
            out = self.run_hook("hook", "grok", "Stop", "--block", stdin=stdin, **env)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout)["decision"], "block")
        state = self.sandbox / "grok" / "builder-kit" / "state"
        names = sorted(p.name for p in state.iterdir())
        self.assertTrue(any("from-payload" in n for n in names) and any("from-env" in n for n in names), names)


class TestGrokShippedFiles(unittest.TestCase):
    def test_role_files_carry_only_the_role(self):
        for role in ("helper", "reviewer"):
            with self.subTest(role=role):
                fields, body = frontmatter(ROOT / "roles" / "grok" / ("builder-%s.md" % role))
                self.assertEqual(fields["name"], "builder-" + role)
                self.assertTrue(fields["description"].startswith("Builder Kit " + role))
                self.assertNotIn("model", fields)
                # The same words as Claude Code's role file: Grok Build also reads that one, whichever it picks.
                self.assertEqual(body, role_body(role))

    def test_the_hook_file_runs_the_grok_handler_and_stays_quiet_without_python(self):
        data = json.loads((ROOT / "hooks" / "grok-hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(set(data["hooks"]), {"SessionStart", "PreToolUse", "Stop"})
        self.assertIn("spawn_subagent", data["hooks"]["PreToolUse"][0]["matcher"])
        for event, groups in data["hooks"].items():
            for h in (h for g in groups for h in g["hooks"]):
                self.assertEqual(h["type"], "command")
                self.assertIn("hook grok %s" % event, h["command"])
                self.assertTrue(h["command"].endswith("|| exit 0"), h["command"])
                self.assertLessEqual(h["timeout"], 30)

    def test_the_project_claude_file_grok_also_reads_gives_no_role(self):
        # Grok Build reads CLAUDE.md beside AGENTS.md in a project (docs.x.ai/build/features/project-rules).
        text = (ROOT / "project-template" / "CLAUDE.md").read_text(encoding="utf-8")
        for word in ("orchestrator", "[O]", "Claude Code", "~/.claude"):
            self.assertNotIn(word, text)
        self.assertIn("AGENTS.md", text)

    def test_start_helper_and_send_feedback_name_grok_build(self):
        start = (ROOT / "skills" / "start-helper" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("**Grok Build:** `spawn_subagent`", start)
        feedback = (ROOT / "skills" / "send-feedback" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Grok Build", feedback)


def grok_session(sessions, cwd, sid, turns, history, kind=None, agent="grok-build", model="grok-4.7"):
    """Write one Grok Build session folder in the shape a local Grok Build 1.0 sample shows."""
    folder = sessions / quote(str(cwd), safe="") / sid
    folder.mkdir(parents=True)
    summary = {"info": {"id": sid, "cwd": str(cwd)}, "agent_name": agent, "current_model_id": model,
               "created_at": turns[0]["endedAt"], "updated_at": turns[-1]["endedAt"]}
    if kind:
        summary["session_kind"] = kind
    (folder / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    keys = ("inputTokens", "outputTokens", "cachedReadTokens", "cacheCreationTokens")
    total = {k: sum(t[k] for t in turns) for k in keys}
    usage = {"sessionId": sid, "updatedAt": turns[-1]["endedAt"], "session": dict(total, primaryModelId=model),
             "turns": [dict(t, turnNumber=i + 1, primaryModelId=model) for i, t in enumerate(turns)]}
    (folder / "usage.json").write_text(json.dumps(usage), encoding="utf-8")
    (folder / "chat_history.jsonl").write_text("".join(compact(r) + "\n" for r in history), encoding="utf-8")
    return folder


def turn(t, inp, cached, out, cw=0):
    # Nanosecond fractions as Grok Build writes them; Python before 3.11 cannot parse more than six digits.
    return {"endedAt": iso(t).replace("Z", ".123456789Z"), "inputTokens": inp, "cachedReadTokens": cached, "outputTokens": out,
            "cacheCreationTokens": cw}


def call(name, args):
    return {"id": "call-" + name, "name": name, "arguments": json.dumps(args)}


class TestGrokLedger(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-grok-ledger-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.trail = load_tracker()
        self.trail.HOME = str(self.sandbox / "home")
        old = os.environ.get("GROK_HOME")
        os.environ["GROK_HOME"] = str(self.sandbox / "home" / ".grok")
        self.addCleanup(lambda: os.environ.__setitem__("GROK_HOME", old) if old is not None else os.environ.pop("GROK_HOME", None))
        self.trail.configure_host("grok")
        self.trail.STATE = str(self.sandbox / "state")
        self.root = Path(project(self.sandbox / "shop"))
        self.sessions = self.sandbox / "home" / ".grok" / "sessions"
        now = time.time() - 3600
        journal = "### 2026-11-29: Cart, Calm Owl\n- **Task:** Launch the shop / Build the cart, Calm Owl (orchestrator)\n"
        self.parent = grok_session(self.sessions, self.root, "p-1", [turn(now, 1000, 600, 50), turn(now + 60, 500, 100, 20)], [
            {"type": "system", "content": "rules"},
            {"type": "user", "content": [{"type": "text", "text": "Build the cart"}]},
            {"type": "assistant", "content": "Calm Owl [O] Robin, starting.", "tool_calls": [
                call("spawn_subagent", {"subagent_type": "builder-helper", "prompt": GOOD_BRIEF}),
                call("write", {"path": "docs/JOURNAL.md", "content": journal})], "model_id": "grok-4.7"},
            {"type": "tool_result", "tool_call_id": "call-write", "content": "ok"},
            {"type": "user", "content": [{"type": "text", "text": "and the footer"}]},
            {"type": "assistant", "content": "Calm Owl [O] Robin, on it.", "tool_calls": [call("read_file", {"path": "x"})]},
        ])
        self.child = grok_session(self.sessions, self.root, "c-1", [turn(now + 10, 300, 100, 30)], [
            {"type": "user", "content": [{"type": "text", "text": "<system-reminder>x</system-reminder>\n" + GOOD_BRIEF}]},
            {"type": "assistant", "content": "Cart done.", "tool_calls": [call("edit", {"path": "cart.js"})]},
            {"type": "assistant", "content": "Done.\n\nTask: Launch the shop / Build the cart\nRole: helper"},
        ], kind="subagent", agent="builder-helper")
        meta = self.parent / "subagents" / "c-1"
        meta.mkdir(parents=True)
        (meta / "meta.json").write_text(json.dumps({"subagent_id": "c-1", "parent_session_id": "p-1", "child_session_id": "c-1",
                                                    "subagent_type": "builder-helper", "description": "Build the cart",
                                                    "prompt": GOOD_BRIEF, "status": "completed"}), encoding="utf-8")
        grok_session(self.sessions, self.sandbox / "elsewhere", "x-1", [turn(now, 999, 0, 9)], [])

    def test_tokens_tools_and_sessions_are_read_for_the_project_only(self):
        alog = self.trail.assistant_tokens(str(self.root))
        g = alog["grok"]
        # Grok Build counts cached input inside inputTokens, as its totals (input plus output) show.
        self.assertEqual((g["input"], g["cache_read"], g["output"], g["cache_write"]), (1000 - 600 + 500 - 100 + 300 - 100, 800, 100, 0))
        self.assertEqual(g["sessions"], 1)
        self.assertEqual(len(alog["files"]), 2)
        # A second read of unchanged logs gives the same counts from the cache.
        self.assertEqual(self.trail.assistant_tokens(str(self.root))["grok"]["tokens"], g["tokens"])

    def test_the_helper_is_tied_to_its_brief_and_the_orchestrator_to_its_checkpoint(self):
        alog = self.trail.assistant_tokens(str(self.root))
        units = self.trail.ledger_units(alog, [], [])
        helper = next(u for u in units if u["kind"] == "helper")
        self.assertEqual(helper["ref"], {"plan": "Launch the shop", "title": "Build the cart"})
        self.assertEqual((helper["how"], helper["role"], helper["session"]), ("brief", "helper", "grok:p-1"))
        self.assertEqual(helper["tools"], {"edit": 1})
        orch = [u for u in units if u["kind"] == "orchestrator"]
        tied = next(u for u in orch if u["ref"])
        self.assertEqual(tied["ref"]["title"], "Build the cart")
        self.assertEqual((tied["how"], tied["who"]), ("checkpoint", "Calm Owl"))
        self.assertEqual(tied["tools"], {"spawn_subagent": 1, "write": 1})
        rest = next(u for u in orch if not u["ref"])
        self.assertEqual((rest["why"], rest["tools"]), ("after checkpoint", {"read_file": 1}))
        self.assertEqual(sum(v["input"] for v in rest["models"].values()), 400)

    def test_a_session_folder_without_usage_is_skipped_quietly(self):
        (self.sessions / quote(str(self.root), safe="") / "empty").mkdir()
        self.assertIn("grok", self.trail.assistant_tokens(str(self.root)))

    def test_the_hub_setting_turns_reading_off(self):
        self.assertIn(("grok", "Grok Build"), self.trail.LOG_ASSISTANTS)
        self.assertEqual(self.trail.LOG_COLORS["grok"], "sw-assistant-grok")


class TestGrokHubTables(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-grok-hub-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        import hub_kit
        import hub_service
        self.hk, self.hs = hub_kit, hub_service

    def test_the_hub_knows_grok_build_and_where_its_files_are(self):
        self.assertIn(("grok", "Grok Build", "AGENTS.md"), self.hs.HOSTS)
        labels = [lab for lab, _d, _c in self.hs.HUB_FIELDS["Data and privacy"]]
        self.assertIn("Read tokens from Grok Build", labels)
        self.assertEqual(self.hk.HOOK_FILES["grok"], "grok-hooks.json")
        self.assertEqual(self.hk.HOOK_BOX["grok"], "hooks")

    def test_an_installed_grok_entry_makes_grok_an_enabled_assistant(self):
        paths = self.hs.Paths(home=str(self.home), env={})
        grok = self.home / ".grok"
        grok.mkdir()
        (grok / "AGENTS.md").write_bytes((ROOT / "global" / "GROK.md").read_bytes())
        self.assertIn("grok", [k for k, _lab, _p in paths.enabled_hosts()])
        self.assertEqual(Path(self.hk.skills_dir(paths, "grok")), self.home / ".agents" / "skills")
        self.assertEqual(Path(self.hk.agents_dir(paths, "grok")), grok / "agents")
        self.assertEqual(Path(self.hk.hooks_path(paths, "grok")), grok / "hooks" / "builder-kit.json")
        self.assertEqual(self.hs.default_global_name("grok"), "GROK.md")


if __name__ == "__main__":
    unittest.main()
