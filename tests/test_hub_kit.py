# ABOUTME: Tests the kit texts the hub's Instructions settings edit: protocol sections, skills, role files, hooks, packs.
# ABOUTME: Also tests the data of the integrity notice and the Kit setup page; everything runs in a temporary home.
"""Reading, changing, resetting and refusing every kind of kit text, and the integrity and install plan readers."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
KIT_GLOBAL = ROOT / "global"
sys.path.insert(0, str(TRACKER))
import hub_kit as hk  # noqa: E402
import hub_service as hs  # noqa: E402

PYTHON = "C:/Users/Sam/.builder/python/python.exe"
TRAIL = "C:/Users/Sam/.claude/builder-kit/tracker-3.0.0/trail.py"


def snapshot(folder):
    out = {}
    for dirpath, _dirs, names in os.walk(folder):
        for n in names:
            p = Path(dirpath) / n
            out[str(p.relative_to(folder))] = p.read_bytes()
    return out


def filled_hooks(host, block=False):
    """Return the kit's hook entries for host as the install writes them: real paths, --block on request."""
    text = (ROOT / "hooks" / hk.HOOK_FILES[host]).read_text(encoding="utf-8")
    return json.loads(hk.kit_hook_text(text, host, PYTHON, TRAIL, block))


class KitHome(unittest.TestCase):
    """A temporary home where Claude Code has the whole kit installed, as INSTALL.md copies it."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-hub-kit-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        claude = self.home / ".claude"
        (self.home / ".builder").mkdir(parents=True)
        claude.mkdir()
        shutil.copy(KIT_GLOBAL / "CLAUDE.md", claude / "CLAUDE.md")
        shutil.copy(ROOT / "PROTOCOL.md", claude / "builder-protocol.md")
        (claude / "builder-languages").mkdir()
        shutil.copy(ROOT / "languages" / "en.md", claude / "builder-languages" / "en.md")
        for name in os.listdir(ROOT / "skills"):
            if name not in hk.OPTIONAL_SKILLS:
                shutil.copytree(ROOT / "skills" / name, claude / "skills" / name)
        (claude / "agents").mkdir()
        for name in os.listdir(ROOT / "roles" / "claude"):
            text = (ROOT / "roles" / "claude" / name).read_text(encoding="utf-8")
            # The install sets the model line from the Role models preference.
            text = "\n".join("model: sonnet" if hk.MODEL_LINE.match(l) else l for l in text.split("\n"))
            (claude / "agents" / name).write_text(text, encoding="utf-8")
        settings = {"model": "opus", "hooks": filled_hooks("claude")}
        settings["hooks"]["Stop"].insert(0, {"hooks": [{"type": "command", "command": "my-own-stop-check"}]})
        (claude / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        env = {"HOME": str(self.home), "USERPROFILE": str(self.home)}
        self.paths = hs.Paths(str(self.home), env, str(KIT_GLOBAL), languages={"en": "English", "tr": "Türkçe"})
        self.writer = hs.Writer(self.paths)

    def state(self):
        return hs.state(self.paths)

    def kit(self):
        """Return the kit items of Claude Code, each long text read back from the state's shared texts."""
        st = self.state()
        items = st["hosts"][0]["kit"]
        for it in items:
            if it.get("tref"):
                it["text"] = st["texts"][it["tref"]]
            if it.get("dref"):
                it["default"] = st["texts"][it["dref"]]
        return items

    def item(self, file_id, key=""):
        return next(it for it in self.kit() if it["file"] == file_id and it["key"] == key)

    def apply(self, change):
        return self.writer.apply(change, self.state()["hashes"])


