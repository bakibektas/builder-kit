# ABOUTME: Tests that the installer's project upgrade and project setup refuse links inside a project.
# ABOUTME: A cloned repository must not get an outside file copied into its records, or have records written elsewhere.

import json
import os
import shutil
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from test_install import Scratch, history_available, install, project_from  # noqa: E402


def can_link(box):
    try:
        (box / "probe-target").write_text("x", encoding="utf-8")
        os.symlink(str(box / "probe-target"), str(box / "probe-link"))
    except (OSError, NotImplementedError):
        return False
    finally:
        for name in ("probe-link", "probe-target"):
            try:
                os.unlink(str(box / name))
            except OSError:
                pass
    return True


SECRET = "aws_secret_access_key = do-not-copy-me\n"


class LinkCase(Scratch):
    def setUp(self):
        super().setUp()
        if not can_link(self.box):
            self.skipTest("this system does not let the tests make symbolic links")
        self.outside = self.box / "outside"
        self.outside.mkdir()
        self.secret = self.outside / "credentials"
        self.secret.write_text(SECRET, encoding="utf-8")

    def reads(self):
        """Record every file the installer reads through its own helper."""
        seen = []
        real = install.read_bytes

        def spy(path):
            seen.append(os.path.normcase(os.path.abspath(str(path))))
            return real(path)
        patch = mock.patch.object(install, "read_bytes", spy)
        patch.start()
        self.addCleanup(patch.stop)
        return seen

    def assert_outside_untouched(self, seen=()):
        self.assertEqual(self.secret.read_text(encoding="utf-8"), SECRET)
        self.assertNotIn(os.path.normcase(str(self.secret)), seen)


@unittest.skipUnless(history_available(), "needs the kit's Git history and tags")
class TestMigrateRefusesLinks(LinkCase):
    def test_an_archive_that_is_a_file_link_is_refused_by_migrate(self):
        root = project_from("v2.3.1", self.box / "shop")
        link = root / "docs" / "journal-archive.md"
        os.symlink(str(self.secret), str(link))
        seen = self.reads()
        code, out = self.run_cmd("migrate", str(root))
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(link), out)
        self.assertNotIn("do-not-copy-me", out)
        self.assertFalse((self.builder / install.PLAN_JSON).exists())
        self.assertTrue(link.is_symlink())
        self.assert_outside_untouched(seen)

    def test_an_archive_linked_after_the_plan_is_refused_by_apply(self):
        root = project_from("v2.3.1", self.box / "shop")
        code, out = self.run_cmd("migrate", str(root))
        self.assertEqual(code, 0, out)
        before = {p.name: p.read_bytes() for p in (root / "docs").iterdir()}
        link = root / "docs" / "journal-archive.md"
        os.symlink(str(self.secret), str(link))
        seen = self.reads()
        code, out = self.run_cmd("apply")
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(link), out)
        self.assertTrue(link.is_symlink())
        for name, data in before.items():
            self.assertEqual((root / "docs" / name).read_bytes(), data, name)
        self.assert_outside_untouched(seen)

    def test_a_status_record_that_is_a_file_link_is_refused(self):
        root = project_from("v2.3.1", self.box / "shop")
        real = self.outside / "STATUS.md"
        shutil.move(str(root / "docs" / "STATUS.md"), str(real))
        os.symlink(str(real), str(root / "docs" / "STATUS.md"))
        before = real.read_bytes()
        code, out = self.run_cmd("migrate", str(root))
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(root / "docs" / "STATUS.md"), out)
        self.assertEqual(real.read_bytes(), before)

    def test_a_docs_folder_that_is_a_directory_link_is_refused_by_migrate_and_apply(self):
        root = project_from("v2.3.1", self.box / "shop")
        real = self.outside / "docs"
        shutil.move(str(root / "docs"), str(real))
        before = {p.name: p.read_bytes() for p in real.iterdir()}
        os.symlink(str(real), str(root / "docs"), target_is_directory=True)
        code, out = self.run_cmd("migrate", str(root))
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(root / "docs"), out)
        self.assertFalse((self.builder / install.PLAN_JSON).exists())
        # A plan made while docs was a real folder is refused once docs becomes a link.
        os.unlink(str(root / "docs"))
        shutil.copytree(str(real), str(root / "docs"))
        code, out = self.run_cmd("migrate", str(root))
        self.assertEqual(code, 0, out)
        shutil.rmtree(str(root / "docs"))
        os.symlink(str(real), str(root / "docs"), target_is_directory=True)
        code, out = self.run_cmd("apply")
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(root / "docs"), out)
        self.assertEqual({p.name: p.read_bytes() for p in real.iterdir()}, before)
        self.assert_outside_untouched()

    def test_a_project_folder_that_is_a_link_is_refused(self):
        real = project_from("v2.3.1", self.outside / "shop")
        link = self.box / "shop"
        os.symlink(str(real), str(link), target_is_directory=True)
        before = {p.name: p.read_bytes() for p in (real / "docs").iterdir()}
        code, out = self.run_cmd("migrate", str(link))
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(link), out)
        self.assertEqual({p.name: p.read_bytes() for p in (real / "docs").iterdir()}, before)

    def test_the_scan_for_projects_does_not_read_a_linked_status_record(self):
        root = self.box / "work" / "shop"
        (root / "docs").mkdir(parents=True)
        os.symlink(str(self.secret), str(root / "docs" / "STATUS.md"))
        seen = self.reads()
        self.assertEqual(install.find_projects(self.box / "work", install.Kit(install.Path(install.__file__).parent)), [])
        self.assert_outside_untouched(seen)


