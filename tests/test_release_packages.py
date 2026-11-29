# ABOUTME: Tests the release package build offline, from small fake Python archives with pinned hashes.
# ABOUTME: Checks package names, layout, file modes, SHA256SUMS.txt and that a wrong hash or unsafe archive is refused.

import contextlib
import hashlib
import importlib.util
import io
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from test_hub_search import write_project

ROOT = Path(__file__).resolve().parents[1]


def load_builder():
    spec = importlib.util.spec_from_file_location("build_packages_under_test", ROOT / "release" / "build_packages.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bp = load_builder()
VERSION = bp.kit_version(ROOT)
TOP = "builder-kit-%s" % VERSION


def add_bytes(tar, name, data, mode=0o644):
    info = tarfile.TarInfo(name)
    info.size, info.mode = len(data), mode
    tar.addfile(info, io.BytesIO(data))


def fake_embeddable(path, pth=True):
    with zipfile.ZipFile(path, "w") as out:
        out.writestr("python.exe", b"MZ fake windows python")
        out.writestr("python314.zip", b"PK fake standard library")
        if pth:
            out.writestr("python314._pth", "python314.zip\n.\n\n# Uncomment to run site.main() automatically\n#import site\n")


def fake_standalone(path, extra=None):
    with tarfile.open(path, "w:gz") as out:
        for folder in ("python", "python/bin", "python/lib"):
            info = tarfile.TarInfo(folder)
            info.type, info.mode = tarfile.DIRTYPE, 0o755
            out.addfile(info)
        add_bytes(out, "python/bin/python3.14", b"\xcf\xfa\xed\xfe fake mac python", 0o755)
        link = tarfile.TarInfo("python/bin/python3")
        link.type, link.linkname, link.mode = tarfile.SYMTYPE, "python3.14", 0o777
        out.addfile(link)
        add_bytes(out, "python/lib/os.py", b"# fake\n")
        if extra:
            extra(out)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class TestReleasePackages(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-release-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.cache = self.sandbox / "cache"
        self.out = self.sandbox / "out"
        self.cache.mkdir()
        fake_embeddable(self.cache / "embed.zip")
        fake_standalone(self.cache / "arm.tar.gz")
        fake_standalone(self.cache / "intel.tar.gz")
        self.builds = {
            "windows-x64": self.pin("embed.zip", "zip"),
            "macos-arm64": self.pin("arm.tar.gz", "tar.gz"),
            "macos-x64": self.pin("intel.tar.gz", "tar.gz"),
        }

    def pin(self, name, fmt):
        # The address is never fetched: offline builds read the cache by file name.
        return {"python": "3.14.10", "url": "https://example.invalid/%s" % name, "sha256": sha256(self.cache / name), "format": fmt}

    def build(self, **kwargs):
        return bp.build_packages(self.out, self.cache, offline=True, builds=self.builds, **kwargs)

    def test_packages_are_named_per_system_and_listed_in_sha256sums(self):
        sums = self.build()
        names = ["%s-windows-x64.zip" % TOP, "%s-macos-arm64.tar.gz" % TOP, "%s-macos-x64.tar.gz" % TOP]
        self.assertEqual([name for name, _ in sums], names)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), sorted(names + ["SHA256SUMS.txt"]))
        lines = (self.out / "SHA256SUMS.txt").read_bytes().decode("utf-8").splitlines()
        self.assertEqual(lines, ["%s  %s" % (sha256(self.out / name), name) for name in names])

    def test_windows_package_holds_the_kit_and_the_embeddable_python(self):
        self.build()
        with zipfile.ZipFile(self.out / ("%s-windows-x64.zip" % TOP)) as package:
            names = set(package.namelist())
            self.assertTrue(all(name.startswith(TOP + "/") for name in names))
            for kit_file in ("README.md", "INSTALL.md", "PROTOCOL.md", "tracker/trail.py", "tracker/hub_service.py",
                             "tracker/templates/hub.html", "global/CLAUDE.md", "skills/checkpoint/SKILL.md"):
                self.assertIn("%s/%s" % (TOP, kit_file), names)
            for absent in ("tests/", "release/", ".tmp/", ".git/", ".github/"):
                self.assertFalse(any(name.startswith("%s/%s" % (TOP, absent)) for name in names), absent)
            self.assertFalse(any(name.endswith("/.gitignore") for name in names))
            self.assertEqual(package.read("%s/python/python.exe" % TOP), b"MZ fake windows python")
            # The ._pth file stays as shipped: it keeps PYTHONPATH and PYTHONHOME from reaching this Python.
            self.assertIn("%s/python/python314._pth" % TOP, names)
            source = package.read("%s/python/SOURCE.txt" % TOP).decode("utf-8")
            self.assertTrue(source.startswith("Python 3.14.10\n"))
            self.assertIn(self.builds["windows-x64"]["sha256"], source)

    def test_mac_packages_keep_modes_and_links(self):
        self.build()
        for system in ("macos-arm64", "macos-x64"):
            with self.subTest(system=system), tarfile.open(self.out / ("%s-%s.tar.gz" % (TOP, system))) as package:
                members = {m.name: m for m in package.getmembers()}
                self.assertTrue(all(name.startswith(TOP + "/") for name in members))
                self.assertIn("%s/tracker/trail.py" % TOP, members)
                self.assertFalse(any(name.startswith("%s/tests/" % TOP) for name in members))
                binary = members["%s/python/bin/python3.14" % TOP]
                self.assertTrue(binary.mode & stat.S_IXUSR)
                link = members["%s/python/bin/python3" % TOP]
                self.assertTrue(link.issym())
                self.assertEqual(link.linkname, "python3.14")
                self.assertEqual(members["%s/README.md" % TOP].mode, 0o644)
                self.assertIn("%s/python/SOURCE.txt" % TOP, members)

    def test_two_builds_of_the_same_files_are_identical(self):
        first = self.build()
        shutil.rmtree(self.out)
        self.assertEqual(self.build(), first)

    def test_a_wrong_hash_is_refused_and_no_sums_are_written(self):
        self.builds["macos-x64"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(bp.BuildError, "SHA-256 mismatch"):
            self.build()
        self.assertFalse((self.out / "SHA256SUMS.txt").exists())

    def test_a_missing_archive_is_refused_offline(self):
        (self.cache / "arm.tar.gz").unlink()
        with self.assertRaisesRegex(bp.BuildError, "missing from the cache"):
            self.build()

    def test_a_release_of_another_version_is_refused(self):
        with self.assertRaisesRegex(bp.BuildError, "the kit says version"):
            self.build(expect_version="0.0.1")
        self.build(expect_version=VERSION)

    def test_an_embeddable_without_its_pth_file_is_refused(self):
        fake_embeddable(self.cache / "embed.zip", pth=False)
        self.builds["windows-x64"] = self.pin("embed.zip", "zip")
        with self.assertRaisesRegex(bp.BuildError, "_pth"):
            self.build()

    def test_an_archive_with_a_link_out_of_python_is_refused(self):
        def escape(out):
            link = tarfile.TarInfo("python/lib/evil")
            link.type, link.linkname = tarfile.SYMTYPE, "../../../etc/passwd"
            out.addfile(link)
        fake_standalone(self.cache / "arm.tar.gz", extra=escape)
        self.builds["macos-arm64"] = self.pin("arm.tar.gz", "tar.gz")
        with self.assertRaisesRegex(bp.BuildError, "link leaving python/"):
            self.build()

    def copy_kit(self, target, leave_out=()):
        for rel in bp.kit_files(ROOT):
            if rel not in leave_out:
                (target / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / rel, target / rel)

    @unittest.skipUnless(shutil.which("git"), "needs git")
    def test_a_kit_copy_ignored_by_an_outer_repository_is_walked(self):
        outer = self.sandbox / "outer"
        kit = outer / "scratch" / "kit"
        kit.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(outer)], check=True)
        (outer / ".gitignore").write_text("scratch/\n", encoding="utf-8")
        self.copy_kit(kit)
        (kit / "tests").mkdir()
        (kit / "tests" / "test_x.py").write_text("", encoding="utf-8")
        files = bp.kit_files(kit)
        self.assertIn("tracker/trail.py", files)
        self.assertFalse(any(rel.startswith("tests/") for rel in files))

    def test_each_package_carries_the_installer_at_its_top(self):
        kit = self.sandbox / "kit"
        self.copy_kit(kit)
        shutil.copy2(ROOT / "install.py", kit / "install.py")
        bp.build_packages(self.out, self.cache, offline=True, builds=self.builds, source=kit)
        with zipfile.ZipFile(self.out / ("%s-windows-x64.zip" % TOP)) as z:
            self.assertEqual(z.read("%s/install.py" % TOP), (ROOT / "install.py").read_bytes())
            self.assertNotIn("%s/release/earlier_releases.py" % TOP, z.namelist())
        with tarfile.open(self.out / ("%s-macos-arm64.tar.gz" % TOP)) as t:
            self.assertIn("%s/install.py" % TOP, t.getnames())

    def test_a_kit_without_its_tracker_is_refused(self):
        kit = self.sandbox / "kit"
        self.copy_kit(kit, leave_out={"tracker/hub_service.py"})
        with self.assertRaisesRegex(bp.BuildError, "tracker/hub_service.py"):
            bp.build_packages(self.out, self.cache, offline=True, builds=self.builds, source=kit)

    def test_the_command_line_reports_a_refusal(self):
        args = ["--out", str(self.out), "--cache", str(self.sandbox / "empty"), "--offline"]
        (self.sandbox / "empty").mkdir()
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            self.assertEqual(bp.main(args), 1)
        self.assertIn("build refused: missing from the cache", errors.getvalue())


