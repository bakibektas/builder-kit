# ABOUTME: Tests the kit hub settings model and the local service that saves the settings panel's changes.
# ABOUTME: Every test works in a temporary home folder; nothing reads or writes the real user profile.
"""Settings file round trip, instruction items against the kit defaults, and the write service's limits."""

import base64
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

TRACKER = Path(__file__).resolve().parents[1] / "tracker"
KIT_GLOBAL = Path(__file__).resolve().parents[1] / "global"
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402


def snapshot(folder):
    """Return {relative path: bytes} for every file under folder."""
    out = {}
    for dirpath, _dirs, names in os.walk(folder):
        for n in names:
            p = Path(dirpath) / n
            out[str(p.relative_to(folder))] = p.read_bytes()
    return out


class Home(unittest.TestCase):
    """A temporary home with Claude Code and Codex set up from the kit's own global files."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-hub-service-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        (self.home / ".codex").mkdir()
        shutil.copy(KIT_GLOBAL / "CLAUDE.md", self.home / ".claude" / "CLAUDE.md")
        shutil.copy(KIT_GLOBAL / "AGENTS.md", self.home / ".codex" / "AGENTS.md")
        (self.home / ".claude" / "settings.json").write_text('{\n  "model": "opus",\n  "hooks": {}\n}\n', encoding="utf-8")
        (self.home / ".builder" / "projects.md").write_text(
            "# Projects\n\n## kiln-2026-01-01\n- Folder: /work/kiln\n- About: Glaze tests.\n\n## shelf-2026-02-01\n- Folder: /work/shelf\n",
            encoding="utf-8")
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        self.paths = hs.Paths(str(self.home), env, str(KIT_GLOBAL))


class TestSettingsFile(Home):
    def test_round_trip_keeps_values_and_the_users_own_lines(self):
        text = hs.default_settings_text() + "\nMy own note stays here.\n"
        self.assertEqual(hs.parse_hub_settings(text)["Dashboard"]["Time window"], "30")
        text = hs.set_section_value(text, "Dashboard", "Time window", "90")
        text = hs.set_section_value(text, "Appearance", "Mode", "dark")
        text = hs.set_section_value(text, "Appearance", "Accent", "#336699")
        parsed = hs.parse_hub_settings(text)
        self.assertEqual(parsed["Dashboard"]["Time window"], "90")
        self.assertEqual(parsed["Appearance"]["Mode"], "dark")
        self.assertEqual(parsed["Appearance"]["Accent"], "#336699")
        self.assertIn("My own note stays here.", text)
        # Writing the parsed values back gives the same values again.
        again = hs.default_settings_text()
        for sec in hs.HUB_FIELDS:
            for lab, _d, _c in hs.HUB_FIELDS[sec]:
                again = hs.set_section_value(again, sec, lab, parsed[sec][lab])
        self.assertEqual({k: v for k, v in hs.parse_hub_settings(again).items() if k != "themes"},
                         {k: v for k, v in parsed.items() if k != "themes"})

    def test_invalid_values_fall_back_and_a_theme_is_tokens(self):
        text = ("## Appearance\n- Mode: neon\n- Theme: paper\n- Accent: red;}body{x\n\n## Theme paper\n- light bg: #fafafa\n"
                "- dark accent: #ff00ff\n- font: Georgia, serif\n- light ink: </style>\n")
        s = hs.parse_hub_settings(text)
        self.assertEqual(s["Appearance"]["Mode"], "system")
        self.assertEqual(s["Appearance"]["Accent"], "theme")
        self.assertEqual(s["Appearance"]["Theme"], "paper")
        self.assertEqual(s["themes"]["paper"]["light bg"], "#fafafa")
        # A line with a value that could end the style sheet is left out.
        self.assertNotIn("light ink", s["themes"]["paper"])
        look = hs.page_theme(self.paths, s)
        self.assertEqual(look["theme"], "paper")
        self.assertIn("--kh-surface-page:#fafafa", look["theme_css"])
        self.assertIn("--kh-accent:#ff00ff", look["theme_css"])
        self.assertIn("Georgia, serif", look["theme_css"])
        self.assertNotIn("</style>", "".join(v for v in look.values() if isinstance(v, str)))

    def test_cleanup_key_changes_alone(self):
        text = (self.home / ".claude" / "settings.json").read_text(encoding="utf-8")
        self.assertIsNone(hs.retention_days(text))
        out = hs.set_retention(text, 365)
        self.assertEqual(json.loads(out), {"cleanupPeriodDays": 365, "model": "opus", "hooks": {}})
        self.assertEqual(hs.retention_days(hs.set_retention(out, 90)), 90)
        self.assertIn('"model": "opus"', hs.set_retention(out, 90))


class TestInstructionItems(Home):
    def test_items_are_default_until_changed(self):
        text = (KIT_GLOBAL / "CLAUDE.md").read_text(encoding="utf-8")
        items = hs.instruction_items(text, text)
        self.assertTrue(items)
        self.assertEqual({it["status"] for it in items}, {"default"})
        self.assertFalse(any("PERSONALIZE" in it["text"] or "Kit version" in it["text"] for it in items))
        rails = {it["rail"] for it in items}
        self.assertTrue({"reply opening", "folder check", "write rules"} <= rails)

        lang = next(it for it in items if it["key"].startswith("your language"))
        changed = hs.set_paragraph(text, lang["key"], "**Your language.** Always answer in Esperanto.")
        after = {it["key"]: it for it in hs.instruction_items(changed, text)}
        self.assertEqual(after[lang["key"]]["status"], "changed")
        self.assertEqual(sum(it["status"] == "changed" for it in after.values()), 1)

        removed = hs.set_paragraph(text, lang["key"], "")
        gone = {it["key"]: it for it in hs.instruction_items(removed, text)}
        self.assertEqual(gone[lang["key"]]["status"], "removed")
        restored = hs.set_paragraph(removed, lang["key"], lang["default"], text)
        self.assertEqual({it["status"] for it in hs.instruction_items(restored, text)}, {"default"})

        # A paragraph without bold opening words, edited near its start, still counts as the kit's paragraph, changed.
        # The kit's core has none of its own, so the test gives the kit text one.
        kit = text + "\nRespect existing user instructions and project records.\n"
        plain = next(it for it in hs.instruction_items(kit, kit) if not it["text"].startswith("**") and it["text"].startswith("Respect"))
        edited = kit.replace(plain["text"], plain["text"].replace("records.", "records. Keep replies short.", 1))
        mine = [it for it in hs.instruction_items(edited, kit) if it["status"] != "default"]
        self.assertEqual([it["status"] for it in mine], ["changed"])
        reset = hs.set_paragraph(edited, mine[0]["key"], mine[0]["default"], kit)
        self.assertEqual({it["status"] for it in hs.instruction_items(reset, kit)}, {"default"})

        added = text + "\nAlways run the tests before a commit.\n"
        extra = [it for it in hs.instruction_items(added, text) if it["status"] == "added"]
        self.assertEqual(len(extra), 1)

    def test_personalize_lines_are_read_and_set_in_the_kits_wording(self):
        text = (KIT_GLOBAL / "CLAUDE.md").read_text(encoding="utf-8")
        p = hs.personalize_values(text)
        self.assertEqual(hs.you_values(p)["name"], "Alex")
        self.assertEqual(hs.language_code(p["Language"]), "en")
        self.assertEqual(hs.language_code(p["Records language"]), "en")
        out = hs.set_personalize(text, *hs.you_line("name", "Sam"))
        out = hs.set_personalize(out, *hs.assistant_lines("claude", "helpers", "solo"))
        out = hs.set_personalize(out, "Decision review", hs.REVIEW_SELF)
        q = hs.personalize_values(out)
        self.assertEqual(hs.you_values(q)["name"], "Sam")
        self.assertEqual(hs.assistant_values("claude", q)["helpers"], "solo")
        self.assertEqual(hs.review_value(q), "self")
        # The two-line Helpers value is replaced whole and the paragraphs outside the block are untouched.
        self.assertNotIn('instead to have none.', out.split("<!-- /PERSONALIZE -->")[0])
        self.assertEqual(out.split("<!-- /PERSONALIZE -->")[1], text.split("<!-- /PERSONALIZE -->")[1])


class TestWriter(Home):
    def base(self):
        return hs.state(self.paths)["hashes"]

    def test_writes_only_the_allowed_files(self):
        w = hs.Writer(self.paths)
        before = snapshot(self.home)
        w.apply({"kind": "hub", "values": [["Dashboard", "Time window", "7"]]}, self.base())
        w.apply({"kind": "you", "field": "tone", "value": "warm and brief"}, self.base())
        w.apply({"kind": "project", "folder": "/work/shelf", "hidden": True}, self.base())
        w.apply({"kind": "retention", "days": 200}, self.base())
        after = snapshot(self.home)
        changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
        changed_outside_backups = {k for k in changed if not k.startswith(os.path.join(".builder", "backups"))}
        self.assertEqual(changed_outside_backups, {
            os.path.join(".builder", "hub-settings.md"), os.path.join(".builder", "install-answers.md"),
            os.path.join(".claude", "CLAUDE.md"), os.path.join(".codex", "AGENTS.md"),
            os.path.join(".builder", "projects.md"), os.path.join(".claude", "settings.json")})
        # Each existing file was backed up once, before its first change.
        backups = [k for k in after if k.startswith(os.path.join(".builder", "backups"))]
        self.assertEqual(len(backups), 4)
        self.assertEqual(hs.parse_hub_settings((self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8"))["Dashboard"]["Time window"], "7")
        self.assertEqual(hs.hidden_folders((self.home / ".builder" / "projects.md").read_text(encoding="utf-8")), ["/work/shelf"])
        self.assertEqual(json.loads((self.home / ".claude" / "settings.json").read_text(encoding="utf-8"))["cleanupPeriodDays"], 200)

    def test_a_count_outside_3_to_50_is_refused_and_a_count_inside_it_is_saved(self):
        w = hs.Writer(self.paths)
        before = snapshot(self.home)
        for kind, value in (("review-count", 2), ("review-count", 51), ("review-count", "ten"),
                            ("review-count", 15.5), ("review-count", True), ("review-count", ""),
                            ("lessons-count", 100)):
            with self.assertRaises(hs.Refused):
                w.apply({"kind": kind, "value": value}, self.base())
        self.assertEqual(snapshot(self.home), before)
        w.apply({"kind": "review-count", "value": 15}, self.base())
        self.assertIn("- Decision review: every 15, with a blind reviewer",
                      (self.home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8"))
        w.apply({"kind": "review", "value": "self"}, self.base())
        w.apply({"kind": "lessons-count", "value": "12"}, self.base())
        for path in (self.home / ".claude" / "CLAUDE.md", self.home / ".codex" / "AGENTS.md"):
            text = path.read_text(encoding="utf-8")
            self.assertIn("- Decision review: every 15, no blind reviewer", text)
            self.assertIn("- Lesson compaction: every 12", text)
        answers = (self.home / ".builder" / "install-answers.md").read_text(encoding="utf-8")
        self.assertIn("- Decision review: every 15, no blind reviewer", answers)
        self.assertIn("- Lesson compaction: every 12", answers)
        host = hs.state(self.paths)["hosts"][0]
        self.assertEqual((host["review_count"], host["lesson_count"], host["review"]), (15, 12, "self"))

    def test_refuses_a_file_that_changed_since_the_page_read_it(self):
        w = hs.Writer(self.paths)
        base = self.base()
        claude = self.home / ".claude" / "CLAUDE.md"
        claude.write_text(claude.read_text(encoding="utf-8") + "\nAdded in another window.\n", encoding="utf-8")
        edited = claude.read_bytes()
        with self.assertRaises(hs.Refused) as cm:
            w.apply({"kind": "you", "field": "tone", "value": "brief"}, base)
        self.assertEqual(cm.exception.status, 409)
        self.assertEqual(claude.read_bytes(), edited)
        # The Codex file named in the same change is left alone too.
        self.assertEqual((self.home / ".codex" / "AGENTS.md").read_bytes(), (KIT_GLOBAL / "AGENTS.md").read_bytes())

    def test_rail_needs_confirmation_and_unknown_kinds_are_refused(self):
        w = hs.Writer(self.paths)
        items = hs.state(self.paths)["hosts"][0]["items"]
        rail = next(it for it in items if it["rail"] == "reply opening")
        with self.assertRaises(hs.Refused) as cm:
            w.apply({"kind": "item", "host": "claude", "key": rail["key"], "text": "Open replies however you like."}, self.base())
        self.assertEqual(cm.exception.status, 428)
        w.apply({"kind": "item", "host": "claude", "key": rail["key"], "text": rail["text"] + " Keep it short.", "confirm": True}, self.base())
        after = {it["key"]: it for it in hs.state(self.paths)["hosts"][0]["items"]}
        self.assertEqual(after[rail["key"]]["status"], "changed")
        w.apply({"kind": "item", "host": "claude", "key": rail["key"], "reset": True, "confirm": True}, self.base())
        self.assertEqual(hs.state(self.paths)["hosts"][0]["items"][0]["status"], "default")
        for bad in ({"kind": "file", "path": str(self.home / "notes.txt"), "text": "x"}, {"kind": "assistant", "host": "antigravity", "field": "plan", "value": "x"}):
            with self.assertRaises(hs.Refused):
                w.apply(bad, self.base())
        self.assertFalse((self.home / "notes.txt").exists())
        self.assertFalse((self.home / ".gemini").exists())


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_a, **_k):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


class TestService(Home):
    def setUp(self):
        super().setUp()
        self.svc = hs.HubService(self.paths, lambda: "<!doctype html><html><head><meta http-equiv=\"Content-Security-Policy\" "
                                 "content=\"default-src 'none'; script-src 'nonce-x'\"></head><body>hub</body></html>", idle=60)
        self.nonce = self.svc.nonce
        self.launcher = Path(self.svc.write_launcher())
        self.thread = self.svc.start_thread()
        self.addCleanup(self.close)

    def close(self):
        self.svc.stop()
        self.thread.join(5)

    def raw(self, path, data=None, headers=None):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.svc.port, path), data=data, method="GET" if data is None else "POST")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with OPENER.open(req, timeout=10) as r:
                return r.status, r.headers, r.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            with exc:
                return exc.code, exc.headers, exc.read().decode("utf-8")

    def launch(self, nonce=None, origin="null"):
        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        if origin is not None:
            headers["Origin"] = origin
        return self.raw("/launch", ("n=" + (self.nonce if nonce is None else nonce)).encode(), headers)

    def connect(self):
        """Use the launcher's nonce like the browser does and return the Cookie header it is given."""
        status, headers, _ = self.launch()
        self.assertEqual(status, 303)
        return headers["Set-Cookie"].split(";", 1)[0]

    def call(self, path, body=None, cookie=None, origin=True, headers=None):
        h = {"Content-Type": "application/json"}
        if cookie:
            h["Cookie"] = cookie
        if origin is True and body is not None:
            h["Origin"] = self.svc.origin
        elif isinstance(origin, str):
            h["Origin"] = origin
        h.update(headers or {})
        status, _h, text = self.raw(path, None if body is None else json.dumps(body).encode(), h)
        return status, text

    def test_binds_to_loopback_only(self):
        self.assertEqual(self.svc.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.svc.origin, "http://127.0.0.1:%d" % self.svc.port)
        addresses = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)} - {"127.0.0.1"}
        for addr in sorted(addresses)[:1]:
            with self.assertRaises(OSError):
                socket.create_connection((addr, self.svc.port), timeout=2).close()

    def test_launcher_is_owner_only_and_holds_the_nonce_outside_any_url(self):
        self.assertEqual(self.launcher.parent, self.home / ".builder")
        text = self.launcher.read_text(encoding="utf-8")
        self.assertIn('method="post" action="%s/launch"' % self.svc.origin, text)
        self.assertIn('value="%s"' % self.nonce, text)
        self.assertNotIn("?", text.split('action="', 1)[1].split('"', 1)[0])
        self.assertNotIn(self.svc.session, text)
        if os.name == "posix":
            self.assertEqual(self.launcher.stat().st_mode & 0o777, 0o600)

    def test_nonce_works_once_and_the_launcher_is_then_gone(self):
        self.assertEqual(self.launch(nonce="wrong")[0], 403)
        self.assertTrue(self.launcher.exists())
        status, headers, _ = self.launch()
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/")
        cookie = headers["Set-Cookie"]
        parts = [p.strip() for p in cookie.split(";")]
        self.assertEqual(parts[0], "%s=%s" % (self.svc.cookie_name, self.svc.session))
        self.assertEqual(set(parts[1:]), {"HttpOnly", "SameSite=Lax", "Path=/"})
        self.assertNotIn("domain", cookie.lower())
        self.assertFalse(self.launcher.exists())
        status, headers, _ = self.launch()
        self.assertEqual(status, 403)
        self.assertIsNone(headers.get("Set-Cookie"))

    def test_launch_refuses_a_foreign_origin(self):
        self.assertEqual(self.launch(origin="http://evil.example")[0], 403)
        self.assertEqual(self.launch(origin=None)[0], 303)

    def test_launcher_is_removed_when_the_service_stops(self):
        self.close()
        self.assertFalse(self.thread.is_alive())
        self.assertFalse(self.launcher.exists())

    def test_page_requires_a_session_and_refuses_frames(self):
        status, page = self.call("/")
        self.assertEqual(status, 403)
        self.assertNotIn("<body>hub</body>", page)
        status, headers, page = self.raw("/", headers={"Cookie": self.connect()})
        self.assertEqual(status, 200)
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertEqual(headers["Content-Security-Policy"], "frame-ancestors 'none'")
        self.assertIn('<meta name="kit-service" content="cookie">', page)
        self.assertIn("connect-src 'self'", page)
        self.assertNotIn(self.svc.session, page)
        self.assertNotIn(self.nonce, page)

    def test_connection_reads_have_a_deadline(self):
        self.assertGreater(self.svc.server.RequestHandlerClass.timeout or 0, 0)
        self.assertLessEqual(self.svc.server.RequestHandlerClass.timeout, 10)

    def test_browser_opens_the_authenticated_hub_from_its_local_launcher(self):
        from test_settings_rows import find_browser

        browser = find_browser()
        if not browser:
            if os.environ.get("KIT_REQUIRE_BROWSER") == "1":
                self.fail("The release checks need Chrome, Chromium or Edge.")
            self.skipTest("no Chrome, Chromium or Edge here to open the launcher")
        page = subprocess.run([browser, "--headless=new", "--no-first-run", "--disable-extensions",
                               "--user-data-dir=" + str(self.home / "browser"), "--dump-dom", self.launcher.as_uri()],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertIn('name="kit-service" content="cookie"', page.stdout, page.stderr[-2000:])

    def test_failed_multi_file_request_restores_originals_and_returns_json(self):
        cookie = self.connect()
        claude = self.home / ".claude" / "CLAUDE.md"
        codex = self.home / ".codex" / "AGENTS.md"
        originals = {p: p.read_bytes() for p in (claude, codex)}
        write = hs.atomic_write_text

        def fail_second(path, text):
            if Path(path) == codex:
                raise OSError("Locked")
            return write(path, text)

        change = {"change": {"kind": "review-count", "value": "12"}, "base": hs.state(self.paths)["hashes"]}
        with mock.patch.object(hs, "atomic_write_text", side_effect=fail_second), mock.patch.object(hs.hub_kit, "record_write") as approve:
            status, body = self.call("/api/change", change, cookie=cookie)
        self.assertEqual(status, 500, body)
        self.assertIn("Locked", json.loads(body)["error"])
        approve.assert_not_called()
        self.assertEqual({p: p.read_bytes() for p in originals}, originals)

    def test_last_look_conflict_rolls_back_without_overwriting_the_other_edit(self):
        w = hs.Writer(self.paths)
        claude = self.home / ".claude" / "CLAUDE.md"
        codex = self.home / ".codex" / "AGENTS.md"
        original = claude.read_bytes()
        write = hs.atomic_write_text

        def write_then_edit(path, text):
            write(path, text)
            if Path(path) == claude and isinstance(text, str):
                codex.write_bytes(b"An edit by the owner")

        base = hs.state(self.paths)["hashes"]
        with mock.patch.object(hs, "atomic_write_text", side_effect=write_then_edit):
            with self.assertRaises(hs.Refused) as exc:
                w.apply({"kind": "review-count", "value": "12"}, base)
        self.assertEqual(exc.exception.status, 409)
        self.assertEqual(claude.read_bytes(), original)
        self.assertEqual(codex.read_bytes(), b"An edit by the owner")

    def test_malformed_change_returns_a_json_error(self):
        cookie = self.connect()
        for change in ({"kind": "review-count", "value": "²"}, {"kind": "retention", "days": None},
                       {"kind": "hub", "values": [["Dashboard"]]}):
            with self.subTest(change=change):
                status, body = self.call("/api/change", {"change": change, "base": hs.state(self.paths)["hashes"]}, cookie=cookie)
                self.assertEqual(status, 400, body)
                self.assertTrue(json.loads(body)["error"])

    def test_feedback_http_limit_accepts_full_size_images_without_overwrites(self):
        cookie = self.connect()
        self.svc.writer.opener = lambda _folder: None
        prefix = b"\x89PNG\r\n\x1a\n"
        first = prefix + b"a" * (5 * 1024 * 1024 - len(prefix))
        second = prefix + b"b"
        images = [{"name": "image.png", "data": base64.b64encode(data).decode()} for data in (first, second)]
        change = {"kind": "feedback-images", "title": "Same title", "files": images}
        status, body = self.call("/api/feedback", {"change": change}, cookie=cookie)
        self.assertEqual(status, 200, body)
        feedback = json.loads(body)["info"]["feedback"]
        folder = Path(feedback["folder"])
        self.assertEqual([(folder / name).read_bytes() for name in feedback["files"]], [first, second])
        status, body = self.call("/api/feedback", {"change": change}, cookie=cookie)
        self.assertEqual(status, 200, body)
        self.assertNotEqual(json.loads(body)["info"]["feedback"]["folder"], str(folder))
        client = http.client.HTTPConnection("127.0.0.1", self.svc.port, timeout=10)
        try:
            client.request("POST", "/api/change", headers={"Content-Length": str(hs.MAX_BODY + 1)})
            with client.getresponse() as response:
                self.assertEqual(response.status, 413, response.read())
        finally:
            client.close()

    def test_reads_and_writes_are_refused_without_the_right_cookie_and_origin(self):
        cookie = self.connect()
        wrong = "%s=%s" % (self.svc.cookie_name, "x" * len(self.svc.session))
        change = {"change": {"kind": "cache"}, "base": hs.state(self.paths)["hashes"]}
        self.assertEqual(self.call("/api/state")[0], 403)
        self.assertEqual(self.call("/api/state", cookie=wrong)[0], 403)
        self.assertEqual(self.call("/api/state", cookie=cookie, origin="http://evil.example")[0], 403)
        self.assertEqual(self.call("/api/state", cookie=cookie, headers={"Host": "evil.example:%d" % self.svc.port})[0], 403)
        self.assertEqual(self.call("/api/state", cookie=cookie, headers={"Host": "localhost:%d" % self.svc.port})[0], 403)
        for kwargs in ({}, {"cookie": wrong}, {"cookie": cookie, "origin": "http://evil.example"}, {"cookie": cookie, "origin": None},
                       {"cookie": cookie, "origin": "null"}, {"cookie": cookie, "origin": "http://localhost:%d" % self.svc.port},
                       {"cookie": cookie, "headers": {"Host": "evil.example:%d" % self.svc.port}}):
            status, _ = self.call("/api/change", change, **kwargs)
            self.assertEqual(status, 403, kwargs)
            status, _ = self.call("/api/stop", {}, **kwargs)
            self.assertEqual(status, 403, kwargs)
        self.assertFalse((self.home / ".builder" / "hub-settings.md").exists())
        self.assertTrue(self.thread.is_alive())

    def test_changes_save_through_the_service_with_the_cookie(self):
        cookie = self.connect()
        status, body = self.call("/api/state", cookie=cookie)
        self.assertEqual(status, 200, body)
        st = json.loads(body)
        self.assertEqual([h["key"] for h in st["hosts"]], ["claude", "codex"])
        status, body = self.call("/api/change", {"change": {"kind": "hub", "values": [["Appearance", "Mode", "dark"]]}, "base": st["hashes"]},
                                 cookie=cookie)
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["state"]["settings"]["Appearance"]["Mode"], "dark")
        # A second change made with the old hashes is refused: the file changed since that page read it.
        status, body = self.call("/api/change", {"change": {"kind": "hub", "values": [["Appearance", "Mode", "light"]]}, "base": st["hashes"]},
                                 cookie=cookie)
        self.assertEqual(status, 409, body)
        status, _ = self.call("/api/stop", {}, cookie=cookie)
        self.assertEqual(status, 200)
        self.thread.join(5)
        self.assertFalse(self.thread.is_alive())


