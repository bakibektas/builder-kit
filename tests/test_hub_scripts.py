# ABOUTME: Checks the kit hub with made-up projects kept under the Chinese, Arabic and Hindi language packs.
# ABOUTME: Covers names stored decomposed, full-width punctuation, page language and direction, and search across letter forms.

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from html.parser import HTMLParser
from pathlib import Path

from test_language_tracker import install_tracker, load_tracker, pack_words

ROOT = Path(__file__).resolve().parents[1]
TRACKER_SOURCE = ROOT / "tracker"
NODE = shutil.which("node")


def pack_text(code):
    return (ROOT / "languages" / (code + ".md")).read_text(encoding="utf-8")


def interface_text(code):
    """Return the hub's interface lines for code, without the Interface heading."""
    path = ROOT / "languages" / "interface" / (code + ".md")
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n") if path.is_file() else ""
    if text.startswith("## Interface\n"):
        return text.split("\n", 1)[1]
    if "\n## Interface\n" in text:
        return text.split("\n## Interface\n", 1)[1]
    return ""


def ui_text(code, key):
    """The interface string `key` in the pack of `code`, as the hub shows it (the English one when the pack lacks it)."""
    words = {}
    for name in ("en", code):
        words.update(pack_words(interface_text(name)))
    return words[key]


def set_interface(profile, code):
    """Choose the hub's interface language in hub-settings.md, as the Language setting does."""
    path = profile / ".builder" / "hub-settings.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Kit hub settings\n\n## Appearance\n\n- Interface language: %s\n" % code, encoding="utf-8")


def nfd(s):
    return unicodedata.normalize("NFD", s)


# Hindi letters with a nukta have a one-character spelling (U+095B for ज़) that NFC never produces, and the
# two-character one the pack uses. Records and names below use the one-character spelling.
ZA, PHA = "ज़", "फ़"


