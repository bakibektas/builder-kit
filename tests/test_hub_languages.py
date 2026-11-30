# ABOUTME: Checks the kit hub with projects kept in three different language packs and the interface in a fourth.
# ABOUTME: Covers switching the interface, finding a project's pack, a half-switched project and the switch request.

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html import escape
from pathlib import Path

from test_hub_scripts import HomeText, project_root, set_interface, ui_text, write_project
from test_language_tracker import install_tracker, load_tracker, pack_words, records

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
KIT_GLOBAL = ROOT / "global"
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402

CODES = ("zh", "ar", "hi")
IDS = {"zh": "决3", "ar": "ق3", "hi": "नि3"}


def words_of(code):
    return pack_words((ROOT / "languages" / (code + ".md")).read_text(encoding="utf-8").split("\n## Interface\n", 1)[0])


def snapshot(folder):
    """Return {relative path: bytes} for every file under folder."""
    return {str(p.relative_to(folder)): p.read_bytes() for p in Path(folder).rglob("*") if p.is_file()}


def views(html):
    """{project key: its stored view} from the hub page."""
    return dict(re.findall(r'<template data-project="([^"]+)"[^>]*>(.*?)</template>', html, re.S))


def keep_ids_and_text(view, code):
    """What must not change with the interface language: the IDs and paths marked translate="no", and every block of
    the project's own text, marked with its records language."""
    fixed = re.findall(r'translate="no"[^>]*>([^<]*)<', view)
    text = re.findall(r'lang="%s"[^>]*>([^<]*)<' % code, view)
    return sorted(fixed), sorted(text)


