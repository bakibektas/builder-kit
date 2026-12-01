# ABOUTME: Tests that an update offers a merge for role files and project templates recorded without a base,
# ABOUTME: using the earlier kit text from the installer's record of earlier releases as the common ancestor.
"""An earlier kit is rebuilt as a copy of this one with older texts, installed into a scratch home, its records made
to look like those of a release that kept no base, edited by the user, then updated with this kit."""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import install  # noqa: E402

TODAY = "2026-11-29"
TEMPLATE = "project-template/artifacts/README.md"
ROLE = "roles/claude/builder-helper.md"
OLD_TEMPLATE_PARA = "Large source material a deliverable refers to goes in a subfolder beside it."
OLD_ROLE_PARA = "You are a helper. The orchestrator started you for one task, and its brief is your whole job."
USER_LINE = "Write every deliverable in plain English."


def paras(text):
    return text.replace("\r\n", "\n").split("\n\n")


def older(text, index, para):
    """Return text with its paragraph at index replaced, as an earlier kit release had it."""
    ps = paras(text)
    ps[index] = para
    return "\n\n".join(ps)


class OlderInstall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="builder-older-kit-")
        cls.addClassCleanup(tmp.cleanup)
        cls.old_kit = Path(tmp.name).resolve() / "builder-kit"
        skip = shutil.ignore_patterns(".git", ".tmp", "__pycache__", "tests", ".github", "release", "editions", "*.pyc")
        shutil.copytree(str(ROOT), str(cls.old_kit), ignore=skip)
        cls.old_texts = {}
        for rel, index, para in ((TEMPLATE, -1, OLD_TEMPLATE_PARA), (ROLE, 1, OLD_ROLE_PARA)):
            p = cls.old_kit / rel
            text = older(p.read_text(encoding="utf-8"), index, para)
            p.write_bytes(text.encode("utf-8"))
            cls.old_texts[rel] = text

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-older-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        self.home.mkdir()
        self.builder = self.home / ".builder"
        os.environ["BUILDER_KIT_TODAY"] = TODAY
        self.addCleanup(os.environ.pop, "BUILDER_KIT_TODAY", None)
        self.install_old()
        self.template = self.home / ".claude" / "builder-template" / "artifacts" / "README.md"
        self.role = self.home / ".claude" / "agents" / "builder-helper.md"
        # The user changes a paragraph the kit did not change since.
        for path, index in ((self.template, 1), (self.role, -1)):
            ps = paras(path.read_text(encoding="utf-8"))
            end = "\n" if ps[index].endswith("\n") else ""
            ps[index] = ps[index].rstrip("\n") + "\n" + USER_LINE + end
            path.write_bytes("\n\n".join(ps).encode("utf-8"))

    def run_cmd(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = install.main(["--home", str(self.home)] + list(argv))
        self.assertEqual(code, 0, buf.getvalue())
        return buf.getvalue()

    def install_old(self):
        def old(*argv):
            res = subprocess.run([sys.executable, "-B", str(self.old_kit / "install.py"), "--home", str(self.home)] + list(argv),
                                 capture_output=True, text=True, env=dict(os.environ, BUILDER_KIT_TODAY=TODAY))
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        old("answers")
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        for label, value in (("Assistants", "Claude Code"), ("Name", "Robin"), ("Kit hub", "off"), ("Role files", "yes")):
            text = re.sub(r"(?m)^- %s:.*$" % re.escape(label), "- %s: %s" % (label, value), text)
        path.write_text(text, encoding="utf-8")
        old("plan")
        old("apply")
        # A release before the kit kept the text it offered records only what it wrote.
        m = json.loads((self.builder / install.MANIFEST).read_text(encoding="utf-8"))
        for rec in m["files"].values():
            if isinstance(rec, dict):
                rec.pop("base", None)
        install.save_manifest(self.builder, m)

    def plan(self):
        self.run_cmd("plan")
        data = json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))
        return {a["target"]: a for a in data["actions"]}

    def test_a_match_in_the_earlier_texts_offers_a_merge_and_merging_keeps_both_changes(self):
        with mock.patch.object(install, "earlier_texts", lambda rel: [self.old_texts[rel]] if rel in self.old_texts else []):
            acts = self.plan()
            for path in (self.template, self.role):
                with self.subTest(path=path.name):
                    act = acts[install.fwd(path)]
                    self.assertEqual(act["choices"], ["merge", "kit", "mine"])
                    self.assertEqual(act["recommend"], "merge")
                    self.run_cmd("choose", act["id"], "merge")
            self.run_cmd("apply")
        for path, rel, old_para in ((self.template, TEMPLATE, OLD_TEMPLATE_PARA), (self.role, ROLE, OLD_ROLE_PARA)):
            text = path.read_text(encoding="utf-8")
            self.assertIn(USER_LINE, text)
            self.assertNotIn(old_para, text)
            kit_para = paras((ROOT / rel).read_text(encoding="utf-8"))[-1 if rel == TEMPLATE else 1]
            self.assertIn(kit_para, text)

    def test_without_a_match_the_choice_stays_mine_or_kit(self):
        with mock.patch.object(install, "earlier_texts", lambda rel: []):
            acts = self.plan()
        for path in (self.template, self.role):
            with self.subTest(path=path.name):
                self.assertEqual(acts[install.fwd(path)]["choices"], ["mine", "kit"])


class TestEarlierTexts(unittest.TestCase):
    def test_the_record_holds_the_earlier_texts_of_role_files_and_project_templates(self):
        for rel in ("roles/claude/builder-helper.md", "project-template/docs/STATUS.md"):
            with self.subTest(rel=rel):
                texts = install.earlier_texts(rel)
                self.assertTrue(texts)
                self.assertTrue(all(isinstance(t, str) for t in texts))
        self.assertEqual(install.earlier_texts("install.py"), [])
        self.assertEqual(install.earlier_texts("no/such/file.md"), [])


if __name__ == "__main__":
    unittest.main()
