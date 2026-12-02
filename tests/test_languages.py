# ABOUTME: Checks that every language pack matches the English reference pack key by key.
# ABOUTME: Covers file names, record words, chat phrases and the kit hub's Interface strings.

import re
import unicodedata
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ROOT / "languages"
CODES = (
    "zh", "es", "hi", "ar", "pt", "bn", "ru", "ja", "de", "fr",
    "tr", "ko", "it", "id", "vi", "ur", "fa", "mr", "te", "ta",
)
NOTICE = "Builder Kit language pack, machine-translated. Corrections are welcome."
PRODUCTS = ("Claude Code", "Codex", "Antigravity CLI", "Grok Build", "Builder")
UNSAFE_NAME = re.compile(r'[/\\:*?"<>|\s]')
PLACEHOLDER = re.compile(r"`[^`]+`|<[^<>]+>")
LONG_DASHES = (chr(0x2014), chr(0x2013))
UI_PLACEHOLDER = re.compile(r"\{[a-z_]+\}")
QUOTED = re.compile(r'"([^"]+)"')
# The assistant searches the settings files for these words, so a request text that
# translates them sends it looking for a line that does not exist.
SETTINGS_WORDS = ("PERSONALIZE", "Plans", "Role models", "Helpers line")
# Commands, paths and product names the reader types or looks for exactly as written.
VERBATIM = ("trail.py serve", "hub-settings.md", "~/.builder/backups", "cleanupPeriodDays",
            "Claude Code", "Codex", "Python 3.14", "builder-protocol.md", "THEMING.md", "logo.png",
            "--kh-accent", "--kh-button-primary-bg", "url()", "## Token overrides", "create-theme", "tidy-records")


def read_pack(path):
    """Return the pack's entries as a list of (section, key, value) in file order."""
    entries = []
    section = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("- ") and " = " in line:
            key, _, value = line[2:].partition(" = ")
            entries.append((section, key, value))
    return entries


def values(entries, section):
    return [(key, value) for name, key, value in entries if name == section]


