# ABOUTME: Checks what a first install on a new computer must get right: the hub shortcut, the projects the hub shows,
# ABOUTME: the hub page following changes on disk, and a short chat retention that is saved only after confirmation.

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

from test_language_tracker import install_tracker, load_tracker

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TRACKER))
sys.dont_write_bytecode = True
import install  # noqa: E402
import hub_service as hs  # noqa: E402

NAMES = {"windows": "Kit hub.lnk", "mac": "Kit hub.app", "linux": "kit-hub.desktop"}


def system_kind():
    return "windows" if os.name == "nt" else "mac" if sys.platform == "darwin" else "linux"


def fallback_folder(home, kind):
    """Where the shortcut goes when the desktop cannot take it: a place the system lists as an app."""
    if kind == "windows":
        return home / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    if kind == "mac":
        return home / "Applications"
    return home / ".local" / "share" / "applications"


def sandbox_env(home):
    """The environment of a tracker run whose every home folder is the sandbox."""
    env = os.environ.copy()
    for name in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "TRAIL_STATS", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR",
                 "XDG_DATA_HOME", "APPDATA", "BUILDER_PROJECTS_LIST"):
        env.pop(name, None)
    env.update(HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(home / ".codex"), CLAUDE_CONFIG_DIR=str(home / ".claude"),
               PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    return env


def project(root, pid=None, about="Glaze samples for the studio."):
    """A registered project as the session-start skill sets one up: records with a Project block."""
    pid = pid or "%s-2026-11-30" % root.name
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "STATUS.md").write_text(
        "# Status\n\n## Project\n\n**Project id:** %s\n**Project root:** %s\n**About:** %s\n\n## Now\n\n"
        "**Focus:** Fire the test tiles.\n**Next action:** Weigh the glaze.\n\n## Plans\n\n## Tasks\n\n"
        "- [ ] [P2] Weigh the glaze: check the recipe\n" % (pid, root, about), encoding="utf-8")
    for name in ("JOURNAL.md", "DECISIONS.md", "LESSONS.md", "RESEARCH.md"):
        (root / "docs" / name).write_text("# %s\n" % name[:-3].title(), encoding="utf-8")
    return root


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-first-install-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.home = self.box / "home"
        (self.home / ".builder").mkdir(parents=True)
        self.env = sandbox_env(self.home)

    def tracker(self, host="codex"):
        installed = self.home / ("." + host) / "builder-kit" / "tracker-3.0.0"
        if not installed.is_dir():
            install_tracker(installed)
        return installed / "trail.py"

    def run_tracker(self, *args, host="codex", payload=None):
        return subprocess.run([sys.executable, str(self.tracker(host)), "--host", host, *map(str, args)], cwd=self.box,
                              env=self.env, input=json.dumps(payload) if payload is not None else "",
                              capture_output=True, text=True, encoding="utf-8", timeout=120)


