# ABOUTME: Tests the kit's integrity: the manifest of approved texts, the check, its notice and the owner's repairs.
# ABOUTME: Also tests that the projects list has its own folder and is the only part of ~/.builder an assistant may edit.
"""Every path of change tracking, on scratch homes only: install, hub edits, assistant edits, outside changes, repairs."""

import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tracker"))
sys.dont_write_bytecode = True
import install  # noqa: E402
import hub_kit as hk  # noqa: E402
import hub_service as hs  # noqa: E402

TODAY = "2026-11-29"


class FakeTerminal(io.StringIO):
    """Standard input that says it is a terminal, holding what a person types."""

    def isatty(self):
        return True


class Installed(unittest.TestCase):
    """A scratch home where install.py installed the kit for Claude Code, with hooks, role files and a projects list."""

    answers_extra = {}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-integrity-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.home = self.box / "home"
        self.home.mkdir()
        self.claude = self.home / ".claude"
        self.builder = self.home / ".builder"
        os.environ["BUILDER_KIT_TODAY"] = TODAY
        self.addCleanup(os.environ.pop, "BUILDER_KIT_TODAY", None)
        self.prepare()
        self.install(**dict({"Hooks": "yes", "Role_files": "yes", "Projects_list": "yes"}, **self.answers_extra))
        self.profile = install.Profile(home=str(self.home), env={})
        self.kit = install.Kit(ROOT)

    def prepare(self):
        """Put files in the home before the install; nothing by default."""

    def run_cmd(self, *argv, typed=None):
        """Run install.py; typed is what a person types in a terminal, and None means no terminal at all."""
        buf = io.StringIO()
        stdin = FakeTerminal(typed) if typed is not None else io.StringIO("yes\n")
        with redirect_stdout(buf), mock.patch.object(sys, "stdin", stdin):
            code = install.main(["--home", str(self.home)] + list(argv))
        return code, buf.getvalue()

    def install(self, choices=None, **values):
        code, out = self.run_cmd("answers", "--force")
        self.assertEqual(code, 0, out)
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        values.setdefault("Assistants", "Claude Code")
        values.setdefault("Name", "Robin")
        for label, value in values.items():
            label = label.replace("_", " ")
            lines = [("- %s: %s" % (label, value)) if l.startswith("- %s:" % label) else l for l in text.split("\n")]
            text = "\n".join(lines)
        path.write_text(text, encoding="utf-8")
        code, out = self.run_cmd("plan")
        self.assertEqual(code, 0, out)
        plan = json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))
        for act in plan["actions"]:
            if act["conflict"]:
                pick = (choices or {}).get(Path(act["target"]).parent.name) or act.get("recommend") or act["choices"][0]
                self.assertEqual(self.run_cmd("choose", act["id"], pick)[0], 0)
        code, out = self.run_cmd("apply")
        self.assertEqual(code, 0, out)
        return plan

    def manifest(self):
        return json.loads((self.builder / install.MANIFEST).read_text(encoding="utf-8"))

    def record(self, path):
        return self.manifest()["files"][install.fwd(Path(path).resolve())]

    def check(self):
        return install.run_check(self.profile, self.kit)

    def changes(self):
        return {it["id"]: it["change"] for it in self.check()["items"]}

    def skill(self, name="checkpoint"):
        return self.claude / "skills" / name / "SKILL.md"

    def paths(self):
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        return hs.Paths(str(self.home), env, str(ROOT / "global"), languages={"en": "English"})