def records(code, root):
    """One small made-up project written in the pack's words: {(folder, file name): text}."""
    w = pack_words(pack_text(code)).get

    def d(n):
        return "%s%d" % (w("D"), n)

    def q(label):
        return "%s-%s" % (w("Q"), label)

    if code == "zh":
        # Full-width punctuation throughout, as a Chinese writer types it.
        decisions = [
            f"2026-11-21 ｜ {w('OPEN')} ｜ {q('4')}：选哪种釉？ ｜ {w('WHY ASKED')}：要下单 ｜ "
            f"{w('OPTIONS')}：{q('4-A')}）哑光；{q('4-B')}）亮光 ｜ {w('RECOMMEND')}：{q('4-B')} ｜ {w('TAGS')}：{w('design')}",
            f"2026-11-20 ｜ {w('agent-decision')} ｜ {d(3)}：用电窑烧制 ｜ {w('WHY')}：烧得更干净 ｜ {w('TAGS')}：{w('design')}、{w('cost')}",
            f"2026-11-19 ｜ {w('joint')} ｜ {d(2)}：改用新的瓷土 ｜ {w('WHY')}：旧的开裂 ｜ {w('REVISES')}：{d(1)}",
        ]
        task = f"- [ ] [P1] 称量瓷土：核对配方（{w('doing')}；owner：测试会话）"
        focus, lesson, mitigation, research = "测试釉料", "让瓷土冷却", "测量前等一个小时", "锥形温度表"
    elif code == "ar":
        decisions = [
            f"2026-11-21 | {w('OPEN')} | {q('4')}: أي طلاء نستخدم؟ | {w('WHY ASKED')}: للطلب | "
            f"{w('OPTIONS')}: {q('4-A')}) مطفأ؛ {q('4-B')}) لامع | {w('RECOMMEND')}: {q('4-B')}",
            f"2026-11-20 | {w('agent-decision')} | {d(3)}: نعتمد إصدار الفرن الكهربائي 2 | {w('WHY')}: احتراق أنظف "
            f"| {w('TAGS')}: {w('design')}، {w('cost')}",
            f"2026-11-19 | {w('joint')} | {d(2)}: نغيّر الطين | {w('WHY')}: القديم يتشقق | {w('REVISES')}: {d(1)}",
        ]
        task = f"- [ ] [P1] زن دفعة الخزف: تحقق من الوصفة ({w('doing')}; owner: جلسة اختبار)"
        focus, lesson, mitigation, research = "اختبار الطلاء", "اترك الطين يبرد", "راجع دفتر فارسی قبل القياس", "جدول حرارة المخروط"
    else:
        decisions = [
            f"2026-11-21 | {w('OPEN')} | {q('4')}: कौन सा ग्लेज़ लें? | {w('WHY ASKED')}: ऑर्डर देना है | "
            f"{w('OPTIONS')}: {q('4-A')}) मैट; {q('4-B')}) चमकदार | {w('RECOMMEND')}: {q('4-B')}",
            f"2026-11-20 | {w('agent-decision')} | {d(3)}: बिजली की भट्ठी इस्तेमाल करें | {w('WHY')}: सा{PHA} पकाई "
            f"| {w('TAGS')}: डि{ZA}ाइन, {w('cost')}",
            f"2026-11-19 | {w('joint')} | {d(2)}: नई मिट्टी लें | {w('WHY')}: पुरानी फटती है | {w('REVISES')}: {d(1)}",
        ]
        task = f"- [ ] [P1] चीनी मिट्टी तौलें: नुस्खा जाँचें ({w('doing')}; owner: परीक्षण सत्र)"
        focus, lesson, mitigation, research = "ग्लेज़ की जाँच", "मिट्टी को ठंडा होने दें", "मापने से पहले एक घंटा रुकें", "कोन तापमान तालिका"
    colon = "：" if code == "zh" else ":"
    status = f"""# {w('Status')}

## {w('Project')}

**{w('Project id')}{colon}** {code}-kiln-2026-11-20
**{w('Project root')}{colon}** {unicodedata.normalize("NFC", str(root))}
**{w('Name')}{colon}** {code} kiln
**{w('About')}{colon}** Record the firings.
**{w('Works with')}{colon}** none

## {w('Now')}

**{w('Focus')}{colon}** {focus}

## {w('Tasks')}

{task}
"""
    docs = w("docs")
    return {
        (docs, w("STATUS.md")): status,
        (docs, w("DECISIONS.md")): "# %s\n\n%s\n" % (w("Decisions"), "\n".join(decisions)),
        (docs, w("decisions-archive.md")): f"# Archive\n\n2026-11-01 | {w('agent-decision')} | {d(1)}{colon} {focus} 1 | {w('WHY')}{colon} {focus}\n",
        (docs, w("LESSONS.md")): f"# {w('Lessons')}\n\n### {lesson}: 2026-11-18\n- **{w('Mitigation')}{colon}** {mitigation}\n",
        (docs, w("RESEARCH.md")): f"# {w('Research')}\n\n### 2026-11-17: {research}\n- **{w('Verdict')}{colon}** {research}\n",
        (docs, w("JOURNAL.md")): f"# {w('Journal')}\n\n### 2026-11-20: Test model, Test Session\n- **{w('Summary')}{colon}** {focus}\n",
    }


def disk_spelling(code, folder, name):
    """How the fixture stores a name on disk: the Arabic archive decomposed, the Hindi records folder with U+095B."""
    if code == "ar" and name.endswith("-القرارات.md"):
        name = nfd(name)
    if code == "hi":
        folder = folder.replace("ज़", ZA)
    return folder, name


def write_project(code, root):
    for (folder, name), text in records(code, root).items():
        folder, name = disk_spelling(code, folder, name)
        path = root / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def project_root(sandbox, code):
    # The Hindi project's own folder name also uses a one-character nukta letter, so it is not in composed form.
    return sandbox / ({"zh": "瓷器 项目", "ar": "مشروع الخزف", "hi": "हिंदी %sाइलें" % PHA}[code])