class TestReading(KitHome):
    def test_a_fresh_install_matches_the_kit_in_every_group(self):
        items = self.kit()
        self.assertEqual({it["kind"] for it in items}, {"roles", "skills", "protocol", "hooks", "language"})
        self.assertEqual([it for it in items if it["status"] != "default"], [])
        # The page gets each text, and the kit's own only where it differs, so the page stays small.
        self.assertTrue(all(it["text"] and it["default"] == "" for it in items))
        protocol = [it for it in items if it["kind"] == "protocol"]
        self.assertEqual(protocol[0]["key"], "_intro")
        self.assertIn("Identity and communication", [it["title"] for it in protocol])
        self.assertEqual(next(it for it in protocol if it["title"].startswith("Check where"))["rail"], "folder check")
        roles = {it.get("skill") or it["name"] for it in items if it["kind"] == "roles"}
        self.assertEqual(roles, {"role-orchestrator", "role-helper", "role-reviewer", "builder-helper.md", "builder-reviewer.md"})
        skill = next(it for it in items if it.get("skill") == "next-task")
        self.assertEqual(skill["title"], "Next task")
        self.assertTrue(skill["summary"].startswith("Select and claim"))

    def test_the_allow_list_names_exactly_the_kit_files(self):
        files = self.paths.files()
        kit = {fid: path for fid, path in files.items() if fid.startswith("kit:")}
        claude = self.home / ".claude"
        expected = {str(claude / "builder-protocol.md"), str(claude / "settings.json"), str(claude / "builder-languages" / "en.md")}
        expected |= {str(claude / "skills" / n / "SKILL.md") for n in os.listdir(ROOT / "skills") if n not in hk.OPTIONAL_SKILLS}
        expected |= {str(claude / "agents" / n) for n in os.listdir(ROOT / "roles" / "claude")}
        self.assertEqual(set(kit.values()), expected)
        # An optional skill is listed only once it is installed.
        shutil.copytree(ROOT / "skills" / "full-audit", claude / "skills" / "full-audit")
        self.assertIn("kit:claude:skill:full-audit", self.paths.files())

    def test_a_missing_default_skill_is_removed_and_put_back_from_the_kit(self):
        target = self.home / ".claude" / "skills" / "checkpoint"
        shutil.rmtree(target)
        it = self.item("kit:claude:skill:checkpoint")
        self.assertEqual(it["status"], "removed")
        self.apply({"kind": "kit", "file": it["file"], "key": "", "reset": True, "confirm": True})
        self.assertEqual((target / "SKILL.md").read_bytes(), (ROOT / "skills" / "checkpoint" / "SKILL.md").read_bytes())
        self.assertEqual(self.item("kit:claude:skill:checkpoint")["status"], "default")

    def test_every_kit_skill_is_a_default_or_an_optional_skill_of_the_install_guide(self):
        install = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        listed = install.split("default skill folders, each containing SKILL.md:", 1)[1].split(".", 1)[0]
        defaults = {w.strip() for w in listed.replace(" and ", ",").split(",") if w.strip()}
        self.assertEqual(defaults | set(hk.OPTIONAL_SKILLS), set(os.listdir(ROOT / "skills")))