class TestManifest(Installed):
    def test_the_install_records_every_kit_text_with_its_source_and_keeps_the_texts(self):
        files = self.manifest()["files"]
        managed = {k: r for k, r in files.items() if r.get("kind") in install.MANAGED}
        kinds = {r["kind"] for r in managed.values()}
        self.assertEqual(kinds, {"core", "protocol", "skills", "roles", "hooks", "language", "interface"})
        for key, rec in managed.items():
            with self.subTest(file=key):
                self.assertEqual(rec["source"], "install")
                self.assertTrue(rec.get("kit_sha256"), key)
                self.assertIsNotNone(install.stored_text(self.builder, rec["kit_sha256"]))
                if rec["form"] == "settings":
                    self.assertIsNotNone(install.stored_text(self.builder, rec["hooks"]))
                else:
                    self.assertEqual(install.stored_text(self.builder, rec["sha256"]), Path(key).read_bytes())
        report = self.check()
        self.assertEqual(report["items"], [])
        self.assertEqual(report["total"], len(managed))
        written = json.loads((self.builder / install.INTEGRITY).read_text(encoding="utf-8"))
        self.assertEqual(written["items"], [])

    def test_check_and_verify_agree_and_the_check_is_fast(self):
        start = time.time()
        code, out = self.run_cmd("check")
        self.assertLess(time.time() - start, 3.0)
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"All \d+ kit texts match")
        self.assertEqual(self.run_cmd("verify")[0], 0)
        self.skill().write_text(self.skill().read_text(encoding="utf-8") + "\nOne more rule.\n", encoding="utf-8")
        code, out = self.run_cmd("check")
        self.assertEqual(code, install.EXIT_DIFFERS)
        self.assertIn("claude:skill:checkpoint  edited", out)
        code, out = self.run_cmd("verify")
        self.assertEqual(code, install.EXIT_DIFFERS)
        self.assertIn("Edited: %s" % install.fwd(self.skill().resolve()), out)

    def test_a_second_plan_after_the_install_is_empty(self):
        code, _out = self.run_cmd("plan")
        self.assertEqual(code, 0)
        plan = json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))
        self.assertEqual(plan["actions"], [], [a["target"] for a in plan["actions"]])


class TestDetection(Installed):
    def test_an_outside_edit_a_deleted_skill_and_a_removed_hook_are_reported(self):
        self.skill().write_text(self.skill().read_text(encoding="utf-8") + "\nEdited by hand.\n", encoding="utf-8")
        shutil.rmtree(self.claude / "skills" / "premortem")
        settings = self.claude / "settings.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        del data["hooks"]["Stop"]
        settings.write_text(json.dumps(data, indent=2), encoding="utf-8")
        report = self.check()
        got = {it["id"]: it for it in report["items"]}
        self.assertEqual({k: v["change"] for k, v in got.items()},
                         {"claude:skill:checkpoint": "edited", "claude:skill:premortem": "missing", "claude:hooks:settings.json": "hook removed"})
        edited = got["claude:skill:checkpoint"]
        self.assertEqual(edited["kind"], "skills")
        self.assertIn("Edited by hand.", edited["current"])
        self.assertNotIn("Edited by hand.", edited["approved"])
        self.assertEqual(edited["kit"], (ROOT / "skills" / "checkpoint" / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIsNone(got["claude:skill:premortem"]["current"])
        # The hub reads the same report.
        notice = hk.integrity(self.paths())
        self.assertEqual(sorted(it["id"] for it in notice["items"]), sorted(got))
        line = install.report_line(self.profile, report)
        self.assertIn("~/.claude/skills/checkpoint/SKILL.md (edited)", line)
        self.assertIn("Nothing was repaired", line)

    def test_a_change_keeps_the_time_it_was_first_noticed(self):
        self.skill().write_text("changed\n", encoding="utf-8")
        first = self.check()["items"][0]["when"]
        report = json.loads((self.builder / install.INTEGRITY).read_text(encoding="utf-8"))
        report["items"][0]["when"] = "2026-11-01T08:00:00"
        (self.builder / install.INTEGRITY).write_text(json.dumps(report), encoding="utf-8")
        self.assertEqual(self.check()["items"][0]["when"], "2026-11-01T08:00:00")
        self.assertTrue(first)

    def test_only_line_ends_changing_is_no_change(self):
        path = self.claude / "builder-protocol.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.changes(), {})

    def test_broken_files_are_reported(self):
        self.skill().write_bytes(b"\xff\xfe not text")
        (self.claude / "settings.json").write_text("{ not json", encoding="utf-8")
        self.assertEqual(self.changes(), {"claude:skill:checkpoint": "broken", "claude:hooks:settings.json": "broken"})

    def test_the_users_own_settings_and_permissions_are_no_change(self):
        settings = self.claude / "settings.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        data["model"] = "opus"
        data["hooks"]["Stop"].insert(0, {"hooks": [{"type": "command", "command": "my-own-check"}]})
        settings.write_text(json.dumps(data, indent=4), encoding="utf-8")
        self.assertEqual(self.changes(), {})

    def test_the_check_fails_open_with_one_line(self):
        # A folder where the report goes makes writing it fail, as a full disk or a locked file would.
        (self.builder / install.INTEGRITY).unlink()
        (self.builder / install.INTEGRITY).mkdir()
        (self.builder / install.INTEGRITY / "x").write_text("", encoding="utf-8")
        code, out = self.run_cmd("check", "--line")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), 1)
        self.assertTrue(out.startswith("Builder Kit integrity check skipped:"), out)
        self.assertTrue(install.session_line(self.profile, self.kit).startswith("Builder Kit integrity check skipped:"))

    def test_without_a_manifest_nothing_is_checked_and_nothing_written(self):
        os.remove(self.builder / install.MANIFEST)
        os.remove(self.builder / install.INTEGRITY)
        code, out = self.run_cmd("check", "--line")
        self.assertEqual((code, out), (0, ""))
        self.assertFalse((self.builder / install.INTEGRITY).exists())
        self.assertEqual(self.paths() and hk.integrity(self.paths())["items"], [])