class TestServeCommand(Home):
    """trail.py serve, run without a browser and with the service loop stubbed so the test does not wait."""

    def test_prints_no_secret_and_cleans_up(self):
        import contextlib
        import io
        from unittest import mock
        import trail
        (self.home / ".builder" / "kit-hub.html").write_text(trail.PAGE_MARK + "\n<html><head></head><body>hub</body></html>",
                                                              encoding="utf-8")
        seen = {}

        def fake_serve(svc):
            seen["svc"] = svc
            seen["launcher"] = svc.launcher
            seen["exists"] = os.path.isfile(svc.launcher)
        out = io.StringIO()
        with mock.patch.object(trail, "HOME", str(self.home)), mock.patch.dict(os.environ, {"BUILDER_PROJECTS_LIST": str(self.paths.projects)}), \
                mock.patch.object(hs.HubService, "serve", fake_serve), mock.patch.object(trail, "open_hub_window") as opened, \
                contextlib.redirect_stdout(out):
            self.assertEqual(trail.hub_path(), str(self.home / ".builder" / "kit-hub.html"))
            trail.mode_serve(1, open_browser=True)
        svc, text = seen["svc"], out.getvalue()
        self.assertTrue(seen["exists"])
        self.assertIn(seen["launcher"], text)
        self.assertNotIn(svc.session, text)
        self.assertNotIn(svc.nonce, text)
        # The browser is given the launcher file, which holds the nonce, never an address with a secret in it.
        url = opened.call_args[0][0]
        self.assertTrue(url.startswith("file:"), url)
        self.assertNotIn("?", url)
        self.assertNotIn(svc.session, url)
        self.assertNotIn(svc.nonce, url)
        self.assertFalse(os.path.exists(seen["launcher"]))


