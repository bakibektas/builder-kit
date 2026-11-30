# ABOUTME: Tests that an update keeps every customisation: the user's own skills and paragraphs, edited kit texts,
# ABOUTME: themes and hub settings, and that texts the user wrote through the hub are recorded as "yours".
"""An earlier kit is rebuilt as a copy of this one with an older version and changed texts, installed into a scratch
home, customised the way a user and the kit hub would, then upgraded with this kit."""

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

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import install  # noqa: E402

TODAY = "2026-11-29"
OLD_VERSION = "2.9.9"
NEW_PARA = "Use the project's memory files so the next session can retrieve the handoff."
OLD_PARA = "Use the memory files so that the next session finds the handoff."
USER_PARA = "Always write the handoff in the user's own words, so they can read it without the assistant."
USER_SKILL = "---\nname: my-release-notes\ndescription: Write my release notes my way.\n---\n\n# my-release-notes\n\nSteps of mine.\n"
ROLE_FIRST = "**Your role first.**"
DROPPED_SKILLS = ("retired-kept", "retired-changed")


def make_old_kit(dst):
    """Copy this kit to dst as an earlier version: older version lines, an older checkpoint text, two more skills."""
    skip = shutil.ignore_patterns(".git", ".tmp", "__pycache__", "tests", ".github", "release", "editions", "*.pyc")
    shutil.copytree(str(ROOT), str(dst), ignore=skip)
    for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md"):
        p = dst / "global" / name
        p.write_text(re.sub(r"(?m)^Kit version \S+", "Kit version %s" % OLD_VERSION, p.read_text(encoding="utf-8")),
                     encoding="utf-8")
    sk = dst / "skills" / "checkpoint" / "SKILL.md"
    text = sk.read_text(encoding="utf-8")
    assert NEW_PARA in text
    sk.write_text(text.replace(NEW_PARA, OLD_PARA), encoding="utf-8")
    proto = dst / "PROTOCOL.md"
    paras = proto.read_text(encoding="utf-8").split("\n\n")
    # The earlier protocol lacks one paragraph near its end, so the kit's protocol text changed since then.
    proto.write_text("\n\n".join(paras[:-2] + paras[-1:]), encoding="utf-8")
    for name in DROPPED_SKILLS:
        folder = dst / "skills" / name
        folder.mkdir()
        (folder / "SKILL.md").write_text("---\nname: %s\ndescription: A skill this kit no longer ships.\n---\n\n"
                                         "# %s\n\nOld steps.\n" % (name, name), encoding="utf-8")


