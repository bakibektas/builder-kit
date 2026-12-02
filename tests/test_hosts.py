# ABOUTME: Tests turning one assistant on and off: detection, a location the owner points to, enable, disable, round trip.
# ABOUTME: Also tests that every assistant gets the same instruction text and the hub's side-by-side copies of it.

import io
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
from test_integrity import FakeTerminal

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TRACKER))
import install  # noqa: E402
import hub_kit as hk  # noqa: E402
import hub_service as hs  # noqa: E402

VENDOR_SITES = {"claude": "https://code.claude.com/", "codex": "https://developers.openai.com/codex",
                "antigravity": "https://antigravity.google/docs", "grok": "https://docs.x.ai/build",
                "grok-desktop": "https://docs.grok.com/build"}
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
                    found = install.detect_host(self.profile, host, search_path="", system=system,
                                                machine=self.box / "no-desktop-app")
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
    def test_apply_backup_failure_leaves_every_original_untouched(self):
        skill = self.own_kit_named_skill(self.claude / "skills")
        entry = self.claude / "CLAUDE.md"
        entry.write_text("Owner entry.\n", encoding="utf-8")
        originals = {p: p.read_bytes() for p in (entry, skill)}
        self.answers()
        self.choose_all(self.plan(), "kit")
        copy = shutil.copy2

        def fail_second(src, dst):
            if Path(src) == skill:
                raise OSError("Backup is locked")
            return copy(src, dst)

        with mock.patch.object(install.shutil, "copy2", side_effect=fail_second):
            code, out = self.run_cmd("apply")
        self.assertEqual(code, install.EXIT_ROLLED_BACK, out)
        self.assertIn(install.fwd(skill), out)
        self.assertIn("No target files were changed", out)
        self.assertEqual({p: p.read_bytes() for p in originals}, originals)

    def test_apply_write_failure_restores_old_files_and_removes_creations(self):
        from types import SimpleNamespace

        created, existing, locked = [self.home / name for name in ("a", "b", "c")]
        existing.write_bytes(b"old")
        locked.write_bytes(b"locked")
        act = SimpleNamespace(id="one", outcomes={"kit": {created: b"add", existing: None, locked: b"edit"}})
        write = install.write_atomic

        def fail_locked(path, data):
            if path == locked:
                raise OSError("File is locked")
            return write(path, data)

        with mock.patch.object(install, "write_atomic", side_effect=fail_locked):
            with self.assertRaisesRegex(install.RolledBack, "Every changed file was put back"):
                install.write_planned(self.profile, self.kit, {"kind": "install"},
                                      SimpleNamespace(actions=[act]), {"one": "kit"}, "apply")
        self.assertFalse(created.exists())
        self.assertEqual(existing.read_bytes(), b"old")
        self.assertEqual(locked.read_bytes(), b"locked")

    def test_apply_reports_an_unrestored_file_and_continues_restoring_others(self):
        from types import SimpleNamespace

        first, second, locked = [self.home / name for name in ("a", "b", "c")]
        for path in (first, second, locked):
            path.write_bytes(b"old")
        act = SimpleNamespace(id="one", outcomes={"kit": {first: b"edit", second: b"edit", locked: b"edit"}})
        write, copy = install.write_atomic, shutil.copy2

        def fail_locked(path, data):
            if path == locked:
                raise OSError("Write is locked")
            return write(path, data)

        def fail_restore(src, dst):
            path = Path(src)
            if path.name == second.name and path.parent != self.home:
                raise OSError("Restore is locked")
            return copy(src, dst)

        with mock.patch.object(install, "write_atomic", side_effect=fail_locked), \
                mock.patch.object(install.shutil, "copy2", side_effect=fail_restore):
            with self.assertRaises(install.RolledBack) as error:
                install.write_planned(self.profile, self.kit, {"kind": "install"},
                                      SimpleNamespace(actions=[act]), {"one": "kit"}, "apply")
        self.assertIn("Could not put back " + install.fwd(second), str(error.exception))
        self.assertEqual(first.read_bytes(), b"old")
        self.assertEqual(next((self.builder / "backups").glob("*/b")).read_bytes(), b"old")

    def test_off_failure_restores_removed_files_and_keeps_the_manifest(self):
        self.install()
        entry = self.claude / "CLAUDE.md"
        skill = self.claude / "skills" / "checkpoint" / "SKILL.md"
        manifest_path = self.builder / install.MANIFEST
        originals = {p: p.read_bytes() for p in (entry, skill, manifest_path)}
        unlink = Path.unlink

        def fail_locked(path, *args, **kwargs):
            if path == skill:
                raise PermissionError("Skill is locked")
            return unlink(path, *args, **kwargs)

        with mock.patch.object(Path, "unlink", fail_locked):
            with self.assertRaises(install.Refused):
                install.disable_host(self.profile, self.kit, "claude")
        self.assertEqual({p: p.read_bytes() for p in originals}, originals)
        self.assertEqual(install.host_states(self.profile)["claude"], "on")

    def test_off_manifest_failure_restores_the_assistant_and_saved_answers(self):
        self.install()
        paths = (self.claude / "CLAUDE.md", self.builder / install.ANSWERS_MD, self.builder / install.MANIFEST)
        originals = {p: p.read_bytes() for p in paths}
        write = install.write_atomic

        def fail_manifest(path, data):
            if path == paths[-1]:
                raise OSError("Manifest is locked")
            return write(path, data)

        with mock.patch.object(install, "write_atomic", side_effect=fail_manifest):
            with self.assertRaisesRegex(install.Refused, "Manifest is locked"):
                install.disable_host(self.profile, self.kit, "claude")
        self.assertEqual({p: p.read_bytes() for p in paths}, originals)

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

    def own_kit_named_skill(self, folder, name="checkpoint"):
        """Write a skill of the owner's own under a name the kit ships, which an install must ask about."""
        skill = folder / name / "SKILL.md"
        skill.parent.mkdir(parents=True, exist_ok=True)
        skill.write_text("---\nname: %s\ndescription: Mine.\n---\n\nMy own way.\n" % name, encoding="utf-8")
        return skill

    def test_turning_on_with_a_choice_asks_first_and_writes_nothing(self):
        self.install()
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text("{}", encoding="utf-8")
        skill = self.own_kit_named_skill(self.home / ".agents" / "skills")
        done = install.enable_host(self.profile, self.kit, "codex", search_path="")
        self.assertEqual(done["written"], [])
        asks = done["asks"]
        self.assertEqual([a["target"] for a in asks], [install.fwd(skill)])
        self.assertEqual(sorted(asks[0]["choices"]), ["kit", "mine"])
        # The recommended choice comes preselected, so the owner only has to confirm it.
        self.assertEqual(asks[0]["choice"], asks[0]["recommend"])
        self.assertFalse((self.home / ".codex" / "AGENTS.md").exists())
        self.assertEqual(install.host_states(self.profile)["codex"], "never")
        self.assertIn("My own way.", skill.read_text(encoding="utf-8"))
        done = install.enable_host(self.profile, self.kit, "codex", search_path="", choices={install.fwd(skill): "kit"})
        self.assertEqual(done["asks"], [])
        self.assertEqual(done["choices"], {install.fwd(skill): "kit"})
        self.assertNotIn("My own way.", skill.read_text(encoding="utf-8"))
        self.assertTrue((self.home / ".codex" / "AGENTS.md").is_file())
        self.assertEqual(self.check(), [])

    def test_a_choice_after_turning_off_leaves_the_assistant_off_until_the_owner_chooses(self):
        self.install(Hooks="yes")
        self.customise_claude()
        claude = self.home / ".claude"
        skill = claude / "skills" / "checkpoint" / "SKILL.md"
        install.disable_host(self.profile, self.kit, "claude")
        # The kit's text of the edited skill changed while the assistant was off, so turning on must ask.
        m = self.manifest()
        rec = m["hosts"]["claude"]["files"][install.fwd(skill.resolve())]["record"]
        rec["base"] = install.store_text(self.builder, b"An older kit text.\n")
        install.save_manifest(self.builder, m)
        before = {p: p.read_bytes() for p in claude.rglob("*") if p.is_file()}
        done = install.enable_host(self.profile, self.kit, "claude", search_path="")
        self.assertEqual([a["target"] for a in done["asks"]], [install.fwd(skill)])
        # The texts put back from the backup go away again, so nothing changed while the owner decides.
        self.assertEqual({p: p.read_bytes() for p in claude.rglob("*") if p.is_file()}, before)
        self.assertEqual(self.manifest(), m)
        self.assertEqual(install.host_states(self.profile)["claude"], "off")
        install.enable_host(self.profile, self.kit, "claude", search_path="", choices={install.fwd(skill): "mine"})
        self.assertIn("Also tidy the desk.", skill.read_text(encoding="utf-8"))
        self.assertEqual(install.host_states(self.profile)["claude"], "on")
        self.assertEqual(self.check(), [])

    def test_the_command_line_asks_the_choice_in_a_terminal_and_refuses_without_one(self):
        self.install()
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text("{}", encoding="utf-8")
        skill = self.own_kit_named_skill(self.home / ".agents" / "skills")
        with mock.patch.object(sys, "stdin", io.StringIO("")):
            code, out = self.run_cmd("enable", "codex")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn(install.fwd(skill), out)
        self.assertIn("terminal", out)
        self.assertFalse((self.home / ".codex" / "AGENTS.md").exists())
        with mock.patch.object(sys, "stdin", FakeTerminal("nonsense\nmine\n")):
            code, out = self.run_cmd("enable", "codex")
        self.assertEqual(code, 0, out)
        self.assertIn("Chose mine", out)
        self.assertIn("My own way.", skill.read_text(encoding="utf-8"))
        self.assertTrue((self.home / ".codex" / "AGENTS.md").is_file())

    def test_enter_in_the_terminal_takes_the_recommended_choice(self):
        self.install()
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text("{}", encoding="utf-8")
        skill = self.own_kit_named_skill(self.home / ".agents" / "skills")
        with mock.patch.object(sys, "stdin", FakeTerminal("\n")):
            code, out = self.run_cmd("enable", "codex")
        self.assertEqual(code, 0, out)
        self.assertIn("press Enter for mine", out)
        self.assertIn("My own way.", skill.read_text(encoding="utf-8"))

    def test_untracked_skill_is_identified_as_the_owners_and_recommends_keep(self):
        skill = self.own_kit_named_skill(self.claude / "skills")
        self.answers()
        action = next(a for a in self.plan()["actions"] if a["target"] == install.fwd(skill))
        self.assertEqual(action["recommend"], "mine")
        self.assertIn("kit did not write", action["reason"])

    def test_off_keeps_both_recorded_and_retained_owner_skills_at_kit_paths(self):
        skills = {host: self.own_kit_named_skill(self.profile.skills_dir(host)) for host in ("claude", "codex")}
        originals = {p: p.read_bytes() for p in skills.values()}
        self.answers(Assistants="Claude Code, Codex")
        self.choose_all(self.plan(), "mine")
        self.apply()
        manifest = self.manifest()
        rec = manifest["files"][install.fwd(skills["codex"])]
        rec.update(source="yours", action="yours")
        install.save_manifest(self.builder, manifest)
        for host, skill in skills.items():
            with self.subTest(host=host):
                result = install.disable_host(self.profile, self.kit, host)
                self.assertIn(install.fwd(skill), result["kept"])
                self.assertEqual(skill.read_bytes(), originals[skill])

    def test_grok_desktop_repairs_restore_the_rule_header_and_role_text(self):
        self.install(Assistants="Grok Build Desktop")
        rule = self.profile.entry("grok-desktop")
        role = self.profile.agents_dir("grok-desktop") / install.ROLE_FILES["grok-desktop"][0]
        original_role = role.read_bytes()
        for path in (rule, role):
            with self.subTest(path=path):
                path.write_bytes(path.read_bytes() + b"\nAn unsaved addition.\n")
                item = install.find_item(self.profile, self.kit, install.fwd(path))
                _key, repaired = install.repair_plan(self.profile, self.kit, item, "kit")
                if path == rule:
                    self.assertTrue(repaired.startswith(install.DESKTOP_RULE_HEAD.encode("utf-8")))
                else:
                    self.assertEqual(repaired, original_role)

    def own_protocol_paragraphs(self):
        """Add two paragraphs of the owner's own after the protocol's second paragraph; record the first as theirs."""
        proto = self.home / ".claude" / "builder-protocol.md"
        paras = install.paragraphs(proto.read_text(encoding="utf-8"))
        mine = ["My own rule: name every branch after its task.", "And a second rule of mine, written outside the hub."]
        proto.write_text(install.join_paragraphs(paras[:2] + mine + paras[2:]), encoding="utf-8")
        install.record_yours(self.profile, proto, paragraph=mine[0], kit=self.kit)
        return proto, paras, mine

    def test_the_owners_protocol_paragraphs_stay_on_disk_while_off_and_come_back(self):
        self.install()
        proto, paras, mine = self.own_protocol_paragraphs()
        done = install.disable_host(self.profile, self.kit, "claude")
        self.assertFalse(proto.exists())
        kept = self.builder / "yours" / "claude-protocol.md"
        text = kept.read_text(encoding="utf-8")
        for p in mine:
            self.assertIn(p, text)
        self.assertTrue(any(install.fwd(kept) in n for n in done["notes"]), done["notes"])
        # Without the backup the kept file alone brings the paragraphs back, after the paragraph they followed.
        shutil.rmtree(done["backup"])
        install.enable_host(self.profile, self.kit, "claude", search_path="")
        now = install.paragraphs(proto.read_text(encoding="utf-8"))
        self.assertEqual(now[:4], paras[:2] + mine)
        self.assertEqual([now.count(p) for p in mine], [1, 1])
        self.assertFalse(kept.exists())
        rec = self.manifest()["files"][install.fwd(proto.resolve())]
        self.assertEqual(rec["yours"], [install.para_sha12(mine[0])])
        # The paragraph recorded as yours is approved again; the one written outside the hub is still reported.
        self.assertEqual([install.fwd(it["file"]) for it in self.check()], [install.fwd(proto.resolve())])

    def test_with_the_backup_the_protocol_paragraphs_come_back_once(self):
        self.install()
        proto, paras, mine = self.own_protocol_paragraphs()
        install.disable_host(self.profile, self.kit, "claude")
        install.enable_host(self.profile, self.kit, "claude", search_path="")
        now = install.paragraphs(proto.read_text(encoding="utf-8"))
        self.assertEqual([now.count(p) for p in mine], [1, 1])
        self.assertFalse((self.builder / "yours" / "claude-protocol.md").exists())

    def test_turning_off_without_keeping_yours_keeps_no_protocol_paragraphs(self):
        self.install()
        self.own_protocol_paragraphs()
        install.disable_host(self.profile, self.kit, "claude", keep_yours=False)
        self.assertFalse((self.builder / "yours" / "claude-protocol.md").exists())

    def forget_config_lines(self, drop_record=False):
        """Make the install look like one made before the kit recorded the lines it adds to config.toml."""
        m = self.manifest()
        for key in [k for k in m["files"] if k.endswith("/config.toml")]:
            if drop_record:
                del m["files"][key]
            else:
                m["files"][key].pop("lines", None)
        install.save_manifest(self.builder, m)

    def test_an_older_install_loses_the_kits_codex_root_and_keeps_every_other_line(self):
        codex = self.home / ".codex"
        codex.mkdir()
        own = ('model = "o3"\n\n[sandbox_workspace_write]\nwritable_roots = [\n  "/work",  # my work\n]\n'
               'network_access = true\n')
        (codex / "config.toml").write_text(own, encoding="utf-8")
        self.install(Assistants="Claude Code, Codex", Projects_list="yes")
        root = install.fwd(self.profile.projects_dir)
        self.assertIn('"%s"' % root, (codex / "config.toml").read_text(encoding="utf-8"))
        self.forget_config_lines(drop_record=True)
        later = '\n[profiles.fast]\nmodel = "o4-mini"\n'
        with open(codex / "config.toml", "a", encoding="utf-8") as f:
            f.write(later)
        install.disable_host(self.profile, self.kit, "codex")
        self.assertEqual((codex / "config.toml").read_text(encoding="utf-8"), own + later)

    def test_an_older_install_loses_the_kits_grok_lines_and_keeps_every_other_line(self):
        grok = self.home / ".grok"
        grok.mkdir()
        own = ('# my Grok settings\n[compat.claude]\nagents = true\n\n[permission]\nallow = ["Read(/work/**)"]  # mine\n\n'
               '[ui]\ntheme = "auto"\n')
        (grok / "config.toml").write_text(own, encoding="utf-8")
        self.install(Assistants="Claude Code, Grok Build", Projects_list="yes")
        text = (grok / "config.toml").read_text(encoding="utf-8")
        self.assertIn("skills = false", text)
        self.assertIn("projects/**", text)
        self.forget_config_lines()
        (grok / "config.toml").write_text('model = "grok-5"\n' + text, encoding="utf-8")
        install.disable_host(self.profile, self.kit, "grok")
        self.assertEqual((grok / "config.toml").read_text(encoding="utf-8"), 'model = "grok-5"\n' + own)

    def test_an_older_install_keeps_a_setting_the_owner_had_before_the_kit(self):
        grok = self.home / ".grok"
        grok.mkdir()
        own = "[compat.claude]\nskills = false\n"
        (grok / "config.toml").write_text(own, encoding="utf-8")
        self.install(Assistants="Claude Code, Grok Build", Projects_list="yes")
        self.forget_config_lines()
        install.disable_host(self.profile, self.kit, "grok")
        self.assertEqual((grok / "config.toml").read_text(encoding="utf-8"), own)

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
                         {"claude": "on", "codex": "off", "antigravity": "never", "grok": "never",
                          "grok-desktop": "never"})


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
    def test_hub_preferences_survive_update_and_turning_an_assistant_on(self):
        bin_dir = self.box / "bin"
        program(bin_dir, "codex.exe" if os.name == "nt" else "codex")
        self.install(Assistants="Claude Code, Codex", Keep_Claude_Code_chats_for_a_year="yes")
        paths = self.paths()
        paths.languages["tr"] = "Türkçe"
        writer = hs.Writer(paths)
        changes = [
            {"kind": "you", "field": "name", "value": "Sam"},
            {"kind": "you", "field": "role", "value": "Editor"},
            {"kind": "you", "field": "tone", "value": "Brief"},
            {"kind": "language", "value": "tr"},
            {"kind": "records-language", "value": "en"},
            {"kind": "assistant", "host": "claude", "field": "plan", "value": "Max"},
            {"kind": "assistant", "host": "codex", "field": "plan", "value": "Plus"},
            {"kind": "assistant", "host": "codex", "field": "roles", "value": {"Helper": "gpt-5"}},
            {"kind": "assistant", "host": "codex", "field": "helpers", "value": "solo"},
            {"kind": "retention", "days": 45},
        ]
        for change in changes:
            writer.apply(change, hs.state(paths)["hashes"])
        self.choose_all(self.plan())
        self.apply()
        claude = self.profile.entry("claude")
        codex = self.profile.entry("codex")
        for entry in (claude, codex):
            values = hs.personalize_values(entry.read_text(encoding="utf-8"))
            self.assertIn("Sam", values["Preferred name or nickname"])
            self.assertEqual(values["Role"].rstrip("."), "Editor")
            self.assertEqual(values["Tone"].rstrip("."), "Brief")
            self.assertIn("(tr)", values["Language"])
            self.assertIn("(en)", values["Records language"])
        self.assertIn("Claude Code=Max", claude.read_text(encoding="utf-8"))
        self.assertIn("Codex=Plus", codex.read_text(encoding="utf-8"))
        self.assertIn("Helper=gpt-5", codex.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(self.profile.hooks_file("claude").read_text(encoding="utf-8"))["cleanupPeriodDays"], 45)
        install.disable_host(self.profile, self.kit, "codex")
        writer.apply({"kind": "you", "field": "name", "value": "Jo"}, hs.state(paths)["hashes"])
        install.enable_host(self.profile, self.kit, "codex", search_path=str(bin_dir))
        values = hs.personalize_values(codex.read_text(encoding="utf-8"))
        self.assertIn("Jo", values["Preferred name or nickname"])
        self.assertEqual(values["Helpers"], "work solo")
        self.assertIn("Codex=Plus", values["Plans"])
        self.assertIn("Helper=gpt-5", values["Role models"])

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

    def kit_skill(self, name):
        return (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")

    def test_a_copy_customized_in_one_assistant_carries_the_kits_original_for_its_column(self):
        # The owner's report: a skill customized in Codex's folder showed only the text box, with no difference.
        self.install(Assistants="Claude Code, Codex")
        codex = self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md"
        codex.write_text(self.kit_skill("checkpoint") + "\nAlso tidy the desk.\n", encoding="utf-8")
        st = hs.state(self.paths())
        skill = {c["id"]: c for c in st["copies"]}["kit:skill:checkpoint:"]
        self.assertTrue(skill["differs"])
        cx, cl = skill["copies"]["codex"], skill["copies"]["claude"]
        self.assertEqual((cx["status"], cl["status"]), ("changed", "default"))
        text = lambda c, f: c[f] or st["texts"].get(c[f[0] + "ref"], "")
        self.assertIn("Also tidy the desk.", text(cx, "text"))
        # Each column compares its copy with the kit's original; an unchanged copy is its own original.
        self.assertEqual(text(cx, "default").strip(), self.kit_skill("checkpoint").strip())
        self.assertEqual(cl["default"] + cl.get("dref", ""), "")
        # Each column names the file it saves to, so one copy can go back to the original alone.
        self.assertEqual((cx["file"], cl["file"]), ("kit:codex:skill:checkpoint", "kit:claude:skill:checkpoint"))
        self.assertEqual(skill["copies"]["claude"]["key"], "")
        core = {c["id"]: c for c in st["copies"]}["core:your role first"]
        self.assertEqual(core["copies"]["codex"]["file"], "global:codex")

    def test_restoring_one_copy_leaves_the_other_assistants_copies_alone(self):
        self.install(Assistants="Claude Code, Codex")
        claude = self.home / ".claude" / "skills" / "checkpoint" / "SKILL.md"
        codex = self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md"
        for f, line in ((claude, "Claude's own line."), (codex, "Codex's own line.")):
            f.write_text(self.kit_skill("checkpoint") + "\n" + line + "\n", encoding="utf-8")
        paths = self.paths()
        change = {"kind": "kit", "file": "kit:codex:skill:checkpoint", "key": "", "text": "", "reset": True, "confirm": True, "only": True}
        hs.Writer(paths).apply(change, hs.state(paths)["hashes"])
        self.assertEqual(codex.read_text(encoding="utf-8").strip(), self.kit_skill("checkpoint").strip())
        self.assertIn("Claude's own line.", claude.read_text(encoding="utf-8"))

    def test_restoring_one_paragraph_copy_leaves_the_other_global_files_alone(self):
        self.install(Assistants="Claude Code, Codex")
        paths = self.paths()
        files = {h: Path(paths.global_file(h)) for h in ("claude", "codex")}
        key = next(it["key"] for it in hs.state_hosts(paths)[0]["items"] if it["key"] == "your role first")
        for h, f in files.items():
            t = f.read_text(encoding="utf-8")
            f.write_text(t.replace("**Your role first.**", "**Your role first.** (%s)" % h, 1), encoding="utf-8")
        change = {"kind": "item", "host": "claude", "key": key, "text": "", "reset": True, "confirm": True, "only": True}
        hs.Writer(paths).apply(change, hs.state(paths)["hashes"])
        self.assertNotIn("(claude)", files["claude"].read_text(encoding="utf-8"))
        self.assertIn("(codex)", files["codex"].read_text(encoding="utf-8"))

    def test_a_skill_in_the_folder_codex_and_grok_share_is_written_once(self):
        self.install(Assistants="Codex, Grok Build")
        paths = self.paths()
        shared = self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md"
        text = self.kit_skill("checkpoint") + "\nOne shared line.\n"
        change = {"kind": "kit", "file": "kit:codex:skill:checkpoint", "key": "", "text": text, "confirm": True}
        hs.Writer(paths).apply(change, hs.state(paths)["hashes"])
        self.assertIn("One shared line.", shared.read_text(encoding="utf-8"))
        skill = {c["id"]: c for c in hs.state(paths)["copies"]}["kit:skill:checkpoint:"]
        self.assertEqual(skill["copies"]["codex"]["path"], skill["copies"]["grok"]["path"])

    def test_the_state_lists_each_assistant_with_its_detection_and_state(self):
        self.install()
        st = hs.state(self.paths())
        rows = {r["key"]: r for r in st["assistants"]}
        self.assertEqual(set(rows), set(install.HOSTS))
        self.assertEqual(rows["claude"]["state"], "on")
        self.assertEqual(rows["grok"]["state"], "never")
        self.assertTrue(rows["grok"]["first_time"])
        self.assertIn("download", rows["grok"]["detect"])

    def test_the_hub_gets_the_choices_and_turns_on_with_the_owners_choice(self):
        self.install()
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "auth.json").write_text("{}", encoding="utf-8")
        skill = self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: checkpoint\ndescription: Mine.\n---\n\nMy own way.\n", encoding="utf-8")
        writer = hs.Writer(self.paths())
        info = {}
        writer.apply({"kind": "assistant-on", "host": "codex"}, {}, info)
        asks = info["assistant"]["asks"]
        self.assertEqual([a["target"] for a in asks], [install.fwd(skill)])
        self.assertFalse((self.home / ".codex" / "AGENTS.md").exists())
        info = {}
        writer.apply({"kind": "assistant-on", "host": "codex", "choices": {install.fwd(skill): "mine"}}, {}, info)
        self.assertEqual(info["assistant"]["asks"], [])
        self.assertIn("My own way.", skill.read_text(encoding="utf-8"))
        self.assertTrue((self.home / ".codex" / "AGENTS.md").is_file())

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


