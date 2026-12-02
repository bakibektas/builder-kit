# ABOUTME: Tests that turning an assistant on leaves every file as it was when putting texts back or planning fails.
# ABOUTME: Also tests that Off or a location change without an answers file keeps the current setup's answers.

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from test_hosts import HostHome, program  # noqa: E402
from test_install import install  # noqa: E402


class TestEnableRollsBack(HostHome):
    def setUp(self):
        super().setUp()
        self.install(Role_files="yes", Hooks="yes")
        skill = self.claude / "skills" / "checkpoint" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nAlso tidy the desk.\n", encoding="utf-8")
        install.approve_file(self.profile, self.kit, skill, "hub edit")
        install.disable_host(self.profile, self.kit, "claude")
        self.bin = self.box / "bin"
        program(self.bin, "claude.exe" if os.name == "nt" else "claude")
        self.before = self.snapshot()

    def snapshot(self):
        return {p.relative_to(self.home).as_posix(): p.read_bytes() for p in sorted(self.home.rglob("*")) if p.is_file()}

    def assert_unchanged(self):
        after = self.snapshot()
        self.assertEqual(sorted(after), sorted(self.before))
        for rel, data in self.before.items():
            self.assertEqual(after[rel], data, rel)

    def test_a_failure_while_putting_texts_back_leaves_every_file_as_it_was(self):
        real = install.write_atomic
        calls = []

        def flaky(path, data):
            calls.append(path)
            if len(calls) == 3:
                raise OSError("the file is locked")
            return real(path, data)
        with mock.patch.object(install, "write_atomic", flaky):
            with self.assertRaises(install.Refused) as caught:
                install.enable_host(self.profile, self.kit, "claude", search_path=str(self.bin))
        self.assertIn("the file is locked", str(caught.exception))
        self.assertGreaterEqual(len(calls), 3)
        self.assert_unchanged()
        self.assertEqual(self.manifest()["hosts"]["claude"]["state"], "off")

    def test_an_unexpected_failure_while_planning_leaves_every_file_as_it_was(self):
        with mock.patch.object(install.Planner, "run_host", side_effect=RuntimeError("planning broke")):
            with self.assertRaises(RuntimeError):
                install.enable_host(self.profile, self.kit, "claude", search_path=str(self.bin))
        self.assert_unchanged()

    def test_a_refused_plan_leaves_every_file_as_it_was(self):
        with mock.patch.object(install.Planner, "run_host", side_effect=install.Refused("no plan today")):
            with self.assertRaises(install.Refused):
                install.enable_host(self.profile, self.kit, "claude", search_path=str(self.bin))
        self.assert_unchanged()

    def test_after_a_failure_turning_on_again_succeeds(self):
        with mock.patch.object(install.Planner, "run_host", side_effect=RuntimeError("planning broke")):
            with self.assertRaises(RuntimeError):
                install.enable_host(self.profile, self.kit, "claude", search_path=str(self.bin))
        install.enable_host(self.profile, self.kit, "claude", search_path=str(self.bin))
        skill = self.claude / "skills" / "checkpoint" / "SKILL.md"
        self.assertIn("Also tidy the desk.", skill.read_text(encoding="utf-8"))
        self.assertEqual(self.manifest()["hosts"]["claude"]["state"], "on")


class TestAnswersWithoutAFile(HostHome):
    def setUp(self):
        super().setUp()
        self.install(Assistants="Claude Code, Codex", Name="Robin")
        (self.builder / install.ANSWERS_MD).unlink()

    def test_off_then_on_without_an_answers_file_keeps_the_setup(self):
        install.disable_host(self.profile, self.kit, "codex")
        text = (self.builder / install.ANSWERS_MD).read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^- Name: Robin$")
        self.assertRegex(text, r"(?m)^- Assistants: Claude Code$")
        program(self.box / "bin", "codex.exe" if os.name == "nt" else "codex")
        done = install.enable_host(self.profile, self.kit, "codex", search_path=str(self.box / "bin"))
        self.assertEqual(done["asks"], [])
        self.assertEqual(self.manifest()["hosts"]["codex"]["state"], "on")
        self.assertIn("Robin", self.profile.entry("codex").read_text(encoding="utf-8"))

    def test_a_location_without_an_answers_file_keeps_the_setup(self):
        bin_dir = self.box / "bin"
        prog = program(bin_dir, "codex.exe" if os.name == "nt" else "codex")
        install.set_host_location(self.profile, "codex", str(prog))
        text = (self.builder / install.ANSWERS_MD).read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^- Name: Robin$")
        self.assertIn(install.fwd(prog), text)


if __name__ == "__main__":
    unittest.main()
