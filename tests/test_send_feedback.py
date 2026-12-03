# ABOUTME: Tests the send-feedback skill: the assistant drafts a GitHub Discussions post that the person posts.
# ABOUTME: Checks the category links, the privacy reminder, that it never posts itself, and that every assistant gets it.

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
DISCUSSIONS = "https://github.com/bakibektas/builder-kit/discussions"
CATEGORIES = {"Q&A": "q-a", "Ideas": "ideas", "Show and tell": "show-and-tell", "General": "general"}


class TestSendFeedback(unittest.TestCase):
    def setUp(self):
        self.text = SKILL.read_text(encoding="utf-8")
        self.flat = " ".join(self.text.split())

    def test_front_matter_names_the_skill_and_when_to_use_it(self):
        head = re.match(r"(?s)^---\n(.+?)\n---\n", self.text)
        self.assertIsNotNone(head)
        self.assertRegex(head[1], r"(?m)^name: send-feedback$")
        desc = re.search(r"(?m)^description: (.+)$", head[1])[1]
        for word in ("feedback", "bug report", "idea", "question", "GitHub Discussions"):
            self.assertIn(word, desc)

    def test_it_gives_the_link_of_each_category(self):
        for name, slug in CATEGORIES.items():
            self.assertIn("[%s](%s/categories/%s)" % (name, DISCUSSIONS, slug), self.text)

    def test_it_writes_to_no_address_and_builds_no_email(self):
        self.assertEqual(re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", self.text), [])
        self.assertNotIn("mail" + "to:", self.text.lower())

    def test_the_person_posts_it_and_the_assistant_never_does(self):
        for phrase in ("never posts", "posts it themselves", "never uses their GitHub or email connections",
                       "public", "screenshots", "only if they agree", "Kit version", "the person's own words"):
            self.assertIn(phrase, self.flat)

    def test_it_names_what_to_leave_out(self):
        for word in ("names", "email addresses", "folder paths", "keys", "tokens", "other people"):
            self.assertIn(word, self.flat)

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

    def test_the_guides_point_at_the_discussions(self):
        for name in ("README.md", "INSTALL.md", "docs/USING.md", "docs/INSTALL-GUIDE.md", "tracker/README.md"):
            self.assertIn(DISCUSSIONS, (ROOT / name).read_text(encoding="utf-8"), name)


if __name__ == "__main__":
    unittest.main()
