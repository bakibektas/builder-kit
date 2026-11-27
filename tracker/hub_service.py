# ABOUTME: Kit hub settings and the small local service that saves them from the hub's settings panel.
# ABOUTME: Reads and edits hub-settings.md, the assistants' global files, the projects list and Claude's chat retention.
"""Settings for the kit hub, and `trail.py serve`.

The service changes these files and nothing else: ~/.builder/hub-settings.md, ~/.builder/projects.md,
~/.builder/hub-answers.md, the global instruction file of each enabled assistant, the cleanupPeriodDays key of Claude
Code's settings.json, and in a registered project only its decisions record (an answer is added) and its status record
(a task is added). Every change names the version of each file the page read (a hash); a file that changed since then
is refused.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import tempfile
import threading
import time
from datetime import datetime, timezone
from http import cookies
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import hub_theme

HOSTS = (("claude", "Claude Code", "CLAUDE.md"), ("codex", "Codex", "AGENTS.md"), ("antigravity", "Antigravity CLI", "GEMINI.md"))
HOST_LABEL = {k: lab for k, lab, _f in HOSTS}
ENTRY_FILE = "builder-kit-entry.md"
LANGUAGE_CODE = re.compile(r"^[a-z]{2,3}(?:-[a-z0-9]{2,8})*$")
PROJECT_LANGUAGES = "Project languages"
PERSONALIZE_START = re.compile(r"<!--\s*PERSONALIZE\b")
PERSONALIZE_END = re.compile(r"<!--\s*/PERSONALIZE\s*-->")
ABSENT = "absent"
MAX_BODY = 1 << 20
SETTINGS_NAME = "hub-settings.md"
ANSWERS_NAME = "hub-answers.md"
# The two records of a project the service may change: an answer is added to the first, a task to the second.
PROJECT_RECORDS = ("decisions", "status")
# Hub actions that need an assistant become one task in the project's status record. {kind: interface key of its title}
UTILITY_TASKS = {"tidy": "utility tidy"}

# ---------------------------------------------------------------- hub-settings.md
# Themes are folders of design tokens (hub_theme.py). Before that, a theme was a `## Theme <name>` section of these
# lines; such a section still works, each line setting the token hub_theme.LEGACY_TOKENS names.
COLOR_TOKENS = ("bg", "ink", "muted", "line", "hover", "accent", "good", "warn", "bad", "s1", "s2", "s3")
# The values the kit used to write out as `## Theme quiet`. In that section only a line the user changed counts.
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
                   ("Product name", PRODUCT_DEFAULT, "name"), ("Logo", "theme", ("theme", "brand")), ("Show logo", "yes", ("yes", "no"))],
    "Dashboard": [("Default view", "home", ("home", "last project")), ("Time window", "30", "window"),
                  ("Columns", ", ".join(COLUMNS), "columns"), ("Sort", "last active", SORTS), ("Show inactive", "no", ("yes", "no"))],
    "Data and privacy": [("Read tokens from Claude Code", "on", ("on", "off")), ("Read tokens from Codex", "on", ("on", "off")),
                         ("Read tokens from Antigravity CLI", "on", ("on", "off")), ("Clear token cache", "never", "stamp")],
}
# Settings that only change how the page looks. The page applies them at once and keeps them in hub-settings.md, or in
# the browser without the service; they never become text for an assistant, because no assistant is needed for them.
VIEW_PREFERENCES = tuple(("Appearance", lab) for lab in ("Theme", "Mode", "Accent", "Font size", "Density", "Reduced motion", "Product name",
                                                         "Logo", "Show logo")) + tuple(("Dashboard", lab) for lab, _d, _c in HUB_FIELDS["Dashboard"])
TOKEN_OVERRIDES = "Token overrides"
SETTINGS_INTRO = ("# Kit hub settings\n\n"
                  "The kit hub reads this file when it is built and when `trail.py serve` opens it. Change it here or in the\n"
                  "hub's settings panel. A theme is a folder of design tokens: the kit's are in its tracker/themes folder,\n"
                  "yours in ~/.builder/themes. Under `## Token overrides`, a line such as `- --kh-accent: #336699` sets one\n"
                  "token for both modes, and `- dark --kh-accent: #79a6ff` for one mode. tracker/THEMING.md lists every token.\n")
# A product name shown in the header and the page title: any letters, without markup, line breaks or the private use
# characters the tracker marks interface strings with.
PRODUCT_NAME = re.compile(r"^[^\x00-\x1f\x7f<>{}-]{1,40}$")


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
            if check not in (None, "accent", "columns", "stamp", "name"):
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
    # Insert after the last list line of the region, else at its end.
    at = end
    while at > start and not lines[at - 1].strip():
        at -= 1
    if at > start and not lines[at - 1].endswith(("\n", "\r")):
        lines = lines[:at - 1] + [lines[at - 1] + eol] + lines[at:]
    return lines[:at] + ["- %s: %s%s" % (label, value, eol)] + lines[at:]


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


# ---------------------------------------------------------------- paths and files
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
        if host == "antigravity":
            return os.path.join(self.home, ".gemini")
        var = "CODEX_HOME" if host == "codex" else "CLAUDE_CONFIG_DIR"
        return os.path.abspath(os.path.expanduser(self.env.get(var) or os.path.join(self.home, "." + host)))

    @property
    def builder(self):
        return os.path.join(self.home, ".builder")

    @property
    def hub_settings(self):
        return os.path.join(self.builder, SETTINGS_NAME)

    @property
    def projects(self):
        return self.env.get("BUILDER_PROJECTS_LIST") or os.path.join(self.builder, "projects.md")

    @property
    def claude_settings(self):
        return os.path.join(self.host_home("claude"), "settings.json")

    def global_file(self, host):
        """Return the file that holds this assistant's Builder entry and PERSONALIZE block, or None when it has none.

        That is the assistant's own instruction file, or builder-kit-entry.md beside it when a custom file loads the
        entry from there."""
        folder = self.host_home(host)
        name = dict((k, f) for k, _l, f in HOSTS)[host]
        for cand in (os.path.join(folder, name), os.path.join(folder, ENTRY_FILE)):
            text = read_text(cand)
            if text is not None and (PERSONALIZE_START.search(text) or re.search(r"^Kit version\b", text, re.M)):
                return cand
        return None

    def enabled_hosts(self):
        return [(k, lab, self.global_file(k)) for k, lab, _f in HOSTS if self.global_file(k)]

    def files(self):
        """Return {file id: path} for every file the service may write. Nothing outside this map is ever written."""
        out = {"hub": self.hub_settings, "projects": self.projects, "claude-settings": self.claude_settings, "answers": self.answers}
        for k, _lab, path in self.enabled_hosts():
            out["global:" + k] = path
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


def atomic_write_text(path, text):
    """Write text to path through a temporary file in the same folder, so a reader never sees half a file."""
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
            f.write(text.encode("utf-8"))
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


# ---------------------------------------------------------------- hub-answers.md
ANSWERS_INTRO = ("# Answers from the kit hub\n\n"
                 "The kit hub adds one line here each time you answer a question on its page, and writes the same answer\n"
                 "into the project's decisions record. Your assistant treats such an answer as yours only when it is listed\n"
                 "here, because this file sits outside every project and no project file can add to it.\n\n")
ANSWER_FIELDS = ("Project", "Question", "Asked", "Choice", "Comment")


def _one_line(s):
    return " ".join(str(s or "").replace("|", "/").replace("｜", "/").split())


def answer_line(day, record):
    """Return the hub-answers.md line for one answer: its date, then Project, Question, Asked, Choice and Comment."""
    vals = {"Project": record.get("project"), "Question": record.get("question"), "Asked": record.get("asked") or "Needs from you",
            "Choice": record.get("choice") or "none", "Comment": record.get("comment") or "none"}
    return "- %s | %s\n" % (day, " | ".join("%s: %s" % (k, _one_line(vals[k])) for k in ANSWER_FIELDS))


def parse_answers(text):
    """Return [{date, project, question, asked, choice, comment}] for the lines of hub-answers.md, oldest first."""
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
            out.append(rec)
    return out


# The ID a question opens with ("Q-4: ", or a pack's "S-4: "), left out of its key because records kept under a pack
# write it in the pack's letters while the parsers read it in English.
QUESTION_ID = re.compile(r"^[\s*_`]*[^\W\d_]{1,12}-\d+[*_`]*\s*[:.：．]\s*")


def answer_key(asked, question):
    """Return the key that names one question across the page, the records and hub-answers.md: its date and words."""
    return "%s|%s" % (asked or "", QUESTION_ID.sub("", _one_line(question), count=1)[:160].casefold())


def append_answer(old, day, record):
    """Return hub-answers.md text with the answer's line added at the end; a missing file starts with its intro."""
    text = old if old else ANSWERS_INTRO
    if not text.endswith("\n"):
        text += "\n"
    return text + answer_line(day, record)


