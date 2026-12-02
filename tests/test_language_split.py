# ABOUTME: Checks that a language pack's record words and the hub's interface texts are separate files.
# ABOUTME: Covers the hub's reading order, the instruction weight and an update from the old combined pack.

import json
import unittest
from pathlib import Path

from test_install import Scratch
from test_language_tracker import load_tracker

ROOT = Path(__file__).resolve().parents[1]
CODES = (
    "en", "zh", "es", "hi", "ar", "pt", "bn", "ru", "ja", "de", "fr", "tr", "ko", "it", "id", "vi", "ur", "fa",
    "mr", "te", "ta",
)


def pack_text(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def swap(data, old, new):
    """Replace one `- key = value` line, whichever line end the installed file uses."""
    raw_old, raw_new = old.encode("utf-8"), new.encode("utf-8")
    for end in (b"\r\n", b"\n"):
        if raw_old + end in data:
            return data.replace(raw_old + end, raw_new + end, 1)
    raise AssertionError("missing line %s" % old)


class TestPackFiles(unittest.TestCase):
    def test_each_code_has_record_words_and_an_interface_file(self):
        for code in CODES:
            words = ROOT / "languages" / (code + ".md")
            ui = ROOT / "languages" / "interface" / (code + ".md")
            with self.subTest(language=code):
                self.assertTrue(words.is_file())
                self.assertTrue(ui.is_file())
                self.assertNotIn("\n## Interface\n", "\n" + pack_text(words))
                self.assertTrue(pack_text(ui).startswith("## Interface\n"))

    def test_the_assistant_is_not_sent_to_the_interface_files(self):
        for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md", "GROK.md"):
            text = pack_text(ROOT / "global" / name)
            self.assertNotIn("builder-interface", text, name)
            self.assertNotIn("languages/interface", text, name)
        for name in ("switch-language", "tidy-records"):
            text = pack_text(ROOT / "skills" / name / "SKILL.md")
            self.assertNotIn("builder-interface", text, name)
            self.assertNotIn("languages/interface", text, name)
        protocol = pack_text(ROOT / "PROTOCOL.md")
        self.assertNotIn("builder-interface", protocol)
        self.assertNotIn("languages/interface", protocol)
        self.assertIn("not in these packs", protocol)
        for path in (ROOT / "languages" / "README.md", ROOT / "INSTALL.md", ROOT / "tracker" / "README.md", ROOT / "HISTORY.md"):
            self.assertIn("languages/interface/", pack_text(path), path.name)


class TestHubReadsInterface(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.trail = load_tracker()
        self.box = tempfile.TemporaryDirectory(prefix="builder-split-")
        self.addCleanup(self.box.cleanup)
        self.home = Path(self.box.name)
        self.trail.HOST_HOME = str(self.home)
        self.trail._LANGUAGE_PACKS.clear()

    def pack(self):
        self.trail._LANGUAGE_PACKS.clear()
        return self.trail.all_packs()["en"]

    def test_interface_strings_come_from_the_interface_file(self):
        pack = self.pack()
        self.assertEqual(pack["_ui"]["kit hub"], "Kit hub")
        self.assertEqual(pack["docs"], "docs")
        self.assertNotIn("kit hub", {k for k in pack if not str(k).startswith("_")})
        self.assertEqual(self.trail.ui_strings("en")[0]["kit hub"], "Kit hub")

    def test_an_installed_word_pack_does_not_wipe_the_interface(self):
        folder = self.home / "builder-languages"
        folder.mkdir()
        (folder / "en.md").write_text("# English (en)\n\n## Names\n\n- docs = papers\n", encoding="utf-8")
        pack = self.pack()
        self.assertEqual(pack["docs"], "papers")
        self.assertEqual(pack["_name"], "English")
        self.assertEqual(pack["_ui"]["kit hub"], "Kit hub")
        self.assertEqual(pack["_ui"]["settings"], "Settings")

    def test_an_old_combined_pack_still_supplies_strings_until_the_override(self):
        folder = self.home / "builder-languages"
        folder.mkdir()
        (folder / "en.md").write_text(
            "# English (en)\n\n## Names\n\n- docs = papers\n\n## Interface\n\n- kit hub = Old hub\n", encoding="utf-8")
        pack = self.pack()
        self.assertEqual(pack["docs"], "papers")
        self.assertEqual(pack["_ui"]["kit hub"], "Old hub")
        self.assertEqual(pack["_ui"]["settings"], "Settings")
        ui = self.home / "builder-interface"
        ui.mkdir()
        (ui / "en.md").write_text("## Interface\n\n- kit hub = Home hub\n", encoding="utf-8")
        pack = self.pack()
        self.assertEqual(pack["docs"], "papers")
        self.assertEqual(pack["_name"], "English")
        self.assertEqual(pack["_ui"]["kit hub"], "Home hub")
        self.assertEqual(pack["_ui"]["settings"], "Settings")


class TestInstructionWeight(unittest.TestCase):
    def setUp(self):
        import shutil
        import sys
        import tempfile
        sys.path.insert(0, str(ROOT / "tracker"))
        import hub_kit
        import hub_service as hs
        self.hk, self.hs = hub_kit, hs
        box = tempfile.TemporaryDirectory(prefix="builder-split-weight-")
        self.addCleanup(box.cleanup)
        self.home = Path(box.name) / "home"
        (self.home / ".builder").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        shutil.copy(ROOT / "global" / "CLAUDE.md", self.home / ".claude" / "CLAUDE.md")
        self.lang = self.home / ".claude" / "builder-languages"
        self.lang.mkdir()
        shutil.copy(ROOT / "languages" / "en.md", self.lang / "en.md")
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(ROOT / "global"))

    def language_item(self):
        st = self.hs.state(self.paths)
        item = next(it for h in st["hosts"] for it in h["kit"] if it["kind"] == "language")
        copy = next(c for c in st["copies"] if c["kind"] == "language")
        return st, item, copy

    def test_the_row_counts_only_the_assistants_words(self):
        assistant = pack_text(ROOT / "languages" / "en.md")
        _st, item, copy = self.language_item()
        shown = item["text"] or _st["texts"][item["tref"]]
        self.assertNotIn("## Interface", shown)
        weight = self.hk.estimate_tokens(self.hk._block(assistant))
        self.assertEqual(item["tokens"], weight)
        self.assertEqual(copy["tokens"], weight)
        self.assertEqual(item["status"], "default")
        interface = pack_text(ROOT / "languages" / "interface" / "en.md")
        combined = assistant + interface
        (self.lang / "en.md").write_text(combined, encoding="utf-8")
        st, item, copy = self.language_item()
        shown = item["text"] or st["texts"][item["tref"]]
        self.assertNotIn("## Interface", shown)
        self.assertEqual(item["status"], "default")
        self.assertEqual(item["tokens"], weight)
        self.assertEqual(copy["tokens"], weight)
        self.assertLess(weight, self.hk.estimate_tokens(combined))


class TestInstallSplit(Scratch):
    def fresh(self):
        self.answers()
        data = self.plan()
        self.choose_all(data)
        self.apply()
        return data

    def test_a_fresh_install_puts_the_two_halves_in_two_folders(self):
        import install
        data = self.fresh()
        targets = [a["target"] for a in data["actions"]]
        languages = [t for t in targets if "/builder-languages/" in t]
        interfaces = [t for t in targets if "/builder-interface/" in t]
        self.assertEqual(len(languages), 21)
        self.assertEqual(len(interfaces), 21)
        folder = self.claude / "builder-languages"
        ui = self.claude / "builder-interface"
        self.assertEqual(len(list(folder.glob("*.md"))), 21)
        self.assertEqual(len(list(ui.glob("*.md"))), 21)
        self.assertFalse((folder / "interface").exists())
        for path in folder.glob("*.md"):
            self.assertFalse(install.pack_has_interface(pack_text(path)), path.name)
        for path in ui.glob("*.md"):
            self.assertTrue(pack_text(path).startswith("## Interface\n"), path.name)
        self.assertEqual(self.run_cmd("verify")[0], 0)

    def _old_pack(self, words_edit=None, ui_edit=None, base_edit=None):
        import install
        self.fresh()
        lang = self.claude / "builder-languages" / "en.md"
        iface = self.claude / "builder-interface" / "en.md"
        words, ui = lang.read_bytes(), iface.read_bytes()
        combined = words + ui
        base = combined
        if base_edit:
            base = base_edit(base)
        current = combined
        if words_edit:
            current = words_edit(current)
        if ui_edit:
            current = ui_edit(current)
        digest = install.store_text(self.builder, base)
        manifest = json.loads((self.builder / install.MANIFEST).read_text(encoding="utf-8"))
        key = next(k for k in manifest["files"] if k.endswith("/builder-languages/en.md"))
        rec = manifest["files"][key]
        rec["kit_sha256"] = digest
        rec["base"] = digest
        rec["sha256"] = digest
        iface_key = next(k for k in manifest["files"] if k.endswith("/builder-interface/en.md"))
        manifest["files"].pop(iface_key)
        install.save_manifest(self.builder, manifest)
        iface.unlink()
        lang.write_bytes(current)
        return lang, iface

    def test_an_unedited_old_pack_moves_without_a_question(self):
        import install
        lang, iface = self._old_pack()
        data = self.plan()
        conflicts = [a for a in data["actions"] if a["conflict"] and a["target"].endswith("/en.md")]
        self.assertEqual(conflicts, [])
        self.apply()
        text = pack_text(lang)
        ui = pack_text(iface)
        self.assertFalse(install.pack_has_interface(text))
        self.assertNotIn("kit hub", text)
        self.assertTrue(ui.startswith("## Interface\n"))
        self.assertIn("- kit hub = Kit hub\n", ui)
        self.assertEqual(lang.read_bytes(), (ROOT / "languages" / "en.md").read_bytes())
        self.assertEqual(iface.read_bytes(), (ROOT / "languages" / "interface" / "en.md").read_bytes())

    def test_an_edited_old_pack_keeps_the_owners_lines(self):
        import install
        lang, iface = self._old_pack(
            words_edit=lambda b: swap(b, "- docs = docs", "- docs = papers"),
            ui_edit=lambda b: swap(b, "- kit hub = Kit hub", "- kit hub = Home hub"))
        data = self.plan()
        self.choose_all(data, "merge")
        self.apply()
        text = pack_text(lang)
        ui = pack_text(iface)
        self.assertIn("- docs = papers\n", text)
        self.assertFalse(install.pack_has_interface(text))
        self.assertNotIn("kit hub", text)
        self.assertNotIn("- docs = ", ui)
        self.assertIn("- kit hub = Home hub\n", ui)
        self.assertTrue(ui.startswith("## Interface\n"))
        keys = [line.split(" = ", 1)[0] for line in ui.splitlines() if line.startswith("- ")]
        self.assertEqual(len(keys), len(set(keys)))

    def test_a_line_both_sides_changed_is_a_choice_and_merge_keeps_the_owners(self):
        import install
        lang, iface = self._old_pack(
            words_edit=lambda b: swap(b, "- docs = docs", "- docs = papers"),
            ui_edit=lambda b: swap(b, "- kit hub = Kit hub", "- kit hub = Home hub"),
            base_edit=lambda b: swap(b, "- kit hub = Kit hub", "- kit hub = Old hub"))
        data = self.plan()
        choice = next(a for a in data["actions"] if a["target"].endswith("/builder-interface/en.md"))
        self.assertIn("merge", choice["choices"])
        self.assertEqual(choice["recommend"], "merge")
        self.choose_all(data, "merge")
        self.apply()
        self.assertIn("- docs = papers\n", pack_text(lang))
        self.assertIn("- kit hub = Home hub\n", pack_text(iface))
        self.assertFalse(install.pack_has_interface(pack_text(lang)))


if __name__ == "__main__":
    unittest.main()