class TestShortcutPlaces(Sandbox):
    """The shortcut command in process, with the writing step replaced, so every refusal a system can give is covered."""

    def setUp(self):
        super().setUp()
        self.trail = load_tracker()
        self.trail.HOME = str(self.home)
        self.trail.HOST = "codex"
        self.written = []
        self.out = io.StringIO()

    def run_mode(self, writer, kind=None, check=False):
        kind = kind or system_kind()
        with mock.patch.object(self.trail, "_write_shortcut", side_effect=writer), \
                mock.patch.object(self.trail, "system_kind", return_value=kind), redirect_stdout(self.out):
            return self.trail.mode_shortcut(check=check)

    def fake_write(self, path, kind):
        # A macOS shortcut is an application folder; the others are one file.
        target = Path(path) / "Contents" / "Info.plist" if kind == "mac" else Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.trail.SHORTCUT_MARK + "\n", encoding="utf-8")
        self.written.append(Path(path))

    def test_a_desktop_that_refuses_the_write_gets_the_shortcut_in_the_apps_folder_and_says_why(self):
        (self.home / "Desktop").mkdir()

        def writer(path, kind):
            if Path(path).parent == self.home / "Desktop":
                raise PermissionError(1, "Operation not permitted", str(path))
            self.fake_write(path, kind)
        code = self.run_mode(writer, kind="mac")
        made = fallback_folder(self.home, "mac") / NAMES["mac"]
        self.assertEqual(code, 2)
        self.assertEqual(self.written, [made])
        text = self.out.getvalue()
        self.assertIn("Shortcut " + str(made), text)
        self.assertIn("Not on the desktop", text)
        self.assertIn("Operation not permitted", text)
        # macOS keeps the Desktop private to apps the person allowed, so the message says where to allow it.
        self.assertIn("Privacy & Security", text)
        self.assertIn("Launchpad", text)

    def test_a_missing_desktop_folder_is_not_a_dead_end(self):
        for kind in ("windows", "mac", "linux"):
            self.written, self.out = [], io.StringIO()
            code = self.run_mode(self.fake_write, kind=kind)
            self.assertEqual(code, 2, kind)
            self.assertEqual(self.written, [fallback_folder(self.home, kind) / NAMES[kind]], kind)
            self.assertIn("No desktop folder", self.out.getvalue())

    def test_a_write_that_leaves_nothing_behind_is_caught_and_the_serve_command_is_given(self):
        (self.home / "Desktop").mkdir()
        code = self.run_mode(lambda path, kind: None)
        self.assertEqual(code, 1)
        text = self.out.getvalue()
        self.assertIn("No shortcut was made", text)
        self.assertIn("serve", text)
        self.assertIn(str(Path(self.trail.__file__).resolve()), text)

    def test_the_desktop_comes_first_and_check_finds_the_shortcut_wherever_it_went(self):
        (self.home / "Desktop").mkdir()
        self.assertEqual(self.run_mode(self.fake_write), 0)
        self.assertEqual(self.written, [self.home / "Desktop" / NAMES[system_kind()]])
        self.out = io.StringIO()
        self.assertEqual(self.run_mode(self.fake_write, check=True), 0)
        self.assertIn(str(self.written[0]), self.out.getvalue())
        self.written[0].unlink()
        self.out = io.StringIO()
        self.assertEqual(self.run_mode(self.fake_write, check=True), 1)
        self.assertIn("No Kit hub shortcut", self.out.getvalue())

    def test_the_apps_folder_comes_from_the_home_folder_and_never_from_outside_it(self):
        with mock.patch.dict(os.environ, {"APPDATA": str(self.box / "elsewhere"), "XDG_DATA_HOME": str(self.box / "elsewhere")}):
            for kind in ("windows", "linux"):
                with mock.patch.object(self.trail, "system_kind", return_value=kind):
                    self.assertEqual(Path(self.trail.app_shortcut_dir()), fallback_folder(self.home, kind))


class TestShortcutCommand(Sandbox):
    """The real command, writing a real shortcut inside the sandbox."""

    def test_without_a_desktop_the_shortcut_is_made_where_it_can_be_opened_and_check_finds_it(self):
        if system_kind() == "mac" and not shutil.which("osacompile"):
            self.skipTest("osacompile is needed to make the macOS shortcut")
        res = self.run_tracker("shortcut")
        made = fallback_folder(self.home, system_kind()) / NAMES[system_kind()]
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertTrue(made.exists())
        self.assertIn("Not on the desktop", res.stdout)
        check = self.run_tracker("shortcut", "--check")
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        self.assertIn(str(made), check.stdout)


