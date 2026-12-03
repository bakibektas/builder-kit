# ABOUTME: Tests that trail.py serve opens the hub in an Edge or Chrome app window, else in the default browser.
# ABOUTME: Also tests the translated page a browser without the hub's sign-in is shown instead of a JSON refusal.

import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from test_hub_scripts import set_interface, ui_text
from test_hub_service import OPENER, Home

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tracker"))
import hub_service as hs  # noqa: E402
import hub_theme  # noqa: E402
import trail  # noqa: E402

URL = "file:///C:/Users/someone/.builder/kit-hub-launch-5000.html"
FLAGS = ["--app=" + URL, "--window-size=1280,860"]
# Flags that would change which profile or settings the person's browser uses.
PROFILE_FLAGS = ("--user-data-dir", "--profile-directory", "--profile", "--incognito", "--inprivate", "--guest",
                 "--no-first-run", "--disable", "--enable", "--kiosk")
PAGE_KEYS = ("hub elsewhere title", "hub elsewhere text", "hub elsewhere why", "launch used title", "launch used text",
             "hub elsewhere text no shortcut", "launch used text no shortcut")


def stand_in(*present):
    """A stand-in for os.path.exists that knows only the given paths."""
    known = {os.path.normcase(p) for p in present}
    return lambda p: os.path.normcase(p) in known


def which_of(*present):
    """A stand-in for shutil.which that finds only the given program names, under /usr/bin."""
    return lambda name: "/usr/bin/" + name if name in present else None


WIN_ENV = {"ProgramFiles": r"C:\Program Files", "ProgramFiles(x86)": r"C:\Program Files (x86)",
           "LOCALAPPDATA": r"C:\Users\someone\AppData\Local"}


def win(base, *parts):
    return os.path.join(WIN_ENV[base], *parts)


EDGE_X86 = win("ProgramFiles(x86)", "Microsoft", "Edge", "Application", "msedge.exe")
CHROME_PF = win("ProgramFiles", "Google", "Chrome", "Application", "chrome.exe")
CHROME_LOCAL = win("LOCALAPPDATA", "Google", "Chrome", "Application", "chrome.exe")