class TestSetupRefusesLinks(LinkCase):
    def test_a_template_target_that_is_a_file_link_is_refused(self):
        proj = self.box / "Meals"
        (proj / "docs").mkdir(parents=True)
        link = proj / "docs" / "JOURNAL.md"
        os.symlink(str(self.outside / "missing.md"), str(link))
        self.answers(Set_up_a_project=str(proj))
        seen = self.reads()
        code, out = self.run_cmd("plan")
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(link), out)
        self.assertFalse((self.builder / install.PLAN_JSON).exists())
        self.assertFalse((self.outside / "missing.md").exists())
        self.assertTrue(link.is_symlink())
        self.assert_outside_untouched(seen)

    def test_a_docs_folder_that_is_a_directory_link_is_refused(self):
        proj = self.box / "Meals"
        proj.mkdir()
        real = self.outside / "docs"
        real.mkdir()
        os.symlink(str(real), str(proj / "docs"), target_is_directory=True)
        self.answers(Set_up_a_project=str(proj))
        code, out = self.run_cmd("plan")
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(proj / "docs"), out)
        self.assertEqual(list(real.iterdir()), [])

    def test_a_link_made_after_the_plan_is_refused_by_apply(self):
        proj = self.box / "Meals"
        proj.mkdir()
        self.answers(Set_up_a_project=str(proj))
        self.plan()
        real = self.outside / "docs"
        real.mkdir()
        os.symlink(str(real), str(proj / "docs"), target_is_directory=True)
        code, out = self.run_cmd("apply")
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(proj / "docs"), out)
        self.assertEqual(list(real.iterdir()), [])
        self.assertFalse((self.claude / "CLAUDE.md").exists())

    def test_a_project_folder_that_is_a_link_is_refused(self):
        real = self.outside / "Meals"
        real.mkdir()
        link = self.box / "Meals"
        os.symlink(str(real), str(link), target_is_directory=True)
        self.answers(Set_up_a_project=str(link))
        code, out = self.run_cmd("plan")
        self.assertEqual(code, install.EXIT_REFUSED, out)
        self.assertIn(install.fwd(link), out)
        self.assertEqual(list(real.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
