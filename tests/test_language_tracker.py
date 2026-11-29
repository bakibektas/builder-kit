# ABOUTME: Checks that the tracker reads and writes projects kept under a language pack's names and words.
# ABOUTME: Builds one project in English and once translated, and compares what the dashboard reads from each.

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from log_fixtures import write_assistant_logs

TRACKER_SOURCE = Path(__file__).resolve().parents[1] / "tracker"

# Made-up words in Latin letters, plus Greek for one record name and one decision field.
TEST_PACK = """# Test language (zz)

Test pack: only some keys are translated; the others fall back to English.

## Names

- docs = notizo
- artifacts = werko
- STATUS.md = STATO.md
- JOURNAL.md = TAGLIBRO.md
- DECISIONS.md = ΑΠΟΦΑΣΕΙΣ.md
- LESSONS.md = LECIONOJ.md
- RESEARCH.md = ESPLORO.md
- decisions-archive.md = arkivo-decidoj.md

## Status record

- Status = Stato
- Project = Projekto
- Project id = Projekta nomo
- Project root = Projekta radiko
- Name = Nomo
- About = Pri
- Works with = Laboras kun
- Now = Nun
- Focus = Fokuso
- Next action = Sekva ago
- Blocked on = Blokita de
- Tasks = Taskoj
- Needs from you = Bezonoj
- Trail = Spuro
- back to = reen al
- Parked = Parkita
- Batch review from = Arokontrolo de
- todo = farenda
- doing = farata
- blocked = haltita
- done = farita

## Journal record

- Journal = Taglibro
- Summary = Resumo
- Files/assets = Dosieroj

## Lessons record

- Lessons = Lecionoj
- Mitigation = Mildigo

## Research record

- Research = Esploro
- Verdict = Verdikto

## Decisions record

- D = K
- Q = S
- agent-decision = agenta-decido
- joint = komuna
- user-request = uzanta-peto
- OPEN = MALFERMA
- DECIDED = DECIDITA
- WHY = ΓΙΑΤΙ
- WHY ASKED = KIAL DEMANDITA
- OPTIONS = ELEKTEBLOJ
- CHOSE = ELEKTIS
- RECOMMEND = REKOMENDO
- REVISES = REVIZIAS
- TAGS = ETIKEDOJ
- Batch review = Arokontrolo

## Tags

- design = dezajno

## Phrases

- checkpoint saved = konservita
"""


def pack_words(text):
    return dict(re.findall(r"^- (.+?) = (.+)$", text, re.M))


WORDS = pack_words(TEST_PACK)


