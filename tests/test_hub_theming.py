# ABOUTME: Tests the kit hub's theming: the token contract, base.css free of raw values, theme folders and checks.
# ABOUTME: Also the logo sanitiser, white-label settings, token overrides and a hub page that stays one self-contained file.
"""Kit hub themes. Every test works in a temporary home folder; nothing reads or writes the real user profile."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_language_tracker import install_tracker, write_project

ROOT = Path(__file__).resolve().parents[1]
TRACKER = ROOT / "tracker"
TEMPLATES = TRACKER / "templates"
BASE_CSS = TEMPLATES / "styles" / "base.css"
sys.path.insert(0, str(TRACKER))
import hub_service as hs  # noqa: E402
import hub_theme as ht  # noqa: E402

KIT_THEMES = ("default", "contrast")
# CSS colour keywords. A theme names its colours; base.css never does.
COLOR_WORDS = ("aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood cadetblue "
               "chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey "
               "darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray "
               "darkturquoise darkviolet deeppink deepskyblue dimgray dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro "
               "ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lawngreen "
               "lemonchiffon lightblue lightcoral lightcyan lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue "
               "lightslategray lightsteelblue lightyellow lime limegreen linen magenta maroon mediumblue mediumorchid mediumpurple navy "
               "olive orange orangered orchid peru pink plum purple red rebeccapurple salmon sienna silver skyblue slateblue slategray snow "
               "springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen").split()
# Base tokens a component rule must reach through a semantic or component token: colours and type.
BASE_ONLY = re.compile(r"var\((--kh-(?:color|font-(?:text|numbers|code)|size-(?:\d|base)|weight|leading|tracking|figures|shadow|scrim|"
                       r"duration|easing)-?[a-z0-9-]*)")


def declarations(css):
    """Yield (selector, property, value) for every declaration of a style sheet; media query lines are skipped."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for block in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        selector = block.group(1).strip()
        if selector.startswith("@keyframes"):
            continue
        for decl in block.group(2).split(";"):
            if ":" in decl:
                prop, value = decl.split(":", 1)
                yield selector, prop.strip().lower(), value.strip()


def default_tokens():
    blocks, docs = ht.kit_default()
    return ht.tokens_of(blocks), docs