class HubRun(unittest.TestCase):
    """A profile with the tracker installed as the install does it, and a hub built from projects in the sandbox."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-hub-languages-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.profile = self.sandbox / "profile"
        (self.profile / ".builder").mkdir(parents=True)
        self.installed = self.profile / ".codex" / "builder-kit" / "tracker-3.0.0"
        install_tracker(self.installed)
        self.env = os.environ.copy()
        for name in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR"):
            self.env.pop(name, None)
        self.env.update(HOME=str(self.profile), USERPROFILE=str(self.profile), CODEX_HOME=str(self.profile / ".codex"),
                        CLAUDE_CONFIG_DIR=str(self.profile / ".claude"), BUILDER_PROJECTS_LIST=str(self.profile / ".builder" / "projects.md"),
                        PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", TRAIL_STATS="1")
        self.hub = self.profile / ".builder" / "kit-hub.html"

    def render(self, root):
        result = subprocess.run([sys.executable, str(self.installed / "trail.py"), "--host", "codex", "render", str(root)],
                                cwd=self.sandbox, env=self.env, capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        stats = json.loads(next(line[6:] for line in result.stdout.splitlines() if line.startswith("STATS ")))
        return stats, self.hub.read_text(encoding="utf-8")

    def three_projects(self):
        keys = {}
        for code in CODES:
            root = project_root(self.sandbox, code)
            write_project(code, root)
            keys[code] = self.render(root)[0]["key"]
        return keys


class TestMixedLanguages(HubRun):
    def test_three_packs_at_once_with_a_turkish_interface(self):
        set_interface(self.profile, "tr")
        keys = self.three_projects()
        html = self.hub.read_text(encoding="utf-8")
        self.assertIn('<html lang="tr" dir="ltr"', html)
        # The Turkish pack carries every interface string, so nothing falls back to English. A string no pack carries
        # yet (hub_service.UI_EN), or one every pack still holds in English (hub_service.UI_PENDING), shows in
        # English, marked as English.
        english = {k: v for k, v in pack_words((ROOT / "languages" / "en.md").read_text(encoding="utf-8").split("\n## Interface\n", 1)[1]).items()}
        newer = [re.compile(re.sub(r"\\{\w+\\}", ".*", re.escape(escape(v, True))))
                 for v in list(hs.UI_EN.values()) + [english[k] for k in hs.UI_PENDING if k in english]]
        for fallback in re.findall(r'<span lang="en">(.*?)</span>', html):
            with self.subTest(fallback=fallback):
                self.assertTrue(any(p.fullmatch(fallback) for p in newer), fallback)
        home = re.search(r'<div id="home">(.*?)<div id="pview"', html, re.S).group(1)
        self.assertIn(ui_text("tr", "waiting for you"), home)
        self.assertNotIn("Waiting for you", home)
        # Each project's own text carries its records language and direction, beside Turkish labels.
        for code, attrs in (("zh", 'lang="zh" dir="auto"'), ("ar", 'lang="ar" dir="auto"'), ("hi", 'lang="hi" dir="auto"')):
            with self.subTest(code=code):
                self.assertIn('<a class="plink" href="#project/%s" %s>%s kiln</a>' % (keys[code], attrs, code), home)
                view = views(html)[keys[code]]
                self.assertIn('<h1 %s>%s kiln</h1>' % (attrs, code), view)
                # IDs show as the project writes them; tag and field names in the interface language.
                self.assertIn('<bdi translate="no">%s</bdi>' % IDS[code], view)
                tr = words_of("tr")
                self.assertIn('<dd>%s, %s</dd>' % (tr["design"], tr["cost"]), view)
                self.assertIn('data-tab="decisions" aria-controls="proj-panel-decisions" aria-selected="false" tabindex="-1">%s'
                              % ui_text("tr", "decisions"), view)
                self.assertIn("%s:</b>" % tr["WHY"].capitalize(), view)

    def test_names_ids_and_paths_are_never_translated(self):
        set_interface(self.profile, "tr")
        keys = self.three_projects()
        html = self.hub.read_text(encoding="utf-8")
        for code in CODES:
            with self.subTest(code=code):
                view = views(html)[keys[code]]
                self.assertEqual(re.findall(r'<bdi class="did"(?! translate="no")', view), [])
                self.assertIn('<bdi class="pfolder" translate="no"', view)
                self.assertRegex(view, r'<bdi class="an" data-qid translate="no">[^<]+-4</bdi>')
                # The info texts name the record files as they are on disk, marked so a page translator leaves them.
                self.assertRegex(view, r'<code translate="no">[^<]+/[^<]+\.md</code>')
        self.assertRegex(html, r'<td class="qid"><bdi translate="no">[^<]+-4</bdi></td>')

    def test_a_question_id_is_spaced_from_its_text_in_the_page_direction(self):
        # The ID is a bdi, so it takes its own direction: an inline margin on it lands on the far side of an Arabic ID
        # in a Turkish page, or of a Latin ID in an Arabic page. The gap belongs to the row, which follows the page.
        set_interface(self.profile, "tr")
        self.three_projects()
        html = self.hub.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\.ah \.an\{[^}]*(margin|padding)", html))
        self.assertRegex(html, r"\.askcard \.ah\{[^}]*display:flex[^}]*gap:")

    def test_changing_the_interface_language_changes_labels_but_not_ids_or_text(self):
        set_interface(self.profile, "tr")
        keys = self.three_projects()
        before = views(self.hub.read_text(encoding="utf-8"))
        set_interface(self.profile, "ar")
        # One render rebuilds the whole hub, so the other two projects change language without being rendered again.
        _stats, html = self.render(project_root(self.sandbox, "zh"))
        after = views(html)
        self.assertIn('<html lang="ar" dir="rtl"', html)
        for code in CODES:
            with self.subTest(code=code):
                old, new = before[keys[code]], after[keys[code]]
                self.assertIn(ui_text("tr", "decisions"), old)
                self.assertIn(ui_text("ar", "decisions"), new)
                self.assertNotIn(ui_text("tr", "decisions"), new)
                self.assertEqual(keep_ids_and_text(old, code), keep_ids_and_text(new, code))
                self.assertTrue(keep_ids_and_text(new, code)[1])

    def test_home_still_shows_each_number_once(self):
        set_interface(self.profile, "tr")
        self.three_projects()
        home = re.search(r'<div id="home">(.*?)<div id="pview"', self.hub.read_text(encoding="utf-8"), re.S).group(1)
        self.assertEqual(re.findall(r'data-fig="([a-z]+)"', home), ["waiting", "tasks", "decisions", "lessons", "tokens", "active"])
        parts = HomeText(home)
        self.assertIn("%s 3" % ui_text("tr", "waiting for you"), parts.text("strip"))
        # Outside the strip and the table the only figures are the question IDs of each pack.
        rest = re.sub(r"(?:%s)-\d+" % "|".join(words_of(c)["Q"] for c in CODES), "", parts.text("rest"))
        self.assertFalse(re.search(r"\d", rest), rest)

    def test_switch_requested_shows_until_the_records_language_matches(self):
        set_interface(self.profile, "tr")
        root = project_root(self.sandbox, "zh")
        write_project("zh", root)
        settings = self.profile / ".builder" / "hub-settings.md"
        settings.write_text(settings.read_text(encoding="utf-8") + "\n## Project languages\n\n- zh-kiln-2026-11-20: tr\n",
                            encoding="utf-8")
        stats, html = self.render(root)
        view = views(html)[stats["key"]]
        # Project settings show the pending switch from these: the records language now and the one asked for.
        self.assertIn('data-pid="zh-kiln-2026-11-20" data-have="zh" data-want="tr"', view)
        # Once the project's records are in the requested language the request is done and nothing is pending.
        settings.write_text(settings.read_text(encoding="utf-8").replace("zh-kiln-2026-11-20: tr", "zh-kiln-2026-11-20: zh"),
                            encoding="utf-8")
        stats, html = self.render(root)
        self.assertIn('data-have="zh" data-want="zh"', views(html)[stats["key"]])


class TestHalfSwitched(HubRun):
    def test_a_half_switched_project_shows_with_records_from_both_names(self):
        # An English project in the middle of a switch to Turkish: the status record and the decisions file already
        # carry the Turkish names (the decisions file still in English words), the rest is still under docs/.
        root = self.sandbox / "half switched"
        english = records({}, root)
        turkish = records(words_of("tr"), root)
        for (folder, name), text in english.items():
            if name in ("JOURNAL.md", "LESSONS.md", "RESEARCH.md", "decisions-archive.md") or folder == "artifacts":
                path = root / folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
        status = turkish[("belgeler", "DURUM.md")]
        (root / "belgeler").mkdir(parents=True)
        (root / "belgeler" / "DURUM.md").write_text(status, encoding="utf-8")
        (root / "belgeler" / "KARARLAR.md").write_text(english[("docs", "DECISIONS.md")], encoding="utf-8")
        stats, html = self.render(root)
        self.assertEqual(stats["tasks"], 4)
        self.assertEqual(stats["decisions"], 23)
        self.assertEqual(stats["awaiting"], 1)
        view = views(html)[stats["key"]]
        for shown in ("Measure the sample", "Let the clay cool", "Recorded the gauge measurement", "Surface finish experiment"):
            self.assertIn(shown, view)
        # The project counts as Turkish now: its status record is under the Turkish names.
        self.assertIn('data-have="tr"', view)


class TestProjectPacks(unittest.TestCase):
    """The tracker's readers, called directly: which pack each project's records use."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-project-packs-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.trail = load_tracker()
        self.trail.HOST_HOME = str(self.sandbox / "host")

    def project(self, name, code, extra=""):
        root = self.sandbox / name
        for (folder, fname), text in records(words_of(code) if code != "en" else {}, root).items():
            if fname == "STATUS.md" or fname == words_of(code).get("STATUS.md"):
                text = text.replace("\n\n## ", "\n%s\n## " % extra, 1) if extra else text
            path = root / folder / fname
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return str(root)

    def test_a_project_without_records_language_is_found_by_its_file_names(self):
        for code in ("tr", "de", "ja", "ar"):
            with self.subTest(code=code):
                root = self.project("p-" + code, code)
                self.assertEqual(self.trail.project_language(root), code)
                self.assertTrue(self.trail.is_project_dir(root))
                self.assertEqual(len(self.trail.parse_status(root)["tasks"]), 4)

    def test_spanish_and_portuguese_share_folder_names_and_are_told_apart(self):
        # Both packs name the folder documentos/ and the status file ESTADO.md; the other names and words decide.
        for code in ("es", "pt"):
            with self.subTest(code=code):
                self.assertEqual(self.trail.project_language(self.project("p-" + code, code)), code)

    def test_the_records_language_line_names_the_pack(self):
        # The line wins over the file names, in its bold or its list form, under any pack's label.
        root = self.project("declared", "es", "**%s:** pt" % words_of("es")["Records language"])
        self.assertEqual(self.trail.project_language(root), "pt")
        root = self.project("listed", "en", "- Records language: tr")
        self.assertEqual(self.trail.project_language(root), "tr")
        # Its records are still found under the English names until they are renamed.
        self.assertTrue(self.trail.record_path(root, "STATUS.md").endswith(os.path.join("docs", "STATUS.md")))
        commented = self.project("commented", "en", "<!-- Records language: the code of the language, e.g. `tr`. -->")
        self.assertEqual(self.trail.project_language(commented), "en")

    def test_every_interface_key_the_code_uses_is_in_the_reference_pack(self):
        english = pack_words((ROOT / "languages" / "en.md").read_text(encoding="utf-8").split("\n## Interface\n", 1)[1])
        used = set()
        for path in [TRACKER / "trail.py", TRACKER / "hub_service.py", TRACKER / "hub_theme.py"] + sorted(
                p for p in (TRACKER / "templates").rglob("*") if p.suffix in (".html", ".js")):
            text = path.read_text(encoding="utf-8")
            used.update(re.findall(r'\b(?:T|TA|kitT)\(\s*"([^"]+)"', text))
            used.update(k + s for k in re.findall(r'\bTN\(\s*"([^"]+)"', text) for s in ("", " one"))
            if path.suffix == ".html":
                used.update(re.findall(r"\{\{[ta]:([^{}]+)\}\}", text))
            used.update(re.findall(r'[,(]\s*key="([^"]+)"', text))
            used.update(re.findall(r'kitT\([\w.]+\?"([^"]+)":"[^"]+"', text) + re.findall(r'kitT\([\w.]+\?"[^"]+":"([^"]+)"', text))
        used = {k for k in used if not k.startswith(("w:", "W:", "s:")) and k != "raw" and not k.endswith(" ")}
        self.assertEqual(sorted(used - set(english) - set(hs.UI_EN)), [])
        # A newer string waits in hub_service.UI_EN only until the packs carry it; then it leaves that list.
        self.assertEqual(sorted(set(hs.UI_EN) & set(english)), [])


