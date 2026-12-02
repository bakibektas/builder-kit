# ABOUTME: Antigravity is one assistant: the desktop app, the optional agy command, or both.
# ABOUTME: Old labels still name it, and a migration plugin is only reported when it copied the kit.

import plistlib
from pathlib import Path

from test_hosts import ROOT, HostHome, program

import install  # noqa: E402
import hub_kit  # noqa: E402
import hub_service as hs  # noqa: E402


def bundle(root, name="Antigravity"):
    """An Antigravity.app whose Info.plist names the app. Detection reads the list and does not launch it."""
    app = root / "Applications" / "Antigravity.app"
    (app / "Contents").mkdir(parents=True)
    (app / "Contents" / "Info.plist").write_bytes(plistlib.dumps({
        "CFBundleName": name, "CFBundleExecutable": name, "CFBundleDisplayName": name}))
    return app


class TestAntigravityDetect(HostHome):
    def test_app_only_cli_only_and_both_on_macos_and_windows(self):
        cases = (
            ("macos", "app", True, False),
            ("macos", "cli", False, True),
            ("macos", "both", True, True),
            ("windows", "app", True, False),
            ("windows", "cli", False, True),
            ("windows", "both", True, True),
        )
        for system, kind, want_app, want_cli in cases:
            with self.subTest(system=system, kind=kind):
                home = self.box / ("%s-%s" % (system, kind))
                home.mkdir()
                profile = install.Profile(home=str(home), env={})
                disk = self.box / ("disk-%s-%s" % (system, kind))
                disk.mkdir()
                if system == "macos" and want_app:
                    bundle(disk)
                if system == "windows" and want_app:
                    (home / ".gemini" / "antigravity").mkdir(parents=True)
                if want_cli:
                    folder = home / ".local" / "bin" if system == "macos" else home / "AppData" / "Local" / "agy" / "bin"
                    program(folder, "agy" if system == "macos" else "agy.exe")
                found = install.detect_host(profile, "antigravity", search_path="", system=system, machine=disk)
                self.assertTrue(found["installed"])
                self.assertEqual(found["app"], want_app)
                self.assertEqual(found["cli"], want_cli)
                self.assertEqual(found["surfaces"], [s for s, on in (("app", want_app), ("cli", want_cli)) if on])

    def test_config_without_agy_is_the_app_and_config_with_agy_is_not_both(self):
        (self.home / ".gemini" / "config").mkdir(parents=True)
        app = install.detect_host(self.profile, "antigravity", search_path="", system="windows", machine=self.box / "no-app")
        self.assertEqual((app["installed"], app["app"], app["cli"], app["found_by"]), (True, True, False, "settings"))
        program(self.home / "AppData" / "Local" / "agy" / "bin", "agy.exe")
        both = install.detect_host(self.profile, "antigravity", search_path="", system="windows", machine=self.box / "no-app")
        self.assertEqual((both["installed"], both["app"], both["cli"]), (True, False, True))

    def test_a_bundle_whose_plist_names_another_app_is_not_antigravity(self):
        disk = self.box / "other-app"
        bundle(disk, name="Something Else")
        found = install.detect_host(self.profile, "antigravity", search_path="", system="macos", machine=disk)
        self.assertFalse(found["installed"])
        self.assertEqual(found["surfaces"], [])

    def test_a_recorded_bundle_is_the_program(self):
        disk = self.box / "recorded"
        app = bundle(disk)
        got = install.set_host_location(self.profile, "antigravity", str(app))
        self.assertEqual(got["kind"], "command")
        found = install.detect_host(self.profile, "antigravity", search_path="", system="macos", machine=self.box / "empty")
        self.assertEqual((found["installed"], found["found_by"], found["app"], found["cli"]), (True, "location", True, False))
        self.assertEqual(Path(found["command"]), app.resolve())

    def test_old_labels_still_name_antigravity(self):
        for word in ("Antigravity CLI", "Antigravity (App and CLI)", "agy", "gemini", "antigravity"):
            self.assertEqual(install.host_from_word(word), "antigravity", word)
        self.answers(Assistants="Antigravity (App and CLI)", Name="Robin")
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        text = text.replace("- Role models Antigravity CLI:", "- Role models Antigravity (App and CLI):", 1)
        path.write_text(text, encoding="utf-8")
        self.assertTrue(self.plan()["actions"])
        back = hs.assistant_values("antigravity", {
            "Plans": "Antigravity CLI=Google AI Ultra",
            "Role models": "Antigravity CLI (Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto)"})
        self.assertEqual(back["plan"], "Google AI Ultra")
        self.assertEqual(back["roles"]["Helper"], "auto")
        visible = hs.assistant_values("antigravity", {
            "Plans": "Antigravity (App and CLI)=Free",
            "Role models": "Antigravity (App and CLI) (Orchestrator=neon latest, Helper=auto, Reviewer=auto, Decision audit=auto)"})
        self.assertEqual(visible["plan"], "Free")
        self.assertEqual(visible["roles"]["Orchestrator"], "neon latest")
        self.assertEqual(hs.assistant_lines("antigravity", "plan", "Google AI Ultra")[1], "Antigravity CLI=Google AI Ultra")

    def test_a_recorded_app_bundle_is_not_the_settings_folder(self):
        app = bundle(self.box / "not-settings")
        self.answers(Assistants="Antigravity CLI", Name="Robin")
        got = install.set_host_location(self.profile, "antigravity", str(app))
        self.assertEqual(got["kind"], "command")
        self.assertNotIn("antigravity", hub_kit.recorded_settings(str(self.builder)))


