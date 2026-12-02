# ABOUTME: Tests that the installer and the tracker never run a program found only in the current folder.
# ABOUTME: Git and PowerShell are looked up on PATH by absolute folder and called by their full path.

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import install  # noqa: E402

ENV_VAR = "NoDefaultCurrentDirectoryInExePath"


def load_trail():
    import importlib.util
    spec = importlib.util.spec_from_file_location("trail_program_lookup", ROOT / "tracker" / "trail.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def plant(folder, name):
    """Put a runnable program called name in folder, the way a cloned project could."""
    path = folder / (name + ".exe" if os.name == "nt" else name)
    path.write_bytes(b"#!/bin/sh\necho planted\n")
    path.chmod(0o755)
    return path


class Box(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-lookup-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.here = self.box / "project"
        self.here.mkdir()
        self.bin = self.box / "bin"
        self.bin.mkdir()
        cwd = os.getcwd()
        os.chdir(str(self.here))
        self.addCleanup(os.chdir, cwd)


class TestStartup(unittest.TestCase):
    def run_import(self, code):
        env = {k: v for k, v in os.environ.items() if k.lower() != ENV_VAR.lower()}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        res = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env, capture_output=True, text=True,
                             timeout=120)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip()

    def test_the_installer_turns_off_the_current_folder_lookup_for_every_program_it_starts(self):
        # The release's own Python has a fixed import path without the working folder, so the kit folder is added.
        code = "import os, sys; sys.path.insert(0, %r); import install; print(os.environ.get(%r))" % (str(ROOT), ENV_VAR)
        self.assertEqual(self.run_import(code), "1")

    def test_the_tracker_turns_off_the_current_folder_lookup_for_every_program_it_starts(self):
        code = "import os, sys; sys.path.insert(0, %r); import trail; print(os.environ.get(%r))" % (str(ROOT / "tracker"), ENV_VAR)
        self.assertEqual(self.run_import(code), "1")


class TestInstallerLookup(Box):
    def test_a_program_only_in_the_current_folder_is_not_found(self):
        plant(self.here, "git")
        for path in (str(self.bin), os.pathsep.join(["", ".", str(self.bin)])):
            with self.subTest(path=path), mock.patch.dict(os.environ, {"PATH": path}):
                self.assertIsNone(install.program_path("git"))

    def test_a_program_on_path_is_found_by_its_absolute_path(self):
        plant(self.here, "git")
        real = plant(self.bin, "git")
        with mock.patch.dict(os.environ, {"PATH": os.pathsep.join([".", str(self.bin)])}):
            found = install.program_path("git")
        self.assertEqual(os.path.normcase(found), os.path.normcase(str(real)))

    def test_git_is_called_by_its_absolute_path(self):
        fake = str(self.bin / ("git.exe" if os.name == "nt" else "git"))
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0 if "--version" in cmd else 128, "", "")
        lines = []
        with mock.patch.object(install, "git_program", return_value=fake), \
                mock.patch.object(install.subprocess, "run", run):
            self.assertTrue(install._git_ok())
            install.commit_first(self.here, [], lines.append)
        self.assertIn("This project is not under Git, so nothing was committed first; the archive copies keep every word.",
                      lines)
        self.assertTrue(any("rev-parse" in c for c in calls), calls)
        self.assertTrue(all(c[0] == fake for c in calls), calls)

    def test_without_git_the_records_are_not_committed_and_nothing_runs(self):
        lines = []
        with mock.patch.object(install, "git_program", return_value=None), \
                mock.patch.object(install.subprocess, "run", side_effect=AssertionError("ran a program")):
            self.assertFalse(install._git_ok())
            install.commit_first(self.here, [self.here / "x"], lines.append)
        self.assertEqual(lines, ["Git is not installed, so the records were not committed first; the archive copies keep every word."])


class TestTrackerLookup(Box):
    def test_powershell_only_in_the_current_folder_is_not_used(self):
        trail = load_trail()
        plant(self.here, "powershell")
        plant(self.here, "pwsh")
        with mock.patch.dict(os.environ, {"PATH": os.pathsep.join(["", ".", str(self.bin)])}), \
                mock.patch.object(trail.subprocess, "run", side_effect=AssertionError("ran a program")):
            with self.assertRaises(ValueError):
                trail._powershell("Write-Output 1", {})

    def test_powershell_on_path_is_called_by_its_absolute_path(self):
        trail = load_trail()
        real = plant(self.bin, "powershell")
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, "ok", "")
        with mock.patch.dict(os.environ, {"PATH": str(self.bin)}), mock.patch.object(trail.subprocess, "run", run):
            trail._powershell("Write-Output 1", {})
        self.assertEqual(os.path.normcase(calls[0][0]), os.path.normcase(str(real)))


if __name__ == "__main__":
    unittest.main()