class TestBrowserChoice(unittest.TestCase):
    def test_the_table_prefers_edge_on_windows_and_chrome_elsewhere(self):
        self.assertIn("msedge.exe", trail.APP_BROWSERS["windows"][0])
        self.assertIn("chrome.exe", trail.APP_BROWSERS["windows"][1])
        self.assertEqual(trail.APP_BROWSERS["mac"], ("Google Chrome.app", "Microsoft Edge.app"))
        self.assertEqual(trail.APP_BROWSERS["linux"], ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"))

    def test_windows_finds_edge_before_chrome_in_any_program_folder(self):
        found = trail.app_browser("windows", env=WIN_ENV, exists=stand_in(EDGE_X86, CHROME_PF))
        self.assertEqual(found, EDGE_X86)

    def test_windows_finds_chrome_in_the_users_local_app_data(self):
        self.assertEqual(trail.app_browser("windows", env=WIN_ENV, exists=stand_in(CHROME_LOCAL)), CHROME_LOCAL)

    def test_windows_without_either_browser_or_its_folders_finds_none(self):
        self.assertIsNone(trail.app_browser("windows", env=WIN_ENV, exists=stand_in()))
        self.assertIsNone(trail.app_browser("windows", env={}, exists=lambda p: True))

    def test_mac_prefers_chrome_and_looks_in_the_users_applications_too(self):
        home = "/Users/someone"
        chrome = os.path.join("/Applications", "Google Chrome.app")
        both = stand_in(os.path.join("/Applications", "Microsoft Edge.app"), chrome)
        self.assertEqual(trail.app_browser("mac", home=home, exists=both), chrome)
        own = os.path.join(home, "Applications", "Microsoft Edge.app")
        self.assertEqual(trail.app_browser("mac", home=home, exists=stand_in(own)), own)
        self.assertIsNone(trail.app_browser("mac", home=home, exists=stand_in()))

    def test_linux_looks_on_the_path_in_table_order(self):
        self.assertEqual(trail.app_browser("linux", which=which_of("microsoft-edge", "google-chrome")), "/usr/bin/google-chrome")
        self.assertEqual(trail.app_browser("linux", which=which_of("chromium-browser")), "/usr/bin/chromium-browser")
        self.assertIsNone(trail.app_browser("linux", which=which_of()))


class TestCommandLine(unittest.TestCase):
    def test_each_platform_passes_only_the_app_address_and_a_window_size(self):
        cases = [("windows", EDGE_X86, [EDGE_X86] + FLAGS),
                 ("mac", "/Applications/Google Chrome.app", ["open", "-na", "/Applications/Google Chrome.app", "--args"] + FLAGS),
                 ("linux", "/usr/bin/chromium", ["/usr/bin/chromium"] + FLAGS)]
        for kind, browser, want in cases:
            with self.subTest(kind=kind):
                cmd = trail.app_window_command(browser, URL, kind)
                self.assertEqual(cmd, want)
                for arg in cmd:
                    self.assertFalse(arg.startswith(PROFILE_FLAGS), arg)


class TestOpenWindow(unittest.TestCase):
    def opened(self, kind, browser, popen=None, run=None):
        """Call open_hub_window on kind with browser found (or None); return (Popen mock, run mock, webbrowser mock)."""
        popen = popen or mock.Mock()
        run = run or mock.Mock(return_value=subprocess.CompletedProcess([], 0))
        with mock.patch.object(trail, "system_kind", return_value=kind), \
                mock.patch.object(trail, "app_browser", return_value=browser) as found, \
                mock.patch.object(trail.subprocess, "Popen", popen), mock.patch.object(trail.subprocess, "run", run), \
                mock.patch("webbrowser.open") as default:
            trail.open_hub_window(URL)
        found.assert_called_once_with(kind)
        return popen, run, default

    def test_windows_starts_edge_detached_without_a_console(self):
        popen, _run, default = self.opened("windows", EDGE_X86)
        default.assert_not_called()
        (cmd,), options = popen.call_args
        self.assertEqual(cmd, [EDGE_X86] + FLAGS)
        flags = options["creationflags"]
        self.assertTrue(flags & 0x00000008, "DETACHED_PROCESS")
        self.assertTrue(flags & 0x00000200, "CREATE_NEW_PROCESS_GROUP")
        for stream in ("stdin", "stdout", "stderr"):
            self.assertEqual(options[stream], subprocess.DEVNULL)
        self.assertNotIn("start_new_session", options)

    def test_linux_starts_the_browser_in_its_own_session(self):
        popen, _run, default = self.opened("linux", "/usr/bin/google-chrome")
        default.assert_not_called()
        (cmd,), options = popen.call_args
        self.assertEqual(cmd, ["/usr/bin/google-chrome"] + FLAGS)
        self.assertTrue(options["start_new_session"])
        self.assertNotIn("creationflags", options)

    def test_mac_hands_the_window_to_open(self):
        popen, run, default = self.opened("mac", "/Applications/Google Chrome.app")
        default.assert_not_called()
        popen.assert_not_called()
        self.assertEqual(run.call_args[0][0], ["open", "-na", "/Applications/Google Chrome.app", "--args"] + FLAGS)

    def test_no_browser_found_opens_the_default_browser(self):
        popen, _run, default = self.opened("windows", None)
        popen.assert_not_called()
        default.assert_called_once_with(URL)

    def test_a_refused_start_falls_back_to_the_default_browser(self):
        for kind, popen, run in (("windows", mock.Mock(side_effect=OSError("refused")), None),
                                 ("linux", mock.Mock(side_effect=PermissionError("no")), None),
                                 ("mac", None, mock.Mock(side_effect=subprocess.CalledProcessError(1, "open")))):
            with self.subTest(kind=kind):
                _p, _r, default = self.opened(kind, "/some/browser", popen=popen, run=run)
                default.assert_called_once_with(URL)

    def test_an_error_while_looking_falls_back_to_the_default_browser(self):
        with mock.patch.object(trail, "app_browser", side_effect=RuntimeError("odd")), \
                mock.patch.object(trail.subprocess, "Popen") as popen, mock.patch("webbrowser.open") as default:
            trail.open_hub_window(URL)
        popen.assert_not_called()
        default.assert_called_once_with(URL)


class ServicePage(Home):
    """A running service whose refusal texts come from refusal(); a test sets self.texts before calling. The installer
    recorded a Kit hub shortcut unless a test calls forget_shortcut()."""

    def setUp(self):
        super().setUp()
        self.texts = None
        shortcut = Path(self.paths.builder).parent / "Kit hub.lnk"
        shortcut.write_text("shortcut", encoding="utf-8")
        self.manifest = Path(self.paths.builder) / hs.hub_kit.MANIFEST_NAME
        self.manifest.write_text(json.dumps({"shortcut": {"path": str(shortcut), "host": "claude"}}), encoding="utf-8")
        self.svc = hs.HubService(self.paths, lambda: "<!doctype html><html><body>hub</body></html>", idle=60,
                                 refusal=lambda: self.texts() if callable(self.texts) else self.texts)
        self.thread = self.svc.start_thread()
        self.addCleanup(self.close)

    def close(self):
        self.svc.stop()
        self.thread.join(5)

    def get(self, path, data=None, headers=None):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.svc.port, path), data=data,
                                     method="GET" if data is None else "POST")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with OPENER.open(req, timeout=10) as r:
                return r.status, r.headers, r.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.code, exc.headers, exc.read().decode("utf-8")