def records(words, root):
    """The same small project, written with the given words ({} gives the English one)."""
    def w(key):
        return words.get(key, key)

    def d(n):
        return "%s%d" % (w("D"), n)

    def q(label):
        return w("Q") + "-" + label

    decisions = [
        f"2026-09-21 | {w('OPEN')} | {q('4')}: Which finish should the team use? | {w('WHY ASKED')}: Choose the finish "
        f"| {w('OPTIONS')}: {q('4-A')}) Matte; {q('4-B')}) Gloss | {w('RECOMMEND')}: {q('4-B')} | {w('TAGS')}: {w('design')}",
        f"2026-09-21 | {w('user-request')} | DECIDED to use the electric kiln | {w('WHY')}: Cleaner firing "
        f"| {w('CHOSE')}: {q('3-B')} | {w('OPEN')}: 2026-09-20 {q('3')}: Which kiln?",
        f"2026-09-20 | {w('OPEN')} | {q('3')}: Which kiln? | {w('WHY ASKED')}: Plan the firing "
        f"| {w('OPTIONS')}: {q('3-A')}) Gas; {q('3-B')}) Electric",
        f"2026-09-21 | {w('joint')} | {d(21)}: Replace sample 2 | {w('WHY')}: It broke | {w('REVISES')}: {d(2)}",
        f"2026-09-21 | {w('agent-decision')} | {w('Batch review')} {d(1)}-{d(10)} (self review only): 10 kept, 0 improved, "
        f"0 changed, 0 pending | {w('WHY')}: batch review",
    ] + [f"2026-09-20 | {w('agent-decision')} | {d(n)}: Keep sample {n} | {w('WHY')}: Verify sample {n} "
         f"| {w('TAGS')}: {w('design')}" for n in range(20, 1, -1)]
    docs = w("docs")
    return {
        (docs, w("STATUS.md")): f"""# {w('Status')}

## {w('Project')}

**{w('Project id')}:** lang-demo-2026-11-27
**{w('Project root')}:** {root}
**{w('Name')}:** Language demo
**{w('About')}:** Compare two notebooks.
**{w('Works with')}:** none
**{w('Batch review from')}:** {d(1)}

## {w('Now')}

**{w('Focus')}:** Check the ledger.
**{w('Next action')}:** Render both.
**{w('Blocked on')}:** nothing
**{w('Trail')} (Test Session):** Ledger > **Render** | {w('back to')}: Notes
**{w('Parked')} (Test Session):** Polish the glaze notes

## {w('Tasks')}

- [ ] [P1] [epic: Ledger] Measure the sample: Confirm the tolerance ({w('doing')}; owner: Test Session)
- [ ] [P2] Write the summary: Explain the result ({w('blocked')}: data missing)
- [ ] [P2] Order clay: Before the next firing ({w('todo')})
- [x] [P2] Check the clay: Verify the material ({w('done')} 2026-09-20)

## {w('Needs from you')}

- {q('4')}: Which finish should the team use?
""",
        (docs, w("DECISIONS.md")): f"# {w('Decisions')}\n\n" + "\n".join(decisions) + "\n",
        (docs, w("decisions-archive.md")): f"# Archive\n\n2026-09-19 | {w('agent-decision')} | {d(1)}: Keep sample 1 "
                                           f"| {w('WHY')}: Verify sample 1\n",
        (docs, w("JOURNAL.md")): f"""# {w('Journal')}

### 2026-09-21: Test model, Test Session
- **{w('Summary')}:** Recorded the gauge measurement.
- **{w('Files/assets')}:** [Notes](../{w('artifacts')}/notes.md)
""",
        (docs, w("LESSONS.md")): f"# {w('Lessons')}\n\n### Let the clay cool: 2026-09-21\n- **{w('Mitigation')}:** Wait before measuring.\n",
        (docs, w("RESEARCH.md")): f"# {w('Research')}\n\n### 2026-09-21: Surface finish experiment\n"
                                  f"- **{w('Verdict')}:** The glaze needs a new test.\n",
        (w("artifacts"), "notes.md"): "# Notes\n\nMeasured twice.\n",
    }


def write_project(root, words):
    for (folder, name), text in records(words, root).items():
        path = root / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def install_tracker(installed):
    """Copy the tracker as the install does: its code, templates and the language packs beside it."""
    shutil.copytree(TRACKER_SOURCE, installed, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(TRACKER_SOURCE.parent / "languages", installed / "languages")


def install_test_pack(config, text=TEST_PACK, code="zz"):
    """Put a pack among the host's installed packs, builder-languages/ beside its protocol."""
    folder = config / "builder-languages"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (code + ".md")).write_text(text, encoding="utf-8")