class FakeInstaller:
    """Stands in for install.py behind the hub: records each call and answers as the real one does, writing nothing."""

    class Refused(Exception):
        pass

    def __init__(self, installed=("claude",)):
        self.installed, self.calls = set(installed), []

    def Profile(self, **kw):
        return kw

    def Kit(self, root):
        return root

    def detect_host(self, profile, host, search_path=None, system=None):
        self.calls.append(("detect", host))
        found = host in self.installed
        return {"host": host, "installed": found, "command": "/bin/" + host if found else None, "version_command": None,
                "settings_dir": None, "found_by": "path" if found else None,
                "download": {"page": "https://example.org/" + host, "command": "install " + host, "system": "linux", "checked": "2026-11-30"}}

    def set_host_location(self, profile, host, path):
        self.calls.append(("location", host, path))
        if not path.endswith(host):
            raise self.Refused("That folder holds none of %s's files." % host)
        self.installed.add(host)
        return {"host": host, "kind": "settings", "path": path}

    def enable_host(self, profile, kit, host, today=None, choices=None, search_path=None):
        self.calls.append(("on", host))
        if host not in self.installed:
            raise self.Refused("%s is not installed. Install it from https://example.org/%s first." % (host, host))
        return {"host": host, "summary": "Turned on", "written": ["a"], "backup": "", "choices": {}, "restored": [], "notes": []}

    def disable_host(self, profile, kit, host, keep_yours=True):
        self.calls.append(("off", host, keep_yours))
        return {"host": host, "summary": "Turned off", "removed": ["a"], "changed": [], "kept": ["mine"], "backup": "b", "notes": []}

    def host_states(self, profile):
        return {h: ("on" if h in self.installed else "never") for h in install.HOSTS}


