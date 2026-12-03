# ABOUTME: Tests the hub's backups, its answers for the next update, its file previews, its concurrency and the shortcut icon.
# ABOUTME: Every test works in a temporary home folder; nothing reads or writes the real user profile.

import io
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from test_hosts import HostHome
from test_language_tracker import load_tracker

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
KIT_GLOBAL = ROOT / "global"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402

OWN_SKILL = "---\nname: {name}\ndescription: The owner's {name}.\n---\n\n{name} owner text\n"


class Home(unittest.TestCase):
    """A temporary home with Claude Code and Codex set up from the kit's own global files."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-hub-audit2-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        (self.home / ".codex").mkdir()
        shutil.copy(KIT_GLOBAL / "CLAUDE.md", self.home / ".claude" / "CLAUDE.md")
        shutil.copy(KIT_GLOBAL / "AGENTS.md", self.home / ".codex" / "AGENTS.md")
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(KIT_GLOBAL))
        # One writer is one hub session: every change below shares its backup folder.
        self.writer = hs.Writer(self.paths)

    def apply(self, change, info=None):
        return self.writer.apply(change, hs.state(self.paths)["hashes"], info)

    def backups(self):
        """Return the text of every backup file of this session."""
        folder = self.home / ".builder" / "backups"
        return sorted(p.read_text(encoding="utf-8") for p in folder.rglob("*") if p.is_file()) if folder.is_dir() else []


class TestOwnSkillBackups(Home):
    def own(self, name):
        for base in (self.home / ".claude" / "skills", self.home / ".agents" / "skills"):
            (base / name).mkdir(parents=True, exist_ok=True)
            (base / name / "SKILL.md").write_text(OWN_SKILL.format(name=name), encoding="utf-8")

    def test_two_deletes_in_one_session_keep_both_skills(self):
        self.own("alpha")
        self.own("beta")
        self.apply({"kind": "own-skill", "name": "alpha", "delete": True})
        self.apply({"kind": "own-skill", "name": "beta", "delete": True})
        kept = self.backups()
        self.assertEqual(sum("alpha owner text" in t for t in kept), 2, kept)
        self.assertEqual(sum("beta owner text" in t for t in kept), 2, kept)

    def test_an_edit_then_a_delete_of_another_skill_keep_both_originals(self):
        self.own("alpha")
        self.own("beta")
        self.apply({"kind": "own-skill", "name": "alpha", "when": "When asked.", "steps": "1. New steps."})
        self.apply({"kind": "own-skill", "name": "beta", "delete": True})
        kept = self.backups()
        self.assertEqual(sum("alpha owner text" in t for t in kept), 2, kept)
        self.assertEqual(sum("beta owner text" in t for t in kept), 2, kept)

    def test_a_new_skill_saved_over_an_existing_name_keeps_the_original(self):
        self.own("gamma")
        self.own("delta")
        self.apply({"kind": "own-skill", "name": "delta", "delete": True})
        self.apply({"kind": "own-skill", "name": "gamma", "when": "When asked.", "steps": "1. Replaced."})
        kept = self.backups()
        self.assertEqual(sum("gamma owner text" in t for t in kept), 2, kept)
        self.assertEqual(sum("delta owner text" in t for t in kept), 2, kept)

    def test_a_backup_file_already_in_the_session_folder_is_never_overwritten(self):
        self.own("alpha")
        self.own("beta")
        self.apply({"kind": "own-skill", "name": "alpha", "delete": True})
        # A second writer started in the same second shares the folder name.
        other = hs.Writer(self.paths)
        other.stamp = self.writer.stamp
        self.own("alpha")
        (self.home / ".claude" / "skills" / "alpha" / "SKILL.md").write_text("second alpha\n", encoding="utf-8")
        other.apply({"kind": "own-skill", "name": "alpha", "delete": True}, hs.state(self.paths)["hashes"])
        kept = self.backups()
        self.assertIn("second alpha\n", kept)
        self.assertEqual(sum("alpha owner text" in t for t in kept), 3, kept)


class TestThemeBackups(Home):
    def css(self, name):
        return self.home / ".builder" / "themes" / name / "theme.css"

    def test_token_edits_of_two_themes_keep_both_originals(self):
        # The page edits the theme in use, so each theme is chosen (by creating it) before its edit.
        for name in ("atelier", "north"):
            self.apply({"kind": "theme-create", "name": name})
            self.css(name).write_text(self.css(name).read_text(encoding="utf-8") + "/* %s original */\n" % name, encoding="utf-8")
            self.apply({"kind": "theme-token", "theme": name, "mode": "dark", "token": "--kh-accent", "value": "#88aaff"})
        kept = self.backups()
        for name in ("atelier", "north"):
            self.assertEqual(sum("/* %s original */" % name in t for t in kept), 1, name)

    def test_a_deleted_theme_is_copied_first(self):
        self.apply({"kind": "theme-create", "name": "atelier"})
        self.css("atelier").write_text(self.css("atelier").read_text(encoding="utf-8") + "/* atelier mine */\n", encoding="utf-8")
        md = (self.home / ".builder" / "themes" / "atelier" / "theme.md").read_text(encoding="utf-8")
        self.apply({"kind": "theme-delete", "name": "atelier"})
        self.assertFalse(self.css("atelier").parent.exists())
        kept = self.backups()
        self.assertTrue(any("/* atelier mine */" in t for t in kept), "theme.css was not copied")
        self.assertIn(md, kept)


class TestAnswersForTheNextUpdate(HostHome):
    """A hub change is kept by the next update: the plan shows no change for what the hub wrote."""

    def paths(self):
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        return hs.Paths(str(self.home), env, str(ROOT / "global"), languages={"en": "English", "tr": "Türkçe"})

    def diffs(self):
        return "\n".join(a["diff"] for a in self.plan()["actions"])

    def test_the_hub_language_leaves_the_records_language_as_shown(self):
        self.install()
        paths = self.paths()
        self.assertEqual(hs.personal_language(paths, "Records language"), "en")
        hs.Writer(paths).apply({"kind": "language", "value": "tr"}, hs.state(paths)["hashes"])
        self.assertNotIn("Records language", self.diffs())
        self.assertEqual(self.answers_line("Records language"), "en")

    def test_a_records_language_already_chosen_is_left_alone(self):
        self.install(Records_language="en")
        paths = self.paths()
        hs.Writer(paths).apply({"kind": "language", "value": "tr"}, hs.state(paths)["hashes"])
        self.assertEqual(self.answers_line("Records language"), "en")
        self.assertNotIn("Records language", self.diffs())

    def test_a_plan_change_replaces_a_short_assistant_name(self):
        self.install(Plans="Claude=Max")
        paths = self.paths()
        hs.Writer(paths).apply({"kind": "assistant", "host": "claude", "field": "plan", "value": "Pro"}, hs.state(paths)["hashes"])
        self.assertEqual(self.answers_line("Plans"), "Claude Code=Pro")
        self.assertNotIn("Plans", self.diffs())

    def test_a_helpers_change_replaces_a_short_assistant_name(self):
        self.install(Helpers_by_assistant="claude=work solo")
        paths = self.paths()
        hs.Writer(paths).apply({"kind": "assistant", "host": "claude", "field": "helpers", "value": "helpers"},
                               hs.state(paths)["hashes"])
        self.assertEqual(self.answers_line("Helpers by assistant"), "Claude Code=orchestrator with helpers")
        self.choose_all(self.plan())
        self.apply()
        values = hs.personalize_values(self.profile.entry("claude").read_text(encoding="utf-8"))
        self.assertTrue(values["Helpers"].startswith("orchestrator"), values["Helpers"])


class Projects:
    def __init__(self, roots):
        self.roots = roots

    def list(self):
        return {"p%d" % i: {"root": str(r), "pid": "p%d" % i, "status": str(r / "docs" / "STATUS.md")}
                for i, r in enumerate(self.roots)}

    def open_utility(self, _proj, _text):
        return []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class Service(Home):
    def setUp(self):
        super().setUp()
        self.proj = self.home.parent / "work" / "kiln"
        (self.proj / "artifacts").mkdir(parents=True)
        (self.proj / "artifacts" / "notes.txt").write_bytes(b"one\ntwo\n")
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(KIT_GLOBAL),
                              projects=Projects([self.proj]))
        self.svc = hs.HubService(self.paths, lambda: "<html><head></head><body></body></html>", idle=60)
        self.svc.write_launcher()
        thread = self.svc.start_thread()
        self.addCleanup(lambda: (self.svc.stop(), thread.join(5)))
        self.opener = urllib.request.build_opener(NoRedirect)

    def get(self, path, cookie=None, timeout=10):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.svc.port, path))
        if cookie:
            req.add_header("Cookie", cookie)
        try:
            with self.opener.open(req, timeout=timeout) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.code, exc.headers, exc.read()

    def cookie(self):
        req = urllib.request.Request("http://127.0.0.1:%d/launch" % self.svc.port, data=("n=" + self.svc.nonce).encode(), method="POST")
        req.add_header("Origin", "null")
        try:
            self.opener.open(req, timeout=10)
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.headers["Set-Cookie"].split(";", 1)[0]

    def url(self, path):
        return "/files/" + urllib.request.pathname2url(str(path)).lstrip("/")


class TestFilePreviewOrder(Service):
    def test_a_network_address_or_a_file_outside_every_project_never_reaches_the_disk(self):
        touched = []

        def record(name):
            def fn(*a, **k):
                touched.append(name)
                raise AssertionError("%s was called" % name)
            return fn
        with mock.patch.object(hs.os.path, "isfile", record("isfile")), \
                mock.patch.object(hs.os.path, "realpath", record("realpath")), \
                mock.patch.object(hs, "inside_root", record("inside_root")):
            for rest in ("//attacker.example/share/x", "%5C%5Cattacker.example%5Cshare%5Cx",
                         "%5C%5C%3F%5CUNC%5Cattacker.example%5Cshare%5Cx", "\\\\attacker.example\\share\\x",
                         urllib.request.pathname2url(str(self.home / ".builder" / "secret.txt")).lstrip("/")):
                with self.subTest(rest=rest):
                    self.assertIsNone(hs.project_file(self.paths, rest))
        self.assertEqual(touched, [])

    def test_a_project_file_still_opens_and_carries_the_same_origin_policy(self):
        c = self.cookie()
        status, headers, body = self.get(self.url(self.proj / "artifacts" / "notes.txt"), c)
        self.assertEqual((status, body), (200, b"one\ntwo\n"))
        self.assertEqual(headers["Cross-Origin-Resource-Policy"], "same-origin")
        status, headers, _b = self.get("/", c)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cross-Origin-Resource-Policy"], "same-origin")
        self.assertEqual(self.get("/files///attacker.example/share/x", c)[0], 404)


class TestSlowClient(Service):
    def test_a_trickling_client_does_not_hold_the_hub(self):
        c = self.cookie()
        sock = socket.create_connection(("127.0.0.1", self.svc.port), timeout=30)
        self.addCleanup(sock.close)
        sock.sendall(b"GET /api/state HTTP/1.1\r\nHost: 127.0.0.1:%d\r\n" % self.svc.port)
        stop = threading.Event()

        def trickle():
            while not stop.wait(0.5):
                try:
                    sock.sendall(b"X")
                except OSError:
                    return
        t = threading.Thread(target=trickle, daemon=True)
        t.start()
        self.addCleanup(t.join, 5)
        self.addCleanup(stop.set)
        time.sleep(0.3)
        started = time.time()
        status, _h, body = self.get(self.url(self.proj / "artifacts" / "notes.txt"), c, timeout=6)
        self.assertEqual((status, body), (200, b"one\ntwo\n"))
        self.assertLess(time.time() - started, 5)

    def test_changes_sent_at_once_are_each_saved(self):
        c = self.cookie()
        values = ["30", "60", "90", "120"]
        results = []

        def send(v):
            for _attempt in range(10):
                body = json.dumps({"change": {"kind": "hub", "values": [["Dashboard", "Time window", v]]},
                                   "base": hs.state(self.paths)["hashes"]}).encode()
                req = urllib.request.Request("http://127.0.0.1:%d/api/change" % self.svc.port, data=body, method="POST")
                for k, val in (("Origin", self.svc.origin), ("Cookie", c), ("Content-Type", "application/json")):
                    req.add_header(k, val)
                try:
                    with self.opener.open(req, timeout=20) as r:
                        results.append(r.status)
                        return
                except urllib.error.HTTPError as exc:
                    exc.close()
                    # A change based on a version another request just replaced is refused; the page reloads and retries.
                    if exc.code != 409:
                        results.append(exc.code)
                        return
            results.append("gave up")
        threads = [threading.Thread(target=send, args=(v,)) for v in values]
        for t in threads:
            t.start()
        for t in threads:
            t.join(60)
        self.assertEqual(results, [200] * len(values))
        text = (self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"(?m)^- Time window:", text)), 1)


def ico_png(data):
    """Return the PNG inside a one-image .ico file, after checking its header and directory entry."""
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    if (reserved, kind, count) != (0, 1, 1):
        raise ValueError("not a one-image icon")
    _w, _h, _colours, _r, _planes, bits, size, offset = struct.unpack("<BBBBHHII", data[6:22])
    if bits != 32 or offset != 22 or len(data) != 22 + size:
        raise ValueError("bad icon entry")
    return data[offset:]


class TestShortcutIcon(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-hub-icon-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.home = self.box / "home"
        (self.home / ".builder").mkdir(parents=True)
        self.trail = load_tracker()
        self.trail.HOME = str(self.home)
        self.trail.HOST = "codex"
        self.png = TRACKER / "icons" / "kit-hub.png"

    def test_the_kit_icon_is_a_small_square_png(self):
        data = self.png.read_bytes()
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(struct.unpack(">II", data[16:24]), (256, 256))
        self.assertLess(len(data), 16 * 1024)

    def test_linux_names_the_icon_in_the_desktop_entry(self):
        p = self.box / "apps" / "kit-hub.desktop"
        self.trail._write_shortcut(str(p), "linux")
        lines = p.read_text(encoding="utf-8").splitlines()
        icon = [l for l in lines if l.startswith("Icon=")]
        self.assertEqual(len(icon), 1)
        # A copy in the kit's own folder, so the entry never names a tracker folder that an update leaves behind.
        named = Path(icon[0][len("Icon="):])
        self.assertEqual(named, (self.home / ".builder" / "kit-hub.png").resolve())
        self.assertEqual(named.read_bytes(), self.png.read_bytes())
        self.assertNotIn("tracker-", p.read_text(encoding="utf-8"))

    def test_windows_sets_an_ico_made_from_the_icon(self):
        calls = []
        with mock.patch.object(self.trail, "_powershell", side_effect=lambda script, env: calls.append((script, env)) or ""):
            self.trail._write_shortcut(str(self.box / "Kit hub.lnk"), "windows")
        script, env = calls[-1]
        self.assertIn("$s.IconLocation = $env:KIT_ICON", script)
        path, _comma, index = env["KIT_ICON"].rpartition(",")
        self.assertEqual(index, "0")
        self.assertEqual(Path(path), self.home / ".builder" / "kit-hub.ico")
        self.assertEqual(ico_png(Path(path).read_bytes()), self.png.read_bytes())

    def fake_mac_run(self, fail=None):
        """Stand in for osacompile, sips and iconutil, recording each command; fail names a tool that refuses."""
        self.ran = []

        def run(cmd, **_kw):
            self.ran.append(cmd)
            tool = os.path.basename(cmd[0])
            if tool == fail:
                return subprocess.CompletedProcess(cmd, 1, "", "refused")
            if tool == "osacompile":
                res = Path(cmd[cmd.index("-o") + 1]) / "Contents" / "Resources"
                res.mkdir(parents=True)
                (res.parent / "Info.plist").write_text("plist", encoding="utf-8")
                (res / "applet.icns").write_bytes(b"default scroll")
            elif tool == "sips":
                Path(cmd[cmd.index("--out") + 1]).write_bytes(b"png")
            elif tool == "iconutil":
                Path(cmd[cmd.index("-o") + 1]).write_bytes(b"kit icns")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return run

    def test_macos_replaces_the_applet_icon_and_touches_the_bundle(self):
        app = self.box / "Applications" / "Kit hub.app"
        with mock.patch.object(self.trail.subprocess, "run", side_effect=self.fake_mac_run()):
            self.trail._write_shortcut(str(app), "mac")
        icns = app / "Contents" / "Resources" / "applet.icns"
        self.assertEqual(icns.read_bytes(), b"kit icns")
        sips = [c for c in self.ran if os.path.basename(c[0]) == "sips"]
        self.assertTrue(sips)
        self.assertTrue(all(c[1] == "-z" and str(self.png.resolve()) in c for c in sips), sips)
        iconutil = next(c for c in self.ran if os.path.basename(c[0]) == "iconutil")
        self.assertEqual(iconutil[1:3], ["-c", "icns"])
        self.assertEqual(Path(iconutil[iconutil.index("-o") + 1]).parent, icns.parent)
        self.assertFalse(list((app / "Contents" / "Resources").glob("*.iconset")))
        self.assertGreaterEqual(app.stat().st_mtime, icns.stat().st_mtime - 1)

    def test_macos_keeps_the_default_icon_quietly_when_a_tool_refuses(self):
        for tool in ("sips", "iconutil"):
            with self.subTest(tool=tool):
                app = self.box / tool / "Kit hub.app"
                out = io.StringIO()
                with mock.patch.object(self.trail.subprocess, "run", side_effect=self.fake_mac_run(fail=tool)), redirect_stdout(out):
                    self.trail._write_shortcut(str(app), "mac")
                self.assertEqual((app / "Contents" / "Resources" / "applet.icns").read_bytes(), b"default scroll")
                self.assertFalse(list((app / "Contents" / "Resources").glob("*.iconset")))
                self.assertEqual(out.getvalue(), "")

    @unittest.skipUnless(os.name == "nt", "a Windows shortcut file needs Windows")
    def test_a_real_windows_shortcut_points_at_the_icon(self):
        p = self.box / "Kit hub.lnk"
        self.trail._write_shortcut(str(p), "windows")
        got = self.trail._powershell("(New-Object -ComObject WScript.Shell).CreateShortcut($env:KIT_LNK).IconLocation",
                                     {"KIT_LNK": str(p)}).strip()
        self.assertEqual(got.lower(), ("%s,0" % (self.home / ".builder" / "kit-hub.ico")).lower())


if __name__ == "__main__":
    unittest.main()