class TestIsolatedPython(unittest.TestCase):
    """The Windows package's Python runs isolated, as `python -I` does everywhere.

    Isolated mode leaves the script's own folder off the import path and
    ignores PYTHON* variables, so the tracker must work that way.
    """

    def test_tracker_renders_under_isolated_mode(self):
        with tempfile.TemporaryDirectory(prefix="builder-isolated-") as temporary:
            sandbox = Path(temporary).resolve()
            profile = sandbox / "profile"
            (profile / ".builder").mkdir(parents=True)
            installed = profile / ".codex" / "builder-kit" / ("tracker-%s" % VERSION)
            shutil.copytree(ROOT / "tracker", installed, ignore=shutil.ignore_patterns("__pycache__"))
            shutil.copytree(ROOT / "languages", installed / "languages")
            project = sandbox / "kiln"
            write_project(project, {})
            env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "BUILDER_", "TRAIL_", "XDG_"))}
            env.update(HOME=str(profile), USERPROFILE=str(profile), CODEX_HOME=str(profile / ".codex"),
                       CLAUDE_CONFIG_DIR=str(profile / ".claude"))
            script = str(installed / "trail.py")
            for args in (["version"], ["--host", "codex", "render", str(project)]):
                result = subprocess.run([sys.executable, "-I", script, *args], cwd=sandbox, env=env,
                                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((profile / ".builder" / "kit-hub.html").is_file())


if __name__ == "__main__":
    unittest.main()