class InstallScratch(unittest.TestCase):
    """A scratch home for the installer; every command gets --home."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-first-install-kit-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.home = self.box / "home"
        self.home.mkdir()
        self.builder = self.home / ".builder"
        os.environ["BUILDER_KIT_TODAY"] = "2026-12-02"
        self.addCleanup(os.environ.pop, "BUILDER_KIT_TODAY", None)

    def run_cmd(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = install.main(["--home", str(self.home)] + list(argv))
        return code, buf.getvalue()

    def answers(self, **values):
        code, out = self.run_cmd("answers", "--force")
        self.assertEqual(code, 0, out)
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        values.setdefault("Assistants", "Codex")
        values.setdefault("Name", "Robin")
        for label, value in values.items():
            label = label.replace("_", " ")
            text, n = re.subn(r"(?m)^- %s:.*$" % re.escape(label), lambda m: "- %s: %s" % (label, value), text)
            self.assertEqual(n, 1, label)
        path.write_text(text, encoding="utf-8")

    def install(self, **values):
        self.answers(**values)
        code, out = self.run_cmd("plan")
        self.assertEqual(code, 0, out)
        data = json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))
        for a in data["actions"]:
            if a["conflict"]:
                self.run_cmd("choose", a["id"], a.get("recommend") or a["choices"][0])
        code, out = self.run_cmd("apply")
        self.assertEqual(code, 0, out)
        return out


class TestInstallerShortcut(InstallScratch):
    def test_the_answer_is_asked_with_its_reason_and_an_earlier_answers_file_still_works(self):
        self.assertEqual(install.FIELD_DEFAULTS["Desktop shortcut"], "no")
        self.assertIn("Desktop shortcut", install.LATER_LINES)
        self.answers()
        path = self.builder / install.ANSWERS_MD
        path.write_text(re.sub(r"(?m)^- Desktop shortcut:.*\n(  Why:.*\n)?", "", path.read_text(encoding="utf-8")), encoding="utf-8")
        code, out = self.run_cmd("plan")
        self.assertEqual(code, 0, out)

    def test_apply_makes_the_shortcut_the_person_asked_for_and_verify_checks_it_is_still_there(self):
        made = self.home / "Desktop" / NAMES[system_kind()]

        def fake(tracker, host, home, out):
            made.parent.mkdir(parents=True, exist_ok=True)
            made.write_text("shortcut", encoding="utf-8")
            out("Shortcut " + install.fwd(made))
            return 0, install.fwd(made)
        with mock.patch.object(install, "make_shortcut", side_effect=fake) as called:
            out = self.install(Desktop_shortcut="yes")
        self.assertEqual(called.call_count, 1)
        tracker, host, home = called.call_args[0][:3]
        self.assertEqual(host, "codex")
        self.assertTrue(str(tracker).replace("\\", "/").endswith("tracker-%s/trail.py" % install.Kit(ROOT).version))
        self.assertEqual(Path(home), self.home)
        self.assertIn("Shortcut " + install.fwd(made), out)
        code, out = self.run_cmd("verify")
        self.assertEqual(code, 0, out)
        made.unlink()
        code, out = self.run_cmd("verify")
        self.assertEqual(code, install.EXIT_DIFFERS, out)
        self.assertIn("Kit hub shortcut", out)
        self.assertIn("shortcut", out.split("Kit hub shortcut", 1)[1])

    def test_a_shortcut_that_could_not_be_made_is_said_plainly_after_apply(self):
        def fake(tracker, host, home, out):
            out("No shortcut was made: the desktop refused it.")
            return 1, ""
        with mock.patch.object(install, "make_shortcut", side_effect=fake):
            out = self.install(Desktop_shortcut="yes")
        self.assertIn("No shortcut was made", out)

    def test_the_install_guide_has_the_assistant_check_the_shortcut_before_it_reports_success(self):
        guide = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        hub = guide.split("### Kit hub", 1)[1].split("\n### ", 1)[0]
        self.assertIn("`Desktop shortcut`", hub)
        self.assertIn("shortcut --check", hub)
        self.assertIn("Before you report", hub)
        self.assertIn("Not on the desktop:", hub)
        self.assertNotIn("Offer to add a desktop shortcut", guide)
        steps = guide.split("7. **Verify.**", 1)[1].split("8. ", 1)[0]
        self.assertIn("shortcut", steps)

    def test_no_shortcut_unless_asked(self):
        with mock.patch.object(install, "make_shortcut") as called:
            self.install()
        called.assert_not_called()

    def test_the_real_tracker_makes_the_shortcut_inside_the_home_it_is_given(self):
        if system_kind() == "mac" and not shutil.which("osacompile"):
            self.skipTest("osacompile is needed to make the macOS shortcut")
        (self.home / "Desktop").mkdir()
        tracker = self.box / "tracker" / "trail.py"
        install_tracker(tracker.parent)
        lines = []
        code, path = install.make_shortcut(tracker, "codex", self.home, lines.append)
        self.assertEqual(code, 0, lines)
        self.assertEqual(Path(path), self.home / "Desktop" / NAMES[system_kind()])
        self.assertTrue(Path(path).exists())


class TestProjectsTheHubShows(Sandbox):
    """A project set up before the hub or the projects list existed still reaches the hub."""

    def setUp(self):
        super().setUp()
        self.list = self.home / ".builder" / "projects" / "projects.md"
        self.list.parent.mkdir(parents=True)
        self.glaze = project(self.box / "work" / "glaze")

    def listed(self):
        return re.findall(r"(?m)^- Folder: (.+)$", self.list.read_text(encoding="utf-8")) if self.list.exists() else []

    def hub_projects(self):
        hub = (self.home / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        return re.findall(r'<template data-project="([^"]+)"', hub)

    def open_hub(self):
        """Run the hub service as the desktop shortcut does, until it has built the page, then stop it."""
        proc = subprocess.Popen([sys.executable, str(self.tracker()), "--host", "codex", "serve", "--no-open", "--idle", "1"],
                                cwd=self.box, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                encoding="utf-8")
        try:
            for line in proc.stdout:
                if "To open it" in line:
                    break
        finally:
            proc.terminate()
            proc.communicate(timeout=60)

    def test_opening_the_hub_shows_a_listed_project_that_was_never_rendered(self):
        hidden = project(self.box / "work" / "kiln")
        self.list.write_text("# Builder projects\n\n## glaze-2026-11-30\n- Folder: %s\n- About: Glaze.\n\n"
                             "## kiln-2026-11-30\n- Folder: %s\n- About: Kiln.\n- Hidden from hub: yes\n"
                             % (self.glaze.as_posix(), hidden.as_posix()), encoding="utf-8")
        self.assertFalse((self.home / ".builder" / "kit-hub").exists())
        self.open_hub()
        self.assertEqual(self.hub_projects(), ["glaze-2026-11-30"])

    def test_the_session_start_hook_lists_a_registered_project_once(self):
        self.list.write_text("# Builder projects\n", encoding="utf-8")
        payload = {"hook_event_name": "SessionStart", "cwd": str(self.glaze / "docs"), "session_id": "first"}
        for host in ("codex", "claude", "antigravity", "grok"):
            res = self.run_tracker("hook", host, "SessionStart", payload=payload)
            self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual([Path(f) for f in self.listed()], [self.glaze])
        text = self.list.read_text(encoding="utf-8")
        self.assertIn("## glaze-2026-11-30\n- Folder: %s\n- About: Glaze samples for the studio.\n- Works with: none\n"
                      "- Status: Fire the test tiles.; Weigh the glaze. (" % self.glaze.as_posix(), text)

    def test_nothing_is_written_without_a_projects_list_or_for_a_folder_that_is_not_a_project(self):
        self.run_tracker("hook", "codex", "SessionStart", payload={"cwd": str(self.glaze), "session_id": "s"})
        self.assertFalse(self.list.exists())
        self.list.write_text("# Builder projects\n", encoding="utf-8")
        (self.box / "plain").mkdir()
        self.run_tracker("hook", "codex", "SessionStart", payload={"cwd": str(self.box / "plain"), "session_id": "s"})
        self.assertEqual(self.list.read_text(encoding="utf-8"), "# Builder projects\n")

    def test_init_lists_the_project_and_render_leaves_the_list_alone(self):
        self.list.write_text("# Builder projects\n", encoding="utf-8")
        res = self.run_tracker("render", self.glaze)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.list.read_text(encoding="utf-8"), "# Builder projects\n")
        self.assertIn("glaze-2026-11-30", self.hub_projects())
        res = self.run_tracker("init", self.glaze)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual([Path(f) for f in self.listed()], [self.glaze])
        self.assertIn("projects list", res.stdout)


class TestInstallFindsEarlierProjects(InstallScratch):
    def setUp(self):
        super().setUp()
        self.glaze = project(self.box / "work" / "glaze")
        (self.glaze / "src").mkdir()
        self.kiln = project(self.box / "work" / "kiln")

    def listed(self):
        return re.findall(r"(?m)^- Folder: (.+)$", (self.builder / "projects" / "projects.md").read_text(encoding="utf-8"))

    def test_an_install_lists_projects_set_up_before_the_list_from_where_the_assistants_ran(self):
        claude = self.home / ".claude" / "projects" / "glaze" / "one.jsonl"
        claude.parent.mkdir(parents=True)
        claude.write_text(json.dumps({"type": "summary"}) + "\n" + json.dumps({"type": "user", "cwd": str(self.glaze / "src")}) + "\n",
                          encoding="utf-8")
        codex = self.home / ".codex" / "sessions" / "2026" / "12" / "01" / "rollout.jsonl"
        codex.parent.mkdir(parents=True)
        codex.write_text(json.dumps({"type": "session_meta", "payload": {"cwd": str(self.kiln)}}) + "\n", encoding="utf-8")
        elsewhere = self.home / ".claude" / "projects" / "plain" / "two.jsonl"
        elsewhere.parent.mkdir(parents=True)
        elsewhere.write_text(json.dumps({"cwd": str(self.box)}) + "\n", encoding="utf-8")
        self.answers(Projects_list="yes")
        code, out = self.run_cmd("plan")
        self.assertEqual(code, 0, out)
        plan = (self.builder / install.PLAN_MD).read_text(encoding="utf-8")
        self.assertIn("set up before it", plan)
        self.install(Projects_list="yes")
        self.assertEqual(sorted(self.listed()), sorted([install.fwd(self.glaze), install.fwd(self.kiln)]))

    def test_an_update_lists_a_project_the_hub_has_a_view_of(self):
        store = self.builder / "kit-hub"
        store.mkdir(parents=True)
        (store / "project-glaze.json").write_text(json.dumps({"summary": {"root": str(self.glaze), "key": "glaze"}}), encoding="utf-8")
        self.install(Projects_list="yes")
        self.assertEqual(self.listed(), [install.fwd(self.glaze)])

    def test_migrate_adds_the_moved_project_to_the_list(self):
        old = self.box / "work" / "older"
        (old / "docs").mkdir(parents=True)
        (old / "docs" / "STATUS.md").write_text("# Status\n\n## Now\n\n**Focus:** Sort the shelf.\n\n## Tasks\n\n- [ ] Sort it\n",
                                                encoding="utf-8")
        lst = self.builder / "projects" / "projects.md"
        lst.parent.mkdir(parents=True)
        lst.write_text("# Builder projects\n", encoding="utf-8")
        code, out = self.run_cmd("migrate", str(old))
        self.assertEqual(code, 0, out)
        code, out = self.run_cmd("apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.listed(), [install.fwd(old)])
        self.assertIn("## older-2026-12-02", lst.read_text(encoding="utf-8"))
        code, out = self.run_cmd("verify", str(old))
        self.assertEqual(code, 0, out)


PAGE = ("<!doctype html><html><head><meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; "
        "script-src 'nonce-x'\"></head><body>hub</body></html>")


class Client:
    """Talks to a running hub service as the hub page does: the launcher's nonce for a session cookie, then requests."""

    def __init__(self, port):
        self.port = port
        self.cookie = None

    def raw(self, path, data=None, headers=None):
        import urllib.error
        import urllib.request

        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *_a, **_k):
                return None
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), data=data, method="GET" if data is None else "POST")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with urllib.request.build_opener(NoRedirect).open(req, timeout=60) as r:
                return r.status, r.headers, r.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.code, exc.headers, exc.read().decode("utf-8")

    def connect(self, nonce):
        status, headers, _ = self.raw("/launch", ("n=" + nonce).encode(), {"Content-Type": "application/x-www-form-urlencoded",
                                                                            "Origin": "null"})
        assert status == 303, status
        self.cookie = headers["Set-Cookie"].split(";", 1)[0]

    def get(self, path):
        status, _h, text = self.raw(path, None, {"Cookie": self.cookie} if self.cookie else {})
        return status, json.loads(text) if text.startswith("{") else text

    def post(self, path, body):
        status, _h, text = self.raw(path, json.dumps(body).encode(), {"Cookie": self.cookie, "Content-Type": "application/json",
                                                                     "Origin": "http://127.0.0.1:%d" % self.port})
        return status, json.loads(text)


