# ABOUTME: Kit hub themes: finds theme folders, merges their design tokens, checks them and writes the page's CSS.
# ABOUTME: Also cleans logos, SVG and PNG, so a theme or brand logo can be inlined into the self-contained page.
"""Themes for the kit hub.

A theme is a folder holding theme.css (design token values for both modes), theme.md (its name, author,
description, version and the theme it extends) and an optional logo. The kit's themes sit in
tracker/themes/, a user's in ~/.builder/themes/; a user theme with a kit theme's name wins. Every theme extends the
kit's default theme, which defines every token: tracker/THEMING.md documents them.

Theme files come from the user, and the page inlines what they hold, so every value is checked against a small
grammar here (no url(), no braces, no semicolons, no markup) and every logo is rebuilt from an allowlist.
"""
import base64
import math
import os
import re
import shutil
import struct
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

KIT_THEMES = Path(__file__).resolve().parent / "themes"
DEFAULT_THEME = "default"
# The theme name hub-settings.md used before themes were folders; it means the default theme.
LEGACY_DEFAULT = "quiet"
TOKEN_NAME = re.compile(r"^--kh-[a-z0-9]+(?:-[a-z0-9]+)*$")
THEME_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
# What a token value may hold: colours, lengths, numbers, font lists, calc(), var(--kh-...), shadows and easings.
# Quotes are for font names; ':' '<' '>' '{' '}' ';' '\' and '@' never appear, so a value cannot leave its rule.
VALUE_CHARS = re.compile(r"""^[A-Za-z0-9 #%.,()'"+\-*/_]{1,400}$""")
MAX_THEME_CSS = 256 * 1024
# An SVG larger than this cannot be cleaned, so the page turns it into a picture first.
MAX_SVG = 200 * 1024
# The largest logo the service stores. The page shrinks a photo before sending it, so this is the last check,
# and a file of this size still fits in one request. A stored raster is inlined, so the inline limit matches.
LOGO_CEILING = 512 * 1024
MAX_PNG = LOGO_CEILING
# The page shrinks a logo to this long side and about this many bytes. compact_raster uses the same limits,
# so a test can check the size without a browser.
LOGO_LONG_SIDE = 512
LOGO_AIM = 48 * 1024
LOGO_FILES = ("logo.svg", "logo.webp", "logo.png", "logo.jpg", "logo.gif", "logo.avif", "logo.ico")
LOGO_EXT = {"svg": "svg", "png": "png", "jpeg": "jpg", "gif": "gif", "webp": "webp", "avif": "avif", "ico": "ico"}
LOGO_MIME = {"png": "image/png", "jpeg": "image/jpeg", "gif": "image/gif", "webp": "image/webp",
             "avif": "image/avif", "ico": "image/x-icon"}
MODES = ("light", "dark")
# The selectors a theme.css may use: values for both modes, then the light and the dark value of a colour role.
BLOCK_OF = {":root": "all", ':root[data-theme="light"]': "light", ':root[data-theme="dark"]': "dark"}
DARK_SELECTORS = ('@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){%s}}', ':root[data-theme="dark"]{%s}')
# Tokens a new theme starts with, copied with their current values, so a person sees at once what to change.
STARTER_TOKENS = ("--kh-accent", "--kh-accent-hover", "--kh-accent-text", "--kh-surface-page", "--kh-surface-panel",
                  "--kh-surface-raised", "--kh-text-primary", "--kh-text-muted", "--kh-font-text", "--kh-radius-medium")
# hub-settings.md theme lines from before themes were folders, and the token each one sets now.
LEGACY_TOKENS = {"bg": "--kh-surface-page", "ink": "--kh-text-primary", "muted": "--kh-text-muted", "line": "--kh-border-subtle",
                 "hover": "--kh-interaction-hover", "accent": "--kh-accent", "good": "--kh-state-good", "warn": "--kh-state-warning",
                 "bad": "--kh-state-bad", "s1": "--kh-chart-assistant-claude", "s2": "--kh-chart-assistant-codex",
                 "s3": "--kh-chart-assistant-antigravity", "font": "--kh-font-text", "radius": "--kh-radius-medium"}


class ThemeError(ValueError):
    """A theme or logo that cannot be used; the message says why in plain words."""


# ---------------------------------------------------------------- values and parsing
# Only these CSS functions may appear in a token value. An allowlist, because a list of banned words misses
# functions that load files (image-set, cross-fade, src and the next one CSS adds).
VALUE_FUNCTIONS = frozenset(("var", "calc", "min", "max", "clamp", "rgb", "rgba", "hsl", "hsla", "hwb", "lab", "lch",
                             "oklab", "oklch", "color-mix", "cubic-bezier", "steps"))


def quotes_allowed(name):
    """Return True for the font family tokens, the only tokens whose values may hold quoted names."""
    return bool(name) and (name.startswith("--kh-font-") or name.endswith("-family"))


def value_ok(value, name=None):
    """Return True when value is safe and well formed as the value of token name (see VALUE_CHARS, VALUE_FUNCTIONS).

    Quoted strings are allowed only in font family tokens; without a name, no quotes are allowed."""
    if not isinstance(value, str) or not VALUE_CHARS.match(value):
        return False
    if value.count('"') % 2 or value.count("'") % 2:
        return False
    if ('"' in value or "'" in value) and not quotes_allowed(name):
        return False
    # Quoted font names are data, not code: look for functions and comments only outside them.
    bare = re.sub(r"\"[^\"]*\"|'[^']*'", '""', value).lower()
    if "/*" in bare or "*/" in bare or "//" in bare:
        return False
    for m in re.finditer(r"([a-z_-][a-z0-9_-]*)?\s*\(", bare):
        # A bare bracket (grouping inside calc) loads nothing; a named one must be on the list.
        if m.group(1) and m.group(1) not in VALUE_FUNCTIONS:
            return False
    depth = 0
    for ch in bare:
        depth += (ch == "(") - (ch == ")")
        if depth < 0:
            return False
    if depth:
        return False
    return all(m.group(1).startswith("--kh-") for m in re.finditer(r"var\(\s*([^,)\s]*)", value))


def logo_kind(data):
    """Return the kind of an image read from its bytes, or None. The file name is never consulted.

    PNG, JPEG, GIF, WebP, AVIF and ICO are known by their signatures. SVG is UTF-8 whose first 500 characters
    contain an svg tag. A run of zero bytes is not an icon: an ICO needs a count from 1 to 64 and at least the
    header plus one directory entry (22 bytes)."""
    if not isinstance(data, (bytes, bytearray)) or not data:
        return None
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    # ISO BMFF: 4 size bytes, then ftyp, then a brand. avif and avis are the still and sequence brands.
    if len(data) >= 12 and data[4:8] == b"ftyp" and (b"avif" in data[8:32] or b"avis" in data[8:32]):
        return "avif"
    if len(data) >= 22 and data[:4] == b"\x00\x00\x01\x00":
        count = data[4] + (data[5] << 8)
        if 1 <= count <= 64:
            return "ico"
    try:
        text = bytes(data[:800]).decode("utf-8-sig")
    except UnicodeDecodeError:
        return None
    if "<svg" in text[:500].lower():
        return "svg"
    return None


def _selector_key(sel):
    return re.sub(r"\s+", "", sel).replace("'", '"')


_SELECTORS = {_selector_key(k): v for k, v in BLOCK_OF.items()}
_ITEM = re.compile(r"/\*(.*?)\*/|(--[A-Za-z0-9_-]*)\s*:\s*([^;{}]*?)\s*;|(\S)", re.S)


