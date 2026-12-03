# ABOUTME: Tests install.py: answers, plan, choose, apply, verify and migrate, on scratch profiles only.
# ABOUTME: Earlier kits and projects are rebuilt from the kit's Git history; those tests skip without it.

import importlib.util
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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import install  # noqa: E402

TODAY = "2026-11-29"
# Release references used to install historical fixtures.
# The version this checkout installs, read from its entry file.
KIT_VERSION = install.VERSION_RE.search((ROOT / "global" / "CLAUDE.md").read_text(encoding="utf-8")).group(1)
RELEASES = [("1.4", "v1.4"), ("1.5", "v1.5"), ("2.0.1", "643f9a4"), ("2.1.0", "9786222"), ("2.1.1", "cd2b235"),
            ("2.2.0", "ba956e8"), ("2.3.0", "v2.3.0"), ("2.3.1", "v2.3.1"), ("3.0.0", "5f0e010")]


def git_show(ref, path):
    out = subprocess.run(["git", "-C", str(ROOT), "show", "%s:%s" % (ref, path)], capture_output=True)
    return out.stdout if out.returncode == 0 else None


def git_ls(ref, prefix):
    out = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "--name-only", ref, "--", prefix], capture_output=True, text=True)
    return out.stdout.split() if out.returncode == 0 else []


def history_available():
    return shutil.which("git") is not None and git_show("v1.4", "global/CLAUDE.md") is not None