class TestPackReading(unittest.TestCase):
    """The tracker's readers, called directly with a pack installed."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-scripts-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.trail = load_tracker()

    def use(self, code):
        # Every pack ships with the tracker, so a project in any of them is read without installing anything.
        host = self.sandbox / ("host-" + code)
        host.mkdir()
        self.trail.HOST_HOME = str(host)
        self.trail._LANGUAGE_PACKS.clear()
        root = project_root(self.sandbox, code)
        write_project(code, root)
        return str(root)

    def test_names_stored_decomposed_are_found_and_kept(self):
        root = self.use("ar")
        archive = self.trail.record_path(root, "decisions-archive.md")
        self.assertTrue(os.path.isfile(archive))
        self.assertEqual(os.path.basename(archive), nfd("أرشيف-القرارات.md"))
        sets = self.trail.parse_decision_sets(root)
        self.assertEqual([d["text"] for d in sets["originals"] if d["src"] == "archive"], ["D1: اختبار الطلاء 1"])

        root = self.use("hi")
        self.assertTrue(self.trail.is_project_dir(root))
        status = self.trail.record_path(root, "STATUS.md")
        self.assertTrue(os.path.isfile(status))
        self.assertIn(ZA, status)
        self.assertEqual(self.trail.parse_status(root)["focus"], "ग्लेज़ की जाँच")
        # Only the lookup ignores the spelling: the folders keep the names they were given.
        self.assertEqual(sorted(os.listdir(root)), ["दस्तावे%s" % ZA])

    def test_chinese_full_width_lines_are_read(self):
        root = self.use("zh")
        sets = self.trail.parse_decision_sets(root)
        by_text = {d["text"]: d for d in sets["originals"]}
        d3 = by_text["D3：用电窑烧制"]
        self.assertEqual((d3["who"], d3["why"]), ("agent-decision", "烧得更干净"))
        self.assertEqual(self.trail.split_tags(d3["tags"]), ["design", "cost"])
        self.assertEqual(by_text["D2：改用新的瓷土"]["revises"], "D1")
        self.assertEqual(self.trail.entry_id(d3["text"]), ("D3", "用电窑烧制"))
        (open_q,) = sets["opens"]
        self.assertEqual((open_q["text"], open_q["why"], open_q["rec"]), ("Q-4：选哪种釉？", "要下单", "B"))
        self.assertEqual([(o["letter"], o["text"], o["rec"]) for o in open_q["options"]], [("A", "哑光", False), ("B", "亮光", True)])
        status = self.trail.parse_status(root)
        self.assertEqual(status["focus"], "测试釉料")
        (task,) = status["tasks"]
        self.assertEqual((task["title"], task["why"], task["status"], task["owner"], task["prio"]),
                         ("称量瓷土", "核对配方", "doing", "测试会话", "P1"))
        ledger = self.trail.decision_ledger(root)
        self.assertEqual((ledger["highest"], ledger["next"]), (3, 4))
        identity = self.trail.project_identity(root)
        self.assertEqual((identity["pid"], identity["focus"]), ("zh-kiln-2026-11-20", "测试釉料"))

    def test_arabic_and_hindi_lists_and_spellings_are_read(self):
        root = self.use("ar")
        d3 = next(d for d in self.trail.parse_decisions(root) if d["text"].startswith("D3"))
        self.assertEqual(self.trail.split_tags(d3["tags"]), ["design", "cost"])
        task = self.trail.parse_status(root)["tasks"][0]
        self.assertEqual((task["status"], task["owner"]), ("doing", "جلسة اختبار"))
        opts = self.trail.parse_decision_sets(root)["opens"][0]["options"]
        self.assertEqual([o["text"] for o in opts], ["مطفأ", "لامع"])

        root = self.use("hi")
        d3 = next(d for d in self.trail.parse_decisions(root) if d["text"].startswith("D3"))
        # The tag is written with the one-character nukta letter and still reads as the pack's word for design.
        self.assertEqual(self.trail.split_tags(d3["tags"]), ["design", "cost"])
        self.assertEqual(d3["why"], "साफ़ पकाई")

    def test_page_language_and_direction(self):
        packs = self.trail.all_packs()
        for code, want in (("ar", ("ar", "rtl")), ("zh", ("zh", "ltr")), ("hi", ("hi", "ltr")), ("ur", ("ur", "rtl")),
                           ("fa", ("fa", "rtl"))):
            with self.subTest(code=code):
                self.assertEqual(self.trail.page_language(packs[code]), want)
        self.assertEqual(self.trail.page_language(None), ("en", "ltr"))

    def test_project_language_comes_from_the_file_names(self):
        # The fixtures carry no Records language line, so each project's pack is found from its status file.
        for code in ("zh", "ar", "hi"):
            with self.subTest(code=code):
                root = self.use(code)
                self.assertEqual(self.trail.project_language(root), code)
                self.assertTrue(self.trail.is_project_dir(root))


class HomeText(HTMLParser):
    """The visible text of the home view, split into the strip of totals, the project table and the rest.

    Dates (time elements) and the time window's label are left out: they carry figures that are not counts."""

    SKIP = ("script", "style", "noscript", "template", "time")

    def __init__(self, html):
        super().__init__()
        self.parts, self.where, self.hidden = {"strip": [], "table": [], "rest": []}, ["rest"], []
        self.feed(html)

    @property
    def skip(self):
        return bool(self.hidden)

    def handle_starttag(self, tag, attrs):
        cls = dict(attrs).get("class") or ""
        # A skipped element is closed by the end tag that matches it, nested elements of its own tag counted.
        if self.hidden and tag == self.hidden[-1][0]:
            self.hidden[-1][1] += 1
        # The time window's name and its control say which window the figures count, so they are not figures.
        elif tag in self.SKIP or "data-wlabel" in dict(attrs) or "data-wctl" in dict(attrs):
            self.hidden.append([tag, 1])
        if tag == "section":
            self.where.append("strip" if cls == "strip" else "table" if cls == "projects" else self.where[-1])

    def handle_endtag(self, tag):
        if self.hidden and tag == self.hidden[-1][0]:
            self.hidden[-1][1] -= 1
            if not self.hidden[-1][1]:
                self.hidden.pop()
        if tag == "section":
            self.where.pop()

    def handle_data(self, data):
        if not self.skip:
            self.parts[self.where[-1]].append(data)

    def text(self, part):
        return " ".join(" ".join(self.parts[part]).split())


