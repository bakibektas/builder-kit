# ABOUTME: Tests that feedback goes to the kit's GitHub Discussions and that nothing in the kit builds an email.
# ABOUTME: Checks the header link, the Settings section's code, the packs, the service and every file of the kit.

import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
TEMPLATES = TRACKER / "templates"
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402

DISCUSSIONS = "https://github.com/bakibektas/builder-kit/discussions"
CATEGORIES = [DISCUSSIONS + "/categories/" + c for c in ("q-a", "ideas", "show-and-tell", "general")]
# Split so that this file does not itself hold what it searches for.
EMAIL_LINK = "mail" + "to:"
# Any address at the maintainer's domain: the kit no longer names one.
DOMAIN_ADDRESS = re.compile(r"[A-Za-z0-9._%+-]+@" + "baki" + r"\.io")
NEW_KEYS = ("fb lede", "fb open", "fb where", "fb public", "fb categories", "fb cat qa", "fb cat ideas", "fb cat show",
            "fb cat general", "fb privacy", "fb privacy text", "fb details", "fb details help")
GONE_KEYS = ("fb address", "fb type", "fb type bug", "fb type feature", "fb type feedback", "fb type question", "fb title",
             "fb text", "fb steps", "fb expected", "fb images", "fb images choose", "fb images rule", "fb images paste",
             "fb tech", "fb tech help", "fb preview", "fb open mail", "fb attach files", "fb cut saved", "fb cut copy",
             "fb type help", "fb message", "fb kind missing", "fb send", "fb send needs", "fb send ready")


def pack_keys(path):
    """Return {key: text} for the interface section of one pack."""
    return dict(re.findall(r"(?m)^- (.+?) = (.*)$", path.read_text(encoding="utf-8").split("## Interface", 1)[-1]))


class TestHeaderButton(unittest.TestCase):
    def test_the_header_has_no_feedback_link(self):
        # Feedback is reached from Settings only, so the header keeps search and the gear.
        html = (TEMPLATES / "components" / "header.html").read_text(encoding="utf-8")
        self.assertNotIn("kfeed", html)
        self.assertNotIn(DISCUSSIONS, html)

    def test_the_header_shows_no_render_time(self):
        # The page updates itself while it is open, so a time of the last render says nothing useful.
        html = (TEMPLATES / "components" / "header.html").read_text(encoding="utf-8")
        self.assertNotIn("{{UPDATED}}", html)
        self.assertNotIn("kupd", html)

    def test_the_settings_heading_has_no_saving_label(self):
        js = (TEMPLATES / "scripts" / "settings.js").read_text(encoding="utf-8")
        self.assertNotIn('kitT("saving to files")', js)


class TestSettingsSection(unittest.TestCase):
    def setUp(self):
        self.js = (TEMPLATES / "scripts" / "settings.js").read_text(encoding="utf-8")

    def test_the_section_links_the_discussions_and_each_category(self):
        for url in [DISCUSSIONS] + CATEGORIES:
            self.assertIn('"%s"' % url, self.js)

    def test_no_email_screenshot_or_paste_code_is_left(self):
        for gone in ("kitMailto", "KIT_MAILTO_MAX", "feedbackMail", "feedback-images", "FB_IMAGE", "FB_CUT", "FB.images",
                     'addEventListener("paste"', "location.href=", EMAIL_LINK):
            self.assertNotIn(gone, self.js)

    def test_the_page_sends_nothing_to_a_feedback_route(self):
        self.assertNotIn("/api/feedback", (TEMPLATES / "scripts" / "service.js").read_text(encoding="utf-8"))


class TestServiceHasNoFeedbackCode(unittest.TestCase):
    def test_the_attachment_code_is_gone(self):
        for name in ("MAX_FEEDBACK_IMAGE", "MAX_FEEDBACK_IMAGES", "MAX_FEEDBACK_BODY", "MAX_FEEDBACK_TEXT", "open_folder",
                     "image_ext", "PNG_SIGNATURE"):
            self.assertFalse(hasattr(hs, name), name)
        self.assertFalse(hasattr(hs.Writer, "feedback_images"))
        self.assertNotIn("feedback", (TRACKER / "hub_service.py").read_text(encoding="utf-8").replace('"cat feedback"', "")
                         .replace("'cat feedback'", "").lower())


class TestPacks(unittest.TestCase):
    def setUp(self):
        self.packs = sorted((ROOT / "languages" / "interface").glob("*.md"))
        self.english = pack_keys(ROOT / "languages" / "interface" / "en.md")

    def test_twenty_one_packs(self):
        self.assertEqual(len(self.packs), 21)

    def test_every_pack_has_the_section_texts_and_none_of_the_form_texts(self):
        for path in self.packs:
            keys = pack_keys(path)
            with self.subTest(pack=path.stem):
                self.assertEqual([k for k in NEW_KEYS if not keys.get(k, "").strip()], [])
                self.assertEqual([k for k in GONE_KEYS if k in keys], [])

    def test_the_section_texts_are_translated_and_never_wait_in_english(self):
        self.assertEqual([k for k in NEW_KEYS if k in hs.UI_PENDING or k in hs.UI_EN], [])
        self.assertEqual([k for k in GONE_KEYS if k in hs.UI_PENDING], [])
        for path in self.packs:
            if path.stem == "en":
                continue
            keys = pack_keys(path)
            with self.subTest(pack=path.stem):
                self.assertEqual([k for k in NEW_KEYS if keys.get(k) == self.english[k]], [])

    def test_the_section_says_posts_are_public_and_what_to_leave_out(self):
        self.assertIn("public", self.english["fb public"])
        self.assertIn("GitHub account", self.english["fb public"])
        for word in ("names", "email addresses", "folder paths", "keys", "tokens", "other people", "screenshots"):
            self.assertIn(word, self.english["fb privacy text"])


def kit_files():
    """Return every file of the kit: the tracked and new files of a git checkout, else every file under the root."""
    try:
        out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT,
                             capture_output=True, timeout=60)
    except OSError:
        out = None
    if out is not None and out.returncode == 0 and out.stdout:
        return [ROOT / n for n in out.stdout.decode("utf-8").split("\0") if n]
    skip = {".git", ".tmp", "__pycache__"}
    return [p for p in ROOT.rglob("*") if p.is_file() and not skip.intersection(p.relative_to(ROOT).parts)]


class TestNoEmailAnywhere(unittest.TestCase):
    def test_no_file_of_the_kit_names_the_old_address_or_builds_an_email_link(self):
        found = []
        for path in kit_files():
            try:
                text = path.read_bytes().decode("utf-8").lower()
            except (OSError, UnicodeDecodeError):
                continue
            found += ["%s: %s" % (path.relative_to(ROOT).as_posix(), EMAIL_LINK)] if EMAIL_LINK in text else []
            found += ["%s: %s" % (path.relative_to(ROOT).as_posix(), m) for m in DOMAIN_ADDRESS.findall(text)]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