class Scratch(unittest.TestCase):
    """A scratch home; every command gets --home, so nothing reaches the real profile."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-install-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.home = self.box / "home"
        self.home.mkdir()
        self.claude = self.home / ".claude"
        self.builder = self.home / ".builder"
        os.environ["BUILDER_KIT_TODAY"] = TODAY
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
        values.setdefault("Assistants", "Claude Code")
        values.setdefault("Name", "Robin")
        # Start without a projects list so fixtures can opt in to project registration.
        values.setdefault("Projects_list", "no")
        for label, value in values.items():
            label = label.replace("_", " ")
            text, n = re.subn(r"(?m)^- %s:.*$" % re.escape(label), lambda m: "- %s: %s" % (label, value), text)
            self.assertEqual(n, 1, label)
        path.write_text(text, encoding="utf-8")
        return path

    def plan(self):
        code, out = self.run_cmd("plan")
        self.assertEqual(code, 0, out)
        return json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))

    def choose_all(self, data, choice=None):
        for a in data["actions"]:
            if a["conflict"]:
                c = choice if choice in a["choices"] else a.get("recommend") or a["choices"][0]
                code, out = self.run_cmd("choose", a["id"], c)
                self.assertEqual(code, 0, out)

    def apply(self):
        code, out = self.run_cmd("apply")
        self.assertEqual(code, 0, out)
        return out

    def tree(self):
        return sorted(p.relative_to(self.home).as_posix() for p in self.home.rglob("*") if p.is_file())


class TestAnswers(Scratch):
    def test_the_answers_file_lists_every_question_with_its_reason_and_defaults(self):
        self.run_cmd("answers")
        text = (self.builder / install.ANSWERS_MD).read_text(encoding="utf-8")
        for label, default, _why in install.FIELDS:
            self.assertIn("- %s: %s" % (label, default), text)
        self.assertEqual(text.count("  Why: "), len(install.FIELDS))
        for word in ("Hooks mode", "Role files", "Kit hub", "Projects list", "Records language", "Keep Claude Code chats"):
            self.assertIn(word, text)

    def test_plan_refuses_incomplete_answers_and_writes_nothing(self):
        path = self.answers(Name="")
        code, out = self.run_cmd("plan")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("Name", out)
        self.assertFalse((self.builder / install.PLAN_JSON).exists())
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"(?m)^- Tone:.*\n", "", text.replace("- Name: ", "- Name: Robin")), encoding="utf-8")
        code, out = self.run_cmd("plan")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("missing lines: Tone", out)
        path.write_text(path.read_text(encoding="utf-8") + "- Colour: blue\n", encoding="utf-8")
        code, out = self.run_cmd("plan")
        self.assertIn("lines I do not know: Colour", out)
        self.assertEqual(self.tree(), [".builder/install-answers.md"])

    def test_an_unknown_language_or_assistant_is_refused(self):
        self.answers(Language="Klingon")
        code, out = self.run_cmd("plan")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("Language", out)
        self.answers(Assistants="Claude Code, Notepad")
        code, out = self.run_cmd("plan")
        self.assertIn("Notepad", out)


class TestReviewCounts(Scratch):
    def test_a_count_is_written_into_the_preferences_and_a_bad_count_is_refused(self):
        self.answers(Decision_review="every 15, no blind reviewer", Lesson_compaction="every 12")
        self.plan()
        self.apply()
        text = (self.claude / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("- Decision review: every 15, no blind reviewer", text)
        self.assertIn("- Lesson compaction: every 12", text)
        self.answers(Decision_review="every 2, with a blind reviewer")
        code, out = self.run_cmd("plan")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("Decision review", out)
        self.answers(Lesson_compaction="every 100")
        code, out = self.run_cmd("plan")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("Lesson compaction", out)

    def test_an_older_answers_file_without_the_lesson_line_still_plans(self):
        path = self.answers()
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"(?m)^- Lesson compaction:.*\n(?:  Why:.*\n)?", "", text), encoding="utf-8")
        self.assertEqual(self.plan()["kind"], "install")


class TestFreshInstall(Scratch):
    def test_plan_lists_every_file_and_writes_only_the_plan(self):
        self.answers(Role="garden designer")
        before = self.tree()
        data = self.plan()
        self.assertEqual(self.tree(), sorted(before + [".builder/install-plan.json", ".builder/install-plan.md"]))
        self.assertEqual(data["kind"], "install")
        targets = {a["target"]: a for a in data["actions"]}
        entry = install.fwd(self.claude / "CLAUDE.md")
        self.assertIn(entry, targets)
        self.assertIn("Preferred name or nickname: Robin. Call me Robin.", targets[entry]["diff"])
        self.assertIn("Role: garden designer.", targets[entry]["diff"])
        self.assertIn(install.fwd(self.claude / "builder-protocol.md"), targets)
        packs = [t for t in targets if "/builder-languages/" in t]
        self.assertEqual(len(packs), 21)
        skills = {t.split("/skills/")[1].split("/")[0] for t in targets if "/.claude/skills/" in t}
        self.assertEqual(len(skills), 16)
        self.assertNotIn("full-audit", skills)
        self.assertTrue(any("/builder-template/docs/STATUS.md" in t for t in targets))
        self.assertFalse(any(a["conflict"] for a in data["actions"]))
        self.assertTrue(all(a["action"] == "create" and a["reason"] and a["diff"] for a in data["actions"]))
        md = (self.builder / install.PLAN_MD).read_text(encoding="utf-8")
        self.assertIn(entry, md)
        self.assertNotRegex(md, "[%s%s]" % (chr(0x2013), chr(0x2014)))

    def test_same_answers_and_files_give_the_same_plan_bytes(self):
        self.answers(Hooks="yes", Role_files="yes", Kit_hub="on", Projects_list="yes")
        self.plan()
        first = [(self.builder / n).read_bytes() for n in (install.PLAN_MD, install.PLAN_JSON)]
        self.plan()
        second = [(self.builder / n).read_bytes() for n in (install.PLAN_MD, install.PLAN_JSON)]
        self.assertEqual(first, second)

    def test_apply_then_verify_passes_and_a_second_plan_is_empty(self):
        self.answers(Hooks="yes", Hooks_mode="stop", Role_files="yes", Role_models_Claude_Code="Orchestrator=Opus latest, Helper=Sonnet latest, Reviewer=auto, Decision audit=auto",
                     Keep_Claude_Code_chats_for_a_year="yes", Projects_list="yes", Optional_skills="full-audit")
        self.plan()
        out = self.apply()
        self.assertIn("Created", out)
        entry = (self.claude / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("Kit version %s" % KIT_VERSION, entry)
        self.assertIn("- Projects list: %s" % install.fwd(self.builder / "projects" / "projects.md"), entry)
        self.assertIn("Helper=Sonnet latest", entry)
        helper = (self.claude / "agents" / "builder-helper.md").read_text(encoding="utf-8")
        self.assertIn("\nmodel: sonnet\n", helper)
        reviewer = (self.claude / "agents" / "builder-reviewer.md").read_text(encoding="utf-8")
        self.assertIn("# model:", reviewer)
        settings = json.loads((self.claude / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["cleanupPeriodDays"], 365)
        self.assertEqual(settings["permissions"]["allow"], ["Edit(~/.builder/projects/**)"])
        stop = settings["hooks"]["Stop"][0]["hooks"][0]["command"]
        self.assertIn("hook claude Stop --block", stop)
        self.assertIn("tracker-%s/trail.py" % KIT_VERSION, stop)
        self.assertTrue((self.claude / "builder-kit" / "tracker-3.0.1" / "trail.py").is_file())
        self.assertTrue((self.claude / "builder-kit" / "tracker-3.0.1" / "install.py").is_file())
        self.assertTrue((self.claude / "builder-kit" / "install.py").is_file())
        self.assertTrue((self.claude / "skills" / "full-audit" / "SKILL.md").is_file())
        self.assertEqual((self.builder / "projects" / "projects.md").read_text(encoding="utf-8"), "# Builder projects\n")
        manifest = json.loads((self.builder / install.MANIFEST).read_text(encoding="utf-8"))
        self.assertEqual(manifest["last"]["action"], "install")
        self.assertEqual(manifest["last"]["version"], KIT_VERSION)
        self.assertIn(install.fwd(self.claude / "CLAUDE.md"), manifest["files"])
        self.assertFalse((self.builder / install.PLAN_JSON).exists())
        code, out = self.run_cmd("verify")
        self.assertEqual(code, 0, out)
        data = self.plan()
        self.assertEqual(data["actions"], [], [a["target"] for a in data["actions"]])
        self.assertEqual(data["kind"], "update")

    def test_verify_reports_a_changed_file_in_plain_words(self):
        self.answers()
        self.plan()
        self.apply()
        skill = self.claude / "skills" / "checkpoint" / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8") + "\nMy own line.\n", encoding="utf-8")
        (self.claude / "builder-protocol.md").unlink()
        code, out = self.run_cmd("verify")
        self.assertEqual(code, install.EXIT_DIFFERS)
        self.assertIn("Edited: %s" % install.fwd(skill), out)
        self.assertIn("Missing: %s" % install.fwd(self.claude / "builder-protocol.md"), out)

    def test_verify_without_a_manifest_says_so(self):
        code, out = self.run_cmd("verify")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("No manifest", out)

    def test_apply_refuses_when_a_file_changed_after_the_plan(self):
        self.answers()
        self.plan()
        self.claude.mkdir()
        (self.claude / "CLAUDE.md").write_text("# My own rules\n", encoding="utf-8")
        code, out = self.run_cmd("apply")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("changed since the plan was made", out)
        self.assertEqual((self.claude / "CLAUDE.md").read_text(encoding="utf-8"), "# My own rules\n")

    def test_apply_refuses_a_changed_answers_file(self):
        path = self.answers()
        self.plan()
        path.write_text(path.read_text(encoding="utf-8").replace("- Name: Robin", "- Name: Sam"), encoding="utf-8")
        code, out = self.run_cmd("apply")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertFalse((self.claude / "CLAUDE.md").exists())

    def test_a_project_named_in_the_answers_is_set_up_in_its_records_language(self):
        proj = self.box / "Meals"
        proj.mkdir()
        self.answers(Set_up_a_project=str(proj), Language="Türkçe (tr)")
        self.plan()
        self.apply()
        status = (proj / "belgeler" / "DURUM.md").read_text(encoding="utf-8")
        self.assertIn("**Proje kimliği:** Meals-%s" % TODAY, status)
        self.assertIn("**Proje klasörü:** %s" % install.fwd(proj), status)
        self.assertRegex(status, r"(?m)^- Kayıt dili: tr$")
        self.assertTrue((proj / "AGENTS.md").is_file())
        entry = (self.claude / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("- Language: Türkçe (tr). Replies and the kit hub use it.", entry)
        self.assertIn("- Records language: Türkçe (tr).", entry)

    def test_a_kit_text_the_kit_wrote_and_nobody_changed_is_updated_without_a_question(self):
        self.answers()
        self.plan()
        self.apply()
        skill = self.claude / "skills" / "log-lesson" / "SKILL.md"
        manifest_path = self.builder / install.MANIFEST
        # As if a build of the kit with another text of this skill, matching no release, had installed it.
        older = b"---\nname: log-lesson\ndescription: An unreleased build's text.\n---\n\nOld steps.\n"
        skill.write_bytes(older)
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        rec = m["files"][install.fwd(skill)]
        rec["sha256"] = rec["base"] = install.store_text(self.builder, older)
        manifest_path.write_text(json.dumps(m), encoding="utf-8")
        act = next(a for a in self.plan()["actions"] if a["target"] == install.fwd(skill))
        self.assertFalse(act["conflict"])
        self.assertIn("had not changed", act["reason"])
        # A text the owner changed from that build's, approved as their own edit, is theirs: the kit asks.
        edited = older.replace(b"Old steps.", b"My own steps.")
        skill.write_bytes(edited)
        rec["sha256"] = install.store_text(self.builder, edited)
        rec["source"] = "hub edit"
        manifest_path.write_text(json.dumps(m), encoding="utf-8")
        act = next(a for a in self.plan()["actions"] if a["target"] == install.fwd(skill))
        self.assertTrue(act["conflict"])
        self.assertEqual(act["choices"], ["merge", "kit", "mine"])

    def test_a_set_up_projects_records_are_its_own_to_change(self):
        proj = self.box / "Meals"
        proj.mkdir()
        self.answers(Set_up_a_project=str(proj))
        self.plan()
        self.apply()
        status = proj / "docs" / "STATUS.md"
        status.write_text(status.read_text(encoding="utf-8") + "\n- [ ] [P1] [plan: Cook] Buy rice: dinner (todo)\n", encoding="utf-8")
        code, out = self.run_cmd("verify")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.plan()["actions"], [])

    def test_the_summary_names_the_project_folder_outside_the_home(self):
        proj = self.box / "Meals"
        proj.mkdir()
        self.answers(Set_up_a_project=str(proj))
        self.plan()
        text = (self.builder / install.PLAN_MD).read_text(encoding="utf-8")
        summary = text.split("## Summary", 1)[1].split("##", 1)[0]
        self.assertIn("- %s: 2 new" % install.fwd(proj), summary)
        self.assertIn("- %s/docs: 5 new" % install.fwd(proj), summary)
        self.assertNotIn("%s/%s" % (install.fwd(self.home), install.fwd(self.box)[:2]), summary)


class TestThreeAssistants(Scratch):
    def test_codex_and_antigravity_get_their_own_folders_roles_and_hooks(self):
        self.answers(Assistants="Claude Code, Codex, Antigravity CLI", Role_files="yes", Hooks="Claude Code=no; Codex=yes; Antigravity CLI=yes",
                     Role_models_Codex="Orchestrator=host default, Helper=gpt-6.2-sol, Reviewer=Sol latest, Decision audit=auto",
                     Role_models_Antigravity_CLI="Orchestrator=host default, Helper=Gemini Flash latest, Reviewer=Gemini Neon latest, Decision audit=auto",
                     Plans="Claude Code=Max; Codex=Plus")
        self.plan()
        self.apply()
        codex, gemini = self.home / ".codex", self.home / ".gemini"
        self.assertIn("- Plans: Codex=Plus", (codex / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertIn("- Plans: Claude Code=Max", (self.claude / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertIn("Antigravity CLI (Orchestrator=host default, Helper=Gemini Flash latest", (gemini / "GEMINI.md").read_text(encoding="utf-8"))
        self.assertTrue((self.home / ".agents" / "skills" / "checkpoint" / "SKILL.md").is_file())
        self.assertTrue((gemini / "config" / "skills" / "checkpoint" / "SKILL.md").is_file())
        helper = (codex / "agents" / "builder_helper.toml").read_text(encoding="utf-8")
        self.assertIn('\nmodel = "gpt-6.2-sol"\n', helper)
        self.assertIn('# model = ""', (codex / "agents" / "builder_reviewer.toml").read_text(encoding="utf-8"))
        self.assertIn("\nmodel: flash\n", (gemini / "config" / "agents" / "builder-helper.md").read_text(encoding="utf-8"))
        self.assertIn("\nmodel: pro\n", (gemini / "config" / "agents" / "builder-reviewer.md").read_text(encoding="utf-8"))
        codex_hooks = json.loads((codex / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("hook codex Stop", codex_hooks["hooks"]["Stop"][0]["hooks"][0]["command"])
        agy_hooks = json.loads((gemini / "config" / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(set(agy_hooks), {"builder-kit"})
        self.assertIn("hook antigravity Stop", agy_hooks["builder-kit"]["Stop"][0]["command"])
        self.assertFalse((self.claude / "settings.json").exists())
        for host in ("codex", "antigravity"):
            self.assertTrue((self.home / (".codex" if host == "codex" else ".gemini") / "builder-kit" / "tracker-3.0.1" / "trail.py").is_file())
        self.assertEqual(self.run_cmd("verify")[0], 0)
        self.assertEqual(self.plan()["actions"], [])

    def test_antigravity_hooks_go_under_their_own_name_and_the_users_named_hooks_stay(self):
        cfg = self.home / ".gemini" / "config"
        cfg.mkdir(parents=True)
        own = {"lint-checker": {"PostToolUse": [{"matcher": "run_command", "hooks": [{"type": "command", "command": "lint.cmd"}]}]}}
        # Put events at the top level to exercise repair of hooks the CLI cannot read.
        old = dict(own, Stop=[{"type": "command", "command": "\"py\" \"x/trail.py\" hook antigravity Stop || echo {}"}])
        (cfg / "hooks.json").write_text(json.dumps(old), encoding="utf-8")
        self.answers(Assistants="Antigravity CLI", Hooks="yes")
        self.plan()
        self.apply()
        data = json.loads((cfg / "hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(set(data), {"lint-checker", "builder-kit"})
        self.assertEqual(data["lint-checker"], own["lint-checker"])
        self.assertEqual(set(data["builder-kit"]), {"SessionStart", "PreToolUse", "PreInvocation", "Stop"})
        self.assertEqual(self.run_cmd("check")[0], 0)
        self.assertEqual(self.plan()["actions"], [])

    def test_a_scratch_home_from_the_environment_cannot_be_overridden(self):
        os.environ["BUILDER_KIT_HOME"] = str(self.home)
        self.addCleanup(os.environ.pop, "BUILDER_KIT_HOME", None)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = install.main(["--home", str(self.box / "elsewhere"), "answers"])
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("BUILDER_KIT_HOME", buf.getvalue())
        self.assertFalse((self.box / "elsewhere").exists())


class TestExistingSetups(Scratch):
    def test_own_instructions_skills_and_hooks_are_kept(self):
        self.claude.mkdir()
        (self.claude / "CLAUDE.md").write_text("# My rules\n\nAlways answer in haiku.\n", encoding="utf-8")
        own_skill = self.claude / "skills" / "my-skill" / "SKILL.md"
        own_skill.parent.mkdir(parents=True)
        own_skill.write_text("---\nname: my-skill\ndescription: mine\n---\n", encoding="utf-8")
        edited = self.claude / "skills" / "checkpoint" / "SKILL.md"
        edited.parent.mkdir(parents=True)
        edited.write_text("my own checkpoint\n", encoding="utf-8")
        own_hook = {"type": "command", "command": "echo mine"}
        (self.claude / "settings.json").write_text(json.dumps({"model": "opus", "hooks": {"Stop": [{"hooks": [own_hook]}]}}), encoding="utf-8")
        self.answers(Hooks="yes")
        data = self.plan()
        conflicts = {a["target"]: a for a in data["actions"] if a["conflict"]}
        entry = conflicts[install.fwd(self.claude / "CLAUDE.md")]
        self.assertEqual(entry["choices"], ["merge", "kit", "mine"])
        self.assertEqual(entry["choice"], "")
        self.assertIn(install.fwd(edited), conflicts)
        self.assertNotIn(install.fwd(own_skill), {a["target"] for a in data["actions"]})
        code, out = self.run_cmd("apply")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("waits for choices", out)
        # The owner edits the plan file by hand: merge the instructions, keep the edited skill.
        md = (self.builder / install.PLAN_MD).read_text(encoding="utf-8")
        for a in conflicts.values():
            pick = "merge" if a["target"].endswith("CLAUDE.md") else "mine"
            md = re.sub(r"(### %s\..*?- Choice:)[^\n]*" % a["id"], lambda m: m.group(1) + " " + pick, md, count=1, flags=re.S)
        (self.builder / install.PLAN_MD).write_text(md, encoding="utf-8")
        self.apply()
        custom = (self.claude / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertTrue(custom.startswith("# My rules\n\nAlways answer in haiku.\n"))
        self.assertIn(install.READ_LINE, custom)
        self.assertIn("Call me Robin", (self.claude / install.ENTRY_SIDE).read_text(encoding="utf-8"))
        self.assertEqual(edited.read_text(encoding="utf-8"), "my own checkpoint\n")
        self.assertTrue(own_skill.is_file())
        settings = json.loads((self.claude / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["model"], "opus")
        self.assertEqual(settings["hooks"]["Stop"][0]["hooks"][0], own_hook)
        self.assertEqual(len(settings["hooks"]["Stop"]), 2)
        backups = list((self.builder / "backups").glob("*/.claude/settings.json"))
        self.assertEqual(len(backups), 1)
        self.assertIn("echo mine", backups[0].read_text(encoding="utf-8"))
        self.assertTrue(list((self.builder / "backups").glob("*/.claude/CLAUDE.md")))
        again = self.plan()
        self.assertEqual(again["actions"], [], [a["target"] for a in again["actions"]])

    def test_a_translated_setup_is_left_alone_unless_the_owner_chooses(self):
        self.claude.mkdir()
        lines = ["# Claude Code için Builder", "", "Kit version 2.3.1 (2026-10-03).", "",
                 "<!-- PERSONALIZE: kendi tercihlerin. -->", "- Preferred name or nickname: Ayşe. Call me Ayşe.",
                 "- Language: Türkçe.", "<!-- /PERSONALIZE -->", ""]
        for i in range(8):
            lines += ["Bu paragraf protokolün kendi sözlerimle yazılmış %d. bölümüdür ve her oturumda okunur." % i, ""]
        (self.claude / "CLAUDE.md").write_text("\n".join(lines), encoding="utf-8")
        (self.claude / "builder-protocol.md").write_text("\n\n".join(
            "Protokolün %d. bölümü, Türkçeye çevrilmiş ve kendi sözlerimle yeniden yazılmıştır." % i for i in range(10)), encoding="utf-8")
        self.answers(Name="Ayşe", Language="Türkçe (tr)")
        data = self.plan()
        self.assertIn("adapted", " ".join(data["notes"]))
        conflict_targets = {a["target"]: a for a in data["actions"] if a["conflict"]}
        for name in ("CLAUDE.md", "builder-protocol.md"):
            act = conflict_targets[install.fwd(self.claude / name)]
            self.assertEqual(act["recommend"], "mine")
        self.choose_all(data, "mine")
        self.apply()
        self.assertIn("Bu paragraf", (self.claude / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertIn("Protokolün", (self.claude / "builder-protocol.md").read_text(encoding="utf-8"))
        self.assertEqual(self.plan()["actions"], [])


@unittest.skipUnless(history_available(), "needs the kit's Git history and tags")
class TestEarlierKits(Scratch):
    def install_release(self, ref, codex=False):
        """Install an earlier release as its INSTALL.md did: the entry personalised, the protocol and skills beside it."""
        entry = git_show(ref, "global/CLAUDE.md").decode("utf-8")
        m = install.PERSONALIZE_RE.search(entry)
        block = m.group(2).replace("Alex", "Sam").replace("Trail HTML: off", "Trail HTML: on")
        block += "- Always cite the file you changed.\n"
        entry = entry[:m.start(2)] + block + entry[m.end(2):]
        self.claude.mkdir(parents=True, exist_ok=True)
        (self.claude / "CLAUDE.md").write_text(entry, encoding="utf-8")
        proto = git_show(ref, "PROTOCOL.md")
        if proto:
            (self.claude / "builder-protocol.md").write_bytes(proto)
        for rel in git_ls(ref, "skills"):
            target = self.claude / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(git_show(ref, rel))
        return install.VERSION_RE.search(entry).group(1)

    def test_each_earlier_release_upgrades_with_its_preferences_mapped(self):
        for version, ref in RELEASES:
            with self.subTest(version=version):
                shutil.rmtree(self.home)
                self.home.mkdir()
                found = self.install_release(ref)
                self.answers(**{k.replace(" ", "_"): v for k, v in self.prefilled().items()})
                data = self.plan()
                self.assertEqual(data["from_version"], found)
                self.assertEqual(data["kind"], "upgrade" if install.version_tuple(found) < install.version_tuple(KIT_VERSION) else "update")
                entry_act = next(a for a in data["actions"] if a["target"] == install.fwd(self.claude / "CLAUDE.md"))
                self.assertFalse(entry_act["conflict"], entry_act["reason"])
                skills = [a for a in data["actions"] if "/skills/" in a["target"] and a["conflict"]]
                self.assertEqual(skills, [], [a["target"] for a in skills])
                self.apply()
                text = (self.claude / "CLAUDE.md").read_text(encoding="utf-8")
                self.assertIn("Call me Sam", text)
                self.assertIn("- Always cite the file you changed.", text)
                self.assertIn("- Language: English (en).", text)
                self.assertIn("- Records language: English (en).", text)
                self.assertNotIn("Trail HTML", text)
                if version == "3.0.0":
                    self.assertIn("- Kit hub: on", text)
                self.assertNotIn("@./builder-protocol.md", text)
                code, out = self.run_cmd("verify")
                self.assertEqual(code, 0, out)
                self.assertEqual(self.plan()["actions"], [])

    def prefilled(self):
        code, out = self.run_cmd("answers", "--force")
        self.assertEqual(code, 0, out)
        vals = install.parse_answers((self.builder / install.ANSWERS_MD).read_text(encoding="utf-8"))
        self.assertEqual(vals["Name"], "Sam")
        self.assertEqual(vals["Assistants"], "Claude Code")
        return {"Name": vals["Name"]}

    def test_a_1x_import_install_moves_its_preferences_into_a_separate_entry(self):
        self.install_release("v1.5")
        old = (self.claude / "CLAUDE.md").read_text(encoding="utf-8")
        (self.claude / "builder-protocol.md").write_text(old, encoding="utf-8")
        (self.claude / "CLAUDE.md").write_text("# Mine\n\nKeep replies short.\n\n@builder-protocol.md\n", encoding="utf-8")
        self.answers(Name="Sam")
        data = self.plan()
        entry = next(a for a in data["actions"] if a["target"] == install.fwd(self.claude / "CLAUDE.md"))
        self.assertEqual(entry["choices"], ["merge", "mine"])
        self.choose_all(data, "merge")
        self.apply()
        self.assertEqual((self.claude / "CLAUDE.md").read_text(encoding="utf-8"), "# Mine\n\nKeep replies short.\n\n%s\n" % install.READ_LINE)
        side = (self.claude / install.ENTRY_SIDE).read_text(encoding="utf-8")
        self.assertIn("Call me Sam", side)
        self.assertIn("Kit version %s" % KIT_VERSION, side)
        self.assertEqual((self.claude / "builder-protocol.md").read_bytes(), (ROOT / "PROTOCOL.md").read_bytes())


def project_from(ref, root, epics=False):
    """A project in the format a release's template gave, with real-looking entries."""
    docs = root / "docs"
    docs.mkdir(parents=True)
    for rel in git_ls(ref, "project-template/docs"):
        (docs / Path(rel).name).write_bytes(git_show(ref, rel))
    status = git_show(ref, "project-template/docs/STATUS.md").decode("utf-8")
    head = re.match(r"(?s)(.*?-->\n)", status).group(1)
    ident = "## Project\n\n**Project id:** shop-2026-09-20\n**Project root:** %s\n\n" % install.fwd(root) if "## Project" in status else ""
    epic = "[epic: Launch] " if epics else ""
    body = (head + "\n" + ident + "## Now\n\n**Focus:** Open the corner shop online.\n**Next action:** Build the cart.\n"
            "**Blocked on:** nothing\n\n## Tasks\n\n"
            "- [ ] [P0] %sBuild the cart: customers cannot buy yet (in progress, owner Brass Heron)\n"
            "- [ ] [P1] %sWrite the terms: needed before launch (todo)\n"
            "- [x] [P2] Pick a font: the brand needs one (done 2026-09-21)\n" % (epic, epic))
    if epics:
        body += ("\n## Needs from you\n\n- **Ask 01 " + chr(0x2014) + " Shipping price:** what to charge below 50 euros; it unblocks the cart.\n")
    (docs / "STATUS.md").write_text(body, encoding="utf-8")
    dec = git_show(ref, "project-template/docs/DECISIONS.md").decode("utf-8")
    dec = re.sub(r"(?s)<!-- EXAMPLE.*?-->\n?", "", dec)
    dec = dec.rstrip("\n") + ("\n\n2026-09-22 | OPEN | Which payment provider? | WHY ASKED: the cart needs one | OPTIONS: A) Stripe; B) Mollie\n"
                              "2026-09-21 | agent-decision | D1: Use a static site | WHY: cheap to host\n")
    (docs / "DECISIONS.md").write_text(dec, encoding="utf-8")
    return root