class TestRepairs(Installed):
    def edit(self):
        self.skill().write_text(self.skill().read_text(encoding="utf-8") + "\nEdited by hand.\n", encoding="utf-8")
        return self.skill().read_bytes()

    def backups(self):
        folder = self.builder / "backups"
        return sorted(p.name for p in folder.iterdir() if p.name.endswith("-repair")) if folder.is_dir() else []

    def test_accept_typed_by_the_owner_in_a_terminal_makes_the_text_the_approved_version(self):
        edited = self.edit()
        code, out = self.run_cmd("repair", "claude:skill:checkpoint", "accept", typed="yes\n")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.skill().read_bytes(), edited)
        self.assertEqual(self.record(self.skill())["source"], "accepted")
        self.assertEqual(self.changes(), {})
        self.assertEqual(self.backups(), [])

    def test_accept_without_a_terminal_or_without_yes_changes_nothing(self):
        self.edit()
        before = self.manifest()
        for typed in (None, "no\n", "", "y\n"):
            with self.subTest(typed=typed):
                code, out = self.run_cmd("repair", "claude:skill:checkpoint", "accept", typed=typed)
                self.assertEqual(code, install.EXIT_REFUSED, out)
                self.assertIn("change notice", out)
                self.assertEqual(self.manifest(), before)
                self.assertEqual(self.changes(), {"claude:skill:checkpoint": "edited"})
        code, out = self.run_cmd("repair", "claude:skill:checkpoint", "accept")
        self.assertEqual(len(out.strip().splitlines()), 1, out)

    def test_restore_the_approved_version_after_a_hub_edit_keeps_a_backup(self):
        writer, paths = hs.Writer(self.paths()), self.paths()
        st = hs.state(paths)
        writer.apply({"kind": "kit", "file": "kit:claude:skill:checkpoint", "key": "", "text": "Approved in the hub.", "confirm": True}, st["hashes"])
        approved = self.skill().read_bytes()
        self.edit()
        code, out = self.run_cmd("repair", str(self.skill()), "approved")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.skill().read_bytes(), approved)
        self.assertEqual(self.record(self.skill())["source"], "restored")
        self.assertEqual(len(self.backups()), 1)
        kept = list((self.builder / "backups" / self.backups()[0]).rglob("SKILL.md"))
        self.assertIn(b"Edited by hand.", kept[0].read_bytes())
        self.assertEqual(self.changes(), {})

    def test_restore_the_kits_text_and_put_back_a_deleted_skill(self):
        self.edit()
        shutil.rmtree(self.claude / "skills" / "premortem")
        self.assertEqual(self.run_cmd("repair", "claude:skill:checkpoint", "kit")[0], 0)
        self.assertEqual(self.run_cmd("repair", "claude:skill:premortem", "approved")[0], 0)
        for name in ("checkpoint", "premortem"):
            self.assertEqual(self.skill(name).read_bytes(), (ROOT / "skills" / name / "SKILL.md").read_bytes())
        self.assertEqual(self.record(self.skill())["source"], "kit restored")
        self.assertEqual(self.changes(), {})

    def test_a_removed_hook_comes_back_and_the_users_own_settings_stay(self):
        settings = self.claude / "settings.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        del data["hooks"]["Stop"]
        data["model"] = "opus"
        settings.write_text(json.dumps(data, indent=2), encoding="utf-8")
        for choice in ("kit", "approved"):
            with self.subTest(choice=choice):
                data = json.loads(settings.read_text(encoding="utf-8"))
                data["hooks"].pop("Stop", None)
                settings.write_text(json.dumps(data, indent=2), encoding="utf-8")
                self.assertEqual(self.run_cmd("repair", "claude:hooks:settings.json", choice)[0], 0)
                after = json.loads(settings.read_text(encoding="utf-8"))
                self.assertEqual(after["model"], "opus")
                self.assertIn("hook claude Stop", after["hooks"]["Stop"][0]["hooks"][0]["command"])
                self.assertEqual(self.changes(), {})

    def test_the_kits_text_of_a_role_file_keeps_its_model_line(self):
        self.install(Hooks="yes", Role_files="yes", Projects_list="yes",
                     Role_models_Claude_Code="Orchestrator=host default, Helper=Sonnet latest, Reviewer=auto, Decision audit=auto")
        role = self.claude / "agents" / "builder-helper.md"
        self.assertIn("\nmodel: sonnet\n", role.read_text(encoding="utf-8"))
        role.write_text("model: sonnet\nWhatever I like.\n", encoding="utf-8")
        self.assertEqual(self.run_cmd("repair", "claude:role:builder-helper.md", "kit")[0], 0)
        text = role.read_text(encoding="utf-8")
        self.assertIn("\nmodel: sonnet\n", text)
        self.assertNotIn("Whatever I like.", text)

    def test_nothing_is_repaired_without_a_waiting_change_or_at_a_place_the_kit_does_not_install(self):
        code, out = self.run_cmd("repair", "claude:skill:checkpoint", "kit")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("No change waits", out)
        # A manifest that names another file is not trusted: only kit places are checked or written.
        notes = self.home / "notes.txt"
        notes.write_text("mine\n", encoding="utf-8")
        m = self.manifest()
        rec = dict(m["files"][install.fwd(self.skill().resolve())])
        m["files"][install.fwd(notes.resolve())] = rec
        (self.builder / install.MANIFEST).write_text(json.dumps(m), encoding="utf-8")
        self.assertEqual(self.changes(), {})
        code, out = self.run_cmd("repair", str(notes), "kit")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertEqual(notes.read_text(encoding="utf-8"), "mine\n")


