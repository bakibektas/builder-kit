# ABOUTME: Tests that every interface pack translates its strings instead of carrying the English text.
# ABOUTME: A string may equal English only when all its words are codes, units or that language's own loanwords.

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "languages" / "interface"

# Codes and units that every language writes as English does.
SHARED = {"id", "px", "h", "min", "s"}
# Words that are spelled the same in that language and that its pack already uses for the kit's terms. Compared in
# lower case; a string made only of slots and punctuation, such as "{name} ({n})", needs no entry.
SAME_WORDS = {
    "de": {"agent", "dashboard", "desktop", "global", "hooks", "logo", "name", "orchestrator", "pdfs", "plan", "skill",
           "skills", "status", "terminal", "theme", "tokens", "zoom"},
    "es": {"global", "hooks", "logo", "plan", "terminal", "tokens", "total"},
    "fr": {"agent", "agents", "archive", "assistant", "assistants", "date", "document", "documents", "global", "hooks",
           "image", "images", "instruction", "instructions", "journal", "logo", "maintenance", "mode", "option", "options",
           "pages", "plan", "plans", "question", "questions", "service", "session", "sessions", "terminal", "total",
           "zoom"},
    "id": {"data", "desktop", "edit", "folder", "global", "logo", "mode", "model", "no", "skill", "status", "terminal",
           "total"},
    "it": {"area", "desktop", "file", "input", "logo", "skill"},
    "pt": {"global", "hooks", "logo", "pdfs", "status", "terminal", "tokens", "total"},
    "tr": {"logo", "model", "no", "plan"},
    "vi": {"logo"},
}


def pack(code):
    """Return {key: text} for the interface section of one pack."""
    text = (PACKS / ("%s.md" % code)).read_text(encoding="utf-8").split("## Interface", 1)[-1]
    return dict(re.findall(r"(?m)^- (.+?) = (.*)$", text))


def words(text):
    """Return the lower-case words of `text`, leaving out {slots}, digits and punctuation."""
    return {w.lower() for w in re.findall(r"[^\W\d_]+", re.sub(r"\{\w+\}", "", text))}


def codes():
    return sorted(p.stem for p in PACKS.glob("*.md") if p.stem != "en")


class TestNoEnglishLeftInThePacks(unittest.TestCase):
    def test_every_string_is_translated_or_genuinely_the_same(self):
        en = pack("en")
        self.assertEqual(len(codes()), 20)
        for code in codes():
            own = pack(code)
            allowed = SHARED | SAME_WORDS.get(code, set())
            left = sorted(k for k, v in en.items() if own.get(k) == v and not words(v) <= allowed)
            with self.subTest(pack=code):
                self.assertEqual(left, [], "still in English in %s.md" % code)

    def test_every_allowed_word_is_still_needed(self):
        en = pack("en")
        for code, allowed in SAME_WORDS.items():
            own = pack(code)
            used = set().union(*(words(v) for k, v in en.items() if own.get(k) == v))
            with self.subTest(pack=code):
                self.assertEqual(sorted(allowed - used), [])


if __name__ == "__main__":
    unittest.main()