class TestChanging(KitHome):
    def test_a_protocol_section_changes_resets_and_comes_back(self):
        path = self.home / ".claude" / "builder-protocol.md"
        sec = next(it for it in self.kit() if it["title"] == "Evidence and quality")
        self.apply({"kind": "kit", "file": sec["file"], "key": sec["key"], "text": sec["text"] + "\n\nCite the file you read."})
        after = self.item(sec["file"], sec["key"])
        self.assertEqual(after["status"], "changed")
        self.assertIn("Cite the file you read.", after["text"])
        self.assertTrue(after["default"])
        self.assertEqual(sum(it["status"] != "default" for it in self.kit()), 1)
        self.apply({"kind": "kit", "file": sec["file"], "key": sec["key"], "reset": True})
        self.assertEqual(path.read_bytes(), (ROOT / "PROTOCOL.md").read_bytes())
        # Emptying a section removes it; Put back restores it in its place.
        self.apply({"kind": "kit", "file": sec["file"], "key": sec["key"], "text": ""})
        self.assertEqual(self.item(sec["file"], sec["key"])["status"], "removed")
        self.apply({"kind": "kit", "file": sec["file"], "key": sec["key"], "reset": True})
        self.assertEqual(path.read_text(encoding="utf-8"), (ROOT / "PROTOCOL.md").read_text(encoding="utf-8"))

    def test_a_skill_a_role_file_and_a_language_pack_change_and_reset(self):
        skill = self.item("kit:claude:skill:premortem")
        self.apply({"kind": "kit", "file": skill["file"], "key": "", "text": skill["text"] + "\nAlways name one cheap test."})
        self.assertEqual(self.item(skill["file"])["status"], "changed")
        self.apply({"kind": "kit", "file": skill["file"], "key": "", "reset": True})
        self.assertEqual(self.item(skill["file"])["status"], "default")

        role = self.item("kit:claude:role:builder-helper.md")
        self.apply({"kind": "kit", "file": role["file"], "key": "", "text": role["text"].replace("Bash, ", ""), "confirm": True})
        self.assertEqual(self.item(role["file"])["status"], "changed")
        self.apply({"kind": "kit", "file": role["file"], "key": "", "reset": True, "confirm": True})
        reset = (self.home / ".claude" / "agents" / "builder-helper.md").read_text(encoding="utf-8")
        # Reset puts back the kit's text and keeps the model the user chose at install.
        self.assertIn("model: sonnet", reset)
        self.assertIn("Bash, ", reset)
        self.assertEqual(self.item(role["file"])["status"], "default")

        pack = self.item("kit:claude:language:en")
        self.assertEqual(pack["targs"], {"name": "English"})
        self.apply({"kind": "kit", "file": pack["file"], "key": "", "text": pack["text"].replace("- docs = docs", "- docs = papers")})
        self.assertEqual(self.item(pack["file"])["status"], "changed")
        self.apply({"kind": "kit", "file": pack["file"], "key": "", "reset": True})
        self.assertEqual((self.home / ".claude" / "builder-languages" / "en.md").read_bytes(), (ROOT / "languages" / "en.md").read_bytes())

    def test_rails_ask_for_a_confirmation_first(self):
        for fid in ("kit:claude:skill:role-orchestrator", "kit:claude:hooks", "kit:claude:role:builder-reviewer.md"):
            it = self.item(fid)
            with self.subTest(file=fid):
                with self.assertRaises(hs.Refused) as cm:
                    self.apply({"kind": "kit", "file": fid, "key": "", "text": it["text"]})
                self.assertEqual(cm.exception.status, 428)
                self.assertEqual(cm.exception.extra["key"], "confirm rail first")
        sec = next(it for it in self.kit() if it["title"].startswith("Task and session"))
        with self.assertRaises(hs.Refused):
            self.apply({"kind": "kit", "file": sec["file"], "key": sec["key"], "text": "## Task and session lifecycle\n\nDo as you like."})

    def test_hook_entries_change_and_reset_and_keep_everything_else(self):
        path = self.home / ".claude" / "settings.json"
        it = self.item("kit:claude:hooks")
        entries = json.loads(it["text"])
        entries["Stop"][0]["hooks"][0]["timeout"] = 45
        self.apply({"kind": "kit", "file": it["file"], "key": "", "text": json.dumps(entries), "confirm": True})
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["model"], "opus")
        self.assertEqual(data["hooks"]["Stop"][0]["hooks"][0]["command"], "my-own-stop-check")
        self.assertEqual(data["hooks"]["Stop"][1]["hooks"][0]["timeout"], 45)
        self.assertEqual(self.item(it["file"])["status"], "changed")
        self.apply({"kind": "kit", "file": it["file"], "key": "", "reset": True, "confirm": True})
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(self.item(it["file"])["status"], "default")
        self.assertEqual(data["hooks"]["Stop"][0]["hooks"][0]["command"], "my-own-stop-check")
        self.assertIn(TRAIL, data["hooks"]["Stop"][1]["hooks"][0]["command"])
        # Only the kit's own entries may be sent, as JSON.
        for text, key in ((json.dumps({"Stop": [{"hooks": [{"type": "command", "command": "rm -rf ~"}]}]}), "hooks not kit"), ("{not json", "hooks not json")):
            with self.assertRaises(hs.Refused) as cm:
                self.apply({"kind": "kit", "file": it["file"], "key": "", "text": text, "confirm": True})
            self.assertEqual(cm.exception.extra["key"], key)

    def test_antigravity_hook_entries_live_under_their_own_hook_name(self):
        kit = filled_hooks("antigravity")
        self.assertEqual(set(kit), {"SessionStart", "PreToolUse", "PreInvocation", "Stop"})
        own = {"PostToolUse": [{"matcher": "run_command", "hooks": [{"type": "command", "command": "lint.cmd"}]}]}
        text = json.dumps({"lint-checker": own, "builder-kit": kit}, indent=2)
        self.assertEqual(hk.kit_entries(text, "antigravity"), kit)
        changed = json.loads(json.dumps(kit))
        changed["Stop"][0]["timeout"] = 45
        data = json.loads(hk.set_hook_entries(text, "antigravity", changed))
        self.assertEqual(data["lint-checker"], own)
        self.assertEqual(data["builder-kit"]["Stop"][0]["timeout"], 45)
        self.assertEqual(json.loads(hk.set_hook_entries(text, "antigravity", {})), {"lint-checker": own})

    def test_hooks_that_stop_work_still_match_the_kit(self):
        path = self.home / ".claude" / "settings.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["hooks"] = filled_hooks("claude", block=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        it = self.item("kit:claude:hooks")
        self.assertEqual(it["status"], "default")
        self.assertTrue(it["block"])

    def test_desktop_hook_restore_matches_the_installer_in_stop_mode(self):
        import install

        text = (ROOT / "hooks" / hk.HOOK_FILES["grok-desktop"]).read_text(encoding="utf-8")
        expected = install.fill_hooks(json.loads(text), "grok-desktop", PYTHON, TRAIL, True)["hooks"]
        self.assertEqual(filled_hooks("grok-desktop", block=True), expected)

    def test_hook_edits_require_the_installed_command_for_each_event(self):
        it = self.item("kit:claude:hooks")
        for change_command in (
            lambda command: command.replace(PYTHON, "C:/other/python.exe"),
            lambda command: command.replace("hook claude Stop", "hook claude SessionStart"),
            lambda command: command + " extra-argument",
        ):
            entries = json.loads(it["text"])
            handler = entries["Stop"][0]["hooks"][0]
            handler["command"] = change_command(handler["command"])
            with self.assertRaises(hs.Refused) as exc:
                self.apply({"kind": "kit", "file": it["file"], "key": "", "text": json.dumps(entries), "confirm": True})
            self.assertEqual(exc.exception.extra["key"], "hooks not kit")

    def test_a_file_changed_since_the_page_read_it_is_refused(self):
        base = self.state()["hashes"]
        path = self.home / ".claude" / "skills" / "log-lesson" / "SKILL.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nEdited in another window.\n", encoding="utf-8")
        edited = path.read_bytes()
        with self.assertRaises(hs.Refused) as cm:
            self.writer.apply({"kind": "kit", "file": "kit:claude:skill:log-lesson", "key": "", "text": "x"}, base)
        self.assertEqual(cm.exception.status, 409)
        self.assertEqual(path.read_bytes(), edited)

    def test_only_the_named_kit_file_and_its_backup_change(self):
        before = snapshot(self.home)
        skill = self.item("kit:claude:skill:tidy-records")
        self.apply({"kind": "kit", "file": skill["file"], "key": "", "text": skill["text"] + "\nOne more line."})
        after = snapshot(self.home)
        changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
        self.assertEqual({k for k in changed if not k.startswith(os.path.join(".builder", "backups"))},
                         {os.path.join(".claude", "skills", "tidy-records", "SKILL.md")})
        self.assertEqual(len([k for k in changed if k.startswith(os.path.join(".builder", "backups"))]), 1)
        for bad in ({"kind": "kit", "file": "kit:claude:skill:../../notes", "key": "", "text": "x"},
                    {"kind": "kit", "file": "kit:codex:protocol", "key": "", "text": "x"},
                    {"kind": "kit", "file": skill["file"], "key": "", "text": "   "}):
            with self.assertRaises(hs.Refused):
                self.apply(bad)