class TestSources(Installed):
    def test_a_hub_edit_is_approved_and_a_pending_outside_change_stays_reported(self):
        paths = self.paths()
        writer = hs.Writer(paths)
        st = hs.state(paths)
        writer.apply({"kind": "kit", "file": "kit:claude:skill:premortem", "key": "", "text": "My premortem."}, st["hashes"])
        self.assertEqual(self.record(self.skill("premortem"))["source"], "hub edit")
        self.assertEqual(self.changes(), {})
        # The user's name is changed in the hub while the protocol holds an outside edit, and the entry one too.
        entry = self.claude / "CLAUDE.md"
        entry.write_text(entry.read_text(encoding="utf-8") + "\nA line added by another program.\n", encoding="utf-8")
        st = hs.state(paths)
        self.assertEqual([it["id"] for it in st["integrity"]["items"]], ["claude:entry:CLAUDE.md"])
        writer.apply({"kind": "you", "field": "name", "value": "Sam"}, st["hashes"])
        self.assertIn("Sam", entry.read_text(encoding="utf-8"))
        items = hs.state(paths)["integrity"]["items"]
        self.assertEqual([it["id"] for it in items], ["claude:entry:CLAUDE.md"])
        self.assertIn("Sam", items[0]["approved"])
        self.assertNotIn("another program", items[0]["approved"])
        self.assertIn("another program", items[0]["current"])

    def test_the_safety_rail_asks_first_and_a_confirmed_save_is_approved(self):
        paths = self.paths()
        writer = hs.Writer(paths)
        change = {"kind": "kit", "file": "kit:claude:skill:session-start", "key": "", "text": "Start however you like."}
        with self.assertRaises(hs.Refused) as cm:
            writer.apply(change, hs.state(paths)["hashes"])
        self.assertEqual(cm.exception.status, 428)
        self.assertEqual(self.record(self.skill("session-start"))["source"], "install")
        writer.apply(dict(change, confirm=True), hs.state(paths)["hashes"])
        self.assertEqual(self.record(self.skill("session-start"))["source"], "hub edit")
        self.assertEqual(self.changes(), {})

    def test_an_assistant_edit_stays_reported_until_the_owner_approves_it_in_a_terminal(self):
        self.skill().write_text("The owner asked for this.\n", encoding="utf-8")
        before = self.manifest()
        for by in ("assistant", "hub"):
            with self.subTest(by=by):
                code, out = self.run_cmd("approve", str(self.skill()), "--by", by)
                self.assertEqual(code, install.EXIT_REFUSED, out)
                self.assertEqual(self.manifest(), before)
                self.assertEqual(self.changes(), {"claude:skill:checkpoint": "edited"})
        code, out = self.run_cmd("approve", str(self.skill()), typed="yes\n")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.record(self.skill())["source"], "assistant edit")
        self.assertEqual(self.changes(), {})
        code, out = self.run_cmd("approve", str(self.home / ".builder" / "install-answers.md"), typed="yes\n")
        self.assertEqual(code, install.EXIT_REFUSED)
        self.assertIn("not a kit text", out)

    def test_an_update_after_an_outside_edit_asks_and_records_the_owners_choice(self):
        self.skill().write_text("My own checkpoint.\n", encoding="utf-8")
        # The kit's own text did not change since the install, so the edit stays without a question, still reported.
        plan = self.install(Hooks="yes", Role_files="yes", Projects_list="yes")
        self.assertFalse([a for a in plan["actions"] if a["target"].endswith("checkpoint/SKILL.md")])
        self.assertIn(install.fwd(self.skill()), " ".join(plan["notes"]))
        self.assertEqual(self.changes(), {"claude:skill:checkpoint": "edited"})
        # As if the kit had installed an earlier text of this skill: now both changed it, so the kit asks.
        m = self.manifest()
        m["files"][install.fwd(self.skill())]["base"] = install.store_text(self.builder, b"An earlier kit text.\n")
        (self.builder / install.MANIFEST).write_text(json.dumps(m), encoding="utf-8")
        plan = self.install(choices={"checkpoint": "mine"}, Hooks="yes", Role_files="yes", Projects_list="yes")
        act = next(a for a in plan["actions"] if a["target"].endswith("checkpoint/SKILL.md"))
        self.assertEqual(act["choices"], ["merge", "kit", "mine"])
        self.assertEqual(self.record(self.skill())["source"], "update")
        self.assertEqual(self.record(self.skill())["action"], "keep")
        self.assertEqual(self.changes(), {})
        # Keeping theirs records the kit's text of the time as the base, so the same kit asks nothing more.
        self.assertEqual(self.record(self.skill())["base"], install.sha((ROOT / "skills" / "checkpoint" / "SKILL.md").read_bytes()))
        self.skill().write_text("Changed again.\n", encoding="utf-8")
        m = self.manifest()
        m["files"][install.fwd(self.skill())]["base"] = install.store_text(self.builder, b"An earlier kit text.\n")
        (self.builder / install.MANIFEST).write_text(json.dumps(m), encoding="utf-8")
        self.install(choices={"checkpoint": "kit"}, Hooks="yes", Role_files="yes", Projects_list="yes")
        self.assertEqual(self.skill().read_bytes(), (ROOT / "skills" / "checkpoint" / "SKILL.md").read_bytes())
        self.assertEqual(self.changes(), {})