@unittest.skipUnless(history_available(), "needs the kit's Git history and tags")
class TestMigrate(Scratch):
    def migrate(self, root, *extra):
        code, out = self.run_cmd("migrate", str(root), *extra)
        self.assertEqual(code, 0, out)
        return json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))

    def originals(self, root):
        return {p.name: p.read_text(encoding="utf-8") for p in (root / "docs").glob("*.md")}

    def assert_nothing_lost(self, root, before):
        after = {p.name: p.read_text(encoding="utf-8") for p in (root / "docs").glob("*.md")}
        archives = "\n".join(t for n, t in after.items() if n.endswith("-archive.md"))
        for name, text in before.items():
            for line in text.splitlines():
                self.assertTrue(line in after.get(name, "") or line in archives, "%s lost: %r" % (name, line))

    def test_each_earlier_release_project_moves_to_the_current_format(self):
        for version, ref in RELEASES:
            with self.subTest(version=version):
                root = self.box / ("shop-%s" % version)
                project_from(ref, root, epics=version == "3.0.0")
                before = self.originals(root)
                data = self.migrate(root)
                self.assertEqual(data["kind"], "migrate")
                self.assertEqual(data["project"], install.fwd(root))
                kinds = [a["target"].rsplit("/", 1)[1] for a in data["actions"]]
                first_record = min(i for i, k in enumerate(kinds) if not k.endswith("-archive.md"))
                self.assertTrue(all(k.endswith("-archive.md") for k in kinds[:first_record]))
                self.assertIn("journal-archive.md", kinds[:first_record])
                self.assertIn("STATUS.md", kinds)
                self.assertIn("DECISIONS.md", kinds)
                self.apply()
                status = (root / "docs" / "STATUS.md").read_text(encoding="utf-8")
                self.assertRegex(status, r"(?m)^## Plans$")
                self.assertRegex(status, r"(?m)^- Records language: en$")
                self.assertIn("**Project root:** %s" % install.fwd(root), status)
                self.assertIn("(doing; owner: Brass Heron)", status)
                decisions = (root / "docs" / "DECISIONS.md").read_text(encoding="utf-8")
                pay = "Q-2" if version == "3.0.0" else "Q-1"
                self.assertIn("| OPEN | %s: Which payment provider? | WHY ASKED: the cart needs one" % pay, decisions)
                self.assertIn("D1: Use a static site", decisions)
                if version == "3.0.0":
                    self.assertIn("### Launch\n- Goal: <to fill in>\n- Definition: <to fill in>\n- Tags:\n- State: active", status)
                    self.assertIn("[plan: Launch] Build the cart", status)
                    self.assertIn("- Q-1: Shipping price", status)
                    self.assertIn("| OPEN | Q-1: Shipping price | WHY ASKED: quoted from", decisions)
                self.assert_nothing_lost(root, before)
                code, out = self.run_cmd("verify", str(root))
                self.assertEqual(code, 0, out)
                again = self.migrate(root)
                self.assertEqual(again["actions"], [], [a["target"] for a in again["actions"]])

    def test_a_project_under_git_is_committed_before_the_move(self):
        root = project_from("v2.3.1", self.box / "shop")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@example.invalid")
        subprocess.run(["git", "init", "-q", str(root)], check=True, env=env)
        old = dict(os.environ)
        os.environ.update(env)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(old)))
        self.migrate(root)
        out = self.apply()
        self.assertIn("Committed the records in Git first", out)
        log = subprocess.run(["git", "-C", str(root), "log", "--format=%s"], capture_output=True, text=True).stdout
        self.assertIn("Records before the move", log)
        diff = subprocess.run(["git", "-C", str(root), "diff", "--stat"], capture_output=True, text=True).stdout
        self.assertIn("STATUS.md", diff)

    def test_tasks_without_a_plan_can_go_to_a_named_plan(self):
        root = project_from("v2.3.1", self.box / "shop")
        data = self.migrate(root, "--default-plan", "Launch")
        self.apply()
        status = (root / "docs" / "STATUS.md").read_text(encoding="utf-8")
        self.assertIn("[P0] [plan: Launch] Build the cart", status)
        self.assertIn("### Launch", status)
        self.assertIn("- State: active", status)
        self.assertTrue(data["actions"])

    def test_the_hub_renders_a_migrated_project(self):
        root = project_from("5f0e010", self.box / "shop", epics=True)
        self.migrate(root)
        self.apply()
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), CODEX_HOME=str(self.home / ".codex"),
                   CLAUDE_CONFIG_DIR=str(self.home / ".claude"), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
                   BUILDER_PROJECTS_LIST=str(self.builder / "projects.md"))
        res = subprocess.run([sys.executable, str(ROOT / "tracker" / "trail.py"), "--host", "codex", "render", str(root)],
                             env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        hub = (self.builder / "kit-hub.html").read_text(encoding="utf-8")
        self.assertIn("Launch", hub)
        self.assertIn("Build the cart", hub)

    def test_a_folder_without_records_is_refused(self):
        (self.box / "empty").mkdir()
        code, out = self.run_cmd("migrate", str(self.box / "empty"))
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("No Builder records", out)


class TestReleasePackage(Scratch):
    """The installer run from an unpacked release package, with the package's own Python beside it."""

    def package(self):
        kit = self.box / "builder-kit-3.0.0"
        for top in ("global", "project-template", "languages", "skills", "roles", "hooks", "tracker"):
            shutil.copytree(ROOT / top, kit / top, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("install.py", "PROTOCOL.md", "HISTORY.md"):
            shutil.copy2(ROOT / name, kit / name)
        (kit / "python" / "Lib").mkdir(parents=True)
        (kit / "python" / "SOURCE.txt").write_text("Python 3.15.2\nFrom https://example.invalid/python.zip\n", encoding="utf-8")
        (kit / "python" / "python.exe").write_bytes(b"MZ not a real python")
        (kit / "python" / "Lib" / "os.py").write_text("# stand-in\n", encoding="utf-8")
        return kit

    def run_kit(self, kit, *argv):
        res = subprocess.run([sys.executable, "-B", str(kit / "install.py"), "--home", str(self.home)] + list(argv),
                             capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, BUILDER_KIT_TODAY=TODAY))
        return res.returncode, res.stdout + res.stderr

    def test_the_package_python_is_installed_for_the_hub_and_named_in_the_hooks(self):
        kit = self.package()
        self.assertEqual(self.run_kit(kit, "answers")[0], 0)
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"(?m)^- Assistants:.*$", "- Assistants: Claude Code", text)
        text = re.sub(r"(?m)^- Name:.*$", "- Name: Robin", text)
        text = re.sub(r"(?m)^- Hooks:.*$", "- Hooks: yes", text)
        path.write_text(text, encoding="utf-8")
        code, out = self.run_kit(kit, "plan")
        self.assertEqual(code, 0, out)
        data = json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))
        py = next(a for a in data["actions"] if a["target"] == install.fwd(self.builder / "python"))
        self.assertIn("Python 3.15.2", py["reason"])
        code, out = self.run_kit(kit, "apply")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.builder / "python" / "SOURCE.txt").read_text(encoding="utf-8").split("\n")[0], "Python 3.15.2")
        settings = (self.claude / "settings.json").read_text(encoding="utf-8")
        self.assertIn(install.fwd(self.home / ".builder" / "python"), settings)
        self.assertEqual(self.run_kit(kit, "verify")[0], 0)
        self.assertEqual(self.run_kit(kit, "plan")[0], 0)
        self.assertEqual(json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))["actions"], [])

    def test_the_installed_copy_can_migrate_but_not_install(self):
        self.answers()
        self.plan()
        self.apply()
        copy = self.claude / "builder-kit" / "install.py"
        res = subprocess.run([sys.executable, "-B", str(copy), "--home", str(self.home), "plan"], capture_output=True, text=True)
        self.assertEqual(res.returncode, install.EXIT_REFUSED)
        self.assertIn("can only migrate", res.stdout)
        root = self.box / "notes"
        (root / "docs").mkdir(parents=True)
        (root / "docs" / "STATUS.md").write_text("# Status\n\n## Now\n\n**Focus:** x\n\n## Tasks\n\n- [ ] [P1] A task: why (todo)\n", encoding="utf-8")
        res = subprocess.run([sys.executable, "-B", str(copy), "--home", str(self.home), "migrate", str(root)],
                             capture_output=True, text=True, env=dict(os.environ, BUILDER_KIT_TODAY=TODAY))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("2 actions", res.stdout)


