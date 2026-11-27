# ABOUTME: Tests that theme token values pass only through an allowlist of CSS functions and quoted font names.
# ABOUTME: Guards against values that would make the page load files or run code through a theme.
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tracker"))
import hub_theme  # noqa: E402


class ThemeValueTests(unittest.TestCase):
    def test_allowed_values_pass(self):
        for value, name in (("#1b5fcc", "--kh-color-blue-600"), ("var(--kh-space-2)", "--kh-gap"),
                            ("calc((var(--kh-size-base) + 2px) * 1.5)", "--kh-size-6"),
                            ("rgba(0, 0, 0, 0.12)", "--kh-shadow-1"), ("cubic-bezier(0.2, 0, 0, 1)", "--kh-ease"),
                            ('"Segoe UI", Arial, sans-serif', "--kh-font-text"),
                            ("'Cascadia Mono', monospace", "--kh-type-code-family")):
            self.assertTrue(hub_theme.value_ok(value, name), value)

    def test_functions_that_load_or_run_are_refused(self):
        for value in ("image-set('x.png' 1x)", "cross-fade(var(--kh-a), var(--kh-b))", "url(x.png)", "src(x)",
                      "expression(alert(1))", "paint(worklet)", "element(#a)", "env(safe-area-inset-top)"):
            self.assertFalse(hub_theme.value_ok(value, "--kh-panel-bg"), value)

    def test_quotes_only_in_font_family_tokens(self):
        self.assertFalse(hub_theme.value_ok('"Segoe UI"', "--kh-panel-bg"))
        self.assertFalse(hub_theme.value_ok('"Segoe UI"'))
        self.assertTrue(hub_theme.value_ok('"Segoe UI"', "--kh-font-text"))

    def test_comments_and_double_slashes_are_refused(self):
        for value in ("1px /* x */", "a // b"):
            self.assertFalse(hub_theme.value_ok(value, "--kh-gap"), value)

    def test_function_names_inside_quotes_are_data(self):
        self.assertTrue(hub_theme.value_ok('"Image(set) Sans", serif', "--kh-font-text"))

    def test_var_only_of_kit_tokens(self):
        self.assertFalse(hub_theme.value_ok("var(--other)", "--kh-gap"))


if __name__ == "__main__":
    unittest.main()