class TestChangeCheck(unittest.TestCase):
    """The service tells the page when a file it shows changed."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-first-install-changes-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        (self.home / ".builder" / "projects").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        shutil.copy(ROOT / "global" / "CLAUDE.md", self.home / ".claude" / "CLAUDE.md")
        (self.home / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
        self.list = self.home / ".builder" / "projects" / "projects.md"
        self.list.write_text("# Builder projects\n", encoding="utf-8")
        self.page_file = self.home / ".builder" / "kit-hub.html"
        self.page_file.write_text(PAGE, encoding="utf-8")
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(ROOT / "global"))
        self.watched = []
        self.svc = hs.HubService(self.paths, lambda: PAGE, idle=60, watch=self.watch)
        self.client = Client(self.svc.port)
        nonce = self.svc.nonce
        self.svc.write_launcher()
        thread = self.svc.start_thread()
        self.addCleanup(lambda: (self.svc.stop(), thread.join(5)))
        self.client.connect(nonce)

    def watch(self):
        self.watched.append(1)
        return [str(self.page_file)]

    def touch(self, path, text):
        before = hs.file_stamp(path)
        path.write_text(text, encoding="utf-8")
        st = os.stat(path)
        # A file system with coarse times could give the rewritten file its old stamp; move it on.
        if hs.file_stamp(path) == before:
            os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10 ** 9))

    def test_the_version_changes_when_a_shown_file_or_the_page_changes_and_only_then(self):
        status, first = self.client.get("/api/changes")
        self.assertEqual(status, 200)
        self.assertEqual(self.client.get("/api/changes")[1], first)
        self.assertTrue(self.watched)
        self.touch(self.list, "# Builder projects\n\n## kiln\n- Folder: /work/kiln\n")
        second = self.client.get("/api/changes")[1]
        self.assertNotEqual(second, first)
        self.touch(self.page_file, PAGE + "\n")
        self.assertNotEqual(self.client.get("/api/changes")[1], second)

    def test_the_check_needs_the_pages_session(self):
        status, _ = Client(self.svc.port).get("/api/changes")
        self.assertEqual(status, 403)

    def test_a_change_the_page_saves_brings_the_version_it_leaves_so_the_page_does_not_reload_for_it(self):
        _s, before = self.client.get("/api/changes")
        _s, st = self.client.get("/api/state")
        status, res = self.client.post("/api/change", {"change": {"kind": "retention", "days": 90}, "base": st["hashes"]})
        self.assertEqual(status, 200, res)
        self.assertNotEqual(res["version"], before["version"])
        self.assertEqual(self.client.get("/api/changes")[1]["version"], res["version"])


class TestLiveHub(Sandbox):
    """The real service: a record changed on disk reaches the page it serves."""

    def test_a_record_changed_on_disk_is_rendered_and_changes_the_version(self):
        lst = self.home / ".builder" / "projects" / "projects.md"
        lst.parent.mkdir(parents=True)
        glaze = project(self.box / "work" / "glaze")
        lst.write_text("# Builder projects\n\n## glaze-2026-11-30\n- Folder: %s\n" % glaze.as_posix(), encoding="utf-8")
        proc = subprocess.Popen([sys.executable, str(self.tracker()), "--host", "codex", "serve", "--no-open", "--idle", "2"],
                                cwd=self.box, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        try:
            launcher = port = None
            for line in proc.stdout:
                m = re.search(r"served at http://127\.0\.0\.1:(\d+)", line)
                port = int(m.group(1)) if m else port
                if "To open it" in line:
                    launcher = line.rsplit(": ", 1)[1].strip()
                    break
            nonce = re.search(r'name="n" value="([^"]+)"', Path(launcher).read_text(encoding="utf-8")).group(1)
            client = Client(port)
            client.connect(nonce)
            _s, first = client.get("/api/changes")
            hub = self.home / ".builder" / "kit-hub.html"
            self.assertIn("glaze-2026-11-30", hub.read_text(encoding="utf-8"))
            self.assertNotIn("Glaze the second shelf", hub.read_text(encoding="utf-8"))
            status_md = glaze / "docs" / "STATUS.md"
            status_md.write_text(status_md.read_text(encoding="utf-8").replace(
                "- [ ] [P2] Weigh the glaze", "- [ ] [P1] Glaze the second shelf: both sides\n- [ ] [P2] Weigh the glaze"), encoding="utf-8")
            _s, second = client.get("/api/changes")
            self.assertNotEqual(second, first)
            self.assertIn("Glaze the second shelf", hub.read_text(encoding="utf-8"))
            self.assertEqual(client.get("/api/changes")[1], second)
        finally:
            proc.terminate()
            proc.communicate(timeout=60)


NODE = shutil.which("node")
# The page's change check run in Node against a stand-in page: the service, the clock and the focus are the test's.
CHECK_HARNESS = r"""
const fs = require("fs");
const src = fs.readFileSync(process.argv[1], "utf8");
let version = "v1", reloads = 0, timers = [], handlers = {}, active = null, asked = null;
const doc = {
  visibilityState: "visible",
  get activeElement() { return active; },
  querySelector(sel) { return sel === 'meta[name="kit-service"]' ? {} : sel.startsWith("[data-kit-ask]") ? asked : null; },
  querySelectorAll() { return []; },
  getElementById() { return null; },
  addEventListener(name, fn) { (handlers[name] = handlers[name] || []).push(fn); },
};
global.document = doc;
global.window = { scrollY: 0 };
global.location = { hash: "#project/glaze/plans", reload() { reloads++; } };
global.kitJSON = () => ({});
global.kitLs = () => null;
global.kitT = (k) => k;
global.setTimeout = (fn) => { timers.push(fn); return timers.length; };
global.clearTimeout = () => {};
global.fetch = (path, opts) => Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(
  path === "/api/changes" ? { version } : { state: {}, version: "v-saved" }) });