def parse_theme_css(text):
    """Return (blocks, docs, errors) for a theme.css.

    blocks is {"all": {token: value}, "light": {...}, "dark": {...}}; docs maps each token to (group, description)
    from the comments beside it; errors lists every line that was left out and why. Nothing but token declarations
    in the three known blocks is accepted."""
    blocks = {"all": {}, "light": {}, "dark": {}}
    docs, errors = {}, []
    if len(text) > MAX_THEME_CSS:
        return blocks, docs, ["theme.css is larger than %d KB." % (MAX_THEME_CSS // 1024)]
    pos, group = 0, ""
    while True:
        m = re.compile(r"\s*(/\*.*?\*/)?", re.S).match(text, pos)
        pos = m.end()
        if m.group(1):
            continue
        if pos >= len(text):
            break
        brace = text.find("{", pos)
        if brace < 0:
            errors.append("Text outside any block: %s" % text[pos:pos + 40].strip())
            break
        sel = text[pos:brace].strip()
        end = text.find("}", brace)
        if end < 0:
            errors.append("The block %s is not closed with }." % sel)
            break
        block = _SELECTORS.get(_selector_key(sel))
        pos = end + 1
        if block is None:
            errors.append("Unknown block %s: use :root, :root[data-theme=\"light\"] or :root[data-theme=\"dark\"]." % sel[:60])
            continue
        last, last_line = None, -1
        body = text[brace + 1:end]
        base_line = text.count("\n", 0, brace + 1)
        for it in _ITEM.finditer(body):
            line = base_line + body.count("\n", 0, it.start())
            if it.group(1) is not None:
                note = " ".join(it.group(1).split())
                g = re.match(r"^==\s*(.*?)\s*==$", note)
                if g:
                    group = g.group(1)
                elif last and line == last_line:
                    docs[last] = (group, note)
                continue
            if it.group(4) is not None:
                errors.append("Line %d: only declarations like --kh-name: value; may appear here." % (line + 1))
                break
            name, value = it.group(2), it.group(3).strip()
            if not TOKEN_NAME.match(name):
                errors.append("Line %d: %s is not a token name; names look like --kh-button-primary-bg." % (line + 1, name))
                continue
            if not value_ok(value, name):
                errors.append("Line %d: the value of %s is not allowed (no url(), quotes in pairs, var() only of --kh- tokens)." % (line + 1, name))
                continue
            blocks[block][name] = value
            docs.setdefault(name, (group, ""))
            last, last_line = name, base_line + body.count("\n", 0, it.end())
    return blocks, docs, errors


def parse_theme_md(text):
    """Return the facts of a theme.md: title (its first heading), and the lines '- Key: value' as lowercase keys."""
    meta = {"title": "", "author": "", "description": "", "version": "", "extends": ""}
    for line in (text or "").splitlines():
        h = re.match(r"^#\s+(.+?)\s*$", line)
        if h and not meta["title"]:
            meta["title"] = h.group(1)
            continue
        m = re.match(r"^-\s+([A-Za-z ]{1,20}):\s*(.*?)\s*$", line)
        if m and m.group(1).strip().lower() in meta:
            meta[m.group(1).strip().lower()] = m.group(2)[:300]
    meta["extends"] = meta["extends"].strip().lower()
    return meta


def _read(path, limit):
    try:
        with open(path, "rb") as f:
            data = f.read(limit + 1)
    except OSError:
        return None
    if len(data) > limit:
        return None
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


def _plain_dir(path):
    """True when path is a folder reached without a link, so a theme folder cannot point anywhere else."""
    p = os.path.abspath(path)
    return os.path.isdir(p) and os.path.normcase(os.path.realpath(p)) == os.path.normcase(p)


# ---------------------------------------------------------------- finding and merging themes
def user_themes_dir(home):
    return os.path.join(home, ".builder", "themes")


def brand_dir(home):
    return os.path.join(home, ".builder", "brand")


def _plain_file(path):
    """True when path is a file reached without a link, so a logo cannot point outside its folder."""
    if not os.path.isfile(path):
        return False
    return os.path.normcase(os.path.realpath(path)) == os.path.normcase(os.path.abspath(path))


def find_logo(folder):
    """Return the first logo in folder, in LOGO_FILES order, or None. A link is not used."""
    if not folder:
        return None
    for fname in LOGO_FILES:
        path = os.path.join(folder, fname)
        if _plain_file(path):
            return path
    return None


def list_themes(home, legacy=None):
    """Return {name: {"name", "source", "dir", "meta"}} for every theme: the kit's, the user's, then any theme
    written as a section of hub-settings.md (legacy, a dict of tokens). A user theme with a kit theme's name wins."""
    out = {}
    for source, root in (("kit", str(KIT_THEMES)), ("user", user_themes_dir(home))):
        try:
            names = sorted(os.listdir(root))
        except OSError:
            continue
        for name in names:
            folder = os.path.join(root, name)
            if not THEME_NAME.match(name) or not _plain_dir(folder) or not os.path.isfile(os.path.join(folder, "theme.css")):
                continue
            meta = parse_theme_md(_read(os.path.join(folder, "theme.md"), 16 * 1024) or "")
            out[name] = {"name": name, "source": source, "dir": folder, "meta": meta}
    for name, tokens in (legacy or {}).items():
        if name not in out and THEME_NAME.match(name) and name != LEGACY_DEFAULT:
            out[name] = {"name": name, "source": "settings", "dir": None, "tokens": tokens,
                         "meta": {"title": name, "author": "", "description": "", "version": "", "extends": DEFAULT_THEME}}
    if DEFAULT_THEME in out:
        out = dict([(DEFAULT_THEME, out[DEFAULT_THEME])] + [(k, v) for k, v in out.items() if k != DEFAULT_THEME])
    return out


def theme_name(value, themes):
    """Return the theme a setting names, the default when it names none that exists."""
    v = (value or "").strip().lower()
    if v == LEGACY_DEFAULT:
        v = DEFAULT_THEME
    return v if v in themes else DEFAULT_THEME


_DEFAULT_CACHE = {}


def kit_default():
    """Return (blocks, docs) of the kit's default theme: the full list of tokens and their meaning.

    The result is shared between calls while the file is unchanged, so callers copy before they change it."""
    path = str(KIT_THEMES / DEFAULT_THEME / "theme.css")
    try:
        st = os.stat(path)
        key = (st.st_mtime_ns, st.st_size)
    except OSError:
        key = None
    if key is not None and _DEFAULT_CACHE.get("key") == key:
        blocks, docs = _DEFAULT_CACHE["value"]
        return {b: dict(v) for b, v in blocks.items()}, docs
    text = _read(path, MAX_THEME_CSS)
    if text is None:
        raise ThemeError("The kit's default theme is missing: %s" % path)
    blocks, docs, errors = parse_theme_css(text)
    if errors:
        raise ThemeError("The kit's default theme has errors: %s" % "; ".join(errors[:3]))
    _DEFAULT_CACHE.update(key=key, value=(blocks, docs))
    return {b: dict(v) for b, v in blocks.items()}, docs


def legacy_blocks(tokens):
    """Return theme blocks for a theme written as hub-settings.md lines ('light bg: #ffffff')."""
    blocks = {"all": {}, "light": {}, "dark": {}}
    for key, value in (tokens or {}).items():
        parts = key.split(" ", 1)
        mode, word = (parts[0], parts[1]) if len(parts) == 2 and parts[0] in MODES else ("all", key)
        name = LEGACY_TOKENS.get(word)
        if name and value_ok(value, name):
            blocks[mode][name] = value
    return blocks


def theme_blocks(info):
    """Return (blocks, errors) of one theme's own file, without what it inherits."""
    if info.get("dir") is None:
        return legacy_blocks(info.get("tokens")), []
    text = _read(os.path.join(info["dir"], "theme.css"), MAX_THEME_CSS)
    if text is None:
        return {"all": {}, "light": {}, "dark": {}}, ["theme.css cannot be read, or is larger than %d KB." % (MAX_THEME_CSS // 1024)]
    blocks, _docs, errors = parse_theme_css(text)
    return blocks, errors


def chain(name, themes):
    """Return the themes from the kit default to `name`, each extending the one before it.

    A user theme that shares its name with a kit theme extends that kit theme when it names itself as its base."""
    kit_root = {"name": DEFAULT_THEME, "source": "kit", "dir": str(KIT_THEMES / DEFAULT_THEME), "meta": {}}
    out, seen, cur = [], set(), themes.get(name)
    while cur is not None:
        if cur["source"] == "kit" and cur["name"] == DEFAULT_THEME:
            break
        key = (cur["source"], cur["name"])
        if key in seen:
            raise ThemeError("The theme %s extends itself through %s." % (name, cur["name"]))
        seen.add(key)
        out.append(cur)
        parent = cur["meta"].get("extends") or DEFAULT_THEME
        if parent == cur["name"] and cur["source"] == "user":
            parent_info = _kit_theme(parent)
        else:
            parent_info = themes.get(parent)
            if parent_info is None:
                raise ThemeError("The theme %s extends %s, which is not installed." % (cur["name"], parent))
        cur = parent_info
    return [kit_root] + list(reversed(out))


def _kit_theme(name):
    folder = KIT_THEMES / name
    if not (folder / "theme.css").is_file():
        return None
    return {"name": name, "source": "kit", "dir": str(folder), "meta": parse_theme_md(_read(str(folder / "theme.md"), 16 * 1024) or "")}


def merge(base, blocks):
    """Return base ({token: {"all": v} or {"light": v, "dark": v}}) with a theme's own blocks laid over it."""
    out = {k: dict(v) for k, v in base.items()}
    for name, value in blocks["all"].items():
        out[name] = {"all": value}
    for mode in MODES:
        for name, value in blocks[mode].items():
            cur = out.get(name) or {}
            if "all" in cur:
                cur = {"light": cur["all"], "dark": cur["all"]}
            cur[mode] = value
            out[name] = cur
    return out


def tokens_of(blocks):
    return merge({}, blocks)


def load(name, home, legacy=None):
    """Return {"name", "tokens", "chain", "logo", "errors"} for the theme a setting names (the default when unknown).

    tokens is the merged map from the kit default up to the theme; logo is the path of the nearest logo in the
    chain, or None."""
    themes = list_themes(home, legacy)
    name = theme_name(name, themes)
    errors = []
    try:
        links = chain(name, themes)
    except ThemeError as exc:
        errors.append(str(exc))
        name, links = DEFAULT_THEME, chain(DEFAULT_THEME, themes)
    default_blocks, _docs = kit_default()
    known = set(tokens_of(default_blocks))
    merged = tokens_of(default_blocks)
    for info in links[1:]:
        blocks, errs = theme_blocks(info)
        errors.extend("%s: %s" % (info["name"], e) for e in errs)
        for b in blocks.values():
            for k in [k for k in b if k not in known]:
                del b[k]
        merged = merge(merged, blocks)
    logo = None
    for info in reversed(links):
        logo = find_logo(info.get("dir"))
        if logo:
            break
    return {"name": name, "tokens": merged, "chain": [i["name"] for i in links], "logo": logo, "errors": errors}


# ---------------------------------------------------------------- CSS
def _decls(items):
    return ";".join("%s:%s" % (k, v) for k, v in items)


def css(tokens, overlay=False):
    """Return the CSS that sets tokens on the page.

    A full sheet puts values for both modes in :root and dark values under the two dark selectors. An overlay is
    laid over another sheet, so a value for both modes is repeated under the dark selectors too, where it must beat
    the dark value of the sheet below."""
    both = [(k, v["all"]) for k, v in tokens.items() if "all" in v]
    light = [(k, v["light"]) for k, v in tokens.items() if "light" in v]
    dark = [(k, v["dark"]) for k, v in tokens.items() if "dark" in v]
    out = []
    if both or light:
        out.append(":root{%s}" % _decls(both + light))
    dark_all = dark + (both if overlay else [])
    if dark_all:
        out.extend(sel % _decls(dark_all) for sel in DARK_SELECTORS)
    return "".join(out)


def diff(tokens, base):
    """Return the tokens whose values differ from base."""
    return {k: v for k, v in tokens.items() if base.get(k) != v}


def default_css():
    blocks, _docs = kit_default()
    return css(tokens_of(blocks))


def overrides_tokens(theme_tokens, overrides):
    """Return token entries for the settings' own token overrides ({"all"|"light"|"dark": {token: value}}), merged
    with the theme so a value for one mode keeps the theme's value for the other."""
    blocks = {"all": {}, "light": {}, "dark": {}}
    for mode in blocks:
        for k, v in ((overrides or {}).get(mode) or {}).items():
            if k in theme_tokens and value_ok(v, k):
                blocks[mode][k] = v
    return diff(merge(theme_tokens, blocks), theme_tokens)


def look_tokens(appearance):
    """Return the token entries of the Appearance settings that change tokens: the accent and the text size."""
    out = {}
    accent = (appearance or {}).get("Accent") or "theme"
    if re.match(r"^#[0-9a-fA-F]{6}$", accent):
        out["--kh-accent"] = {"all": accent}
        out["--kh-focus-color"] = {"all": accent}
    size = str((appearance or {}).get("Font size") or "")
    if re.match(r"^\d{2}$", size):
        out["--kh-size-base"] = {"all": size + "px"}
    return out


# ---------------------------------------------------------------- checks
def _hex(c):
    return "#%02x%02x%02x" % tuple(int(round(max(0.0, min(1.0, x)) * 255)) for x in c[:3])


def parse_color(value):
    """Return (r, g, b, a) with channels 0 to 1 for a hex, rgb(), rgba(), hsl() or hsla() colour, or None."""
    v = value.strip().lower()
    if v == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(ch * 2 for ch in h)
        if len(h) not in (6, 8):
            return None
        parts = [int(h[i:i + 2], 16) / 255 for i in range(0, len(h), 2)]
        return tuple(parts) if len(parts) == 4 else tuple(parts) + (1.0,)
    m = re.fullmatch(r"(rgba?|hsla?)\(\s*([^)]*)\)", v)
    if not m:
        return None
    nums = [p for p in re.split(r"[\s,/]+", m.group(2)) if p]
    if len(nums) not in (3, 4):
        return None

    def num(p, scale):
        try:
            return float(p[:-1]) / 100 if p.endswith("%") else float(p.rstrip("deg")) / scale
        except ValueError:
            return None
    alpha = num(nums[3], 1) if len(nums) == 4 else 1.0
    if m.group(1).startswith("rgb"):
        rgb = [num(p, 255) for p in nums[:3]]
        if None in rgb or alpha is None:
            return None
        return tuple(rgb) + (alpha,)
    h, s, l = num(nums[0], 360), num(nums[1], 100), num(nums[2], 100)
    if None in (h, s, l) or alpha is None:
        return None

    def f(n):
        k = (n + h * 12) % 12
        return l - s * min(l, 1 - l) * max(-1, min(k - 3, 9 - k, 1))
    return (f(0), f(8), f(4), alpha)


def resolve(tokens, mode):
    """Return {token: value} for one mode with every value that is only var(--x) replaced by what --x holds.

    Raises ThemeError for a reference to a token that is not defined, or a loop."""
    raw = {k: (v["all"] if "all" in v else v.get(mode, "")) for k, v in tokens.items()}
    out = {}

    def get(name, trail):
        if name in out:
            return out[name]
        if name not in raw:
            raise ThemeError("%s is used but never defined." % name)
        if name in trail:
            raise ThemeError("%s refers to itself through %s." % (name, " > ".join(trail)))
        value = raw[name]
        for ref in re.findall(r"var\(\s*(--[a-z0-9-]+)", value):
            get(ref, trail + [name])
        m = re.fullmatch(r"var\(\s*(--[a-z0-9-]+)\s*\)", value.strip())
        out[name] = get(m.group(1), trail + [name]) if m else value
        return out[name]
    for name in raw:
        get(name, [])
    return out


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _over(fg, bg):
    a = fg[3]
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def luminance(c):
    r, g, b = (_lin(x) for x in c[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """Return the WCAG contrast ratio of two opaque colours."""
    x, y = sorted((luminance(a), luminance(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


# Machado, Oliveira and Fernandes (2009) colour vision deficiency transforms at full severity, on linear RGB.
_CVD = {"protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
        "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881))}


def _oklab(r, g, b):
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def delta_e(a, b, kind=None):
    """Return the OKLab distance times 100 of two colours, as seen with normal vision or with kind simulated."""
    def lab(c):
        rgb = [_lin(x) for x in c[:3]]
        if kind:
            rgb = [max(0.0, min(1.0, sum(row[i] * rgb[i] for i in range(3)))) for row in _CVD[kind]]
        return _oklab(*rgb)
    return 100 * math.dist(lab(a), lab(b))


# (foreground, background, least ratio, surface under a transparent background). Text needs 4.5 to 1 (WCAG AA); the
# edge of a control and the focus ring need 3 to 1 (WCAG non-text contrast).
CONTRAST_PAIRS = [(fg, bg, 4.5, None) for fg in ("--kh-text-primary", "--kh-text-secondary", "--kh-text-muted")
                  for bg in ("--kh-surface-page", "--kh-surface-panel", "--kh-surface-raised", "--kh-surface-overlay")]
CONTRAST_PAIRS += [("--kh-text-primary", "--kh-surface-sunken", 4.5, None), ("--kh-text-link", "--kh-surface-page", 4.5, None),
                   ("--kh-text-link", "--kh-surface-panel", 4.5, None), ("--kh-accent-text", "--kh-accent", 4.5, None)]
CONTRAST_PAIRS += [("--kh-state-%s" % s, bg, 4.5, None) for s in ("needs-you", "good", "warning", "bad")
                   for bg in ("--kh-surface-page", "--kh-surface-panel", "--kh-state-%s-surface" % s)]
CONTRAST_PAIRS += [("--kh-%s-text" % c, "--kh-%s-bg" % c, 4.5, "--kh-surface-page") for c in (
    "button-primary", "button-secondary", "button-danger", "button-ghost", "segmented", "chip", "badge", "counter", "input",
    "select", "search", "note", "tooltip", "header", "code", "dialog", "toast", "menu", "kbd")]
CONTRAST_PAIRS += [("--kh-%s-text-selected" % c, "--kh-%s-bg-selected" % c, 4.5, "--kh-surface-page") for c in (
    "button-secondary", "segmented", "chip", "settings-category")]
CONTRAST_PAIRS += [("--kh-input-placeholder", "--kh-input-bg", 4.5, None), ("--kh-search-placeholder", "--kh-search-bg", 4.5, None),
                   ("--kh-tab-text", "--kh-body-bg", 4.5, None), ("--kh-tab-text-selected", "--kh-body-bg", 4.5, None),
                   ("--kh-table-header-text", "--kh-body-bg", 4.5, None), ("--kh-meta-text", "--kh-body-bg", 4.5, None),
                   ("--kh-link-text", "--kh-body-bg", 4.5, None), ("--kh-totals-label", "--kh-totals-bg", 4.5, None),
                   ("--kh-diagram-node-strong-text", "--kh-diagram-node-strong-bg", 4.5, None)]
CONTRAST_PAIRS += [(fg, bg, 3.0, None) for fg in ("--kh-border-control", "--kh-focus-color")
                   for bg in ("--kh-surface-page", "--kh-surface-raised")]
# Quiet text the hub shows on its surfaces: help lines, dates and counts, labels, empty states, notes, chart legends.
CONTRAST_PAIRS += [(fg, bg, 4.5, None) for fg in ("--kh-help-text", "--kh-meta-text", "--kh-label-text", "--kh-empty-text",
                                                   "--kh-note-text", "--kh-legend-text", "--kh-code-text")
                   for bg in ("--kh-surface-page", "--kh-surface-panel", "--kh-surface-raised", "--kh-surface-overlay")]
CONTRAST_PAIRS += [("--kh-notify-text", "--kh-notify-bg", 4.5, None), ("--kh-mark-new-text", "--kh-mark-new-bg", 4.5, None),
                   ("--kh-mark-compacted-text", "--kh-mark-compacted-bg", 4.5, None), ("--kh-mark-kit-text", "--kh-mark-kit-bg", 4.5, None),
                   ("--kh-mark-edited-text", "--kh-mark-edited-bg", 4.5, None), ("--kh-mark-yours-text", "--kh-mark-yours-bg", 4.5, None), ("--kh-plink-text", "--kh-plink-bg", 4.5, "--kh-surface-panel"),
                   ("--kh-back-text", "--kh-surface-page", 4.5, None), ("--kh-krow-change-text", "--kh-krow-bg", 4.5, None),
                   ("--kh-subtab-text-selected", "--kh-surface-panel", 4.5, None), ("--kh-subtab-text", "--kh-surface-panel", 4.5, None)]
SERIES = ["--kh-chart-series-%d" % n for n in range(1, 9)]
# Text meant to be read is at least TEXT_FLOOR_PX; only repeated micro labels such as badge counts may go down to
# MICRO_FLOOR_PX. The check measures at both ends of the text size a user can pick in Appearance.
TEXT_FLOOR_PX, MICRO_FLOOR_PX = 14.0, 12.0
BASE_SIZES = (13.0, 18.0)
MICRO_SIZES = frozenset(("--kh-type-micro-size", "--kh-counter-size", "--kh-notify-size"))
# Tokens named "-size" that size a box, an icon or a mark rather than text.
NOT_TEXT_SIZES = frozenset(("--kh-checkbox-box-size", "--kh-radio-box-size", "--kh-icon-size", "--kh-icon-button-size",
                            "--kh-legend-mark-size", "--kh-logo-size", "--kh-status-dot-size", "--kh-size-base"))
_LEN_TOKEN = re.compile(r"\s*(?:(-?\d+(?:\.\d+)?)(px|rem|em)?|(var|calc|min|max|clamp)\(|(--[a-z0-9-]+)|([()*/+,-]))")


def length_px(value, values, base_px=None):
    """Return a CSS length in pixels: px, rem or em (16 px), calc(), min(), max(), clamp() and var() of other tokens.

    values maps token names to their values; base_px, when given, stands for --kh-size-base. Raises ValueError for
    anything else, such as a percentage or a keyword."""
    toks, pos, text = [], 0, str(value).strip()
    while pos < len(text):
        m = _LEN_TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise ValueError("cannot measure %r" % value)
        toks.append(m.groups())
        pos = m.end()
    at = [0]

    def peek():
        return toks[at[0]] if at[0] < len(toks) else (None,) * 5

    def take(sym=None):
        t = peek()
        if sym is not None and t[4] != sym:
            raise ValueError("cannot measure %r" % value)
        at[0] += 1
        return t

    def var(name, depth):
        if name == "--kh-size-base" and base_px is not None:
            return base_px, True
        if depth > 20 or name not in values:
            raise ValueError("cannot measure %s" % name)
        n = length_px(values[name], values, base_px) if not isinstance(values[name], tuple) else values[name]
        return n, True

    def factor(depth=0):
        num, unit, fn, name, sym = take()
        if num is not None:
            return float(num) * (16.0 if unit in ("rem", "em") else 1.0), unit is not None
        if sym == "-":
            v, is_len = factor(depth)
            return -v, is_len
        if sym == "(":
            v = expr(depth)
            take(")")
            return v
        if fn == "var":
            ref = take()[3]
            if not ref:
                raise ValueError("cannot measure %r" % value)
            if peek()[4] == ",":
                take(",")
                expr(depth)
            take(")")
            return var(ref, depth + 1)
        if fn in ("calc", "min", "max", "clamp"):
            args = [expr(depth)]
            while peek()[4] == ",":
                take(",")
                args.append(expr(depth))
            take(")")
            nums = [a[0] for a in args]
            if fn == "calc":
                return args[0]
            if fn == "clamp":
                return max(nums[0], min(nums[1], nums[2])), True
            return (min if fn == "min" else max)(nums), True
        raise ValueError("cannot measure %r" % value)

    def term(depth=0):
        v, is_len = factor(depth)
        while peek()[4] in ("*", "/"):
            op = take()[4]
            w, w_len = factor(depth)
            v, is_len = (v * w if op == "*" else v / w), is_len or w_len
        return v, is_len

    def expr(depth=0):
        v, is_len = term(depth)
        while peek()[4] in ("+", "-"):
            op = take()[4]
            w, w_len = term(depth)
            v, is_len = (v + w if op == "+" else v - w), is_len or w_len
        return v, is_len
    result, _is_len = expr()
    if at[0] != len(toks):
        raise ValueError("cannot measure %r" % value)
    return result


def size_findings(values):
    """Return [message] for each text size token below its floor at the smallest or largest text size a user picks."""
    out = []
    for name in sorted(values):
        if not name.endswith("-size") or name in NOT_TEXT_SIZES or re.fullmatch(r"--kh-size-\d+", name):
            continue
        floor = MICRO_FLOOR_PX if name in MICRO_SIZES else TEXT_FLOOR_PX
        for base in BASE_SIZES:
            try:
                px = length_px(values[name], values, base)
            except (ValueError, ZeroDivisionError):
                out.append("%s: cannot measure %s; use px, rem, calc(), min(), max() or clamp()." % (name, values[name]))
                break
            if px + 0.01 < floor:
                out.append("%s is %.1f px when the text size is %d px; text meant to be read needs at least %d px%s." % (
                    name, px, base, floor, "" if floor == TEXT_FLOOR_PX else " (a micro label at least %d px)" % floor))
                break
    return out
ASSISTANTS = ["--kh-chart-assistant-claude", "--kh-chart-assistant-codex", "--kh-chart-assistant-antigravity", "--kh-chart-assistant-grok"]
# The instruction groups, by who loads a text, in the order the token bar of Settings > Instructions lays them out.
INSTRUCTION_GROUPS = ["--kh-chart-instr-" + k for k in ("global", "orchestrator", "helper", "reviewer", "on-request")]
# OKLab distances times 100 between neighbouring chart colours: below NORMAL_FLOOR people with full colour vision
# confuse them; below CVD_FLOOR people with red or green colour blindness do; CVD_TARGET is comfortable.
NORMAL_FLOOR, CVD_FLOOR, CVD_TARGET = 15.0, 6.0, 8.0


def check(name, home, legacy=None):
    """Return (ok, [(level, message)]) for a theme: known token names only, every token defined and resolved, light
    and dark both present, text contrast at least WCAG AA against its surface, chart colours told apart, logo safe."""
    report = []

    def err(msg):
        report.append(("error", msg))

    def warn(msg):
        report.append(("warning", msg))
    themes = list_themes(home, legacy)
    if name not in themes:
        return False, [("error", "No theme named %s. Themes: %s." % (name, ", ".join(themes) or "none"))]
    info = themes[name]
    default_blocks, _docs = kit_default()
    default_tokens = tokens_of(default_blocks)
    mode_tokens = {k for k, v in default_tokens.items() if "all" not in v}
    if info.get("dir"):
        if not os.path.isfile(os.path.join(info["dir"], "theme.md")):
            err("theme.md is missing: it names the theme, its author, description, version and the theme it extends.")
        elif not info["meta"]["extends"] and not (info["source"] == "kit" and name == DEFAULT_THEME):
            err("theme.md has no '- Extends:' line naming the theme this one builds on.")
    try:
        links = chain(name, themes)
    except ThemeError as exc:
        return False, [("error", str(exc))]
    own, errors = theme_blocks(info) if not (info["source"] == "kit" and name == DEFAULT_THEME) else (default_blocks, [])
    for e in errors:
        err(e)
    for block in own.values():
        for k in block:
            if k not in default_tokens:
                err("%s is not a token of the kit; THEMING.md lists every token." % k)
    for k in sorted(set(own["light"]) ^ set(own["dark"])):
        if k in default_tokens:
            err("%s has a %s value but no %s value." % (k, "light" if k in own["light"] else "dark", "dark" if k in own["light"] else "light"))
    merged = tokens_of(default_blocks)
    for link in links[1:]:
        blocks, _e = theme_blocks(link)
        for b in blocks.values():
            for k in [k for k in b if k not in default_tokens]:
                del b[k]
        merged = merge(merged, blocks)
    for k in sorted(mode_tokens):
        v = merged.get(k, {})
        if "all" not in v and not ("light" in v and "dark" in v):
            err("%s needs both a light and a dark value." % k)
    resolved = {}
    for mode in MODES:
        try:
            resolved[mode] = resolve(merged, mode)
        except ThemeError as exc:
            err(str(exc))
    if len(resolved) < 2:
        return False, report
    raw = {k: (v["all"] if "all" in v else v.get("light", "")) for k, v in merged.items()}
    for msg in size_findings(raw):
        err(msg)
    for mode in MODES:
        r = resolved[mode]

        def colour(token, under=None):
            c = parse_color(r.get(token, ""))
            if c is None:
                return None
            if c[3] < 1:
                below = colour(under) if under else None
                if below is None:
                    below = parse_color(r.get("--kh-surface-page", "")) or (1.0, 1.0, 1.0, 1.0)
                c = _over(c, below)
            return c
        for fg, bg, least, under in CONTRAST_PAIRS:
            b, f = colour(bg, under), parse_color(r.get(fg, ""))
            if b is None or f is None:
                err("%s mode: cannot measure %s on %s; use hex, rgb() or hsl() colours." % (mode, fg, bg))
                continue
            f = _over(f, b)
            ratio = contrast(f, b)
            if ratio < least:
                err("%s mode: %s on %s has contrast %.2f to 1; it needs at least %.1f to 1 (%s on %s)." % (
                    mode, fg, bg, ratio, least, _hex(f), _hex(b)))
        for names in (SERIES, ASSISTANTS, INSTRUCTION_GROUPS):
            cols = [colour(n) for n in names]
            if None in cols:
                err("%s mode: cannot measure the chart colours %s; use hex, rgb() or hsl() colours." % (mode, ", ".join(names)))
                continue
            for i in range(len(cols) - 1):
                a, b = cols[i], cols[i + 1]
                normal = delta_e(a, b)
                cvd = min(delta_e(a, b, "protan"), delta_e(a, b, "deutan"))
                pair = "%s and %s" % (names[i], names[i + 1])
                if normal < NORMAL_FLOOR:
                    err("%s mode: %s look too alike (difference %.1f, needs %.0f)." % (mode, pair, normal, NORMAL_FLOOR))
                elif cvd < CVD_FLOOR:
                    err("%s mode: %s look alike to people with red or green colour blindness (difference %.1f, needs %.0f)." % (
                        mode, pair, cvd, CVD_FLOOR))
                elif cvd < CVD_TARGET:
                    warn("%s mode: %s are close for people with red or green colour blindness (difference %.1f); %.0f is comfortable." % (
                        mode, pair, cvd, CVD_TARGET))
    if info.get("dir"):
        for fname in LOGO_FILES:
            path = os.path.join(info["dir"], fname)
            if os.path.lexists(path) and not _plain_file(path):
                err("%s is a link, so it is not used." % fname)
                continue
            if _plain_file(path):
                try:
                    _markup, removed = logo_markup(path)
                    for what in removed:
                        warn("%s: %s was removed when the logo was cleaned." % (fname, what))
                except ThemeError as exc:
                    err("%s: %s" % (fname, exc))
    if not [x for x in report if x[0] == "error"]:
        report.append(("ok", "The theme %s passes every check." % name))
    return not [x for x in report if x[0] == "error"], report


# ---------------------------------------------------------------- a new theme
def new_theme(name, source, home, legacy=None):
    """Create ~/.builder/themes/<name>, extending `source`, and return its folder.

    Its theme.css starts with the main colour and type tokens at source's current values, ready to change."""
    if not THEME_NAME.match(name or ""):
        raise ThemeError("A theme name uses small letters, digits and hyphens, at most 40, such as my-brand.")
    themes = list_themes(home, legacy)
    if source not in themes:
        raise ThemeError("No theme named %s to start from. Themes: %s." % (source, ", ".join(themes)))
    folder = os.path.join(user_themes_dir(home), name)
    if os.path.lexists(folder):
        raise ThemeError("%s already exists; choose another name or edit that theme." % folder)
    loaded = load(source, home, legacy)
    if loaded["name"] != source:
        raise ThemeError("The theme %s cannot be loaded: %s" % (source, "; ".join(loaded["errors"])))
    lines_all, lines_light, lines_dark = [], [], []
    for k in STARTER_TOKENS:
        v = loaded["tokens"].get(k, {})
        if "all" in v:
            lines_all.append("  %s: %s;" % (k, v["all"]))
        else:
            lines_light.append("  %s: %s;" % (k, v.get("light", "")))
            lines_dark.append("  %s: %s;" % (k, v.get("dark", "")))
    text = ("/* %s: a theme for the kit hub. It extends %s and sets only what it changes.\n"
            "   THEMING.md lists every token; run `trail.py theme check %s` after each change. */\n\n"
            ":root {\n%s\n}\n\n:root[data-theme=\"light\"] {\n%s\n}\n\n:root[data-theme=\"dark\"] {\n%s\n}\n") % (
        name, source, name, "\n".join(lines_all), "\n".join(lines_light), "\n".join(lines_dark))
    md = ("# %s\n\n- Author: \n- Description: A theme that starts from %s.\n- Version: 1\n- Extends: %s\n") % (name, source, source)
    os.makedirs(folder)
    with open(os.path.join(folder, "theme.css"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    with open(os.path.join(folder, "theme.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    return folder


def kit_theme_names():
    """Return the names of the themes that ship with the kit."""
    try:
        names = os.listdir(str(KIT_THEMES))
    except OSError:
        return [DEFAULT_THEME]
    return [n for n in names if THEME_NAME.match(n) and (KIT_THEMES / n / "theme.css").is_file()]


def user_theme_dir(home, name):
    """Return the folder ~/.builder/themes/<name>, or raise ThemeError.

    The name must match THEME_NAME, and the folder must be that one name under the themes root, so a name
    cannot climb out with .. or a separator. An existing folder that is a link is refused, because writing
    through it would leave the themes folder."""
    if not THEME_NAME.match(name or ""):
        raise ThemeError("A theme name uses small letters, digits and hyphens, at most 40, such as my-brand.")
    root = os.path.abspath(user_themes_dir(home))
    folder = os.path.abspath(os.path.join(root, name))
    if os.path.dirname(folder) != root:
        raise ThemeError("The theme folder must stay inside the themes folder.")
    if os.path.lexists(folder) and os.path.normcase(os.path.realpath(folder)) != os.path.normcase(folder):
        raise ThemeError("The theme folder is a link, so it was left unchanged.")
    return folder


def _write_theme_file(path, text):
    if not text.endswith("\n"):
        text += "\n"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _default_css_text():
    text = _read(str(KIT_THEMES / DEFAULT_THEME / "theme.css"), MAX_THEME_CSS)
    if text is None:
        raise ThemeError("The kit's default theme is missing.")
    return text


def freeze_theme(name, home):
    """Create ~/.builder/themes/<name> as a full copy of the kit default's tokens, and return its folder.

    Later changes to the kit's default do not change this copy. theme.md says it extends default, so a token
    the kit adds later is still inherited. The name must not be a kit theme's name, because a user theme of
    that name would hide the kit theme."""
    if name in kit_theme_names():
        raise ThemeError("A theme with that name already exists.")
    folder = user_theme_dir(home, name)
    if os.path.lexists(folder):
        raise ThemeError("A theme with that name already exists.")
    note = ("/* %s: a full copy of the default theme's tokens, made from Appearance.\n"
            "   Later changes to the default do not change this copy. A token the kit adds later\n"
            "   is still inherited, because this theme extends default. */\n\n") % name
    md = "# %s\n\n- Author: \n- Description: A full copy of the default theme.\n- Version: 1\n- Extends: default\n" % name
    os.makedirs(folder)
    _write_theme_file(os.path.join(folder, "theme.css"), note + _default_css_text())
    _write_theme_file(os.path.join(folder, "theme.md"), md)
    return folder


def reset_theme_css(home, name):
    """Replace a user theme's theme.css with a fresh full copy of the default, and keep theme.md.

    The default theme, and any theme that ships with the kit, is left as it is."""
    if name in kit_theme_names():
        raise ThemeError("The default theme stays.")
    folder = user_theme_dir(home, name)
    if not _plain_dir(folder) or not os.path.isfile(os.path.join(folder, "theme.css")):
        raise ThemeError("No theme named %s." % name)
    note = ("/* %s: a full copy of the default theme's tokens, made from Appearance.\n"
            "   Later changes to the default do not change this copy. A token the kit adds later\n"
            "   is still inherited, because this theme extends default. */\n\n") % name
    _write_theme_file(os.path.join(folder, "theme.css"), note + _default_css_text())
    return folder


def _set_theme_md(path, title=None, extends=None):
    text = _read(path, 16 * 1024) or ""
    if title is not None:
        if re.search(r"(?m)^#\s+", text):
            text = re.sub(r"(?m)^#\s+.*$", "# " + title, text, count=1)
        else:
            text = "# %s\n\n%s" % (title, text)
    if extends is not None:
        if re.search(r"(?m)^-\s+Extends:", text):
            text = re.sub(r"(?m)^-\s+Extends:.*$", "- Extends: " + extends, text, count=1)
        else:
            text = text.rstrip("\n") + "\n- Extends: %s\n" % extends
    _write_theme_file(path, text)


def rename_theme(home, old, new):
    """Rename a user theme folder from old to new, and return the new folder.

    The kit's own themes stay. Another user theme that extends the old name is pointed at the new one."""
    if old in kit_theme_names():
        raise ThemeError("The default theme stays.")
    if new in kit_theme_names():
        raise ThemeError("A theme with that name already exists.")
    src = user_theme_dir(home, old)
    dst = user_theme_dir(home, new)
    if not _plain_dir(src):
        raise ThemeError("No theme named %s." % old)
    if os.path.lexists(dst):
        raise ThemeError("A theme with that name already exists.")
    os.rename(src, dst)
    _set_theme_md(os.path.join(dst, "theme.md"), title=new)
    root = user_themes_dir(home)
    try:
        names = os.listdir(root)
    except OSError:
        names = []
    for name in names:
        if name == new or not THEME_NAME.match(name):
            continue
        path = os.path.join(root, name, "theme.md")
        meta = parse_theme_md(_read(path, 16 * 1024) or "")
        if meta.get("extends") == old:
            _set_theme_md(path, extends=new)
    return dst


def delete_theme(home, name):
    """Delete a user theme folder. The kit's own themes stay. A link is not followed."""
    if name in kit_theme_names():
        raise ThemeError("The default theme stays.")
    folder = user_theme_dir(home, name)
    if not _plain_dir(folder):
        raise ThemeError("No theme named %s." % name)
    shutil.rmtree(folder)


def _block_span(text, selector):
    """Return (start, end) of the body inside the first block whose selector matches, or None.

    Theme files do not nest braces, so the next } closes the block. Comments are skipped, and the
    declaration that is changed stays in its own block."""
    key = _selector_key(selector)
    i, n = 0, len(text)
    while i < n:
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if text[i] != "{":
            i += 1
            continue
        j = i - 1
        while j >= 0 and text[j] in " \t\r\n":
            j -= 1
        k = j
        while k >= 0 and text[k] not in "{};":
            k -= 1
        chunk = re.sub(r"/\*.*?\*/", "", text[k + 1:j + 1], flags=re.S).strip()
        sel = chunk.splitlines()[-1].strip() if chunk else ""
        end = text.find("}", i + 1)
        if end < 0:
            return None
        if _selector_key(sel) == key:
            return i + 1, end
        i = end + 1
    return None


def _find_decl(body, token):
    """Return the match of `token:` in body, skipping comments, or None."""
    pat = re.compile(re.escape(token) + r"\s*:\s*")
    i = 0
    while i < len(body):
        comment = body.find("/*", i)
        m = pat.search(body, i)
        if not m:
            return None
        if comment != -1 and comment < m.start():
            j = body.find("*/", comment + 2)
            i = len(body) if j < 0 else j + 2
            continue
        return m
    return None


def set_declaration(text, mode, token, value):
    """Return text with one declaration set inside the block for mode ("all", "light" or "dark").

    A declaration that is missing is inserted before the block's closing brace. Comments outside that
    declaration stay. Raises ThemeError when the block is missing."""
    sel = next(k for k, v in BLOCK_OF.items() if v == mode)
    span = _block_span(text, sel)
    if not span:
        raise ThemeError("The theme file has no block for %s." % mode)
    start, end = span
    body = text[start:end]
    m = _find_decl(body, token)
    if m:
        semi = body.find(";", m.end())
        if semi < 0:
            raise ThemeError("The declaration of %s is not finished." % token)
        body = body[:m.end()] + value + body[semi:]
    else:
        body = body.rstrip() + "\n  %s: %s;\n" % (token, value)
    return text[:start] + body + text[end:]


def apply_theme_token(text, token, mode, value):
    """Return text with one known token set in the block its scope uses.

    A token the default theme sets once, for both modes, can only be set for both. A token it sets per
    mode can only be set for light or dark. An empty value writes the kit default's value back, so the
    file stays a full copy and the theme check still sees both modes."""
    blocks, _docs = kit_default()
    known = tokens_of(blocks)
    if token not in known:
        raise ThemeError("%s is not a design token of the kit." % token)
    scope = "all" if token in blocks["all"] else "mode"
    mode = (mode or "").lower()
    if scope == "all" and mode != "all":
        raise ThemeError("This part is set once for both modes.")
    if scope == "mode" and mode not in MODES:
        raise ThemeError("Choose light or dark for this part.")
    if value in (None, ""):
        value = blocks["all"][token] if scope == "all" else blocks[mode][token]
    elif not value_ok(str(value), token):
        raise ThemeError("%s is not an allowed value for %s." % (value, token))
    else:
        value = str(value).strip()
    return set_declaration(text, mode, token, value)


def theme_edits(home, name):
    """Return {"all", "light", "dark"} of the values a user theme sets differently from the kit default.

    A fresh full copy equals the default, so every map is empty. A kit theme is not edited in its file
    from here; its changes live in Token overrides."""
    empty = {"all": {}, "light": {}, "dark": {}}
    info = list_themes(home).get(name or "")
    if not info or info.get("source") != "user":
        return empty
    own, _errs = theme_blocks(info)
    base, _docs = kit_default()
    out = {"all": {}, "light": {}, "dark": {}}
    for mode in out:
        for k, v in own.get(mode, {}).items():
            if base.get(mode, {}).get(k) != v:
                out[mode][k] = v
    return out


# ---------------------------------------------------------------- logos
SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
SVG_TAGS = {"svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "title", "desc", "defs",
            "lineargradient", "radialgradient", "stop", "clippath", "mask", "use", "symbol"}
SVG_ATTRS = {"viewbox", "width", "height", "x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "rx", "ry", "d", "points",
             "fill", "fill-rule", "fill-opacity", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-opacity",
             "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset", "opacity", "transform", "id", "offset", "stop-color",
             "stop-opacity", "gradientunits", "gradienttransform", "clip-path", "clip-rule", "mask", "preserveaspectratio",
             "data-kh", "href", "spreadmethod", "fx", "fy", "maskunits", "clippathunits", "patternunits"}
ATTR_VALUE = re.compile(r"^[A-Za-z0-9 #%.,()+\-_]{0,4000}$")


def _local(tag):
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def sanitize_svg(text):
    """Return (clean svg markup, [what was removed]) rebuilt from an allowlist of shapes and attributes.

    Scripts, event attributes, styles, links to anything outside the file, foreign objects and images are dropped.
    Every id is renamed with a kh-logo- prefix, so a logo cannot take the name of an element of the page.
    Raises ThemeError when the text is not an SVG image."""
    if len(text.encode("utf-8")) > MAX_SVG:
        raise ThemeError("the SVG is larger than %d KB." % (MAX_SVG // 1024))
    # Entity expansion needs a document type, so refusing one before parsing closes those attacks with the standard
    # library's parser.
    if re.search(r"<!DOCTYPE|<!ENTITY|<\?xml-stylesheet", text, re.I):
        raise ThemeError("the SVG declares a document type or entities, which a logo never needs.")
    try:
        root = ET.fromstring(text.strip())
    except ET.ParseError as exc:
        raise ThemeError("the SVG is not well formed (%s)." % exc)
    if _local(root.tag) != "svg":
        raise ThemeError("the file is not an SVG image.")
    removed = []
    ids = {}

    def clean(el):
        tag = _local(el.tag)
        attrs = {}
        for k, v in el.attrib.items():
            local = _local(k)
            if k.startswith("{") and not k.startswith("{%s}" % XLINK_NS):
                removed.append("the attribute %s" % local)
                continue
            if local not in SVG_ATTRS:
                removed.append("the attribute %s" % local)
                continue
            v = v.strip()
            if local == "href":
                if not re.match(r"^#[A-Za-z][A-Za-z0-9_-]{0,60}$", v):
                    removed.append("a link to %s" % v[:40])
                    continue
            elif local == "data-kh":
                if v not in ("dot", "mark"):
                    continue
            elif local == "id":
                if not re.match(r"^[A-Za-z][A-Za-z0-9_-]{0,60}$", v):
                    continue
            elif not ATTR_VALUE.match(v) or "url(" in v.lower() and not re.fullmatch(r"url\(#[A-Za-z][A-Za-z0-9_-]{0,60}\)", v):
                removed.append("the value of %s" % local)
                continue
            attrs[local] = v
        if "id" in attrs:
            ids[attrs["id"]] = "kh-logo-" + attrs["id"]
        out = ET.Element(tag, attrs)
        out.text = el.text if tag in ("title", "desc") else None
        for child in el:
            ctag = _local(child.tag)
            if ctag in SVG_TAGS and ctag != "svg":
                out.append(clean(child))
            else:
                removed.append("the element %s" % (ctag or "?"))
        return out
    new = clean(root)
    tag_case = {"lineargradient": "linearGradient", "radialgradient": "radialGradient", "clippath": "clipPath"}
    attr_case = {"viewbox": "viewBox", "gradientunits": "gradientUnits", "gradienttransform": "gradientTransform",
                 "preserveaspectratio": "preserveAspectRatio", "spreadmethod": "spreadMethod", "maskunits": "maskUnits",
                 "clippathunits": "clipPathUnits", "patternunits": "patternUnits"}
    for el in new.iter():
        el.tag = tag_case.get(el.tag, el.tag)
        for k in list(el.attrib):
            v = el.attrib.pop(k)
            if k == "id":
                v = ids.get(v, v)
            elif k == "href" or v.startswith("url(#"):
                ref = v[5:-1] if v.startswith("url(#") else v[1:]
                if ref in ids:
                    v = "url(#%s)" % ids[ref] if v.startswith("url(") else "#" + ids[ref]
                elif k == "href":
                    continue
            el.attrib[attr_case.get(k, k)] = v
    if "viewBox" not in new.attrib:
        w, h = (re.match(r"^\d+(?:\.\d+)?", new.attrib.get(a, "")) for a in ("width", "height"))
        if w and h:
            new.attrib["viewBox"] = "0 0 %s %s" % (w.group(0), h.group(0))
    new.attrib.pop("width", None)
    new.attrib.pop("height", None)
    new.attrib.update({"xmlns": SVG_NS, "aria-hidden": "true", "focusable": "false"})
    markup = ET.tostring(new, encoding="unicode", short_empty_elements=True)
    return markup, sorted(set(removed))


_EXT_KIND = {"png": "png", "jpg": "jpeg", "jpeg": "jpeg", "webp": "webp", "gif": "gif", "avif": "avif", "ico": "ico"}


def logo_markup(path):
    """Return (markup, [what was removed]) for a logo file.

    An SVG is cleaned and inlined. A PNG, JPEG, WebP, GIF, AVIF or ICO is inlined as a data URI when its
    bytes match the extension, so a file named one type and holding another is refused. Raises ThemeError
    for a file that is too large, the wrong kind, or not readable."""
    low = path.lower()
    if low.endswith(".svg"):
        text = _read(path, MAX_SVG)
        if text is None:
            raise ThemeError("the SVG cannot be read, or is larger than %d KB." % (MAX_SVG // 1024))
        return sanitize_svg(text)
    ext = low.rsplit(".", 1)[-1]
    kind = _EXT_KIND.get(ext)
    if not kind:
        raise ThemeError("a logo is an SVG, PNG, JPEG, WebP, GIF, AVIF or ICO image.")
    try:
        with open(path, "rb") as f:
            data = f.read(LOGO_CEILING + 1)
    except OSError:
        raise ThemeError("the logo cannot be read.")
    if len(data) > LOGO_CEILING:
        raise ThemeError("the logo is larger than %d KB." % (LOGO_CEILING // 1024))
    # The extension is a hint for the page. The bytes have to agree, or a renamed file could be inlined as the wrong type.
    if logo_kind(data) != kind:
        raise ThemeError("the file is not a %s image." % kind.upper())
    mime = LOGO_MIME[kind]
    return '<img alt="" src="data:%s;base64,%s">' % (mime, base64.b64encode(data).decode("ascii")), []


def brand_logo(home):
    """Return the path of the user's own logo in ~/.builder/brand/, or None."""
    return find_logo(brand_dir(home))


def _png_chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def _png_indexed(width, height, indices, palette):
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(indices[y * width:(y + 1) * width])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0)
    return b"".join((
        b"\x89PNG\r\n\x1a\n",
        _png_chunk(b"IHDR", ihdr),
        _png_chunk(b"PLTE", palette),
        _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9)),
        _png_chunk(b"IEND", b""),
    ))


def _palette332():
    pal = bytearray(256 * 3)
    for key in range(256):
        pal[key * 3] = ((key >> 5) & 7) * 36
        pal[key * 3 + 1] = ((key >> 2) & 7) * 36
        pal[key * 3 + 2] = (key & 3) * 85
    return bytes(pal)


_PALETTE332 = None


def _fit_side(width, height, side):
    long = max(width, height)
    if long <= side:
        return width, height
    scale = side / float(long)
    return max(1, int(round(width * scale))), max(1, int(round(height * scale)))


def _sample332(width, height, rgba, nw, nh):
    """Return one byte per pixel of rgba, reduced to 256 colours, scaled to nw by nh."""
    out = bytearray(nw * nh)
    for y in range(nh):
        sy = min(height - 1, y * height // nh)
        row = sy * width
        dest = y * nw
        for x in range(nw):
            sx = min(width - 1, x * width // nw)
            i = (row + sx) * 4
            r, g, b = rgba[i], rgba[i + 1], rgba[i + 2]
            out[dest + x] = ((r >> 5) << 5) | ((g >> 5) << 2) | (b >> 6)
    return out


def compact_raster(width, height, rgba):
    """Return PNG bytes of an RGBA image scaled for a header logo.

    The long side starts at LOGO_LONG_SIDE and steps down until the file is about LOGO_AIM bytes. The page
    does the same shrink in the browser before it saves; this is the same limit, so a test can check the
    size without a browser. A flat picture would shrink to almost nothing, so the encoder keeps 256 colours
    and a noisy picture stays a real file."""
    global _PALETTE332
    if width < 1 or height < 1 or len(rgba) < width * height * 4:
        raise ThemeError("the image has no pixels.")
    if _PALETTE332 is None:
        _PALETTE332 = _palette332()
    side = LOGO_LONG_SIDE
    png = b""
    while side >= 64:
        nw, nh = _fit_side(width, height, side)
        png = _png_indexed(nw, nh, _sample332(width, height, rgba, nw, nh), _PALETTE332)
        if len(png) <= LOGO_AIM:
            return png
        side = int(side * 0.7)
    return png



# ---------------------------------------------------------------- the token reference
def token_reference():
    """Return the reference of every token as Markdown: one table per group of the default theme, each row the
    token, its default (light and dark for a colour role) and its meaning. THEMING.md holds this text."""
    blocks, docs = kit_default()
    tokens = tokens_of(blocks)
    groups = []
    for name in tokens:
        group = docs[name][0]
        if not groups or groups[-1][0] != group:
            found = [g for g in groups if g[0] == group]
            if found:
                found[0][1].append(name)
                continue
            groups.append((group, [name]))
        else:
            groups[-1][1].append(name)
    layer = {"Base": 0, "Semantic": 1, "Component": 2}
    groups.sort(key=lambda g: layer.get(g[0].split(":")[0], 3))
    out = []
    for group, names in groups:
        out.append("### %s\n\n| Token | Default | Meaning |\n| --- | --- | --- |" % group)
        for name in names:
            entry = tokens[name]
            value = "`%s`" % entry["all"] if "all" in entry else "light `%s`, dark `%s`" % (entry["light"], entry["dark"])
            out.append("| `%s` | %s | %s |" % (name, value, docs[name][1]))
        out.append("")
    return "\n".join(out)