class Stale(ValueError):
    """The record no longer holds what the page showed, for example a question answered meanwhile in chat."""


# ---------------------------------------------------------------- PERSONALIZE block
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


# The two language lines of the PERSONALIZE block, in the kit's own wording. The name is the language's own name.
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


def assistant_values(host, p):
    """Read plan, role models and helpers of one assistant from its PERSONALIZE lines."""
    lab = HOST_LABEL[host]
    plan = p.get("Plans") or ""
    m = re.search(r"%s\s*=\s*([^,;]+)" % re.escape(lab), plan)
    roles = {r: "" for r in ROLES}
    rm = re.search(r"\((.*)\)", p.get("Role models") or "")
    for part in (rm.group(1).split(",") if rm else []):
        if "=" in part:
            k, v = part.split("=", 1)
            if k.strip() in roles:
                roles[k.strip()] = v.strip()
    solo = "work solo" in (p.get("Helpers") or "").lower() and not (p.get("Helpers") or "").lower().startswith("orchestrator")
    return {"plan": (m.group(1).strip() if m else plan.strip()), "roles": roles, "helpers": "solo" if solo else "helpers"}


def assistant_lines(host, field, value):
    lab = HOST_LABEL[host]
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


# ---------------------------------------------------------------- instruction items
# The three safety rails. Each pattern matches the opening words of the paragraphs that carry it, in every global file.
RAILS = (
    ("reply opening", re.compile(r"^\*\*Open every reply with")),
    ("folder check", re.compile(r"^(\*\*Be a Builder without being asked|\*\*Before anything else at every start|\*\*If (that )?STATUS has no"
                                r"|Then compare HERE|Until the user answers|\*\*Register a fresh folder|\*\*Everywhere else, ask before you write)")),
    ("write rules", re.compile(r"^\*\*(Before your first edit or write|Checkpoint before you report)")),
)
RAIL_TEXT = {"reply opening": "the reply opening, which shows the instructions loaded",
             "folder check": "the folder check, which stops work in the wrong project",
             "write rules": "the write rules, which keep the records up to date"}


