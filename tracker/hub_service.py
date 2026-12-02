# ABOUTME: Kit hub settings and the small local service that saves them from the hub's settings panel.
# ABOUTME: Reads and edits hub-settings.md, the assistants' global files, the projects list and Claude's chat retention.
"""Settings for the kit hub, and `trail.py serve`.

The service changes these files and nothing else: ~/.builder/hub-settings.md, ~/.builder/projects/projects.md,
~/.builder/hub-answers.md, ~/.builder/install-answers.md (an update rebuilds the preferences block from that file),
the global instruction file of each enabled assistant, the other texts the kit installed for
it (hub_kit.file_specs: protocol, skills, role files, the kit's hook entries and the language packs in use), the
cleanupPeriodDays key of Claude Code's settings.json, the logo in ~/.builder/brand/, a theme folder the owner
created under ~/.builder/themes/<name>/, and in a registered project only its decisions record (an answer
is added) and its status record (a task is added). Every change names the version of each file the page read (a hash); a file that changed since then
is refused.
"""
import base64
import binascii
import hashlib
import hmac
import json
import mimetypes
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import hub_kit
import hub_theme
import review_count

HOSTS = (("claude", "Claude Code", "CLAUDE.md"), ("codex", "Codex", "AGENTS.md"),
         ("antigravity", "Antigravity (App and CLI)", "GEMINI.md"),
         ("grok", "Grok Build", "AGENTS.md"),
         ("grok-desktop", "Grok Build Desktop", "plugins/local/builder-kit/rules/builder-kit.mdc"))
HOST_LABEL = {k: lab for k, lab, _f in HOSTS}
# The variable that moves an assistant's folder away from ~/.<host>; Antigravity CLI has none.
HOME_VARS = {"claude": "CLAUDE_CONFIG_DIR", "codex": "CODEX_HOME", "grok": "GROK_HOME"}


def default_global_name(host):
    """The name of the kit's own copy of an assistant's entry in global/: Grok Build's AGENTS.md is GROK.md there,
    because Codex's AGENTS.md has that name."""
    return "GROK.md" if host in ("grok", "grok-desktop") else dict((h, f) for h, _l, f in HOSTS)[host]