class TestLanguageRequests(unittest.TestCase):
    """The settings service writes the two language settings and the per-project request, and nothing else."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-language-requests-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)
        (self.home / ".claude").mkdir()
        shutil.copy(KIT_GLOBAL / "CLAUDE.md", self.home / ".claude" / "CLAUDE.md")
        (self.home / ".builder" / "projects.md").write_text("# Projects\n\n## kiln-2026-01-01\n- Folder: /work/kiln\n", encoding="utf-8")
        self.project = self.home.parent / "kiln"
        (self.project / "docs").mkdir(parents=True)
        (self.project / "docs" / "STATUS.md").write_text("# Status\n\n## Project\n\n**Project id:** kiln-2026-01-01\n", encoding="utf-8")
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        self.paths = hs.Paths(str(self.home), env, str(KIT_GLOBAL), languages={"en": "English", "tr": "Türkçe", "ar": "العربية"})
        self.writer = hs.Writer(self.paths)

    def apply(self, change):
        return self.writer.apply(change, hs.state(self.paths)["hashes"])

    def test_the_project_language_request_lands_in_hub_settings_and_nowhere_else(self):
        before = snapshot(self.home.parent)
        self.apply({"kind": "project-language", "project": "kiln-2026-01-01", "value": "tr"})
        after = snapshot(self.home.parent)
        changed = sorted(k for k in after if before.get(k) != after[k])
        self.assertEqual(changed, [os.path.join("home", ".builder", "hub-settings.md")])
        text = (self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8")
        self.assertIn("## Project languages\n\n- kiln-2026-01-01: tr\n", text)
        self.assertEqual(hs.parse_hub_settings(text)["Project languages"], {"kiln-2026-01-01": "tr"})
        # A second request for the same project replaces its line.
        self.apply({"kind": "project-language", "project": "kiln-2026-01-01", "value": "ar"})
        self.assertEqual(hs.parse_hub_settings((self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8"))["Project languages"],
                         {"kiln-2026-01-01": "ar"})

    def test_requests_for_a_missing_pack_or_a_bad_id_are_refused(self):
        for change in ({"kind": "project-language", "project": "kiln-2026-01-01", "value": "xx"},
                       {"kind": "project-language", "project": "bad: id", "value": "tr"},
                       {"kind": "language", "value": "xx"}):
            with self.subTest(change=change):
                with self.assertRaises(hs.Refused) as caught:
                    self.apply(change)
                self.assertIn(caught.exception.extra["key"], ("no pack", "bad project id"))
        self.assertFalse((self.home / ".builder" / "hub-settings.md").exists())

    def test_the_language_settings_write_hub_settings_and_the_personalize_lines(self):
        self.apply({"kind": "language", "value": "tr"})
        claude = (self.home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("- Language: Türkçe (tr). Replies and the kit hub use it.\n", claude)
        settings = hs.parse_hub_settings((self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8"))
        self.assertEqual(settings["Appearance"]["Interface language"], "tr")
        self.assertEqual(hs.interface_code(self.paths), "tr")
        self.apply({"kind": "records-language", "value": "ar"})
        claude = (self.home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("- Records language: العربية (ar). New projects use its folder and file names, headings and entries.\n", claude)
        self.assertEqual(hs.state(self.paths)["languages"], {"interface": "tr", "records": "ar"})

    def test_without_the_setting_the_interface_follows_the_personalize_language(self):
        claude = self.home / ".claude" / "CLAUDE.md"
        claude.write_text(claude.read_text(encoding="utf-8").replace("- Language: English (en).", "- Language: العربية (ar)."), encoding="utf-8")
        self.assertEqual(hs.interface_code(self.paths), "ar")
        # A language without an installed pack counts as not set.
        claude.write_text(claude.read_text(encoding="utf-8").replace("العربية (ar)", "Klingon (tlh)"), encoding="utf-8")
        self.assertEqual(hs.interface_code(self.paths), "en")


if __name__ == "__main__":
    unittest.main()
