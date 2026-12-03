# ABOUTME: Tests that the Grok Build desktop plugin keeps only the kit's rule in rules/ and its other texts in builder/.
# ABOUTME: The app registers every Markdown file under rules/ as a rule; an update moves a 3.0.0 layout out of it.

import io
import json
import os
import re
import subprocess
import sys
import tarfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from test_install import ROOT, Scratch, history_available, install  # noqa: E402
from test_language_tracker import load_tracker  # noqa: E402

sys.path.insert(0, str(ROOT / "tracker"))
import hub_service  # noqa: E402

SUPPORT = ("builder-protocol.md", "builder-template", "builder-languages", "builder-interface")
RULE_EXTENSIONS = (".md", ".mdc", ".markdown")
OWN_PARAGRAPH = "When I say ship it, run the tests first and tell me the count."


class DesktopLayout(Scratch):
    def setUp(self):
        super().setUp()
        self.profile = install.Profile(home=str(self.home), env={})
        self.kit = install.Kit(ROOT)
        self.cursor = self.home / ".cursor"
        self.plugin = self.cursor / "plugins" / "local" / "builder-kit"
        self.rules = self.plugin / "rules"
        self.support = self.plugin / "builder"
        (self.cursor / "skills-cursor").mkdir(parents=True)

    def rule_files(self):
        return sorted(p.relative_to(self.rules).as_posix() for p in self.rules.rglob("*")
                      if p.is_file() and p.suffix.lower() in RULE_EXTENSIONS)

    def assert_support_texts(self, folder):
        self.assertEqual((folder / "builder-protocol.md").read_bytes(), self.kit.read("PROTOCOL.md"))
        for installed, source in (("builder-template", "project-template"), ("builder-languages", "languages"),
                                  ("builder-interface", "languages/interface")):
            expected = self.kit.files(source) if installed == "builder-template" else [
                "%s/%s.md" % (source, code) for code in self.kit.packs]
            actual = {p.relative_to(folder / installed).as_posix() for p in (folder / installed).rglob("*") if p.is_file()}
            self.assertEqual(actual, {rel[len(source) + 1:] for rel in expected}, installed)


class TestFreshDesktopLayout(DesktopLayout):
    def test_the_rules_folder_holds_only_the_kits_rule(self):
        self.answers(Assistants="Grok Build Desktop", Hooks="no", Kit_hub="off")
        self.choose_all(self.plan())
        self.apply()
        self.assertEqual(self.rule_files(), ["builder-kit.mdc"])
        self.assert_support_texts(self.support)
        self.assertEqual(self.profile.entry_dir("grok-desktop"), self.support)
        code, out = self.run_cmd("verify")
        self.assertEqual(code, 0, out)

    def test_the_rule_names_the_folder_of_the_kits_other_texts(self):
        self.answers(Assistants="Grok Build Desktop", Hooks="no", Kit_hub="off")
        self.choose_all(self.plan())
        self.apply()
        rule = " ".join((self.rules / "builder-kit.mdc").read_text(encoding="utf-8").split())
        self.assertIn('In the Grok Build desktop app, "beside this file" in this rule means in '
                      '`~/.cursor/plugins/local/builder-kit/builder/`.', rule)
        # The other assistants' instruction files do not carry the desktop's line.
        for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md", "GROK.md"):
            self.assertNotIn("builder-kit/builder/", (ROOT / "global" / name).read_text(encoding="utf-8"), name)
        self.assertEqual(Path("~/.cursor/plugins/local/builder-kit/builder").parts[1:],
                         self.support.relative_to(self.home).parts)

    def test_the_hub_and_the_tracker_read_the_texts_from_the_builder_folder(self):
        self.answers(Assistants="Grok Build Desktop", Hooks="no", Kit_hub="on")
        self.choose_all(self.plan())
        self.apply()
        paths = hub_service.Paths(str(self.home), {}, str(ROOT / "global"), languages={"en": "English"})
        files = paths.files()
        self.assertEqual(Path(files["kit:grok-desktop:protocol"]), self.support / "builder-protocol.md")
        self.assertEqual(Path(files["kit:grok-desktop:language:en"]), self.support / "builder-languages" / "en.md")
        (self.support / "builder-languages" / "en.md").write_text(
            "# English (en)\n\n## Status record\n\n- Focus = Current work\n", encoding="utf-8")
        (self.support / "builder-interface" / "en.md").write_text(
            "# English (en)\n\n## Interface\n\n- settings = My settings\n", encoding="utf-8")
        trail = load_tracker()
        trail.HOME = str(self.home)
        trail.configure_host("grok-desktop")
        english = trail.all_packs()["en"]
        self.assertEqual(english["Focus"], "Current work")
        self.assertEqual(english["_ui"]["settings"], "My settings")