class TestHubRepairs(Installed):
    def test_each_choice_through_the_service(self):
        paths = self.paths()
        writer = hs.Writer(paths)
        for choice in ("accept", "approved", "kit"):
            with self.subTest(choice=choice):
                self.skill().write_text(self.skill().read_text(encoding="utf-8") + "\n%s\n" % choice, encoding="utf-8")
                st = hs.state(paths)
                self.assertIn("repair:claude:skill:checkpoint", st["hashes"])
                info = {}
                writer.apply({"kind": "repair", "item": "claude:skill:checkpoint", "action": choice}, st["hashes"], info)
                self.assertTrue(info["repair"]["message"])
                self.assertEqual(hs.state(paths)["integrity"]["items"], [])
        self.assertEqual(self.skill().read_bytes(), (ROOT / "skills" / "checkpoint" / "SKILL.md").read_bytes())

    def test_a_repair_of_a_file_changed_since_the_page_read_it_is_refused(self):
        paths = self.paths()
        self.skill().write_text("first\n", encoding="utf-8")
        base = hs.state(paths)["hashes"]
        self.skill().write_text("second\n", encoding="utf-8")
        with self.assertRaises(hs.Refused) as cm:
            hs.Writer(paths).apply({"kind": "repair", "item": "claude:skill:checkpoint", "action": "kit"}, base)
        self.assertEqual(cm.exception.status, 409)
        self.assertEqual(self.skill().read_text(encoding="utf-8"), "second\n")
        with self.assertRaises(hs.Refused) as cm:
            hs.Writer(paths).apply({"kind": "repair", "item": "claude:skill:nothing", "action": "kit"}, hs.state(paths)["hashes"])
        self.assertEqual((cm.exception.status, cm.exception.extra["key"]), (404, "repair gone"))