class TestImportDuplicates(HostHome):
    def test_a_copied_kit_text_is_named_and_other_plugin_files_are_left_alone(self):
        plugin = self.home / ".gemini" / "config" / "plugins" / "migrated-settings"
        skill = plugin / "skills" / "checkpoint" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        original = (ROOT / "skills" / "checkpoint" / "SKILL.md").read_text(encoding="utf-8")
        skill.write_text(original, encoding="utf-8")
        other = plugin / "skills" / "checkpoint-notes" / "SKILL.md"
        other.parent.mkdir()
        other.write_text(original + "\nMy own note.\n", encoding="utf-8")
        unrelated = plugin / "skills" / "my-notes" / "SKILL.md"
        unrelated.parent.mkdir()
        unrelated.write_text("---\nname: my-notes\n---\n\nNot the kit.\n", encoding="utf-8")
        (plugin / "rules").mkdir()
        rule = plugin / "rules" / "claude.md"
        rule.write_text("---\ntrigger: always_on\n---\n\nKit version 3.0.0\n\nFollow the kit.\n", encoding="utf-8")
        plain = plugin / "rules" / "notes.md"
        plain.write_text("Remember the milk.\n", encoding="utf-8")
        opening = "You are a helper: another assistant, the orchestrator, started you to do one task."
        # The kit's own opening line, so a converted agent still matches after its front matter changes.
        for path in (ROOT / "roles").rglob("builder-helper.md"):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("You are a helper:"):
                    opening = line
                    break
        agent = plugin / "agents" / "builder-helper.md"
        agent.parent.mkdir()
        agent.write_text("---\nsubagent: true\n---\n\n%s\n" % opening, encoding="utf-8")
        stranger = plugin / "agents" / "my-agent.md"
        stranger.write_text(opening + "\n", encoding="utf-8")
        manifest = plugin / "plugin.json"
        manifest.write_text("{}\n", encoding="utf-8")
        own = self.home / ".gemini" / "config" / "skills" / "checkpoint" / "SKILL.md"
        own.parent.mkdir(parents=True)
        own.write_text(original, encoding="utf-8")
        before = {p: p.read_bytes() for p in plugin.rglob("*") if p.is_file()}
        got = install.import_duplicates(self.profile, ROOT)
        self.assertEqual(got["plugin"], "migrated-settings")
        self.assertIn("rules/claude.md", got["files"])
        self.assertIn("skills/checkpoint/SKILL.md", got["files"])
        self.assertIn("agents/builder-helper.md", got["files"])
        self.assertNotIn("notes.md", got["files"])
        self.assertNotIn("my-notes", got["files"])
        self.assertNotIn("my-agent", got["files"])
        self.assertNotIn("checkpoint-notes", got["files"])
        self.assertEqual({p: p.read_bytes() for p in plugin.rglob("*") if p.is_file()}, before)
        self.assertIsNone(install.import_duplicates(install.Profile(home=str(self.box / "empty-home"), env={}), ROOT))