def extract_release(ref, folder):
    raw = subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar", ref], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        # The data filter keeps every member inside folder; Pythons without it have no filter argument.
        tar.extractall(str(folder), **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    return folder


@unittest.skipUnless(history_available(), "needs the kit's Git history and tags")
class TestUpdateFrom300Layout(DesktopLayout):
    def setUp(self):
        super().setUp()
        self.old_kit = extract_release("1599b06", self.box / "kit-3.0.0")
        self.run_old("answers", "--force")
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        for label, value in (("Assistants", "Grok Build Desktop"), ("Name", "Robin"), ("Hooks", "no"),
                             ("Kit hub", "off"), ("Projects list", "no")):
            text = re.sub(r"(?m)^- %s:.*$" % re.escape(label), "- %s: %s" % (label, value), text)
        path.write_text(text, encoding="utf-8")
        self.run_old("plan")
        self.run_old("apply")
        self.assertTrue((self.rules / "builder-protocol.md").is_file(), "the 3.0.0 layout puts the texts in rules/")

    def run_old(self, *argv):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        res = subprocess.run([sys.executable, str(self.old_kit / "install.py"), "--home", str(self.home)] + list(argv),
                             capture_output=True, text=True, encoding="utf-8", env=env, timeout=300)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return res.stdout

    def test_an_update_moves_the_texts_out_of_rules_and_keeps_the_owners_changes(self):
        proto = self.rules / "builder-protocol.md"
        proto.write_text(proto.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + OWN_PARAGRAPH + "\n", encoding="utf-8")
        own_rule = self.rules / "my-rule.mdc"
        own_rule.write_text("---\nalwaysApply: true\n---\nSpeak softly.\n", encoding="utf-8")
        own_pack = self.rules / "builder-languages" / "my-notes.md"
        own_pack.write_text("Notes of my own.\n", encoding="utf-8")
        self.choose_all(self.plan())
        self.apply()
        self.assertEqual(self.rule_files(), ["builder-kit.mdc", "builder-languages/my-notes.md", "my-rule.mdc"])
        self.assertEqual(own_rule.read_text(encoding="utf-8"), "---\nalwaysApply: true\n---\nSpeak softly.\n")
        self.assertEqual(own_pack.read_text(encoding="utf-8"), "Notes of my own.\n")
        moved = (self.support / "builder-protocol.md").read_text(encoding="utf-8")
        self.assertIn(OWN_PARAGRAPH, moved)
        for name in ("builder-template", "builder-interface"):
            self.assertFalse([p for p in (self.rules / name).rglob("*") if p.is_file()] if (self.rules / name).exists() else [])
        self.assertFalse((self.rules / "builder-protocol.md").exists())
        rule = (self.rules / "builder-kit.mdc").read_text(encoding="utf-8")
        self.assertIn("plugins/local/builder-kit/builder/", rule)
        self.assertIn("Robin", rule)
        manifest = json.loads((self.builder / install.MANIFEST).read_text(encoding="utf-8"))
        self.assertFalse([k for k in manifest["files"] if "/rules/" in k and not k.endswith("/rules/builder-kit.mdc")])
        # The paragraph was written by hand outside the hub, so the check still asks for one review of it.
        code, out = self.run_cmd("verify")
        problems = [line for line in out.splitlines() if "Review it in the kit hub" in line]
        self.assertEqual(len(problems), 1, out)
        self.assertIn("builder/builder-protocol.md", problems[0])
        self.assertEqual(self.plan()["actions"], [])

    def test_an_unchanged_3_0_0_layout_moves_without_a_question(self):
        data = self.plan()
        asks = [a["target"] for a in data["actions"] if a["conflict"]]
        self.assertEqual(asks, [])
        self.apply()
        self.assertEqual(self.rule_files(), ["builder-kit.mdc"])
        self.assert_support_texts(self.support)

    def test_a_rule_the_owner_changed_gains_the_note_and_keeps_the_change(self):
        rule = self.rules / "builder-kit.mdc"
        rule.write_text(rule.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + OWN_PARAGRAPH + "\n", encoding="utf-8")
        self.choose_all(self.plan())
        self.apply()
        text = rule.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(install.DESKTOP_RULE_HEAD + install.DESKTOP_RULE_NOTE))
        self.assertIn(OWN_PARAGRAPH, text)
        self.assertEqual(text.count(install.DESKTOP_RULE_NOTE), 1)
        self.assertEqual(self.plan()["actions"], [])

    def test_turning_off_a_3_0_0_layout_removes_the_texts_in_rules(self):
        install.disable_host(self.profile, self.kit, "grok-desktop")
        self.assertEqual(self.rule_files() if self.rules.exists() else [], [])


if __name__ == "__main__":
    unittest.main()