class TestHubAssistantRequests(Scratch):
    """The page's four assistant requests, through the hub service, against a fake installer."""

    def setUp(self):
        super().setUp()
        self.fake = FakeInstaller()
        patcher = mock.patch.object(hk, "installer", lambda paths: self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home)}, str(ROOT / "global"), languages={"en": "English"})
        self.writer = hs.Writer(self.paths)

    def send(self, change):
        info = {}
        self.writer.apply(change, {}, info)
        return info["assistant"]

    def refused(self, change):
        with self.assertRaises(hs.Refused) as cm:
            self.writer.apply(change, {})
        return cm.exception

    def test_detect_reports_found_or_the_makers_page_and_command(self):
        self.assertTrue(self.send({"kind": "assistant-detect", "host": "claude"})["installed"])
        missing = self.send({"kind": "assistant-detect", "host": "grok"})
        self.assertFalse(missing["installed"])
        self.assertEqual(missing["download"]["command"], "install grok")

    def test_a_location_the_installer_refuses_comes_back_as_409_in_its_own_words(self):
        exc = self.refused({"kind": "assistant-location", "host": "grok", "path": "/nowhere"})
        self.assertEqual(exc.status, 409)
        self.assertIn("holds none of grok's files", str(exc))
        self.assertEqual(self.send({"kind": "assistant-location", "host": "grok", "path": "/opt/grok"})["kind"], "settings")

    def test_turning_on_an_assistant_that_is_not_installed_is_refused_then_works_once_located(self):
        self.assertEqual(self.refused({"kind": "assistant-on", "host": "codex"}).status, 409)
        self.send({"kind": "assistant-location", "host": "codex", "path": "/home/me/.codex"})
        self.assertEqual(self.send({"kind": "assistant-on", "host": "codex"})["summary"], "Turned on")

    def test_turning_off_asks_first_and_keeps_the_owners_texts_unless_told(self):
        exc = self.refused({"kind": "assistant-off", "host": "claude"})
        self.assertEqual((exc.status, exc.extra["key"]), (428, "confirm assistant off"))
        self.assertNotIn(("off", "claude", True), self.fake.calls)
        self.assertEqual(self.send({"kind": "assistant-off", "host": "claude", "confirm": True})["kept"], ["mine"])
        self.assertIn(("off", "claude", True), self.fake.calls)

    def test_without_an_installer_that_can_do_it_the_page_hears_not_ready(self):
        with mock.patch.object(hk, "installer", lambda paths: None):
            exc = self.refused({"kind": "assistant-detect", "host": "claude"})
        self.assertEqual((exc.status, exc.extra["key"]), (501, "assistants not ready"))


if __name__ == "__main__":
    unittest.main()


class TestDetectCommand(unittest.TestCase):
    def test_an_assistant_found_as_an_app_is_reported_without_an_error(self):
        # The Antigravity app is found by its bundle and has no command on the PATH.
        found = {"host": "antigravity", "installed": True, "found_by": "app",
                 "command": "/Applications/Antigravity.app", "settings_dir": "/Users/x/.gemini"}
        lines = []
        args = mock.Mock(host="antigravity")
        with mock.patch.object(install, "detect_host", return_value=found), \
                mock.patch.object(install, "make_profile", return_value=None):
            code = install.cmd_detect(args, None, lines.append)
        self.assertEqual(code, install.EXIT_OK)
        self.assertIn("found by its app", lines[0])
