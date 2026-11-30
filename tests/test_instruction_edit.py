# ABOUTME: Checks the edit view of a kit text in Settings > Instructions and the restore of the kit's original.
# ABOUTME: Restore writes every assistant's copy with a backup; the irreversible "make them the same" is gone.

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
KIT_GLOBAL = ROOT / "global"
sys.path.insert(0, str(TRACKER))

import hub_service as hs  # noqa: E402


class TestRestoreKitVersion(unittest.TestCase):
    """Restore to default puts the kit's original back into every enabled assistant's copy, even copies that differ."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-restore-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        (self.home / ".codex").mkdir()
        shutil.copy(KIT_GLOBAL / "CLAUDE.md", self.home / ".claude" / "CLAUDE.md")
        shutil.copy(KIT_GLOBAL / "AGENTS.md", self.home / ".codex" / "AGENTS.md")
        self.kit_skill = (ROOT / "skills" / "checkpoint" / "SKILL.md").read_text(encoding="utf-8")
        self.copies = [self.home / ".claude" / "skills" / "checkpoint" / "SKILL.md", self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md"]
        for path, extra in zip(self.copies, ("Claude's own line.", "Codex's own line.")):
            path.parent.mkdir(parents=True)
            path.write_text(self.kit_skill + "\n" + extra + "\n", encoding="utf-8")
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(KIT_GLOBAL))

    def test_the_copies_differ_and_both_are_customized(self):
        st = hs.state(self.paths)
        items = [next(it for it in h["kit"] if it["file"] == "kit:%s:skill:checkpoint" % h["key"]) for h in st["hosts"]]
        self.assertEqual([it["hosts"] for it in items], [["claude", "codex"], ["claude", "codex"]])
        self.assertTrue(all(it["differs"] for it in items))
        self.assertTrue(all(it["status"] == "changed" for it in items))

    def test_restore_writes_the_kit_text_to_every_copy_and_keeps_a_backup(self):
        change = {"kind": "kit", "file": "kit:claude:skill:checkpoint", "key": "", "reset": True, "confirm": True}
        hs.Writer(self.paths).apply(change, hs.state(self.paths)["hashes"], {})
        self.assertEqual([p.read_text(encoding="utf-8") for p in self.copies], [self.kit_skill, self.kit_skill])
        backups = [p.read_text(encoding="utf-8") for p in (self.home / ".builder" / "backups").rglob("*SKILL.md")]
        self.assertEqual(sorted(b.splitlines()[-1] for b in backups), ["Claude's own line.", "Codex's own line."])
        st = hs.state(self.paths)
        self.assertFalse(any(it["differs"] or it["status"] != "default" for h in st["hosts"] for it in h["kit"] if it["file"].endswith(":skill:checkpoint")))


class TestNoMakeThemTheSame(unittest.TestCase):
    """Making the copies the same overwrote one assistant's copy with no way back, so the page no longer offers it."""

    def test_no_text_or_route_is_left(self):
        js = (TRACKER / "templates" / "scripts" / "settings.js").read_text(encoding="utf-8")
        self.assertNotIn("make them the same", js)
        self.assertNotIn('"copies differ"', js)
        self.assertNotIn("sp-differs", (TRACKER / "templates" / "styles" / "base.css").read_text(encoding="utf-8"))
        for pack in (ROOT / "languages").glob("*.md"):
            text = pack.read_text(encoding="utf-8")
            for key in ("make them the same", "copies differ", "n copies differ"):
                self.assertIsNone(re.search(r"(?m)^- %s = " % key, text), "%s in %s" % (key, pack.name))
        self.assertNotIn("make them the same", hs.UI_PENDING)


if __name__ == "__main__":
    unittest.main()