def _norm(s):
    return " ".join((s or "").split())


# What each paragraph of the kit's global files does, for the Instructions settings: (opening of its key, item, category).
# The page shows "instr <item>" as the title and "instr <item> summary" as the one-line summary, both interface strings.
# A paragraph the user wrote matches none and is listed under "own" with its first sentence.
INSTRUCTION_CATEGORIES = ("startup", "folder", "records", "safety", "language", "own")
INSTRUCTION_CATALOGUE = (
    ("builderprotocolmd", "load protocol", "startup"),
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
                # Remove the paragraph and the blank line after it.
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


# ---------------------------------------------------------------- projects list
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


# ---------------------------------------------------------------- Claude Code chat retention
def retention_days(text):
    try:
        v = json.loads(text).get("cleanupPeriodDays") if text else None
    except (ValueError, AttributeError):
        return None
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def set_retention(text, days):
    """Return settings.json text with only cleanupPeriodDays set to days; every other key and its layout is kept."""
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


# ---------------------------------------------------------------- state and changes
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
    files = paths.files()
    hub_text = read_text(paths.hub_settings)
    proj_text = read_text(paths.projects) or ""
    hosts = []
    for k, lab, path in paths.enabled_hosts():
        text = read_text(path) or ""
        p = personalize_values(text)
        default_name = dict((h, f) for h, _l, f in HOSTS)[k]
        default_text = read_text(os.path.join(paths.defaults_dir, default_name)) if paths.defaults_dir else None
        ver = re.search(r"^Kit version\s+(\S+)", text, re.M)
        hosts.append({"key": k, "label": lab, "file": path, "id": "global:" + k, "you": you_values(p),
                      "assistant": assistant_values(k, p), "review": review_value(p), "version": ver.group(1) if ver else "",
                      "items": instruction_items(text, default_text), "has_defaults": bool(default_text),
                      "language": p.get("Language") or "", "records_language": p.get("Records language") or ""})
    settings = parse_hub_settings(hub_text or "")
    try:
        listed = hub_theme.list_themes(paths.home, settings.get("themes"))
    except (OSError, hub_theme.ThemeError):
        listed = {}
    return {
        "version": version,
        "home": paths.home,
        "hashes": {fid: file_hash(path) for fid, path in files.items()},
        "paths": files,
        "settings": settings,
        "themes": [{"name": n, "title": i["meta"].get("title") or n, "source": i["source"], "description": i["meta"].get("description") or ""}
                   for n, i in listed.items()],
        "brand": {"folder": hub_theme.brand_dir(paths.home), "themes_folder": hub_theme.user_themes_dir(paths.home),
                  "logo": hub_theme.brand_logo(paths.home) or ""},
        "settings_exists": hub_text is not None,
        "hosts": hosts,
        "projects": project_entries(proj_text),
        "retention": retention_days(read_text(paths.claude_settings)),
        "claude_settings_exists": os.path.isfile(paths.claude_settings),
        "languages": {"interface": interface_code(paths, parse_hub_settings(hub_text or "")),
                      "records": personal_language(paths, "Records language") or "en"},
        "live": project_live(paths),
    }


def project_live(paths):
    """Return {page key: {"answered": [answer keys], "utility": [{"kind", "title"}]}} for each writable project.

    The page was built at the last render; this tells it which questions were answered and which utility tasks were
    added since, so it can show them without another render."""
    answers = parse_answers(read_text(paths.answers))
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
    """Plan an answer or a utility task for one registered project (see plan_change)."""
    access = paths.projects_access
    key, proj = _project(paths, change)
    kind = change.get("kind")
    if kind == "answer":
        choice, comment = str(change.get("choice") or "").strip(), " ".join(str(change.get("comment") or "").split())[:2000]
        if not choice and not comment:
            raise Refused("Choose an option or write an answer first.", key="answer empty")
        question, today = change.get("question") or {}, datetime.now().strftime("%Y-%m-%d")
        try:
            _text, record = access.answer(proj, read_text(proj["decisions"]) or "", question, choice, comment, today)
        except Stale as exc:
            raise Refused(str(exc), 409)
        except ValueError as exc:
            raise Refused(str(exc), 400)
        record["project"] = proj.get("pid") or key
        info["answer"] = {k: record.get(k) for k in ("key", "choice", "comment", "question", "asked")}
        # hub-answers.md is written first: an answer listed there without its entry asks for nothing, while an entry
        # without its line is treated as unconfirmed, so a failure between the two writes is safe either way.
        return {"answers": lambda old: append_answer(old, today, record),
                "decisions:" + key: lambda old: access.answer(proj, old or "", question, choice, comment, today)[0]}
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


def plan_change(paths, change, info=None):
    """Return {file id: function(old text) -> new text} for one change from the panel, or raise Refused.

    info, when given, receives what the page needs to show the result of an answer or a utility task."""
    info = {} if info is None else info
    if change.get("kind") in ("answer", "utility"):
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
        for sec, lab, v in values:
            fields = {l.lower(): c for l, _d, c in HUB_FIELDS.get(sec, [])}
            if lab.lower() not in fields or not _valid(fields[lab.lower()], str(v)):
                raise Refused("%s: %s is not a valid value for %s." % (sec, v, lab), key="invalid value",
                              args={"section": str(sec), "value": str(v), "label": str(lab)})

        def fn(old):
            text = old if old is not None else default_settings_text()
            for sec, lab, v in values:
                text = set_section_value(text, sec, lab, str(v))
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
    if kind == "cache":
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"hub": lambda old: set_section_value(old if old is not None else default_settings_text(), "Data and privacy", "Clear token cache", stamp)}
    if kind == "you":
        label, value = you_line(change.get("field"), change.get("value") or "")
        return {fid: (lambda old, l=label, v=value: set_personalize(old or "", l, v)) for fid in host_ids(change.get("hosts"))}
    if kind == "assistant":
        host = change.get("host")
        if "global:%s" % host not in files:
            raise Refused("No enabled assistant file for %s." % host, key="no assistant file", args={"host": str(host)})
        label, value = assistant_lines(host, change.get("field"), change.get("value"))
        return {"global:" + host: lambda old: set_personalize(old or "", label, value)}
    if kind == "review":
        value = REVIEW_SELF if change.get("value") == "self" else REVIEW_BLIND
        return {fid: (lambda old: set_personalize(old or "", "Decision review", value)) for fid in host_ids(change.get("hosts"))}
    if kind == "item":
        host = change.get("host")
        fid = "global:%s" % host
        if fid not in files:
            raise Refused("No enabled assistant file for %s." % host, key="no assistant file", args={"host": str(host)})
        key = change.get("key") or ""
        text = read_text(files[fid]) or ""
        default_name = dict((h, f) for h, _l, f in HOSTS)[host]
        default_text = read_text(os.path.join(paths.defaults_dir, default_name)) if paths.defaults_dir else None
        item = next((it for it in instruction_items(text, default_text) if it["key"] == key), None)
        if item is None:
            raise Refused("No instruction named '%s' in %s." % (key, files[fid]), 404)
        new = item["default"] if change.get("reset") else str(change.get("text") or "")
        if change.get("reset") and not item["default"]:
            raise Refused("The kit has no default for this instruction.")
        if item["rail"] and not change.get("confirm"):
            raise Refused("This instruction is %s. Confirm the change first." % RAIL_TEXT[item["rail"]], 428, rail=item["rail"],
                          key="confirm rail first", args={"rail": item["rail"]})
        return {fid: lambda old: set_paragraph(old or "", key, new, default_text)}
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
            plan["hub"] = lambda old: set_section_value(old if old is not None else default_settings_text(), "Appearance", "Interface language", code)
        return plan
    if kind == "project":
        folder, hidden = change.get("folder") or "", bool(change.get("hidden"))
        return {"projects": lambda old: set_project_hidden(old or "", folder, hidden)}
    if kind == "retention":
        days = change.get("days")
        return {"claude-settings": lambda old: set_retention(old, days)}
    raise Refused("Unknown change: %s" % kind)