class TestRefusalPage(ServicePage):
    def assert_page(self, status, headers, page, lang, direction):
        self.assertEqual(status, 403)
        self.assertEqual(headers["Content-Type"], "text/html; charset=utf-8")
        self.assertEqual(headers["Content-Security-Policy"], "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn('<html lang="%s" dir="%s">' % (lang, direction), page)
        self.assertNotIn("<script", page.lower())
        self.assertIn("prefers-color-scheme: dark", page)
        self.assertNotIn("hub</body>", page)
        # The kit's logo stands above the message, inline, as decoration only.
        self.assertRegex(page, r'<svg [^>]*aria-hidden="true"')
        self.assertIn("M6 2H18V38H32", page)
        self.assertNotIn("<title>baki.io", page)
        self.assertIn("place-items: center", page)

    def test_no_cookie_gives_the_page_in_turkish(self):
        self.texts = trail.refusal_texts("tr")
        status, headers, page = self.get("/")
        self.assert_page(status, headers, page, "tr", "ltr")
        for key in ("hub elsewhere title", "hub elsewhere text", "hub elsewhere why"):
            self.assertIn(ui_text("tr", key).replace("'", "&#x27;"), page)

    def test_no_cookie_gives_the_page_right_to_left_in_arabic(self):
        self.texts = trail.refusal_texts("ar")
        status, headers, page = self.get("/")
        self.assert_page(status, headers, page, "ar", "rtl")
        self.assertIn(ui_text("ar", "hub elsewhere title"), page)

    def test_a_failing_or_missing_language_gives_the_english_page(self):
        def broken():
            raise RuntimeError("no packs")
        for texts in (None, broken, ("tr", "ltr", {"hub elsewhere title": "only one"})):
            with self.subTest(texts=texts):
                self.texts = texts
                status, headers, page = self.get("/")
                self.assert_page(status, headers, page, "en", "ltr")
                self.assertIn("This hub is open in another browser", page)
                self.assertIn("use the Kit hub shortcut again", page)
                self.assertIn("This is a security measure", page)

    def test_the_texts_are_escaped(self):
        words = dict(hs.REFUSAL_EN, **{"hub elsewhere title": "<b>bold</b> & more"})
        self.texts = ("en", "ltr", words)
        _status, _headers, page = self.get("/")
        self.assertIn("&lt;b&gt;bold&lt;/b&gt; &amp; more", page)
        self.assertNotIn("<b>bold", page)

    def test_api_and_files_keep_their_json_refusal(self):
        self.texts = trail.refusal_texts("tr")
        for path in ("/api/state", "/api/changes", "/files/kiln/notes.md"):
            with self.subTest(path=path):
                status, headers, body = self.get(path)
                self.assertEqual(status, 403)
                self.assertTrue(headers["Content-Type"].startswith("application/json"), headers["Content-Type"])
                self.assertIn("error", json.loads(body))

    def test_a_used_launch_link_gives_a_page_in_the_language(self):
        self.texts = trail.refusal_texts("ar")
        status, headers, page = self.get("/launch", b"n=wrong", {"Content-Type": "application/x-www-form-urlencoded",
                                                                  "Origin": "null"})
        self.assert_page(status, headers, page, "ar", "rtl")
        self.assertIn(ui_text("ar", "launch used title"), page)
        self.assertIn(ui_text("ar", "launch used text"), page)
        self.assertIsNone(headers.get("Set-Cookie"))

    def forget_shortcut(self):
        self.manifest.write_text(json.dumps({"launcher": {"host": "claude"}}), encoding="utf-8")

    def test_without_a_shortcut_the_page_asks_for_the_assistant(self):
        self.forget_shortcut()
        self.texts = trail.refusal_texts("tr")
        status, headers, page = self.get("/")
        self.assert_page(status, headers, page, "tr", "ltr")
        self.assertIn(ui_text("tr", "hub elsewhere text no shortcut"), page)
        self.assertNotIn(ui_text("tr", "hub elsewhere text"), page)
        status, headers, page = self.get("/launch", b"n=wrong", {"Content-Type": "application/x-www-form-urlencoded",
                                                                  "Origin": "null"})
        self.assertIn(ui_text("tr", "launch used text no shortcut"), page)

    def test_a_shortcut_that_was_removed_counts_as_none(self):
        os.remove(json.loads(self.manifest.read_text(encoding="utf-8"))["shortcut"]["path"])
        self.assertFalse(hs.shortcut_recorded(self.paths))
        self.texts = trail.refusal_texts("en")
        _status, _headers, page = self.get("/")
        self.assertIn("ask your assistant to open the Kit hub", page)

    def test_the_page_uses_the_hub_logo_and_fonts(self):
        page = hs.refusal_page("hub elsewhere")
        # The logo's b follows the text colour and its dot the accent, as in the hub's header.
        self.assertIn('svg [data-kh=dot] { fill: var(--mark); }', page)
        self.assertIn('data-kh="dot"', page)
        theme = hub_theme.resolve(hub_theme.tokens_of(hub_theme.kit_default()[0]), "light")
        self.assertIn(theme["--kh-font-text"], page)
        self.assertIn(theme["--kh-font-display"], page)
        self.assertNotIn("system-ui", page)


class TestRefusalTexts(unittest.TestCase):
    def test_every_pack_translates_the_page(self):
        english = {k: ui_text("en", k) for k in PAGE_KEYS}
        self.assertEqual(english, hs.REFUSAL_EN)
        for k in PAGE_KEYS:
            self.assertNotIn(k, hs.UI_PENDING)
        folder = ROOT / "languages" / "interface"
        codes = sorted(p.stem for p in folder.glob("*.md") if p.stem != "en")
        self.assertEqual(len(codes), 20)
        for code in codes:
            for k in PAGE_KEYS:
                with self.subTest(code=code, key=k):
                    self.assertNotEqual(ui_text(code, k), english[k])

    def test_texts_carry_the_language_and_its_direction(self):
        lang, direction, words = trail.refusal_texts("ar")
        self.assertEqual((lang, direction), ("ar", "rtl"))
        self.assertEqual(set(words), set(PAGE_KEYS))
        self.assertEqual(words["hub elsewhere why"], ui_text("ar", "hub elsewhere why"))
        self.assertEqual(trail.refusal_texts("en"), ("en", "ltr", hs.REFUSAL_EN))


class TestServeOpensTheWindow(Home):
    """trail.py serve with the service loop stubbed: it opens the launcher through open_hub_window and hands the service
    texts in the hub's interface language."""

    def test_serve_opens_the_launcher_in_an_app_window_and_passes_the_refusal_texts(self):
        (self.home / ".builder" / "kit-hub.html").write_text(trail.PAGE_MARK + "\n<html><head></head><body>hub</body></html>",
                                                              encoding="utf-8")
        set_interface(self.home, "ar")
        seen = {}

        def fake_serve(svc):
            seen["launcher"] = svc.launcher
            seen["texts"] = svc.refusal()
        with mock.patch.object(trail, "HOME", str(self.home)), \
                mock.patch.dict(os.environ, {"BUILDER_PROJECTS_LIST": str(self.paths.projects)}), \
                mock.patch.object(hs.HubService, "serve", fake_serve), mock.patch.object(trail, "open_hub_window") as opened, \
                mock.patch("webbrowser.open") as default, contextlib.redirect_stdout(io.StringIO()):
            trail.mode_serve(1, open_browser=True)
        default.assert_not_called()
        url = opened.call_args[0][0]
        self.assertEqual(url, trail.file_url(seen["launcher"]))
        lang, direction, words = seen["texts"]
        self.assertEqual((lang, direction), ("ar", "rtl"))
        self.assertEqual(words["hub elsewhere title"], ui_text("ar", "hub elsewhere title"))


if __name__ == "__main__":
    unittest.main()
