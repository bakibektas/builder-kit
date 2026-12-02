# ABOUTME: Tests the files a manual Builder setup copies, in isolated folders.
# ABOUTME: Checks the global entries, their default preferences, the skills and the links between them.
"""Check the files needed by a manual Builder setup in isolated directories."""

import re
import shutil
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
HOSTS = (
    ("Claude Code", ".claude", "CLAUDE.md"),
    ("Codex", ".codex", "AGENTS.md"),
    ("Antigravity CLI", ".gemini", "GEMINI.md"),
    ("Grok Build", ".grok", "GROK.md"),
)
ROLES = {"Orchestrator", "Helper", "Reviewer", "Decision audit"}
CORE_SKILLS = (
    "checkpoint", "create-theme", "log-lesson", "next-task", "premortem", "research-method",
    "review-task", "role-helper", "role-orchestrator", "role-reviewer", "send-feedback",
    "session-end", "session-start", "start-helper", "switch-language", "tidy-records",
)
OPTIONAL_SKILLS = ("full-audit", "job-search-research")


class TestSetup(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-setup-")
        self.addCleanup(temporary.cleanup)
        self.staging = Path(temporary.name).resolve()

    def test_global_entries_resolve_protocol_and_default_preferences(self):
        for host, config_name, filename in HOSTS:
            with self.subTest(host=host):
                config = self.staging / config_name
                config.mkdir()
                entry = Path(shutil.copy2(ROOT / "global" / filename, config))
                protocol = config / "builder-protocol.md"
                shutil.copy2(ROOT / "PROTOCOL.md", protocol)
                text = entry.read_text(encoding="utf-8")
                self.assertRegex(text, r"(?m)^Kit version 3\.\d+\.\d+")
                block = re.search(r"(?s)<!-- PERSONALIZE:.*?-->(.*?)<!-- /PERSONALIZE -->", text)
                self.assertIsNotNone(block)
                fields = dict(re.findall(r"(?m)^- ([^:\n]+): (.+)$", block[1]))
                self.assertEqual(fields["Decision review"], "every 10, with a blind reviewer")
                self.assertEqual(fields["Lesson compaction"], "every 10")
                self.assertEqual(fields["Kit hub"], "off")
                self.assertEqual(fields["Plans"], f"{host}=unknown")
                model_host, _, model_choices = fields["Role models"].removesuffix(")").partition(" (")
                roles = dict(choice.split("=", 1) for choice in model_choices.split(", "))
                self.assertEqual(model_host, host)
                self.assertEqual(set(roles), ROLES)
                self.assertTrue(all(roles.values()))
                # Read by the orchestrator before its first edit, never included: a helper would load it too,
                # and Antigravity CLI cuts an instruction file at 24 KB.
                self.assertEqual(self.relative_imports(entry), [])
                self.assertIn(f"`{protocol.name}` beside this file", text)
                # One shared text names every assistant's folder, so each finds the protocol beside its own copy.
                self.assertIn(f"`~/{config_name}/`", text)
                self.assertEqual(protocol.read_bytes(), (ROOT / "PROTOCOL.md").read_bytes())

    def test_two_languages_and_every_pack_installed_beside_the_protocol(self):
        for host, config_name, filename in HOSTS:
            with self.subTest(host=host):
                text = (ROOT / "global" / filename).read_text(encoding="utf-8")
                block = re.search(r"(?s)<!-- PERSONALIZE:.*?-->(.*?)<!-- /PERSONALIZE -->", text)[1]
                fields = dict(re.findall(r"(?m)^- ([^:\n]+): (.+)$", block))
                self.assertEqual(fields["Language"], "English (en). Replies and the kit hub use it.")
                self.assertTrue(fields["Records language"].startswith("English (en). New projects use"))
                self.assertNotIn("Records", {name for name in fields if name != "Records language"})
                self.assertIn("`builder-languages/` beside this file", text)
                config = self.staging / config_name
                config.mkdir()
                dest = config / "builder-languages"
                dest.mkdir()
                for pack in (ROOT / "languages").glob("*.md"):
                    if pack.name != "README.md":
                        shutil.copy(pack, dest / pack.name)
                self.assertEqual(len(list(dest.glob("*.md"))), 21)
                self.assertFalse((dest / "interface").exists())
                for pack in dest.glob("*.md"):
                    body = "\n" + pack.read_text(encoding="utf-8").replace("\r\n", "\n")
                    self.assertNotIn("\n## Interface\n", body)
        install = (ROOT / "INSTALL.md").read_text(encoding="utf-8")
        self.assertIn("`builder-languages/` beside the global entry", install)
        self.assertNotIn("builder-language.md", install)
        protocol = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
        self.assertIn("`builder-languages/` beside this protocol", protocol)
        self.assertIn("## Project languages", protocol)
        self.assertIn("`switch-language` skill", protocol)
        status = (ROOT / "project-template" / "docs" / "STATUS.md").read_text(encoding="utf-8")
        project = status.split("## Project", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(project, r"(?m)^- Records language: en$")

    def test_native_project_wrappers_import_the_shared_entry(self):
        project = self.staging / "project"
        shutil.copytree(ROOT / "project-template", project)
        shared = project / "AGENTS.md"
        self.assertTrue(shared.is_file())
        self.assertIn(shared, self.relative_imports(project / "CLAUDE.md"))

    def test_fresh_folder_setup_copies_records_from_the_template_beside_the_entry(self):
        records = ("STATUS.md", "JOURNAL.md", "DECISIONS.md", "LESSONS.md", "RESEARCH.md")
        for host, config_name, filename in HOSTS:
            with self.subTest(host=host):
                config = self.staging / config_name
                config.mkdir()
                entry = Path(shutil.copy2(ROOT / "global" / filename, config))
                shutil.copytree(ROOT / "project-template", config / "builder-template")
                self.assertIn("`builder-template/docs/` beside", entry.read_text(encoding="utf-8"))
                for name in records:
                    self.assertTrue((config / "builder-template" / "docs" / name).is_file(), name)
        protocol = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
        self.assertIn("`builder-template/docs/` beside `builder-protocol.md`", protocol)
        self.assertIn("`builder-template/` beside the global entry", (ROOT / "INSTALL.md").read_text(encoding="utf-8"))

    def test_complete_skill_folders_keep_metadata_and_linked_resources(self):
        skills = self.staging / "skills"
        for name in CORE_SKILLS + OPTIONAL_SKILLS:
            with self.subTest(skill=name):
                installed = skills / name
                shutil.copytree(ROOT / "skills" / name, installed)
                entry = installed / "SKILL.md"
                text = entry.read_text(encoding="utf-8")
                frontmatter = re.match(r"(?s)^---\n(.+?)\n---\n", text)
                self.assertIsNotNone(frontmatter)
                self.assertRegex(frontmatter[1], rf"(?m)^name: {re.escape(name)}$")
                self.assertRegex(frontmatter[1], r"(?m)^description: \S")
                linked = self.linked_resources(entry)
                if name == "job-search-research":
                    report = installed / "templates" / "report-template.html"
                    self.assertIn(report, linked)
                    html = report.read_text(encoding="utf-8")
                    self.assertTrue(html.lstrip().lower().startswith("<!doctype html>"))
                    self.assertTrue(html.rstrip().lower().endswith("</html>"))

    def relative_imports(self, entry):
        text = entry.read_text(encoding="utf-8")
        paths = [entry.parent / path for path in re.findall(r"(?m)^@\./([^\n]+)$", text)]
        for path in paths:
            self.assertTrue(path.is_file(), f"Missing import {path} from {entry}")
        return paths

    def linked_resources(self, entry):
        visited = {entry}
        pending = [entry]
        while pending:
            path = pending.pop()
            for link in re.findall(r"\]\((\S+?)\)", path.read_text(encoding="utf-8")):
                location = urlsplit(link)
                if location.scheme or location.netloc or not location.path:
                    continue
                target = (path.parent / unquote(location.path)).resolve()
                self.assertTrue(target.is_file(), f"Missing resource {link} from {path}")
                if target not in visited and target.suffix == ".md":
                    pending.append(target)
                visited.add(target)
        return visited


if __name__ == "__main__":
    unittest.main()