class TestOperatingSystem(unittest.TestCase):
    """The feedback email's os line names the operating system and its version, as the send-feedback skill does."""

    def test_os_names_the_system_and_its_version(self):
        import contextlib
        from unittest import mock
        cases = [("Windows", {"release": "11"}, "Windows 11"), ("Darwin", {"mac_ver": ("15.1.2", ("", "", ""), "")}, "macOS 15"),
                 ("Linux", {"freedesktop_os_release": {"NAME": "Ubuntu", "VERSION_ID": "24.04"}}, "Linux (Ubuntu 24.04)"),
                 ("Linux", {"freedesktop_os_release": OSError("no os-release")}, "Linux"), ("", {}, "unknown")]
        for system, calls, want in cases:
            with self.subTest(want=want), contextlib.ExitStack() as stack:
                stack.enter_context(mock.patch.object(hs.platform, "system", return_value=system))
                for name, value in calls.items():
                    how = {"side_effect": value} if isinstance(value, Exception) else {"return_value": value}
                    stack.enter_context(mock.patch.object(hs.platform, name, **how))
                self.assertEqual(hs.os_name(), want)

    def test_the_state_carries_it(self):
        home = Path(tempfile.mkdtemp(prefix="builder-hub-os-"))
        self.addCleanup(shutil.rmtree, home, True)
        self.assertEqual(hs.state(hs.Paths(str(home), {"HOME": str(home)}, str(KIT_GLOBAL)))["os"], hs.os_name())


if __name__ == "__main__":
    unittest.main()
