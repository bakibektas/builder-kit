# ABOUTME: Checks the hub with project folders the system will not let it read, as macOS does with Documents until the
# ABOUTME: person allows the Kit hub: such a project is listed with a note, tried again, and the macOS shortcut asks properly.

import builtins
import errno
import io
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from unittest import mock

from test_first_install import Client, project
from test_language_tracker import load_tracker

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
sys.path.insert(0, str(TRACKER))
sys.dont_write_bytecode = True
import hub_service as hs  # noqa: E402

NOTE = "may not read this folder yet"
OLD = "may be out of date"
PURPOSES = ("NSDocumentsFolderUsageDescription", "NSDesktopFolderUsageDescription", "NSDownloadsFolderUsageDescription",
            "NSRemovableVolumesUsageDescription", "NSNetworkVolumesUsageDescription")


def _inside(path, root):
    try:
        p = os.path.normcase(os.path.abspath(os.fspath(path)))
    except TypeError:
        return False
    return p == root or p.startswith(root + os.sep)


@contextmanager
def refusing(folder, folder_stat=False):
    """Make the system refuse this program the folder and everything in it, as macOS privacy protection does: listing,
    opening and, unless folder_stat is set, looking up the folder itself fail with "Operation not permitted"."""
    root = os.path.normcase(os.path.abspath(str(folder)))
    real_stat, real_listdir, real_scandir, real_open = os.stat, os.listdir, os.scandir, builtins.open

    def refuse(path):
        raise PermissionError(errno.EPERM, "Operation not permitted", os.fspath(path))

    def stat(path, *a, **k):
        if _inside(path, root) and not (folder_stat and os.path.normcase(os.path.abspath(os.fspath(path))) == root):
            refuse(path)
        return real_stat(path, *a, **k)

    def listdir(path=".", *a, **k):
        if _inside(path, root):
            refuse(path)
        return real_listdir(path, *a, **k)

    def scandir(path=".", *a, **k):
        if _inside(path, root):
            refuse(path)
        return real_scandir(path, *a, **k)

    def opener(file, *a, **k):
        if not isinstance(file, int) and _inside(file, root):
            refuse(file)
        return real_open(file, *a, **k)
    with mock.patch("os.stat", stat), mock.patch("os.listdir", listdir), mock.patch("os.scandir", scandir), \
            mock.patch("builtins.open", opener):
        yield


