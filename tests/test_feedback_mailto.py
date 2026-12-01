# ABOUTME: Tests the mailto: link the Send feedback page opens: valid, complete, within the length email apps accept.
# ABOUTME: Runs the page's own link code in Node for every kind of email, and checks the service keeps a cut text.

import base64
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
SETTINGS_JS = TRACKER / "templates" / "scripts" / "settings.js"
NODE = shutil.which("node")
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402

TO = "feedback-address-removed@example.invalid"
# Characters RFC 3986 allows in a URL without encoding; everything else must be percent-encoded.
URL_CHARS = re.compile(r"^[A-Za-z0-9\-._~%!$&'()*+,;=:@/?]*$")
LONG = "The map stays blank after the third reload. " * 120
WORLD = "Çalışmıyor: harita boş. 地图是空白的。 الخريطة فارغة. 😀 Ünïcödé\nsecond line\n\nthird paragraph"


def tech(kind, title):
    return "\n".join(["", "--- builder-kit-feedback v1 ---", "type: " + kind, "title: " + title, "kit: 3.0.0",
                      "assistant: Claude Code", "os: Windows 11", "hub-theme: default", "language: tr",
                      "records-language: en", "sent-by: hub", "--- end ---"])


def mail(kind, label, title, text, with_tech, images=0):
    """Build an email the way the page's feedbackMail does: the free text, then the part that is always kept."""
    main = [text.strip(), ""]
    if kind == "bug":
        main += ["Steps to reproduce: open the hub\nthen reload twice", "What I expected: the map"]
    keep = "Screenshots: %d attached" % images + ("\n" + tech(kind, title) if with_tech else "")
    return {"to": TO, "subject": "[Builder Kit] %s: %s" % (label, title), "body": "\n".join(main) + "\n" + keep, "keep": keep}


CASES = []
for kind, label in (("bug", "Bug report"), ("feature", "Feature request"), ("feedback", "Feedback"), ("question", "Question")):
    for with_tech in (True, False):
        for name, title, text in (("short", "Map is blank", "It does not draw."), ("long", "Map is blank", LONG),
                                  ("world", "Harita boş 地图 😀", WORLD), ("world-long", "Harita boş", (WORLD + "\n") * 40)):
            CASES.append({"name": "%s-%s-%s" % (kind, "tech" if with_tech else "plain", name),
                          "mail": mail(kind, label, title, text, with_tech, images=2)})


class TestMailtoLink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not NODE:
            raise unittest.SkipTest("Node.js is not installed; the page's settings code runs only in a browser here")
        script = SETTINGS_JS.read_text(encoding="utf-8")
        core = re.search(r"/\*prefs-core\*/(.*?)/\*/prefs-core\*/", script, re.S).group(1)
        with tempfile.TemporaryDirectory(prefix="builder-mailto-") as tmp:
            runner = Path(tmp) / "page.js"
            runner.write_text("var CASES=%s;\n%s\nprocess.stdout.write(JSON.stringify({max:KIT_MAILTO_MAX,links:CASES.map("
                              "function(c){return kitMailto(c.mail,KIT_MAILTO_MAX,'(NOTE)')})}))" % (json.dumps(CASES), core),
                              encoding="utf-8")
            out = subprocess.run([NODE, str(runner)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert out.returncode == 0, out.stderr
        got = json.loads(out.stdout)
        cls.max, cls.links = got["max"], got["links"]

    def parse(self, url):
        self.assertTrue(url.startswith("mailto:%s?" % TO), url[:60])
        query = url[len("mailto:%s?" % TO):]
        parts = dict(p.split("=", 1) for p in query.split("&"))
        self.assertEqual(sorted(parts), ["body", "subject"])
        # strict: a cut that split a character would leave invalid UTF-8 here.
        return {k: unquote(v, errors="strict") for k, v in parts.items()}

    def test_every_link_is_a_valid_mailto_url_within_the_length_email_apps_accept(self):
        self.assertLessEqual(self.max, 2000)
        for case, link in zip(CASES, self.links):
            with self.subTest(case=case["name"]):
                url = link["url"]
                self.assertRegex(url, URL_CHARS)
                self.assertLessEqual(len(url), self.max)
                got = self.parse(url)
                self.assertEqual(got["subject"], case["mail"]["subject"])

    def test_a_short_email_arrives_whole_with_its_line_breaks(self):
        for case, link in zip(CASES, self.links):
            if "long" in case["name"]:
                continue
            with self.subTest(case=case["name"]):
                self.assertFalse(link["cut"])
                self.assertEqual(self.parse(link["url"])["body"], case["mail"]["body"].replace("\n", "\r\n"))

    def test_a_long_email_is_cut_in_its_free_text_with_a_note_and_keeps_the_technical_block(self):
        for case, link in zip(CASES, self.links):
            if "long" not in case["name"]:
                continue
            with self.subTest(case=case["name"]):
                self.assertTrue(link["cut"])
                body = self.parse(link["url"])["body"]
                keep = case["mail"]["keep"].replace("\n", "\r\n")
                self.assertTrue(body.endswith("(NOTE)\r\n\r\n" + keep), body[-300:])
                start = body[:body.index("(NOTE)")].rstrip()
                self.assertTrue(case["mail"]["body"].replace("\n", "\r\n").startswith(start))
                self.assertGreater(len(start), 200)


class TestPageUsesTheLink(unittest.TestCase):
    def test_the_button_opens_the_checked_link_and_says_when_the_text_was_cut(self):
        js = SETTINGS_JS.read_text(encoding="utf-8")
        self.assertNotIn('location.href="mailto:"', js)
        self.assertIn("location.href=mt.url", js)
        self.assertIn("kitMailto(m,KIT_MAILTO_MAX,", js)
        self.assertIn('kitT(live?"fb cut saved":"fb cut copy"', js)


class TestServiceKeepsTheFullText(unittest.TestCase):
    def test_a_cut_email_saves_its_full_text_beside_the_images(self):
        with tempfile.TemporaryDirectory(prefix="builder-fb-") as tmp:
            home = Path(tmp) / "home"
            (home / ".builder").mkdir(parents=True)
            paths = hs.Paths(home=str(home), env={})
            opened = []
            w = hs.Writer(paths)
            w.opener = opened.append
            info = {}
            w.apply({"kind": "feedback-images", "title": "Map is blank", "files": [], "text": WORLD}, {}, info)
            folder = Path(info["feedback"]["folder"])
            self.assertEqual((folder / "message.txt").read_text(encoding="utf-8"), WORLD)
            self.assertEqual(info["feedback"]["files"], ["message.txt"])
            self.assertEqual(opened, [str(folder)])


if __name__ == "__main__":
    unittest.main()