class TestPackHubs(unittest.TestCase):
    """End to end: each project rendered by an installed tracker whose host has the project's pack."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-scripts-hub-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()

    def render(self, code):
        profile = self.sandbox / ("profile-" + code)
        (profile / ".builder").mkdir(parents=True)
        installed = profile / ".codex" / "builder-kit" / "tracker-3.0.1"
        install_tracker(installed)
        # The interface follows the project's language here, so labels, tags and IDs all read in one script.
        set_interface(profile, code)
        root = project_root(self.sandbox, code)
        write_project(code, root)
        before = sorted(str(p.relative_to(root)) for p in root.rglob("*"))
        env = os.environ.copy()
        for name in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR"):
            env.pop(name, None)
        env.update(HOME=str(profile), USERPROFILE=str(profile), CODEX_HOME=str(profile / ".codex"),
                   CLAUDE_CONFIG_DIR=str(profile / ".claude"), BUILDER_PROJECTS_LIST=str(profile / ".builder" / "projects.md"),
                   BUILDER_TEMPLATE=str(self.sandbox / "unused template"), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
                   TRAIL_STATS="1")
        result = subprocess.run([sys.executable, str(installed / "trail.py"), "--host", "codex", "render", str(root)],
                                cwd=self.sandbox, env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        stats = json.loads(next(line[6:] for line in result.stdout.splitlines() if line.startswith("STATS ")))
        # The render adds its own deliverables folder, and never renames or moves a file of the user's.
        after = [p for p in sorted(str(p.relative_to(root)) for p in root.rglob("*")) if p in before]
        self.assertEqual(after, before)
        html = (profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        view = re.search(r'<template data-project="%s"[^>]*>(.*?)</template>' % re.escape(stats["key"]), html, re.S).group(1)
        return stats, html, view

    def search(self, html, queries):
        """Run the page's own search code under Node; returns the results of each query for every project."""
        if not NODE:
            self.skipTest("Node.js is not installed; the page's search code runs only in a browser here")
        core = re.search(r"/\*search-core\*/(.*?)/\*/search-core\*/", html, re.S).group(1)
        raw = re.search(r'<script type="application/json" id="kit-index">(.*?)</script>', html, re.S).group(1)
        (self.sandbox / "index.json").write_text(raw, encoding="utf-8")
        (self.sandbox / "queries.json").write_text(json.dumps(queries), encoding="utf-8")
        runner = self.sandbox / "run-search.js"
        runner.write_text(core + """
const fs = require("fs");
const idx = kitPrep(JSON.parse(fs.readFileSync(process.argv[2], "utf8")));
const qs = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
process.stdout.write(JSON.stringify(qs.map(q => kitSearch(idx, q, -1, 50).items.map(it => [it.t, it.i, it.s.map(s => s[0]).join(""),
  it.s.filter(s => s[1]).map(s => s[0])]))));
""", encoding="utf-8")
        out = subprocess.run([NODE, str(runner), str(self.sandbox / "index.json"), str(self.sandbox / "queries.json")],
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_arabic_hub_is_right_to_left_and_searches_letter_forms(self):
        stats, html, view = self.render("ar")
        self.assertIn('<html lang="ar" dir="rtl"', html)
        self.assertEqual(stats["awaiting"], 1)
        # IDs and tags show in the pack's words; record text carries its own direction.
        self.assertIn('<bdi translate="no">ق3</bdi>', view)
        self.assertIn('<dd>تصميم, تكلفة</dd>', view)
        self.assertIn('<h1 lang="ar" dir="auto">ar kiln</h1>', view)
        self.assertIn('<bdi class="an" data-qid translate="no">س-4</bdi>', view)
        alef, yeh, digits, plain = self.search(html, ["اصدار", "فارسي", "ق٣", "طلاء"])
        self.assertEqual([r[1] for r in alef], ["ق3"])
        self.assertIn("إصدار", alef[0][3])
        self.assertEqual([r[0] for r in yeh], ["lesson"])
        self.assertIn("فارسی", yeh[0][3])
        self.assertEqual(digits[0][1], "ق3")
        self.assertTrue(plain)

    def test_chinese_hub_shows_pack_ids_and_finds_text_inside_words(self):
        stats, html, view = self.render("zh")
        self.assertIn('<html lang="zh" dir="ltr"', html)
        self.assertIn('<bdi translate="no">决3</bdi>', view)
        self.assertIn('<dd>设计, 成本</dd>', view)
        self.assertIn("烧得更干净", view)
        self.assertEqual(stats["awaiting"], 1)
        inside, full_width, why = self.search(html, ["电窑", "决３", "干净"])
        self.assertEqual([r[1] for r in inside], ["决3"])
        self.assertEqual(inside[0][3], ["电窑"])
        self.assertEqual(full_width[0][1], "决3")
        self.assertTrue(any(r[1] == "决3" for r in why))

    def test_hindi_hub_finds_words_with_or_without_nukta(self):
        stats, html, view = self.render("hi")
        self.assertIn('<html lang="hi" dir="ltr"', html)
        self.assertIn('<bdi translate="no">नि3</bdi>', view)
        self.assertIn('<dd>डिज़ाइन, लागत</dd>', view)
        bare, nukta = self.search(html, ["साफ", "सा%s" % PHA])
        self.assertEqual([r[1] for r in bare], ["नि3"])
        self.assertEqual([r[1] for r in nukta], ["नि3"])

    def test_home_shows_each_number_once_in_a_right_to_left_hub(self):
        _stats, html, _view = self.render("ar")
        home = re.search(r'<div id="home">(.*?)<div id="pview"', html, re.S).group(1)
        self.assertEqual(re.findall(r'data-fig="([a-z]+)"', home), ["waiting", "tasks", "decisions", "lessons", "tokens", "active"])
        (row,) = re.findall(r"<tr data-key=.*?</tr>", home, re.S)
        self.assertEqual(re.findall(r'<td class="(c-[a-z-]+)', row),
                         ["c-project", "c-now", "c-waiting", "c-tasks", "c-decisions", "c-lessons", "c-tokens", "c-last-active", "c-assistants"])
        parts = HomeText(home)
        self.assertIn("%s 1" % ui_text("ar", "waiting for you"), parts.text("strip"))
        # Outside the strip and the table the only figures are question IDs, dates and the time window, which the
        # reader leaves out.
        rest = re.sub(r"س-\d+", "", parts.text("rest"))
        self.assertFalse(re.search(r"\d", rest), rest)


if __name__ == "__main__":
    unittest.main()