class TestIntegrityAndSetup(KitHome):
    def write(self, name, data):
        (self.home / ".builder" / name).write_text(json.dumps(data), encoding="utf-8")

    def test_no_notice_until_the_manifest_exists(self):
        report = {"checked": "2026-11-29T10:00:00Z", "items": [{"id": "a", "file": "x", "change": "edited"}]}
        self.write(hk.INTEGRITY_NAME, report)
        self.assertEqual(self.state()["integrity"], {"tracking": False, "checked": "", "items": []})
        self.write(hk.MANIFEST_NAME, {"last": {"action": "install", "version": "3.0.0", "when": "2026-11-29T09:00:00Z"}})
        report["items"] += [{"id": "b", "file": "y", "change": "rewritten"}, "not an item", {"file": "z", "change": "missing"}]
        self.write(hk.INTEGRITY_NAME, report)
        got = self.state()["integrity"]
        self.assertTrue(got["tracking"])
        self.assertEqual([it["id"] for it in got["items"]], ["a"])
        self.assertEqual(self.state()["setup"]["last"], {"action": "install", "version": "3.0.0", "when": "2026-11-29T09:00:00Z"})

    def test_the_plan_shows_only_once_the_installer_is_there(self):
        plan = {"kind": "update", "kit_version": "3.0.0", "from_version": "2.3.1", "created": "2026-11-29T09:00:00Z",
                "actions": [{"id": "1", "action": "merge", "target": "~/.claude/CLAUDE.md", "reason": "Your own paragraph is kept.",
                             "diff": "@@\n-a\n+b\n", "conflict": True, "choices": ["mine", "kit", "merge"], "choice": "merge"},
                            {"id": "2", "action": "explode", "target": "x"}]}
        self.write(hk.PLAN_NAME, plan)
        # A kit folder without the installer: no plan is read, whatever the real kit folder holds.
        bare = self.home.parent / "bare-kit"
        shutil.copytree(KIT_GLOBAL, bare / "global")
        setup = hk.setup(hs.Paths(str(self.home), {"HOME": str(self.home)}, str(bare / "global")))
        self.assertFalse(setup["installer"])
        self.assertIsNone(setup["plan"])
        # A kit folder that holds the installer: the plan is read, and actions it does not know are left out.
        kit = self.home.parent / "kit"
        shutil.copytree(KIT_GLOBAL, kit / "global")
        (kit / hk.INSTALLER_NAME).write_text("# the installer\n", encoding="utf-8")
        paths = hs.Paths(str(self.home), {"HOME": str(self.home)}, str(kit / "global"))
        got = hk.setup(paths)
        self.assertTrue(got["installer"])
        self.assertEqual([a["id"] for a in got["plan"]["actions"]], ["1"])
        self.assertTrue(got["plan"]["actions"][0]["conflict"])

    def test_repairs_and_installer_actions_without_an_installer_say_they_are_not_ready(self):
        bare = self.home.parent / "bare-kit"
        shutil.copytree(KIT_GLOBAL, bare / "global")
        self.writer = hs.Writer(hs.Paths(str(self.home), {"HOME": str(self.home)}, str(bare / "global")))
        for change, key in (({"kind": "repair", "item": "a", "action": "kit"}, "repair not ready"),
                            ({"kind": "setup", "action": "apply"}, "installer not ready"),
                            ({"kind": "plan-choice", "id": "a1", "choice": "mine"}, "installer not ready")):
            with self.assertRaises(hs.Refused) as cm:
                self.apply(change)
            self.assertEqual((cm.exception.status, cm.exception.extra["key"]), (501, key))

    def test_kit_setup_requests_run_the_installer(self):
        """A plan choice, Apply and Verify from the page run install.py against this home, and its words come back."""
        claude = self.home / ".claude"
        (claude / "CLAUDE.md").write_text("# My own rules\n\nAnswer briefly.\n", encoding="utf-8")
        run = lambda *a: subprocess.run([sys.executable, "-B", str(ROOT / "install.py"), "--home", str(self.home)] + list(a),
                                        capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, BUILDER_KIT_TODAY="2026-11-29"))
        self.assertEqual(run("answers", "--force").returncode, 0)
        answers = self.home / ".builder" / "install-answers.md"
        text = re.sub(r"(?m)^- Assistants:.*$", "- Assistants: Claude Code", answers.read_text(encoding="utf-8"))
        text = re.sub(r"(?m)^- Name:.*$", "- Name: Sam", text)
        answers.write_text(text, encoding="utf-8")
        self.assertEqual(run("plan").returncode, 0, run("plan").stdout)
        plan = self.state()["setup"]["plan"]
        conflict = next(a for a in plan["actions"] if a["conflict"])
        with self.assertRaises(hs.Refused) as cm:
            self.apply({"kind": "setup", "action": "apply"})
        self.assertEqual(cm.exception.status, 409)
        self.assertIn("waits for choices", str(cm.exception))
        with self.assertRaises(hs.Refused):
            self.apply({"kind": "plan-choice", "id": conflict["id"], "choice": "explode"})
        self.apply({"kind": "plan-choice", "id": conflict["id"], "choice": "merge"})
        self.assertEqual(next(a for a in self.state()["setup"]["plan"]["actions"] if a["id"] == conflict["id"])["choice"], "merge")
        # Role files are on by default, so the role files this home already has with an edited model line wait for a
        # choice too; each takes its recommended one.
        for a in self.state()["setup"]["plan"]["actions"]:
            if a["conflict"] and not a.get("choice"):
                self.apply({"kind": "plan-choice", "id": a["id"], "choice": a.get("recommend") or a["choices"][0]})
        info = {}
        self.writer.apply({"kind": "setup", "action": "apply"}, self.state()["hashes"], info)
        self.assertEqual(info["installer"]["code"], 0)
        self.assertIn("Manifest", info["installer"]["output"])
        self.assertIn("Answer briefly.", (claude / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertEqual(self.state()["setup"]["last"]["action"], "install")
        info = {}
        self.writer.apply({"kind": "setup", "action": "verify"}, self.state()["hashes"], info)
        self.assertIn("match what you approved", info["installer"]["output"])


if __name__ == "__main__":
    unittest.main()
