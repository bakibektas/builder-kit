# ABOUTME: Tests the hub's direct saves that replaced copy-to-assistant texts, and the readable-text floor of themes.
# ABOUTME: Covers the logo upload, the name toggle, Projects to show, the remembered view, the theme check and pack fallbacks.
"""Every test works in a temporary home folder; nothing reads or writes the real user profile."""

import base64
import json
import shutil
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from test_language_tracker import load_tracker

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
KIT_GLOBAL = ROOT / "global"
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402
import hub_theme as ht  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8" onload="alert(1)"><script>alert(2)</script>'
       '<image href="https://example.com/x.png"/><rect width="8" height="8" fill="#336699"/></svg>')


def b64(data):
    return base64.b64encode(data if isinstance(data, bytes) else data.encode("utf-8")).decode("ascii")


class Home(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-hub-fixround-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        shutil.copy(KIT_GLOBAL / "CLAUDE.md", self.home / ".claude" / "CLAUDE.md")
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        self.paths = hs.Paths(str(self.home), env, str(KIT_GLOBAL))

    def apply(self, change, info=None):
        return hs.Writer(self.paths).apply(change, hs.state(self.paths)["hashes"], info)

    def settings(self):
        return hs.parse_hub_settings((self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8"))

    def brand(self, name):
        return self.home / ".builder" / "brand" / name


class TestSettingsFields(Home):
    def test_projects_to_show_defaults_to_all_and_the_old_line_is_ignored(self):
        self.assertEqual(hs.parse_hub_settings("")["Dashboard"]["Projects to show"], "all")
        old = "## Dashboard\n\n- Show inactive: no\n- Default view: last project\n"
        parsed = hs.parse_hub_settings(old)
        self.assertEqual(parsed["Dashboard"]["Projects to show"], "all")
        self.assertNotIn("Default view", parsed["Dashboard"])
        self.assertNotIn("Show inactive", parsed["Dashboard"])
        self.assertEqual(hs.parse_hub_settings("## Dashboard\n- Projects to show: active\n")["Dashboard"]["Projects to show"], "active")
        self.assertNotIn("Default view", hs.default_settings_text())

    def test_show_name_is_saved_and_one_of_logo_or_name_stays_on(self):
        self.apply({"kind": "hub", "values": [["Appearance", "Show name", "no"]]})
        self.assertEqual(self.settings()["Appearance"]["Show name"], "no")
        with self.assertRaises(hs.Refused):
            self.apply({"kind": "hub", "values": [["Appearance", "Show logo", "no"]]})
        self.assertEqual(self.settings()["Appearance"]["Show logo"], "yes")
        self.apply({"kind": "hub", "values": [["Appearance", "Show name", "yes"], ["Appearance", "Show logo", "no"]]})
        s = self.settings()["Appearance"]
        self.assertEqual((s["Show logo"], s["Show name"]), ("no", "yes"))

    def test_the_last_view_is_kept_and_a_strange_value_is_refused(self):
        self.apply({"kind": "hub", "values": [["Dashboard", "Last view", "project/kiln-2026-01-01/decisions/trail"]]})
        self.assertEqual(self.settings()["Dashboard"]["Last view"], "project/kiln-2026-01-01/decisions/trail")
        for bad in ("<script>", "project/a b\nc", "x" * 300):
            with self.assertRaises(hs.Refused):
                self.apply({"kind": "hub", "values": [["Dashboard", "Last view", bad]]})


class TestLogoUpload(Home):
    def test_an_svg_is_cleaned_saved_and_chosen(self):
        info = {}
        self.apply({"kind": "logo", "name": "mark.svg", "data": b64(SVG)}, info)
        saved = self.brand("logo.svg").read_text(encoding="utf-8")
        for gone in ("onload", "<script", "example.com"):
            self.assertNotIn(gone, saved)
        self.assertIn("<rect", saved)
        self.assertEqual(self.settings()["Appearance"]["Logo"], "brand")
        self.assertIn("<rect", info["logo"]["markup"])
        self.assertEqual(hs.state(self.paths)["brand"]["logo"], str(self.brand("logo.svg")))

    def test_a_png_is_known_by_its_content_and_replaces_an_svg(self):
        self.apply({"kind": "logo", "name": "mark.svg", "data": b64(SVG)})
        self.apply({"kind": "logo", "name": "whatever.svg", "data": b64(PNG)})
        self.assertTrue(self.brand("logo.png").is_file())
        self.assertFalse(self.brand("logo.svg").exists())

    def test_other_files_and_large_files_are_refused(self):
        for data in (b"GIF89a" + b"\x00" * 20, "not an image", PNG + b"\x00" * (200 * 1024)):
            with self.subTest(data=data[:8]):
                with self.assertRaises(hs.Refused):
                    self.apply({"kind": "logo", "name": "x.png", "data": b64(data)})
        self.assertFalse((self.home / ".builder" / "brand").exists())

    def test_remove_goes_back_to_the_theme_logo(self):
        self.apply({"kind": "logo", "name": "mark.png", "data": b64(PNG)})
        self.apply({"kind": "logo", "remove": True})
        self.assertFalse(self.brand("logo.png").exists())
        self.assertEqual(self.settings()["Appearance"]["Logo"], "theme")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


class TestServiceRebuild(Home):
    def test_a_logo_saved_through_the_service_renders_the_hub_again(self):
        built = []
        svc = hs.HubService(self.paths, lambda: "<!doctype html><html><head></head><body>hub</body></html>", idle=60,
                            rebuild=lambda: built.append(1))
        svc.write_launcher()
        thread = svc.start_thread()
        self.addCleanup(lambda: (svc.stop(), thread.join(5)))
        opener = urllib.request.build_opener(NoRedirect)
        url = "http://127.0.0.1:%d" % svc.port

        def call(path, data, headers):
            req = urllib.request.Request(url + path, data=data, method="POST")
            for k, v in headers.items():
                req.add_header(k, v)
            try:
                with opener.open(req, timeout=10) as r:
                    return r.status, r.headers, r.read().decode("utf-8")
            except urllib.error.HTTPError as exc:
                return exc.code, exc.headers, exc.read().decode("utf-8")
        _s, headers, _b = call("/launch", ("n=" + svc.nonce).encode(), {"Origin": "null", "Content-Type": "application/x-www-form-urlencoded"})
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        body = json.dumps({"change": {"kind": "logo", "name": "m.png", "data": b64(PNG)}, "base": hs.state(self.paths)["hashes"]}).encode()
        status, _h, text = call("/api/change", body, {"Origin": svc.origin, "Cookie": cookie, "Content-Type": "application/json"})
        self.assertEqual(status, 200, text)
        self.assertEqual(built, [1])


class Projects:
    def __init__(self, roots):
        self.roots = roots

    def list(self):
        return {"p%d" % i: {"root": str(r), "pid": "p%d" % i} for i, r in enumerate(self.roots)}


class TestFilePreviews(Home):
    """The served hub cannot open file links, so its service serves a registered project's files, and nothing else."""

    def setUp(self):
        super().setUp()
        self.proj = self.home.parent / "work" / "kiln"
        (self.proj / "artifacts").mkdir(parents=True)
        (self.proj / "artifacts" / "page.html").write_text("<script>alert(1)</script><h1>Hi</h1>", encoding="utf-8")
        (self.proj / "artifacts" / "notes.txt").write_bytes(b"one\ntwo\n")
        (self.home / ".builder" / "secret.txt").write_text("no", encoding="utf-8")
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(KIT_GLOBAL),
                              projects=Projects([self.proj]))
        self.svc = hs.HubService(self.paths, lambda: "<html><head></head><body></body></html>", idle=60)
        self.svc.write_launcher()
        thread = self.svc.start_thread()
        self.addCleanup(lambda: (self.svc.stop(), thread.join(5)))
        self.opener = urllib.request.build_opener(NoRedirect)

    def get(self, path, cookie=None):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.svc.port, path))
        if cookie:
            req.add_header("Cookie", cookie)
        try:
            with self.opener.open(req, timeout=10) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers, exc.read()

    def cookie(self):
        req = urllib.request.Request("http://127.0.0.1:%d/launch" % self.svc.port, data=("n=" + self.svc.nonce).encode(), method="POST")
        req.add_header("Origin", "null")
        try:
            self.opener.open(req, timeout=10)
        except urllib.error.HTTPError as exc:
            return exc.headers["Set-Cookie"].split(";", 1)[0]

    def url(self, path):
        return "/files/" + urllib.request.pathname2url(str(path)).lstrip("/")

    def test_a_project_file_is_served_and_a_page_is_sandboxed(self):
        c = self.cookie()
        status, headers, body = self.get(self.url(self.proj / "artifacts" / "notes.txt"), c)
        self.assertEqual((status, body), (200, b"one\ntwo\n"))
        self.assertTrue(headers["Content-Type"].startswith("text/plain"))
        status, headers, _b = self.get(self.url(self.proj / "artifacts" / "page.html"), c)
        self.assertEqual(status, 200)
        self.assertIn("sandbox", headers["Content-Security-Policy"])

    def test_files_outside_a_project_or_without_the_cookie_are_refused(self):
        c = self.cookie()
        self.assertEqual(self.get(self.url(self.home / ".builder" / "secret.txt"), c)[0], 404)
        self.assertEqual(self.get(self.url(self.proj / "artifacts" / "notes.txt"))[0], 403)
        self.assertEqual(self.get("/files/" + urllib.request.pathname2url(str(self.proj / "artifacts" / ".." / ".." / ".." / "home" / ".builder" / "secret.txt")).lstrip("/"), c)[0], 404)