class Home(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="builder-hub-theming-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "home"
        (self.home / ".builder").mkdir(parents=True)

    def user_theme(self, name, css, extends="default", logo=None):
        folder = self.home / ".builder" / "themes" / name
        folder.mkdir(parents=True)
        (folder / "theme.css").write_text(css, encoding="utf-8")
        (folder / "theme.md").write_text("# %s\n\n- Author: Test\n- Version: 1\n- Extends: %s\n" % (name, extends), encoding="utf-8")
        if logo is not None:
            (folder / "logo.svg").write_text(logo, encoding="utf-8")
        return folder


class TestBaseStyles(unittest.TestCase):
    """base.css holds structure and components only: every colour, type size, family, radius and shadow is a token."""

    def test_base_css_holds_no_raw_values(self):
        problems = []
        for selector, prop, value in declarations(BASE_CSS.read_text(encoding="utf-8")):
            low = value.lower()
            where = "%s { %s: %s }" % (selector[:60], prop, value[:60])
            if re.search(r"#[0-9a-f]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(", low):
                problems.append("raw colour: " + where)
            words = set(re.findall(r"(?<![-\w])[a-z]+(?![-\w(])", re.sub(r"var\([^)]*\)", "", low)))
            if prop not in ("content", "grid-template-columns") and words & set(COLOR_WORDS):
                problems.append("colour keyword: " + where)
            if prop == "font-size" and re.search(r"\d(?:px|pt|em|rem)\b", low) and "var(" not in low:
                problems.append("raw font size: " + where)
            if prop == "font-family" and not re.fullmatch(r"(var\(--kh-[a-z0-9-]+\)\s*,?\s*)+|inherit", low):
                problems.append("font family: " + where)
            if prop == "font" and low not in ("inherit",):
                problems.append("font shorthand: " + where)
            if (prop == "box-shadow" or prop.endswith("radius")) and not re.fullmatch(r"((var\(--kh-[a-z0-9-]+\)|none|0)\s*)+", low):
                problems.append("raw %s: %s" % (prop, where))
            if prop == "transition" and re.search(r"\d+m?s\b", low):
                problems.append("raw duration: " + where)
            for token in BASE_ONLY.findall(value):
                problems.append("base token %s used directly: %s" % (token, where))
        self.assertEqual(problems, [])


class TestTokenContract(unittest.TestCase):
    """Every token the page uses is defined in the default theme, in both modes where it is a colour role."""

    def used_tokens(self):
        used = set()
        for path in [BASE_CSS] + sorted((TEMPLATES / "scripts").glob("*.js")) + [TRACKER / "trail.py", TRACKER / "hub_service.py"]:
            used |= set(re.findall(r"var\((--kh-[a-z0-9-]+)", path.read_text(encoding="utf-8")))
        return used

    def test_every_used_token_is_defined(self):
        tokens, _docs = default_tokens()
        languages = set(re.findall(r"(--kh-[a-z0-9-]+)\s*:", (TEMPLATES / "styles" / "languages.css").read_text(encoding="utf-8")))
        self.assertEqual(sorted(self.used_tokens() - set(tokens) - languages), [])

    def test_every_component_token_is_used(self):
        tokens, docs = default_tokens()
        base = BASE_CSS.read_text(encoding="utf-8")
        referenced = set(re.findall(r"var\((--kh-[a-z0-9-]+)", base))
        for entry in tokens.values():
            for value in entry.values():
                referenced |= set(re.findall(r"var\((--kh-[a-z0-9-]+)", value))
        unused = sorted(k for k in tokens if docs[k][0].startswith("Component") and k not in referenced)
        self.assertEqual(unused, [])

    def test_colour_roles_have_light_and_dark_values(self):
        tokens, docs = default_tokens()
        for name, entry in tokens.items():
            with self.subTest(token=name):
                if docs[name][0].startswith("Semantic") and "all" not in entry:
                    self.assertEqual(set(entry), {"light", "dark"})
        required = ["--kh-surface-%s" % s for s in ("page", "panel", "raised", "sunken", "overlay")]
        required += ["--kh-text-%s" % s for s in ("primary", "secondary", "muted", "inverse", "link")]
        required += ["--kh-state-%s" % s for s in ("needs-you", "good", "warning", "bad", "info")]
        required += ["--kh-interaction-%s" % s for s in ("hover", "pressed", "selected", "disabled")]
        required += ["--kh-chart-series-%d" % n for n in range(1, 9)]
        required += ["--kh-button-primary-bg-hover", "--kh-type-label-size", "--kh-focus-ring-color", "--kh-scrollbar-thumb"]
        self.assertEqual([t for t in required if t not in tokens], [])
        for name in required[:19]:
            self.assertEqual(set(tokens[name]), {"light", "dark"}, name)

    def test_every_token_has_a_meaning_and_theming_md_lists_it(self):
        tokens, docs = default_tokens()
        doc = (TRACKER / "THEMING.md").read_text(encoding="utf-8")
        self.assertEqual([k for k in tokens if not docs[k][1]], [])
        self.assertEqual([k for k in tokens if "`%s`" % k not in doc], [])
        # The reference at the end of THEMING.md is what `trail.py theme tokens` prints, so the two never drift apart.
        self.assertTrue(doc.endswith(ht.token_reference()))

    def test_names_follow_one_pattern(self):
        tokens, _docs = default_tokens()
        self.assertEqual([k for k in tokens if not ht.TOKEN_NAME.match(k)], [])


class TestLook(unittest.TestCase):
    """The default theme's look: one type scale, one control height, and controls that show they can be used."""

    @classmethod
    def setUpClass(cls):
        cls.tokens, _docs = default_tokens()
        cls.css = BASE_CSS.read_text(encoding="utf-8")
        cls.rules = {}
        for selector, prop, value in declarations(cls.css):
            cls.rules.setdefault(selector, {})[prop] = value

    def base_of(self, token):
        """Follow a token through the tokens it points at and return the last name, or the value it ends in."""
        seen = set()
        while token in self.tokens and token not in seen:
            seen.add(token)
            m = re.fullmatch(r"var\((--kh-[a-z0-9-]+)\)", self.tokens[token].get("all", ""))
            if not m:
                break
            token = m.group(1)
        return token

    def test_every_text_size_is_a_step_of_the_type_scale(self):
        steps = {"--kh-size-%d" % n for n in range(1, 7)}
        off_scale = []
        for selector, prop, value in declarations(self.css):
            # A size of 0 hides a word that stays for screen readers; inherit takes the size of the element around it.
            if prop != "font-size" or value in ("0", "inherit"):
                continue
            m = re.fullmatch(r"var\((--kh-[a-z0-9-]+)\)", value)
            if not m or self.base_of(m.group(1)) not in steps:
                off_scale.append("%s { font-size: %s }" % (selector[:60], value))
        self.assertEqual(off_scale, [])

    def test_the_type_scale_has_six_rising_sizes(self):
        sizes = []
        for n in range(1, 7):
            # A size may sit inside max() with the readable floor, which holds it up when the text size is set small.
            m = re.fullmatch(r"(?:max\(var\(--kh-size-floor(?:-micro)?\), )?calc\(var\(--kh-size-base\) \* ([0-9.]+)(?: / ([0-9.]+))?\)\)?",
                             self.tokens["--kh-size-%d" % n]["all"])
            self.assertIsNotNone(m, "--kh-size-%d must follow --kh-size-base, so the Text size setting moves every size" % n)
            sizes.append(15 * float(m.group(1)) / float(m.group(2) or 1))
        self.assertEqual(sizes, sorted(set(sizes)))
        self.assertGreaterEqual(sizes[0], 12, "the smallest text must stay readable at the default text size")

    def test_controls_share_one_height(self):
        for token in ("--kh-button-height", "--kh-input-height", "--kh-icon-button-size"):
            with self.subTest(token=token):
                self.assertEqual(self.base_of(token), "--kh-control-height")
        for token in ("--kh-segmented-height", "--kh-subtab-height"):
            with self.subTest(token=token):
                self.assertIn("var(--kh-control-height)", self.tokens[token]["all"])

    def test_what_can_be_used_shows_a_pointer(self):
        for selector in ("button,a.btn", "a", "select", "details>summary", "input[type=checkbox],input[type=radio]", ".gear,.ib",
                         ".ptable tbody tr", "table.xtable tr.xm", "button.chip"):
            with self.subTest(selector=selector):
                self.assertEqual(self.rules.get(selector, {}).get("cursor"), "pointer")

    def test_controls_have_hover_pressed_and_selected_states(self):
        for selector in ("button:hover,a.btn:hover", "button:active,a.btn:active", "button:disabled,button:disabled:hover", "button.primary:hover",
                         "button.primary:active", ".seg button:hover", ".seg button:active", ".tablist.main button:hover",
                         ".tablist.main button[aria-selected=true]", ".tablist:not(.main) button:hover",
                         ".tablist:not(.main) button[aria-selected=true]", "button.chip:hover", "button.chip[aria-pressed=true]",
                         ".gear:hover,.ib:hover", ".gear:active,.ib:active", "a:hover", "select:hover", ".sp-nav a:hover",
                         ".sp-nav a[aria-current=page]", ".ptable tbody tr:hover td,table.xtable tr.xm:hover td"):
            with self.subTest(selector=selector):
                self.assertIn(selector, self.rules)
        self.assertIn("outline", self.rules[":focus-visible"])

    def test_a_chosen_segment_and_a_button_do_not_look_alike(self):
        chosen = self.rules[".seg button[aria-pressed=true],.seg button[aria-pressed=true]:hover"]
        self.assertEqual(chosen["background"], "var(--kh-segmented-bg-selected)")
        self.assertEqual(self.tokens["--kh-segmented-bg"]["all"], "transparent")
        self.assertEqual(self.base_of("--kh-segmented-track"), "--kh-surface-sunken")
        self.assertEqual(self.base_of("--kh-button-secondary-bg"), "--kh-surface-raised")

    def test_sections_sit_on_panels(self):
        panel = self.rules[".waiting,.projects,.tabgroup.main"]
        self.assertEqual(panel["background"], "var(--kh-panel-bg)")
        self.assertEqual(panel["box-shadow"], "var(--kh-panel-shadow)")
        self.assertEqual(self.base_of("--kh-totals-bg"), "--kh-surface-panel")
        self.assertEqual(self.base_of("--kh-dialog-bg"), "--kh-surface-overlay")
        for mode in ("light", "dark"):
            self.assertNotEqual(self.tokens["--kh-surface-page"][mode], self.tokens["--kh-surface-panel"][mode], mode)

    def test_search_results_stay_in_view_and_the_map_shows_one_drawing(self):
        self.assertEqual(self.rules["#kit-results"]["position"], "sticky")
        self.assertEqual(self.rules["svg.sv.mmh"]["display"], "none")


class TestThemeCheck(Home):
    def check(self, name):
        ok, report = ht.check(name, str(self.home))
        return ok, [m for level, m in report if level == "error"]

    def test_the_kit_themes_pass(self):
        for name in KIT_THEMES:
            with self.subTest(theme=name):
                ok, errors = self.check(name)
                self.assertTrue(ok, errors)

    def test_the_example_in_theming_md_passes(self):
        doc = (TRACKER / "THEMING.md").read_text(encoding="utf-8")
        example = doc[doc.index("## A small theme"):]
        md = re.search(r"```markdown\n(.*?)```", example, re.S).group(1)
        css = re.search(r"```css\n(.*?)```", example, re.S).group(1)
        folder = self.user_theme("forest", css)
        (folder / "theme.md").write_text(md, encoding="utf-8")
        ok, errors = self.check("forest")
        self.assertTrue(ok, errors)

    def test_a_missing_dark_value_fails(self):
        self.user_theme("half", ':root[data-theme="light"] { --kh-surface-page: #fafafa; }\n')
        ok, errors = self.check("half")
        self.assertFalse(ok)
        self.assertTrue(any("--kh-surface-page has a light value but no dark value" in e for e in errors), errors)

    def test_low_contrast_fails(self):
        self.user_theme("faint", ':root[data-theme="light"] { --kh-text-muted: #d0d0d0; }\n:root[data-theme="dark"] { --kh-text-muted: #9aa1aa; }\n')
        ok, errors = self.check("faint")
        self.assertFalse(ok)
        self.assertTrue(any("light mode: --kh-text-muted on --kh-surface-page" in e for e in errors), errors)

    def test_unknown_and_undefined_tokens_fail(self):
        self.user_theme("odd", ":root { --kh-not-a-token: 1px; --kh-accent-text: var(--kh-missing); }\n")
        ok, errors = self.check("odd")
        self.assertFalse(ok)
        self.assertTrue(any("--kh-not-a-token is not a token" in e for e in errors), errors)
        self.assertTrue(any("--kh-missing is used but never defined" in e for e in errors), errors)

    def test_alike_chart_colours_fail(self):
        self.user_theme("muddy", ":root { --kh-chart-series-2: #257de0; --kh-chart-series-3: #2a7fe2; }\n")
        ok, errors = self.check("muddy")
        self.assertFalse(ok)
        self.assertTrue(any("--kh-chart-series-1 and --kh-chart-series-2 look too alike" in e for e in errors), errors)

    def test_a_theme_extending_a_missing_theme_fails(self):
        self.user_theme("orphan", ":root { --kh-radius-medium: 4px; }\n", extends="nowhere")
        ok, errors = self.check("orphan")
        self.assertFalse(ok)
        self.assertIn("nowhere", errors[0])

    def test_unsafe_values_are_left_out(self):
        css = (":root { --kh-accent: red;}body{x; --kh-surface-page: url(https://example.com/x.png); }\n"
               "@import url(x.css);\n.x { color: red }\n")
        blocks, _docs, errors = ht.parse_theme_css(css)
        # The block ends at the first brace, so what follows it is an unknown block and is left out whole.
        self.assertEqual(blocks["all"], {"--kh-accent": "red"})
        self.assertGreaterEqual(len(errors), 2)
        for bad in ("red;}body{", "url(x)", "a<b", "x\\y", '"unbalanced', "var(--other)"):
            self.assertFalse(ht.value_ok(bad), bad)
        for good in ("#336699", "calc(var(--kh-size-base) * 1.2)", '"Segoe UI", sans-serif', "0 1px 2px rgba(0, 0, 0, 0.5)"):
            self.assertTrue(ht.value_ok(good, "--kh-font-text"), good)

    def test_the_command_passes_a_kit_theme_and_fails_a_broken_one(self):
        self.user_theme("faint", ':root[data-theme="light"] { --kh-text-primary: #eeeeee; }\n:root[data-theme="dark"] { --kh-text-primary: #ffffff; }\n')
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
        run = [sys.executable, str(TRACKER / "trail.py"), "theme", "check"]
        good = subprocess.run(run + ["contrast"], env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        self.assertIn("passes every check", good.stdout)
        bad = subprocess.run(run + ["faint"], env=env, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("--kh-text-primary on --kh-surface-page", bad.stdout)


class TestThemeFolders(Home):
    def test_a_user_theme_wins_over_the_kit_theme_of_its_name(self):
        self.user_theme("contrast", ":root { --kh-radius-medium: 9px; }\n", extends="contrast")
        listed = ht.list_themes(str(self.home))
        self.assertEqual(listed["contrast"]["source"], "user")
        loaded = ht.load("contrast", str(self.home))
        self.assertEqual(loaded["errors"], [])
        self.assertEqual(loaded["tokens"]["--kh-radius-medium"], {"all": "9px"})
        # What the kit's contrast theme sets is still inherited.
        self.assertEqual(loaded["tokens"]["--kh-accent"]["dark"], "#ffd60a")
        settings = hs.parse_hub_settings("## Appearance\n- Theme: contrast\n")
        look = hs.page_theme(hs.Paths(str(self.home), {}), settings)
        self.assertEqual(look["theme"], "contrast")
        self.assertIn("--kh-radius-medium:9px", look["theme_css"])

    def test_an_unknown_theme_shows_the_default(self):
        look = hs.page_theme(hs.Paths(str(self.home), {}), hs.parse_hub_settings("## Appearance\n- Theme: nonesuch\n"))
        self.assertEqual(look["theme"], "default")
        self.assertEqual(look["theme_css"], "")

    def test_theme_new_starts_from_a_theme_and_passes_its_check(self):
        folder = ht.new_theme("my-brand", "default", str(self.home))
        self.assertEqual(Path(folder), self.home / ".builder" / "themes" / "my-brand")
        self.assertIn("- Extends: default", (Path(folder) / "theme.md").read_text(encoding="utf-8"))
        self.assertIn("--kh-accent:", (Path(folder) / "theme.css").read_text(encoding="utf-8"))
        self.assertTrue(ht.check("my-brand", str(self.home))[0])
        with self.assertRaises(ht.ThemeError):
            ht.new_theme("my-brand", "default", str(self.home))
        with self.assertRaises(ht.ThemeError):
            ht.new_theme("My Brand!", "default", str(self.home))
        with self.assertRaises(ht.ThemeError):
            ht.new_theme("other", "nonesuch", str(self.home))

    def test_settings_from_before_theme_folders_keep_working(self):
        text = ("## Appearance\n- Theme: quiet\n\n## Theme quiet\n- light bg: #ffffff\n- dark accent: #79a6ff\n- light accent: #224488\n\n"
                "## Theme paper\n- light bg: #fafafa\n- dark bg: #101010\n")
        s = hs.parse_hub_settings(text)
        self.assertEqual(s["Appearance"]["Theme"], "default")
        # Only the line the user changed counts in the section the kit used to write.
        self.assertEqual(s["themes"]["quiet"], {"light accent": "#224488"})
        listed = ht.list_themes(str(self.home), s["themes"])
        self.assertEqual(listed["paper"]["source"], "settings")
        paper = ht.load("paper", str(self.home), s["themes"])
        self.assertEqual(paper["tokens"]["--kh-surface-page"], {"light": "#fafafa", "dark": "#101010"})

    def test_a_theme_folder_reached_through_a_link_is_ignored(self):
        real = self.home / "elsewhere"
        real.mkdir()
        (real / "theme.css").write_text(":root { --kh-radius-medium: 1px; }\n", encoding="utf-8")
        (self.home / ".builder" / "themes").mkdir(parents=True)
        try:
            os.symlink(real, self.home / ".builder" / "themes" / "linked", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("This system does not let the test make a link.")
        self.assertNotIn("linked", ht.list_themes(str(self.home)))


class TestLogos(Home):
    def test_the_sanitiser_removes_scripts_events_and_outside_references(self):
        dirty = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 10 10" onload="alert(1)">'
                 '<script>alert(2)</script><style>@import url(https://example.com/x.css);</style>'
                 '<foreignObject><div xmlns="http://www.w3.org/1999/xhtml">hi</div></foreignObject>'
                 '<image href="https://example.com/track.png"/><a href="javascript:alert(3)"><rect width="5" height="5"/></a>'
                 '<defs><linearGradient id="g"><stop offset="0" stop-color="#123456"/></linearGradient></defs>'
                 '<circle id="kit-q" cx="5" cy="5" r="4" fill="url(#g)" onclick="x()" style="fill:red"/>'
                 '<use xlink:href="https://example.com/sprite.svg#a"/><use href="#kit-q"/>'
                 '<path d="M0 0L10 10" fill="url(https://example.com/x)"/></svg>')
        clean, removed = ht.sanitize_svg(dirty)
        low = clean.lower()
        for gone in ("script", "alert", "onload", "onclick", "style", "foreignobject", "<image", "example.com", "javascript", "<a "):
            self.assertNotIn(gone, low)
        self.assertIn('id="kh-logo-g"', clean)
        self.assertIn('fill="url(#kh-logo-g)"', clean)
        self.assertIn('id="kh-logo-kit-q"', clean)
        self.assertIn('href="#kh-logo-kit-q"', clean)
        self.assertNotIn('id="kit-q"', clean)
        self.assertTrue(removed)

    def test_entities_and_non_svg_files_are_refused(self):
        for text in ('<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY a "x">]><svg xmlns="http://www.w3.org/2000/svg">&a;</svg>',
                     "<html><body>no</body></html>", "<svg", "x" * (ht.MAX_SVG + 1)):
            with self.assertRaises(ht.ThemeError):
                ht.sanitize_svg(text)

    def test_a_png_logo_becomes_a_data_uri_within_its_limit(self):
        png = self.home / "logo.png"
        png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 64)
        markup, _ = ht.logo_markup(str(png))
        self.assertTrue(markup.startswith('<img alt="" src="data:image/png;base64,'))
        png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * ht.MAX_PNG)
        with self.assertRaises(ht.ThemeError):
            ht.logo_markup(str(png))
        png.write_bytes(b"GIF89a" + b"\x00" * 10)
        with self.assertRaises(ht.ThemeError):
            ht.logo_markup(str(png))

    def test_the_kit_logo_follows_the_theme_colours(self):
        clean, removed = ht.logo_markup(str(TRACKER / "themes" / "default" / "logo.svg"))
        self.assertEqual(removed, [])
        self.assertIn('fill="currentColor"', clean)
        self.assertIn('fill-rule="evenodd"', clean)
        self.assertIn('data-kh="dot"', clean)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,6}\b", clean))
        self.assertIn("<title>baki.io</title>", clean)