class TestSessionStart(Installed):
    def trail(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("trail_integrity", ROOT / "tracker" / "trail.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        mod.HOME = str(self.home)
        mod.configure_host("claude")
        mod.STATE = str(self.box / "state")
        return mod

    def test_the_session_start_hook_names_the_change_and_stays_quiet_when_all_match(self):
        trail = self.trail()
        old = os.environ.pop("CLAUDE_CONFIG_DIR", None)
        self.addCleanup(lambda: old is not None and os.environ.__setitem__("CLAUDE_CONFIG_DIR", old))
        clean = trail.hook_reply("claude", "SessionStart", {"cwd": str(self.box)}, False, {})
        self.assertIn(install.CLEAN_LINE, clean["hookSpecificOutput"]["additionalContext"])
        self.assertNotIn("systemMessage", clean)
        self.skill().write_text("changed\n", encoding="utf-8")
        out = trail.hook_reply("claude", "SessionStart", {"cwd": str(self.box)}, False, {})
        context = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("~/.claude/skills/checkpoint/SKILL.md (edited)", context)
        self.assertIn("Start your first reply, right after its opening line, with this line", context)
        self.assertIn("checkpoint/SKILL.md (edited)", out["systemMessage"])
        agy = trail.hook_reply("antigravity", "SessionStart", {"workspacePaths": [str(self.box)]}, False, {})
        self.assertIn("checkpoint/SKILL.md (edited)", agy["injectSteps"][0]["systemMessage"]["systemMessage"])

    def test_the_instructions_tell_every_assistant_to_run_the_check(self):
        skill = (ROOT / "skills" / "session-start" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("check --line", skill)
        protocol = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
        self.assertIn("### The kit's own texts", protocol)
        self.assertIn("check --line", protocol)
        guide = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        # Only the owner accepts, so neither text tells the assistant to run approve or accept.
        for text in (protocol, guide):
            self.assertNotIn("approve <file>", text)
            self.assertIn("stays reported until the user accepts it in the kit hub", text)


class TestPointer(Installed):
    def prepare(self):
        self.home.joinpath(".claude").mkdir()
        (self.home / ".claude" / "CLAUDE.md").write_text("# My own rules\n\nAnswer briefly.\n", encoding="utf-8")

    def test_only_the_line_the_kit_added_to_the_users_own_file_is_checked(self):
        own = self.claude / "CLAUDE.md"
        self.assertIn(install.READ_LINE, own.read_text(encoding="utf-8"))
        self.assertEqual(self.record(own)["form"], "pointer")
        own.write_text(own.read_text(encoding="utf-8") + "\nAnother rule of mine.\n", encoding="utf-8")
        self.assertEqual(self.changes(), {})
        own.write_text("# My own rules\n\nAnswer briefly.\n", encoding="utf-8")
        self.assertEqual(self.changes(), {"claude:entry:CLAUDE.md": "edited"})
        self.assertEqual(self.run_cmd("repair", "claude:entry:CLAUDE.md", "kit")[0], 0)
        self.assertTrue(own.read_text(encoding="utf-8").startswith("# My own rules\n\nAnswer briefly.\n"))
        self.assertIn(install.READ_LINE, own.read_text(encoding="utf-8"))
        self.assertEqual(self.changes(), {})


class TestProjectsList(Installed):
    def test_the_plan_grants_only_the_projects_folder_and_the_trust_files_sit_outside_it(self):
        settings = json.loads((self.claude / "settings.json").read_text(encoding="utf-8"))
        grants = [g for g in settings["permissions"]["allow"] if ".builder" in g]
        self.assertEqual(grants, [install.NARROW_GRANT])
        projects = self.profile.projects_dir
        self.assertTrue(self.profile.projects_list.is_file())
        self.assertIn("- Projects list: %s" % install.fwd(self.profile.projects_list), (self.claude / "CLAUDE.md").read_text(encoding="utf-8"))
        for name in (install.MANIFEST, install.INTEGRITY, install.TEXTS, "hub-answers.md", "hub-settings.md", "backups",
                     install.ANSWERS_MD, install.PLAN_MD, "python"):
            with self.subTest(file=name):
                self.assertNotEqual((self.builder / name).resolve().parent, projects.resolve())
                with self.assertRaises(ValueError):
                    (self.builder / name).resolve().relative_to(projects.resolve())

    def test_an_earlier_list_and_broad_grants_are_moved_and_narrowed_in_the_plan(self):
        new = self.profile.projects_list
        old = self.builder / "projects.md"
        shutil.rmtree(new.parent)
        old.write_text("# Builder projects\n\n## shop-2026-01-01\n- Folder: /work/shop\n", encoding="utf-8")
        settings = self.claude / "settings.json"
        data = json.loads(settings.read_text(encoding="utf-8"))
        data["permissions"]["allow"] = ["Edit(~/.builder/**)", "Bash(git status)"]
        settings.write_text(json.dumps(data, indent=2), encoding="utf-8")
        codex = self.home / ".codex"
        codex.mkdir()
        (codex / "config.toml").write_text('[sandbox_workspace_write]\nwritable_roots = ["/work", "%s"]\n' % install.fwd(self.builder),
                                           encoding="utf-8")
        plan = self.install(Assistants="Claude Code, Codex", Hooks="yes", Role_files="yes", Projects_list="yes")
        reasons = " ".join(a["reason"] for a in plan["actions"])
        self.assertIn("Moves your projects list", reasons)
        self.assertIn("narrows the edit permission", reasons)
        self.assertIn("Narrows Codex's write access", reasons)
        self.assertFalse(old.exists())
        self.assertIn("/work/shop", new.read_text(encoding="utf-8"))
        allow = json.loads(settings.read_text(encoding="utf-8"))["permissions"]["allow"]
        self.assertEqual(sorted(allow), sorted(["Bash(git status)", install.NARROW_GRANT]))
        toml = (codex / "config.toml").read_text(encoding="utf-8")
        self.assertIn('writable_roots = ["/work", "%s"]' % install.fwd(self.profile.projects_dir), toml)
        self.assertNotIn('"%s"' % install.fwd(self.builder), toml)
        for entry in (self.claude / "CLAUDE.md", codex / "AGENTS.md"):
            self.assertIn("- Projects list: %s" % install.fwd(new), entry.read_text(encoding="utf-8"))

    def test_a_broad_codex_root_on_its_own_line_is_taken_out_whole(self):
        codex = self.home / ".codex"
        codex.mkdir()
        (codex / "config.toml").write_text('[sandbox_workspace_write]\nwritable_roots = [\n  "/work",\n  "%s",\n]\n' % install.fwd(self.builder),
                                           encoding="utf-8")
        self.install(Assistants="Claude Code, Codex", Hooks="yes", Role_files="yes", Projects_list="no")
        toml = (codex / "config.toml").read_text(encoding="utf-8")
        self.assertEqual(toml, '[sandbox_workspace_write]\nwritable_roots = [\n  "/work",\n]\n')

    def test_a_multi_line_list_with_the_home_folder_is_narrowed_and_gets_the_projects_folder(self):
        codex = self.home / ".codex"
        codex.mkdir()
        home_win = str(self.home).replace("/", "\\").replace("\\", "\\\\")
        (codex / "config.toml").write_text(
            '[sandbox_workspace_write]\nwritable_roots = [\n  "/work",  # my work\n  "%s",\n  "~/",\n]\nnetwork_access = true\n'
            % home_win, encoding="utf-8")
        plan = self.install(Assistants="Claude Code, Codex", Hooks="yes", Role_files="yes", Projects_list="yes")
        self.assertIn("Narrows Codex's write access", " ".join(a["reason"] for a in plan["actions"]))
        toml = (codex / "config.toml").read_text(encoding="utf-8")
        self.assertEqual(toml, '[sandbox_workspace_write]\nwritable_roots = [\n  "/work",  # my work\n  "%s",\n]\nnetwork_access = true\n'
                         % install.fwd(self.profile.projects_dir))
        self.assertFalse([n for n in plan.get("notes", []) if "by hand" in n])

    def test_the_hub_and_the_tracker_read_an_earlier_list_until_it_is_moved(self):
        paths = self.paths()
        self.assertEqual(Path(paths.projects), self.profile.projects_list)
        shutil.rmtree(self.profile.projects_dir)
        (self.builder / "projects.md").write_text("# Builder projects\n", encoding="utf-8")
        self.assertEqual(Path(paths.projects), self.builder / "projects.md")


class TestNarrowing(unittest.TestCase):
    """Old grants that reach ~/.builder are found in every spelling; other grants stay as they are."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-narrow-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.h = install.fwd(self.home)

    def test_claude_rules_that_reach_the_builder_folder_in_any_spelling(self):
        back = str(self.home).replace("/", "\\")
        drive = self.h[0].lower() + self.h[2:] if self.h[1:2] == ":" else self.h.lstrip("/")
        broad = ["Edit(~/.builder/**)", "Edit(~\\.builder\\**)", "Write(~/.builder/)", "Edit(~/.builder)",
                 "Edit(~/**)", "Write(~/*)", "Edit(//%s/.builder/**)" % drive, "Edit(%s\\.builder\\**)" % back,
                 "Edit(%s/**)" % self.h, "Edit(//**)", "Write(~/.builder/*)"]
        narrow = ["Edit(~/.builder/projects/**)", install.NARROW_GRANT, "Edit(~/work/**)", "Read(~/**)",
                  "Bash(rm -rf ~/.builder)", "Edit(/.builder/**)", "Edit(src/**)", "Edit"]
        for rule in broad:
            with self.subTest(rule=rule):
                self.assertTrue(install.claude_rule_covers(rule, self.home), rule)
        for rule in narrow:
            with self.subTest(rule=rule):
                self.assertFalse(install.claude_rule_covers(rule, self.home), rule)

    def test_codex_roots_on_one_line_with_several_matches(self):
        back = str(self.home).replace("/", "\\").replace("\\", "\\\\")
        text = ('model = "x"\n[sandbox_workspace_write]\nwritable_roots = ["/work", "%s/.builder", "~/.builder/", '
                "'%s\\.builder', \"%s\\\\.builder\\\\\"]\n[other]\nwritable_roots = [\"%s/.builder\"]\n"
                % (self.h, str(self.home).replace("/", "\\"), back, self.h))
        new, dropped = install.narrow_codex_roots(text, self.home, None)
        self.assertEqual(len(dropped), 4)
        self.assertIn('writable_roots = ["/work"]\n[other]', new)
        self.assertIn('[other]\nwritable_roots = ["%s/.builder"]' % self.h, new)
        new, dropped = install.narrow_codex_roots(text, self.home, self.h + "/.builder/projects")
        self.assertIn('writable_roots = ["/work", "%s/.builder/projects"]' % self.h, new)

    def test_codex_roots_without_a_broad_entry_or_table(self):
        same = '[sandbox_workspace_write]\nwritable_roots = ["/work", "~/.builder/projects"]\n'
        self.assertEqual(install.narrow_codex_roots(same, self.home, None), (same, []))
        new, _ = install.narrow_codex_roots(same, self.home, "~/.builder/projects")
        self.assertEqual(new, same)
        new, _ = install.narrow_codex_roots('model = "x"\n', self.home, "/p")
        self.assertEqual(new, 'model = "x"\n\n[sandbox_workspace_write]\nwritable_roots = ["/p"]\n')
        new, _ = install.narrow_codex_roots('[sandbox_workspace_write]\nnetwork_access = true\n', self.home, "/p")
        self.assertEqual(new, '[sandbox_workspace_write]\nwritable_roots = ["/p"]\nnetwork_access = true\n')
        new, dropped = install.narrow_codex_roots('[sandbox_workspace_write]\nwritable_roots = [ "~" ]\n', self.home, None)
        self.assertEqual((new, len(dropped)), ('[sandbox_workspace_write]\nwritable_roots = []\n', 1))


if __name__ == "__main__":
    unittest.main()
