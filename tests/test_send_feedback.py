# ABOUTME: Tests the send-feedback skill: the fixed email format, the one address, and sending only after a yes.
# ABOUTME: The email format is a contract with the automation that reads the mail, so it is checked line by line.

import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import install  # noqa: E402

SKILL = ROOT / "skills" / "send-feedback" / "SKILL.md"
FORMAT = """To: feedback-address-removed@example.invalid
Subject: [Builder Kit] <Bug report | Feature request | Feedback | Question>: <short title>

<the user's text>

Steps to reproduce: <bug reports only>
What I expected: <bug reports only>
Screenshots: <n> attached

--- builder-kit-feedback v1 ---
type: bug | feature | feedback | question
title: <short title>
kit: <kit version>
assistant: <Claude Code | Codex | Antigravity CLI | Grok Build> <version if known>
os: <Windows 11 | macOS 15 | Linux (Ubuntu 24.04)>
hub-theme: <theme name>
language: <interface language code>
records-language: <code>
sent-by: assistant
--- end ---"""


class TestSendFeedback(unittest.TestCase):
    def setUp(self):
        self.text = SKILL.read_text(encoding="utf-8")

    def test_front_matter_names_the_skill_and_when_to_use_it(self):
        head = re.match(r"(?s)^---\n(.+?)\n---\n", self.text)
        self.assertIsNotNone(head)
        self.assertRegex(head[1], r"(?m)^name: send-feedback$")
        desc = re.search(r"(?m)^description: (.+)$", head[1])[1]
        for word in ("feedback", "bug report", "feature request", "question"):
            self.assertIn(word, desc)

    def test_the_email_format_is_word_for_word_the_contract(self):
        block = re.search(r"(?s)```text\n(To: feedback-address-removed@example\.invalid\n.*?--- end ---)\n```", self.text)
        self.assertIsNotNone(block, "the format block")
        self.assertEqual(block[1], FORMAT)

    def test_hello_at_baki_io_is_the_only_address(self):
        self.assertEqual(set(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", self.text)), {"feedback-address-removed@example.invalid"})

    def test_it_shows_everything_and_sends_only_after_a_yes(self):
        flat = " ".join(self.text.split())
        for phrase in ("mailto:", "yes", "attach", "hub-settings.md", "Kit version", "never adds personal data",
                       "never sends anything the user has not seen"):
            self.assertIn(phrase, flat)

    def test_the_installer_ships_it_to_every_assistant(self):
        self.assertNotIn("send-feedback", install.OPTIONAL_SKILLS)
        with tempfile.TemporaryDirectory(prefix="builder-feedback-") as tmp:
            home = Path(tmp).resolve()
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(install.main(["--home", str(home), "answers"]), 0)
                path = home / ".builder" / install.ANSWERS_MD
                text = path.read_text(encoding="utf-8")
                text = re.sub(r"(?m)^- Assistants:.*$", "- Assistants: Claude Code, Codex, Antigravity CLI", text)
                path.write_text(re.sub(r"(?m)^- Name:.*$", "- Name: Robin", text), encoding="utf-8")
                self.assertEqual(install.main(["--home", str(home), "plan"]), 0, out.getvalue())
            targets = {a["target"] for a in json.loads((home / ".builder" / install.PLAN_JSON).read_text(encoding="utf-8"))["actions"]}
            profile = install.Profile(home=str(home), env={})
            for host in install.HOSTS:
                self.assertIn(install.fwd(profile.skills_dir(host) / "send-feedback" / "SKILL.md"), targets, host)

    def test_readme_and_install_name_it_once(self):
        for name in ("README.md", "INSTALL.md"):
            self.assertEqual((ROOT / name).read_text(encoding="utf-8").count("feedback-address-removed@example.invalid"), 1, name)


if __name__ == "__main__":
    unittest.main()
