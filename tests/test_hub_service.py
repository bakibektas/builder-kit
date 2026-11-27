# ABOUTME: Tests the kit hub settings model and the local service that saves the settings panel's changes.
# ABOUTME: Every test works in a temporary home folder; nothing reads or writes the real user profile.
"""Settings file round trip, instruction items against the kit defaults, and the write service's limits."""

import json
import os
import shutil
import socket
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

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
        self.assertEqual(s["themes"]["paper"]["light ink"], hs.THEME_QUIET["light ink"])
        css = hs.hub_theme_css(s)
        self.assertIn("--bg:#fafafa", css)
        self.assertIn("--accent:#ff00ff", css)
        self.assertIn("Georgia, serif", css)
        self.assertNotIn("</style>", css)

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
        plain = next(it for it in items if not it["text"].startswith("**") and it["text"].startswith("Respect"))
        edited = text.replace(plain["text"], plain["text"].replace("records.", "records. Keep replies short.", 1))
        mine = [it for it in hs.instruction_items(edited, text) if it["status"] != "default"]
        self.assertEqual([it["status"] for it in mine], ["changed"])
        reset = hs.set_paragraph(edited, mine[0]["key"], mine[0]["default"], text)
        self.assertEqual({it["status"] for it in hs.instruction_items(reset, text)}, {"default"})

        added = text + "\nAlways run the tests before a commit.\n"
        extra = [it for it in hs.instruction_items(added, text) if it["status"] == "added"]
        self.assertEqual(len(extra), 1)

    def test_personalize_lines_are_read_and_set_in_the_kits_wording(self):
        text = (KIT_GLOBAL / "CLAUDE.md").read_text(encoding="utf-8")
        p = hs.personalize_values(text)
        self.assertEqual(hs.you_values(p)["name"], "Alex")
        self.assertIn("docs/RESEARCH.md", p["Records"])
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
            os.path.join(".builder", "hub-settings.md"), os.path.join(".claude", "CLAUDE.md"), os.path.join(".codex", "AGENTS.md"),
            os.path.join(".builder", "projects.md"), os.path.join(".claude", "settings.json")})
        # Each existing file was backed up once, before its first change.
        backups = [k for k in after if k.startswith(os.path.join(".builder", "backups"))]
        self.assertEqual(len(backups), 4)
        self.assertEqual(hs.parse_hub_settings((self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8"))["Dashboard"]["Time window"], "7")
        self.assertEqual(hs.hidden_folders((self.home / ".builder" / "projects.md").read_text(encoding="utf-8")), ["/work/shelf"])
        self.assertEqual(json.loads((self.home / ".claude" / "settings.json").read_text(encoding="utf-8"))["cleanupPeriodDays"], 200)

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


class TestService(Home):
    def setUp(self):
        super().setUp()
        self.svc = hs.HubService(self.paths, lambda: "<!doctype html><html><head><meta http-equiv=\"Content-Security-Policy\" "
                                 "content=\"default-src 'none'; script-src 'nonce-x'\"></head><body>hub</body></html>", idle=60)
        self.thread = self.svc.start_thread()
        self.addCleanup(self.close)

    def close(self):
        self.svc.stop()
        self.thread.join(5)

    def call(self, path, body=None, token=True, headers=None):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.svc.port, path), data=None if body is None else json.dumps(body).encode(),
                                     method="GET" if body is None else "POST")
        if token:
            req.add_header("X-Kit-Token", self.svc.token if token is True else token)
        req.add_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8")

    def test_binds_to_loopback_only(self):
        self.assertEqual(self.svc.server.server_address[0], "127.0.0.1")
        self.assertTrue(self.svc.url.startswith("http://127.0.0.1:%d/?t=" % self.svc.port))
        addresses = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)} - {"127.0.0.1"}
        for addr in sorted(addresses)[:1]:
            with self.assertRaises(OSError):
                socket.create_connection((addr, self.svc.port), timeout=2).close()

    def test_rejects_a_wrong_token_and_a_foreign_origin(self):
        self.assertEqual(self.call("/api/state", token=False)[0], 403)
        self.assertEqual(self.call("/api/state", token="not-the-token")[0], 403)
        self.assertEqual(self.call("/?t=wrong", token=False)[0], 403)
        status, _ = self.call("/api/change", {"change": {"kind": "cache"}, "base": {}}, token="not-the-token")
        self.assertEqual(status, 403)
        self.assertFalse((self.home / ".builder" / "hub-settings.md").exists())
        status, _ = self.call("/api/state", headers={"Origin": "http://evil.example"})
        self.assertEqual(status, 403)
        status, _ = self.call("/api/state", headers={"Host": "evil.example:%d" % self.svc.port})
        self.assertEqual(status, 403)

    def test_page_gets_the_token_and_changes_save_through_the_service(self):
        status, page = self.call("/?t=" + self.svc.token, token=False)
        self.assertEqual(status, 200)
        self.assertIn('<meta name="kit-service" content="%s">' % self.svc.token, page)
        self.assertIn("connect-src 'self'", page)
        status, body = self.call("/api/state")
        st = json.loads(body)
        self.assertEqual([h["key"] for h in st["hosts"]], ["claude", "codex"])
        status, body = self.call("/api/change", {"change": {"kind": "hub", "values": [["Appearance", "Mode", "dark"]]}, "base": st["hashes"]})
        self.assertEqual(status, 200, body)
        self.assertEqual(json.loads(body)["state"]["settings"]["Appearance"]["Mode"], "dark")
        # A second change made with the old hashes is refused: the file changed since that page read it.
        status, body = self.call("/api/change", {"change": {"kind": "hub", "values": [["Appearance", "Mode", "light"]]}, "base": st["hashes"]})
        self.assertEqual(status, 409, body)
        status, _ = self.call("/api/stop", {})
        self.assertEqual(status, 200)
        self.thread.join(5)
        self.assertFalse(self.thread.is_alive())


if __name__ == "__main__":
    unittest.main()