class TestTokenOverrides(Home):
    def setUp(self):
        super().setUp()
        self.paths = hs.Paths(str(self.home), {"HOME": str(self.home)})

    def apply(self, change):
        writer = hs.Writer(self.paths)
        return writer.apply(change, hs.state(self.paths)["hashes"])

    def test_an_override_is_saved_shown_and_removed(self):
        self.apply({"kind": "token", "mode": "dark", "token": "--kh-accent", "value": "#88aaff"})
        self.apply({"kind": "token", "mode": "all", "token": "--kh-radius-medium", "value": "2px"})
        text = (self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8")
        self.assertIn("## Token overrides", text)
        self.assertIn("- dark --kh-accent: #88aaff", text)
        settings = hs.parse_hub_settings(text)
        self.assertEqual(settings["Token overrides"]["dark"], {"--kh-accent": "#88aaff"})
        look = hs.page_theme(self.paths, settings)
        self.assertIn("--kh-accent:#88aaff", look["tokens_css"])
        self.assertIn("--kh-radius-medium:2px", look["tokens_css"])
        self.apply({"kind": "token", "mode": "dark", "token": "--kh-accent", "value": ""})
        self.assertNotIn("- dark --kh-accent: #88aaff", (self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8"))

    def test_unknown_tokens_and_unsafe_values_are_refused(self):
        for change in ({"kind": "token", "mode": "all", "token": "--kh-nope", "value": "1px"},
                       {"kind": "token", "mode": "all", "token": "--kh-accent", "value": "red;}body{display:none"},
                       {"kind": "token", "mode": "sideways", "token": "--kh-accent", "value": "#123456"}):
            with self.subTest(change=change):
                with self.assertRaises(hs.Refused):
                    self.apply(change)
        self.assertFalse((self.home / ".builder" / "hub-settings.md").exists())

    def test_white_label_values_are_checked(self):
        self.apply({"kind": "hub", "values": [["Appearance", "Product name", "Atelier Nord"], ["Appearance", "Show logo", "no"]]})
        s = hs.parse_hub_settings((self.home / ".builder" / "hub-settings.md").read_text(encoding="utf-8"))
        self.assertEqual((s["Appearance"]["Product name"], s["Appearance"]["Show logo"]), ("Atelier Nord", "no"))
        for bad in ("<b>x</b>", "", "x" * 41, "a{b}"):
            with self.assertRaises(hs.Refused):
                self.apply({"kind": "hub", "values": [["Appearance", "Product name", bad]]})


class TestRenderedPage(unittest.TestCase):
    """A rendered hub with a white-label name, the user's own logo and a user theme."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="builder-hub-theming-page-")
        sandbox = Path(cls.tmp.name).resolve()
        cls.profile = sandbox / "profile"
        builder = cls.profile / ".builder"
        (builder / "brand").mkdir(parents=True)
        (builder / "brand" / "logo.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 4" onload="alert(1)"><script>alert(2)</script><rect width="4" height="4"/></svg>',
            encoding="utf-8")
        theme = builder / "themes" / "atelier"
        theme.mkdir(parents=True)
        (theme / "theme.css").write_text(':root[data-theme="light"] { --kh-accent: #7a2e8c; }\n:root[data-theme="dark"] { --kh-accent: #d9a6e6; }\n',
                                         encoding="utf-8")
        (theme / "theme.md").write_text("# Atelier\n\n- Extends: default\n", encoding="utf-8")
        (builder / "hub-settings.md").write_text("# Kit hub settings\n\n## Appearance\n- Theme: atelier\n- Product name: Atelier & Nord\n- Logo: brand\n",
                                                 encoding="utf-8")
        codex = cls.profile / ".codex"
        installed = codex / "builder-kit" / "tracker-3.0.0"
        install_tracker(installed)
        root = sandbox / "kiln"
        write_project(root, {})
        env = {k: v for k, v in os.environ.items() if k not in ("TRAIL_DISPLAY_ROOT", "XDG_CONFIG_HOME", "XDG_DESKTOP_DIR")}
        env.update(HOME=str(cls.profile), USERPROFILE=str(cls.profile), CODEX_HOME=str(codex), CLAUDE_CONFIG_DIR=str(cls.profile / ".claude"),
                   BUILDER_PROJECTS_LIST=str(builder / "projects.md"), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
        result = subprocess.run([sys.executable, str(installed / "trail.py"), "--host", "codex", "render", str(root)], cwd=sandbox, env=env,
                                capture_output=True, text=True, encoding="utf-8", timeout=120)
        assert result.returncode == 0, result.stdout + result.stderr
        cls.html = (builder / "kit-hub.html").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_white_label_name_shows_in_the_header_and_the_title(self):
        self.assertIn("<title>Atelier &amp; Nord</title>", self.html)
        self.assertIn('<span class="kproduct" id="kit-product">Atelier &amp; Nord</span>', self.html)

    def test_the_brand_logo_is_inlined_clean(self):
        header = self.html[self.html.index('<header class="khead">'):self.html.index("</header>")]
        self.assertIn('class="kname has-logo"', header)
        self.assertIn("<svg", header)
        self.assertNotIn("alert", header)
        self.assertNotIn("onload", header)

    def test_the_chosen_theme_is_inlined(self):
        theme = re.search(r'<style id="kit-theme">(.*?)</style>', self.html, re.S).group(1)
        self.assertIn("--kh-accent:#7a2e8c", theme)
        self.assertIn("--kh-accent:#d9a6e6", theme)
        self.assertIn("--kh-surface-page:", re.search(r'<style id="kit-theme-default">(.*?)</style>', self.html, re.S).group(1))
        self.assertIn('"atelier":{"title":"Atelier","source":"user"', self.html)

    def test_the_page_stays_one_self_contained_file(self):
        self.assertNotIn("<link", self.html)
        self.assertIsNone(re.search(r"<script[^>]*\ssrc=", self.html))
        self.assertIsNone(re.search(r"<(?:img|iframe)[^>]*\ssrc=\"(?:https?:)?//", self.html))
        styles = "".join(re.findall(r"<style[^>]*>(.*?)</style>", self.html, re.S))
        self.assertNotIn("url(", styles)
        self.assertNotIn("@import", styles)
        self.assertIn("default-src 'none'", self.html)

    def test_the_time_window_is_a_segmented_control_and_the_main_tabs_form_a_panel(self):
        control = re.search(r'<div class="wctl"[^>]*>(.*?)</div>', self.html, re.S).group(1)
        segments = re.search(r'<span class="seg">(.*?)</span><label class="wnum">', control, re.S)
        self.assertIsNotNone(segments, control[:200])
        self.assertEqual(re.findall(r'data-win="([^"]+)"', segments.group(1)), ["7", "30", "90", "all"])
        self.assertIn('<div class="tabgroup main" data-tabgroup="proj"', self.html)

    def test_rendered_markup_uses_classes_not_inline_styles(self):
        styles = set(re.findall(r'\sstyle="([^"]*)"', self.html))
        allowed = re.compile(r"^(?:width:\d+(?:\.\d+)?%|flex-grow:\d+|--indent:\d+)$")
        self.assertEqual(sorted(s for s in styles if not allowed.match(s)), [])


if __name__ == "__main__":
    unittest.main()