class TestLanguages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = read_pack(LANGUAGES / "en.md")
        cls.english = {key: value for _, key, value in cls.reference}
        cls.ui_reference = read_pack(LANGUAGES / "interface" / "en.md")
        cls.ui_english = {key: value for _, key, value in cls.ui_reference}

    def packs(self):
        # Missing packs are reported once, by test_every_pack_exists.
        paths = [(code, LANGUAGES / f"{code}.md") for code in CODES]
        return [(code, path, read_pack(path)) for code, path in paths if path.is_file()]

    def interface_packs(self):
        paths = [(code, LANGUAGES / "interface" / f"{code}.md") for code in CODES]
        return [(code, path, read_pack(path)) for code, path in paths if path.is_file()]

    def test_every_pack_exists(self):
        for code in CODES:
            with self.subTest(language=code):
                self.assertTrue((LANGUAGES / f"{code}.md").is_file())
                self.assertTrue((LANGUAGES / "interface" / f"{code}.md").is_file())

    def test_record_packs_hold_no_interface_section(self):
        for code in ("en",) + CODES:
            path = LANGUAGES / f"{code}.md"
            with self.subTest(language=code):
                text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
                self.assertNotIn("\n## Interface\n", "\n" + text)
                self.assertFalse(text.startswith("## Interface\n"))
                ui = (LANGUAGES / "interface" / f"{code}.md").read_text(encoding="utf-8").replace("\r\n", "\n")
                self.assertTrue(ui.startswith("## Interface\n"))

    def test_header_names_the_language_and_says_it_is_machine_translated(self):
        for code, path, _ in self.packs():
            with self.subTest(language=code):
                lines = path.read_text(encoding="utf-8").splitlines()
                self.assertRegex(lines[0], rf"^# \S.* \({code}\)$")
                body = [line for line in lines[1:6] if line.strip()]
                self.assertEqual(body[0], NOTICE)
                self.assertNotEqual(body[1], NOTICE)
                self.assertFalse(body[1].startswith(("- ", "#")))

    def test_sections_and_keys_match_the_reference_in_order(self):
        expected = [(section, key) for section, key, _ in self.reference]
        for code, _, entries in self.packs():
            with self.subTest(language=code):
                self.assertEqual([(section, key) for section, key, _ in entries], expected)

    def test_every_value_is_filled(self):
        for code, _, entries in self.packs():
            with self.subTest(language=code):
                for _, key, value in entries:
                    self.assertTrue(value.strip(), key)

    def test_names_are_safe_distinct_file_names(self):
        for code, _, entries in self.packs():
            with self.subTest(language=code):
                names = values(entries, "Names")
                for key, value in names:
                    self.assertIsNone(UNSAFE_NAME.search(value), f"{key} = {value}")
                    self.assertFalse(value.startswith(".") or value.endswith("."), value)
                    if self.english[key].endswith(".md"):
                        self.assertTrue(value.endswith(".md"), value)
                        self.assertGreater(len(value), len(".md"), value)
                folded = [value.casefold() for _, value in names]
                self.assertEqual(len(folded), len(set(folded)), folded)

    def test_decision_and_question_prefixes_are_short_and_distinct(self):
        for code, _, entries in self.packs():
            with self.subTest(language=code):
                prefixes = dict(values(entries, "Decisions record"))
                decision, question = prefixes["D"], prefixes["Q"]
                self.assertNotEqual(decision.casefold(), question.casefold())
                for prefix in (decision, question):
                    self.assertLessEqual(len(prefix), 3, prefix)
                    self.assertIsNone(re.search(r"[\d\s\-|:]", prefix), prefix)

    def test_decision_and_tag_words_hold_no_separators(self):
        for code, _, entries in self.packs():
            with self.subTest(language=code):
                for section in ("Decisions record", "Tags"):
                    for key, value in values(entries, section):
                        self.assertNotIn("|", value, key)
                        self.assertNotIn(":", value, key)
                for key, value in values(entries, "Tags"):
                    self.assertNotIn(" ", value, key)

    def test_machine_read_words_hold_no_invisible_characters(self):
        # A zero-width joiner or direction mark looks identical on screen but breaks matching.
        for code, _, entries in self.packs():
            with self.subTest(language=code):
                for section in ("Names", "Decisions record", "Tags"):
                    for key, value in values(entries, section):
                        hidden = [hex(ord(char)) for char in value if unicodedata.category(char) == "Cf"]
                        self.assertEqual(hidden, [], key)

    def test_phrases_keep_placeholders_options_and_product_names(self):
        for code, _, entries in self.packs():
            with self.subTest(language=code):
                for key, value in values(entries, "Phrases"):
                    source = self.english[key]
                    for placeholder in PLACEHOLDER.findall(source):
                        self.assertIn(placeholder, value, key)
                    for option in ("1. ", "2. "):
                        if option in source:
                            self.assertIn(option, value, key)
                    for product in PRODUCTS:
                        if product in source:
                            self.assertIn(product, value, key)

    def test_every_pack_has_every_interface_key(self):
        expected = [key for _, key, _ in self.ui_reference]
        self.assertGreater(len(expected), 0)
        for code, _, entries in self.interface_packs():
            with self.subTest(language=code):
                self.assertEqual([key for _, key, _ in entries], expected)

    def test_interface_placeholders_match_english(self):
        for code, _, entries in self.interface_packs():
            with self.subTest(language=code):
                for _, key, value in entries:
                    self.assertEqual(sorted(UI_PLACEHOLDER.findall(value)),
                                     sorted(UI_PLACEHOLDER.findall(self.ui_english[key])), key)

    def test_request_texts_keep_their_file_words(self):
        for code, _, entries in self.interface_packs():
            with self.subTest(language=code):
                for _, key, value in entries:
                    if not key.startswith("paste"):
                        continue
                    source = self.ui_english[key]
                    for quoted in QUOTED.findall(source):
                        self.assertIn(quoted, value, key)
                    for word in SETTINGS_WORDS:
                        if word in source:
                            self.assertIn(word, value, key)

    def test_interface_keeps_commands_paths_and_product_names(self):
        for code, _, entries in self.interface_packs():
            with self.subTest(language=code):
                for _, key, value in entries:
                    for word in VERBATIM:
                        if word in self.ui_english[key]:
                            self.assertIn(word, value, key)

    def test_no_long_dashes_in_any_pack(self):
        paths = sorted(LANGUAGES.glob("*.md")) + sorted((LANGUAGES / "interface").glob("*.md"))
        for path in paths:
            with self.subTest(file=path.name):
                text = path.read_text(encoding="utf-8")
                for dash in LONG_DASHES:
                    self.assertNotIn(dash, text)

    def test_readme_lists_every_pack(self):
        readme = (LANGUAGES / "README.md").read_text(encoding="utf-8")
        for code in ("en",) + CODES:
            self.assertRegex(readme, rf"(?m)^\| {code} \|")


if __name__ == "__main__":
    unittest.main()