class OldKitInstalled(unittest.TestCase):
    """A scratch home where the earlier kit is installed for Claude Code with the kit hub on."""

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="builder-old-kit-")
        cls.addClassCleanup(tmp.cleanup)
        cls.old_kit = Path(tmp.name).resolve() / "builder-kit"
        make_old_kit(cls.old_kit)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-custom-")
        self.addCleanup(tmp.cleanup)
        self.box = Path(tmp.name).resolve()
        self.home = self.box / "home"
        self.home.mkdir()
        self.claude = self.home / ".claude"
        self.builder = self.home / ".builder"
        os.environ["BUILDER_KIT_TODAY"] = TODAY
        self.addCleanup(os.environ.pop, "BUILDER_KIT_TODAY", None)
        self.profile = install.Profile(home=str(self.home), env={})
        self.install_old()

    # -- helpers
    def run_cmd(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = install.main(["--home", str(self.home)] + list(argv))
        return code, buf.getvalue()

    def run_old(self, *argv):
        res = subprocess.run([sys.executable, "-B", str(self.old_kit / "install.py"), "--home", str(self.home)] + list(argv),
                             capture_output=True, text=True, env=dict(os.environ, BUILDER_KIT_TODAY=TODAY))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return res.stdout

    def install_old(self):
        self.run_old("answers")
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        for label, value in (("Assistants", "Claude Code"), ("Name", "Robin"), ("Kit hub", "on")):
            text = re.sub(r"(?m)^- %s:.*$" % re.escape(label), "- %s: %s" % (label, value), text)
        path.write_text(text, encoding="utf-8")
        self.run_old("plan")
        self.run_old("apply")
        self.old = install.Kit(self.old_kit)

    def plan(self):
        code, out = self.run_cmd("plan")
        self.assertEqual(code, 0, out)
        return json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))

    def apply(self):
        code, out = self.run_cmd("apply")
        self.assertEqual(code, 0, out)
        return out

    def manifest(self):
        return json.loads((self.builder / install.MANIFEST).read_text(encoding="utf-8"))

    def skill(self, name):
        return self.claude / "skills" / name / "SKILL.md"

    def entry(self):
        return self.claude / "CLAUDE.md"

    def tracker(self, version):
        return self.claude / "builder-kit" / ("tracker-%s" % version)

    def hub_writes(self, path, text):
        """Write a text the way the kit hub's service writes the user's own text, then record it as theirs."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def add_user_paragraph(self, path, after, para):
        text = path.read_text(encoding="utf-8")
        paras = text.split("\n\n")
        at = next(i for i, p in enumerate(paras) if p.startswith(after))
        path.write_text("\n\n".join(paras[:at + 1] + [para] + paras[at + 1:]), encoding="utf-8")

    def customise(self):
        """The five customisations of the owner's note: a user skill, a user paragraph, an edited kit skill, an edited
        theme and custom hub settings, each saved the way the hub saves it."""
        mine = self.skill("my-release-notes")
        self.hub_writes(mine, USER_SKILL)
        install.record_yours(self.profile, mine, kit=self.old)
        self.add_user_paragraph(self.entry(), ROLE_FIRST, USER_PARA)
        install.record_yours(self.profile, self.entry(), paragraph=USER_PARA, kit=self.old)
        cp = self.skill("checkpoint")
        before = cp.read_text(encoding="utf-8")
        cp.write_text(before.replace("1. Capture the project id and root", "1. Write down the project id and root"),
                      encoding="utf-8")
        install.approve_write(self.profile, self.old, cp, before.encode("utf-8"), cp.read_bytes())
        ll = self.skill("log-lesson")
        before = ll.read_text(encoding="utf-8")
        ll.write_text(before.replace("A lesson changes future behavior.", "A lesson changes how I work next time."),
                      encoding="utf-8")
        install.approve_write(self.profile, self.old, ll, before.encode("utf-8"), ll.read_bytes())
        theme = self.tracker(OLD_VERSION) / "themes" / "default" / "theme.css"
        theme.write_text(theme.read_text(encoding="utf-8").replace("#fafbfc", "#fdf8f0"), encoding="utf-8")
        user_theme = self.builder / "themes" / "sand" / "theme.css"
        self.hub_writes(user_theme, ":root { --kh-color-neutral-0: #fffaf0; }\n")
        self.hub_writes(user_theme.parent / "theme.md", "# Sand\n\nExtends: default\n")
        self.hub_writes(self.builder / "hub-settings.md", "# Kit hub settings\n\n## Appearance\n- Theme: sand\n")
        rc = self.skill("retired-changed")
        before = rc.read_bytes()
        rc.write_text(rc.read_text(encoding="utf-8") + "\nA step of mine.\n", encoding="utf-8")
        install.approve_write(self.profile, self.old, rc, before, rc.read_bytes())
        return {"skill": mine, "theme": user_theme, "settings": self.builder / "hub-settings.md"}


class Upgrade(OldKitInstalled):
    def test_an_upgrade_keeps_all_five_customisations_and_asks_only_where_both_changed(self):
        saved = self.customise()
        snap = {k: p.read_bytes() for k, p in saved.items()}
        self.assertEqual(self.run_cmd("check")[0], 0)
        data = self.plan()
        self.assertEqual(data["kind"], "upgrade")
        choices = [a for a in data["actions"] if a["conflict"]]
        targets = [a["target"] for a in choices]
        self.assertEqual(targets, [install.fwd(self.skill("checkpoint"))] + [
            install.fwd(self.skill(n)) for n in ("retired-kept",)], targets)
        cp = choices[0]
        self.assertEqual(cp["choices"], ["merge", "kit", "mine"])
        self.assertEqual(cp["recommend"], "merge")
        self.assertIn("+" + NEW_PARA, cp["diff"])
        notes = " ".join(data["notes"])
        self.assertIn(install.fwd(self.skill("log-lesson")), notes)
        self.assertIn(install.fwd(self.skill("retired-changed")), notes)
        self.assertNotIn(install.fwd(saved["skill"]), {a["target"] for a in data["actions"]})
        for a in choices:
            self.assertEqual(self.run_cmd("choose", a["id"], "merge" if a is cp else "mine")[0], 0)
        self.apply()
        # 1. The user's skill, untouched and still recorded as theirs.
        self.assertEqual(saved["skill"].read_bytes(), snap["skill"])
        self.assertEqual(self.manifest()["files"][install.fwd(saved["skill"])]["source"], "yours")
        # 2. The user's paragraph, in its place right after the kit paragraph it followed.
        paras = install.paragraphs(self.entry().read_text(encoding="utf-8"))
        at = next(i for i, p in enumerate(paras) if p.startswith(ROLE_FIRST))
        self.assertEqual(paras[at + 1], USER_PARA)
        self.assertIn("Kit version %s" % install.Kit(ROOT).version, self.entry().read_text(encoding="utf-8"))
        # 3. The edited kit skill whose kit text changed: merged, the user's words and the kit's both there.
        cp_text = self.skill("checkpoint").read_text(encoding="utf-8")
        self.assertIn("1. Write down the project id and root", cp_text)
        self.assertIn(NEW_PARA, cp_text)
        self.assertNotIn(OLD_PARA, cp_text)
        # The edited kit skill whose kit text did not change: kept, without a question.
        self.assertIn("A lesson changes how I work next time.", self.skill("log-lesson").read_text(encoding="utf-8"))
        # 4. The edited theme: the kit's theme edit moves into this version's hub folder; the user's theme stays.
        new_theme = self.tracker(install.Kit(ROOT).version) / "themes" / "default" / "theme.css"
        self.assertIn("#fdf8f0", new_theme.read_text(encoding="utf-8"))
        self.assertEqual(saved["theme"].read_bytes(), snap["theme"])
        # 5. The hub settings, untouched.
        self.assertEqual(saved["settings"].read_bytes(), snap["settings"])
        # A skill the kit no longer ships: kept when the user changed it or chose to keep it.
        for name in DROPPED_SKILLS:
            self.assertTrue(self.skill(name).is_file(), name)
        code, out = self.run_cmd("verify")
        self.assertEqual(code, 0, out)
        again = self.plan()
        self.assertEqual([a for a in again["actions"] if a["conflict"]], [], [a["target"] for a in again["actions"]])

    def test_a_skill_the_kit_no_longer_ships_is_removed_only_on_the_owners_choice(self):
        data = self.plan()
        act = next(a for a in data["actions"] if a["target"] == install.fwd(self.skill("retired-kept")))
        self.assertEqual(act["action"], "remove")
        self.assertEqual(act["choices"], ["mine", "kit"])
        self.assertEqual(self.run_cmd("choose", act["id"], "kit")[0], 0)
        for a in data["actions"]:
            if a["conflict"] and a["id"] != act["id"]:
                self.run_cmd("choose", a["id"], a.get("recommend") or a["choices"][0])
        self.apply()
        self.assertFalse(self.skill("retired-kept").exists())
        self.assertEqual(len(list((self.builder / "backups").glob("*/.claude/skills/retired-kept/SKILL.md"))), 1)

    def test_an_edited_kit_text_whose_kit_text_did_not_change_is_kept_without_a_question(self):
        ll = self.skill("log-lesson")
        ll.write_text(ll.read_text(encoding="utf-8") + "\nMy own last step.\n", encoding="utf-8")
        data = self.plan()
        self.assertNotIn(install.fwd(ll), {a["target"] for a in data["actions"]})
        self.assertIn(install.fwd(ll), " ".join(data["notes"]))

    def test_a_user_paragraph_in_the_protocol_keeps_its_place_when_the_kit_protocol_changed(self):
        proto = self.claude / "builder-protocol.md"
        first = install.paragraphs(proto.read_text(encoding="utf-8"))[1]
        self.add_user_paragraph(proto, first, USER_PARA)
        install.record_yours(self.profile, proto, paragraph=USER_PARA, kit=self.old)
        data = self.plan()
        act = next(a for a in data["actions"] if a["target"] == install.fwd(proto))
        self.assertFalse(act["conflict"])
        self.assertIn("you added", act["reason"])
        for a in data["actions"]:
            if a["conflict"]:
                self.run_cmd("choose", a["id"], a.get("recommend") or a["choices"][0])
        self.apply()
        paras = install.paragraphs(proto.read_text(encoding="utf-8"))
        self.assertEqual(paras[2], USER_PARA)
        new_paras = install.paragraphs((ROOT / "PROTOCOL.md").read_text(encoding="utf-8"))
        self.assertEqual([p for p in paras if p != USER_PARA], new_paras)
        self.assertEqual(self.run_cmd("check")[0], 0)

    def test_a_user_paragraph_added_outside_the_hub_is_kept_and_stays_reported(self):
        self.add_user_paragraph(self.entry(), ROLE_FIRST, USER_PARA)
        data = self.plan()
        self.assertEqual([a["target"] for a in data["actions"] if a["conflict"] and "CLAUDE.md" in a["target"]], [])
        for a in data["actions"]:
            if a["conflict"]:
                self.run_cmd("choose", a["id"], a.get("recommend") or a["choices"][0])
        self.apply()
        self.assertIn(USER_PARA, self.entry().read_text(encoding="utf-8"))
        report = install.run_check(self.profile, install.Kit(ROOT))
        item = next(it for it in report["items"] if it["id"] == "claude:entry:CLAUDE.md")
        self.assertIn(USER_PARA, item["current"])
        self.assertNotIn(USER_PARA, item["approved"])


class Yours(OldKitInstalled):
    """record_yours, the function the kit hub's service calls after it writes the user's own text."""

    def test_a_users_skill_is_recorded_as_yours_and_an_outside_change_to_it_is_reported(self):
        mine = self.skill("my-release-notes")
        self.hub_writes(mine, USER_SKILL)
        key = install.record_yours(self.profile, mine, kit=self.old)
        rec = self.manifest()["files"][key]
        self.assertEqual((rec["source"], rec["kind"], rec["host"]), ("yours", "skills", "claude"))
        report = json.loads((self.builder / install.INTEGRITY).read_text(encoding="utf-8"))
        self.assertEqual(report["items"], [])
        self.assertIn("claude:skill:my-release-notes", [y["id"] for y in report["yours"]])
        mine.write_text(USER_SKILL + "\nChanged by someone else.\n", encoding="utf-8")
        report = install.run_check(self.profile, self.old)
        item = next(it for it in report["items"] if it["id"] == "claude:skill:my-release-notes")
        self.assertEqual(item["change"], "edited")
        self.assertTrue(item["yours"])
        self.assertIn("Your skill my-release-notes", item["title"])
        self.assertIsNone(item["kit"])

    def test_a_paragraph_is_recorded_without_approving_another_change_the_file_holds(self):
        entry = self.entry()
        entry.write_text(entry.read_text(encoding="utf-8").replace("Solo mode: the codename alone.", "Solo: none."),
                         encoding="utf-8")
        self.add_user_paragraph(entry, ROLE_FIRST, USER_PARA)
        install.record_yours(self.profile, entry, paragraph=USER_PARA, kit=self.old)
        rec = self.manifest()["files"][install.fwd(entry)]
        self.assertIn(install.para_sha12(USER_PARA), rec["yours"])
        item = next(it for it in install.run_check(self.profile, self.old)["items"] if it["id"] == "claude:entry:CLAUDE.md")
        self.assertIn("Solo: none.", item["current"])
        self.assertNotIn("Solo: none.", item["approved"])
        self.assertIn(USER_PARA, item["approved"])

    def test_removing_a_users_text_forgets_it(self):
        mine = self.skill("my-release-notes")
        self.hub_writes(mine, USER_SKILL)
        key = install.record_yours(self.profile, mine, kit=self.old)
        shutil.rmtree(mine.parent)
        install.record_yours(self.profile, mine, kit=self.old, removed=True)
        self.assertNotIn(key, self.manifest()["files"])
        self.add_user_paragraph(self.entry(), ROLE_FIRST, USER_PARA)
        install.record_yours(self.profile, self.entry(), paragraph=USER_PARA, kit=self.old)
        text = self.entry().read_text(encoding="utf-8").replace("\n\n" + USER_PARA, "")
        self.entry().write_text(text, encoding="utf-8")
        install.record_yours(self.profile, self.entry(), paragraph=USER_PARA, kit=self.old, removed=True)
        self.assertEqual(self.manifest()["files"][install.fwd(self.entry())].get("yours", []), [])
        self.assertEqual(install.run_check(self.profile, self.old)["items"], [])

    def test_a_kit_text_is_refused_without_a_paragraph(self):
        with self.assertRaises(install.Refused):
            install.record_yours(self.profile, self.skill("checkpoint"), kit=self.old)

    def test_a_kit_skill_with_the_name_of_a_users_skill_never_replaces_it_unasked(self):
        mine = self.skill("next-task")
        self.hub_writes(mine, USER_SKILL.replace("my-release-notes", "next-task"))
        m = self.manifest()
        m["files"].pop(install.fwd(mine), None)
        (self.builder / install.MANIFEST).write_text(json.dumps(m), encoding="utf-8")
        install.record_yours(self.profile, mine, kit=self.old)
        act = next(a for a in self.plan()["actions"] if a["target"] == install.fwd(mine))
        self.assertTrue(act["conflict"])
        self.assertEqual(act["recommend"], "mine")


class Paragraphs(unittest.TestCase):
    def test_a_users_paragraph_follows_its_kit_paragraph_or_the_one_before_when_that_one_is_gone(self):
        old = ["A", "B", "mine 1", "mine 2", "C", "D", "mine 3"]
        own = {install.para_sha12(p) for p in ("mine 1", "mine 2", "mine 3")}
        self.assertEqual(install.insert_own(old, ["A", "B", "new", "C", "D"], own),
                         ["A", "B", "mine 1", "mine 2", "new", "C", "D", "mine 3"])
        self.assertEqual(install.insert_own(old, ["A", "C", "E"], own), ["A", "mine 1", "mine 2", "C", "mine 3", "E"])
        self.assertEqual(install.insert_own(["mine 0", "A"], ["A"], {install.para_sha12("mine 0")}, end_mark="MARK"),
                         ["A", "MARK", "mine 0"])

    def test_a_three_way_merge_keeps_both_changes_and_says_when_they_collide(self):
        base = ["A", "B", "C"]
        self.assertEqual(install.merge_paragraphs(base, ["A2", "B", "C"], ["A", "B", "C2"]), (["A2", "B", "C2"], True))
        self.assertEqual(install.merge_paragraphs(base, ["A", "B", "mine", "C"], ["A", "B", "kit", "C"]),
                         (["A", "B", "mine", "kit", "C"], True))
        merged, clean = install.merge_paragraphs(base, ["A", "B mine", "C"], ["A", "B kit", "C"])
        self.assertFalse(clean)
        self.assertEqual(merged, ["A", "B mine", "B kit", "C"])
        self.assertIsNone(install.added_paragraphs(base, ["A", "C"]))
        self.assertEqual(install.added_paragraphs(base, ["A", "new", "B", "C"]), [install.para_sha12("new")])


class SameVersionHub(unittest.TestCase):
    """This kit installed with the kit hub; a theme of the hub's folder is changed by hand."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-theme-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        self.home.mkdir()
        self.builder = self.home / ".builder"
        os.environ["BUILDER_KIT_TODAY"] = TODAY
        self.addCleanup(os.environ.pop, "BUILDER_KIT_TODAY", None)
        self.run_cmd("answers")
        path = self.builder / install.ANSWERS_MD
        text = path.read_text(encoding="utf-8")
        for label, value in (("Assistants", "Claude Code"), ("Name", "Robin"), ("Kit hub", "on")):
            text = re.sub(r"(?m)^- %s:.*$" % re.escape(label), "- %s: %s" % (label, value), text)
        path.write_text(text, encoding="utf-8")
        self.assertEqual(self.run_cmd("plan")[0], 0)
        self.assertEqual(self.run_cmd("apply")[0], 0)
        self.theme = self.home / ".claude" / "builder-kit" / ("tracker-%s" % install.Kit(ROOT).version) / "themes" / "default" / "theme.css"

    def run_cmd(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = install.main(["--home", str(self.home)] + list(argv))
        return code, buf.getvalue()

    def plan(self):
        self.assertEqual(self.run_cmd("plan")[0], 0)
        return json.loads((self.builder / install.PLAN_JSON).read_text(encoding="utf-8"))

    def test_an_edited_theme_is_never_copied_over(self):
        mine = self.theme.read_text(encoding="utf-8").replace("#fafbfc", "#fdf8f0")
        self.theme.write_text(mine, encoding="utf-8")
        data = self.plan()
        self.assertEqual(data["actions"], [])
        self.assertIn(install.fwd(self.theme), " ".join(data["notes"]))
        # As if the kit's own theme had changed since it was installed: the owner chooses, merge included.
        m = json.loads((self.builder / install.MANIFEST).read_text(encoding="utf-8"))
        older = (ROOT / "tracker" / "themes" / "default" / "theme.css").read_text(encoding="utf-8").replace(
            "/* White. */", "/* Plain white. */")
        m["files"][install.fwd(self.theme)]["base"] = install.store_text(self.builder, older.encode("utf-8"))
        (self.builder / install.MANIFEST).write_text(json.dumps(m), encoding="utf-8")
        act = next(a for a in self.plan()["actions"] if a["target"] == install.fwd(self.theme))
        self.assertEqual((act["choices"], act["recommend"]), (["merge", "kit", "mine"], "mine"))
        self.assertEqual(self.run_cmd("choose", act["id"], "mine")[0], 0)
        self.assertEqual(self.run_cmd("apply")[0], 0)
        self.assertEqual(self.theme.read_text(encoding="utf-8"), mine)
        code, out = self.run_cmd("verify")
        self.assertEqual(code, 0, out)
        self.assertEqual([a for a in self.plan()["actions"] if a["target"] == install.fwd(self.theme)], [])


if __name__ == "__main__":
    unittest.main()