require("vm").runInThisContext(src);
const svc = window.kitService;
const tick = () => new Promise((r) => setImmediate(r));
(async () => {
  const out = {};
  await tick(); await tick();
  out.baseline = reloads;
  await svc.check(); out.same = reloads;
  version = "v2"; active = { tagName: "INPUT", type: "number" };
  await svc.check(); out.typing = reloads;
  active = null; asked = { hidden: false };
  await svc.check(); out.asking = reloads;
  asked = null;
  await svc.check(); out.after = reloads;
  version = "v-saved"; reloads = 0;
  await svc.change({ kind: "retention", days: 90 });
  await svc.check(); out.own_save = reloads;
  doc.visibilityState = "hidden"; version = "v3";
  await svc.check(); out.hidden = reloads;
  console.log(JSON.stringify(out));
})();
"""


@unittest.skipUnless(NODE, "Node is needed to run the page's change check")
class TestPageChangeCheck(unittest.TestCase):
    def test_the_page_reloads_on_news_but_not_while_typing_asking_hidden_or_for_its_own_save(self):
        script = TRACKER / "templates" / "scripts" / "service.js"
        res = subprocess.run([NODE, "-e", CHECK_HARNESS, str(script)], capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout), {"baseline": 0, "same": 0, "typing": 0, "asking": 0, "after": 1,
                                                  "own_save": 0, "hidden": 0})


class TestRetentionService(unittest.TestCase):
    """The service never saves a Keep chats number below Claude Code's own 30 days unless the request was confirmed."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-first-install-retention-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        self.settings = self.home / ".claude" / "settings.json"
        self.settings.write_text('{\n  "cleanupPeriodDays": 300\n}\n', encoding="utf-8")
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(ROOT / "global"))
        self.writer = hs.Writer(self.paths)

    def apply(self, change):
        base = {fid: hs.file_hash(p) for fid, p in self.paths.files().items()}
        return self.writer.apply(change, base, {})

    def test_below_thirty_is_refused_unconfirmed_and_saved_confirmed(self):
        for days in (1, 29, "1"):
            with self.subTest(days=days):
                with self.assertRaises(hs.Refused) as cm:
                    self.apply({"kind": "retention", "days": days})
                self.assertEqual(cm.exception.extra.get("key"), "retention confirm")
                self.assertEqual(cm.exception.extra.get("args"), {"n": int(days)})
                self.assertEqual(hs.retention_days(self.settings.read_text(encoding="utf-8")), 300)
        with self.assertRaises(hs.Refused):
            self.apply({"kind": "retention", "days": 1, "confirmed": "yes"})
        self.apply({"kind": "retention", "days": 1, "confirmed": True})
        self.assertEqual(hs.retention_days(self.settings.read_text(encoding="utf-8")), 1)

    def test_thirty_or_more_needs_no_confirmation(self):
        for days in (30, 365):
            self.apply({"kind": "retention", "days": days})
            self.assertEqual(hs.retention_days(self.settings.read_text(encoding="utf-8")), days)