class HubSandbox(unittest.TestCase):
    """The tracker in process, with its home folder, assistant folders and projects in a scratch folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-folder-access-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.home = self.box / "home"
        (self.home / ".builder" / "projects").mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if k not in (
            "BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "TRAIL_STATS", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR",
            "XDG_DATA_HOME", "APPDATA", "BUILDER_PROJECTS_LIST")}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), CODEX_HOME=str(self.home / ".codex"),
                   CLAUDE_CONFIG_DIR=str(self.home / ".claude"), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.trail = load_tracker()
        self.trail.HOME = str(self.home)
        self.trail.configure_host("codex")
        self.trail.ProjectRecords._cache.clear()
        self.list = self.home / ".builder" / "projects" / "projects.md"
        self.glaze = project(self.box / "work" / "glaze")
        self.kiln = project(self.box / "work" / "kiln")

    def write_list(self, *folders):
        self.list.write_text("# Builder projects\n" + "".join(
            "\n## %s-2026-11-30\n- Folder: %s\n" % (Path(f).name, Path(f).as_posix()) for f in folders), encoding="utf-8")

    def hub(self):
        """The hub page without its scripts, whose data carries every interface string whether shown or not."""
        text = (self.home / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        return re.sub(r"<script\b.*?</script>", "", text, flags=re.S)

    def views(self):
        return dict(re.findall(r'<template data-project="([^"]+)"[^>]*>(.*?)</template>', self.hub(), re.S))

    def rows(self):
        return re.findall(r'<tr data-key="[^"]*" data-active="\d" data-v-project="([^"]*)"', self.hub())


class TestRefusedFolders(HubSandbox):
    def test_a_listed_project_the_system_refuses_is_listed_with_a_note_not_dropped(self):
        self.write_list(self.glaze, self.kiln)
        with refusing(self.glaze):
            self.trail.build_hub()
        self.assertEqual(sorted(self.rows()), ["glaze", "kiln"])
        hub = self.hub()
        self.assertIn(NOTE, hub)
        self.assertIn("Privacy &amp; Security", hub)
        self.assertNotIn("No projects yet", hub)
        self.assertIn("kiln-2026-11-30", self.views())
        # The row of a folder that cannot be read is shown even when only active projects are listed.
        row = re.search(r'<tr [^>]*data-v-project="glaze"[^>]*>', hub).group(0)
        self.assertNotIn(" hidden", row)

    def test_a_refused_folder_whose_name_alone_is_known_still_counts_when_its_own_stat_works(self):
        self.write_list(self.glaze)
        with refusing(self.glaze, folder_stat=True):
            self.trail.build_hub()
        self.assertEqual(self.rows(), ["glaze"])
        self.assertIn(NOTE, self.hub())

    def test_a_stored_view_of_a_refused_project_is_kept_and_marked_as_possibly_out_of_date(self):
        self.write_list(self.glaze, self.kiln)
        self.trail.build_hub()
        self.assertIn("Fire the test tiles", self.views()["glaze-2026-11-30"])
        with refusing(self.glaze):
            self.trail.build_hub()
        view = self.views()["glaze-2026-11-30"]
        self.assertIn("Fire the test tiles", view)
        self.assertIn(NOTE, view)
        self.assertIn(OLD, view)
        self.assertNotIn(OLD, self.views()["kiln-2026-11-30"])

    def test_a_folder_that_is_gone_or_not_a_project_is_still_left_out(self):
        plain = self.box / "work" / "plain"
        plain.mkdir()
        self.write_list(self.box / "work" / "gone", plain)
        self.trail.build_hub()
        self.assertEqual(self.rows(), [])
        self.assertNotIn(NOTE, self.hub())

    def test_the_live_check_shows_the_project_once_the_folder_can_be_read(self):
        self.write_list(self.glaze, self.kiln)
        with refusing(self.glaze):
            self.trail.build_hub()
            self.trail.hub_watch()
            self.trail.hub_watch()
        self.assertNotIn("glaze-2026-11-30", self.views())
        for _ in range(self.trail.REFUSED_RETRY_EVERY):
            self.trail.hub_watch()
        self.assertIn("Fire the test tiles", self.views()["glaze-2026-11-30"])
        self.assertNotIn(NOTE, self.hub())

    def test_the_page_coming_back_to_the_front_tries_again_at_once(self):
        self.write_list(self.glaze)
        with refusing(self.glaze):
            self.trail.build_hub()
            self.trail.hub_watch()
        self.trail.hub_watch(front=True)
        self.assertIn("glaze-2026-11-30", self.views())
        self.assertNotIn(NOTE, self.hub())

    def test_the_first_window_waits_a_few_seconds_for_a_refused_folder(self):
        self.write_list(self.glaze, self.kiln)
        slept = []
        # The person clicks Allow while the hub waits: the second look finds the folder readable.
        state = {"refused": True}
        real = self.trail.folder_access

        def access(path):
            return "refused" if state["refused"] and Path(path) == self.glaze else real(path)

        def sleep(s):
            slept.append(s)
            state["refused"] = False
        with mock.patch.object(self.trail, "folder_access", side_effect=access):
            left = self.trail.wait_for_refused(sleep=sleep)
        self.assertEqual(left, [])
        self.assertEqual(len(slept), 1)

    def test_the_wait_ends_after_a_few_seconds_when_nobody_allows_it(self):
        self.write_list(self.glaze)
        clock = [0.0]

        def sleep(s):
            clock[0] += s
        with refusing(self.glaze):
            left = self.trail.wait_for_refused(sleep=sleep, clock=lambda: clock[0])
        self.assertEqual([Path(f) for f in left], [self.glaze])
        self.assertLessEqual(clock[0], self.trail.REFUSED_WAIT_S + 1)
        self.assertGreater(clock[0], 0)

    def test_nothing_is_waited_for_when_every_folder_can_be_read(self):
        self.write_list(self.glaze)
        self.assertEqual(self.trail.wait_for_refused(sleep=lambda s: self.fail("waited")), [])


class TestWhyAProjectIsNotShown(HubSandbox):
    def errors(self):
        path = Path(self.trail.STATE) / "errors.log"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def test_a_project_with_older_records_is_listed_with_a_note_not_dropped(self):
        older = self.box / "work" / "older"
        (older / "docs").mkdir(parents=True)
        (older / "docs" / "STATUS.md").write_text("# Status\n\n## Now\n\n**Focus:** Sort the shelf.\n", encoding="utf-8")
        self.write_list(older)
        self.trail.build_hub()
        self.assertEqual(self.rows(), ["older"])
        self.assertIn("older form", self.hub())
        self.assertNotIn(NOTE, self.hub())

    def test_each_reason_is_named_in_the_error_log_once(self):
        older = self.box / "work" / "older"
        (older / "docs").mkdir(parents=True)
        (older / "docs" / "STATUS.md").write_text("# Status\n", encoding="utf-8")
        plain = self.box / "work" / "plain"
        plain.mkdir()
        self.write_list(self.glaze, self.box / "work" / "gone", plain, older)
        with refusing(self.glaze):
            self.trail.build_hub()
            self.trail.build_hub()
        log = self.errors()
        for folder, why in ((self.glaze, "does not let the hub read"), (self.box / "work" / "gone", "not there"),
                            (plain, "no kit records"), (older, "older form")):
            with self.subTest(folder=folder.name):
                lines = [l for l in log.splitlines() if folder.as_posix() + " is not shown" in l]
                self.assertEqual(len(lines), 1, log)
                self.assertIn(why, lines[0])

    def test_a_session_start_stores_the_view_the_hub_itself_cannot_read(self):
        self.write_list(self.glaze)
        self.trail.hook_reply("codex", "SessionStart", {"cwd": str(self.glaze), "session_id": "start"}, False, {})
        self.assertTrue(list((self.home / ".builder" / "kit-hub").glob("project-glaze-2026-11-30-*.json")))
        with refusing(self.glaze):
            self.trail.build_hub()
        view = self.views()["glaze-2026-11-30"]
        self.assertIn("Fire the test tiles", view)
        self.assertIn(OLD, view)

    def test_the_hooks_store_the_view_again_only_when_the_records_changed(self):
        self.write_list(self.glaze)
        start = {"cwd": str(self.glaze), "session_id": "again"}
        self.assertTrue(self.trail.store_view(str(self.glaze)))
        renders = []
        real = self.trail.build_html
        with mock.patch.object(self.trail, "build_html", side_effect=lambda *a, **k: renders.append(a) or real(*a, **k)):
            self.trail.hook_reply("codex", "SessionStart", start, False, {})
            self.assertEqual(renders, [])
            status = self.glaze / "docs" / "STATUS.md"
            before = os.stat(status)
            status.write_text(status.read_text(encoding="utf-8").replace("Fire the test tiles", "Glaze the second shelf"),
                              encoding="utf-8")
            os.utime(status, ns=(before.st_atime_ns, before.st_mtime_ns + 10 ** 9))
            self.trail.hook_reply("codex", "Stop", start, False, {})
            self.assertEqual(len(renders), 1)
        with refusing(self.glaze):
            self.trail.build_hub()
        self.assertIn("Glaze the second shelf", self.views()["glaze-2026-11-30"])


class TestEmptyState(HubSandbox):
    def test_the_empty_hub_explains_in_plain_words_and_names_no_command(self):
        self.write_list()
        self.trail.build_hub()
        empty = re.search(r'<section class="projects".*?</section>', self.hub(), re.S).group(0)
        self.assertIn("No projects yet", empty)
        self.assertIn("Ask your assistant", empty)
        self.assertNotIn("<code", empty)
        self.assertNotIn("trail.py", empty)

    def test_no_pack_puts_a_command_in_the_empty_state(self):
        for path in sorted((ROOT / "languages" / "interface").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            line = re.search(r"(?m)^- no projects yet = (.*)$", text).group(1)
            with self.subTest(pack=path.stem):
                self.assertNotIn("{command}", line)
                self.assertNotIn("trail.py", line)


class TestFrontSignal(unittest.TestCase):
    """The page tells the service when it comes back to the front, so the watch tries refused folders at once."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-folder-access-front-")
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve() / "home"
        (home / ".builder" / "projects").mkdir(parents=True)
        (home / ".claude").mkdir()
        shutil.copy(ROOT / "global" / "CLAUDE.md", home / ".claude" / "CLAUDE.md")
        (home / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
        (home / ".builder" / "projects" / "projects.md").write_text("# Builder projects\n", encoding="utf-8")
        self.page = home / ".builder" / "kit-hub.html"
        self.page.write_text("<!doctype html><html><body>hub</body></html>", encoding="utf-8")
        paths = hs.Paths(str(home), {"HOME": str(home), "USERPROFILE": str(home)}, str(ROOT / "global"))
        self.calls = []
        self.svc = hs.HubService(paths, lambda: self.page.read_text(encoding="utf-8"), idle=60, watch=self.watch)
        self.client = Client(self.svc.port)
        nonce = self.svc.nonce
        self.svc.write_launcher()
        thread = self.svc.start_thread()
        self.addCleanup(lambda: (self.svc.stop(), thread.join(5)))
        self.client.connect(nonce)

    def watch(self, front=False):
        self.calls.append(front)
        return [str(self.page)]

    def test_the_front_flag_reaches_the_watch(self):
        self.assertEqual(self.client.get("/api/changes")[0], 200)
        self.assertEqual(self.client.get("/api/changes?front=1")[0], 200)
        self.assertEqual(self.calls, [False, True])

    def test_the_page_sends_the_flag_when_it_becomes_visible(self):
        js = (TRACKER / "templates" / "scripts" / "service.js").read_text(encoding="utf-8")
        handler = re.search(r'addEventListener\("visibilitychange",function\(\)\{(.*?)\}\);', js).group(1)
        self.assertIn("check(true)", handler)
        self.assertIn("front=1", js)


class TestMacShortcutAsks(unittest.TestCase):
    """The macOS shortcut says why it reads protected folders, shows as Kit hub and is signed again after the change."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-folder-access-mac-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.home = self.box / "home"
        (self.home / ".builder").mkdir(parents=True)
        self.trail = load_tracker()
        self.trail.HOME = str(self.home)
        self.trail.HOST = "codex"
        self.app = self.box / "Applications" / "Kit hub.app"

    def fake_run(self, fail=None):
        """Stand in for osacompile (writing the plist it writes), sips, iconutil and codesign; fail names a tool that
        refuses."""
        self.ran = []

        def info():
            try:
                return plistlib.loads((self.app / "Contents" / "Info.plist").read_bytes())
            except (OSError, ValueError):
                return None

        def run(cmd, **_kw):
            tool = os.path.basename(cmd[0])
            self.ran.append((tool, list(cmd), info() if tool == "codesign" else None))
            if tool == fail:
                return subprocess.CompletedProcess(cmd, 1, "", "refused")
            if tool == "osacompile":
                res = Path(cmd[cmd.index("-o") + 1]) / "Contents" / "Resources"
                res.mkdir(parents=True)
                (res.parent / "MacOS").mkdir()
                (res.parent / "MacOS" / "applet").write_bytes(b"applet")
                (res.parent / "Info.plist").write_bytes(plistlib.dumps({
                    "CFBundleExecutable": "applet", "CFBundleName": "applet", "CFBundleIconFile": "applet",
                    "CFBundlePackageType": "APPL", "CFBundleIdentifier": "com.apple.ScriptEditor.id.applet"}))
                (res / "applet.icns").write_bytes(b"default scroll")
            elif tool == "sips":
                Path(cmd[cmd.index("--out") + 1]).write_bytes(b"png")
            elif tool == "iconutil":
                Path(cmd[cmd.index("-o") + 1]).write_bytes(b"kit icns")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return run

    def make(self, fail=None):
        out = io.StringIO()
        with mock.patch.object(self.trail.subprocess, "run", side_effect=self.fake_run(fail)), redirect_stdout(out):
            self.trail._write_shortcut(str(self.app), "mac")
        return out.getvalue()

    def test_the_bundle_says_why_it_reads_each_protected_place_and_shows_as_kit_hub(self):
        self.make()
        info = plistlib.loads((self.app / "Contents" / "Info.plist").read_bytes())
        for key in PURPOSES:
            with self.subTest(key=key):
                self.assertIn("Kit hub", info[key])
                self.assertIn("project folders", info[key])
                self.assertNotIn(chr(0x2014), info[key])
        self.assertEqual(info["CFBundleName"], "Kit hub")
        self.assertEqual(info["CFBundleDisplayName"], "Kit hub")
        self.assertEqual(info["CFBundleIdentifier"], self.trail.MAC_BUNDLE_ID)
        self.assertEqual(info["CFBundleExecutable"], "applet")
        self.assertTrue((self.app / "Contents" / "MacOS" / "applet").is_file())

    def test_the_bundle_is_signed_again_ad_hoc_after_every_change(self):
        self.make()
        tools = [t for t, _c, _p in self.ran]
        self.assertEqual(tools[-1], "codesign")
        _t, cmd, plist = self.ran[-1]
        self.assertEqual(cmd[1:], ["--force", "--sign", "-", str(self.app)])
        self.assertIn("NSDocumentsFolderUsageDescription", plist)
        self.assertGreater(tools.index("codesign"), max(i for i, t in enumerate(tools) if t in ("osacompile", "iconutil")))

    def test_a_refused_signature_keeps_the_bundle_and_says_nothing(self):
        out = self.make(fail="codesign")
        self.assertEqual(out, "")
        self.assertTrue(self.trail._shortcut_made(str(self.app), "mac"))
        self.assertIn("NSDocumentsFolderUsageDescription", plistlib.loads((self.app / "Contents" / "Info.plist").read_bytes()))

    def test_an_unreadable_plist_leaves_the_bundle_working_and_quiet(self):
        def run(cmd, **kw):
            res = inner(cmd, **kw)
            if os.path.basename(cmd[0]) == "osacompile":
                (self.app / "Contents" / "Info.plist").write_text("plist", encoding="utf-8")
            return res
        inner = self.fake_run()
        out = io.StringIO()
        with mock.patch.object(self.trail.subprocess, "run", side_effect=run), redirect_stdout(out):
            self.trail._write_shortcut(str(self.app), "mac")
        self.assertEqual(out.getvalue(), "")
        self.assertEqual((self.app / "Contents" / "Info.plist").read_text(encoding="utf-8"), "plist")


if __name__ == "__main__":
    unittest.main()