class Writer:
    """Applies changes to the allowed files: each file is backed up before its first change in this session,
    re-read just before writing, refused when it changed since the page read it, and written atomically."""

    def __init__(self, paths):
        self.paths = paths
        self.stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.backed = set()
        self.lock = threading.Lock()

    def backup(self, fid, path):
        if path in self.backed or not os.path.isfile(path):
            return
        d = os.path.join(self.paths.builder, "backups", self.stamp)
        os.makedirs(d, exist_ok=True)
        shutil.copy2(path, os.path.join(d, fid.replace(":", "-") + "-" + os.path.basename(path)))
        self.backed.add(path)

    def apply(self, change, base, info=None):
        """Apply one change; base maps each file id to the hash the page read. Returns {file id: new hash}.

        info, when given, receives what the page shows about an answer or a utility task (see plan_change)."""
        with self.lock:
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
                now = file_hash(path)
                if now != seen:
                    raise Refused("%s changed since the page read it. Reload the settings and try again." % path, 409, file=fid,
                                  key="file changed", args={"file": path})
                old = read_text(path)
                try:
                    news[fid] = (path, fn(old), old)
                except Stale as exc:
                    raise Refused(str(exc), 409)
                except ValueError as exc:
                    raise Refused(str(exc), 400)
            out = {}
            for fid, (path, text, old) in news.items():
                if text == old:
                    out[fid] = file_hash(path)
                    continue
                if file_hash(path) != base[fid]:  # a last look, just before the write
                    raise Refused("%s changed since the page read it. Reload the settings and try again." % path, 409, file=fid,
                                  key="file changed", args={"file": path})
                self.backup(fid, path)
                atomic_write_text(path, text)
                out[fid] = file_hash(path)
            return out


