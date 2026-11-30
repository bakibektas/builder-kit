# ABOUTME: Tests turning one assistant on and off: detection, a location the owner points to, enable, disable, round trip.
# ABOUTME: Also tests that every assistant gets the same instruction text and the hub's side-by-side copies of it.

import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from test_install import Scratch

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TRACKER))
import install  # noqa: E402
import hub_kit as hk  # noqa: E402
import hub_service as hs  # noqa: E402

VENDOR_SITES = {"claude": "https://code.claude.com/", "codex": "https://developers.openai.com/codex",
                "antigravity": "https://antigravity.google/docs", "grok": "https://docs.x.ai/build"}
FOREIGN_HOOK = {"hooks": [{"type": "command", "command": "my-own-stop-check"}]}
OWN_PARAGRAPH = "Always answer with a short summary first, then the details."


def program(folder, name):
    """Make an empty file that stands for an assistant's program; detection only looks for it, never runs it."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(b"")
    return path


class HostHome(Scratch):
    """A scratch home with a profile and the kit checkout; no assistant program exists unless a test makes one."""

    def setUp(self):
        super().setUp()
        self.profile = install.Profile(home=str(self.home), env={})
        self.kit = install.Kit(ROOT)

    def install(self, **values):
        self.answers(**values)
        data = self.plan()
        self.choose_all(data)
        self.apply()

    def manifest(self):
        return install.load_manifest(self.builder)

    def check(self):
        report = install.run_check(self.profile, self.kit)
        return [] if report is None else report["items"]

    def answers_line(self, label):
        text = (self.builder / install.ANSWERS_MD).read_text(encoding="utf-8")
        return re.search(r"(?m)^- %s: (.*)$" % re.escape(label), text).group(1)


class TestDetect(HostHome):
    def test_the_command_on_the_path_counts_as_installed(self):
        bin_dir = self.box / "bin"
        cmd = program(bin_dir, "claude.exe" if os.name == "nt" else "claude")
        found = install.detect_host(self.profile, "claude", search_path=str(bin_dir))
        self.assertTrue(found["installed"])
        self.assertEqual(found["found_by"], "path")
        self.assertEqual(Path(found["command"]), cmd)
        self.assertEqual(found["version_command"], ["claude", "--version"])
        self.assertEqual(Path(found["settings_dir"]), self.home / ".claude")

    def test_a_known_install_folder_counts_on_each_system(self):
        cases = (("linux", "antigravity", self.home / ".local" / "bin", "agy"),
                 ("windows", "antigravity", self.home / "AppData" / "Local" / "agy" / "bin", "agy.exe"),
                 ("macos", "claude", self.home / ".local" / "bin", "claude"))
        for system, host, folder, name in cases:
            with self.subTest(system=system, host=host):
                cmd = program(folder, name)
                found = install.detect_host(self.profile, host, search_path="", system=system)
                self.assertEqual((found["installed"], found["found_by"]), (True, "folder"))
                self.assertEqual(Path(found["command"]), cmd)
                cmd.unlink()

    def test_a_settings_folder_alone_counts_as_installed(self):
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "config.toml").write_text("model = \"x\"\n", encoding="utf-8")
        found = install.detect_host(self.profile, "codex", search_path="")
        self.assertEqual((found["installed"], found["found_by"], found["command"]), (True, "settings", None))

    def test_nothing_found_gives_the_makers_page_and_command_for_this_system(self):
        for host in install.HOSTS:
            for system in ("windows", "macos", "linux"):
                with self.subTest(host=host, system=system):
                    found = install.detect_host(self.profile, host, search_path="", system=system)
                    self.assertFalse(found["installed"])
                    self.assertIsNone(found["found_by"])
                    self.assertTrue(found["download"]["page"].startswith(VENDOR_SITES[host]), found["download"])
                    self.assertTrue(found["download"]["command"])
                    self.assertRegex(found["download"]["checked"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertIn("install.ps1", install.detect_host(self.profile, "grok", search_path="", system="windows")["download"]["command"])
        # Codex's pages document no version flag, so the kit names none rather than guess one.
        self.assertIsNone(install.detect_host(self.profile, "codex", search_path="")["version_command"])

    def test_detection_never_runs_a_program(self):
        program(self.box / "bin", "agy.exe" if os.name == "nt" else "agy")
        with mock.patch.object(subprocess, "run", side_effect=AssertionError("ran")), \
                mock.patch.object(subprocess, "Popen", side_effect=AssertionError("ran")):
            for host in install.HOSTS:
                install.detect_host(self.profile, host, search_path=str(self.box / "bin"))

    def test_an_unknown_assistant_is_refused(self):
        with self.assertRaises(install.Refused):
            install.detect_host(self.profile, "notepad", search_path="")


class TestLocation(HostHome):
    def test_a_program_the_owner_points_to_is_recorded_and_used(self):
        cmd = program(self.box / "tools", "grok.exe")
        got = install.set_host_location(self.profile, "grok", str(cmd))
        self.assertEqual((got["kind"], Path(got["path"])), ("command", cmd))
        self.assertIn("Grok Build=%s" % install.fwd(cmd), self.answers_line("Assistant locations"))
        found = install.detect_host(self.profile, "grok", search_path="")
        self.assertEqual((found["installed"], found["found_by"], Path(found["command"])), (True, "location", cmd))

    def test_a_folder_holding_the_program_records_the_program(self):
        cmd = program(self.box / "agy" / "bin", "agy")
        got = install.set_host_location(self.profile, "antigravity", str(cmd.parent))
        self.assertEqual((got["kind"], Path(got["path"])), ("command", cmd))

    def test_a_settings_folder_is_recorded_and_becomes_the_assistants_folder(self):
        moved = self.box / "codex-home"
        moved.mkdir()
        (moved / "auth.json").write_text("{}", encoding="utf-8")
        got = install.set_host_location(self.profile, "codex", str(moved))
        self.assertEqual(got["kind"], "settings")
        self.assertEqual(install.located_profile(self.profile).dirs["codex"], moved)
        found = install.detect_host(self.profile, "codex", search_path="")
        self.assertEqual((found["installed"], found["found_by"], Path(found["settings_dir"])), (True, "location", moved))

    def test_a_folder_that_is_not_the_assistants_is_refused_with_a_reason(self):
        empty = self.box / "empty"
        empty.mkdir()
        claude = program(self.box / "x", "claude.exe")
        for host, path, words in (("codex", empty, "Codex"), ("codex", claude, "claude"), ("grok", self.box / "nowhere", "no file or folder")):
            with self.subTest(path=path):
                with self.assertRaises(install.Refused) as cm:
                    install.set_host_location(self.profile, host, str(path))
                self.assertIn(words, str(cm.exception))
        self.assertFalse((self.builder / install.ANSWERS_MD).exists())

    def test_the_answers_file_with_locations_still_plans(self):
        cmd = program(self.box / "tools", "codex")
        install.set_host_location(self.profile, "codex", str(cmd))
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"(?m)^- (Assistants|Name):.*$", lambda m: "- %s: %s" % (m.group(1), "Codex" if m.group(1) == "Assistants" else "Robin"), text), encoding="utf-8")
        self.assertTrue(self.plan()["actions"])


class TestEnableDisable(HostHome):
    def customise_claude(self):
        """Give the Claude Code install the owner's own touches: a foreign hook, an edited kit skill, an own skill and an
        own paragraph in the global file."""
        claude = self.home / ".claude"
        settings = json.loads((claude / "settings.json").read_text(encoding="utf-8"))
        settings["hooks"]["Stop"].insert(0, FOREIGN_HOOK)
        settings["model"] = "opus"
        (claude / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        skill = claude / "skills" / "checkpoint" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nAlso tidy the desk.\n", encoding="utf-8")
        install.approve_file(self.profile, self.kit, skill, "hub edit")
        own = claude / "skills" / "my-notes" / "SKILL.md"
        own.parent.mkdir()
        own.write_text("---\nname: my-notes\ndescription: Keep notes.\n---\n\nWrite notes.\n", encoding="utf-8")
        install.record_yours(self.profile, own, kit=self.kit)
        entry = claude / "CLAUDE.md"
        entry.write_text(entry.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + OWN_PARAGRAPH + "\n", encoding="utf-8")
        install.record_yours(self.profile, entry, paragraph=OWN_PARAGRAPH, kit=self.kit)
        self.assertEqual(self.check(), [])

    def test_turning_on_refuses_an_assistant_that_is_not_installed(self):
        self.install()
        with self.assertRaises(install.Refused) as cm:
            install.enable_host(self.profile, self.kit, "grok", search_path="")
        self.assertIn("https://docs.x.ai/build/overview", str(cm.exception))
        self.assertFalse((self.home / ".grok").exists())

    def test_turning_on_installs_everything_for_that_assistant_only(self):
        self.install(Role_files="yes", Hooks="yes")
        before = {p: p.read_bytes() for p in (self.home / ".claude").rglob("*") if p.is_file()}
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text("{}", encoding="utf-8")
        done = install.enable_host(self.profile, self.kit, "codex", search_path="")
        self.assertEqual(done["host"], "codex")
        entry = (self.home / ".codex" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Kit version %s" % self.kit.version, entry)
        self.assertIn("- Preferred name or nickname: Robin.", entry)
        self.assertTrue((self.home / ".codex" / "builder-protocol.md").is_file())
        self.assertTrue((self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md").is_file())
        self.assertTrue((self.home / ".codex" / "agents" / "builder_helper.toml").is_file())
        self.assertIn("hook codex", (self.home / ".codex" / "hooks.json").read_text(encoding="utf-8"))
        # Claude Code's files are not touched by turning Codex on.
        self.assertEqual({p: p.read_bytes() for p in (self.home / ".claude").rglob("*") if p.is_file()}, before)
        self.assertEqual(self.answers_line("Assistants"), "Claude Code, Codex")
        self.assertEqual(self.manifest()["hosts"]["codex"]["state"], "on")
        self.assertEqual(self.check(), [])
        self.assertEqual(self.run_cmd("verify")[0], 0, self.run_cmd("verify")[1])

    def test_turning_off_removes_every_kit_text_and_nothing_else(self):
        self.install(Role_files="yes", Hooks="yes", Projects_list="yes")
        self.customise_claude()
        claude = self.home / ".claude"
        done = install.disable_host(self.profile, self.kit, "claude")
        backup = Path(done["backup"])
        self.assertTrue(backup.name.endswith("-claude"), backup)
        self.assertTrue(backup.parent == self.builder / "backups")
        left = sorted(p.relative_to(claude).as_posix() for p in claude.rglob("*") if p.is_file())
        self.assertEqual(left, ["CLAUDE.md", "settings.json", "skills/my-notes/SKILL.md"])
        # The owner's paragraph stays in their own instruction file; no kit text, version or preferences remain.
        entry = (claude / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertEqual(entry.strip(), OWN_PARAGRAPH)
        settings = json.loads((claude / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["hooks"], {"Stop": [FOREIGN_HOOK]})
        self.assertEqual(settings["model"], "opus")
        self.assertNotIn(install.NARROW_GRANT, json.dumps(settings))
        # Every removed text is in the backup, the edited skill with the owner's edit.
        self.assertIn("Also tidy the desk.", (backup / ".claude" / "skills" / "checkpoint" / "SKILL.md").read_text(encoding="utf-8"))
        self.assertTrue((backup / ".claude" / "builder-protocol.md").is_file())
        m = self.manifest()
        self.assertEqual(m["hosts"]["claude"]["state"], "off")
        self.assertFalse([k for k, r in m["files"].items() if isinstance(r, dict) and r.get("host") == "claude" and r.get("source") != "yours"])
        self.assertEqual(self.check(), [])
        self.assertEqual(self.answers_line("Assistants"), "")
        self.assertIn("Claude Code", done["summary"])

    def test_turning_off_and_on_again_keeps_the_owners_customisations(self):
        self.install(Role_files="yes", Hooks="yes")
        self.customise_claude()
        claude = self.home / ".claude"
        install.disable_host(self.profile, self.kit, "claude")
        program(self.box / "bin", "claude.exe" if os.name == "nt" else "claude")
        install.enable_host(self.profile, self.kit, "claude", search_path=str(self.box / "bin"))
        self.assertIn("Also tidy the desk.", (claude / "skills" / "checkpoint" / "SKILL.md").read_text(encoding="utf-8"))
        entry = (claude / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("Kit version %s" % self.kit.version, entry)
        self.assertEqual(entry.count(OWN_PARAGRAPH), 1)
        self.assertTrue((claude / "skills" / "my-notes" / "SKILL.md").is_file())
        settings = json.loads((claude / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["hooks"]["Stop"][0], FOREIGN_HOOK)
        self.assertIn("hook claude Stop", json.dumps(settings))
        self.assertTrue((claude / "agents" / "builder-helper.md").is_file())
        self.assertEqual(self.manifest()["hosts"]["claude"]["state"], "on")
        self.assertEqual(self.answers_line("Assistants"), "Claude Code")
        self.assertEqual(self.check(), [])
        self.assertEqual(self.plan()["actions"], [])

    def test_turning_off_without_keeping_yours_removes_the_owners_own_texts_too(self):
        self.install(Hooks="yes")
        self.customise_claude()
        install.disable_host(self.profile, self.kit, "claude", keep_yours=False)
        claude = self.home / ".claude"
        left = sorted(p.relative_to(claude).as_posix() for p in claude.rglob("*") if p.is_file())
        self.assertEqual(left, ["settings.json"])
        self.assertEqual(self.check(), [])

    def test_a_skills_folder_shared_with_an_assistant_still_on_stays(self):
        self.install(Assistants="Codex, Grok Build")
        install.disable_host(self.profile, self.kit, "codex")
        self.assertTrue((self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md").is_file())
        self.assertFalse((self.home / ".codex" / "AGENTS.md").exists())
        self.assertTrue((self.home / ".grok" / "AGENTS.md").is_file())
        self.assertEqual(self.check(), [])
        self.assertEqual(self.answers_line("Assistants"), "Grok Build")

    def test_turning_off_takes_out_only_the_settings_lines_the_kit_added(self):
        grok = self.home / ".grok"
        grok.mkdir()
        own = "# my Grok settings\n[ui]\ntheme = \"auto\"\n"
        (grok / "config.toml").write_text(own, encoding="utf-8")
        self.install(Assistants="Claude Code, Codex, Grok Build", Projects_list="yes")
        text = (grok / "config.toml").read_text(encoding="utf-8")
        self.assertIn("skills = false", text)
        self.assertIn("projects/**", text)
        self.assertIn("writable_roots", (self.home / ".codex" / "config.toml").read_text(encoding="utf-8"))
        install.disable_host(self.profile, self.kit, "grok")
        self.assertEqual((grok / "config.toml").read_text(encoding="utf-8"), own)
        install.disable_host(self.profile, self.kit, "codex")
        # The kit wrote Codex's settings file from nothing, so without the kit's line nothing of it is left.
        self.assertFalse((self.home / ".codex" / "config.toml").exists())
        self.assertEqual(self.check(), [])

    def test_the_owners_own_instruction_file_loses_only_the_kits_line_and_gets_it_back(self):
        claude = self.home / ".claude"
        claude.mkdir()
        own = "# My rules\n\nAlways write tests first.\n"
        (claude / "CLAUDE.md").write_text(own, encoding="utf-8")
        self.install()
        self.assertIn(install.READ_LINE, (claude / "CLAUDE.md").read_text(encoding="utf-8"))
        install.disable_host(self.profile, self.kit, "claude")
        self.assertEqual((claude / "CLAUDE.md").read_text(encoding="utf-8"), own)
        self.assertFalse((claude / install.ENTRY_SIDE).exists())
        install.enable_host(self.profile, self.kit, "claude", search_path="")
        self.assertIn(install.READ_LINE, (claude / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertIn("Kit version", (claude / install.ENTRY_SIDE).read_text(encoding="utf-8"))
        self.assertEqual(self.check(), [])

    def test_the_command_line_turns_off_only_with_yes(self):
        self.install(Assistants="Claude Code, Codex")
        code, out = self.run_cmd("disable", "codex")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("--yes", out)
        self.assertTrue((self.home / ".codex" / "AGENTS.md").is_file())
        code, out = self.run_cmd("disable", "Codex", "--yes")
        self.assertEqual(code, 0, out)
        self.assertFalse((self.home / ".codex" / "AGENTS.md").exists())
        code, out = self.run_cmd("detect", "codex")
        self.assertEqual(code, 0, out)
        self.assertIn("Codex", out)
        (self.home / ".codex" / "auth.json").write_text("{}", encoding="utf-8")
        code, out = self.run_cmd("enable", "codex")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.home / ".codex" / "AGENTS.md").is_file())

    def test_turning_off_an_assistant_that_is_not_on_is_refused(self):
        self.install()
        with self.assertRaises(install.Refused):
            install.disable_host(self.profile, self.kit, "codex")

    def test_host_states_name_on_off_and_never(self):
        self.install(Assistants="Claude Code, Codex")
        install.disable_host(self.profile, self.kit, "codex")
        self.assertEqual(install.host_states(self.profile),
                         {"claude": "on", "codex": "off", "antigravity": "never", "grok": "never"})


class TestIdenticalInstructions(unittest.TestCase):
    def core(self, name):
        text = (ROOT / "global" / name).read_text(encoding="utf-8")
        title = text.split("\n", 1)[0]
        return title, text.split("<!-- /PERSONALIZE -->", 1)[1]

    def test_every_assistant_gets_the_same_instruction_text(self):
        cores = {n: self.core(n) for n in ("CLAUDE.md", "AGENTS.md", "GEMINI.md", "GROK.md")}
        self.assertEqual(len(set(cores.values())), 1, sorted(cores))

    def test_the_shared_text_names_each_assistants_own_facts(self):
        _title, core = self.core("CLAUDE.md")
        for words in ("`$role-orchestrator`", "`~/.claude/`", "`~/.codex/`", "`~/.gemini/`", "`~/.grok/`", "Claude Code's copy"):
            self.assertIn(words, core)


class TestHubAssistants(HostHome):
    def paths(self):
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        return hs.Paths(str(self.home), env, str(ROOT / "global"), languages={"en": "English"})

    def test_the_copies_of_one_instruction_sit_side_by_side_for_each_enabled_assistant(self):
        self.install(Assistants="Claude Code, Codex")
        st = hs.state(self.paths())
        copies = {c["id"]: c for c in st["copies"]}
        role = copies["core:your role first"]
        self.assertEqual(role["hosts"], ["claude", "codex"])
        self.assertEqual(Path(role["copies"]["claude"]["path"]), self.home / ".claude" / "CLAUDE.md")
        self.assertEqual(Path(role["copies"]["codex"]["path"]), self.home / ".codex" / "AGENTS.md")
        self.assertEqual(role["copies"]["claude"]["text"], role["copies"]["codex"]["text"])
        self.assertFalse(role["differs"])
        skill = copies["kit:skill:checkpoint:"]
        self.assertEqual(Path(skill["copies"]["codex"]["path"]), self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md")
        # A long text travels once, by reference into the state's shared texts.
        self.assertTrue(skill["copies"]["claude"].get("tref") or skill["copies"]["claude"]["text"])
        hooks = [c for c in st["copies"] if c["kind"] == "hooks"]
        self.assertTrue(all(set(c["copies"]) <= {"claude", "codex"} for c in hooks))

    def test_the_state_lists_each_assistant_with_its_detection_and_state(self):
        self.install()
        st = hs.state(self.paths())
        rows = {r["key"]: r for r in st["assistants"]}
        self.assertEqual(set(rows), set(install.HOSTS))
        self.assertEqual(rows["claude"]["state"], "on")
        self.assertEqual(rows["grok"]["state"], "never")
        self.assertTrue(rows["grok"]["first_time"])
        self.assertIn("download", rows["grok"]["detect"])

    def test_the_hub_turns_an_assistant_off_only_after_the_owner_confirms(self):
        self.install(Assistants="Claude Code, Codex")
        paths = self.paths()
        writer = hs.Writer(paths)
        with self.assertRaises(hs.Refused) as cm:
            writer.apply({"kind": "assistant-off", "host": "codex"}, {})
        self.assertEqual(cm.exception.status, 428)
        self.assertTrue((self.home / ".codex" / "AGENTS.md").is_file())
        info = {}
        writer.apply({"kind": "assistant-off", "host": "codex", "confirm": True}, {}, info)
        self.assertFalse((self.home / ".codex" / "AGENTS.md").exists())
        self.assertEqual(info["assistant"]["host"], "codex")

    def test_the_hub_points_to_an_installation_and_turns_the_assistant_on(self):
        self.install()
        paths = self.paths()
        writer = hs.Writer(paths)
        moved = self.box / "grok-home"
        moved.mkdir()
        (moved / "config.toml").write_text("", encoding="utf-8")
        info = {}
        writer.apply({"kind": "assistant-location", "host": "grok", "path": str(moved)}, {}, info)
        self.assertEqual(info["assistant"]["kind"], "settings")
        self.assertEqual(Path(paths.host_home("grok")), moved)
        info = {}
        writer.apply({"kind": "assistant-on", "host": "grok"}, {}, info)
        self.assertTrue((moved / "AGENTS.md").is_file())
        self.assertFalse((self.home / ".grok").exists())

    def test_a_refusal_from_the_installer_reaches_the_page_in_plain_words(self):
        self.install()
        with self.assertRaises(hs.Refused) as cm:
            hs.Writer(self.paths()).apply({"kind": "assistant-location", "host": "codex", "path": str(self.box / "nowhere")}, {})
        self.assertEqual(cm.exception.status, 409)
        self.assertIn("no file or folder", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
