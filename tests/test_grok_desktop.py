# ABOUTME: Tests the Grok Build desktop app as its own install beside the grok terminal tool.
# ABOUTME: Covers detection on macOS and Windows, the local plugin, removal, and hooks that step aside in the app.

import json
import os
import plistlib
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from test_install import Scratch
from test_language_tracker import load_tracker
from test_task_hooks import GOOD_BRIEF, project

ROOT = Path(__file__).resolve().parents[1]
TRAIL = ROOT / "tracker" / "trail.py"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TRAIL.parent))
import install  # noqa: E402
import hub_service  # noqa: E402

BUNDLE = "com.todesktop.230313mzl4w4u92"
OWN = "Always answer with a short summary first, then the details."


def plist(path, ident, binary=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = plistlib.dumps({"CFBundleIdentifier": ident, "CFBundleName": "Grok Build"},
                         fmt=plistlib.FMT_BINARY if binary else plistlib.FMT_XML)
    path.write_bytes(raw)
    return path


def exe(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    return path


def core_after(text):
    body = install.strip_rule_head(text.replace("\r\n", "\n"))
    return body.split("<!-- /PERSONALIZE -->", 1)[1]


class DesktopHome(Scratch):
    def setUp(self):
        super().setUp()
        self.profile = install.Profile(home=str(self.home), env={})
        self.kit = install.Kit(ROOT)
        self.machine = self.box / "machine"
        self.cursor = self.home / ".cursor"
        self.plugin = self.cursor / "plugins" / "local" / "builder-kit"

    def install_claude(self, **values):
        self.answers(**values)
        self.choose_all(self.plan())
        self.apply()

    def marker(self):
        (self.cursor / "skills-cursor").mkdir(parents=True)

    def detect(self, host, system, search_path=""):
        return install.detect_host(self.profile, host, search_path=search_path, system=system, machine=self.machine)

    def enable(self, host):
        return install.enable_host(self.profile, self.kit, host, search_path="", machine=self.machine)


class TestDesktopDetect(DesktopHome):
    def test_macos_bundle_windows_exe_and_settings_each_count_and_support_alone_does_not(self):
        cases = (
            ("macos", self.machine / "Applications" / "Grok Build.app" / "Contents" / "Info.plist", False),
            ("macos", self.machine / "Applications" / "Cursor.app" / "Contents" / "Info.plist", True),
        )
        for system, path, binary in cases:
            with self.subTest(path=path.name, binary=binary):
                if path.exists():
                    path.unlink()
                plist(path, BUNDLE, binary=binary)
                found = self.detect("grok-desktop", system)
                self.assertEqual((found["installed"], found["found_by"]), (True, "folder"))
                self.assertTrue(found["command"].endswith(".app"))
                path.unlink()
                self.assertFalse(self.detect("grok-desktop", system)["installed"])
        for folder in (self.machine / "LocalAppData" / "Programs" / "cursor",
                       self.machine / "ProgramFiles" / "cursor"):
            with self.subTest(folder=folder.name):
                cmd = exe(folder / "Cursor.exe")
                found = self.detect("grok-desktop", "windows")
                self.assertEqual((found["installed"], found["found_by"], Path(found["command"])), (True, "folder", cmd))
                cmd.unlink()
        plist(self.machine / "Applications" / "Grok Build.app" / "Contents" / "Info.plist", "com.example.other")
        self.assertFalse(self.detect("grok-desktop", "macos")["installed"])
        (self.machine / "Library" / "Application Support" / "Cursor").mkdir(parents=True)
        (self.machine / "AppData" / "Roaming" / "Cursor").mkdir(parents=True)
        for system in ("macos", "windows"):
            with self.subTest(support=system):
                found = self.detect("grok-desktop", system)
                self.assertFalse(found["installed"])
                self.assertTrue(found["support_dir"])
        self.marker()
        found = self.detect("grok-desktop", "macos")
        self.assertEqual((found["installed"], found["found_by"], found["command"]), (True, "settings", None))
        self.assertEqual(found["download"]["checked"], "2026-12-02")

    def test_the_launcher_is_not_the_terminal_tool_and_the_two_surfaces_are_separate(self):
        launcher = exe(self.box / "bin" / "grok-build")
        exe(self.machine / "Applications" / "Grok Build.app" / "Contents" / "Resources" / "app" / "bin" / "grok-build")
        for system in ("macos", "windows"):
            with self.subTest(system=system, layout="launcher only"):
                self.assertFalse(self.detect("grok", system, str(launcher.parent))["installed"])
                self.assertFalse(self.detect("grok-desktop", system, str(launcher.parent))["installed"])
        for system in ("macos", "windows"):
            with self.subTest(system=system, layout="terminal only"):
                # The file ending follows this computer; the other system's name is the one detection looks for.
                name = "grok.exe" if system == "windows" else "grok"
                cmd = exe(self.box / "bin" / name)
                found = self.detect("grok", system, str(cmd.parent))
                self.assertEqual((found["installed"], found["found_by"]), (True, "path"))
                self.assertFalse(self.detect("grok-desktop", system, str(cmd.parent))["installed"])
                cmd.unlink()
        plist(self.machine / "Applications" / "Grok Build.app" / "Contents" / "Info.plist", BUNDLE)
        exe(self.machine / "LocalAppData" / "Programs" / "cursor" / "Cursor.exe")
        for system, name in (("macos", "grok"), ("windows", "grok.exe")):
            with self.subTest(system=system, layout="both"):
                cmd = exe(self.box / "bin" / name)
                self.assertTrue(self.detect("grok", system, str(cmd.parent))["installed"])
                desk = self.detect("grok-desktop", system, str(cmd.parent))
                self.assertTrue(desk["installed"])
                self.assertEqual(desk["found_by"], "folder")
                cmd.unlink()

    def test_a_recorded_bundle_or_program_is_the_app_and_the_launcher_is_refused(self):
        bundle = self.machine / "Applications" / "Grok Build.app"
        plist(bundle / "Contents" / "Info.plist", BUNDLE)
        got = install.set_host_location(self.profile, "grok-desktop", str(bundle))
        self.assertEqual(got["kind"], "command")
        found = self.detect("grok-desktop", "linux")
        self.assertEqual((found["installed"], found["found_by"]), (True, "location"))
        cmd = exe(self.box / "Cursor.exe")
        got = install.set_host_location(self.profile, "grok-desktop", str(cmd))
        self.assertEqual((got["kind"], Path(got["path"])), ("command", cmd))
        launcher = exe(self.box / "grok-build.exe")
        with self.assertRaises(install.Refused) as cm:
            install.set_host_location(self.profile, "grok-desktop", str(launcher))
        self.assertIn("Cursor", str(cm.exception))

    def test_the_desktop_name_does_not_select_the_terminal_tool(self):
        self.assertEqual(install.host_from_word("Grok Build"), "grok")
        for word in ("Grok Build Desktop", "grok build app", "desktop", "grok-desktop"):
            with self.subTest(word=word):
                self.assertEqual(install.host_from_word(word), "grok-desktop")


class TestDesktopPlugin(DesktopHome):
    def assert_entry_texts(self, folder):
        self.assertEqual((folder / "builder-protocol.md").read_bytes(), self.kit.read("PROTOCOL.md"))
        for installed, source in (("builder-template", "project-template"),
                                  ("builder-languages", "languages"),
                                  ("builder-interface", "languages/interface")):
            expected = self.kit.files(source) if installed == "builder-template" else [
                "%s/%s.md" % (source, code) for code in self.kit.packs]
            actual = {p.relative_to(folder / installed).as_posix(): p.read_bytes()
                      for p in (folder / installed).rglob("*") if p.is_file()}
            self.assertEqual(actual, {rel[len(source) + 1:]: self.kit.read(rel) for rel in expected}, installed)

    def test_desktop_only_installs_the_texts_in_the_plugins_builder_folder_and_off_removes_them(self):
        self.marker()
        self.install_claude(Assistants="Grok Build Desktop", Hooks="no", Kit_hub="off")
        rule = self.plugin / "rules" / "builder-kit.mdc"
        self.assertTrue(rule.is_file())
        self.assertEqual(sorted(p.name for p in rule.parent.iterdir()), ["builder-kit.mdc"])
        self.assert_entry_texts(self.plugin / "builder")
        self.assertFalse((self.cursor / "builder-kit").exists())
        self.assertFalse((self.home / ".grok").exists())
        skill = self.home / ".agents" / "skills" / "session-start" / "SKILL.md"
        self.assertTrue(skill.is_file())
        code, out = self.run_cmd("verify")
        self.assertEqual(code, 0, out)

        install.disable_host(self.profile, self.kit, "grok-desktop")
        self.assertFalse(rule.parent.exists())
        self.assertFalse((self.plugin / "builder").exists())
        self.assertFalse(skill.exists())

    def test_hub_uses_the_desktop_protocol_and_language_files_in_the_builder_folder(self):
        self.marker()
        self.install_claude(Assistants="Grok Build Desktop", Hooks="no", Kit_hub="on")
        rules = self.plugin / "builder"
        paths = hub_service.Paths(str(self.home), {}, str(ROOT / "global"), languages={"en": "English"})
        files = paths.files()
        self.assertEqual(Path(files["kit:grok-desktop:protocol"]), rules / "builder-protocol.md")
        self.assertEqual(Path(files["kit:grok-desktop:language:en"]), rules / "builder-languages" / "en.md")

        pack = rules / "builder-languages" / "en.md"
        pack.write_text("# English (en)\n\n## Status record\n\n- Focus = Current work\n", encoding="utf-8")
        interface = rules / "builder-interface" / "en.md"
        interface.write_text("# English (en)\n\n## Interface\n\n- settings = My settings\n", encoding="utf-8")
        trail = load_tracker()
        trail.HOME = str(self.home)
        trail.configure_host("grok-desktop")
        english = trail.all_packs()["en"]
        self.assertEqual(english["Focus"], "Current work")
        self.assertEqual(english["_ui"]["settings"], "My settings")

    def test_on_writes_the_plugin_and_off_removes_it_while_a_shared_skill_stays(self):
        self.install_claude(Role_files="yes", Hooks="yes", Hooks_mode="stop",
                            Role_models_Grok_Build_Desktop="Orchestrator=host default, Helper=grok-build-0.1, Reviewer=Grok latest, Decision audit=auto")
        self.marker()
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text("{}", encoding="utf-8")
        (self.home / ".grok").mkdir()
        (self.home / ".grok" / "config.toml").write_text("", encoding="utf-8")
        done = self.enable("grok-desktop")
        self.assertIn("on", done["summary"])
        rule = (self.plugin / "rules" / "builder-kit.mdc").read_text(encoding="utf-8")
        self.assertTrue(rule.startswith(install.DESKTOP_RULE_HEAD))
        self.assertIn("alwaysApply: true", rule.split("---", 2)[1])
        self.assertEqual(core_after(rule), core_after((ROOT / "global" / "GROK.md").read_text(encoding="utf-8")))
        self.assertIn("- Plans: Grok Build Desktop=", rule)
        manifest = json.loads((self.plugin / ".cursor-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(set(manifest), {"name", "description", "version"})
        self.assertEqual(manifest["name"], "builder-kit")
        helper = (self.plugin / "agents" / "builder-helper.md").read_text(encoding="utf-8")
        self.assertIn("\nmodel: grok-build-0.1\n", helper)
        reviewer = (self.plugin / "agents" / "builder-reviewer.md").read_text(encoding="utf-8")
        self.assertNotIn("\nmodel:", reviewer)
        hooks = json.loads((self.plugin / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(hooks["version"], 1)
        self.assertEqual(set(hooks["hooks"]), {"sessionStart", "subagentStart", "stop"})
        for event, entries in hooks["hooks"].items():
            command = entries[0]["command"]
            self.assertIn("hook grok-desktop %s" % event, command)
            self.assertNotIn("||", command)
            if event != "sessionStart":
                self.assertIn("--block", command)
            else:
                self.assertNotIn("--block", command)
        self.assertFalse((self.plugin / "skills").exists())
        self.assertTrue((self.home / ".agents" / "skills" / "start-helper" / "SKILL.md").is_file())
        self.assertFalse((self.cursor / "builder-protocol.md").exists())
        self.assertFalse((self.cursor / "builder-languages").exists())
        self.assertFalse((self.cursor / "builder-interface").exists())
        self.assertFalse((self.cursor / "builder-template").exists())
        self.assertTrue((self.cursor / "builder-kit" / "tracker-3.0.1" / "trail.py").is_file())
        self.assertEqual(self.run_cmd("verify")[0], 0, self.run_cmd("verify")[1])
        self.enable("grok")
        terminal = (self.home / ".grok" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(core_after(rule), core_after(terminal))
        self.assert_entry_texts(self.plugin / "builder")
        self.assert_entry_texts(self.home / ".grok")
        again = self.enable("grok-desktop")
        self.assertEqual(again["written"], [])
        hooks_again = json.loads((self.plugin / "hooks" / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(len(hooks_again["hooks"]["sessionStart"]), 1)
        rule_path = self.plugin / "rules" / "builder-kit.mdc"
        rule_path.write_text(rule.rstrip("\n") + "\n\n" + OWN + "\n", encoding="utf-8")
        install.record_yours(self.profile, rule_path, paragraph=OWN, kit=self.kit)
        off = install.disable_host(self.profile, self.kit, "grok-desktop")
        self.assertFalse((self.plugin / ".cursor-plugin" / "plugin.json").exists())
        self.assertFalse((self.plugin / "agents").exists())
        self.assertFalse((self.plugin / "hooks" / "hooks.json").exists())
        self.assertIn(OWN, rule_path.read_text(encoding="utf-8"))
        self.assertNotIn("alwaysApply", rule_path.read_text(encoding="utf-8"))
        self.assertNotIn("---", rule_path.read_text(encoding="utf-8"))
        for name in ("builder-protocol.md", "builder-template", "builder-languages", "builder-interface"):
            self.assertFalse((rule_path.parent / name).exists())
            self.assertFalse((self.plugin / "builder" / name).exists())
        self.assert_entry_texts(self.home / ".grok")
        self.assertTrue(any("shares that folder" in note for note in off["notes"]))
        self.assertTrue((self.home / ".agents" / "skills" / "start-helper" / "SKILL.md").is_file())
        with self.assertRaises(install.Refused):
            install.disable_host(self.profile, self.kit, "grok-desktop")
        install.disable_host(self.profile, self.kit, "grok")
        self.assertFalse((self.home / ".agents" / "skills" / "start-helper" / "SKILL.md").exists())
        self.assertTrue((self.home / ".claude" / "skills" / "start-helper" / "SKILL.md").is_file())

    def test_turning_desktop_off_while_codex_is_off_removes_the_shared_skills(self):
        self.install_claude(Role_files="no", Hooks="no")
        self.marker()
        self.enable("grok-desktop")
        self.assertTrue((self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md").is_file())
        install.disable_host(self.profile, self.kit, "grok-desktop")
        self.assertFalse((self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md").exists())


class TestDesktopHooks(unittest.TestCase):
    def setUp(self):
        import tempfile
        temporary = tempfile.TemporaryDirectory(prefix="builder-desktop-hooks-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.trail = load_tracker()
        self.trail.HOME = str(self.sandbox / "home")
        self.trail.STATE = str(self.sandbox / "state")

    def payload(self, root, **extra):
        return dict({"conversation_id": "d-1", "cwd": root, "workspace_roots": [root], "model_id": ""}, **extra)

    def test_the_shipped_hook_file_uses_the_apps_events_and_no_shell_fallback(self):
        data = json.loads((ROOT / "hooks" / "grok-desktop-hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(set(data), {"version", "hooks"})
        self.assertEqual(data["version"], 1)
        self.assertEqual(set(data["hooks"]), {"sessionStart", "subagentStart", "stop"})
        for event, entries in data["hooks"].items():
            self.assertNotIn("||", entries[0]["command"])
            self.assertIn("hook grok-desktop %s" % event, entries[0]["command"])

    def test_session_start_helper_start_and_stop_answer_in_the_apps_shape(self):
        root = project(self.sandbox / "p")
        start = self.trail.hook_reply("grok-desktop", "sessionStart", self.payload(root), False, {})
        self.assertIn("`Task:` line", start["additional_context"])
        rule = Path(self.trail.HOME) / ".cursor" / "plugins" / "local" / "builder-kit" / "rules" / "builder-kit.mdc"
        rule.parent.mkdir(parents=True)
        text = (ROOT / "global" / "GROK.md").read_text(encoding="utf-8").replace(
            "Orchestrator=host default", "Orchestrator=grok-build-0.1")
        rule.write_text(text, encoding="utf-8")
        self.trail.configure_host("grok-desktop")
        told = self.trail.hook_reply("grok-desktop", "sessionStart", self.payload(root, model_id="grok-4.7"), False, {})
        self.assertIn("grok-4.7", told["additional_context"])
        self.assertIn("grok-build-0.1", told["additional_context"])
        allowed = self.trail.hook_reply("grok-desktop", "subagentStart", self.payload(root, subagent_type="explore", task="Do the cart."), True, {})
        self.assertEqual(allowed, {"permission": "allow"})
        self.assertEqual(self.trail.hook_reply("grok-desktop", "subagentStart", self.payload(root), True, {}), {"permission": "allow"})
        st = {}
        warned = self.trail.hook_reply("grok-desktop", "subagentStart",
                                       self.payload(root, subagent_type="builder-helper", task="Do the cart."), False, st)
        self.assertEqual(warned, {"permission": "allow"})
        self.assertTrue(st.get("spawn_warnings"))
        denied = self.trail.hook_reply("grok-desktop", "subagentStart",
                                       self.payload(root, subagent_type="builder-helper", task="Do the cart."), True, {})
        self.assertEqual(denied["permission"], "deny")
        self.assertIn("Task:", denied["user_message"])
        good = self.trail.hook_reply("grok-desktop", "subagentStart",
                                     self.payload(root, subagent_type="builder-helper", task=GOOD_BRIEF), True, {})
        self.assertEqual(good, {"permission": "allow"})
        st = {}
        stop = self.trail.hook_reply("grok-desktop", "stop", self.payload(root, status="completed", loop_count=0), True, st)
        self.assertIn("task rules", stop["followup_message"])
        self.assertIsNone(self.trail.hook_reply("grok-desktop", "stop", self.payload(root, status="completed", loop_count=0), True, st))
        self.assertIsNone(self.trail.hook_reply("grok-desktop", "stop", self.payload(root, status="aborted", loop_count=0), True, {}))
        self.assertIsNone(self.trail.hook_reply("grok-desktop", "stop", self.payload(root, status="completed", loop_count=1), True, {}))

    def test_a_broken_helper_check_still_allows_the_helper(self):
        with mock.patch.object(self.trail, "read_stdin", return_value={}), \
                mock.patch.object(self.trail, "hook_reply", side_effect=RuntimeError("boom")):
            out, err = mock.Mock(), mock.Mock()
            with mock.patch.object(self.trail.sys, "stdout", out), mock.patch.object(self.trail.sys, "stderr", err):
                code = self.trail.mode_hook("grok-desktop", "subagentStart", True)
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out.write.call_args[0][0]), {"permission": "allow"})

    def run_hook(self, *args, stdin="{}", **env):
        full = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.sandbox / "cfg"), CODEX_HOME=str(self.sandbox / "codex"),
                    GROK_HOME=str(self.sandbox / "grok"), **env)
        for name in ("GROK_HOOK_EVENT", "CURSOR_VERSION"):
            if name not in env:
                full.pop(name, None)
        return subprocess.run([sys.executable, str(TRAIL), *args], input=stdin, capture_output=True, text=True,
                              encoding="utf-8", env=full, timeout=120)

    def test_claude_hooks_step_aside_in_the_app_and_the_kits_own_hooks_do_not(self):
        root = project(self.sandbox / "p")
        data = json.dumps({"cwd": root, "session_id": "c-1"})
        alone = self.run_hook("--host", "claude", "hook", "claude", "SessionStart", stdin=data)
        self.assertIn("additionalContext", alone.stdout)
        for args, stdin, extra in (
            (("--host", "claude", "hook", "claude", "SessionStart"), data, {"CURSOR_VERSION": "3.32.24"}),
            (("--host", "claude", "hook", "claude", "Stop", "--block"), data, {"CURSOR_VERSION": "3.32.24"}),
            (("--host", "claude", "stop",), data, {"CURSOR_VERSION": "3.32.24"}),
            (("--host", "claude", "subagent",), data, {"CURSOR_VERSION": "3.32.24"}),
            (("--host", "claude", "hook", "claude", "SessionStart"), json.dumps({"cwd": root, "cursor_version": "3.32.24"}), {}),
            (("--host", "claude", "stop",), json.dumps({"cwd": root, "session_id": "c-1", "cursor_version": "3.32.24"}), {}),
        ):
            with self.subTest(args=args):
                out = self.run_hook(*args, stdin=stdin, **extra)
                self.assertEqual((out.returncode, out.stdout), (0, ""), out.stderr)
        desk = self.run_hook("--host", "grok-desktop", "hook", "grok-desktop", "sessionStart",
                             stdin=json.dumps({"cwd": root, "cursor_version": "3.32.24"}), CURSOR_VERSION="3.32.24")
        self.assertEqual(desk.returncode, 0, desk.stderr)
        self.assertIn("additional_context", desk.stdout)
        term = self.run_hook("--host", "grok", "hook", "grok", "SessionStart", stdin=data, CURSOR_VERSION="3.32.24")
        self.assertIn("additionalContext", term.stdout)


class TestAssistantsPage(unittest.TestCase):
    def test_one_grok_tab_names_the_two_switches_and_the_two_sentences(self):
        js = (ROOT / "tracker" / "templates" / "scripts" / "settings.js").read_text(encoding="utf-8")
        start = js.index("assistants:function")
        body = js[start:js.index("instructions:function")]
        self.assertIn('x.key!=="grok-desktop"', body)
        self.assertIn('kitT("grok desktop")', body)
        self.assertIn('kitT("grok terminal")', body)
        self.assertIn('kitT("imports off")', body)
        self.assertIn('kitT("billed apart"', body)
        self.assertIn('modelHost=r.key==="grok"?"grok"', body)
        # The sentence follows the assistant row, so the page still opens with a row under its intro.
        self.assertLess(body.index("assistant tab help"), body.index('kitT("imports off")'))