class TestReadableTheme(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-hub-fixround-theme-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()

    def theme(self, name, css):
        folder = self.home / ".builder" / "themes" / name
        folder.mkdir(parents=True)
        (folder / "theme.md").write_text("# %s\n\n- Extends: default\n" % name, encoding="utf-8")
        (folder / "theme.css").write_text(css, encoding="utf-8")

    def test_the_shipped_themes_pass_the_size_floor_and_contrast(self):
        for name in ("default", "contrast"):
            with self.subTest(theme=name):
                ok, report = ht.check(name, str(self.home))
                self.assertTrue(ok, [m for lv, m in report if lv == "error"])

    def test_text_below_the_floor_is_refused(self):
        self.theme("tiny", ":root {\n  --kh-type-meta-size: 11px;\n}\n")
        ok, report = ht.check("tiny", str(self.home))
        self.assertFalse(ok)
        self.assertTrue(any("--kh-type-meta-size" in m and "14" in m for lv, m in report if lv == "error"), report)

    def test_a_micro_label_may_be_twelve_but_never_less(self):
        self.theme("micro", ":root {\n  --kh-type-micro-size: 12px;\n}\n")
        self.assertTrue(ht.check("micro", str(self.home))[0])
        self.theme("smaller", ":root {\n  --kh-type-micro-size: 11px;\n}\n")
        self.assertFalse(ht.check("smaller", str(self.home))[0])

    def test_the_floor_holds_at_the_smallest_text_size_a_user_can_pick(self):
        blocks, _docs = ht.kit_default()
        values = ht.resolve(ht.tokens_of(blocks), "light")
        self.assertGreaterEqual(ht.length_px(values["--kh-type-meta-size"], values, base_px=13), 14)
        self.assertGreaterEqual(ht.length_px(values["--kh-type-code-size"], values, base_px=13), 14)
        self.assertEqual(ht.length_px("calc(var(--kh-size-base) * 20 / 15)", values, base_px=15), 20)
        self.assertEqual(ht.length_px("max(14px, calc(2px * 3))", values), 14)

    def test_quiet_help_text_on_a_dark_panel_needs_its_contrast(self):
        self.theme("murky", ':root[data-theme="light"] {\n  --kh-help-text: #6b727c;\n}\n:root[data-theme="dark"] {\n  --kh-help-text: #3a3f46;\n}\n')
        ok, report = ht.check("murky", str(self.home))
        self.assertFalse(ok)
        self.assertTrue(any("--kh-help-text" in m for lv, m in report if lv == "error"), report)


class TestSharedTexts(Home):
    """A text every enabled assistant has is changed in each copy by one save; an assistant's own text only there."""

    def setUp(self):
        super().setUp()
        (self.home / ".codex").mkdir()
        shutil.copy(KIT_GLOBAL / "AGENTS.md", self.home / ".codex" / "AGENTS.md")
        kit_skill = ROOT / "skills" / "checkpoint" / "SKILL.md"
        for folder in (self.home / ".claude" / "skills" / "checkpoint", self.home / ".agents" / "skills" / "checkpoint"):
            folder.mkdir(parents=True)
            shutil.copy(kit_skill, folder / "SKILL.md")
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home), "USERPROFILE": str(self.home)}, str(KIT_GLOBAL))

    def skill(self, where):
        base = {"claude": self.home / ".claude", "codex": self.home / ".agents"}[where]
        return (base / "skills" / "checkpoint" / "SKILL.md").read_text(encoding="utf-8")

    def test_a_skill_edit_writes_every_assistants_copy(self):
        self.apply({"kind": "kit", "file": "kit:claude:skill:checkpoint", "key": "", "text": "Checkpoint, shorter.\n", "confirm": True})
        self.assertEqual(self.skill("claude").strip(), "Checkpoint, shorter.")
        self.assertEqual(self.skill("codex").strip(), "Checkpoint, shorter.")
        self.apply({"kind": "kit", "file": "kit:codex:skill:checkpoint", "key": "", "reset": True, "confirm": True})
        kit = (ROOT / "skills" / "checkpoint" / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual((self.skill("claude"), self.skill("codex")), (kit, kit))

    def test_a_shared_paragraph_changes_in_both_global_files_and_an_own_one_only_in_its_file(self):
        claude = (self.home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
        lang = next(it for it in hs.instruction_items(claude, claude) if it["key"].startswith("your language"))
        self.apply({"kind": "item", "host": "claude", "key": lang["key"], "text": "**Your language.** Answer in Esperanto.", "confirm": True})
        for f in (self.home / ".claude" / "CLAUDE.md", self.home / ".codex" / "AGENTS.md"):
            self.assertIn("Answer in Esperanto.", f.read_text(encoding="utf-8"), f.name)
        agents = self.home / ".codex" / "AGENTS.md"
        agents.write_text(agents.read_text(encoding="utf-8") + "\nCodex only: keep the sandbox on.\n", encoding="utf-8")
        st = hs.state(self.paths)
        own = next(it for it in st["hosts"][1]["items"] if it["text"].startswith("Codex only"))
        self.assertEqual(own["hosts"], ["codex"])
        shared = next(it for it in st["hosts"][0]["items"] if it["key"] == lang["key"])
        self.assertEqual(shared["hosts"], ["claude", "codex"])
        self.apply({"kind": "item", "host": "codex", "key": own["key"], "text": "Codex only: keep the sandbox off.", "confirm": True})
        self.assertNotIn("sandbox", (self.home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8"))

    def test_copies_that_differ_are_reported(self):
        codex = self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md"
        codex.write_text(codex.read_text(encoding="utf-8") + "\nOne more line.\n", encoding="utf-8")
        st = hs.state(self.paths)
        item = next(it for it in st["hosts"][0]["kit"] if it["file"] == "kit:claude:skill:checkpoint")
        self.assertEqual(item["hosts"], ["claude", "codex"])
        self.assertTrue(item["differs"])


class TestModelLists(Home):
    def test_each_assistant_offers_families_and_pinned_versions_from_the_kit_files(self):
        models = hs.state(self.paths)["models"]
        self.assertEqual(sorted(models), ["antigravity", "claude", "codex"])
        claude = models["claude"]
        self.assertIn("fable", [f["id"] for f in claude["families"]])
        self.assertIn("claude-opus-5-5", [v["id"] for v in claude["versions"]])
        import re
        for host, data in models.items():
            for v in data["versions"]:
                self.assertRegex(v["id"], data["pattern"], host)

    def test_theme_adjustments_list_plain_groups_and_the_right_control(self):
        tokens = {t[0]: t for t in hs.state(self.paths)["tokens"]}
        self.assertEqual(tokens["--kh-button-primary-bg"][1:2] + tokens["--kh-button-primary-bg"][3:], ["Primary button", "colour"])
        self.assertEqual(tokens["--kh-type-body-size"][3], "length")
        self.assertNotIn("--kh-color-blue-600", tokens)

    def test_the_subscription_plan_left_empty_is_not_set(self):
        self.assertEqual(hs.assistant_values("claude", {"Plans": "Claude Code=unknown"})["plan"], "")


class TestOwnTextsAndFeedback(TestSharedTexts):
    """The owner's own skills and paragraphs are written for every assistant; feedback images land in their folder."""

    def test_an_own_skill_is_written_for_every_assistant_and_can_be_deleted(self):
        self.apply({"kind": "own-skill", "name": "release-notes", "when": "When a release is cut.", "steps": "1. List the changes.\n2. Sort them."})
        paths = [self.home / ".claude" / "skills" / "release-notes" / "SKILL.md", self.home / ".agents" / "skills" / "release-notes" / "SKILL.md"]
        for p in paths:
            text = p.read_text(encoding="utf-8")
            self.assertIn("name: release-notes", text)
            self.assertIn("List the changes", text)
        st = hs.state(self.paths)
        self.assertEqual([s_["name"] for s_ in st["hosts"][0]["own_skills"]], ["release-notes"])
        with self.assertRaises(hs.Refused):
            self.apply({"kind": "own-skill", "name": "checkpoint", "when": "x", "steps": "y"})
        with self.assertRaises(hs.Refused):
            self.apply({"kind": "own-skill", "name": "../evil", "when": "x", "steps": "y"})
        self.apply({"kind": "own-skill", "name": "release-notes", "delete": True})
        self.assertFalse(any(p.exists() for p in paths))

    def test_an_own_paragraph_is_added_to_every_global_file_and_shows_as_yours(self):
        self.apply({"kind": "own-paragraph", "text": "Always keep a changelog."})
        for f in (self.home / ".claude" / "CLAUDE.md", self.home / ".codex" / "AGENTS.md"):
            self.assertTrue(f.read_text(encoding="utf-8").rstrip().endswith("Always keep a changelog."), f.name)
        mine = [it for it in hs.state(self.paths)["hosts"][0]["items"] if it["status"] == "added"]
        self.assertEqual([it["text"] for it in mine], ["Always keep a changelog."])

    def test_own_texts_are_recorded_as_yours_with_the_installer(self):
        calls = []
        keep = hs.hub_kit.record_yours
        hs.hub_kit.record_yours = lambda paths, path, paragraph=None, removed=False: calls.append(
            (Path(path).parent.name if paragraph is None else Path(path).name, paragraph, removed))
        try:
            self.apply({"kind": "own-skill", "name": "release-notes", "when": "When a release is cut.", "steps": "1. List."})
            self.apply({"kind": "own-paragraph", "text": "Always keep a changelog."})
            self.apply({"kind": "own-skill", "name": "release-notes", "delete": True})
        finally:
            hs.hub_kit.record_yours = keep
        self.assertEqual(sorted(c for c in calls if c[1] is None and not c[2]), [("release-notes", None, False)] * 2)
        self.assertEqual(sorted(c[0] for c in calls if c[1]), ["AGENTS.md", "CLAUDE.md"])
        self.assertEqual(len([c for c in calls if c[2]]), 2)

    def test_feedback_images_are_saved_in_their_own_folder(self):
        opened, info = [], {}
        w = hs.Writer(self.paths)
        w.opener = opened.append
        w.apply({"kind": "feedback-images", "title": "Map is blank!", "files": [{"name": "shot 1.png", "data": b64(PNG)}, {"name": "x.exe", "data": b64(b"MZ")}]},
                hs.state(self.paths)["hashes"], info)
        folder = Path(info["feedback"]["folder"])
        self.assertEqual(folder.parent, self.home / ".builder" / "feedback")
        self.assertRegex(folder.name, r"^\d{4}-\d{2}-\d{2}-map-is-blank$")
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["shot-1.png"])
        self.assertEqual(opened, [str(folder)])


class TestPackFallback(unittest.TestCase):
    def test_a_pending_key_still_in_english_is_shown_as_english(self):
        trail = load_tracker()
        trail.all_packs = lambda: {"en": {"_ui": {"save": "Save", "no": "No.", "kept": "Kept"}},
                                   "tr": {"_ui": {"save": "Save", "no": "No.", "kept": "Tutuldu"}}}
        hs_ = trail.hub_module()
        old = hs_.UI_PENDING
        hs_.UI_PENDING = frozenset(("save", "kept"))
        self.addCleanup(setattr, hs_, "UI_PENDING", old)
        ui, _en = trail.ui_strings("tr")
        self.assertNotIn("save", ui)
        # A word that is the same in both languages is not pending, and a pending key already translated counts.
        self.assertEqual((ui["no"], ui["kept"]), ("No.", "Tutuldu"))


if __name__ == "__main__":
    unittest.main()