class TestCommandLine(unittest.TestCase):
    def test_migration_disables_project_configured_fsmonitor_for_each_git_command(self):
        with mock.patch.object(install, "_git_ok", return_value=True), \
                mock.patch.object(install.subprocess, "run") as git:
            from types import SimpleNamespace

            git.side_effect = [SimpleNamespace(returncode=code) for code in (0, 0, 1, 0)]
            install.commit_first(ROOT, [ROOT / "INSTALL.md"], lambda _line: None)
            self.assertEqual(len(git.call_args_list), 4)
            for call in git.call_args_list:
                self.assertIn("core.fsmonitor=false", call.args[0])

    def test_exit_codes_are_documented_and_usage_errors_exit_2(self):
        doc = install.__doc__
        for n, word in ((0, "done"), (1, "refused"), (2, "a command-line"), (3, "verify"), (4, "apply failed")):
            self.assertRegex(doc, r"%d %s" % (n, word))
        res = subprocess.run([sys.executable, str(ROOT / "install.py"), "--nonsense"], capture_output=True, text=True)
        self.assertEqual(res.returncode, 2)

    def test_the_earlier_releases_record_matches_the_history(self):
        if not history_available():
            self.skipTest("needs the kit's Git history and tags")
        res = subprocess.run([sys.executable, "-B", str(ROOT / "release" / "earlier_releases.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_the_record_keeps_shipped_texts_listed_beside_the_history(self):
        spec = importlib.util.spec_from_file_location("earlier_releases_t", ROOT / "release" / "earlier_releases.py")
        er = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(er)
        data = {"files": {"aaa": "3.0.0", "bbb": "2.3.1"}, "paras": "p1 p2", "texts": ""}
        extra = {"files": {"bbb": "2.3.0", "ccc": "3.0.0"}, "paras": "p2 p3"}
        merged = er.with_shipped(data, extra)
        self.assertEqual(merged["files"], {"aaa": "3.0.0", "bbb": "2.3.0", "ccc": "3.0.0"})
        self.assertEqual(merged["paras"], "p1 p2 p3")
        self.assertEqual(er.with_shipped(data, {}), data)

    def test_the_installer_uses_only_the_standard_library(self):
        text = (ROOT / "install.py").read_text(encoding="utf-8")
        mods = set(re.findall(r"(?m)^(?:import|from) (\w+)", text))
        self.assertLessEqual(mods, {"argparse", "base64", "difflib", "hashlib", "importlib", "json", "os", "plistlib", "re",
                                    "shlex", "shutil", "subprocess", "sys", "tempfile", "zlib", "datetime", "pathlib"})



class TestDefaultAnswers(unittest.TestCase):
    """Check that a default install adds role files and hooks in warning mode."""

    def test_role_files_and_hooks_are_on_by_default_and_hooks_warn(self):
        defaults = {k: v for k, v, _why in install.FIELDS}
        self.assertEqual((defaults["Role files"], defaults["Hooks"], defaults["Hooks mode"]), ("yes", "yes", "warn"))

    def test_the_chat_retention_reason_says_an_existing_setting_stays(self):
        why = {k: w for k, _v, w in install.FIELDS}["Keep Claude Code chats for a year"]
        self.assertIn("365", why)
        self.assertIn("keeps", why)
        self.assertIn("only when", why)

if __name__ == "__main__":
    unittest.main()


class TestProgramFiles(unittest.TestCase):
    """The private Python is copied with write_atomic; its programs must stay runnable on macOS and Linux."""

    def test_programs_are_recognised_by_their_first_bytes(self):
        for head in (b"\xcf\xfa\xed\xfe....", b"\xca\xfe\xba\xbe....", b"\x7fELF....", b"#!/bin/sh\necho"):
            self.assertTrue(install.looks_runnable(head), head)
        for head in (b"print('x')\n", b"", b"\x89PNG....", b"# a comment\n"):
            self.assertFalse(install.looks_runnable(head), head)

    def test_a_new_program_file_is_made_runnable(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(install, "has_mode_bits", return_value=True), \
                mock.patch.object(install.os, "chmod") as chmod:
            target = Path(d) / "python3"
            install.write_atomic(target, b"\xcf\xfa\xed\xfe" + b"\0" * 16)
        modes = [c.args[1] for c in chmod.call_args_list]
        self.assertTrue(modes and modes[-1] & 0o100, modes)

    def test_an_existing_text_file_keeps_its_mode(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "notes.md"
            target.write_bytes(b"old")
            with mock.patch.object(install, "has_mode_bits", return_value=True), mock.patch.object(install.os, "chmod") as chmod, \
                    mock.patch.object(install.os, "stat", wraps=os.stat):
                install.write_atomic(target, b"new text\n")
        for c in chmod.call_args_list:
            self.assertFalse(c.args[1] & 0o111, c)


class TestPythonCacheFiles(unittest.TestCase):
    """Python rewrites its own __pycache__ files whenever it runs; the kit neither ships nor checks them."""

    def test_cache_files_are_recognised(self):
        self.assertTrue(install.is_cache_file("/h/.builder/python/lib/python3.15/__pycache__/ast.cpython-315.pyc"))
        self.assertTrue(install.is_cache_file("C:/h/.builder/python/Lib/x.pyc"))
        self.assertFalse(install.is_cache_file("/h/.builder/python/lib/python3.15/ast.py"))
        self.assertFalse(install.is_cache_file("/h/.claude/CLAUDE.md"))

    def test_verify_ignores_a_changed_cache_file(self):
        with tempfile.TemporaryDirectory() as d:
            home = Path(d)
            builder = home / ".builder"
            cache = builder / "python" / "lib" / "__pycache__" / "ast.cpython-315.pyc"
            cache.parent.mkdir(parents=True)
            cache.write_bytes(b"rewritten by python")
            manifest = {"kit_version": "3.0.0", "files": {install.fwd(cache): {"sha256": install.sha(b"as shipped")}}}
            builder.joinpath(install.MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
            lines = []
            args = mock.Mock(folder=None, home=str(home), claude_dir=None, codex_dir=None, gemini_dir=None, grok_dir=None,
                             cursor_dir=None)
            with mock.patch.dict(os.environ, {"BUILDER_KIT_HOME": str(home)}), \
                    mock.patch.object(install, "run_check", return_value={"items": [], "total": 0}):
                install.cmd_verify(args, None, lines.append)
        self.assertFalse(any("Changed since it was installed" in l for l in lines), lines)


class TestDefaults(unittest.TestCase):
    def test_the_kit_hub_and_the_projects_list_are_on_unless_the_owner_says_no(self):
        self.assertEqual(install.FIELD_DEFAULTS["Kit hub"], "on")
        self.assertEqual(install.FIELD_DEFAULTS["Projects list"], "yes")