def load_tracker():
    spec = importlib.util.spec_from_file_location("trail_language_under_test", TRACKER_SOURCE / "trail.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def without(items, *keys):
    return [{k: v for k, v in item.items() if k not in keys} for item in items]


class TestLanguageTracker(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-language-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.host = self.sandbox / "host"
        self.host.mkdir()
        self.english = self.sandbox / "english project"
        self.local = self.sandbox / "translated project"
        write_project(self.english, {})
        write_project(self.local, WORDS)
        self.trail = load_tracker()
        self.trail.HOST_HOME = str(self.host)
        self.install_pack(TEST_PACK)

    def install_pack(self, text):
        path = self.host / "builder-languages" / "zz.md"
        if text is None:
            path.unlink(missing_ok=True)
        else:
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.trail._LANGUAGE_PACKS.clear()
        self.trail._PROJECT_PACKS.clear()

    def pack(self):
        return self.trail.records_pack("zz")

    def read_both(self, reader):
        return reader(str(self.english)), reader(str(self.local))

    def test_pack_words_and_paths(self):
        pack = self.pack()
        self.assertEqual(pack["DECISIONS.md"], "ΑΠΟΦΑΣΕΙΣ.md")
        self.assertEqual(self.trail.record_path(str(self.local), "DECISIONS.md"),
                         str(self.local / "notizo" / "ΑΠΟΦΑΣΕΙΣ.md"))
        self.assertEqual(self.trail.record_path(str(self.english), "DECISIONS.md"),
                         str(self.english / "docs" / "DECISIONS.md"))
        # A record the translated project lacks still gets its translated name, never an English one.
        self.assertEqual(self.trail.record_path(str(self.local), "journal-archive.md"),
                         str(self.local / "notizo" / "journal-archive.md"))
        self.assertEqual(self.trail.artifacts_dir(str(self.local)), str(self.local / "werko"))
        self.assertEqual(self.trail.artifacts_dir(str(self.english)), str(self.english / "artifacts"))
        self.assertTrue(self.trail.is_project_dir(str(self.local)))
        self.assertTrue(self.trail.is_project_dir(str(self.english)))

    def test_missing_or_malformed_pack_reads_as_no_pack(self):
        for text in (None, "", "not a pack\n- docs = notizo\n", "## Names\n\n- docs = docs\n- STATUS.md = STATUS.md\n"):
            with self.subTest(text=text):
                self.install_pack(text)
                self.assertIsNone(self.pack())
                self.assertFalse(self.trail.is_project_dir(str(self.local)))
                self.assertTrue(self.trail.is_project_dir(str(self.english)))

    def test_unsafe_pack_names_keep_english_names(self):
        self.install_pack(TEST_PACK.replace("- docs = notizo", "- docs = ../notizo"))
        self.assertEqual(self.trail.pack_name(self.pack(), "docs"), "docs")

    def test_same_tasks_questions_ledger_and_batch_state(self):
        english, local = self.read_both(self.trail.parse_status)
        self.assertEqual(len(english["tasks"]), 4)
        self.assertEqual(local, english)
        self.assertEqual([t["status"] for t in local["tasks"]], ["doing", "blocked: data missing", "todo", "done 2026-09-20"])

        english, local = self.read_both(self.trail.parse_decision_sets)
        self.assertEqual([o["text"] for o in local["opens"]], ["Q-4: Which finish should the team use?"])
        self.assertEqual(without(local["opens"], "line"), without(english["opens"], "line"))
        self.assertEqual(local["opens"][0]["rec"], "B")
        self.assertEqual(len(english["originals"]), 23)
        self.assertEqual(without(local["originals"], "line", "okey"), without(english["originals"], "line", "okey"))
        self.assertEqual(local["uncompacted"], english["uncompacted"])

        english, local = self.read_both(self.trail.decision_ledger)
        self.assertEqual(local, english)
        self.assertEqual((english["highest"], english["reviewed"], english["next"], english["baseline"]), (21, 10, 22, 1))
        self.assertEqual(self.trail.batch_window(local, 10), self.trail.batch_window(english, 10))
        self.assertTrue(self.trail.batch_window(local, 10)["due"])

        english, local = self.read_both(self.trail.project_identity)
        self.assertEqual(local, english)
        self.assertEqual(local["trail"], ["Ledger > **Render** | back to: Notes"])
        self.assertEqual(local["parked"], ["Polish the glaze notes"])

    def test_free_text_is_never_mapped(self):
        view = self.trail.english_view(
            "## Taskoj\n\nThe word Taskoj stays, as does K12 and S-4 here.\n- [ ] Farata job (farata)\n- S-5 note\n"
            "## Bezonoj\n\n- S-5: Which glaze?\n",
            "STATUS.md", self.pack())
        self.assertEqual(view, "## Tasks\n\nThe word Taskoj stays, as does K12 and S-4 here.\n- [ ] Farata job (doing)\n- S-5 note\n"
                               "## Needs from you\n\n- Q-5: Which glaze?\n")
        line = "2026-09-21 | komuna | K7: Keep K8 apart | ΓΙΑΤΙ: K9 is fragile | REVIZIAS: K3\r\n"
        self.assertEqual(self.trail.english_view(line, "DECISIONS.md", self.pack()),
                         "2026-09-21 | joint | D7: Keep K8 apart | WHY: K9 is fragile | REVISES: D3\r\n")

    def test_writes_use_the_pack_words(self):
        trail, root = self.trail, str(self.local)
        status = self.local / "notizo" / "STATO.md"
        status.write_text(status.read_text(encoding="utf-8").replace("## Nun", "**Compact decisions at:** 5\n\n## Nun"),
                          encoding="utf-8")
        info = trail.maintenance(root, trail.parse_decision_sets(root))
        self.assertTrue(info["inserted"], info)
        ledger = trail.decision_ledger(root)
        info = trail.batch_maint(root, ledger, trail.REVIEW_DEFAULT, write=True)
        self.assertTrue(info["inserted"], info)
        again = trail.batch_maint(root, trail.decision_ledger(root), trail.REVIEW_DEFAULT, write=True)
        self.assertTrue(again["open"])
        self.assertFalse(again["inserted"])
        text = status.read_text(encoding="utf-8")
        self.assertIn("follow the steps in the ΑΠΟΦΑΣΕΙΣ.md header (farenda; owner: none)", text)
        self.assertEqual(text.count("Arokontrolo: K11-K20 (10 numbered decisions)"), 1)
        self.assertIn("in notizo/ΑΠΟΦΑΣΕΙΣ.md (farenda; owner: none)", text)
        self.assertNotIn("(todo", text)
        self.assertFalse((self.local / "docs").exists())
        self.assertFalse((self.local / "artifacts").exists())
        self.assertTrue((self.local / "werko" / "usage-log.jsonl").is_file())
        # The tracker reads its own reminders back as open tasks.
        titles = [t["title"] for t in trail.parse_status(root)["tasks"] if t["status"] == "todo"]
        self.assertEqual(len(titles), 3)

        status.write_text(status.read_text(encoding="utf-8").replace("**Nomo:** Language demo\n", "")
                          .replace("**Pri:** Compare two notebooks.\n", ""), encoding="utf-8")
        new, want, _note = trail.identity_fill_text(status.read_text(encoding="utf-8"), None, self.pack())
        self.assertEqual(want, ["**Nomo:** lang-demo", "**Pri:** Not described yet."])
        self.assertIn("**Projekta radiko:** %s\n**Nomo:** lang-demo\n" % root, new)


class TestLanguageRender(unittest.TestCase):
    """End to end through the installed tracker, as test_dashboard.py runs it."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-language-render-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.profile = self.sandbox / "profile"
        (self.profile / "Documents").mkdir(parents=True)
        (self.profile / ".builder").mkdir()
        self.env = os.environ.copy()
        for name in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT", "TRAIL_STATS"):
            self.env.pop(name, None)
        self.env.update(HOME=str(self.profile), USERPROFILE=str(self.profile), CODEX_HOME=str(self.profile / ".codex"),
                        CLAUDE_CONFIG_DIR=str(self.profile / ".claude"),
                        BUILDER_PROJECTS_LIST=str(self.profile / ".builder" / "projects.md"),
                        BUILDER_TEMPLATE=str(self.sandbox / "unused template"), PYTHONDONTWRITEBYTECODE="1",
                        PYTHONUTF8="1", TRAIL_STATS="1", TRAIL_DISPLAY_ROOT="project")
        self.english = self.sandbox / "english project"
        self.local = self.sandbox / "translated project"
        write_project(self.english, {})
        write_project(self.local, WORDS)

    def install(self, host, pack=True):
        config = self.profile / ("." + host)
        installed = config / "builder-kit" / "tracker-3.0.0"
        install_tracker(installed)
        if pack:
            install_test_pack(config)
        return installed / "trail.py"

    def run_tracker(self, script, *args, cwd=None, payload=None):
        result = subprocess.run([sys.executable, str(script), *map(str, args)], cwd=cwd or self.sandbox, env=self.env,
                                input=json.dumps(payload) if payload is not None else "", capture_output=True,
                                text=True, encoding="utf-8", timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def render(self, script, root):
        output = self.run_tracker(script, "--host", "codex", "render", root)
        stats = json.loads(next(line[6:] for line in output.splitlines() if line.startswith("STATS ")))
        return stats, self.project_view(stats["key"])

    def project_view(self, key):
        """Return the project's view as the kit hub stores it."""
        hub = (self.profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        return re.search(r'<template data-project="%s"[^>]*>(.*?)</template>' % re.escape(key), hub, re.S).group(1)

    @staticmethod
    def comparable(stats):
        # Both fixture folders carry one Project id, so the folder rendered second shows under its own hub key.
        drop = ("bytes", "ctx_total", "ctx_ld_share", "ctx_research", "ctx_archives", "est_cost", "key")
        return {k: v for k, v in stats.items() if k not in drop}

    @staticmethod
    def steady(html):
        # Each render draws a fresh script nonce and stamps the time; nothing else may differ.
        html = re.sub(r"nonce-?[=\"']*[0-9a-f]{48}", "NONCE", html)
        return re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", "TIME", html)

    def test_translated_project_renders_like_the_english_one(self):
        script = self.install("codex")
        english_stats, english_html = self.render(script, self.english)
        local_stats, local_html = self.render(script, self.local)
        self.assertEqual(self.comparable(local_stats), self.comparable(english_stats))
        self.assertTrue(english_stats["batch"]["due"])
        self.assertEqual((english_stats["batch"]["first"], english_stats["batch"]["last"]), (11, 20))
        self.assertEqual(english_stats["ledger"]["next"], 22)
        self.assertEqual(english_stats["awaiting"], 1)
        for visible in ("Measure the sample", "Which finish should the team use?", "Batch review due for <bdi",
                        "Let the clay cool", "Surface finish experiment", "Recorded the gauge measurement", "notes.md"):
            with self.subTest(visible=visible):
                self.assertIn(visible, english_html)
                self.assertIn(visible, local_html)
        # IDs show as each project writes them.
        self.assertIn('Batch review due for <bdi translate="no">D11-D20</bdi>.', english_html)
        self.assertIn('Batch review due for <bdi translate="no">K11-K20</bdi>.', local_html)
        self.assertIn('data-qid translate="no">Q-4</bdi>', english_html)
        self.assertIn('data-qid translate="no">S-4</bdi>', local_html)
        self.assertFalse((self.local / "artifacts").exists())
        self.assertFalse((self.local / "docs").exists())

    def test_translated_project_counts_assistant_tokens_like_the_english_one(self):
        script = self.install("codex")
        expected, _ = write_assistant_logs(self.profile, self.english, "english")
        write_assistant_logs(self.profile, self.local, "translated")
        english_stats, english_html = self.render(script, self.english)
        local_stats, local_html = self.render(script, self.local)
        want = {k: {"tokens": v["tokens"], "output": v["written"], "sessions": v["sessions"]} for k, v in expected.items()}
        for stats, html in ((english_stats, english_html), (local_stats, local_html)):
            self.assertEqual({k: {f: v[f] for f in ("tokens", "output", "sessions")} for k, v in stats["assistants"].items()}, want)
            self.assertEqual(stats["tokens"], 1640 + 3200 + 595)
            self.assertIn("Tokens by assistant", html)

    def test_english_project_is_unchanged_by_an_installed_pack(self):
        bare = self.install("codex", pack=False)
        self.render(bare, self.english)  # the first render also writes the artifact view pages
        bare_stats, bare_html = self.render(bare, self.english)
        files = {p: p.read_bytes() for p in self.english.rglob("*.md")}
        install_test_pack(self.profile / ".codex")
        stats, html = self.render(bare, self.english)
        self.assertEqual(stats, bare_stats)
        self.assertEqual(self.steady(html), self.steady(bare_html))
        self.assertEqual({p: p.read_bytes() for p in self.english.rglob("*.md")}, files)

    def test_claude_stop_writes_the_batch_reminder_in_the_pack_words(self):
        script = self.install("claude")
        status = self.local / "notizo" / "STATO.md"
        for turn in range(2):
            sid = "language-stop-%d" % turn
            transcript = self.sandbox / (sid + ".jsonl")
            transcript.write_text(json.dumps({"type": "assistant", "timestamp": "2026-09-21T12:00:00Z", "message": {
                "id": sid, "model": "claude-sonnet-4-6", "usage": {"input_tokens": 10}}}) + "\n", encoding="utf-8")
            self.run_tracker(script, "--host", "claude", "stop", cwd=self.local, payload={
                "cwd": str(self.local), "session_id": sid, "transcript_path": str(transcript), "hook_event_name": "Stop"})
        text = status.read_text(encoding="utf-8")
        self.assertEqual(text.count("Arokontrolo: K11-K20"), 1)
        self.assertIn("- [ ] [P0] [plan: Maintenance] Arokontrolo: K11-K20", text)
        self.assertTrue((self.local / "werko" / "usage-log.jsonl").is_file())
        self.assertTrue((self.profile / ".builder" / "kit-hub.html").is_file())
        self.assertFalse((self.local / "werko" / "trail-map.html").exists())
        self.assertFalse((self.local / "artifacts").exists())


if __name__ == "__main__":
    unittest.main()