ENTRY_FILE = "builder-kit-entry.md"
LANGUAGE_CODE = re.compile(r"^[a-z]{2,3}(?:-[a-z0-9]{2,8})*$")
PROJECT_LANGUAGES = "Project languages"
PERSONALIZE_START = re.compile(r"<!--\s*PERSONALIZE\b")
PERSONALIZE_END = re.compile(r"<!--\s*/PERSONALIZE\s*-->")
ABSENT = "absent"
MAX_BODY = 1 << 20
MAX_FEEDBACK_IMAGE = 5 * 1024 * 1024
MAX_FEEDBACK_IMAGES = 10
# Base64 expands each image separately. The allowance also covers the
# JSON wrapper, file names and the whole email if the mail link is too long.
MAX_FEEDBACK_BODY = MAX_FEEDBACK_IMAGES * (4 * ((MAX_FEEDBACK_IMAGE + 2) // 3)) + 3 * MAX_BODY
# Bound the text kept alongside the screenshots when it outgrows a mail link.
MAX_FEEDBACK_TEXT = 200 * 1000
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
SETTINGS_NAME = "hub-settings.md"
ANSWERS_NAME = "hub-answers.md"
# The two records of a project the service may change: an answer is added to the first, a task to the second.
PROJECT_RECORDS = ("decisions", "status")
# Hub actions that need an assistant become one task in the project's status record, one kind per record it works on.
# {kind: interface key of its title}; the key with " why" appended gives the reason written after the title.
UTILITY_TASKS = {"compact-decisions": "utility compact decisions", "compact-lessons": "utility compact lessons"}

# Accept legacy theme sections by mapping their setting names to the equivalent design tokens.
COLOR_TOKENS = ("bg", "ink", "muted", "line", "hover", "accent", "good", "warn", "bad", "s1", "s2", "s3")
# Compare a legacy Theme quiet section to its shipped values so only user overrides take effect.
THEME_QUIET = {
    "light bg": "#ffffff", "light ink": "#1c1e21", "light muted": "#646a73", "light line": "#e4e6e9", "light hover": "#f3f4f6",
    "light accent": "#1b5fcc", "light good": "#1e7a3c", "light warn": "#9a6400", "light bad": "#bf3a30",
    "light s1": "#6a4ce2", "light s2": "#00b894", "light s3": "#f47230",
    "dark bg": "#16181b", "dark ink": "#e6e8eb", "dark muted": "#9aa1aa", "dark line": "#2b2f34", "dark hover": "#202328",
    "dark accent": "#79a6ff", "dark good": "#56c47e", "dark warn": "#e0a83c", "dark bad": "#ff7f73",
    "dark s1": "#9887ef", "dark s2": "#00a888", "dark s3": "#e76624",
    "font": "\"Segoe UI Variable Text\", \"Segoe UI\", -apple-system, \"Helvetica Neue\", Arial, sans-serif",
    "radius": "4px",
}
THEME_KEYS = tuple("%s %s" % (m, t) for m in ("light", "dark") for t in COLOR_TOKENS) + ("font", "radius")
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
FONT_OK = re.compile(r"^[A-Za-z0-9 ,\"'.-]{1,200}$")
RADIUS_OK = re.compile(r"^\d{1,2}px$")
COLUMNS = ("now", "waiting", "tasks", "decisions", "lessons", "tokens", "last active", "assistants")
SORTS = ("project",) + COLUMNS[1:]
# The longest time window a number of days may name: ten years.
WINDOW_MAX = 3650
PRODUCT_DEFAULT = "Kit hub"

# section -> [(label, default, allowed values or a check)]
HUB_FIELDS = {
    "Appearance": [("Theme", hub_theme.DEFAULT_THEME, None), ("Mode", "system", ("system", "light", "dark")), ("Accent", "theme", "accent"),
                   ("Interface language", "auto", "language"),
                   ("Font size", "15", ("13", "14", "15", "16", "17", "18")), ("Density", "comfortable", ("comfortable", "compact")),
                   ("Reduced motion", "system", ("system", "on", "off")),
                   ("Product name", PRODUCT_DEFAULT, "name"), ("Logo", "theme", ("theme", "brand")), ("Show logo", "yes", ("yes", "no")),
                   ("Show name", "yes", ("yes", "no"))],
    # Ignore legacy view settings that cannot distinguish a user's choice from the shipped defaults.
    "Dashboard": [("Time window", "30", "window"), ("Columns", ", ".join(COLUMNS), "columns"), ("Sort", "last active", SORTS),
                  ("Projects to show", "all", ("all", "active")), ("Last view", "home", "view")],
    "Data and privacy": [("Read tokens from Claude Code", "on", ("on", "off")), ("Read tokens from Codex", "on", ("on", "off")),
                         ("Read tokens from Antigravity CLI", "on", ("on", "off")), ("Read tokens from Grok Build", "on", ("on", "off")),
                         ("Clear token cache", "never", "stamp")],
}
# Settings that only change how the page looks. The page applies them at once and keeps them in hub-settings.md, or in
# the browser without the service; they never become text for an assistant, because no assistant is needed for them.
VIEW_PREFERENCES = tuple(("Appearance", lab) for lab in ("Theme", "Mode", "Accent", "Font size", "Density", "Reduced motion", "Product name",
                                                         "Logo", "Show logo", "Show name")) + tuple(("Dashboard", lab) for lab, _d, _c in HUB_FIELDS["Dashboard"])
TOKEN_OVERRIDES = "Token overrides"
SETTINGS_INTRO = ("# Kit hub settings\n\n"
                  "The kit hub reads this file when it is built and when `trail.py serve` opens it. Change it here or in the\n"
                  "hub's settings panel. A theme is a folder of design tokens: the kit's are in its tracker/themes folder,\n"
                  "yours in ~/.builder/themes. Under `## Token overrides`, a line such as `- --kh-accent: #336699` sets one\n"
                  "token for both modes, and `- dark --kh-accent: #79a6ff` for one mode. tracker/THEMING.md lists every token.\n")
# A product name shown in the header and the page title: any letters, without markup, line breaks or the private use
# characters the tracker marks interface strings with.
PRODUCT_NAME = re.compile(r"^[^\x00-\x1f\x7f<>{}-]{1,40}$")
# A view of the hub as its address names it after the #: home, a settings section, or a project with its tab and view.
LAST_VIEW = re.compile(r"^(?:home|settings(?:/[a-z]{1,20})?|project/[A-Za-z0-9._-]{1,120}(?:/[A-Za-z0-9._-]{1,120}){0,3})$")


def _valid(check, value):
    if check is None:
        return bool(re.match(r"^[A-Za-z0-9 _-]{1,40}$", value))
    if isinstance(check, tuple):
        return value in check
    if check == "accent":
        return value == "theme" or bool(HEX.match(value))
    if check == "columns":
        parts = [p.strip() for p in value.split(",") if p.strip()]
        return all(p in COLUMNS for p in parts)
    if check == "stamp":
        return value == "never" or bool(re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", value))
    if check == "language":
        return value == "auto" or bool(LANGUAGE_CODE.match(value))
    if check == "window":
        return window_days(value) is not None
    if check == "name":
        return bool(PRODUCT_NAME.match(value)) and value == value.strip()
    if check == "view":
        return bool(LAST_VIEW.match(value))
    return False


def window_days(value):
    """Return a time window setting as a number of days, "all" for all time, or None when it names neither.

    A number counts days back from today, today included: 7 is today and the six days before it."""
    v = str(value or "").strip().lower()
    if v == "all":
        return "all"
    if re.fullmatch(r"[1-9]\d{0,3}", v) and int(v) <= WINDOW_MAX:
        return int(v)
    return None


def window_start(today, n):
    """Return the first day ('YYYY-MM-DD') of an n-day window ending on today, a date or 'YYYY-MM-DD'; '' for "all".

    The page's kitWinStart does the same sum in the viewer's calendar."""
    if n == "all":
        return ""
    from datetime import date, timedelta
    d = today if isinstance(today, date) else date.fromisoformat(str(today)[:10])
    return (d - timedelta(days=int(n) - 1)).isoformat()


def window_total(days, n, today):
    """Return the sum of {'YYYY-MM-DD': count} over the window of n days ending on today, or over every day for "all".

    Days after today count too, so a count dated tomorrow by another time zone is never lost."""
    start = window_start(today, n)
    return sum(int(v or 0) for k, v in (days or {}).items() if str(k)[:10] >= start)


def _sections(text):
    """Return [(heading or None, [lines])] for a markdown file split at '## ' headings, lines with their endings."""
    out = [(None, [])]
    for line in text.splitlines(True):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            out.append((m.group(1), [line]))
        else:
            out[-1][1].append(line)
    return out


LINE = re.compile(r"^-\s+(\*\*)?([^:*\n]{1,80}?):(\*\*)?\s*(.*?)\s*$")
# A Project id as the projects list and the status record write it: no colon, asterisk or line break, at most 80 long.
PROJECT_ID = re.compile(r"^[^\s:*`][^:*`\n]{0,79}$")


def _line_value(line):
    m = LINE.match(line.rstrip("\r\n"))
    if not m:
        return None, None
    v = m.group(4)
    if m.group(1) and v.startswith("`") and v.endswith("`") and len(v) > 1:
        v = v[1:-1]
    return m.group(2).strip(), v


def parse_hub_settings(text):
    """Return {"Appearance": {...}, "Dashboard": {...}, "Data and privacy": {...}, "themes": {name: tokens},
    "Project languages": {project id: language code}, "Token overrides": {"all"|"light"|"dark": {token: value}}}.

    Missing or invalid values fall back to the defaults, so a hand-edited file can never break the page. A project
    language is a request to switch that project's records language; the assistant carries it out. "themes" holds
    the themes written as sections of this file, with only their valid lines."""
    vals = {sec: {lab: d for lab, d, _c in fields} for sec, fields in HUB_FIELDS.items()}
    themes = {}
    asked = {}
    overrides = {"all": {}, "light": {}, "dark": {}}
    for head, lines in _sections(text or ""):
        if head is None:
            continue
        if head.strip().lower() == PROJECT_LANGUAGES.lower():
            for line in lines[1:]:
                lab, v = _line_value(line)
                if lab is not None and PROJECT_ID.match(lab) and LANGUAGE_CODE.match(v.strip().lower()):
                    asked[lab] = v.strip().lower()
            continue
        if head.strip().lower() == TOKEN_OVERRIDES.lower():
            for line in lines[1:]:
                lab, v = _line_value(line)
                mode, token = _override_label(lab)
                if token and hub_theme.value_ok(v.strip(), token):
                    overrides[mode][token] = v.strip()
            continue
        tm = re.match(r"^Theme\s+([A-Za-z0-9 _-]{1,40})$", head)
        if tm:
            name = tm.group(1).strip().lower()
            tokens = {}
            for line in lines[1:]:
                lab, v = _line_value(line)
                if lab is None:
                    continue
                lab = lab.lower()
                if lab in THEME_KEYS and ((lab in ("font",) and FONT_OK.match(v)) or (lab == "radius" and RADIUS_OK.match(v)) or HEX.match(v)):
                    if name == hub_theme.LEGACY_DEFAULT and THEME_QUIET.get(lab) == v:
                        continue
                    tokens[lab] = v
            themes[name] = tokens
            continue
        if head not in HUB_FIELDS:
            continue
        checks = {lab.lower(): (lab, c) for lab, _d, c in HUB_FIELDS[head]}
        for line in lines[1:]:
            lab, v = _line_value(line)
            if lab is None or lab.lower() not in checks:
                continue
            real, check = checks[lab.lower()]
            v = v.strip()
            if check not in (None, "accent", "columns", "stamp", "name", "view"):
                v = v.lower()
            if _valid(check, v):
                vals[head][real] = v.lower() if check is None else v
    if vals["Appearance"]["Theme"] == hub_theme.LEGACY_DEFAULT:
        vals["Appearance"]["Theme"] = hub_theme.DEFAULT_THEME
    vals["themes"] = themes
    vals[PROJECT_LANGUAGES] = asked
    vals[TOKEN_OVERRIDES] = overrides
    return vals


def _override_label(label):
    """Return (mode, token) for a Token overrides line label ('--kh-accent' or 'dark --kh-accent'), or (None, None)."""
    parts = (label or "").strip().split()
    if len(parts) == 1 and hub_theme.TOKEN_NAME.match(parts[0]):
        return "all", parts[0]
    if len(parts) == 2 and parts[0].lower() in hub_theme.MODES and hub_theme.TOKEN_NAME.match(parts[1]):
        return parts[0].lower(), parts[1]
    return None, None


def default_settings_text():
    """Return the text of a fresh hub-settings.md: every setting at its default."""
    out = [SETTINGS_INTRO]
    for sec, fields in HUB_FIELDS.items():
        out.append("\n## %s\n\n" % sec)
        out.extend("- %s: %s\n" % (lab, d) for lab, d, _c in fields)
    return "".join(out)


def _eol(text):
    return "\r\n" if "\r\n" in (text or "") else "\n"


def set_section_value(text, section, label, value):
    """Return text with '- label: value' set inside '## section', adding the section or the line when missing.

    A value of None removes the line instead. Every other line is kept as it was, so a user's own notes in the file
    survive a change from the panel."""
    eol = _eol(text)
    secs = _sections(text or "")
    for i, (head, lines) in enumerate(secs):
        if head is not None and head.strip().lower() == section.lower():
            if value is None:
                lines = [ln for j, ln in enumerate(lines) if j == 0 or (_line_value(ln)[0] or "").lower() != label.lower()]
            else:
                lines = _set_in_lines(lines, label, value, eol, start=1)
            secs[i] = (head, lines)
            break
    else:
        if value is None:
            return text or ""
        tail = "" if not text or text.endswith(("\n", "\r")) else eol
        return (text or "") + tail + eol + "## %s%s%s- %s: %s%s" % (section, eol, eol, label, value, eol)
    return "".join("".join(lines) for _h, lines in secs)


def _set_in_lines(lines, label, value, eol, start=0, end=None):
    """Set '- label: value' among lines[start:end]; a value continued on indented lines below is replaced whole."""
    end = len(lines) if end is None else end
    for j in range(start, end):
        lab, _v = _line_value(lines[j])
        if lab is not None and lab.lower() == label.lower():
            m = LINE.match(lines[j].rstrip("\r\n"))
            le = lines[j][len(lines[j].rstrip("\r\n")):] or eol
            if m.group(1):
                new = "- **%s:** `%s`%s" % (lab, value, le)
            else:
                new = "- %s: %s%s" % (lab, value, le)
            k = j + 1
            while k < end and lines[k].strip() and re.match(r"^\s+\S", lines[k]) and not lines[k].lstrip().startswith("- "):
                k += 1
            return lines[:j] + [new] + lines[k:]
    at = end
    while at > start and not lines[at - 1].strip():
        at -= 1
    if at > start and not lines[at - 1].endswith(("\n", "\r")):
        lines = lines[:at - 1] + [lines[at - 1] + eol] + lines[at:]
    return lines[:at] + ["- %s: %s%s" % (label, value, eol)] + lines[at:]


def clear_section_lists(text, section):
    """Return text with every list line of '## section' removed. The heading and any note stay."""
    secs = _sections(text or "")
    for i, (head, lines) in enumerate(secs):
        if head is not None and head.strip().lower() == section.lower():
            secs[i] = (head, [ln for ln in lines if ln == lines[0] or not ln.lstrip().startswith("- ")])
            break
    return "".join("".join(lines) for _h, lines in secs)


# The browser's own controls and scroll bars follow the mode on screen.
COLOR_SCHEME = (':root{color-scheme:light}@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark}}'
                ':root[data-theme="dark"]{color-scheme:dark}')


def _logo(path):
    """Return (inline markup of a logo file, '') or ('', the reason it cannot be used)."""
    if not path:
        return "", ""
    try:
        return hub_theme.logo_markup(path)[0], ""
    except hub_theme.ThemeError as exc:
        return "", "%s: %s" % (os.path.basename(path), exc)


def page_theme(paths, settings):
    """Return what the page needs to show the chosen theme and to switch to any other at once.

    {"theme": name, "default_css", "theme_css", "tokens_css", "look_css": the four style sheets in the order they
    apply, "themes": {name: {"title", "source", "description", "css", "logo"}}, "brand_logo": markup or '',
    "logo": the header logo markup, "show_logo", "product": the product name, "errors": [why something was left out]}.
    A theme that fails to load shows as the default, and its reason is in errors."""
    ap = settings["Appearance"]
    legacy = settings.get("themes") or {}
    listed = hub_theme.list_themes(paths.home, legacy)
    base_blocks, _docs = hub_theme.kit_default()
    base = hub_theme.tokens_of(base_blocks)
    out, errors, chosen = {}, [], None
    want = hub_theme.theme_name(ap["Theme"], listed)
    for name, info in listed.items():
        loaded = hub_theme.load(name, paths.home, legacy)
        errors.extend(loaded["errors"])
        logo, why = _logo(loaded["logo"])
        if why:
            errors.append(why)
        meta = info["meta"]
        out[name] = {"title": meta.get("title") or name, "source": info["source"], "description": meta.get("description") or "",
                     "css": hub_theme.css(hub_theme.diff(loaded["tokens"], base), overlay=True), "logo": logo}
        if name == want:
            chosen = loaded
    if chosen is None or chosen["name"] not in out:
        chosen = hub_theme.load(hub_theme.DEFAULT_THEME, paths.home, legacy)
    brand, why = _logo(hub_theme.brand_logo(paths.home))
    if why:
        errors.append(why)
    logo = brand if ap["Logo"] == "brand" and brand else out.get(chosen["name"], {}).get("logo", "")
    return {"theme": chosen["name"], "default_css": COLOR_SCHEME + hub_theme.css(base), "theme_css": out[chosen["name"]]["css"],
            "tokens_css": hub_theme.css(hub_theme.overrides_tokens(chosen["tokens"], settings.get(TOKEN_OVERRIDES)), overlay=True),
            "look_css": hub_theme.css(hub_theme.look_tokens(ap), overlay=True), "themes": out, "brand_logo": brand,
            "logo": logo, "show_logo": ap["Show logo"] == "yes", "product": ap["Product name"], "errors": sorted(set(errors))}


class Paths:
    """Where each file the panel can change lives, for one home folder and one environment."""

    def __init__(self, home=None, env=None, defaults_dir=None, languages=None, projects=None):
        self.env = dict(os.environ if env is None else env)
        self.home = os.path.abspath(home or self.env.get("HOME") or self.env.get("USERPROFILE") or os.path.expanduser("~"))
        self.defaults_dir = defaults_dir if defaults_dir is not None else find_defaults_dir()
        # {code: the language's own name} of the installed packs: the only languages a change may choose.
        self.languages = dict(languages or {"en": "English"})
        # The tracker's access to project records (see ProjectRecords); without it no project file is ever written.
        self.projects_access = projects

    def project_list(self):
        """Return {page key: project} for the projects whose records the service may change, or {} without access."""
        return self.projects_access.list() if self.projects_access is not None else {}

    @property
    def answers(self):
        return os.path.join(self.builder, ANSWERS_NAME)

    def host_home(self, host):
        """Return the assistant's settings folder: its environment variable's folder, else the one the owner pointed
        the kit to (hub_kit.recorded_settings), else ~/.<host> (~/.gemini for Antigravity CLI)."""
        if self.env.get(HOME_VARS.get(host, "")):
            return os.path.abspath(os.path.expanduser(self.env[HOME_VARS[host]]))
        recorded = hub_kit.recorded_settings(self.builder).get(host)
        if recorded:
            return recorded
        if host == "grok-desktop":
            return os.path.join(self.home, ".cursor")
        return os.path.join(self.home, ".gemini" if host == "antigravity" else "." + host)

    @property
    def builder(self):
        return os.path.join(self.home, ".builder")

    @property
    def hub_settings(self):
        return os.path.join(self.builder, SETTINGS_NAME)

    @property
    def projects(self):
        """Return the projects list: ~/.builder/projects/projects.md, or the earlier ~/.builder/projects.md until the
        installer moves it."""
        if self.env.get("BUILDER_PROJECTS_LIST"):
            return self.env["BUILDER_PROJECTS_LIST"]
        new, old = os.path.join(self.builder, "projects", "projects.md"), os.path.join(self.builder, "projects.md")
        return old if not os.path.isfile(new) and os.path.isfile(old) else new

    @property
    def claude_settings(self):
        return os.path.join(self.host_home("claude"), "settings.json")

    def global_file(self, host):
        """Return the file that holds this assistant's Builder entry and PERSONALIZE block, or None when it has none.

        That is the assistant's own instruction file, or builder-kit-entry.md beside it when a custom file loads the
        entry from there."""
        folder = self.host_home(host)
        name = dict((k, f) for k, _l, f in HOSTS)[host]
        entry = os.path.join(folder, name)
        for cand in (entry, os.path.join(os.path.dirname(entry), ENTRY_FILE)):
            text = read_text(cand)
            if text is not None and (PERSONALIZE_START.search(text) or re.search(r"^Kit version\b", text, re.M)):
                return cand
        return None

    def enabled_hosts(self):
        return [(k, lab, self.global_file(k)) for k, lab, _f in HOSTS if self.global_file(k)]

    def files(self):
        """Return {file id: path} for every file the service may write. Nothing outside this map is ever written."""
        out = {"hub": self.hub_settings, "projects": self.projects, "claude-settings": self.claude_settings, "answers": self.answers,
               "install-answers": os.path.join(self.builder, "install-answers.md")}
        for k, _lab, path in self.enabled_hosts():
            out["global:" + k] = path
        out.update(hub_kit.file_map(self, personalize_values))
        # A reported change may be repaired only at a place the kit installs a text (hub_kit.repair_map).
        out.update(hub_kit.repair_map(self))
        for key, proj in self.project_list().items():
            for rec in PROJECT_RECORDS:
                if proj.get(rec):
                    out["%s:%s" % (rec, key)] = proj[rec]
        return out

    def project_root_of(self, fid):
        """Return the project root a project file id belongs to, or None for a file outside every project."""
        rec, _s, key = fid.partition(":")
        if rec not in PROJECT_RECORDS:
            return None
        proj = self.project_list().get(key)
        return proj["root"] if proj else None


def find_defaults_dir():
    """Return the kit's global/ folder: inside the installed tracker folder, or beside it in a kit checkout."""
    here = Path(__file__).resolve().parent
    for cand in (here / "global", here.parent / "global"):
        if (cand / "CLAUDE.md").is_file():
            return str(cand)
    return None


def read_text(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def file_hash(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:24]
    except OSError:
        return ABSENT


def file_stamp(path):
    """Return the modification time and size of path, or "absent": enough to see that a file changed, without reading it."""
    try:
        st = os.stat(path)
    except OSError:
        return ABSENT
    return "%d:%d" % (st.st_mtime_ns, st.st_size)


def changes_version(paths, extra=()):
    """Return a short value that changes whenever a file the hub shows changes: every file the service may write
    (settings, projects list, instruction files, kit texts, project records) and the extra paths, such as the page."""
    parts = sorted("%s=%s" % (fid, file_stamp(p)) for fid, p in paths.files().items())
    parts += ["%s=%s" % (p, file_stamp(p)) for p in extra]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:24]


def atomic_write_text(path, text):
    """Write text (str, or bytes for an image) to path through a temporary file in the same folder, so a reader never
    sees half a file."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    mode = None
    try:
        mode = os.stat(path).st_mode & 0o777
    except OSError:
        pass
    fd, tmp = tempfile.mkstemp(prefix=".kit-hub-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(text if isinstance(text, bytes) else text.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        if mode is not None:
            os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def inside_root(path, root):
    """True when path lies inside the folder root and no link sits anywhere on the way to it.

    A link inside a project could point a write at any file of the user, so a path whose real location differs from
    its spelling is refused, and so is a root that is reached through a link."""
    ap, rp = os.path.abspath(path), os.path.abspath(root)
    if os.path.normcase(os.path.realpath(rp)) != os.path.normcase(rp) or os.path.normcase(os.path.realpath(ap)) != os.path.normcase(ap):
        return False
    return os.path.normcase(ap).startswith(os.path.normcase(rp).rstrip("\\/") + os.sep)


ANSWERS_INTRO = ("# Answers from the kit hub\n\n"
                 "The kit hub adds one line here each time you answer a question on its page, and writes the same answer\n"
                 "into the project's decisions record. Your assistant treats such an answer as yours only when it is listed\n"
                 "here, because this file sits outside every project and no project file can add to it. A later line for\n"
                 "the same question that ends with Undone: yes takes the answer back, and the question is open again.\n\n")
ANSWER_FIELDS = ("Project", "Question", "Asked", "Choice", "Comment", "Record", "Undone")


def _one_line(s):
    return " ".join(str(s or "").replace("|", "/").replace("｜", "/").split())


def text_hash(text):
    """Return the hash file_hash gives a file that holds exactly text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def answer_line(day, record, undone=False):
    """Return the hub-answers.md line for one answer: its date, then Project, Question, Asked, Choice and Comment.

    Record, when the record carries it, is the hash of the decisions record right after the hub wrote the answer, so
    an undo can tell whether anything changed since. undone=True writes the line that takes the answer back."""
    vals = {"Project": record.get("project"), "Question": record.get("question"), "Asked": record.get("asked") or "Needs from you",
            "Choice": record.get("choice") or "none", "Comment": record.get("comment") or "none"}
    keys = list(ANSWER_FIELDS[:5])
    if record.get("record") and not undone:
        vals["Record"] = record["record"]
        keys.append("Record")
    if undone:
        vals["Undone"] = "yes"
        keys.append("Undone")
    return "- %s | %s\n" % (day, " | ".join("%s: %s" % (k, _one_line(vals[k])) for k in keys))


def parse_answers(text):
    """Return [{date, project, question, asked, choice, comment, record, undone}] for the lines of hub-answers.md,
    oldest first. undone is True on a line that takes an earlier answer back."""
    out = []
    for line in (text or "").splitlines():
        m = re.match(r"^-\s+(\d{4}-\d{2}-\d{2})\s+\|\s+(.*)$", line)
        if not m:
            continue
        rec = {"date": m[1]}
        for part in m[2].split(" | "):
            k, _s, v = part.partition(": ")
            if k in ANSWER_FIELDS:
                rec[k.lower()] = v.strip()
        if rec.get("project") and rec.get("question"):
            rec["asked"] = "" if rec.get("asked") in (None, "Needs from you") else rec["asked"]
            rec["undone"] = (rec.get("undone") or "").lower() == "yes"
            out.append(rec)
    return out


def given_answers(records):
    """Return the answers still given, oldest first: for each project and question its latest line, unless that line
    takes the answer back."""
    last = {}
    for rec in records:
        last[(rec["project"], answer_key(rec["asked"], rec["question"]))] = rec
    return [rec for rec in records if last.get((rec["project"], answer_key(rec["asked"], rec["question"]))) is rec and not rec["undone"]]


# Exclude the question prefix from its key so translated and English IDs refer to the same question.
QUESTION_ID = re.compile(r"^[\s*_`]*[^\W\d_]{1,12}-\d+[*_`]*\s*[:.：．]\s*")


def answer_key(asked, question):
    """Return the key that names one question across the page, the records and hub-answers.md: its date and words."""
    return "%s|%s" % (asked or "", QUESTION_ID.sub("", _one_line(question), count=1)[:160].casefold())


def append_answer(old, day, record, undone=False):
    """Return hub-answers.md text with the answer's line added at the end; a missing file starts with its intro.

    undone=True adds the line that takes the answer back instead."""
    text = old if old else ANSWERS_INTRO
    if not text.endswith("\n"):
        text += "\n"
    return text + answer_line(day, record, undone)


class Stale(ValueError):
    """The record no longer holds what the page showed, for example a question answered meanwhile in chat."""


def personalize_span(lines):
    """Return (first, last) line indexes inside the PERSONALIZE markers, or None."""
    start = next((i for i, l in enumerate(lines) if PERSONALIZE_START.search(l)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if PERSONALIZE_END.search(lines[i])), None)
    return None if end is None else (start + 1, end)


def personalize_values(text):
    """Return {label: value} of the PERSONALIZE block, a value continued over indented lines joined with spaces."""
    lines = (text or "").splitlines(True)
    span = personalize_span(lines)
    out = {}
    if not span:
        return out
    last = None
    for l in lines[span[0]:span[1]]:
        lab, v = _line_value(l)
        if lab is not None:
            out[lab] = v
            last = lab
        elif last and re.match(r"^\s+\S", l):
            out[last] += " " + l.strip()
        else:
            last = None
    return out


def set_personalize(text, label, value):
    """Return text with the PERSONALIZE line 'label' set to value; added at the end of the block when missing."""
    lines = text.splitlines(True)
    span = personalize_span(lines)
    if not span:
        raise ValueError("The file has no PERSONALIZE block.")
    return "".join(_set_in_lines(lines, label, value, _eol(text), span[0], span[1]))


def you_values(p):
    """Read name, role, tone and language from the PERSONALIZE lines as the kit writes them."""
    name = (p.get("Preferred name or nickname") or "").split(".")[0].strip()
    lang = (p.get("Language") or "").split(".")[0].strip()
    return {"name": name, "role": p.get("Role") or "", "tone": p.get("Tone") or "", "language": lang}


def you_line(field, value):
    """Return (label, value) of the PERSONALIZE line for a You field, in the kit's own wording."""
    value = " ".join(str(value).split())
    if field == "name":
        return "Preferred name or nickname", ("%s. Call me %s." % (value, value)) if value else "none."
    if field in ("role", "tone"):
        return field.capitalize(), value
    raise ValueError("Unknown field: %s" % field)


LANGUAGE_LINES = {"language": ("Language", "%s (%s). Replies and the kit hub use it."),
                  "records-language": ("Records language", "%s (%s). New projects use its folder and file names, headings and entries.")}


def language_line(kind, name, code):
    """Return (label, value) of the PERSONALIZE Language or Records language line for a language's name and code."""
    label, form = LANGUAGE_LINES[kind]
    return label, form % (" ".join(str(name).split()), code)


def language_code(value, names=None):
    """Return the language code a PERSONALIZE language value names, or ''.

    The kit writes "Türkçe (tr). Replies ..."; an older or hand-written value may give only the name, which names maps
    to its code ({casefolded own name: code})."""
    first = (value or "").split(".")[0]
    m = re.search(r"\(\s*([A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*)\s*\)", first)
    if m:
        return m.group(1).lower()
    return (names or {}).get(first.strip().casefold(), "")


ROLES = ("Orchestrator", "Helper", "Reviewer", "Decision audit")
HELPERS_ON = "orchestrator, hand routine legwork to helper assistants. Say \"work solo\" instead to have none."


def stored_label(host):
    """Return the stored key for a Plans or Role models entry.

    Use the Antigravity CLI key because parentheses in its display name would hide the role field.
    """
    return "Antigravity CLI" if host == "antigravity" else HOST_LABEL[host]


def _plan_names(host):
    names = [stored_label(host)]
    if host == "antigravity":
        names.extend(("Antigravity (App and CLI)", "Antigravity"))
    out = []
    for name in names:
        if name not in out:
            out.append(name)
    return sorted(out, key=len, reverse=True)


def assistant_values(host, p):
    """Read plan, role models and helpers of one assistant from its PERSONALIZE lines."""
    plan = p.get("Plans") or ""
    m = None
    for lab in _plan_names(host):
        m = re.search(r"%s\s*=\s*([^,;]+)" % re.escape(lab), plan)
        if m:
            break
    roles = {r: "" for r in ROLES}
    body = ""
    for found in re.finditer(r"\(([^()]*)\)", p.get("Role models") or ""):
        if "Orchestrator=" in found.group(1):
            body = found.group(1)
            break
    for part in (body.split(",") if body else []):
        if "=" in part:
            k, v = part.split("=", 1)
            if k.strip() in roles:
                roles[k.strip()] = v.strip()
    solo = "work solo" in (p.get("Helpers") or "").lower() and not (p.get("Helpers") or "").lower().startswith("orchestrator")
    shown = m.group(1).strip() if m else plan.strip()
    # "unknown" is what the file holds for a plan nobody entered; the page shows it as Not set.
    return {"plan": "" if shown.lower() == "unknown" else shown, "roles": roles, "helpers": "solo" if solo else "helpers"}


def assistant_lines(host, field, value):
    lab = stored_label(host)
    if field == "plan":
        return "Plans", "%s=%s" % (lab, " ".join(str(value).split()) or "unknown")
    if field == "roles":
        roles = value if isinstance(value, dict) else {}
        return "Role models", "%s (%s)" % (lab, ", ".join("%s=%s" % (r, " ".join(str(roles.get(r) or "auto").split())) for r in ROLES))
    if field == "helpers":
        return "Helpers", "work solo" if value == "solo" else HELPERS_ON
    raise ValueError("Unknown field: %s" % field)


REVIEW_BLIND = "every 10, with a blind reviewer"
REVIEW_SELF = "every 10, no blind reviewer"


def review_value(p):
    return "self" if "no blind" in (p.get("Decision review") or "").lower() else "blind"


# Match the opening of each safety rail in every supported global instruction file.
RAILS = (
    ("reply opening", re.compile(r"^\*\*Open every reply with")),
    ("folder check", re.compile(r"^(\*\*Be a Builder without being asked|\*\*Before anything else at every start|\*\*If (that )?STATUS has no"
                                r"|Then compare HERE|Until the user answers|\*\*Register a fresh folder|\*\*Everywhere else, ask before you write)")),
    ("write rules", re.compile(r"^\*\*(Before your first edit or write|Checkpoint before you report)")),
    ("task rules", re.compile(r"^\*\*No task, no work")),
)
RAIL_TEXT = {"reply opening": "the reply opening, which shows the instructions loaded",
             "folder check": "the folder check, which stops work in the wrong project",
             "write rules": "the write rules, which keep the records up to date",
             "task rules": "the task rules, which keep each piece of work tied to a task and its review"}


def _norm(s):
    return " ".join((s or "").split())


# What each paragraph of the kit's global files does, for the Instructions settings: (opening of its key, item, category).
# The page shows "instr <item>" as the title and "instr <item> summary" as the one-line summary, both interface strings.
# A paragraph the user wrote matches none and is listed under "own" with its first sentence.
INSTRUCTION_CATEGORIES = ("startup", "folder", "records", "safety", "language", "own")
INSTRUCTION_CATALOGUE = (
    ("builderprotocolmd", "load protocol", "startup"),
    ("your role first", "load protocol", "startup"),
    ("follow the shared builder protocol", "read protocol", "startup"),
    ("before working read the shared builder rules", "read protocol", "startup"),
    ("use project agentsmd instructions", "project files", "startup"),
    ("open every reply with codename", "reply opening", "startup"),
    ("be a builder without being asked", "start by itself", "startup"),
    ("confirm the project id folder", "confirm at start", "startup"),
    ("confirm instruction sources", "confirm at start", "startup"),
    ("before anything else at every start", "find the folder", "folder"),
    ("if that status has no", "add identity", "folder"),
    ("if status has no", "add identity", "folder"),
    ("then compare here", "compare folders", "folder"),
    ("otherwise use the protocols location comparison", "compare folders", "folder"),
    ("there is outside here", "compare folders", "folder"),
    ("use the protocols wording and numbered options", "wait for answer", "folder"),
    ("until the user answers", "wait for answer", "folder"),
    ("register a fresh folder", "register fresh", "folder"),
    ("everywhere else ask before you write", "ask elsewhere", "folder"),
    ("before your first edit or write", "read before edit", "records"),
    ("checkpoint before you report", "checkpoint", "records"),
    ("no task no work", "task rules", "safety"),
    ("respect existing user instructions", "respect records", "safety"),
    ("keep the hosts configured permissions", "keep permissions", "safety"),
    ("your language", "language", "language"),
)


def instruction_meta(key, default_key=""):
    """Return (item, category) for a paragraph key, also trying the key of the kit paragraph it was matched to."""
    for k in (key, default_key):
        k = re.sub(r"\s+#\d+$", "", k or "")
        for start, item, cat in INSTRUCTION_CATALOGUE:
            if k.startswith(start):
                return item, cat
    return "", "own"


def item_key(text):
    """Return the name a paragraph is matched by: its bold opening words, else its first eight words."""
    t = text.strip()
    m = re.match(r"^\*\*(.+?)\*\*", t, re.S)
    lead = m.group(1) if m else " ".join(t.split()[:8])
    return re.sub(r"[^\w ]+", "", _norm(lead).lower().replace("`", "")).strip()


def rail_of(text):
    for name, pat in RAILS:
        if pat.match(text.strip()):
            return name
    return ""


def paragraphs(text):
    """Return [(first line, end line, text)] for the instruction paragraphs of a global file.

    The title, the Kit version line and the PERSONALIZE block are settings, not instructions, so they are left out."""
    lines = (text or "").splitlines(True)
    span = personalize_span(lines)
    skip = set(range(span[0] - 1, span[1] + 1)) if span else set()
    out, cur = [], None
    for i, l in enumerate(lines):
        blank = not l.strip() or i in skip
        if not blank and (re.match(r"^#\s", l) or re.match(r"^Kit version\b", l)):
            blank = True
        if blank:
            if cur is not None:
                out.append((cur, i, "".join(lines[cur:i])))
                cur = None
            continue
        if cur is None:
            cur = i
    if cur is not None:
        out.append((cur, len(lines), "".join(lines[cur:])))
    return out


def _keyed(paras):
    seen, out = {}, []
    for a, b, t in paras:
        k = item_key(t)
        n = seen.get(k, 0) + 1
        seen[k] = n
        out.append((k if n == 1 else "%s #%d" % (k, n), a, b, t))
    return out


def instruction_items(text, default_text):
    """Return one item per instruction paragraph: key, text, status and rail.

    status is 'default' when the paragraph equals the kit's own, 'changed' when the kit has a paragraph of the same name
    with other words, 'added' when the kit has none of that name, and 'removed' for a kit paragraph the file lacks.
    A rail paragraph that the kit's file carries keeps its rail when edited."""
    mine = _keyed(paragraphs(text))
    kit = _keyed(paragraphs(default_text)) if default_text else []
    kit_map = {k: t for k, _a, _b, t in kit}
    have = set()
    items = []
    for k, _a, _b, t in mine:
        have.add(k)
        d = kit_map.get(k)
        status = "default" if d is not None and _norm(d) == _norm(t) else "changed" if d is not None else ("added" if kit else "unknown")
        items.append({"key": k, "text": t.rstrip("\r\n"), "status": status, "rail": rail_of(d or t), "default": (d or "").rstrip("\r\n")})
    missing = [(i, k, t) for i, (k, _a, _b, t) in enumerate(kit) if k not in have]
    # A paragraph without bold opening words is named by its first words, so an edit there renames it. Such an
    # 'added' paragraph is the kit paragraph it mostly resembles, changed.
    import difflib
    for it in items:
        if it["status"] != "added" or not missing:
            continue
        best = max(missing, key=lambda m: difflib.SequenceMatcher(None, _norm(m[2]), _norm(it["text"])).ratio())
        if difflib.SequenceMatcher(None, _norm(best[2]), _norm(it["text"])).ratio() >= 0.6:
            it.update(status="changed", default=best[2].rstrip("\r\n"), rail=rail_of(best[2]))
            missing.remove(best)
    for i, k, t in missing:
        items.append({"key": k, "text": "", "status": "removed", "rail": rail_of(t), "default": t.rstrip("\r\n"), "after": kit[i - 1][0] if i else ""})
    kit_keys = {_norm(t): k for k, _a, _b, t in kit}
    for it in items:
        it["item"], it["cat"] = instruction_meta(it["key"], kit_keys.get(_norm(it["default"]), ""))
    return items


def set_paragraph(text, key, new_text, default_text=None):
    """Return text with the paragraph named key replaced by new_text; an empty new_text removes it.

    A paragraph the file lacks is put back after the kit paragraph that comes before it in the kit's own file."""
    eol = _eol(text)
    lines = text.splitlines(True)
    body = [l + eol for l in _norm_block(new_text).split("\n")] if _norm_block(new_text) else []
    for k, a, b, _t in _keyed(paragraphs(text)):
        if k == key:
            if not body:
                while b < len(lines) and not lines[b].strip():
                    b += 1
                    break
            return "".join(lines[:a] + body + lines[b:])
    if not body:
        return text
    kit = _keyed(paragraphs(default_text or ""))
    order = [k for k, _a, _b, _t in kit]
    mine = {k: (a, b) for k, a, b, _t in _keyed(paragraphs(text))}
    at = None
    if key in order:
        for prev in reversed(order[:order.index(key)]):
            if prev in mine:
                at = mine[prev][1]
                break
    if at is None:
        at = len(lines)
        if lines and not lines[-1].endswith(("\n", "\r")):
            lines[-1] += eol
    return "".join(lines[:at] + [eol] + body + lines[at:])


def _norm_block(s):
    return "\n".join(l.rstrip() for l in (s or "").replace("\r\n", "\n").strip("\n").split("\n")).strip("\n")


def project_entries(text):
    """Return the projects list entries: id, folder, about and whether the hub hides the project."""
    out = []
    for head, lines in _sections(text or ""):
        if head is None:
            continue
        en = {"id": head, "folder": "", "about": "", "hidden": False}
        for l in lines[1:]:
            lab, v = _line_value(l)
            if lab is None:
                continue
            low = lab.lower()
            if low == "folder":
                en["folder"] = v
            elif low == "about":
                en["about"] = v
            elif low == "hidden from hub":
                en["hidden"] = v.strip().lower() in ("yes", "true", "on")
        out.append(en)
    return out


def hidden_folders(text):
    return [en["folder"] for en in project_entries(text) if en["hidden"] and en["folder"]]


def set_project_hidden(text, folder, hidden):
    want = os.path.normcase(os.path.normpath(folder))
    for en in project_entries(text):
        if en["folder"] and os.path.normcase(os.path.normpath(en["folder"])) == want:
            return set_section_value(text, en["id"], "Hidden from hub", "yes" if hidden else "no")
    raise ValueError("The projects list has no entry for %s." % folder)


RETENTION_SAFE = 30  # Claude Code's own default number of days; a smaller Keep chats number needs confirming


def retention_days(text):
    try:
        v = json.loads(text).get("cleanupPeriodDays") if text else None
    except (ValueError, AttributeError):
        return None
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def set_retention(text, days):
    """Return settings.json text with only cleanupPeriodDays set to days; every other key and its layout is kept."""
    if type(days) is not int and not (isinstance(days, str) and days.strip().isdecimal()):
        raise ValueError("Keep chats for a whole number of days.")
    days = int(days)
    if days < 1 or days > 36500:
        raise ValueError("Keep chats for 1 to 36500 days.")
    if not text or not text.strip():
        return "{\n  \"cleanupPeriodDays\": %d\n}\n" % days
    try:
        before = json.loads(text)
    except ValueError:
        raise ValueError("Claude Code's settings.json is not valid JSON, so it was left unchanged.")
    if not isinstance(before, dict):
        raise ValueError("Claude Code's settings.json is not a JSON object, so it was left unchanged.")
    pat = re.compile(r'("cleanupPeriodDays"\s*:\s*)(-?\d+(?:\.\d+)?|null|true|false|"[^"]*")')
    if "cleanupPeriodDays" in before and len(pat.findall(text)) == 1:
        out = pat.sub(lambda m: m.group(1) + str(days), text)
    elif "cleanupPeriodDays" not in before:
        m = re.match(r"^(\s*\{)(\s*)", text)
        indent = re.search(r"\n([ \t]+)\"", text)
        ind = indent.group(1) if indent else "  "
        eol = _eol(text)
        sep = "," if before else ""
        out = text[:m.end(1)] + eol + ind + "\"cleanupPeriodDays\": %d%s" % (days, sep) + (m.group(2) if before else eol) + text[m.end():]
    else:
        raise ValueError("Claude Code's settings.json names cleanupPeriodDays more than once, so it was left unchanged.")
    after = json.loads(out)
    before["cleanupPeriodDays"] = days
    if after != before:
        raise ValueError("Changing cleanupPeriodDays would change other settings, so the file was left unchanged.")
    return out


def personal_language(paths, label):
    """Return the code that the PERSONALIZE line `label` (Language or Records language) names in the first enabled
    assistant file that names an installed language, or ''."""
    names = {n.casefold(): c for c, n in paths.languages.items()}
    for _k, _lab, path in paths.enabled_hosts():
        code = language_code(personalize_values(read_text(path) or "").get(label) or "", names)
        if code in paths.languages:
            return code
    return ""


def interface_code(paths, settings=None):
    """Return the hub's interface language: hub-settings.md Appearance 'Interface language', else the PERSONALIZE
    Language line, else English. A language without an installed pack counts as not set."""
    settings = settings if settings is not None else parse_hub_settings(read_text(paths.hub_settings) or "")
    want = settings["Appearance"].get("Interface language")
    if want in paths.languages:
        return want
    return personal_language(paths, "Language") or "en"


def state(paths, version=""):
    """Return everything the settings panel shows, with the hash of each file it was read from."""
    # The integrity check runs first: the files a repair may write come from the report it writes.
    integrity = hub_kit.integrity(paths)
    files = paths.files()
    hub_text = read_text(paths.hub_settings)
    proj_text = read_text(paths.projects) or ""
    hosts = state_hosts(paths)
    mark_shared(hosts)
    settings = parse_hub_settings(hub_text or "")
    try:
        listed = hub_theme.list_themes(paths.home, settings.get("themes"))
    except (OSError, hub_theme.ThemeError):
        listed = {}
    # Each text's weight, and a skill's roles from its front matter, are read here while every text is still whole:
    # the loop below moves long ones away. A removed skill keeps the roles of the kit's original.
    for h in hosts:
        for it in h["items"] + h["kit"] + h["own_skills"]:
            it["tokens"] = hub_kit.estimate_tokens(it.get("text"))
            if it in h["own_skills"] or it.get("skill"):
                it["roles"] = hub_kit.front_matter_roles(it.get("text") or it.get("default") or "") or ["any"]
    # A long kit text is often the same for every assistant (a skill, the protocol, a pack), so it travels once.
    texts = {}
    for h in hosts:
        for it in h["kit"]:
            for field, ref_field in (("text", "tref"), ("default", "dref")):
                if len(it.get(field) or "") > 1000:
                    ref = text_hash(it[field])
                    texts[ref] = it[field]
                    it.update({field: "", ref_field: ref})
    hashes = {fid: file_hash(path) for fid, path in files.items()}
    # A user theme's file is not one of paths.files(). Its hash lets a token edit refuse a file that changed since.
    chosen = settings["Appearance"].get("Theme") or ""
    chosen_info = listed.get(chosen) if isinstance(listed, dict) else None
    if chosen_info and chosen_info.get("source") == "user" and chosen_info.get("dir"):
        hashes["theme"] = file_hash(os.path.join(chosen_info["dir"], "theme.css"))
    logo_path = hub_theme.brand_logo(paths.home) or ""
    try:
        logo_bytes = os.path.getsize(logo_path) if logo_path else 0
    except OSError:
        logo_bytes = 0
    return {
        "assistants": hub_kit.assistants(paths, [(k, lab) for k, lab, _f in HOSTS]),
        "copies": hub_kit.copies(hosts),
        "version": version,
        "home": paths.home,
        "texts": texts,
        "hashes": hashes,
        "paths": files,
        "settings": settings,
        "themes": [{"name": n, "title": i["meta"].get("title") or n, "source": i["source"], "description": i["meta"].get("description") or ""}
                   for n, i in listed.items()],
        "theme_edits": hub_theme.theme_edits(paths.home, chosen),
        "symbols": symbol_catalog(),
        "brand": {"folder": hub_theme.brand_dir(paths.home), "themes_folder": hub_theme.user_themes_dir(paths.home),
                  "logo": logo_path, "bytes": logo_bytes},
        "settings_exists": hub_text is not None,
        "hosts": hosts,
        "models": model_lists(),
        "os": os_name(),
        "tokens": token_choices(),
        "projects": project_entries(proj_text),
        "retention": retention_days(read_text(paths.claude_settings)),
        "claude_settings_exists": os.path.isfile(paths.claude_settings),
        "languages": {"interface": interface_code(paths, settings), "records": personal_language(paths, "Records language") or "en"},
        "live": project_live(paths),
        "integrity": integrity,
        "setup": hub_kit.setup(paths),
    }


def state_hosts(paths):
    """Return one record per enabled assistant: its file, PERSONALIZE values, instruction items and kit texts."""
    hosts = []
    for k, lab, path in paths.enabled_hosts():
        text = read_text(path) or ""
        p = personalize_values(text)
        default_text = read_text(os.path.join(paths.defaults_dir, default_global_name(k))) if paths.defaults_dir else None
        ver = re.search(r"^Kit version\s+(\S+)", text, re.M)
        hosts.append({"key": k, "label": lab, "file": path, "id": "global:" + k, "you": you_values(p),
                      "assistant": assistant_values(k, p), "review": review_value(p),
                      "review_count": review_count.parse_review(p.get("Decision review"))[0],
                      "lesson_count": review_count.parse_lessons(p.get("Lesson compaction")),
                      "version": ver.group(1) if ver else "",
                      "items": instruction_items(text, default_text), "has_defaults": bool(default_text), "kit": hub_kit.items(paths, k, p),
                      "language": p.get("Language") or "", "records_language": p.get("Records language") or "",
                      "own_skills": own_skills(paths, k)})
    return hosts


OWN_SKILL = re.compile(r"^[a-z0-9][a-z0-9-]{1,39}$")


def kit_skill_names(paths):
    root = hub_kit.kit_root(paths)
    try:
        return set(os.listdir(os.path.join(root, "skills"))) if root else set()
    except OSError:
        return set()


def own_skills(paths, host):
    """Return [{"name", "path", "text"}] for the skills in one assistant's skills folder that the kit did not ship."""
    folder, kit = hub_kit.skills_dir(paths, host), kit_skill_names(paths)
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for n in names:
        path = os.path.join(folder, n, "SKILL.md")
        if n not in kit and OWN_SKILL.match(n) and os.path.isfile(path):
            out.append({"name": n, "path": path, "text": read_text(path) or ""})
    return out


def skill_text(name, when, steps):
    """Return the SKILL.md of an own skill: the front matter every assistant reads, then the steps as written."""
    when = " ".join(str(when or "").split())[:300]
    steps = str(steps or "").replace("\r\n", "\n").strip()[:20000]
    return "---\nname: %s\ndescription: %s\n---\n\n# %s\n\n%s\n" % (name, when.replace("\n", " "), name, steps)


def open_folder(path):
    """Open a folder in the system's file manager, beside the email draft the page opened."""
    try:
        if os.name == "nt":
            os.startfile(path)  # noqa: S606  a folder the service just made inside ~/.builder
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        pass


MODELS_DIR = Path(__file__).resolve().parent / "models"


def os_name():
    """Return the operating system and its version as the feedback email names it.

    Windows 11, macOS 15 or Linux with its distribution when known (Linux (Ubuntu 24.04)); "unknown" when Python
    cannot tell."""
    system = platform.system()
    if system == "Windows":
        return ("Windows " + platform.release()).strip()
    if system == "Darwin":
        return ("macOS " + (platform.mac_ver()[0] or "").split(".")[0]).strip()
    if system == "Linux":
        # Python before 3.10 has no freedesktop_os_release, and a system without an os-release file raises OSError.
        try:
            info = platform.freedesktop_os_release()
        except (OSError, AttributeError):
            return "Linux"
        name = " ".join(v for v in (info.get("NAME", ""), info.get("VERSION_ID", "")) if v)
        return "Linux (%s)" % name if name else "Linux"
    return system or "unknown"


PLAN_TIERS = ("base", "high")


def model_lists():
    """Return what Settings > Assistants offers per host, read from the kit's models/ folder.

    Each host maps to {"families": [{id, name}] from the top model down, "plans": [{name, label, tier, aliases, access}], "recommend":
    {role: {tier: [family id]}}}, with roles as in ROLES and tiers as in PLAN_TIERS. A host whose file is missing or
    malformed, including a recommendation naming a family the file does not list, offers nothing."""
    out = {}
    for host, _lab, _f in HOSTS:
        # Keep plan and family choices shared between the Grok Build desktop app and terminal.
        if host == "grok-desktop":
            continue
        try:
            data = json.loads((MODELS_DIR / (host + ".json")).read_text(encoding="utf-8"))
            fams = [{"id": str(f["id"]), "name": str(f["name"])} for f in data.get("families") or []]
            # Keep aliases so saved names still select the same plan. A plan with access "none" cannot run the
            # kit. "limited" means the assistant has a small allowance, and an absent value means included.
            plans = [{"name": str(p["name"]), "label": str(p.get("label") or p["name"]), "tier": str(p["tier"]),
                      "aliases": [str(a) for a in p.get("aliases") or []], "access": str(p.get("access") or "")}
                     for p in data.get("plans") or []]
            if any(p["access"] not in ("", "none", "limited") for p in plans):
                raise ValueError(host)
            ids = {f["id"] for f in fams}
            rec = {}
            for role, tiers in (data.get("recommend") or {}).items():
                rec[str(role)] = {t: [str(i) for i in tiers.get(t) or []] for t in PLAN_TIERS}
            if any(p["tier"] not in PLAN_TIERS for p in plans) or any(i not in ids for r in rec.values() for v in r.values() for i in v):
                raise ValueError(host)
            out[host] = {"families": fams, "plans": plans, "recommend": rec}
            apart = data.get("billed_apart")
            if isinstance(apart, dict) and apart.get("plan") and apart.get("models"):
                # Paid extras can describe a plan but cannot be selected as model families.
                out[host]["billed_apart"] = {"plan": str(apart["plan"]), "models": str(apart["models"])}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            out[host] = {"families": [], "plans": [], "recommend": {}}
    return out


_TOKEN_CHOICES = {}


def _contrast_partners():
    """Return {token: (partner token, least ratio)} from the theme check's contrast pairs.

    A text colour prefers the page surface. A surface prefers the first text colour measured on it."""
    best = {}
    for fg, bg, least, _under in hub_theme.CONTRAST_PAIRS:
        cur = best.get(fg)
        if cur is None or bg == "--kh-surface-page":
            best[fg] = (bg, least)
        if bg not in best:
            best[bg] = (fg, least)
    return best


def token_choices():
    """Return [[token, group, meaning, kind, scope, partner, least]] for every semantic and component token.

    group is the area of the page ("Header"); kind says which control edits the value: "colour", "length", "font"
    or "text". scope is "all" when the theme sets the token once for both modes, else "mode". partner and least
    are the contrast check's other colour and the ratio it wants, or "" and 0 when the token has no pair. The
    base ramps are left out, since changing one moves many parts at once."""
    blocks, docs = hub_theme.kit_default()
    key = id(docs)
    if _TOKEN_CHOICES.get("key") == key:
        return _TOKEN_CHOICES["value"]
    tokens = hub_theme.tokens_of(blocks)
    try:
        values = hub_theme.resolve(tokens, "light")
    except hub_theme.ThemeError:
        values = {}
    partners = _contrast_partners()
    out = []
    for name, (group, meaning) in docs.items():
        if not group.startswith(("Semantic", "Component")):
            continue
        v = values.get(name, "")
        if hub_theme.parse_color(v) is not None:
            kind = "colour"
        elif name.endswith("-family"):
            kind = "font"
        else:
            try:
                hub_theme.length_px(v, values, 15)
                kind = "length"
            except (ValueError, ZeroDivisionError):
                kind = "text"
        scope = "all" if "all" in tokens.get(name, {}) else "mode"
        partner, least = partners.get(name, ("", 0))
        out.append([name, group.split(":", 1)[-1].strip(), meaning, kind, scope, partner, least])
    _TOKEN_CHOICES.update(key=key, value=out)
    return out


_SYMBOLS = None


def symbol_catalog():
    """Return bundled symbols as [{id, name, svg}], or [] if the set is missing.

    The bundled drawings pass sanitize_svg and need no network requests. Cache them for reuse.
    """
    global _SYMBOLS
    if _SYMBOLS is None:
        path = Path(__file__).resolve().parent / "symbols" / "feather" / "symbols.json"
        try:
            _SYMBOLS = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _SYMBOLS = []
    return _SYMBOLS


def _same(a, b):
    return " ".join((a or "").split()) == " ".join((b or "").split())


def _kit_rest(fid):
    """Return the part of a kit file id after its assistant ("skill:checkpoint"), or "" for a text that is never
    shared: an assistant's own hook entries and role files, which each speak that assistant's dialect."""
    parts = str(fid).split(":", 2)
    if len(parts) < 3 or parts[0] != "kit" or parts[2] == "hooks" or parts[2].startswith("role:"):
        return ""
    return parts[2]


def mark_shared(hosts):
    """Give every instruction and kit text of each assistant in hosts (as state() builds them) "hosts": the enabled
    assistants that hold the same text, and "differs": whether their copies differ from each other.

    A paragraph of the global files is the same text when every copy's kit default is the same; a paragraph the kit
    words differently per assistant, or one the user added to one file, belongs to that assistant only."""
    core, kit = {}, {}
    for h in hosts:
        for it in h["items"]:
            core.setdefault(it["key"], []).append((h["key"], it))
        for it in h["kit"]:
            rest = _kit_rest(it["file"])
            if rest:
                kit.setdefault((rest, it["key"]), []).append((h["key"], it))
    for group in core.values():
        for host, it in group:
            same = [(k, o) for k, o in group if it["default"] and _same(o["default"], it["default"])] or [(host, it)]
            it["hosts"] = [k for k, _o in same]
            it["differs"] = any(not _same(o["text"] or o["default"], it["text"] or it["default"]) for _k, o in same)
    for group in kit.values():
        for _host, it in group:
            it["hosts"] = [k for k, _o in group]
            it["differs"] = any(not _same(o["text"], it["text"]) for _k, o in group)
    for h in hosts:
        for it in h["kit"]:
            it.setdefault("hosts", [h["key"]])
            it.setdefault("differs", False)


def shared_targets(paths, change, files):
    """Return the file ids one instruction or kit text change writes: the same text in every enabled assistant's copy,
    or only the named file for an assistant's own text (see mark_shared). With "only": true in the change, only the
    named assistant's copy is written, as the edit view's Restore kit version of one column does. Two assistants that
    share one file (Codex and Grok Build share ~/.agents/skills) get it written once."""
    if change.get("kind") == "item":
        host = change.get("host")
        named = "global:%s" % host
        targets = [named]
        if not change.get("only"):
            st_hosts = state_hosts(paths)
            mark_shared(st_hosts)
            key = change.get("key") or ""
            h = next((x for x in st_hosts if x["key"] == host), None)
            it = next((x for x in h["items"] if x["key"] == key), None) if h else None
            targets = ["global:" + k for k in it["hosts"]] if it else targets
    else:
        fid, key = str(change.get("file") or ""), str(change.get("key") or "")
        rest = _kit_rest(fid)
        named = fid
        targets = [fid]
        if rest and not change.get("only"):
            st_hosts = state_hosts(paths)
            out = [f for f in ("kit:%s:%s" % (h["key"], rest) for h in st_hosts) if f in files and any(
                x["file"] == f and x["key"] == key for hh in st_hosts for x in hh["kit"])]
            targets = out if fid in out else targets
    # The named file stays first, so a shared file is written under the id the page sent.
    seen, out = set(), []
    for t in sorted(targets, key=lambda t: t != named):
        real = os.path.normcase(os.path.realpath(files[t])) if t in files else t
        if real not in seen:
            seen.add(real)
            out.append(t)
    return out


def project_live(paths):
    """Return {page key: {"answered": [answer keys], "utility": [{"kind", "title"}]}} for each writable project.

    The page was built at the last render; this tells it which questions were answered and which utility tasks were
    added since, so it can show them without another render."""
    answers = given_answers(parse_answers(read_text(paths.answers)))
    out = {}
    for key, proj in paths.project_list().items():
        pid = proj.get("pid") or key
        try:
            utility = paths.projects_access.open_utility(proj, read_text(proj["status"]) or "")
        except (OSError, ValueError):
            utility = []
        out[key] = {"answered": [answer_key(a["asked"], a["question"]) for a in answers if a["project"] == pid],
                    "choices": {answer_key(a["asked"], a["question"]): a.get("choice") or "" for a in answers if a["project"] == pid},
                    "utility": utility}
    return out


class Refused(Exception):
    """A change the service will not make. status is the HTTP status the page receives."""

    def __init__(self, message, status=400, key=None, args=None, **extra):
        super().__init__(message)
        self.status = status
        self.extra = extra
        # The page shows the interface string `key` with args when it has one, else the English message.
        if key:
            self.extra.update(key=key, args=args or {})


def _project(paths, change):
    key = str(change.get("project") or "")
    proj = paths.project_list().get(key)
    if not proj:
        raise Refused("The hub has no registered project %s it may write to." % key, 404, key="no project", args={"id": key})
    return key, proj


def plan_project_change(paths, change, info):
    """Plan an answer, the undo of one, or a utility task for one registered project (see plan_change)."""
    access = paths.projects_access
    key, proj = _project(paths, change)
    kind = change.get("kind")
    if kind == "answer":
        choice, comment = str(change.get("choice") or "").strip(), " ".join(str(change.get("comment") or "").split())[:2000]
        if not choice and not comment:
            raise Refused("Choose an option or write an answer first.", key="answer empty")
        question, today = change.get("question") or {}, datetime.now().strftime("%Y-%m-%d")
        try:
            new_text, record = access.answer(proj, read_text(proj["decisions"]) or "", question, choice, comment, today)
        except Stale as exc:
            raise Refused(str(exc), 409)
        except ValueError as exc:
            raise Refused(str(exc), 400)
        record["project"] = proj.get("pid") or key
        # The writer refuses a record that changed since this read, so the text written is exactly new_text.
        record["record"] = text_hash(new_text)
        info["answer"] = {k: record.get(k) for k in ("key", "choice", "comment", "question", "asked")}
        # hub-answers.md is written first: an answer listed there without its entry asks for nothing, while an entry
        # without its line is treated as unconfirmed, so a failure between the two writes is safe either way.
        return {"answers": lambda old: append_answer(old, today, record),
                "decisions:" + key: lambda old: access.answer(proj, old or "", question, choice, comment, today)[0]}
    if kind == "undo":
        akey, pid, today = str(change.get("akey") or ""), proj.get("pid") or key, datetime.now().strftime("%Y-%m-%d")
        rec = next((a for a in reversed(given_answers(parse_answers(read_text(paths.answers))))
                    if a["project"] == pid and answer_key(a["asked"], a["question"]) == akey), None)
        if rec is None:
            raise Refused("This answer is not listed in hub-answers.md, so there is nothing to undo.", 409, key="undo none")
        try:
            _new, how = access.undo(proj, read_text(proj["decisions"]), rec, today)
        except ValueError as exc:
            raise Refused(str(exc), 400)
        info["undo"] = {"key": akey, "how": how}
        # The undone line goes first for the same reason as an answer's line: without its record change it only
        # leaves the question open, which is what the user asked for.
        return {"answers": lambda old: append_answer(old, today, rec, undone=True),
                "decisions:" + key: lambda old: access.undo(proj, old, rec, today)[0]}
    task = str(change.get("task") or "")
    if task not in UTILITY_TASKS:
        raise Refused("Unknown task kind: %s" % task)
    try:
        new, title = access.utility(proj, read_text(proj["status"]), task)
    except ValueError as exc:
        raise Refused(str(exc), 400)
    info["utility"] = {"kind": task, "title": title, "added": new is not None}
    if new is None:
        return {}
    return {"status:" + key: lambda old: access.utility(proj, old, task)[0] or old}


# The closing lines of install.py verify, clean and with differences; the words come from cmd_verify there.
CHECK_CLEAN = re.compile(r"^All (\d+) installed files match what you approved", re.M)
CHECK_DIFFERS = re.compile(r"^(\d+) file\(s\) match, (\d+) problem\(s\)\.", re.M)


def check_summary(output):
    """Return what Check the setup checked, read from install.py verify's own report, or None for another report.

    The result is {"checked": files checked, "differ": how many differ, "problems": the installer's line for each}."""
    output = str(output or "")
    m = CHECK_CLEAN.search(output)
    if m:
        return {"checked": int(m.group(1)), "differ": 0, "problems": []}
    m = CHECK_DIFFERS.search(output)
    if not m:
        return None
    problems = [l.strip() for l in output[:m.start()].splitlines() if l.strip()]
    return {"checked": int(m.group(1)) + int(m.group(2)), "differ": int(m.group(2)), "problems": problems}


def installer_request(paths, change, info):
    """Run install.py for a Kit setup request: one plan choice, Apply or Verify. The installer writes its own files.

    It runs from the folder that holds the kit's copies, against this hub's home and assistant folders. info receives
    {"installer": {action, code, output}}, and for Verify also "check", the check_summary of the output. Raises Refused 501 without an installer, 400 for a malformed request, and
    409 with the installer's own words when it refuses or verify finds differences."""
    root = hub_kit.kit_root(paths)
    script = os.path.join(root, hub_kit.INSTALLER_NAME) if root else ""
    if not script or not os.path.isfile(script):
        raise Refused("Planning and applying an install, update or project upgrade arrive with the installer.", 501, key="installer not ready")
    if change.get("kind") == "plan-choice":
        cid, choice = str(change.get("id") or ""), str(change.get("choice") or "")
        if not re.fullmatch(r"a\d{1,5}", cid) or choice not in hub_kit.PLAN_CHOICES:
            raise Refused("A plan choice names an action such as a3 and one of mine, kit or merge.", 400)
        args = ["choose", cid, choice]
    elif change.get("action") in ("apply", "verify"):
        args = [change["action"]]
    else:
        raise Refused("Kit setup can apply the plan or verify the install.", 400)
    cmd = [sys.executable, "-B", script, "--home", paths.home, "--claude-dir", paths.host_home("claude"),
           "--codex-dir", paths.host_home("codex"), "--gemini-dir", paths.host_home("antigravity"),
           "--grok-dir", paths.host_home("grok"), "--cursor-dir", paths.host_home("grok-desktop")] + args
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    except (OSError, subprocess.SubprocessError) as exc:
        raise Refused("The installer could not run: %s" % exc, 500)
    output = (res.stdout + res.stderr).strip()[-20000:]
    info["installer"] = {"action": args[0], "code": res.returncode, "output": output}
    if args[0] == "verify":
        info["installer"]["check"] = check_summary(output)
    if res.returncode != 0:
        # No interface key: the page then shows the installer's own words, which say what to do.
        raise Refused(output or "The installer stopped without saying why.", 409, installer=info["installer"])


def answer_file_text(paths, old, label, value):
    """Return install-answers.md with one answer line set. A missing file starts from the installer's full template,
    because a short file fails the installer's completeness check on the next update."""
    if old is None:
        mod = hub_kit.installer(paths)
        if mod is not None and hasattr(mod, "answers_template"):
            kit = hub_kit.installer_kit(paths, mod)
            values, notes = mod.installed_answers(hub_kit.installer_profile(paths, mod), kit) if kit else ({}, ())
            old = mod.answers_template(values, None, notes)
    if not old:
        old = "# Builder Kit answers\n\n"
    eol = "\r\n" if "\r\n" in old else "\n"
    line = "- %s: %s" % (label, value)
    new, n = re.subn(r"(?m)^- %s:[^\r\n]*" % re.escape(label), lambda _m: line, old, count=1)
    if n:
        return new
    why = ""
    mod = hub_kit.installer(paths)
    if mod is not None and hasattr(mod, "FIELDS"):
        why = next((w for k, _d, w in mod.FIELDS if k == label), "")
    extra = line + eol
    if why:
        extra += "  Why: " + why + eol
    return old.rstrip("\r\n") + eol + extra


SAME_LANGUAGE = ("", "same", "same as language")


def _language_answers(paths, old, code, records):
    """Return install-answers.md with Language set to code. An answer of `same as Language` would move the records
    to code at the next update, so records, the records language the owner sees now, is written out instead."""
    text = answer_file_text(paths, old, "Language", code)
    m = re.search(r"(?m)^- Records language:[ \t]*([^\r\n]*)", text)
    if records and records != code and (m is None or m.group(1).strip().lower() in SAME_LANGUAGE):
        text = answer_file_text(paths, text, "Records language", records)
    return text


def _names_host(paths, name, hosts):
    """True when an answer entry's assistant name is one of hosts, read as the installer reads it (host_from_word),
    so a short name such as `Claude` counts as Claude Code."""
    mod = hub_kit.installer(paths)
    if mod is not None and hasattr(mod, "host_from_word") and mod.host_from_word(name) in hosts:
        return True
    return name.strip().casefold() in {n.casefold() for host in hosts for n in _plan_names(host)}


def _update_assistant_answer(paths, old, hosts, field, value):
    if field == "roles":
        for host in hosts:
            label = stored_label(host)
            _label, line = assistant_lines(host, field, value)
            old = answer_file_text(paths, old, "Role models " + label, line[len(label) + 2:-1])
        return old
    label = "Plans" if field == "plan" else "Helpers by assistant"
    match = re.search(r"(?m)^- %s:[ \t]*([^\r\n]*)" % re.escape(label), old or "")
    previous = match.group(1).split(";") if match else []
    entries = [part.strip() for part in previous if "=" in part and not _names_host(paths, part.split("=", 1)[0], hosts)]
    for host in hosts:
        if field == "plan":
            entries.append(assistant_lines(host, field, value)[1])
        else:
            option = "work solo" if value == "solo" else "orchestrator with helpers"
            entries.append("%s=%s" % (stored_label(host), option))
    return answer_file_text(paths, old, label, "; ".join(entries))


def _preference_counts(text):
    """(review count, mode, lesson count) of one global file. A missing line means 10 and a blind reviewer."""
    p = personalize_values(text or "")
    n, mode = review_count.parse_review(p.get("Decision review"))
    return n, mode, review_count.parse_lessons(p.get("Lesson compaction"))


def plan_change(paths, change, info=None):
    """Return {file id: function(old text) -> new text} for one change from the panel, or raise Refused.

    info, when given, receives what the page needs to show the result of an answer or a utility task."""
    info = {} if info is None else info
    if change.get("kind") in ("answer", "undo", "utility"):
        return plan_project_change(paths, change, info)
    files = paths.files()
    kind = change.get("kind")

    def host_ids(sel):
        ids = ["global:" + k for k, _l, _p in paths.enabled_hosts()]
        if sel in (None, "all"):
            return ids
        want = ["global:" + h for h in (sel if isinstance(sel, list) else [sel])]
        bad = [w for w in want if w not in ids]
        if bad:
            names = ", ".join(b.split(":", 1)[1] for b in bad)
            raise Refused("No enabled assistant file for %s." % names, key="no assistant file", args={"host": names})
        return want

    if kind == "hub":
        values = change.get("values") or []
        if not values:
            raise Refused("Nothing to change.")
        if not isinstance(values, list) or not all(isinstance(row, (list, tuple)) and len(row) == 3 and
                                                   isinstance(row[0], str) and isinstance(row[1], str) for row in values):
            raise Refused("Each setting needs a section, a label and a value.")
        for sec, lab, v in values:
            fields = {l.lower(): c for l, _d, c in HUB_FIELDS.get(sec, [])}
            if lab.lower() not in fields or not _valid(fields[lab.lower()], str(v)):
                raise Refused("%s: %s is not a valid value for %s." % (sec, v, lab), key="invalid value",
                              args={"section": str(sec), "value": str(v), "label": str(lab)})

        def fn(old):
            text = old if old is not None else default_settings_text()
            for sec, lab, v in values:
                text = set_section_value(text, sec, lab, str(v))
            ap = parse_hub_settings(text)["Appearance"]
            if ap["Show logo"] == "no" and ap["Show name"] == "no":
                raise ValueError("The header shows the logo, the name or both; one of them stays on.")
            return text
        return {"hub": fn}
    if kind == "token":
        mode, token = str(change.get("mode") or "all").lower(), str(change.get("token") or "")
        value = change.get("value")
        known = hub_theme.tokens_of(hub_theme.kit_default()[0])
        if mode not in ("all",) + hub_theme.MODES or token not in known:
            raise Refused("%s is not a design token of the kit." % token, key="invalid token", args={"token": token})
        if value not in (None, "") and not hub_theme.value_ok(str(value), token):
            raise Refused("%s is not an allowed value for %s." % (value, token), key="invalid token value", args={"token": token, "value": str(value)})
        label = token if mode == "all" else "%s %s" % (mode, token)
        new = None if value in (None, "") else str(value).strip()
        return {"hub": lambda old: set_section_value(old if old is not None else default_settings_text(), TOKEN_OVERRIDES, label, new)}
    if kind == "tokens-clear":
        return {"hub": lambda old: clear_section_lists(old if old is not None else default_settings_text(), TOKEN_OVERRIDES)}
    if kind == "cache":
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"hub": lambda old: set_section_value(old if old is not None else default_settings_text(), "Data and privacy", "Clear token cache", stamp)}
    if kind == "you":
        field = change.get("field")
        answer = " ".join(str(change.get("value") or "").split())
        if field == "name" and not answer:
            raise Refused("Enter the name your assistants should use.")
        label, value = you_line(field, answer)
        plan = {fid: (lambda old: set_personalize(old or "", label, value)) for fid in host_ids(change.get("hosts"))}
        plan["install-answers"] = lambda old: answer_file_text(paths, old, field.capitalize(), answer)
        return plan
    if kind == "assistant":
        host = change.get("host")
        if "global:%s" % host not in files:
            raise Refused("No enabled assistant file for %s." % host, key="no assistant file", args={"host": str(host)})
        field, answer = change.get("field"), change.get("value")
        label, value = assistant_lines(host, field, answer)
        hosts = [host]
        plan = {"global:" + host: lambda old, l=label, v=value: set_personalize(old or "", l, v)}
        # One Grok Build plan or role choice writes both surfaces, so the rule and the terminal file do not drift.
        other = {"grok": "grok-desktop", "grok-desktop": "grok"}.get(host)
        if other:
            hosts.append(other)
            if "global:%s" % other in files:
                other_label, other_value = assistant_lines(other, field, answer)
                plan["global:" + other] = lambda old, l=other_label, v=other_value: set_personalize(old or "", l, v)
        plan["install-answers"] = lambda old: _update_assistant_answer(paths, old, hosts, field, answer)
        return plan
    if kind in ("review", "review-count", "lessons-count"):
        ids = host_ids(change.get("hosts"))
        current = read_text(files.get(ids[0])) if ids else ""
        n, mode, lessons = _preference_counts(current)
        if kind == "review":
            mode = "self" if change.get("value") == "self" else "blind"
            label, written = "Decision review", review_count.review_text(n, mode)
        elif kind == "review-count":
            got = review_count.accept_count(change.get("value"))
            if got is None:
                raise Refused("Enter a whole number from 3 to 50.", key="count whole")
            label, written = "Decision review", review_count.review_text(got, mode)
        else:
            got = review_count.accept_count(change.get("value"))
            if got is None:
                raise Refused("Enter a whole number from 3 to 50.", key="count whole")
            label, written = "Lesson compaction", review_count.lesson_text(got)
        plan = {fid: (lambda old, l=label, v=written: set_personalize(old or "", l, v)) for fid in ids}
        plan["install-answers"] = lambda old, l=label, v=written: answer_file_text(paths, old, l, v)
        return plan
    if kind == "item":
        host = change.get("host")
        fid = "global:%s" % host
        if fid not in files:
            raise Refused("No enabled assistant file for %s." % host, key="no assistant file", args={"host": str(host)})
        key = change.get("key") or ""
        text = read_text(files[fid]) or ""
        default_text = read_text(os.path.join(paths.defaults_dir, default_global_name(host))) if paths.defaults_dir else None
        item = next((it for it in instruction_items(text, default_text) if it["key"] == key), None)
        if item is None:
            raise Refused("No instruction named '%s' in %s." % (key, files[fid]), 404)
        new = item["default"] if change.get("reset") else str(change.get("text") or "")
        if change.get("reset") and not item["default"]:
            raise Refused("The kit has no default for this instruction.")
        if item["rail"] and not change.get("confirm"):
            raise Refused("This instruction is %s. Confirm the change first." % RAIL_TEXT[item["rail"]], 428, rail=item["rail"],
                          key="confirm rail first", args={"rail": item["rail"]})
        plan = {}
        for target in shared_targets(paths, change, files):
            t_host = target.split(":", 1)[1]
            t_default = read_text(os.path.join(paths.defaults_dir, default_global_name(t_host))) if paths.defaults_dir else None
            plan[target] = (lambda old, d=t_default: set_paragraph(old or "", key, new, d))
        return plan
    if kind == "own-paragraph":
        text = str(change.get("text") or "").replace("\r\n", "\n").strip()
        if not text or len(text) > 4000 or "<!--" in text:
            raise Refused("Write the instruction as one paragraph of plain text, at most 4000 characters.", key="own paragraph rule")
        return {fid: (lambda old: (old or "").rstrip("\n") + "\n\n" + text + "\n") for fid in host_ids("all")}
    if kind == "kit":
        plan = {}
        for target in shared_targets(paths, change, files):
            try:
                fid, fn = hub_kit.plan_change(paths, dict(change, file=target), personalize_values)
            except hub_kit.Refusal as exc:
                raise Refused(str(exc), exc.status, key=exc.key, args=exc.args, **exc.extra)
            plan[fid] = fn
        return plan
    # Writer.apply carries out a repair itself, because the installer writes the file and its approval together.
    if kind == "repair":
        if hub_kit.installer(paths) is None:
            raise Refused("Repairs are saved once change tracking is installed.", 501, key="repair not ready")
        return {}
    if kind in ("setup", "plan-choice"):
        installer_request(paths, change, info)
        return {}
    if kind in ("language", "records-language", "project-language"):
        code = str(change.get("value") or "").lower()
        if code not in paths.languages:
            raise Refused("No language pack is installed for %s." % code, key="no pack", args={"code": code})
        if kind == "project-language":
            pid = str(change.get("project") or "")
            if not PROJECT_ID.match(pid):
                raise Refused("%s is not a Project id." % pid, key="bad project id", args={"id": pid})
            # A request only: the assistant renames and translates the project's records at its next session there.
            return {"hub": lambda old: set_section_value(old if old is not None else default_settings_text(), PROJECT_LANGUAGES, pid, code)}
        label, value = language_line(kind, paths.languages[code], code)
        plan = {fid: (lambda old, l=label, v=value: set_personalize(old or "", l, v)) for fid in host_ids(change.get("hosts"))}
        if kind == "language":
            records = personal_language(paths, "Records language") or personal_language(paths, "Language")
            plan["install-answers"] = lambda old: _language_answers(paths, old, code, records)
            plan["hub"] = lambda old: set_section_value(old if old is not None else default_settings_text(), "Appearance", "Interface language", code)
        else:
            plan["install-answers"] = lambda old: answer_file_text(paths, old, label, code)
        return plan
    if kind == "project":
        folder, hidden = change.get("folder") or "", bool(change.get("hidden"))
        return {"projects": lambda old: set_project_hidden(old or "", folder, hidden)}
    if kind == "retention":
        days = change.get("days")
        n = int(days) if type(days) is int or (isinstance(days, str) and days.strip().isdecimal()) else None
        # Claude Code deletes chats older than the number the next time it starts, so a slip of the keyboard must not
        # reach the file: below Claude Code's own default the page asks first and says so in the request.
        if n is not None and n < RETENTION_SAFE and change.get("confirmed") is not True:
            raise Refused("Chats older than %d days are deleted the next time Claude Code starts; confirm the number "
                          "first." % n, key="retention confirm", args={"n": n})
        return {"claude-settings": lambda old: set_retention(old, days)}
    raise Refused("Unknown change: %s" % kind)


def backup_name(home, path):
    """Return where a backup of path goes inside a session's backup folder: its path relative to home, or for a file
    outside home, outside/<drive>/<its full path>."""
    full = os.path.abspath(path)
    try:
        rel = os.path.relpath(full, os.path.abspath(home))
    except ValueError:
        # Windows gives no relative path between two drives.
        rel = os.pardir
    if rel == os.pardir or rel.startswith(os.pardir + os.sep):
        drive, rest = os.path.splitdrive(full)
        rel = os.path.join("outside", re.sub(r"[^A-Za-z0-9]+", "-", drive).strip("-") or "root", rest.lstrip("\\/"))
    return rel


class Writer:
    """Applies changes to the allowed files: each file is backed up before its first change in this session,
    re-read just before writing, refused when it changed since the page read it, and written atomically."""

    def __init__(self, paths):
        self.paths = paths
        self.stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.backed = set()
        self.lock = threading.Lock()
        # Keep the folder opener replaceable so tests can record feedback actions without opening a window.
        self.opener = None

    def backup(self, path):
        """Copy path into this session's backup folder before its first change in the session.

        The copy keeps the file's place under the home folder (backup_name), so two files of one name never share a
        copy, and a copy already in the folder is never overwritten: a clash gets a number."""
        key = os.path.normcase(os.path.abspath(path))
        if key in self.backed or not os.path.isfile(path):
            return
        target = os.path.join(self.paths.builder, "backups", self.stamp, backup_name(self.paths.home, path))
        stem, ext = os.path.splitext(target)
        number = 2
        while os.path.lexists(target):
            target = "%s-%d%s" % (stem, number, ext)
            number += 1
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(path, target)
        self.backed.add(key)

    def apply(self, change, base, info=None):
        """Apply one change; base maps each file id to the hash the page read. Returns {file id: new hash}.

        Multi-file edits roll back completed writes if a later file changes
        or cannot be saved. info receives any result details for the page."""
        with self.lock:
            if change.get("kind") == "repair":
                return self.repair(change, base, {} if info is None else info)
            if change.get("kind") == "logo":
                return self.logo(change, base, {} if info is None else info)
            if change.get("kind") in ("theme-create", "theme-rename", "theme-delete", "theme-token", "theme-reset"):
                return self.theme(change, base, {} if info is None else info)
            if change.get("kind") == "own-skill":
                return self.own_skill(change, {} if info is None else info)
            if change.get("kind") == "feedback-images":
                return self.feedback_images(change, {} if info is None else info)
            if change.get("kind") in hub_kit.ASSISTANT_CHANGES:
                return self.assistant(change, {} if info is None else info)
            plan = plan_change(self.paths, change, info)
            files = self.paths.files()
            allowed = {os.path.normcase(os.path.realpath(p)) for p in files.values()}
            news = {}
            for fid, fn in plan.items():
                path = files.get(fid)
                if path is None or os.path.normcase(os.path.realpath(path)) not in allowed:
                    raise Refused("The service does not write %s." % fid, 403)
                root = self.paths.project_root_of(fid)
                if fid.partition(":")[0] in PROJECT_RECORDS and (root is None or not inside_root(path, root)):
                    raise Refused("%s is not inside its project folder, or a link leads to it, so it was left unchanged." % path, 403,
                                  key="outside project", args={"file": path})
                seen = (base or {}).get(fid)
                if seen is None:
                    raise Refused("The page did not say which version of %s it read." % path, 400)
                try:
                    with open(path, "rb") as f:
                        original = f.read()
                except FileNotFoundError:
                    original = None
                now = hashlib.sha256(original).hexdigest()[:24] if original is not None else ABSENT
                if now != seen:
                    raise self._file_changed(fid, path)
                try:
                    old = original.decode("utf-8") if original is not None else None
                    news[fid] = (path, fn(old), old, original)
                except Stale as exc:
                    raise Refused(str(exc), 409)
                except hub_kit.Refusal as exc:
                    raise Refused(str(exc), exc.status, key=exc.key, args=exc.args, **exc.extra)
                except ValueError as exc:
                    raise Refused(str(exc), 400)
            pending = {fid: edit for fid, edit in news.items() if edit[1] != edit[2]}
            for fid, (path, _text, _old, _original) in pending.items():
                self.backup(path)
            written = []
            try:
                for fid, (path, text, _old, original) in pending.items():
                    if file_hash(path) != base[fid]:
                        raise self._file_changed(fid, path)
                    atomic_write_text(path, text)
                    written.append((path, original, hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]))
            except (OSError, Refused, ValueError) as exc:
                self._undo_writes(written, exc)
                raise
            for fid, (path, text, old, _original) in pending.items():
                hub_kit.record_write(self.paths, path, old, text, plan[fid])
                if change.get("kind") == "own-paragraph":
                    hub_kit.record_yours(self.paths, path, paragraph=str(change.get("text") or "").replace("\r\n", "\n").strip())
            return {fid: file_hash(edit[0]) for fid, edit in news.items()}

    @staticmethod
    def _file_changed(fid, path):
        return Refused("%s changed since the page read it. Reload the settings and try again." % path, 409, file=fid,
                       key="file changed", args={"file": path})

    @staticmethod
    def _undo_writes(written, exc):
        failures = []
        for path, original, saved_hash in reversed(written):
            try:
                # An edit made after the hub's save belongs to the owner.
                if file_hash(path) != saved_hash:
                    failures.append(path)
                elif original is None:
                    os.unlink(path)
                else:
                    atomic_write_text(path, original)
            except OSError:
                failures.append(path)
        if failures:
            raise Refused("%s Could not roll back %s." % (exc, ", ".join(failures)), 500) from exc

    def own_skill(self, change, info):
        """Write, or delete with "delete": true, one of the owner's own skills in every enabled assistant's skills folder.

        A name is small letters, digits and hyphens and may not be a skill the kit ships. An existing skill is backed up
        before it changes. Raises Refused for a bad name or an empty skill."""
        name = str(change.get("name") or "")
        if not OWN_SKILL.match(name) or name in kit_skill_names(self.paths):
            raise Refused("A skill name uses small letters, digits and hyphens and is not one of the kit's skills.", key="own skill name rule")
        out = {}
        for host, _lab, _p in self.paths.enabled_hosts():
            folder = os.path.join(hub_kit.skills_dir(self.paths, host), name)
            path = os.path.join(folder, "SKILL.md")
            if os.path.isfile(path):
                self.backup(path)
            if change.get("delete"):
                if os.path.isfile(path):
                    os.remove(path)
                    try:
                        os.rmdir(folder)
                    except OSError:
                        pass
            else:
                if not str(change.get("steps") or "").strip():
                    raise Refused("Write the steps of the skill first.", key="own skill empty")
                atomic_write_text(path, skill_text(name, change.get("when"), change.get("steps")))
            hub_kit.record_yours(self.paths, path, removed=bool(change.get("delete")))
            out["skill:" + host] = file_hash(path)
        info["own_skill"] = {"name": name, "deleted": bool(change.get("delete"))}
        return out

    def assistant(self, change, info):
        """Detect an assistant, record where it is installed, or turn it on or off (see hub_kit.assistant_change).

        The installer backs up and writes the files itself and checks them first, so no file hash is asked for. info
        receives {"assistant": the installer's result}; the page reads the state again to show the new files."""
        try:
            info["assistant"] = hub_kit.assistant_change(self.paths, change)
        except hub_kit.Refusal as exc:
            raise Refused(str(exc), exc.status, key=exc.key, args=exc.args, **exc.extra)
        return {}

    def feedback_images(self, change, info):
        """Save feedback attachments in a separate folder for each email.

        A mailto: draft cannot carry attachments, so the owner attaches these from the folder. Only PNG, JPEG, GIF and
        WebP images are kept, each at most MAX_FEEDBACK_IMAGE bytes, known by their content. change["text"], given when the
        email was too long for an email link, is the whole email body, kept as message.txt (at most MAX_FEEDBACK_TEXT
        characters) to attach as well."""
        title = re.sub(r"[^a-z0-9]+", "-", str(change.get("title") or "feedback").lower()).strip("-")[:50] or "feedback"
        attachments = {}
        files = change.get("files") or []
        if not isinstance(files, list) or len(files) > MAX_FEEDBACK_IMAGES:
            raise Refused("Choose at most %d screenshots." % MAX_FEEDBACK_IMAGES)
        for f in files:
            try:
                data = base64.b64decode(str(f.get("data") or ""), validate=True)
            except (ValueError, binascii.Error, AttributeError):
                continue
            ext = image_ext(data)
            if len(data) > MAX_FEEDBACK_IMAGE:
                raise Refused("Each screenshot can be at most 5 MB.")
            if not ext:
                continue
            base_ = re.sub(r"[^A-Za-z0-9]+", "-", os.path.splitext(str(f.get("name") or "image"))[0]).strip("-")[:40] or "image"
            stem = base_.lower()
            name, number = "%s.%s" % (stem, ext), 2
            while name in attachments:
                name = "%s-%d.%s" % (stem, number, ext)
                number += 1
            attachments[name] = data
        text = change.get("text")
        if isinstance(text, str) and text.strip():
            attachments["message.txt"] = text[:MAX_FEEDBACK_TEXT].encode("utf-8")
        folder = ""
        if attachments:
            parent = os.path.join(self.paths.builder, "feedback")
            os.makedirs(parent, exist_ok=True)
            prefix = os.path.join(parent, "%s-%s" % (datetime.now().strftime("%Y-%m-%d"), title))
            folder, number = prefix, 2
            while True:
                try:
                    os.mkdir(folder)
                    break
                except FileExistsError:
                    folder = "%s-%d" % (prefix, number)
                    number += 1
            try:
                for name, data in attachments.items():
                    atomic_write_text(os.path.join(folder, name), data)
            except OSError:
                shutil.rmtree(folder, ignore_errors=True)
                raise
            (self.opener or open_folder)(folder)
        info["feedback"] = {"folder": folder, "files": list(attachments)}
        return {}

    def _hub_fresh(self, base):
        """Return hub-settings.md when it is still the version the page read, else raise Refused."""
        hub = self.paths.hub_settings
        if file_hash(hub) != (base or {}).get("hub"):
            raise Refused("%s changed since the page read it. Reload the settings and try again." % hub, 409, file="hub",
                          key="file changed", args={"file": hub})
        return hub

    def _set_theme_choice(self, hub, name):
        old = read_text(hub)
        new = set_section_value(old if old is not None else default_settings_text(), "Appearance", "Theme", name)
        if new != old:
            self.backup(hub)
            atomic_write_text(hub, new)

    def _theme_record(self, name):
        """Return the theme record the page stores: name, title, source and the overlay CSS."""
        home = self.paths.home
        settings = parse_hub_settings(read_text(self.paths.hub_settings) or "")
        listed = hub_theme.list_themes(home, settings.get("themes"))
        info_row = listed.get(name)
        if not info_row:
            return {"name": name}
        loaded = hub_theme.load(name, home, settings.get("themes"))
        base = hub_theme.tokens_of(hub_theme.kit_default()[0])
        meta = info_row.get("meta") or {}
        # The logo is the nearest one in the theme chain, the same markup the page was built with.
        logo, _why = _logo(loaded["logo"])
        return {"name": loaded["name"], "title": meta.get("title") or name, "source": info_row.get("source") or "",
                "description": meta.get("description") or "", "logo": logo,
                "css": hub_theme.css(hub_theme.diff(loaded["tokens"], base), overlay=True)}

    def logo(self, change, base, info):
        """Save the owner's logo into the brand folder and choose it, or remove it and go back to the theme's logo.

        change is {"kind": "logo", "data": base64 of the file} or {"kind": "logo", "remove": true}. The type is read
        from the bytes (hub_theme.logo_kind), never from the name. The page may send any size up to LOGO_CEILING;
        it shrinks a large photo first, and this ceiling is the last check so a huge upload is never stored.
        An SVG is cleaned (hub_theme.sanitize_svg), so a script or an outside link is not written. A raster is
        stored only when its bytes match a known kind, as logo.<ext>, and every other logo file is removed so the
        header has one logo. info receives {"logo": {"markup", "path", "bytes"}}."""
        hub = self._hub_fresh(base)
        folder = hub_theme.brand_dir(self.paths.home)
        if change.get("remove"):
            keep, content = None, None
        else:
            try:
                data = base64.b64decode(str(change.get("data") or ""), validate=True)
            except (ValueError, binascii.Error):
                raise Refused("The logo did not arrive as a file.", key="logo not a file")
            # Enforce the storage ceiling even for uploads that bypass the browser's image resizing.
            if len(data) > hub_theme.LOGO_CEILING:
                raise Refused("The logo is larger than %d KB." % (hub_theme.LOGO_CEILING // 1024), key="logo too large",
                              args={"kb": hub_theme.LOGO_CEILING // 1024})
            kind = hub_theme.logo_kind(data)
            if kind == "svg":
                try:
                    markup, _removed = hub_theme.sanitize_svg(data.decode("utf-8-sig"))
                except (UnicodeDecodeError, hub_theme.ThemeError):
                    raise Refused("A logo is an SVG, PNG, JPEG, WebP, GIF, AVIF or ICO image.", key="logo wrong type")
                keep, content = "logo.svg", markup if markup.endswith("\n") else markup + "\n"
            elif kind in hub_theme.LOGO_EXT:
                keep, content = "logo." + hub_theme.LOGO_EXT[kind], data
            else:
                raise Refused("A logo is an SVG, PNG, JPEG, WebP, GIF, AVIF or ICO image.", key="logo wrong type")
        old_hub = read_text(hub)
        new_hub = set_section_value(old_hub if old_hub is not None else default_settings_text(), "Appearance", "Logo",
                                    "brand" if keep else "theme")
        for n in hub_theme.LOGO_FILES:
            path = os.path.join(folder, n)
            if os.path.isfile(path):
                self.backup(path)
        if keep:
            atomic_write_text(os.path.join(folder, keep), content)
        for n in hub_theme.LOGO_FILES:
            path = os.path.join(folder, n)
            if n != keep and os.path.isfile(path):
                os.remove(path)
        if new_hub != old_hub:
            self.backup(hub)
            atomic_write_text(hub, new_hub)
        path = hub_theme.brand_logo(self.paths.home) or ""
        try:
            size = os.path.getsize(path) if path else 0
        except OSError:
            size = 0
        info["logo"] = {"markup": _logo(path)[0] if path else "", "path": path, "bytes": size}
        return {"hub": file_hash(hub)}

    def theme(self, change, base, info):
        """Create, rename, delete or edit a theme the owner made, under ~/.builder/themes/<name>/ only.

        The name is cleaned to THEME_NAME and the folder is that one name inside the themes root, so a name
        cannot point outside it (hub_theme.user_theme_dir). A kit theme, including default, cannot be renamed
        or deleted. A token edit rewrites one declaration in the user theme's file and refuses when that file
        changed since the page read it. On the kit's own themes the page uses Token overrides instead."""
        kind = change.get("kind")
        home = self.paths.home
        hub = self._hub_fresh(base)

        def fresh(name):
            """Return theme.css when it is still the version the page read. A link was already refused."""
            folder = hub_theme.user_theme_dir(home, name)
            path = os.path.join(folder, "theme.css")
            if name in hub_theme.kit_theme_names():
                raise hub_theme.ThemeError("The default theme stays.")
            if not os.path.isfile(path):
                raise hub_theme.ThemeError("No theme named %s." % name)
            seen = (base or {}).get("theme")
            if seen is None or file_hash(path) != seen:
                raise Refused("%s changed since the page read it. Reload the settings and try again." % path, 409, file="theme",
                              key="file changed", args={"file": path})
            return path

        try:
            if kind == "theme-create":
                name = str(change.get("name") or "").strip().lower()
                folder = hub_theme.freeze_theme(name, home)
                self._set_theme_choice(hub, name)
                info["theme"] = self._theme_record(name)
                return {"hub": file_hash(hub), "theme": file_hash(os.path.join(folder, "theme.css"))}
            if kind == "theme-rename":
                old, new = str(change.get("name") or "").strip().lower(), str(change.get("to") or "").strip().lower()
                fresh(old)
                hub_theme.rename_theme(home, old, new)
                settings = parse_hub_settings(read_text(hub) or "")
                if settings["Appearance"].get("Theme") == old:
                    self._set_theme_choice(hub, new)
                info["theme"] = self._theme_record(new)
                info["theme"]["renamed"] = old
                return {"hub": file_hash(hub), "theme": file_hash(os.path.join(hub_theme.user_theme_dir(home, new), "theme.css"))}
            if kind == "theme-delete":
                name = str(change.get("name") or "").strip().lower()
                fresh(name)
                # user_theme_dir refuses a linked folder, and os.walk enters no linked folder, so the copy stays inside.
                for folder, _dirs, names in os.walk(hub_theme.user_theme_dir(home, name)):
                    for n in names:
                        self.backup(os.path.join(folder, n))
                hub_theme.delete_theme(home, name)
                settings = parse_hub_settings(read_text(hub) or "")
                if settings["Appearance"].get("Theme") == name:
                    self._set_theme_choice(hub, hub_theme.DEFAULT_THEME)
                info["theme"] = self._theme_record(hub_theme.DEFAULT_THEME)
                info["theme"]["removed"] = name
                return {"hub": file_hash(hub)}
            if kind == "theme-reset":
                name = str(change.get("name") or "").strip().lower()
                path = fresh(name)
                self.backup(path)
                hub_theme.reset_theme_css(home, name)
                info["theme"] = self._theme_record(name)
                return {"hub": file_hash(hub), "theme": file_hash(path)}
            if kind == "theme-token":
                name = str(change.get("theme") or "").strip().lower()
                token, mode = str(change.get("token") or ""), str(change.get("mode") or "")
                value = change.get("value")
                path = fresh(name)
                old = read_text(path) or ""
                new = hub_theme.apply_theme_token(old, token, mode, "" if value in (None, "") else value)
                if new != old:
                    self.backup(path)
                    if file_hash(path) != (base or {}).get("theme"):
                        raise Refused("%s changed since the page read it. Reload the settings and try again." % path, 409, file="theme",
                                      key="file changed", args={"file": path})
                    atomic_write_text(path, new)
                info["theme"] = self._theme_record(name)
                return {"theme": file_hash(path)}
        except hub_theme.ThemeError as exc:
            msg = str(exc)
            low = msg.lower()
            if "already exists" in low:
                key = "theme exists"
            elif "default theme stays" in low:
                key = "theme cannot delete"
            elif "small letters" in low:
                key = "theme name rule"
            else:
                key = None
            raise Refused(msg, key=key)
        raise Refused("Unknown change: %s" % kind)

    def repair(self, change, base, info):
        """Carry out the owner's choice on a change the integrity notice reported: accept, approved or kit.

        The file must still be as the page read it. The installer backs it up, writes the chosen text through a
        temporary file and records the approval."""
        if hub_kit.installer(self.paths) is None:
            raise Refused("Repairs are saved once change tracking is installed.", 501, key="repair not ready")
        item, action = str(change.get("item") or ""), str(change.get("action") or "")
        if action not in ("accept", "approved", "kit"):
            raise Refused("A repair is accept, approved or kit.")
        fid = "repair:" + item
        path = self.paths.files().get(fid)
        if path is None:
            raise Refused("No change named %s waits for a choice. Reload the settings." % item, 404, key="repair gone", args={"id": item})
        seen = (base or {}).get(fid)
        if seen is None:
            raise Refused("The page did not say which version of %s it read." % path, 400)
        if file_hash(path) != seen:
            raise Refused("%s changed since the page read it. Reload the settings and try again." % path, 409, file=fid,
                          key="file changed", args={"file": path})
        try:
            line = hub_kit.repair(self.paths, item, action)
        except hub_kit.Refusal as exc:
            raise Refused(str(exc), exc.status, key=exc.key, args=exc.args, **exc.extra)
        info["repair"] = {"item": item, "action": action, "message": line}
        return {fid: file_hash(path)}


LAUNCHER_PREFIX = "kit-hub-launch-"

# The interface keys of the pages a browser without the hub's cookie is shown, with the English each page falls back to.
REFUSAL_EN = {
    "hub elsewhere title": "This hub is open in another browser",
    "hub elsewhere text": "To open it here, use the Kit hub shortcut again.",
    "hub elsewhere why": "This is a security measure: only the browser window that opened the hub can see or change your "
                         "settings, so no other program or web page on this computer can.",
    "launch used title": "This launch link was used already",
    "launch used text": "A launch link opens the hub only once. To open the hub, use the Kit hub shortcut again.",
}
# The page has no script and loads nothing: its style is inline and the logo is inline markup.
REFUSAL_CSP = "default-src 'none'; style-src 'unsafe-inline'; "
REFUSAL_STYLE = """
:root { color-scheme: light dark; --page: #eef0f3; --panel: #ffffff; --ink: #181b1f; --quiet: #59606a;
  --line: #dcdfe4; --mark: #1b5fcc; }
@media (prefers-color-scheme: dark) {
  :root { --page: #111316; --panel: #181b1f; --ink: #eef0f3; --quiet: #9aa1ab; --line: #2b3037; --mark: #79a6ff; }
}
html, body { height: 100%; margin: 0; }
body { display: grid; place-items: center; padding: 16px; box-sizing: border-box; background: var(--page);
  color: var(--ink); font: 16px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; }
main { max-width: 34rem; width: 100%; box-sizing: border-box; padding: 2rem; text-align: center;
  background: var(--panel); border: 1px solid var(--line); border-radius: 12px; }
svg { width: 56px; height: 56px; color: var(--mark); margin-bottom: 1rem; }
h1 { font-size: 1.35rem; line-height: 1.3; margin: 0 0 .75rem; }
p { margin: 0 0 .75rem; }
.why { color: var(--quiet); font-size: .93rem; margin: 0; }
"""


def kit_logo():
    """Return the kit's default logo as inline SVG markup hidden from screen readers, or '' when it cannot be read."""
    try:
        svg = (hub_theme.KIT_THEMES / hub_theme.DEFAULT_THEME / "logo.svg").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    svg = re.sub(r"<title>.*?</title>\s*", "", svg, flags=re.S).strip()
    return svg.replace("<svg ", '<svg aria-hidden="true" focusable="false" ', 1) if svg.startswith("<svg ") else ""


def refusal_page(kind, texts=None):
    """Return the HTML page for kind "hub elsewhere" (no cookie) or "launch used" (a spent launch link).

    texts is (lang, dir, {key: string}) as HubService's refusal callable returns it; without it, or when it lacks one
    of the page's strings, the page is the English one."""
    from html import escape
    keys = (kind + " title", kind + " text", "hub elsewhere why")
    lang, direction, words = "en", "ltr", REFUSAL_EN
    if texts and all((texts[2] or {}).get(k) for k in keys):
        lang, direction, words = texts
    title, text, why = (escape(words[k], True) for k in keys)
    return ("<!doctype html>\n<html lang=\"%s\" dir=\"%s\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><meta name=\"referrer\" content=\"no-referrer\">"
            "<title>%s</title><style>%s</style></head>\n<body><main>%s<h1>%s</h1><p>%s</p><p class=\"why\">%s</p></main></body></html>\n"
            % (escape(lang, True), "rtl" if direction == "rtl" else "ltr", title, REFUSAL_STYLE, kit_logo(), title, text, why))


class HubService:
    """A local HTTP service for the hub page. It listens on 127.0.0.1 only, on a free port, and stops on request or
    after idle seconds without a request.

    Its secrets never appear on a command line, in output or in a URL, since other programs of the same user can read
    those and a URL stays in browser history. The browser opens an owner-only launcher file holding a one-time nonce,
    posts it once to /launch and receives an HttpOnly session cookie. Reading the state needs that cookie; a write
    also needs an Origin header naming this service, so no other page in the browser can make one."""

    def __init__(self, paths, page, version="", idle=1800, port=0, rebuild=None, watch=None, refusal=None):
        self.paths = paths
        self.page = page
        # Returns (lang, dir, {key: string}) in the hub's interface language for the page a browser without the cookie
        # is shown (see refusal_page); without it, or when it fails, that page is in English.
        self.refusal = refusal
        # Renders the hub page again after a change the page itself is built from, such as a new logo.
        self.rebuild = rebuild
        # Brings the page up to date with the files on disk and returns the further paths its version covers.
        self.watch = watch
        self.version = version
        self.idle = idle
        self.session = secrets.token_urlsafe(32)
        self.nonce = secrets.token_urlsafe(32)
        self.launcher = None
        self.writer = Writer(paths)
        self.last = time.time()
        self.stopping = False
        self.nonce_lock = threading.Lock()
        # Requests run on threads of their own, so a slow client holds only its own. Building the page, reading the
        # state and saving share this lock, because watch and rebuild write the page and Writer reads what it saves.
        self.lock = threading.RLock()
        svc = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "KitHub"
            sys_version = ""
            timeout = 10

            def log_message(self, *_a):
                pass

            def _frame_headers(self, policy=""):
                self.send_header("X-Frame-Options", "DENY")
                self.send_header("Content-Security-Policy", policy + "frame-ancestors 'none'")
                # Another page on 127.0.0.1 counts as the same site and gets the cookie; this keeps it from
                # loading the hub or a project file into itself with <img>, <script> or <link>.
                self.send_header("Cross-Origin-Resource-Policy", "same-origin")

            def _send(self, status, body, ctype="application/json; charset=utf-8", policy=""):
                data = body if isinstance(body, bytes) else (json.dumps(body) if not isinstance(body, str) else body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self._frame_headers(policy)
                self.end_headers()
                self.wfile.write(data)

            def _send_refusal(self, kind):
                try:
                    texts = svc.refusal() if svc.refusal else None
                except Exception:
                    # The page explains a refusal; a broken language pack must not turn it into an error.
                    texts = None
                self._send(403, refusal_page(kind, texts), "text/html; charset=utf-8", REFUSAL_CSP)

            def _send_file(self, path):
                ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
                with open(path, "rb") as f:
                    data = f.read(MAX_PREVIEW + 1)
                if len(data) > MAX_PREVIEW:
                    return self._send(413, {"error": "Too large to preview."})
                self.send_response(200)
                self.send_header("Content-Type", ctype + ("; charset=utf-8" if ctype.startswith("text/") else ""))
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                # A page or drawing from a project shows, but never runs a script or reaches another address.
                self._frame_headers(PREVIEW_CSP + "; ")
                self.end_headers()
                self.wfile.write(data)

            def _host_ok(self):
                # A page from another site that renamed itself to 127.0.0.1 (DNS rebinding) still sends its own name.
                return (self.headers.get("Host") or "").lower() == "127.0.0.1:%d" % svc.port

            def _origin_ok(self, required):
                origin = self.headers.get("Origin")
                if origin is None:
                    return not required
                return origin.lower() == svc.origin

            def _session_ok(self):
                jar = cookies.SimpleCookie()
                try:
                    jar.load(self.headers.get("Cookie") or "")
                except cookies.CookieError:
                    return False
                given = jar.get(svc.cookie_name)
                return given is not None and bool(given.value) and hmac.compare_digest(given.value, svc.session)

            def do_GET(self):
                svc.last = time.time()
                if not self._host_ok() or not self._origin_ok(False):
                    return self._send(403, {"error": "This service answers only %s." % svc.origin})
                url = urlsplit(self.path)
                # A person who pastes the address into another browser sees a page; the page's own scripts get JSON.
                if url.path == "/" and not self._session_ok():
                    return self._send_refusal("hub elsewhere")
                if (url.path in ("/api/state", "/api/changes") or url.path.startswith("/files/")) and not self._session_ok():
                    return self._send(403, {"error": "Not connected. Start the hub again with trail.py serve."})
                if url.path == "/":
                    try:
                        with svc.lock:
                            html = svc.page()
                    except Exception as exc:
                        return self._send(500, str(exc), "text/plain; charset=utf-8")
                    return self._send(200, inject(html), "text/html; charset=utf-8")
                if url.path.startswith("/files/"):
                    found = project_file(svc.paths, url.path[len("/files/"):])
                    if found is None:
                        return self._send(404, {"error": "Not found."})
                    try:
                        return self._send_file(found)
                    except FileNotFoundError:
                        return self._send(404, {"error": "Not found."})
                    except PermissionError:
                        return self._send(403, {"error": "The file could not be opened."})
                if url.path == "/api/state":
                    try:
                        with svc.lock:
                            current = state(svc.paths, svc.version)
                    except Exception:
                        return self._send(500, {"error": "The hub could not read its current state."})
                    return self._send(200, current)
                if url.path == "/api/changes":
                    try:
                        with svc.lock:
                            version = svc.changes()
                    except Exception:
                        return self._send(500, {"error": "The hub could not check its files."})
                    return self._send(200, {"version": version})
                return self._send(404, {"error": "Not found."})

            def _launch(self, raw):
                # The launcher is a local file, so a browser sends Origin "null" or none at all; the nonce is the check.
                if self.headers.get("Origin") not in (None, "null") and not self._origin_ok(True):
                    return self._send(403, "This service answers only %s." % svc.origin, "text/plain; charset=utf-8")
                given = (parse_qs(raw.decode("utf-8", "replace")).get("n") or [""])[0]
                with svc.nonce_lock:
                    ok = bool(given) and svc.nonce is not None and hmac.compare_digest(given, svc.nonce)
                    if ok:
                        svc.nonce = None
                if not ok:
                    return self._send_refusal("launch used")
                svc.remove_launcher()
                self.send_response(303)
                self.send_header("Location", "/")
                # The launcher starts at file:, so the redirected GET needs a Lax cookie.
                self.send_header("Set-Cookie", "%s=%s; HttpOnly; SameSite=Lax; Path=/" % (svc.cookie_name, svc.session))
                self.send_header("Content-Length", "0")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self._frame_headers()
                self.end_headers()

            def do_POST(self):
                svc.last = time.time()
                path = urlsplit(self.path).path
                limit = MAX_BODY
                if path == "/api/feedback" and self._host_ok() and self._origin_ok(True) and self._session_ok():
                    limit = MAX_FEEDBACK_BODY
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    n = -1
                if n < 0 or n > limit:
                    self.close_connection = True
                    return self._send(413, {"error": "Too large."})
                # The body is read before any refusal: a reply sent over an unread body resets the connection on Windows.
                raw = self.rfile.read(n)
                if not self._host_ok():
                    return self._send(403, {"error": "This service answers only %s." % svc.origin})
                if path == "/launch":
                    try:
                        return self._launch(raw)
                    except OSError:
                        return self._send(500, {"error": "The hub could not finish opening the launcher."})
                # Every other POST writes or stops the service, so it must come from the hub page itself.
                if not self._origin_ok(True):
                    return self._send(403, {"error": "This service accepts changes only from the hub page at %s." % svc.origin})
                if not self._session_ok():
                    return self._send(403, {"error": "Not connected. Start the hub again with trail.py serve."})
                try:
                    body = json.loads(raw.decode("utf-8") or "{}")
                except (ValueError, RecursionError):
                    return self._send(400, {"error": "Not JSON."})
                if path == "/api/stop":
                    svc.stopping = True
                    return self._send(200, {"ok": True})
                if path in ("/api/change", "/api/feedback"):
                    if not isinstance(body, dict) or not isinstance(body.get("change"), dict) or not isinstance(body.get("base", {}), dict):
                        return self._send(400, {"error": "Expected a change and the file versions the page read."})
                    change = body["change"]
                    if path == "/api/feedback" and change.get("kind") != "feedback-images":
                        return self._send(400, {"error": "Expected feedback attachments."})
                    with svc.lock:
                        status, answer = self._change(change, body.get("base", {}))
                    return self._send(status, answer)
                return self._send(404, {"error": "Not found."})

            def _change(self, change, base):
                """Save one change and return (status, answer) for the page; the caller holds svc.lock."""
                info = {}
                try:
                    hashes = svc.writer.apply(change, base, info)
                except Refused as exc:
                    return exc.status, dict({"error": str(exc)}, **exc.extra)
                except (TypeError, ValueError):
                    return 400, {"error": "The change contains a value the hub cannot read."}
                except OSError as exc:
                    return 500, {"error": str(exc)}
                except Exception:
                    return 500, {"error": "The hub could not save the change."}
                if change.get("kind") in ("logo", "theme-create", "theme-rename", "theme-delete", "theme-token", "theme-reset") and svc.rebuild:
                    try:
                        svc.rebuild()
                    except Exception as exc:
                        info["rebuild"] = str(exc)
                try:
                    current = state(svc.paths, svc.version)
                    # The page's own change is not news to it: it takes this version as the one it shows.
                    version = svc.changes()
                except Exception:
                    return 500, {"error": "The change was saved, but the hub could not reload its state."}
                return 200, {"ok": True, "hashes": hashes, "info": info, "state": current, "version": version}

            def do_PUT(self):
                self._send(405, {"error": "Not allowed."})

            do_DELETE = do_PUT

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        # A request still running when the service stops must not keep the process alive.
        self.server.daemon_threads = True
        self.server.timeout = 0.5
        self.port = self.server.server_address[1]

    @property
    def origin(self):
        return "http://127.0.0.1:%d" % self.port

    def changes(self):
        """Bring the page up to date through watch, then return the version of everything the page shows."""
        extra = self.watch() if self.watch else ()
        return changes_version(self.paths, extra or ())

    @property
    def cookie_name(self):
        # Browsers share cookies across the ports of one host, so the port keeps two services from clashing.
        return "kit_hub_%d" % self.port

    def write_launcher(self):
        """Write the launcher page into the .builder folder and return its path; open that file in the browser.

        The page posts the one-time nonce to the service as soon as it loads, so the nonce never enters a URL or the
        browser history. Only the owner can read the file. It is deleted once the nonce is used and when the service
        stops."""
        from html import escape
        path = os.path.join(self.paths.builder, "%s%d.html" % (LAUNCHER_PREFIX, self.port))
        os.makedirs(self.paths.builder, exist_ok=True)
        html = ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"referrer\" content=\"no-referrer\">"
                "<title>Kit hub</title></head><body style=\"font:16px -apple-system,Segoe UI,sans-serif;margin:2em\">"
                "<form id=\"go\" method=\"post\" action=\"%s/launch\"><input type=\"hidden\" name=\"n\" value=\"%s\">"
                "<p>Opening the kit hub. If nothing happens, <button type=\"submit\">open it here</button>.</p></form>"
                "<script>document.getElementById(\"go\").submit()</script></body></html>\n") % (self.origin, escape(self.nonce, True))
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        # O_EXCL with mode 0600 means the file is never readable by others, not even for a moment. On Windows the mode
        # bits do nothing, but files under the user profile are already private to that user.
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(html.encode("utf-8"))
        self.launcher = path
        return path

    def remove_launcher(self):
        path, self.launcher = self.launcher, None
        if path:
            try:
                os.remove(path)
            except FileNotFoundError:
                pass

    def serve(self):
        """Answer requests until stopped or idle; then close the socket and delete the launcher page."""
        try:
            while not self.stopping and time.time() - self.last < self.idle:
                self.server.handle_request()
        finally:
            self.server.server_close()
            self.remove_launcher()

    def start_thread(self):
        t = threading.Thread(target=self.serve, daemon=True)
        t.start()
        return t

    def stop(self):
        self.stopping = True


# The largest project file the service hands to a preview.
MAX_PREVIEW = 50 << 20
PREVIEW_CSP = "sandbox; default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; font-src data:; media-src 'self'"


def image_ext(data):
    """Return the file extension of a PNG, JPEG, GIF or WebP image read from its content, or None."""
    if data.startswith(PNG_SIGNATURE):
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def project_file(paths, rest):
    """Return the file a /files/<path> address names when it lies inside a registered project's folder, else None.

    rest is the address after /files/, percent-encoded with forward slashes. A path that leaves the project through
    "..", a link, or a hidden folder other than the hub's own .dashboard is refused.

    Nothing touches the file system before the address is known to lie inside a project by its text alone: on Windows
    even a test for a file at a network address (//host/share) sends the user's credentials to that host."""
    raw = unquote(rest)
    if "\x00" in raw or raw.startswith(("//", "\\\\", "/\\", "\\/")):
        return None
    if re.match(r"^[A-Za-z]:", raw) or os.name == "nt":
        cand = raw.replace("/", os.sep)
    else:
        cand = "/" + raw
    cand = os.path.normpath(os.path.join(os.sep, cand) if not os.path.isabs(cand) else cand)
    if cand.startswith("\\\\") or cand.startswith("//"):
        return None
    key = os.path.normcase(cand)
    for proj in paths.project_list().values():
        root = proj.get("root") or ""
        root_key = os.path.normcase(os.path.normpath(root)) if root else ""
        if not root_key or not (key == root_key or key.startswith(root_key.rstrip(os.sep) + os.sep)):
            continue
        rel = os.path.relpath(cand, os.path.normpath(root))
        if any(part.startswith(".") and part != ".dashboard" for part in rel.split(os.sep)):
            return None
        if os.path.isfile(cand) and inside_root(cand, root):
            return cand
    return None


def inject(html):
    """Tell the hub page that the service is live and let it call back to the page's own origin.

    The meta tag carries no secret: the page's calls are authorised by the session cookie, which scripts cannot read."""
    html = html.replace("default-src 'none';", "default-src 'none'; connect-src 'self';", 1)
    return html.replace("<head>", "<head>\n<meta name=\"kit-service\" content=\"cookie\">", 1)


# Mark fallback strings as English for screen readers. Move a key to the packs when translations are available.
UI_EN = {}
# Keys every pack carries with the English text until a translation arrives. While a pack's string for such a key is
# still the English one, the page marks it as English; remove a key once every pack has its own words for it.
UI_PENDING = frozenset((
    'group selected one',
    'group global',
    'group orchestrator',
    'group helper',
    'group reviewer',
    'group any',
    'group global help',
    'group orchestrator help',
    'group helper help',
    'group reviewer help',
    'group any help',
    'shared roles',
    'add instruction',
    'keep chats help',
    'retention confirm',
    'retention keep',
    'add skill',
    'add instruction help',
    'add skill help',
    'weight heading',
    'all roles',
    'cat skills',
    'cat hooks',
    'skills lede',
    'hooks lede',
    'instructions lede',
    'col name',
    'col role',
    'weight of',
    'weight aria',
    'tokens of',
    'tokens about n',
    'about tokens',
    'group selected',
    'col instruction',
    'col origin',
    'origin kit',
    'origin custom',
    'no instructions yet',
    'col priority',
    'col weight',
    'priority always',
    'priority at start',
    'priority kit ritual',
    'priority kit ritual help',
    'priority on request',
    'priority session start',
    'priority before tool',
    'priority after tool',
    'priority stop',
    'weight none',
    'no skills yet',
    'no hooks yet',
    'hook off now',
    'hook off confirm',
    'hook session start',
    'hook prompt',
    'hook helper start',
    'hook before tool',
    'hook before run',
    'hook after tool',
    'hook helper stop',
    'hook stop',
    'update kit files',
    'update kit help',
    'updating kit',
    'kit updated',
    'update refused',
    'check refused',
    'plan waiting install',
    'plan waiting update',
    'plan waiting upgrade',
    'plan waiting migrate',
    'setup checked n',
    'setup differs n',
    'optional off help',
    'copy same',
    'install facts missing',
    'active in',
    'assistant on mark',
    'assistant off mark',
    'kit for',
    'kit for on help',
    'kit for off help',
    'kit for never help',
    'on not read yet',
    'checking install',
    'turning on',
    'turning off',
    'turned on',
    'turned off',
    'files written',
    'files removed',
    'and more',
    'backup kept',
    'confirm off title',
    'off removes',
    'off removes kit',
    'off keeps',
    'off keeps yours',
    'off keeps backup',
    'turn off',
    'not found',
    'show where installed',
    'how to install',
    'where placeholder',
    'where help',
    'use this place',
    'install page',
    'install command',
    'copy',
    'copied',
    'install then',
    'check again',
    'confirm assistant off',
    'assistants not ready',
    'restore copy',
    'restore copy confirm',
    'restore all',
    'copy removed',
    'same file as',
    'edit copy of',
    'copies differ save all',
    'saves copy only',
    'plan access limited',
    'plan access none',
    'act says create',
    'act says keep',
    'act says merge',
    'act says remove',
    'act says skip',
    'act says update',
    'add a change',
    'add own',
    'adjust advanced',
    'adjust theme',
    'adjust theme help',
    'advanced',
    'applies to',
    'apply needs choices n',
    'back to kit',
    'back to kit help',
    'back to kit same',
    'back to saved',
    'back to saved help',
    'cat feedback',
    'cat personal',
    'changes to review count',
    'check setup',
    'checking setup',
    'choice kit means',
    'choice merge means',
    'choice mine means',
    'choose what happens',
    'colour code',
    'colour code rule',
    'colour picker',
    'compacted from',
    'compacted mark',
    'compare with side',
    'delete own',
    'diff added',
    'diff changed',
    'diff in the box',
    'diff kit original',
    'diff one added',
    'diff one changed',
    'diff one removed',
    'diff removed',
    'fb address',
    'fb expected',
    'fb images',
    'fb images choose',
    'fb images paste',
    'fb images rule',
    'fb open mail',
    'fb preview',
    'fb steps',
    'fb tech',
    'fb tech help',
    'fb text',
    'fb title',
    'fb type',
    'fb type bug',
    'fb type feature',
    'fb type feedback',
    'fb type question',
    'feedback link',
    'find a part',
    'font now',
    'header shows',
    'info open questions',
    'installed version',
    'keep text now',
    'keep text now help',
    'kit original',
    'kit original help',
    'last change short',
    'left merged',
    'left retired',
    'list and',
    'logo choose',
    'logo not a file',
    'logo remove',
    'logo rule',
    'logo shown',
    'logo too large',
    'logo wrong type',
    'map replaced',
    'map replaced label',
    'map replaced on',
    'map review mark',
    'mark yours',
    'merged from',
    'model assistant chooses',
    'model auto help',
    'model family help',
    'model host help',
    'model own setting',
    'more tags',
    'n new',
    'new mark',
    'no preview for type',
    'no theme changes',
    'not set',
    'one stays on',
    'only for',
    'open file',
    'orchestrator mode',
    'orchestrator mode help',
    'own paragraph rule',
    'own paragraph text',
    'own skill empty',
    'own skill name',
    'own skill name help',
    'own skill name rule',
    'own skill steps',
    'own skill when',
    'own skill when help',
    'planned version',
    'projects active only',
    'projects to show',
    'replaced by on',
    'replaces what',
    'save change',
    'saved accepted',
    'saved assistant',
    'saved hub',
    'saved installer',
    'saved is original',
    'saved kit restored',
    'saved restored',
    'saves for',
    'saves only for',
    'settings with changes',
    'show name',
    'show unchanged',
    'subscription plan',
    'subscription plan help',
    'text now',
    'tgroup charts',
    'tgroup colour',
    'tgroup corners',
    'tgroup spacing',
    'tgroup type',
    'tkind colour help',
    'tkind font help',
    'tkind length help',
    'tkind text help',
    'waiting for compaction',
    'your saved version',
    'saved copy chip',
    'copy cannot save',
    'copy view works',
    'copy cannot save project',
    'copy cannot save short',
    'appearance lede',
    'mode help',
    'text size help',
    'density help',
    'motion help',
    'language lede',
    'language row help',
    'records language row help',
    'dashboard lede',
    'sort help',
    'you lede',
    'saved in',
    'you saved help',
    'assistant tab help',
    'instructions lede',
    'decisions lede',
    'decisions help',
    'decisions before review',
    'lessons before compaction',
    'count help decisions',
    'count help lessons',
    'count whole',
    'where saved',
    'projects lede',
    'projects saved help',
    'show project help',
    'data lede',
    'installed lede',
    'about lede',
    'file kit version',
    'service',
    'service help',
    'command',
    'command help',
    'fb type help',
    'fb message',
    'fb kind missing',
    'fb send',
    'fb send needs',
    'fb send ready',
    'role decision audit',
    'model recommended',
    'from your file',
    'model from file help',
    'diff copy of',
    'edit the text',
    'hide the text',
    'restore to default',
    'restore confirm',
    'restore yes',
    'mark customized',
    'turn on',
    'on needs choices',
    'on choices help',
    'changes to review in setup',
    'fb attach files',
    'fb cut saved',
    'fb cut copy',
    'logo help',
    'logo edit',
    'logo upload',
    'logo symbols',
    'logo find symbol',
    'logo no symbols',
    'logo use kit',
    'logo symbol colour',
    'logo use accent',
    'logo saved size',
    'logo crop title',
    'logo crop square',
    'logo crop free',
    'logo crop zoom',
    'logo crop hint',
    'logo cannot read',
    'logo svg kept',
    'theme heading',
    'theme group help',
    'theme add',
    'theme add help',
    'theme name',
    'theme name rule',
    'theme create',
    'theme rename',
    'theme rename to',
    'theme delete',
    'theme delete confirm',
    'theme delete yes',
    'theme cannot delete',
    'theme exists',
    'theme token mode',
    'theme token both',
    'theme changes n',
    'theme changes one',
    'theme changes none',
    'theme reset all',
    'theme reset',
    'theme contrast',
    'theme area count',
    'token search',
))