SETTINGS_JS = TRACKER / "templates" / "scripts" / "settings.js"


class TestRetentionPage(unittest.TestCase):
    """The Keep chats field: what a typed value leads to, when it is saved, and the words it shows."""

    def interface(self, code):
        text = (ROOT / "languages" / "interface" / (code + ".md")).read_text(encoding="utf-8").replace("\r\n", "\n")
        return dict(re.findall(r"(?m)^- (.+?) = (.*)$", text))

    @unittest.skipUnless(NODE, "Node is needed to run the page's settings code")
    def test_a_typed_number_is_left_refused_asked_about_or_saved(self):
        core = re.search(r"/\*prefs-core\*/(.*?)/\*/prefs-core\*/", SETTINGS_JS.read_text(encoding="utf-8"), re.S).group(1)
        cases = [["300", 300], ["", None], ["", 300], ["abc", 300], ["0", 300], ["1", 300], [" 29 ", 300], ["30", 300],
                 ["365", ""], ["1e3", 300]]
        code = core + "\nprocess.stdout.write(JSON.stringify(%s.map(c=>kitKeepDays(c[0],c[1]))))" % json.dumps(cases)
        res = subprocess.run([NODE, "-e", code], capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout), [{"act": "same"}, {"act": "same"}, {"act": "bad"}, {"act": "bad"}, {"act": "bad"},
                                                  {"act": "ask", "days": 1}, {"act": "ask", "days": 29}, {"act": "save", "days": 30},
                                                  {"act": "save", "days": 365}, {"act": "bad"}])

    def test_the_field_saves_on_enter_or_leaving_and_asks_in_place_with_cancel(self):
        js = SETTINGS_JS.read_text(encoding="utf-8")
        start = js.index("data:function(p)")
        data = js[start:js.index("setup:function(p)", start)]
        self.assertIn('days.addEventListener("keydown"', data)
        self.assertIn('days.addEventListener("blur"', data)
        self.assertNotIn('days.addEventListener("change"', data)
        self.assertNotIn('days.addEventListener("input"', data)
        self.assertIn('kitT("retention confirm"', data)
        self.assertIn('kitT("retention keep"', data)
        self.assertIn('kitT("cancel")', data)
        self.assertIn("confirmed:true", data)
        self.assertIn("data-kit-ask", data)
        self.assertIn('kitT("keep chats help")', data)
        self.assertNotIn("chat history help", js)

    def test_the_words_in_every_pack(self):
        en = self.interface("en")
        self.assertEqual(en["retention confirm"],
                         "Chats older than {n} days are deleted the next time Claude Code starts. Keep {n} days?")
        self.assertEqual(en["retention keep"], "Keep {n} days")
        help_line = en["keep chats help"]
        self.assertEqual(len(re.findall(r"[.?!](\s|$)", help_line)), 1, help_line)
        self.assertNotIn("chat history help", en)
        packs = sorted((ROOT / "languages" / "interface").glob("*.md"))
        self.assertEqual(len(packs), 21)
        for path in packs:
            words = self.interface(path.stem)
            for key in ("keep chats help", "retention confirm", "retention keep"):
                with self.subTest(pack=path.stem, key=key):
                    self.assertIn(key, words)
                    if words[key] == en[key] and path.stem != "en":
                        self.assertIn(key, hs.UI_PENDING)


if __name__ == "__main__":
    unittest.main()