# ---------------------------------------------------------------- the local service
LAUNCHER_PREFIX = "kit-hub-launch-"


class HubService:
    """A local HTTP service for the hub page. It listens on 127.0.0.1 only, on a free port, and stops on request or
    after idle seconds without a request.

    Its secrets never appear on a command line, in output or in a URL, since other programs of the same user can read
    those and a URL stays in browser history. The browser opens an owner-only launcher file holding a one-time nonce,
    posts it once to /launch and receives an HttpOnly session cookie. Reading the state needs that cookie; a write
    also needs an Origin header naming this service, so no other page in the browser can make one."""

    def __init__(self, paths, page, version="", idle=1800, port=0):
        self.paths = paths
        self.page = page
        self.version = version
        self.idle = idle
        self.session = secrets.token_urlsafe(32)
        self.nonce = secrets.token_urlsafe(32)
        self.launcher = None
        self.writer = Writer(paths)
        self.last = time.time()
        self.stopping = False
        self.nonce_lock = threading.Lock()
        svc = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "KitHub"
            sys_version = ""

            def log_message(self, *_a):
                pass

            def _send(self, status, body, ctype="application/json; charset=utf-8"):
                data = body if isinstance(body, bytes) else (json.dumps(body) if not isinstance(body, str) else body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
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
                if url.path == "/":
                    # The page holds no secret, and right after /launch the browser may load it without the cookie.
                    try:
                        html = svc.page()
                    except Exception as exc:  # the hub page is missing or unreadable
                        return self._send(500, str(exc), "text/plain; charset=utf-8")
                    return self._send(200, inject(html), "text/html; charset=utf-8")
                if url.path == "/api/state":
                    if not self._session_ok():
                        return self._send(403, {"error": "Not connected. Start the hub again with trail.py serve."})
                    return self._send(200, state(svc.paths, svc.version))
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
                    return self._send(403, "This launcher was used already. Run trail.py serve again to open the hub.",
                                      "text/plain; charset=utf-8")
                svc.remove_launcher()
                self.send_response(303)
                self.send_header("Location", "/")
                # No Domain and no Expires: the cookie stays with this host and ends with the browser session.
                self.send_header("Set-Cookie", "%s=%s; HttpOnly; SameSite=Strict; Path=/" % (svc.cookie_name, svc.session))
                self.send_header("Content-Length", "0")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()

            def do_POST(self):
                svc.last = time.time()
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    n = -1
                if n < 0 or n > MAX_BODY:
                    self.close_connection = True
                    return self._send(413, {"error": "Too large."})
                # The body is read before any refusal: a reply sent over an unread body resets the connection on Windows.
                raw = self.rfile.read(n)
                if not self._host_ok():
                    return self._send(403, {"error": "This service answers only %s." % svc.origin})
                path = urlsplit(self.path).path
                if path == "/launch":
                    return self._launch(raw)
                # Every other POST writes or stops the service, so it must come from the hub page itself.
                if not self._origin_ok(True):
                    return self._send(403, {"error": "This service accepts changes only from the hub page at %s." % svc.origin})
                if not self._session_ok():
                    return self._send(403, {"error": "Not connected. Start the hub again with trail.py serve."})
                try:
                    body = json.loads(raw.decode("utf-8") or "{}")
                except ValueError:
                    return self._send(400, {"error": "Not JSON."})
                if path == "/api/stop":
                    svc.stopping = True
                    return self._send(200, {"ok": True})
                if path == "/api/change":
                    info = {}
                    try:
                        hashes = svc.writer.apply(body.get("change") or {}, body.get("base") or {}, info)
                    except Refused as exc:
                        return self._send(exc.status, dict({"error": str(exc)}, **exc.extra))
                    return self._send(200, {"ok": True, "hashes": hashes, "info": info, "state": state(svc.paths, svc.version)})
                return self._send(404, {"error": "Not found."})

            def do_PUT(self):
                self._send(405, {"error": "Not allowed."})

            do_DELETE = do_PUT

        self.server = HTTPServer(("127.0.0.1", port), Handler)
        self.server.timeout = 0.5
        self.port = self.server.server_address[1]

    @property
    def origin(self):
        return "http://127.0.0.1:%d" % self.port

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


def inject(html):
    """Tell the hub page that the service is live and let it call back to the page's own origin.

    The meta tag carries no secret: the page's calls are authorised by the session cookie, which scripts cannot read."""
    html = html.replace("default-src 'none';", "default-src 'none'; connect-src 'self';", 1)
    return html.replace("<head>", "<head>\n<meta name=\"kit-service\" content=\"cookie\">", 1)


# ---------------------------------------------------------------- interface strings no pack carries yet
# English for the hub's newer words. The tracker lays them under the English pack, so every language shows them in
# English, marked as English, until its pack has its own words for these keys.
UI_EN = {
    "all time": "all time",
    "all time button": "All time",
    "window range": "Enter a number of days from 1 to 3650.",
    "one day window": "1 day",
    "days unit": "days",
    "number of days": "Number of days",
    "week": "Week",
    "week of": "Week of {day}",
    "no tokens window": "No token counts in the time window ({window}).",
    "chart window label": "Tokens over {window}, stacked by assistant. Show as table lists the values.",
    "time window default help": "The time window the hub opens with. Each view can show another one with the control by its figures.",
    "view help": "These change this page at once. They are kept in hub-settings.md, or in this browser when the hub was opened as a file.",
    "saved in browser": "Saved in this browser",
    "saving view only": "View settings are kept in this browser; other changes become text to paste",
    "open from shortcut": "Open the hub from its shortcut to save changes.",
    "saving shortcut help": "This page was opened as a file, so it cannot save to your files. Open the hub from its desktop shortcut to save "
                            "changes, or run this in a terminal and use the page it opens:",
    "project settings": "Project settings",
    "project settings help": "Settings for this project only. The hub settings, behind the gear at the top, apply to every project.",
    "records language project help": "The language this project keeps its records in. Choosing another asks the assistant to switch them at "
                                     "the start of its next session here.",
    "hide project help": "Clear this to hide the project from the hub. It disappears at the next render; your projects list keeps it.",
    "hide needs list": "Only a project in your projects list, {file}, can be hidden.",
    "project id": "Project id",
    "folder": "Folder",
    "group in progress": "In progress",
    "group next": "Next",
    "group blocked": "Blocked",
    "group done": "Done",
    "no task details": "No more details in the status record.",
    "save answer": "Save answer",
    "answer saved": "Saved. The answer is in the project's decisions record, and the assistant picks it up at its next session.",
    "answered in hub": "Answered in the kit hub: {choice}.",
    "answered short": "Answered",
    "your comment": "your written answer",
    "answer empty": "Choose an option or write an answer first.",
    "answer how live": "Write a comment first if you like, then choose an option. Choosing saves the answer to the project's decisions record.",
    "answer how live text": "Write your answer, then save it to the project's decisions record.",
    "answer how file": "Choose an option, add a comment if you like, then copy the answer into your assistant's chat. To save answers "
                       "directly, open the hub from its desktop shortcut.",
    "answer why default": "answered by the user in the kit hub",
    "no project": "The hub has no registered project {id} it may write to.",
    "outside project": "{file} is not inside its project folder, or a link leads to it, so it was left unchanged.",
    "utility tidy button": "Ask the assistant to tidy the records",
    "utility tidy": "Tidy the records",
    "utility tidy why": "run the tidy-records skill on the decisions and lessons records",
    "utility mark": "(asked from the kit hub)",
    "utility added": "Added the task \"{title}\" to the project's status record. The assistant picks it up like any other task.",
    "utility exists": "The task \"{title}\" is already open, so nothing was added.",
    "utility added row": "Added from the kit hub just now. The list shows it in full after the next render.",
    "utility open row": "Open in the status record. The list shows it in full after the next render.",
    "instructions help short": "What each paragraph of your assistant's global instructions does. Select Edit to change one.",
    "all match kit": "All {n} instructions match the kit's own text.",
    "some match kit": "{n} of {m} instructions match the kit's own text. The others are marked below.",
    "rail mark": "Safety rail",
    "rail explained": "marks a paragraph that protects your work. You confirm before a change to it is saved.",
    "own instruction": "A paragraph you or an assistant added. It is not part of the kit.",
    "reset to kit": "Reset to the kit's text",
    "edit": "Edit",
    "instr cat startup": "Start-up",
    "instr cat folder": "Folder check",
    "instr cat records": "Records",
    "instr cat safety": "Safety",
    "instr cat language": "Language",
    "instr cat own": "Your own additions",
    "instr load protocol": "Load the Builder protocol",
    "instr load protocol summary": "Brings the shared rules in builder-protocol.md into every conversation.",
    "instr read protocol": "Follow the Builder protocol",
    "instr read protocol summary": "Tells the assistant to read and follow the shared protocol, even when it was not loaded by itself.",
    "instr project files": "Use the project's own instructions",
    "instr project files summary": "Points the assistant to the project's instruction file and its five record files.",
    "instr reply opening": "Start every reply with the codename",
    "instr reply opening summary": "Puts the assistant's codename and the orchestrator mark first, so a missing opening tells you the "
                                   "instructions did not load.",
    "instr start by itself": "Start as a Builder without being asked",
    "instr start by itself summary": "Looks for Builder records in the folder at the first message, with no command from you.",
    "instr confirm at start": "Confirm the project at start",
    "instr confirm at start summary": "Names the project, folder, instructions and records it loaded before it continues your task.",
    "instr find the folder": "Find the project folder first",
    "instr find the folder summary": "Takes the nearest folder with a status record as the project and reads only that record before "
                                     "anything else.",
    "instr add identity": "Add a missing project identity",
    "instr add identity summary": "When the status record has no Project block, asks to add one and does nothing else until you answer.",
    "instr compare folders": "Stop when the folder does not match",
    "instr compare folders summary": "Compares the folder with the conversation and the recorded project root, and asks you when they differ.",
    "instr wait for answer": "Wait for your answer before writing",
    "instr wait for answer summary": "Writes nothing until you pick one of the numbered options; a plain yes is not an answer.",
    "instr register fresh": "Set up a new empty folder",
    "instr register fresh summary": "In a new conversation in a folder without records, copies the five records there and carries on.",
    "instr ask elsewhere": "Ask before writing anywhere else",
    "instr ask elsewhere summary": "Where a folder has no identity or belongs to another project, creates no task or record without asking.",
    "instr read before edit": "Read lessons and decisions before the first edit",
    "instr read before edit summary": "Reads both records in full before it changes any file, and says which entry applies.",
    "instr checkpoint": "Save a checkpoint before reporting",
    "instr checkpoint summary": "Updates the status record and the journal, commits, and ends the reply with \"checkpoint saved\".",
    "instr respect records": "Respect your instructions and records",
    "instr respect records summary": "Keeps to your existing instructions and project records, and confirms what it loaded at start.",
    "instr keep permissions": "Keep the assistant's permissions",
    "instr keep permissions summary": "Works within the permissions you set for the assistant and respects your existing instructions.",
    "instr language": "Use your language",
    "instr language summary": "Replies in your Language and writes each project's records in its own records language.",
    "your theme": "yours",
    "settings theme": "from hub-settings.md",
    "theme help": "The kit's themes, and yours from {folder}. Ask your assistant to make one: it follows the create-theme skill.",
    "brand heading": "Name and logo",
    "brand help": "What the header and the browser tab show. Use your own name and logo to make the hub yours.",
    "product name": "Name",
    "product name help": "Shown in the header and the browser tab. Kit hub shows in your Language.",
    "product name rule": "Use 1 to 40 characters, without < > { or }.",
    "logo": "Logo",
    "logo of theme": "The theme's logo",
    "logo of brand": "Your logo",
    "logo brand found": "Your logo is {file}.",
    "logo brand missing": "To use your own logo, save it as {file} (or logo.png, at most 200 KB) and render the hub again.",
    "show logo": "Show the logo",
    "token overrides": "Token overrides",
    "token overrides help": "A token override sets one design token over the theme, such as --kh-accent. THEMING.md lists every token.",
    "both modes": "Both modes",
    "remove": "Remove",
    "no token overrides": "No token overrides.",
    "token name": "Token name",
    "token value": "Token value",
    "token mode": "Mode",
    "add override": "Add an override",
    "token name rule": "A token name looks like --kh-button-primary-bg.",
    "token value rule": "Use a colour, size or other value without url(), braces or semicolons.",
    "paste token": "In {file}, under ## Token overrides, set the line - {label}: {value}",
    "paste token remove": "In {file}, under ## Token overrides, remove the line for {label}",
    "invalid token": "{token} is not a design token of the kit.",
    "invalid token value": "{value} is not an allowed value for {token}.",
}
