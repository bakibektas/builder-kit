#!/usr/bin/env python3
# ABOUTME: Installs, updates and checks the Builder Kit from an answers file, through a plan the owner reads first.
# ABOUTME: Also moves one project's records from an earlier kit to the current format without losing a word.
"""The Builder Kit installer. It uses only Python's standard library.

    python install.py answers            write the answers file, with defaults and any earlier answers
    python install.py plan               read the answers, look at this computer, write the plan files
    python install.py choose a3 merge    record one choice in the plan files
    python install.py apply              back up, then write exactly what the plan lists
    python install.py verify [folder]    check the installed files, or one migrated project
    python install.py migrate <folder>   plan the move of one project's records to the current format
    python install.py check [--line]     compare the kit texts with their approved versions
    python install.py approve <file>     the owner approves a kit text as it is now (asks in a terminal)
    python install.py repair <id> accept|approved|kit   carry out the owner's choice on a change
                                         (accept asks in a terminal; the restores do not)
    python install.py detect <assistant>   say whether it is installed, and where to get it when not
    python install.py locate <assistant> <folder or program>   record where it is installed
    python install.py enable <assistant>   turn one assistant on: everything the kit gives it
    python install.py disable <assistant> --yes   turn it off: every kit text out, with a backup

Each command writes only the files its line names. `plan` and `migrate` write the plan files
and nothing else. `check` writes only ~/.builder/kit-integrity.json. The same answers and the
same files on this computer give the same plan, byte for byte.

Exit codes: 0 done; 1 refused, with the reason printed and nothing written; 2 a command-line
mistake; 3 verify or check found differences; 4 apply failed and put every file back from its
backup. `check` never fails a session: when it cannot run, it prints one line and exits 0.

The home folder is the user's own. For a test or a scratch profile, give --home, or set
BUILDER_KIT_HOME (and BUILDER_KIT_CLAUDE_DIR, BUILDER_KIT_CODEX_DIR, BUILDER_KIT_GEMINI_DIR,
BUILDER_KIT_GROK_DIR for the assistants' folders). With another home, CLAUDE_CONFIG_DIR,
CODEX_HOME and GROK_HOME are ignored, so a scratch run can never reach the real profile
through them.
"""

import argparse
import base64
import difflib
import hashlib
import importlib.util
import json
import os
import plistlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import zlib
from datetime import date, datetime
from pathlib import Path

# Windows otherwise starts a program found in the current folder before PATH, so a project folder holding git.exe
# would run it. This covers every program the installer starts, and those started by programs it starts.
os.environ.setdefault("NoDefaultCurrentDirectoryInExePath", "1")


def program_path(name):
    """Return the absolute path of a program on PATH, or None.

    Only absolute PATH folders count: an empty entry, "." or a relative folder would name the current folder, which
    shutil.which also searches first on Windows before Python 3.12."""
    exts = [""]
    if os.name == "nt":
        known = [e for e in os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(os.pathsep) if e]
        exts = ([""] if os.path.splitext(name)[1].upper() in [e.upper() for e in known] else []) + known
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        folder = folder.strip().strip('"')
        if not folder or not os.path.isabs(folder):
            continue
        for ext in exts:
            cand = os.path.join(folder, name + ext)
            if os.path.isfile(cand) and os.access(cand, os.X_OK):
                return cand
    return None


_GIT = []


def git_program():
    """Return Git's absolute path, looked up once per run, or None when Git is not installed."""
    if not _GIT:
        _GIT.append(program_path("git"))
    return _GIT[0]


HOSTS = ("claude", "codex", "antigravity", "grok", "grok-desktop")
HOST_LABEL = {"claude": "Claude Code", "codex": "Codex", "antigravity": "Antigravity CLI", "grok": "Grok Build",
              "grok-desktop": "Grok Build Desktop"}
ENTRY_NAME = {"claude": "CLAUDE.md", "codex": "AGENTS.md", "antigravity": "GEMINI.md", "grok": "AGENTS.md",
              "grok-desktop": "plugins/local/builder-kit/rules/builder-kit.mdc"}
# The kit's own file each entry comes from: Codex and Grok Build both read an AGENTS.md, in different words.
# The desktop app reads the same words as the terminal tool, with the rule front matter the app requires.
KIT_ENTRY = {"claude": "global/CLAUDE.md", "codex": "global/AGENTS.md", "antigravity": "global/GEMINI.md",
             "grok": "global/GROK.md", "grok-desktop": "global/GROK.md"}
ROLE_FILES = {"claude": ("builder-helper.md", "builder-reviewer.md"),
              "codex": ("builder_helper.toml", "builder_reviewer.toml"),
              "antigravity": ("builder-helper.md", "builder-reviewer.md"),
              "grok": ("builder-helper.md", "builder-reviewer.md"),
              "grok-desktop": ("builder-helper.md", "builder-reviewer.md")}
# The desktop app's helpers are the terminal tool's role files; there is no second copy of those words.
ROLE_SOURCE = {"grok-desktop": "grok"}
HOOK_TEMPLATE = {"claude": "claude-settings.json", "codex": "codex-hooks.json", "antigravity": "antigravity-hooks.json",
                 "grok": "grok-hooks.json", "grok-desktop": "grok-desktop-hooks.json"}
# The key whose object maps hook events to entries. Antigravity CLI reads each top-level key as a named hook, so the
# kit's events sit under a name of their own there and the user's named hooks stay apart.
HOOK_BOX = {"claude": "hooks", "codex": "hooks", "antigravity": "builder-kit", "grok": "hooks", "grok-desktop": "hooks"}
# The desktop app applies every file in a plugin's rules folder. One file, with this front matter, is the whole rule.
DESKTOP_RULE_HEAD = ("---\n"
                     "description: Builder Kit instructions for the Grok Build desktop app\n"
                     "alwaysApply: true\n"
                     "---\n")
# The rule's other texts sit in the plugin's builder/, as the app would register them as rules in rules/. Only the
# desktop rule carries this line, so the instruction files the other assistants read stay within their size.
DESKTOP_RULE_NOTE = ('In the Grok Build desktop app, "beside this file" in this rule means in '
                     '`~/.cursor/plugins/local/builder-kit/builder/`.\n\n')
# The app's own bundle. A folder named like the app is not enough; the identifier is.
GROK_APP_BUNDLE = "com.todesktop.230313mzl4w4u92"
DESKTOP_APP_NAMES = ("Grok Build.app", "Cursor.app")
OPTIONAL_SKILLS = ("full-audit", "job-search-research")
RECORDS = ("STATUS.md", "JOURNAL.md", "DECISIONS.md", "LESSONS.md", "RESEARCH.md")
ARCHIVE_OF = {"STATUS.md": "journal-archive.md", "JOURNAL.md": "journal-archive.md",
              "DECISIONS.md": "decisions-archive.md", "LESSONS.md": "lessons-archive.md",
              "RESEARCH.md": "research-archive.md"}
ENTRY_SIDE = "builder-kit-entry.md"
READ_LINE = "Read builder-kit-entry.md beside this file and follow its Builder protocol."
KEPT_MARK = "<!-- Your own instructions, kept from your earlier file by the Builder Kit installer. -->"
TO_FILL = "<to fill in>"
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", "target", ".tmp", ".next"}

PLAN_MD, PLAN_JSON = "install-plan.md", "install-plan.json"
ANSWERS_MD = "install-answers.md"
MANIFEST = "kit-manifest.json"

EXIT_OK, EXIT_REFUSED, EXIT_USAGE, EXIT_DIFFERS, EXIT_ROLLED_BACK = 0, 1, 2, 3, 4

VERSION_RE = re.compile(r"(?m)^Kit version (\d+(?:\.\d+)*)")
PERSONALIZE_RE = re.compile(r"(<!--\s*PERSONALIZE\b.*?-->)(.*?)(<!--\s*/PERSONALIZE\s*-->)", re.S)
IMPORT_RE = re.compile(r"(?m)^@(?:\./)?builder-protocol\.md[ \t\r]*$")
# grok-desktop before grok: a hyphen is a word boundary, so grok alone would also match the desktop command.
KIT_HOOK_RE = re.compile(r"trail\.py\"?\s+hook\s+(claude|codex|antigravity|grok-desktop|grok)\b")
# Limit standing edits to the projects list so assistants cannot change integrity records or backups.
NARROW_GRANT = "Edit(~/.builder/projects/**)"


class Refused(Exception):
    """The command will not go ahead; the message says why in plain words, and nothing was written."""



def plain_ends(text):
    """Return text with Windows line ends made plain, so a line pattern matches the whole line.

    A checkout on Windows may keep a carriage return before each line end. A `$` anchor stops
    before that return, and the line looks unchanged."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def norm(text):
    """Return text with Windows line ends made plain, trailing spaces cut and trailing blank lines dropped.

    Every comparison with the kit's own text goes through this, so a copy that only gained
    different line ends still counts as the kit's text. A bare carriage return is trailing
    space, not a new line: a file whose line ends were converted twice must still match."""
    return "\n".join(l.rstrip() for l in text.replace("\r\n", "\n").split("\n")).rstrip("\n")


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode("utf-8")).hexdigest()


def text_sha12(text):
    return sha(norm(text))[:12]


def paragraphs(text):
    return [p for p in re.split(r"\n[ \t]*\n", norm(text)) if p.strip()]


def para_sha12(p):
    return sha(" ".join(p.split()))[:12]


def join_paragraphs(paras, like=""):
    """Return paragraphs as one text, with the Windows line ends of `like` when it has them."""
    text = "\n\n".join(paras) + "\n"
    return text.replace("\n", "\r\n") if "\r\n" in like else text


# A language pack is one run of `- key = value` lines. It has no blank line the paragraph merge can use, so the move
# of an old pack's Interface section compares keys, not paragraphs.
PACK_ENTRY = re.compile(r"^-\s+(\S.*?)\s+=\s+(\S.*?)\s*$")


def pack_has_interface(text):
    """True when text still holds the hub's Interface section, wherever it sits in the file."""
    plain = plain_ends(text or "")
    return plain.startswith("## Interface\n") or plain == "## Interface" or "\n## Interface\n" in plain


def split_pack_text(text):
    """Return (record words, interface section or None).

    The words are the bytes before the Interface heading, and the interface section starts at that heading. A file
    with no such heading returns its text and None. Both parts end with a newline when they are not empty."""
    plain = plain_ends(text or "")
    if plain.startswith("## Interface\n") or plain == "## Interface":
        ui = plain if plain.endswith("\n") else plain + "\n"
        return "", ui
    at = plain.find("\n## Interface\n")
    if at < 0:
        if not plain:
            return "", None
        return plain if plain.endswith("\n") else plain + "\n", None
    return plain[:at + 1], plain[at + 1:]


def pack_map(text):
    """Return {key: value} of the `- key = value` lines, first occurrence of a key wins."""
    found = {}
    for line in plain_ends(text or "").split("\n"):
        m = PACK_ENTRY.match(line)
        if m and m.group(1) not in found:
            found[m.group(1)] = m.group(2)
    return found


def pack_changed(base, other):
    """Return the keys whose value was added, removed or edited between base and other."""
    a, b = pack_map(base), pack_map(other)
    return {k for k in set(a) | set(b) if a.get(k) != b.get(k)}


def merge_pack(base, mine, kit):
    """Return (text, clean) by merging `- key = value` lines onto the kit's text.

    A key the owner changed and the kit did not keeps the owner's value. A key both changed keeps the owner's value
    and is not clean. The kit's other lines stay, so a heading the kit wrote is the one installed. A key only the
    owner has is kept at the end."""
    base_m, mine_m, kit_m = pack_map(base), pack_map(mine), pack_map(kit)
    keep, clean = {}, True
    for key, value in mine_m.items():
        old, new = base_m.get(key), kit_m.get(key)
        if key not in base_m:
            if key not in kit_m:
                keep[key] = value
            elif value != new:
                keep[key] = value
                clean = False
            continue
        if value != old:
            keep[key] = value
            if key not in kit_m or new != old:
                clean = False
    lines = plain_ends(kit or "").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    out, seen = [], set()
    for line in lines:
        m = PACK_ENTRY.match(line)
        if m and m.group(1) in keep and m.group(1) not in seen:
            out.append("- %s = %s" % (m.group(1), keep[m.group(1)]))
            seen.add(m.group(1))
        else:
            out.append(line)
    for key, value in mine_m.items():
        if key in keep and key not in seen:
            out.append("- %s = %s" % (key, value))
    text = "\n".join(out)
    return (text + "\n" if text else ""), clean


def with_line_ends(text, like):
    """Return text encoded as UTF-8, with the Windows line ends of like when it has them."""
    body = plain_ends(text or "")
    if body and not body.endswith("\n"):
        body += "\n"
    if like and "\r\n" in like:
        body = body.replace("\n", "\r\n")
    return body.encode("utf-8")


def _matches(a, b):
    """Return {index in a: index in b} for the paragraph keys the two lists share, in order."""
    out = {}
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for n in range(blk.size):
            out[blk.a + n] = blk.b + n
    return out


def added_paragraphs(base, mine):
    """Return the keys of the paragraphs mine added to base, or None when mine also changed or removed one of base's."""
    kb, km = [para_sha12(p) for p in base], [para_sha12(p) for p in mine]
    added = []
    for op, _i1, _i2, j1, j2 in difflib.SequenceMatcher(None, kb, km, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            return None
        if op == "insert":
            added.extend(km[j1:j2])
    return added


def insert_own(old, new, own, end_mark=None):
    """Return the paragraph list new with each paragraph of old whose key is in own placed after the paragraph that
    came before it in old.

    When that paragraph is gone from new, the one before it is tried, and so on; a paragraph with none left goes to
    the end, after end_mark when one is given. A paragraph that followed end_mark in old goes to the end too, so the
    end group keeps its mark."""
    new_keys = set(para_sha12(p) for p in new)
    mark = para_sha12(end_mark) if end_mark else None
    after, tail, anchors = {}, [], []
    for p in old:
        k = para_sha12(p)
        if k not in own:
            anchors.append(k)
            continue
        spot = None
        for a in reversed(anchors):
            if a == mark:
                break
            if a in new_keys:
                spot = a
                break
        (after.setdefault(spot, []) if spot else tail).append(p)
    out, placed = [], set()
    for p in new:
        k = para_sha12(p)
        out.append(p)
        if k in after and k not in placed:
            placed.add(k)
            out.extend(after[k])
    if tail:
        out += ([end_mark] if end_mark and end_mark not in out else []) + tail
    return out


PREFS_MARK = "<!-- Builder Kit: the preferences block -->"


def _marked(text):
    """Return an entry with its preferences block as one placeholder paragraph, so paragraphs compare without it."""
    return PERSONALIZE_RE.sub(lambda _m: "\n\n" + PREFS_MARK + "\n\n", text, count=1)


def _unmarked(text, block):
    return text.replace(PREFS_MARK, block, 1)


def merge_paragraphs(base, mine, kit):
    """Merge the user's changes (base to mine) with the kit's (base to kit), paragraph by paragraph.

    Returns (paragraphs, clean). Where both changed the same paragraphs differently the merge is not clean: the
    user's paragraphs stay, followed by the kit's that the user's do not already hold, so no word of either is lost."""
    key = para_sha12
    kb, km, kk = [key(p) for p in base], [key(p) for p in mine], [key(p) for p in kit]
    am, ak = _matches(kb, km), _matches(kb, kk)
    out, clean, i, jm, jk = [], True, 0, 0, 0
    for x in [x for x in range(len(base)) if x in am and x in ak] + [None]:
        if x is None:
            seg = (kb[i:], mine[jm:], kit[jk:])
        elif am[x] < jm or ak[x] < jk:
            continue
        else:
            seg = (kb[i:x], mine[jm:am[x]], kit[jk:ak[x]])
        b, m_seg, k_seg = seg
        m_keys, k_keys = [key(p) for p in m_seg], [key(p) for p in k_seg]
        if m_keys == b:
            out += k_seg
        elif k_keys == b or m_keys == k_keys:
            out += m_seg
        elif not b:
            # Both added text at the same place: the user's comes first, next to the paragraph it followed.
            out += m_seg + k_seg
        else:
            clean = False
            out += m_seg + [p for p, k in zip(k_seg, k_keys) if k not in m_keys]
        if x is not None:
            out.append(mine[am[x]])
            i, jm, jk = x + 1, am[x] + 1, ak[x] + 1
    return out, clean


def read_bytes(path):
    try:
        return Path(path).read_bytes()
    except OSError:
        return None


def read_text(path):
    data = read_bytes(path)
    if data is None:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def fwd(path):
    return str(path).replace("\\", "/")


def fence(body, lang=""):
    """Return body inside a Markdown fence longer than any backtick run it holds, so the copy stays word for word."""
    run = max([len(m) for m in re.findall(r"`+", body)] + [2]) + 1
    return "`" * run + lang + "\n" + body + ("" if body.endswith("\n") else "\n") + "`" * run


def fenced_form(text):
    """Return text as fence() stores it: with a final line end."""
    return text if text.endswith("\n") else text + "\n"


def udiff(before, after, name):
    a = [] if before is None else before.replace("\r\n", "\n").split("\n")
    b = [] if after is None else after.replace("\r\n", "\n").split("\n")
    return "\n".join(difflib.unified_diff(a, b, "now/" + name, "after/" + name, lineterm=""))


def decode(data):
    if data is None:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None



GLOB_CHARS = re.compile(r"[*?\[{]")
TOML_TOKEN = re.compile(r'"(?:[^"\\\n]|\\.)*"|\'[^\'\n]*\'|#[^\n]*|\]')


def _fold(path):
    return path.lower() if os.name == "nt" else path


def _absolute(path, home):
    """Return path with forward slashes, ~ expanded and a Windows drive as c:/, or None when it is relative."""
    p = path.strip().replace("\\", "/")
    h = fwd(home)
    if p == "~" or p.startswith("~/"):
        p = h + p[1:]
    elif p.startswith("//"):
        # Claude Code writes an absolute path with two slashes, and a Windows drive as //c/... .
        p = p[1:]
        if re.match(r"^/[A-Za-z](/|$)", p):
            p = p[1] + ":" + (p[2:] or "/")
    if re.match(r"^/[A-Za-z]:", p):
        p = p[1:]
    if re.match(r"^[A-Za-z]:(/|$)", p) or p.startswith("/"):
        return p
    return None


def _reaches(path, home):
    """True when path, a folder or a glob, is ~/.builder or a folder above it."""
    builder = _fold(fwd(Path(home) / ".builder"))
    glob = GLOB_CHARS.search(path)
    base = path[:glob.start()] if glob else path
    if glob and not base.endswith("/"):
        base = base.rsplit("/", 1)[0] + "/" if "/" in base else ""
    base = _fold(base).rstrip("/")
    return base == builder or builder.startswith(base + "/") or (glob is not None and not base)


def claude_rule_covers(rule, home):
    """True for a Claude Code Edit or Write allow rule whose path reaches ~/.builder or a folder above it.

    The rule's path may use ~, // for an absolute path, backslashes or a trailing slash. A single leading slash anchors
    at the settings folder, so it counts only when it spells out the home folder itself."""
    m = re.match(r"^\s*(Edit|Write)\((.*)\)\s*$", rule, re.S)
    if not m:
        return False
    raw = m.group(2).strip()
    path = _absolute(raw, home)
    if path is None:
        return False
    one_slash = raw.replace("\\", "/").startswith("/") and not raw.startswith("//")
    if one_slash and not _fold(path).startswith(_fold(fwd(home))):
        return False
    return _reaches(path, home)


def _toml_value(token):
    if token.startswith("'"):
        return token[1:-1]
    try:
        return json.loads(token)
    except ValueError:
        return token[1:-1]


def _codex_root_reaches(token, home):
    path = _absolute(_toml_value(token), home)
    return path is not None and _reaches(path.rstrip("/") or "/", home)


def _same_root(token, root, home):
    a, b = _absolute(_toml_value(token), home), _absolute(root, home)
    return a is not None and b is not None and _fold(a.rstrip("/")) == _fold(b.rstrip("/"))


def _line_tokens(line):
    """The string tokens of one line of a TOML array, up to its comment."""
    out = []
    for m in TOML_TOKEN.finditer(line):
        if m.group(0).startswith("#"):
            break
        if m.group(0) != "]":
            out.append(m)
    return out


def narrow_codex_roots(text, home, add):
    """Return (Codex config text, the roots taken out) with every writable root that reaches ~/.builder taken out.

    The roots are those of the [sandbox_workspace_write] table, written on one line or many; every other root, line,
    comment and table stays as it was. add, when given, is a root to add unless the list already holds it."""
    if "\r\n" in text:
        new, dropped = narrow_codex_roots(text.replace("\r\n", "\n"), home, add)
        return (text, dropped) if not dropped and new == text.replace("\r\n", "\n") else (new.replace("\n", "\r\n"), dropped)
    head = re.search(r"(?m)^[ \t]*\[sandbox_workspace_write\][ \t]*(?:#[^\n]*)?$", text)
    new_tok = json.dumps(add) if add else None
    if head is None:
        if not add:
            return text, []
        return text.rstrip("\n") + ("\n\n" if text.strip() else "") + "[sandbox_workspace_write]\nwritable_roots = [%s]\n" % new_tok, []
    nxt = re.compile(r"(?m)^[ \t]*\[\[?[A-Za-z0-9_.\-\"' ]+\]\]?[ \t]*(?:#[^\n]*)?$").search(text, head.end())
    end_of_table = nxt.start() if nxt else len(text)
    key = re.compile(r"(?m)^[ \t]*writable_roots[ \t]*=[ \t]*\[").search(text, head.end(), end_of_table)
    if key is None:
        if not add:
            return text, []
        return text[:head.end()] + "\nwritable_roots = [%s]" % new_tok + text[head.end():], []
    close = next((m for m in TOML_TOKEN.finditer(text, key.end()) if m.group(0) == "]"), None)
    if close is None:
        return text, []
    inner = text[key.end():close.start()]
    dropped, kept = [], []
    lines = inner.split("\n")
    for i, line in enumerate(lines):
        toks = _line_tokens(line)
        if not toks:
            continue
        stay = [m.group(0) for m in toks if not _codex_root_reaches(m.group(0), home)]
        dropped += [_toml_value(m.group(0)) for m in toks if _codex_root_reaches(m.group(0), home)]
        kept += stay
        if len(stay) == len(toks):
            continue
        if not stay:
            lines[i] = None
        else:
            indent = line[:len(line) - len(line.lstrip())]
            lines[i] = indent + ", ".join(stay) + line[toks[-1].end():]
    if add and any(_same_root(t, add, home) for t in kept):
        add = None
    if not dropped and not add:
        return text, []
    if len(lines) == 1:
        body = ", ".join(kept + ([new_tok] if add else []))
    else:
        lines = [ln for ln in lines if ln is not None]
        if add:
            filled = [i for i, ln in enumerate(lines) if _line_tokens(ln)]
            indent = "  "
            if filled:
                last = filled[-1]
                ln = lines[last]
                indent = ln[:len(ln) - len(ln.lstrip())]
                tail = ln[_line_tokens(ln)[-1].end():]
                if not tail.lstrip().startswith(","):
                    lines[last] = ln[:len(ln) - len(tail)] + "," + tail
            at = len(lines) - 1 if not lines[-1].strip() else len(lines)
            lines.insert(at, indent + new_tok + ",")
        body = "\n".join(lines)
    return text[:key.end()] + body + text[close.start():], dropped


TOML_TABLE = re.compile(r"(?m)^[ \t]*\[\[?([^\]\n]+)\]\]?[ \t]*(?:#[^\n]*)?$")
GROK_SKIP_CLAUDE = ("Grok Build skips Claude Code's skills, because the kit puts the same skills where Grok Build reads them; "
                    "your own Claude Code skills stay visible in Claude Code")


def _toml_table(text, name):
    """Return (start, end) of the body of the TOML table [name], or None when the text has no such table."""
    for m in TOML_TABLE.finditer(text):
        if re.sub(r"\s+", "", m.group(1)).replace('"', "") == name and not m.group(0).lstrip().startswith("[["):
            nxt = TOML_TABLE.search(text, m.end())
            return m.end(), nxt.start() if nxt else len(text)
    return None


def _toml_mentions(text, table, key):
    """True when text sets table.key in a form other than a key line inside [table]: a dotted key or an inline table."""
    last = table.rpartition(".")[2]
    lines = [ln for ln in text.split("\n") if not ln.lstrip().startswith("#")]
    return any(re.search(r"\b%s\s*\.\s*%s\b" % (re.escape(last), re.escape(key)), ln) or
               (re.match(r"^\s*%s\s*=\s*\{" % re.escape(last), ln) and key in ln) for ln in lines)


def _toml_set(text, table, line, key):
    """Return (text, True) with line added to [table], made at the end when missing, or (text, False) unchanged when
    the table already sets key."""
    span = _toml_table(text, table)
    if span is None:
        return text.rstrip("\n") + ("\n\n" if text.strip() else "") + "[%s]\n%s\n" % (table, line), True
    body = text[span[0]:span[1]]
    if re.search(r"(?m)^[ \t]*\"?%s\"?[ \t]*=" % re.escape(key), body):
        return text, False
    return text[:span[0]] + "\n" + line + text[span[0]:], True


def grok_config(text, skip_claude_skills, grant):
    """Return (Grok Build config text, the changes made, notes for the owner).

    skip_claude_skills sets `skills = false` in [compat.claude] (docs.x.ai/build/settings/reference) unless the owner
    already set that key; grant, when given, joins the allow list of [permission]. Every other line, comment and table
    stays as it was, and a form the kit cannot edit safely is left alone with a note."""
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    changes, notes = [], []
    if skip_claude_skills:
        span = _toml_table(text, "compat.claude")
        own = span and re.search(r"(?m)^[ \t]*skills[ \t]*=[ \t]*(\S+)", text[span[0]:span[1]])
        if own:
            if own.group(1) != "false":
                notes.append("you set `skills = %s` under [compat.claude], so Grok Build lists Claude Code's skills beside the "
                             "kit's own; the kit leaves your setting as it is." % own.group(1))
        elif span is None and (_toml_mentions(text, "compat.claude", "skills") or re.search(r"(?m)^[ \t]*(\[compat\]|compat[ \t]*[.=])", text)):
            notes.append("the [compat.claude] settings are written in a form the installer does not edit; to stop Grok Build "
                         "listing the kit's skills twice, add `skills = false` under [compat.claude] yourself.")
        else:
            text, _done = _toml_set(text, "compat.claude", "skills = false", "skills")
            changes.append(GROK_SKIP_CLAUDE)
    if grant:
        span = _toml_table(text, "permission")
        allow = span and re.search(r"(?m)^[ \t]*allow[ \t]*=[ \t]*\[", text[span[0]:span[1]])
        if span is None and re.search(r"(?m)^[ \t]*permission[ \t]*\.", text):
            notes.append("the [permission] rules are written in a form the installer does not edit; add %s to their allow "
                         "list to let Grok Build edit the projects list without asking." % json.dumps(grant))
        elif not allow:
            text, _done = _toml_set(text, "permission", "allow = [%s]" % json.dumps(grant), "allow")
            changes.append("Grok Build may edit the projects list folder, and nothing else of ~/.builder, without asking")
        else:
            start = span[0] + allow.end()
            close = next((m for m in TOML_TOKEN.finditer(text, start) if m.group(0) == "]"), None)
            values = [_toml_value(m.group(0)) for m in TOML_TOKEN.finditer(text, start, close.start() if close else start)
                      if not m.group(0).startswith("#") and m.group(0) != "]"] if close else None
            if close is None:
                notes.append("the [permission] allow list could not be read, so the installer leaves it alone.")
            elif grant not in values:
                inner = text[start:close.start()]
                sep = "" if not inner.strip() else ("" if inner.rstrip().endswith(",") else ", ")
                text = text[:start] + inner.rstrip() + sep + json.dumps(grant) + text[close.start():]
                changes.append("Grok Build may edit the projects list folder, and nothing else of ~/.builder, without asking")
    return (text.replace("\n", "\r\n") if crlf else text), changes, notes



class Profile:
    """The home folder and each assistant's own folder, with the paths the kit installs into."""

    def __init__(self, home=None, claude_dir=None, codex_dir=None, gemini_dir=None, env=None, grok_dir=None,
                 cursor_dir=None):
        env = os.environ if env is None else env
        given_home = home or env.get("BUILDER_KIT_HOME")
        self.home = Path(given_home or Path.home()).resolve()
        own = not given_home
        self.dirs = {
            "claude": Path(claude_dir or env.get("BUILDER_KIT_CLAUDE_DIR")
                           or (own and env.get("CLAUDE_CONFIG_DIR")) or self.home / ".claude").resolve(),
            "codex": Path(codex_dir or env.get("BUILDER_KIT_CODEX_DIR")
                          or (own and env.get("CODEX_HOME")) or self.home / ".codex").resolve(),
            "antigravity": Path(gemini_dir or env.get("BUILDER_KIT_GEMINI_DIR") or self.home / ".gemini").resolve(),
            "grok": Path(grok_dir or env.get("BUILDER_KIT_GROK_DIR")
                         or (own and env.get("GROK_HOME")) or self.home / ".grok").resolve(),
            # The desktop app's settings folder is ~/.cursor. There is no separate home variable on its pages.
            "grok-desktop": Path(cursor_dir or env.get("BUILDER_KIT_CURSOR_DIR") or self.home / ".cursor").resolve(),
        }

    @classmethod
    def from_record(cls, rec):
        # A record written before the kit knew Grok Build has no "grok" key; its default folder is then the right one.
        return cls(home=rec["home"], claude_dir=rec["claude"], codex_dir=rec["codex"], gemini_dir=rec["antigravity"],
                   grok_dir=rec.get("grok"), cursor_dir=rec.get("grok-desktop"), env={})

    def record(self):
        return {"home": fwd(self.home), "claude": fwd(self.dirs["claude"]), "codex": fwd(self.dirs["codex"]),
                "antigravity": fwd(self.dirs["antigravity"]), "grok": fwd(self.dirs["grok"]),
                "grok-desktop": fwd(self.dirs["grok-desktop"])}

    @property
    def builder(self):
        return self.home / ".builder"

    @property
    def projects_dir(self):
        """The only folder of ~/.builder the assistants may edit: the manifest, the answers the owner gave in the
        hub and the backups sit beside it, out of their reach."""
        return self.builder / "projects"

    @property
    def projects_list(self):
        return self.projects_dir / "projects.md"

    def entry_dir(self, host):
        """Return the folder of the kit's texts read with the instruction file: the protocol, the side entry, the
        project template and the language packs. It is the instruction file's own folder, except for the desktop app,
        which registers every Markdown file under its plugin's rules/ as a rule; there it is the plugin's builder/."""
        if host == "grok-desktop":
            return self.plugin_dir(host) / "builder"
        return self.entry(host).parent

    def legacy_entry_dirs(self, host):
        """Return the folders where an earlier kit put those texts and this one no longer does."""
        return [self.entry(host).parent] if host == "grok-desktop" else []

    def entry(self, host):
        return self.dirs[host] / ENTRY_NAME[host]

    def skills_dir(self, host):
        if host == "claude":
            return self.dirs["claude"] / "skills"
        if host in ("codex", "grok", "grok-desktop"):
            # The terminal tool and the desktop app both read ~/.agents/skills, so with Codex all three share one copy.
            return self.home / ".agents" / "skills"
        return self.dirs["antigravity"] / "config" / "skills"

    def plugin_dir(self, host):
        """The desktop app's local plugin. Other assistants have no plugin folder."""
        return self.dirs[host] / "plugins" / "local" / "builder-kit"

    def agents_dir(self, host):
        if host == "antigravity":
            return self.dirs["antigravity"] / "config" / "agents"
        if host == "grok-desktop":
            return self.plugin_dir(host) / "agents"
        return self.dirs[host] / "agents"

    def hooks_file(self, host):
        if host == "claude":
            return self.dirs["claude"] / "settings.json"
        if host == "codex":
            return self.dirs["codex"] / "hooks.json"
        if host == "grok":
            # Grok Build reads every JSON file in this folder, so the kit's hooks get a file of their own.
            return self.dirs["grok"] / "hooks" / "builder-kit.json"
        if host == "grok-desktop":
            # Plugin hooks are discovered at this path. A manifest hooks field would replace that discovery.
            return self.plugin_dir(host) / "hooks" / "hooks.json"
        return self.dirs["antigravity"] / "config" / "hooks.json"

    def kit_dir(self, host):
        return self.dirs[host] / "builder-kit"

    def private_python(self):
        folder = self.builder / "python"
        return folder / ("python.exe" if os.name == "nt" else "bin/python3")


class Kit:
    """The kit's own files: a checkout, a release package, a tracker copy, or the copy beside an installed entry.

    The last can only migrate and verify, because it carries the template and language packs but not the rest."""

    def __init__(self, root):
        root = Path(root).resolve()
        self.root = root
        if (root / "global").is_dir() and (root / "project-template").is_dir():
            self.full = True
            self.template = root / "project-template"
            self.languages = root / "languages"
        elif (root.parent / "builder-template").is_dir():
            self.full = False
            self.template = root.parent / "builder-template"
            self.languages = root.parent / "builder-languages"
        else:
            raise Refused("This folder holds no Builder Kit: %s. Run install.py from the kit you fetched." % fwd(root))
        self.tracker = root / "tracker" if (root / "tracker" / "trail.py").is_file() else (
            root if (root / "trail.py").is_file() else None)
        self.version = self._version()
        self.packs = self._packs()

    def _version(self):
        for cand in (self.root / "global" / "CLAUDE.md", self.root.parent / "CLAUDE.md"):
            text = read_text(cand) or ""
            m = VERSION_RE.search(text)
            if m:
                return m.group(1)
        if self.tracker:
            m = re.search(r'(?m)^VERSION = "([^"]+)"$', read_text(self.tracker / "trail.py") or "")
            if m:
                return m.group(1)
        return "unknown"

    def _packs(self):
        """Return {code: {"native": name, "english": name, "path": file}} for each language pack."""
        out = {}
        for p in sorted(self.languages.glob("*.md")) if self.languages.is_dir() else []:
            if p.name == "README.md":
                continue
            m = re.match(r"#\s*(.+?)\s*\(([a-z]{2,3}(?:-[A-Za-z0-9]+)*)\)", read_text(p) or "")
            if m:
                out[m.group(2)] = {"native": m.group(1), "english": m.group(1), "path": p}
        readme = read_text(self.languages / "README.md") or ""
        for code, native, english in re.findall(r"(?m)^\|\s*([a-z]{2,3})\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$", readme):
            if code in out:
                out[code]["english"] = english
        return out

    def path(self, rel):
        return self.root / rel

    def read(self, rel):
        return read_bytes(self.root / rel)

    def files(self, rel):
        base = self.root / rel
        if base.is_file():
            return [rel]
        out = []
        for p in sorted(base.rglob("*")) if base.is_dir() else []:
            if p.is_file() and not ({"__pycache__", ".DS_Store"} & set(p.parts)) and p.suffix != ".pyc":
                out.append(p.relative_to(self.root).as_posix())
        return out

    def skills(self):
        return sorted(p.name for p in (self.root / "skills").iterdir() if (p / "SKILL.md").is_file())

    def history(self):
        return read_text(self.root / "HISTORY.md") or ""

    def pack_words(self, code):
        """Return {English word: pack word} from every `- a = b` line of one pack."""
        info = self.packs.get(code)
        text = read_text(info["path"]) if info else ""
        return dict(re.findall(r"(?m)^-\s+(\S.*?)\s+=\s+(\S.*?)\s*$", text or ""))



def earlier():
    return EARLIER


def known_file_version(text):
    """Return the kit version whose released file has this text, or None for text no kit release had."""
    return EARLIER["files"].get(text_sha12(text))


def known_paragraph(p):
    return para_sha12(p) in EARLIER_PARAS


_EARLIER_TEXTS = {}


def earlier_texts(rel):
    """Return every text an earlier kit release had at rel, a role file or a project template, in no set order.

    Only those two kinds are kept whole in the record, compressed: they are small. The installer's own copy is not,
    as its earlier texts would add more than a megabyte to the installer."""
    if not _EARLIER_TEXTS and EARLIER.get("texts"):
        _EARLIER_TEXTS.update(json.loads(zlib.decompress(base64.b64decode(EARLIER["texts"])).decode("utf-8")))
    return list(_EARLIER_TEXTS.get(rel, []))


def version_tuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) or (0,)



V3_LABELS = ("Preferred name or nickname", "Role", "Tone", "Language", "Records language", "Helpers", "Plans",
             "Role models", "Decision review", "Lesson compaction", "Kit hub", "Projects list")
HELPERS_ON = ("- Helpers: orchestrator, hand routine legwork to helper assistants. Say \"work solo\"\n"
              "  instead to have none.")


def bullets(block):
    """Return the bullets of a preferences block as (label or None, value, raw text), continuation lines joined."""
    out, cur = [], None
    for line in (block or "").replace("\r\n", "\n").split("\n"):
        if re.match(r"^\s*[-*]\s+", line):
            if cur:
                out.append(cur)
            cur = [line]
        elif cur and line.strip():
            cur.append(line)
        elif cur:
            out.append(cur)
            cur = None
    if cur:
        out.append(cur)
    result = []
    for lines in out:
        raw = "\n".join(lines)
        body = " ".join(l.strip() for l in lines)
        body = re.sub(r"^[-*]\s+", "", body)
        m = re.match(r"^([A-Za-z][A-Za-z ]{0,40}?):\s*(.*)$", body)
        label, value = (m.group(1).strip(), m.group(2).strip()) if m else (None, body)
        result.append((label, value, raw))
    return result


def pack_for_language(text, packs):
    """Return the pack code a free-text language names (`Türkçe (tr)`, `tr`, `Turkish`), or None."""
    t = (text or "").strip()
    m = re.search(r"\(([a-z]{2,3})\)", t)
    if m and m.group(1) in packs:
        return m.group(1)
    word = re.split(r"[;.,(]", t)[0].strip().lower()
    for code, info in packs.items():
        if word in (code, info["native"].lower(), info["english"].lower()):
            return code
    return None


_COUNT_MIN, _COUNT_MAX = 3, 50
_REVIEW_ANSWER = re.compile(r"^every\s+(\d+)\s*,\s*(with a blind reviewer|no blind reviewer)\s*$", re.I)
_LESSON_ANSWER = re.compile(r"^every\s+(\d+)\s*$", re.I)


def _answer_count(text, pattern):
    """The N of an `every N` answer when it is a whole number from 3 to 50, else None."""
    m = pattern.match(" ".join((text or "").split()).rstrip("."))
    if not m:
        return None
    n = int(m.group(1))
    return n if _COUNT_MIN <= n <= _COUNT_MAX else None


def review_answer_ok(value):
    return _answer_count(value, _REVIEW_ANSWER) is not None


def lesson_answer_ok(value):
    return _answer_count(value, _LESSON_ANSWER) is not None


def canonical_review_answer(value, solo=False):
    """The Decision review line the installer writes. `auto` is the default count with the solo or blind mode."""
    text = " ".join((value or "").split()).rstrip(".")
    if text.lower() == "auto":
        return "every 10, no blind reviewer" if solo else "every 10, with a blind reviewer"
    n = _answer_count(text, _REVIEW_ANSWER)
    if n is None:
        raise Refused("`Decision review` must be `auto`, or `every N, with a blind reviewer` or "
                      "`every N, no blind reviewer`, with N a whole number from 3 to 50.")
    mode = "no blind reviewer" if _REVIEW_ANSWER.match(text).group(2).lower().startswith("no") else "with a blind reviewer"
    return "every %d, %s" % (n, mode)


def canonical_lesson_answer(value):
    """The Lesson compaction line the installer writes: `every N`, N from 3 to 50."""
    n = _answer_count(value, _LESSON_ANSWER)
    if n is None:
        raise Refused("`Lesson compaction` must be `every N`, with N a whole number from 3 to 50.")
    return "every %d" % n


def map_preferences(block, packs):
    """Return (values, own bullets) from an installed preferences block.

    Keep the user's other lines word for word. Accept Address, Records and Trail HTML as aliases.
    """
    vals, own = {}, []
    for label, value, raw in bullets(block):
        low = (label or "").lower()
        m1 = re.match(r'Address the user as "([^"]+)"', value) if label is None else None
        if m1:
            vals["Name"] = m1.group(1)
        elif low in ("preferred name or nickname", "address"):
            vals["Name"] = re.split(r"\.\s", value + " ")[0].strip().rstrip(".")
        elif low in ("role", "tone"):
            vals[label.title()] = value
        elif low == "language":
            code = pack_for_language(value, packs)
            if code:
                vals["Language"] = "%s (%s)" % (packs[code]["native"], code)
            else:
                vals["Language"] = re.split(r"[;.]", value)[0].strip()
        elif low == "records language":
            code = pack_for_language(value, packs)
            vals["Records language"] = "%s (%s)" % (packs[code]["native"], code) if code else value
        elif low == "records":
            found = None
            for code, info in sorted(packs.items()):
                status = dict(re.findall(r"(?m)^-\s+(\S.*?)\s+=\s+(\S.*?)\s*$", read_text(info["path"]) or "")).get("STATUS.md")
                if code != "en" and status and status in value:
                    found = code
            if found:
                vals["Records language"] = "%s (%s)" % (packs[found]["native"], found)
        elif low == "helpers":
            vals["Helpers"] = "work solo" if value.lower().startswith("work solo") else "orchestrator with helpers"
        elif low == "plans":
            vals["Plans"] = value
        elif low == "role models":
            vals["Role models"] = value
        elif low == "decision review":
            vals["Decision review"] = value if review_answer_ok(value) else "auto"
        elif low == "lesson compaction":
            vals["Lesson compaction"] = value if lesson_answer_ok(value) else "every 10"
        elif low in ("kit hub", "trail html"):
            vals["Kit hub"] = "on" if value.lower().startswith("on") else "off"
        elif low == "projects list":
            vals["Projects list"] = "no" if value.lower().startswith("none") else "yes"
            vals["_projects_list_path"] = value.rstrip(".")
        else:
            own.append(raw)
    return vals, own



FIELDS = [
    ("Assistants", "", "Which assistants to set up: Claude Code, Codex, Antigravity (App and CLI), Grok Build, Grok Build Desktop, or several separated by commas. They keep their instructions in different folders. Antigravity CLI is the earlier name and still works. Grok Build is the terminal tool; Grok Build Desktop is the desktop app."),
    ("Assistant locations", "none", "Where an assistant is installed when the installer cannot find it by itself: `Codex=<folder or program>`, several separated by `;`, or `none`. The kit hub writes it when you point to an assistant."),
    ("Name", "", "What the assistant calls you, so it never has to ask again."),
    ("Role", "not given", "What you do, so the assistant pitches its answers at the right level."),
    ("Tone", "direct, sincere, professional; an experienced partner.", "How the assistant talks to you."),
    ("Language", "English (en)", "The language the assistant speaks and the kit hub shows. One of the language packs: the pack's own name and code, for example Türkçe (tr)."),
    ("Records language", "same as Language", "The language of new projects' notes: their file names, headings and entries. `same as Language`, or another pack."),
    ("Helpers", "orchestrator with helpers", "`orchestrator with helpers` lets the assistant hand routine work to helper assistants; `work solo` turns that off."),
    ("Helpers by assistant", "none", "Overrides the Helpers answer for individual assistants, for example `Codex=work solo`."),
    ("Plans", "skip", "The plans or tiers you use, for example `Claude Code=Max; Codex=Plus`, or `skip`. Used only to suggest models; no billing details."),
    ("Role models Claude Code", "Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto", "The model family for each role in Claude Code: `<family> latest`, `auto` or `host default`."),
    ("Role models Codex", "Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto", "The same for Codex. A model id here goes into the role files; a family name stays a preference."),
    ("Role models Antigravity CLI", "Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto", "The same for Antigravity (App and CLI). The line keeps this earlier name so an answers file already written still applies."),
    ("Role models Grok Build", "Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto", "The same for Grok Build. A model id here, such as grok-build-0.1, goes into the role files; a family name stays a preference."),
    ("Role models Grok Build Desktop", "Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto", "The same for the Grok Build desktop app. It uses the same model ids as the terminal tool."),
    ("Decision review", "auto", "After the number set in the kit hub (10 unless you change it) new decisions, the assistant reviews them. `auto` saves `every 10, with a blind reviewer`, or `every 10, no blind reviewer` when you work solo."),
    ("Lesson compaction", "every 10", "After the number set in the kit hub (10 unless you change it) new lessons, the assistant compacts them. `every N`, with N a whole number from 3 to 50."),
    ("Kit hub", "on", "`on` installs the kit hub: one page on your computer that shows all your projects; other features (settings, notices, decisions, the work ledger) use it, so it is on unless you say `off`. It needs Python, which the kit's release package brings on Windows and macOS."),
    ("Desktop shortcut", "no", "`yes` puts a Kit hub shortcut on your desktop after the install, so you can open the hub and save its settings without asking the assistant. Where the desktop cannot take it, it goes where your system lists your apps, and the installer says why. Needs `Kit hub: on`."),
    ("Role files", "yes", "`yes` adds the files that start a helper or reviewer with only its task and its rules, so a helper is born with only its own context. `yes`, `no`, or per assistant like `Claude Code=yes; Codex=no`."),
    ("Hooks", "yes", "`yes` adds small checks the assistant runs by itself: the role it loads at the start of a session, and a warning when a task is closed without a review. They need Python, which the release package brings on Windows and macOS. Per assistant allowed, as above."),
    ("Hooks mode", "warn", "`warn` only warns; `stop` also refuses a helper start that breaks the rules and keeps a turn going once while a rule is broken."),
    ("Optional skills", "none", "`none`, or any of full-audit and job-search-research, separated by commas. Per assistant allowed."),
    ("Keep Claude Code chats for a year", "no", "Claude Code deletes chats after 30 days. `yes` keeps a valid cleanupPeriodDays you already set, and sets it to 365 only when none is set, so a project you come back to still has its chats and their token counts."),
    ("Projects list", "yes", "`yes` keeps a list of your projects in ~/.builder/projects/projects.md, so from any project you can ask what else is going on, with one edit permission for that folder only. The kit hub reads it to show your projects, so it is on unless you say `no`."),
    ("Project folders", "none", "Folders that hold your existing Builder projects, separated by `;`. The plan lists the projects it finds there and which need moving to the current format. It changes none of them."),
    ("Set up a project", "none", "The folder of a project to set up now, or `none`. The installer never guesses a folder."),
]
FIELD_DEFAULTS = {k: d for k, d, _w in FIELDS}
REQUIRED = ("Assistants", "Name")
# Missing assistant-specific answers use defaults so existing answer files remain valid.
LATER_LINES = ("Role models Grok Build", "Role models Grok Build Desktop", "Assistant locations", "Lesson compaction",
               "Helpers by assistant", "Desktop shortcut")


def host_from_word(word):
    w = word.strip().lower()
    # The desktop label contains the terminal label, so the longer name is tried first.
    order = ("grok-desktop",) + tuple(h for h in HOSTS if h != "grok-desktop")
    for h in order:
        if w in (h, HOST_LABEL[h].lower()) or (h == "antigravity" and w in ("agy", "antigravity cli", "antigravity (app and cli)", "gemini")) or (
                h == "grok" and w in ("grok cli", "grok build cli")) or (
                h == "grok-desktop" and w in ("grok build app", "desktop")):
            return h
    return None


def _assistant_words(value):
    """Split an Assistants answer on commas, semicolons and the word `and`.

    `Antigravity (App and CLI)` contains that word, so the whole name stays one word."""
    held = "Antigravity (App and CLI)"
    token = "\x00antigravity-visible\x00"
    text = re.sub(re.escape(held), token, value or "", flags=re.IGNORECASE)
    words = []
    for word in re.split(r"[,;]| and ", text):
        word = word.replace(token, held).strip()
        if word:
            words.append(word)
    return words


def parse_answers(text):
    """Return {label: value} for every `- <label>: <value>` line of the answers file."""
    out = {}
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        m = re.match(r"^-\s+([A-Z][^:]*?):[ \t]*(.*?)\s*$", line)
        if m:
            out[m.group(1).strip()] = m.group(2)
    return out


def per_host(value, hosts, label):
    """Return {host: value} for an answer that is one value for all, or `Host=value; Host=value`."""
    if "=" not in value:
        return {h: value.strip() for h in hosts}
    out = {h: "" for h in hosts}
    for part in value.split(";"):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        h = host_from_word(k)
        if h is None:
            raise Refused("The answer to `%s` names an assistant I do not know: %s." % (label, k.strip()))
        out[h] = v.strip()
    return out


def parse_locations(value):
    """Return [(host, path text)] from the `Assistant locations` answer, in its order; [] for `none`.

    Raises:
        Refused: a part names an assistant the kit does not know, or gives no path.
    """
    if value.strip().lower() in ("", "none"):
        return []
    out = []
    for part in value.split(";"):
        if not part.strip():
            continue
        word, _eq, path = part.partition("=")
        host = host_from_word(word)
        if host is None or not path.strip():
            raise Refused("`Assistant locations` must be `none` or parts like `Codex=<folder or program>`; it says %s." % part.strip())
        out.append((host, path.strip()))
    return out


def yes(value):
    return (value or "").strip().lower() in ("yes", "on", "true", "y")


def _fold_antigravity_labels(raw):
    """Normalize visible Antigravity answer labels to the stored Antigravity CLI labels.

    Both forms represent the same answer, so a stored label does not need to be rewritten.
    """
    raw = dict(raw or {})
    visible = "Role models Antigravity (App and CLI)"
    stored = "Role models Antigravity CLI"
    if visible in raw:
        raw.setdefault(stored, raw[visible])
        raw.pop(visible, None)
    return raw


class Answers:
    """The answers, checked. Every refusal names the line to fix."""

    def __init__(self, raw, kit, path=None):
        raw = _fold_antigravity_labels(raw)
        self.raw, self.path = raw, path
        problems = []
        unknown = sorted(set(raw) - set(FIELD_DEFAULTS))
        if unknown:
            problems.append("lines I do not know: %s" % ", ".join(unknown))
        raw = dict(raw)
        for k in LATER_LINES:
            raw.setdefault(k, FIELD_DEFAULTS[k])
        missing = [k for k in FIELD_DEFAULTS if k not in raw]
        if missing:
            problems.append("missing lines: %s" % ", ".join(missing))
        empty = [k for k in REQUIRED if k in raw and not raw[k].strip()]
        if empty:
            problems.append("no answer yet: %s" % ", ".join(empty))
        if problems:
            raise Refused("The answers file is incomplete (%s). Fill it in and run plan again." % "; ".join(problems))
        hosts = []
        for word in _assistant_words(raw["Assistants"]):
            h = host_from_word(word)
            if h is None:
                raise Refused("`Assistants` names something I do not know: %s. Use Claude Code, Codex, Antigravity (App and CLI), Grok Build or Grok Build Desktop." % word.strip())
            if h not in hosts:
                hosts.append(h)
        self.hosts = [h for h in HOSTS if h in hosts]
        self.locations = parse_locations(raw["Assistant locations"])
        self.name = raw["Name"].strip()
        self.role = raw["Role"].strip() or "not given"
        self.tone = raw["Tone"].strip() or FIELD_DEFAULTS["Tone"]
        lang = pack_for_language(raw["Language"], kit.packs)
        if not lang:
            raise Refused("`Language` must be one of the language packs (%s); it says %s." % (", ".join(sorted(kit.packs)), raw["Language"]))
        self.language = lang
        rec = raw["Records language"].strip()
        rcode = lang if rec.lower() in ("", "same", "same as language") else pack_for_language(rec, kit.packs)
        if not rcode:
            raise Refused("`Records language` must be `same as Language` or a language pack; it says %s." % rec)
        self.records_language = rcode
        helpers = raw["Helpers"].strip().lower()
        if helpers not in ("orchestrator with helpers", "work solo"):
            raise Refused("`Helpers` must be `orchestrator with helpers` or `work solo`; it says %s." % raw["Helpers"])
        self.solo = helpers == "work solo"
        by_assistant = raw["Helpers by assistant"].strip()
        self.helpers_by_host = {} if by_assistant.lower() in ("", "none") else {
            host: value for host, value in per_host(by_assistant, self.hosts, "Helpers by assistant").items() if value
        }
        if any(value.lower() not in ("work solo", "orchestrator with helpers") for value in self.helpers_by_host.values()):
            raise Refused("`Helpers by assistant` must use `orchestrator with helpers` or `work solo`.")
        self.plans = raw["Plans"].strip()
        self.role_models = {}
        for h in HOSTS:
            v = raw["Role models %s" % HOST_LABEL[h]].strip()
            roles = dict(re.findall(r"(Orchestrator|Helper|Reviewer|Decision audit)\s*=\s*([^,]+)", v))
            if set(roles) != {"Orchestrator", "Helper", "Reviewer", "Decision audit"}:
                raise Refused("`Role models %s` must give all four roles, like `Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto`." % HOST_LABEL[h])
            self.role_models[h] = {k: x.strip() for k, x in roles.items()}
        self.review = canonical_review_answer(raw["Decision review"], self.solo)
        self.lessons = canonical_lesson_answer(raw["Lesson compaction"])
        self.hub = self._onoff("Kit hub")
        self.shortcut = self.hub and yes(raw["Desktop shortcut"])
        # An answers file written before the question has no line, and the planner then decides from what it finds.
        self.shortcut_asked = "Desktop shortcut" in self.raw
        self.roles = {h: yes(v) for h, v in per_host(raw["Role files"], self.hosts, "Role files").items()}
        self.hooks = {h: yes(v) for h, v in per_host(raw["Hooks"], self.hosts, "Hooks").items()}
        mode = raw["Hooks mode"].strip().lower()
        if mode not in ("warn", "stop"):
            raise Refused("`Hooks mode` must be `warn` or `stop`.")
        self.block = mode == "stop"
        self.optional = {}
        for h, v in per_host(raw["Optional skills"], self.hosts, "Optional skills").items():
            names = [] if v.strip().lower() in ("", "none", "no") else [x.strip() for x in re.split(r"[,\s]+", v) if x.strip()]
            bad = [x for x in names if x not in OPTIONAL_SKILLS]
            if bad:
                raise Refused("`Optional skills` names skills the kit does not have: %s." % ", ".join(bad))
            self.optional[h] = names
        self.keep_chats = yes(raw["Keep Claude Code chats for a year"])
        self.projects_list = yes(raw["Projects list"])
        self.project_folders = [] if raw["Project folders"].strip().lower() in ("", "none") else \
            [x.strip() for x in raw["Project folders"].split(";") if x.strip()]
        setup = raw["Set up a project"].strip()
        self.setup_project = None if setup.lower() in ("", "none", "no") else setup

    def _onoff(self, label):
        v = self.raw[label].strip().lower()
        if v not in ("on", "off", "yes", "no"):
            raise Refused("`%s` must be `on` or `off`." % label)
        return v in ("on", "yes")

    def plan_of(self, host):
        if self.plans.lower() in ("", "skip", "unknown"):
            return "%s=unknown" % HOST_LABEL[host]
        for part in self.plans.split(";"):
            if "=" in part and host_from_word(part.split("=", 1)[0]) == host:
                return "%s=%s" % (HOST_LABEL[host], part.split("=", 1)[1].strip())
        return "%s=unknown" % HOST_LABEL[host]

    def needs_python(self, host):
        return self.hub or self.hooks.get(host, False)


def answers_template(values, kit, notes=()):
    """Return the text of an answers file holding these values, each with its reason."""
    out = ["# Builder Kit answers", "",
           "Your assistant fills this file in from your conversation, and you may edit it by hand.",
           "Each answer is one line, `- <question>: <answer>`; change only the text after the colon.",
           "The line under each answer says why it is asked. Then run `install.py plan`, which reads",
           "this file and writes the plan. Nothing is installed until the plan is applied.", ""]
    for n in notes:
        out.append(n)
    if notes:
        out.append("")
    for label, default, why in FIELDS:
        out.append("- %s: %s" % (label, values.get(label, default)))
        out.append("  Why: %s" % why)
    return "\n".join(out) + "\n"


def installed_answers(profile, kit):
    """Return (values, notes) from what an earlier install holds, for the answers file's defaults."""
    values, notes, found = {}, [], []
    for h in HOSTS:
        entry = profile.entry(h)
        side = profile.entry_dir(h) / ENTRY_SIDE
        text = read_text(side) if side.is_file() else read_text(entry)
        proto = read_text(profile.entry_dir(h) / "builder-protocol.md")
        block = None
        for t in (text, proto):
            m = PERSONALIZE_RE.search(t or "")
            if m:
                block = m.group(2)
                break
        if block is None:
            continue
        found.append(h)
        vals, _own = map_preferences(block, kit.packs)
        for k, v in vals.items():
            if k == "Role models":
                # The visible name has its own parentheses, so it is tried as a whole label before the stored name.
                labels = ("Antigravity (App and CLI)", HOST_LABEL[h]) if h == "antigravity" else (HOST_LABEL[h],)
                for label in labels:
                    m = re.search(r"%s\s*\(([^)]*)\)" % re.escape(label), v)
                    if m:
                        values["Role models %s" % HOST_LABEL[h]] = m.group(1)
                        break
            elif k == "Plans":
                part = [p.strip() for p in v.split(";") if p.strip() and not p.strip().endswith("=unknown")]
                if part:
                    values["Plans"] = "; ".join(sorted(set(part + [x.strip() for x in values.get("Plans", "").split(";") if "=" in x])))
            elif not k.startswith("_") and k not in values:
                values[k] = v
        hooks = read_text(profile.hooks_file(h)) or ""
        if KIT_HOOK_RE.search(hooks):
            values.setdefault("Hooks", "yes")
            if " --block" in hooks:
                values["Hooks mode"] = "stop"
        if any((profile.agents_dir(h) / f).is_file() for f in ROLE_FILES[h]):
            values.setdefault("Role files", "yes")
    if found:
        values["Assistants"] = ", ".join(HOST_LABEL[h] for h in found)
        notes.append("Filled in from your current setup: %s." % ", ".join(HOST_LABEL[h] for h in found))
    settings = read_text(profile.hooks_file("claude")) or ""
    m = re.search(r'"cleanupPeriodDays"\s*:\s*(\d+)', settings)
    if m and int(m.group(1)) >= 365:
        values["Keep Claude Code chats for a year"] = "yes"
    if earlier_shortcut(profile, load_manifest(profile.builder)):
        values["Desktop shortcut"] = "yes"
    return values, notes


SHORTCUT_MARK = "generated by the Builder tracker"
SHORTCUT_NAMES = {"windows": "Kit hub.lnk", "mac": "Kit hub.app", "linux": "kit-hub.desktop"}
LAUNCH_FILE = "kit-hub-launch.py"


def shortcut_kind():
    return "windows" if os.name == "nt" else "mac" if sys.platform == "darwin" else "linux"


def kit_shortcut_places(home):
    """Return the paths where the tracker's shortcut command may have put the Kit hub shortcut in home: the desktop
    folders it uses, then the folder where the system lists the user's apps. A folder named by a variable counts only
    inside home, as the tracker does it."""
    kind, home = shortcut_kind(), Path(home)

    def inside(value):
        try:
            return bool(value) and bool(Path(value).resolve().relative_to(home.resolve()).parts)
        except (OSError, ValueError):
            return False
    if kind == "windows":
        desks = [home / "Desktop", home / "OneDrive" / "Desktop"]
        roaming = os.environ.get("APPDATA", "")
        apps = (Path(roaming) if inside(roaming) else home / "AppData" / "Roaming") / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    elif kind == "mac":
        desks, apps = [home / "Desktop"], home / "Applications"
    else:
        xdg = os.environ.get("XDG_DESKTOP_DIR", "")
        desks = ([Path(xdg)] if inside(xdg) else []) + [home / "Desktop"]
        data = os.environ.get("XDG_DATA_HOME", "")
        apps = (Path(data) if inside(data) else home / ".local" / "share") / "applications"
    return [d / SHORTCUT_NAMES[kind] for d in desks + [apps]]


def found_kit_shortcuts(home):
    """Return the Kit hub shortcuts in home that carry the tracker's mark. A Windows shortcut keeps its description,
    which holds the mark, as UTF-16 text; a place this program may not read shows none."""
    kind, out = shortcut_kind(), []
    for p in kit_shortcut_places(home):
        try:
            if p.is_symlink():
                continue
            if kind == "mac":
                data, mark = (p / "Contents" / "Resources" / "builder-tracker.txt").read_bytes(), SHORTCUT_MARK.encode()
            else:
                data = p.read_bytes()
                mark = SHORTCUT_MARK.encode("utf-16-le" if kind == "windows" else "utf-8")
        except OSError:
            continue
        if mark in data:
            out.append(p)
    return out


def starts_launcher(path):
    """True when the Kit hub shortcut at path starts the launcher, ~/.builder/kit-hub-launch.py, rather than a tracker
    of one kit version. A Windows shortcut keeps its arguments as UTF-16 text, a macOS one names the launcher in its
    builder-tracker.txt, a Linux one on its Exec line; a shortcut that cannot be read counts as not starting it."""
    p = Path(path)
    try:
        data = (p / "Contents" / "Resources" / "builder-tracker.txt").read_bytes() if p.is_dir() else p.read_bytes()
    except OSError:
        return False
    return any(LAUNCH_FILE.encode(enc) in data for enc in ("utf-8", "utf-16-le"))


def earlier_shortcut(profile, manifest):
    """True when an earlier install made a Kit hub shortcut: the manifest records one, or one with the mark is found."""
    return bool((manifest.get("shortcut") or {}).get("path")) or bool(found_kit_shortcuts(profile.home))


def load_launch_module(path):
    """Return the launcher template module at path, loaded by path, or None when it is missing."""
    if not Path(path).is_file():
        return None
    spec = importlib.util.spec_from_file_location("kit_hub_launch", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def place_refused(path):
    """True when the system does not let this program look at path or its folder, as macOS does with the Desktop."""
    for probe in (lambda: os.lstat(path), lambda: os.listdir(os.path.dirname(str(path)))):
        try:
            probe()
            return False
        except PermissionError:
            return True
        except OSError:
            continue
    return False



KIND_ORDER = {"core": 0, "protocol": 1, "": 2, "language": 3, "interface": 4, "skills": 5, "roles": 6, "hooks": 7}


class Action:
    """One planned change to one target. outcomes maps each possible choice to {path: new bytes, None to remove}."""

    def __init__(self, action, target, host, kind, reason, diff, outcomes, choices=(), recommend="", extra=None,
                 tree=None):
        self.action, self.target, self.host, self.kind = action, fwd(target), host, kind
        self.reason, self.diff, self.outcomes = reason, diff, outcomes
        self.choices = list(choices)
        self.recommend = recommend
        self.extra = extra or {}
        self.tree = tree
        self.id = ""
        # {path: the kit's own text offered for it}: the common ancestor of the next update's three-way merge.
        self.base = {}
        # {path: bytes to record as approved instead of what is written}, so a change nobody approved stays reported.
        self.approve = {}

    @property
    def conflict(self):
        return bool(self.choices)

    def to_json(self, choice=""):
        out = {"id": self.id, "action": self.action, "target": self.target, "host": self.host, "kind": self.kind,
               "reason": self.reason, "diff": self.diff, "conflict": self.conflict, "choices": self.choices,
               "choice": choice if choice in self.choices else ""}
        if self.recommend:
            out["recommend"] = self.recommend
        out["outcomes"] = {c: {fwd(p): (None if b is None else sha(b)) for p, b in sorted(w.items())}
                           for c, w in sorted(self.outcomes.items())}
        if self.extra:
            out["record"] = self.extra
        return out


def copy_note(rel, data):
    n = len(data.decode("utf-8", "replace").splitlines())
    return "New file, the same as the kit's %s (%d lines)." % (rel, n)


class Planner:
    """Looks at this computer and turns the answers into actions. It reads; it never writes."""

    def __init__(self, kit, profile, answers, today, manifest=None):
        self.kit, self.p, self.a, self.today = kit, profile, answers, today
        self.manifest = manifest or {}
        self.actions, self.unchanged, self.notes, self.projects = [], [], [], []
        self.from_version = ""
        self.adapted = set()
        self.legacy_protocols = set()
        # Kit texts the user changed while the kit's own text stayed the same: left alone, and named in the notes.
        self.yours_kept = []
        self.planned = set()
        # {place now: the earlier place} of kit texts an earlier kit put elsewhere, planned from their earlier copy.
        self.moved = {}

    def _key(self, path):
        """Return the manifest name of path: the earlier place's while a moved text is not yet at its place now."""
        key = fwd(path)
        return fwd(self.moved[key]) if key in self.moved else key

    # Keep a resolved "mine" choice until either side changes, so the same conflict is asked only once.
    def kept(self, path, current, kit_text):
        rec = (self.manifest.get("kept") or {}).get(self._key(path))
        return bool(rec) and rec.get("current") == sha(current or b"") and rec.get("kit") == sha(kit_text or b"")

    def rec(self, path):
        rec = (self.manifest.get("files") or {}).get(self._key(path))
        return rec if isinstance(rec, dict) else None

    def written_by_kit(self, path, current):
        """True when the manifest says the kit itself wrote this exact text and nobody changed it since.

        This covers a text of a build that matches no release. A text the owner kept, edited in the hub, accepted,
        merged or had restored from their own approved version is theirs, so it does not count."""
        key = self._key(path)
        rec = self.rec(path)
        return (rec is not None and key not in (self.manifest.get("kept") or {}) and rec.get("action") != "keep"
                and rec.get("source") in KIT_SOURCES and rec.get("sha256") == sha(current)
                and rec.get("base", rec.get("sha256")) == rec.get("sha256"))

    def earlier_base(self, rec, rel, host):
        """Return the earlier kit text of rel that this record says the kit wrote, or None.

        For a role file or a project template recorded before the kit kept the text it offered, the record's
        fingerprint is compared with each text of the earlier releases, as written: line ends as in the release or
        as on Windows, and a role file with its model line set from the Role models answer."""
        if not rec or not rec.get("sha256") or not rel:
            return None
        for text in earlier_texts(rel):
            forms = [text]
            if rel.startswith("roles/") and host in HOSTS and self.a is not None and self.a.role_models.get(host):
                forms.append(set_role_model(text, host, self.a.role_models[host]["Helper" if "helper" in rel else "Reviewer"]))
            for form in forms:
                for data in (form.encode("utf-8"), form.replace("\n", "\r\n").encode("utf-8")):
                    if sha(data) == rec["sha256"]:
                        return data
        return None

    def base_of(self, path, kind, rel=None, host=None):
        """Return (fingerprint, bytes or None) of the kit text this file was last installed from, or (None, None).

        It is the common ancestor of a three-way merge: what the kit gave, before the user and the kit each changed
        it. For a file recorded before the kit kept that text, the earlier releases' texts of rel are tried; when
        none matches, only its fingerprint is known."""
        rec = self.rec(path)
        if rec is None or is_own_file(rec):
            return None, None
        if rec.get("base"):
            return rec["base"], stored_text(self.p.builder, rec["base"])
        if rec.get("kit_sha256") and kind in ("skills", "protocol", "language", "interface"):
            return rec["kit_sha256"], stored_text(self.p.builder, rec["kit_sha256"])
        found = self.earlier_base(rec, rel, host)
        if found is not None:
            return sha(found), found
        if kind not in MANAGED and rec.get("source") in KIT_SOURCES and rec.get("action") != "keep" and rec.get("sha256"):
            return rec["sha256"], None
        return None, None

    def approved_of(self, path):
        rec = self.rec(path)
        return stored_text(self.p.builder, rec.get("sha256")) if rec and rec.get("form") in ("entry", "text", "role") else None

    def add(self, act):
        if act.host == "grok-desktop":
            rule = self.p.entry("grok-desktop")

            def wrap(mapping):
                if not isinstance(mapping, dict):
                    return
                for path, data in list(mapping.items()):
                    if data and Path(path) == rule:
                        mapping[path] = desktop_rule_bytes(data)
            for outcome in act.outcomes.values():
                wrap(outcome)
            wrap(act.base)
            wrap(act.approve)
        self.actions.append(act)

    def same(self, path):
        self.unchanged.append(fwd(path))

    def kit_file(self, target, data, host, kind, rel, label=None):
        target = Path(target)
        if fwd(target) in self.planned:
            # Codex and Grok Build share one skills folder; the first assistant that plans a file there owns it.
            return None
        self.planned.add(fwd(target))
        cur = read_bytes(target)
        old = self.moved.get(fwd(target)) if cur is None else None
        if old is None:
            return self._plan_text(target, cur, data, host, kind, rel, label)
        cur = read_bytes(old)
        start = len(self.actions)
        self._plan_text(target, cur, data, host, kind, rel, label)
        self._carry(old, target, cur, data, start, host, kind)
        return None

    def plan_moves(self, host):
        """Plan the texts an earlier kit put in a folder this kit no longer uses from their copy there.

        Each kit text there is planned at its place now as if it stood there, so the usual rules keep the owner's
        changes, and every outcome removes the earlier copy. A file the kit does not ship there is left alone."""
        here = self.p.entry_dir(host)
        for there in self.p.legacy_entry_dirs(host):
            for old in [there / "builder-protocol.md"] + [f for name in ("builder-template", "builder-languages",
                                                                          "builder-interface")
                                                           for f in _files_under(there / name)]:
                new = here / old.relative_to(there)
                if old.is_file() and not new.exists():
                    self.moved[fwd(new)] = old

    def _carry(self, old, target, cur, data, start, host, kind):
        """Make the actions just planned for target also move it from old: each outcome removes old, and an outcome
        that kept the text where it was now writes it at target."""
        acts = self.actions[start:]
        if not acts:
            if self.unchanged and self.unchanged[-1] == fwd(target):
                self.unchanged.pop()
            act = Action("update", target, host, kind, "", "Moves %s to %s." % (fwd(old), fwd(target)),
                         {"kit": {target: cur}})
            if not self.kept(target, cur, data):
                # The kit's text is still the one this copy came from; a kept choice has its own in the record.
                act.base = {target: data}
            self.add(act)
            acts = [act]
        why = ("The Grok Build desktop app reads every Markdown file in its plugin's rules folder as a rule, so the kit's "
               "texts move from there to the plugin's builder folder.")
        for act in acts:
            act.reason = (act.reason + " " + why).strip()
            act.extra["moved"] = {fwd(target): fwd(old)}
            for outcome in act.outcomes.values():
                if Path(target) not in outcome:
                    outcome[Path(target)] = cur
                outcome[Path(old)] = None

    def _plan_text(self, target, cur, data, host, kind, rel, label=None):
        if cur == data:
            return self.same(target)
        if cur is None:
            act = Action("create", target, host, kind, "The kit's %s is not installed yet." % (label or rel),
                         copy_note(rel, data), {"kit": {target: data}})
            act.base = {target: data}
            return self.add(act)
        cur_t, new_t = decode(cur), decode(data)
        if cur_t is not None and new_t is not None and norm(cur_t) == norm(new_t):
            return self.same(target)
        ver = known_file_version(cur_t) if cur_t is not None else None
        if ver and host not in self.adapted:
            act = Action("update", target, host, kind,
                         "Replaces the kit's %s text of version %s, which you had not changed." % (label or rel, ver),
                         udiff(cur_t, new_t, Path(rel).name), {"kit": {target: data}})
            act.base = {target: data}
            return self.add(act)
        if self.kept(target, cur, data):
            return self.same(target)
        if self.written_by_kit(target, cur) and host not in self.adapted:
            act = Action("update", target, host, kind,
                         "Replaces the kit's earlier %s text, which you had not changed." % (label or rel),
                         udiff(cur_t, new_t, Path(rel).name) if cur_t is not None and new_t is not None else "A file that is not text.",
                         {"kit": {target: data}})
            act.base = {target: data}
            return self.add(act)
        diff = udiff(cur_t, new_t, Path(rel).name) if cur_t is not None and new_t is not None else "A file that is not text."
        extra = {"kept": {"current": sha(cur), "kit": sha(data)}}
        if is_own_file(self.rec(target)):
            act = Action("update", target, host, kind,
                         "This is your own text, and the kit now ships a file with the same name. mine keeps yours; kit "
                         "replaces it with the kit's (yours goes to the backup).", diff, {"mine": {}, "kit": {target: data}},
                         choices=["mine", "kit"], recommend="mine", extra=extra)
            act.base = {target: data}
            return self.add(act)
        if host not in self.adapted:
            base_sha, base = self.base_of(target, kind, rel, host)
            base_t = decode(base) if base is not None else None
            if base_sha and (base_sha == sha(data) or (base_t is not None and new_t is not None and norm(base_t) == norm(new_t))):
                # With the kit's baseline unchanged, any differences belong to the user.
                self.yours_kept.append(fwd(target))
                return self.same(target)
            if base_t is not None and cur_t is not None and new_t is not None:
                return self.three_way(target, host, kind, rel, cur_t, new_t, base_t, data, label)
        imported = target in self.legacy_protocols
        untracked = not self.rec(target) and not ver and not imported
        if untracked:
            why = "The kit did not write this file. Keep yours or choose the kit's text."
        elif host in self.adapted:
            why = "Your setup is adapted, so your version stays unless you choose the kit's."
        elif imported:
            why = "This is the kit's earlier protocol with your preferences. Choose the current protocol or keep this file."
        else:
            why = "You changed this file, so the kit asks before replacing it."
        act = Action("update", target, host, kind, why, diff, {"mine": {}, "kit": {target: data}},
                     choices=["mine", "kit"], recommend="mine" if untracked or host in self.adapted else "kit", extra=extra)
        act.base = {target: data}
        return self.add(act)

    def three_way(self, target, host, kind, rel, cur_t, new_t, base_t, data, label=None):
        """Plan a kit text both the user and the kit changed since the kit installed it.

        Paragraphs the user only added are kept in place without a question. Any other change of theirs makes a
        choice: merge (their changes and the kit's together), kit, or mine."""
        name = Path(rel).name
        old, mine, kit = paragraphs(base_t), paragraphs(cur_t), paragraphs(new_t)
        added = added_paragraphs(old, mine)
        if added == []:
            act = Action("update", target, host, kind,
                         "Replaces the kit's earlier %s text, which you had not changed." % (label or rel),
                         udiff(cur_t, new_t, name), {"kit": {target: data}})
            act.base = {target: data}
            return self.add(act)
        if added is not None:
            merged = join_paragraphs(insert_own(mine, kit, set(added)), cur_t)
            n = len(added)
            act = Action("update", target, host, kind,
                         "Updates the kit's %s text and keeps the %d paragraph%s you added, each after the paragraph it "
                         "followed." % (label or rel, n, "" if n == 1 else "s"),
                         udiff(cur_t, merged, name), {"kit": {target: merged.encode("utf-8")}})
            act.base = {target: data}
            approved = decode(self.approved_of(target))
            if approved is not None:
                ok = added_paragraphs(old, paragraphs(approved))
                if ok is not None:
                    act.approve = {target: join_paragraphs(insert_own(paragraphs(approved), kit, set(ok)), approved).encode("utf-8")}
            return self.add(act)
        merged_p, clean = merge_paragraphs(old, mine, kit)
        merged = join_paragraphs(merged_p, cur_t)
        how = ("Your changes and the kit's touch different paragraphs, so merge keeps both." if clean else
               "You and the kit changed the same paragraphs, so merge keeps yours, followed by the kit's new wording.")
        act = Action("update", target, host, kind,
                     "You changed this text and the kit's own text changed too. %s kit uses the kit's text (yours goes "
                     "to the backup); mine keeps yours as it is." % how,
                     udiff(cur_t, new_t, name) + "\n\nWith merge:\n" + udiff(cur_t, merged, name),
                     {"merge": {target: merged.encode("utf-8")}, "kit": {target: data}, "mine": {}},
                     choices=["merge", "kit", "mine"], recommend="merge" if clean else "mine",
                     extra={"kept": {"current": sha(cur_t.encode("utf-8")), "kit": sha(data)}})
        act.base = {target: data}
        return self.add(act)

    def tree(self, target, sources, host, kind, reason_new):
        """One action for a folder the kit owns as a whole: the tracker copy or the private Python."""
        target = Path(target)
        changed, files, carried, base = [], {}, [], {}
        earlier = self.earlier_edits(host, target) if host and target == self.tracker_dir(host) else {}
        for rel_in_tree, src in sources:
            dst = target / rel_in_tree
            data = read_bytes(src)
            cur = read_bytes(dst)
            if cur == data:
                continue
            rec = self.rec(dst)
            wrote = rec and (rec.get("base") or rec.get("sha256"))
            if cur is not None and wrote and sha(cur) != wrote:
                if wrote == sha(data) or self.kept(dst, cur, data):
                    self.yours_kept.append(fwd(dst))
                else:
                    self.tree_choice(dst, cur, data, host, stored_text(self.p.builder, rec.get("base")) or
                                     self.earlier_base(rec, rel_in_tree, host))
                continue
            if cur is None and rel_in_tree in earlier:
                mine, was, was_text = earlier[rel_in_tree]
                if was == sha(data):
                    files[dst], base[dst] = mine, data
                    carried.append(rel_in_tree)
                else:
                    self.tree_choice(dst, mine, data, host, was_text)
                continue
            changed.append(rel_in_tree)
            files[dst] = data
        if not changed and not carried:
            return self.same(target)
        new = not target.exists()
        lines = ["%s %s" % ("New" if read_bytes(target / r) is None else "Changed", r) for r in changed[:60]]
        if len(changed) > 60:
            lines.append("and %d more files" % (len(changed) - 60))
        lines += ["Yours, kept from the earlier version's folder: %s" % r for r in carried]
        reason = reason_new if new else "Some of the kit's files in this folder differ from the kit; they are copied again."
        act = Action("create" if new else "update", target, host, kind, reason,
                     "%d files:\n%s" % (len(changed) + len(carried), "\n".join(lines)), {"kit": files})
        act.base = base
        self.add(act)

    def earlier_edits(self, host, target):
        """Return {path in the hub's folder: (the user's bytes, fingerprint of what the kit wrote, that text or None)}
        for each theme file the user changed in the folder of an earlier kit version.

        Themes are made to be changed, so a changed one moves to the new folder; any other changed file stays in
        the old folder, which the kit no longer uses, and the plan says so."""
        prefix = fwd(self.p.kit_dir(host)) + "/tracker-"
        here = fwd(target) + "/"
        found = {}
        for key, rec in (self.manifest.get("files") or {}).items():
            if not key.startswith(prefix) or key.startswith(here) or not isinstance(rec, dict):
                continue
            folder, _sep, rel = key[len(prefix):].partition("/")
            wrote = rec.get("base") or rec.get("sha256")
            data = read_bytes(key)
            if not rel or data is None or not wrote or sha(data) == wrote:
                continue
            if not rel.startswith("themes/"):
                self.notes.append("You changed %s, in the kit hub's folder of an earlier version. The new version does "
                                  "not use that folder, so your change stays there and is not carried over." % key)
                continue
            if rel not in found or version_tuple(folder) > version_tuple(found[rel][0]):
                found[rel] = (folder, data, wrote, stored_text(self.p.builder, rec.get("base")))
        return {rel: v[1:] for rel, v in found.items()}

    def tree_choice(self, dst, mine, data, host, base):
        """Plan one file of the kit hub's folder that both the user and the kit changed: merge, kit or mine."""
        cur_t, new_t, base_t = decode(mine), decode(data), decode(base) if base is not None else None
        name = Path(dst).name
        diff = udiff(cur_t, new_t, name) if cur_t is not None and new_t is not None else "A file that is not text."
        keep = {} if read_bytes(dst) == mine else {dst: mine}
        outcomes, choices = {"mine": keep, "kit": {dst: data}}, ["mine", "kit"]
        how = ""
        if cur_t is not None and new_t is not None and base_t is not None:
            merged_p, clean = merge_paragraphs(paragraphs(base_t), paragraphs(cur_t), paragraphs(new_t))
            merged = join_paragraphs(merged_p, cur_t)
            outcomes["merge"] = {dst: merged.encode("utf-8")}
            choices = ["merge", "kit", "mine"]
            diff += "\n\nWith merge:\n" + udiff(cur_t, merged, name)
            how = " merge keeps your changes and takes the kit's."
        act = Action("update" if read_bytes(dst) is not None else "create", dst, host, "",
                     "You changed this file of the kit hub and the kit's own file changed too.%s kit uses the kit's "
                     "file; mine keeps yours." % how, diff, outcomes, choices=choices, recommend="mine",
                     extra={"kept": {"current": sha(mine), "kit": sha(data)}})
        act.base = {dst: data}
        self.add(act)

    def personal_block(self, host, own):
        a = self.a
        rec = self.kit.packs[a.records_language]
        lang = self.kit.packs[a.language]
        rm = a.role_models[host]
        lines = ["- Preferred name or nickname: %s. Call me %s." % (a.name, a.name),
                 "- Role: %s" % _sentence(a.role),
                 "- Tone: %s" % _sentence(a.tone),
                 "- Language: %s (%s). Replies and the kit hub use it." % (lang["native"], a.language),
                 "- Records language: %s (%s). New projects use its folder and file names, headings and entries." % (rec["native"], a.records_language),
                 "- Helpers: work solo" if a.helpers_by_host.get(host, a.raw["Helpers"]).lower() == "work solo" else HELPERS_ON,
                 "- Plans: %s" % a.plan_of(host),
                 "- Role models: %s (Orchestrator=%s, Helper=%s, Reviewer=%s, Decision audit=%s)" % (
                     HOST_LABEL[host], rm["Orchestrator"], rm["Helper"], rm["Reviewer"], rm["Decision audit"]),
                 "- Decision review: %s" % a.review,
                 "- Lesson compaction: %s" % a.lessons,
                 "- Kit hub: %s" % ("on" if a.hub else "off"),
                 "- Projects list: %s" % (fwd(self.p.projects_list) if a.projects_list else "none.")]
        return lines + list(own)

    def entry_text(self, host, old_block=None):
        """Return the kit's entry for this host with the user's preferences, and the user's own bullets kept."""
        kit_t = self.kit.read(KIT_ENTRY[host]).decode("utf-8")
        own = []
        if old_block is not None:
            _v, own = map_preferences(old_block, self.kit.packs)
        new_lines = self.personal_block(host, own)
        m = PERSONALIZE_RE.search(kit_t)
        if old_block is not None and _block_lines(old_block) == new_lines:
            body = old_block
        else:
            body = "\n" + "\n".join(new_lines) + "\n"
        return kit_t[:m.start(2)] + body + kit_t[m.end(2):]

    def own_paragraphs(self, text):
        """Return the paragraphs of an installed entry that no kit release wrote: the user's own text."""
        current = {para_sha12(p) for h in HOSTS for p in paragraphs(self.kit.read(KIT_ENTRY[h]).decode("utf-8"))}
        body = PERSONALIZE_RE.sub("", text)
        out = []
        for p in paragraphs(body):
            if p.strip() == KEPT_MARK or VERSION_RE.match(p.strip()) or p.strip().startswith("# Builder"):
                continue
            if para_sha12(p) in current or known_paragraph(p):
                continue
            out.append(p)
        return out

    def plan_entry(self, host):
        n = len(self.unchanged)
        self._plan_entry(host)
        entry = self.p.entry(host)
        if host != "grok-desktop" or len(self.unchanged) == n or self.unchanged[-1] != fwd(entry):
            return
        raw = read_text(entry) or ""
        body = strip_rule_head(raw)
        if desktop_rule_bytes(body.encode("utf-8")) == raw.encode("utf-8"):
            return
        # The text matches, but the front matter or the note on where the rule's other texts sit is not the current one.
        self.unchanged.pop()
        act = Action("update", entry, host, "core",
                     "The rule's opening lines change to name the plugin's builder folder, where its other texts sit. "
                     "The rest of the rule stays as it is.",
                     udiff(raw, desktop_rule_bytes(body.encode("utf-8")).decode("utf-8"), entry.name),
                     {"kit": {entry: body.encode("utf-8")}})
        approved = decode(self.approved_of(entry))
        if approved is not None:
            # A change of the owner's that was never approved stays reported after the opening lines change.
            act.approve = {entry: strip_rule_head(approved).encode("utf-8")}
        self.add(act)

    def _plan_entry(self, host):
        p, entry = self.p, self.p.entry(host)
        side = p.entry_dir(host) / ENTRY_SIDE
        cur = read_text(entry)
        if host == "grok-desktop" and cur is not None:
            # The rule file's front matter is not part of the kit text the other assistants share.
            cur = strip_rule_head(cur)
        proto = read_text(p.entry_dir(host) / "builder-protocol.md")
        if side.is_file():
            target, text = side, read_text(side) or ""
            if cur is not None and ENTRY_SIDE not in cur:
                self.add(Action("merge", entry, host, "core",
                                "Your own instruction file does not read the kit's entry yet. Merge adds one line at its end.",
                                udiff(cur, cur.rstrip("\n") + "\n\n" + READ_LINE + "\n", entry.name),
                                {"merge": {entry: (cur.rstrip("\n") + "\n\n" + READ_LINE + "\n").encode("utf-8")}, "mine": {}},
                                choices=["merge", "mine"], recommend="merge"))
        elif cur is not None and not VERSION_RE.search(cur) and IMPORT_RE.search(cur) and proto and PERSONALIZE_RE.search(proto):
            return self.plan_import_case(host, entry, cur, proto)
        else:
            target, text = entry, cur
        if text is None:
            new = self.entry_text(host)
            return self.add(Action("create", target, host, "core", "The kit's instructions for %s with your preferences." % HOST_LABEL[host],
                                   udiff(None, new, target.name), {"kit": {target: new.encode("utf-8")}}))
        m = PERSONALIZE_RE.search(text)
        ver = VERSION_RE.search(text)
        if not (m and ver):
            new = self.entry_text(host)
            merged = text.rstrip("\n") + "\n\n" + READ_LINE + "\n"
            return self.add(Action(
                "merge", target, host, "core",
                "This is your own instruction file, not the kit's. Merge keeps it and adds one line that reads the kit's entry, "
                "builder-kit-entry.md, beside it; kit replaces it with the kit's file; mine leaves it, and %s gets no kit." % HOST_LABEL[host],
                udiff(text, merged, target.name) + "\n" + udiff(None, new, ENTRY_SIDE),
                {"merge": {target: merged.encode("utf-8"), side: new.encode("utf-8")}, "kit": {target: new.encode("utf-8")}, "mine": {}},
                choices=["merge", "kit", "mine"], recommend="merge"))
        self.note_version(ver.group(1))
        new = self.entry_text(host, m.group(2))
        own = self.own_paragraphs(text)
        if host in self.adapted:
            if norm(text) == norm(new) or self.kept(target, text.encode("utf-8"), new.encode("utf-8")):
                return self.same(target)
            return self.add(Action("update", target, host, "core",
                                   "Your setup is adapted, so your version stays unless you choose the kit's.",
                                   udiff(text, new, target.name), {"mine": {}, "kit": {target: new.encode("utf-8")}},
                                   choices=["mine", "kit"], recommend="mine",
                                   extra={"kept": {"current": sha(text.encode("utf-8")), "kit": sha(new.encode("utf-8"))}}))
        rec = self.rec(target) or {}
        base_raw = stored_text(self.p.builder, rec.get("kit_sha256"))
        base_t = decode(base_raw) if base_raw is not None else None
        if base_t is not None and not PERSONALIZE_RE.search(base_t):
            base_t = None
        kit_same = base_t is not None and sha(base_raw) == sha(self.kit.read(KIT_ENTRY[host]))
        merged, edited, clean = self.entry_merge(text, new, base_t, kit_same)
        if not edited and merged == new:
            if text == new:
                return self.same(target)
            why = ("Moves your preferences into the kit's %s instructions; your own preference lines stay as they are." % self.kit.version
                   if version_tuple(ver.group(1)) < version_tuple(self.kit.version) else
                   "Your preferences block changes to match your answers.")
            return self.add(Action("update", target, host, "core", why, udiff(text, new, target.name),
                                   {"kit": {target: new.encode("utf-8")}}))
        if merged == text:
            if edited:
                self.yours_kept.append(fwd(target))
            return self.same(target)
        if self.kept(target, text.encode("utf-8"), (new if edited else merged).encode("utf-8")):
            return self.same(target)
        if edited and not kit_same:
            how = ("Your changes and the kit's touch different paragraphs, so merge keeps both." if clean else
                   "You and the kit changed the same paragraphs, so merge keeps yours, followed by the kit's new wording.")
            return self.add(Action("merge", target, host, "core",
                                   "You changed the kit's instructions and the kit's own text changed too. %s kit uses the "
                                   "kit's text with your preferences (your file goes to the backup); mine keeps your file "
                                   "as it is." % how,
                                   udiff(text, new, target.name) + "\n\nWith merge:\n" + udiff(text, merged, target.name),
                                   {"merge": {target: merged.encode("utf-8")}, "kit": {target: new.encode("utf-8")}, "mine": {}},
                                   choices=["merge", "kit", "mine"], recommend="merge" if clean else "mine",
                                   extra={"kept": {"current": sha(text.encode("utf-8")), "kit": sha(new.encode("utf-8"))}}))
        if edited:
            why = ("Your preferences block changes to match your answers. Your changes to the kit's text stay as they "
                   "are, because the kit's own text did not change.")
        else:
            n = len(paragraphs(merged)) - len(paragraphs(new))
            why = ("Updates the kit's instructions and keeps the %d paragraph%s you added, each after the kit paragraph "
                   "it followed." % (n, "" if n == 1 else "s"))
        act = Action("update", target, host, "core", why, udiff(text, merged, target.name),
                     {"kit": {target: merged.encode("utf-8")}})
        approved = decode(self.approved_of(target))
        if approved is not None and PERSONALIZE_RE.search(approved):
            act.approve = {target: self.entry_merge(approved, new, base_t, kit_same)[0].encode("utf-8")}
        self.add(act)

    def entry_merge(self, text, new, base_t, kit_same):
        """Return (text, edited, clean): the kit's new entry with the user's own text of the installed entry kept.

        base_t is the kit's text the entry was installed from, when the manifest kept it. Paragraphs the user added
        go after the kit paragraph they followed. When the user also changed or removed kit paragraphs (edited), the
        result is their text with the new preferences block when the kit's text did not change (kit_same), else a
        paragraph merge of both changes, clean when they touch different paragraphs."""
        block = PERSONALIZE_RE.search(new).group(0)
        mine, kit = paragraphs(_marked(text)), paragraphs(_marked(new))
        if base_t is not None:
            old = paragraphs(_marked(base_t))
            added = added_paragraphs(old, mine)
            if added is None:
                if kit_same:
                    return PERSONALIZE_RE.sub(lambda _m: block, text, count=1), True, True
                merged, clean = merge_paragraphs(old, mine, kit)
                return _unmarked(join_paragraphs(merged), block), True, clean
            own = set(added)
        else:
            own = {para_sha12(p) for p in self.own_paragraphs(text)}
        if not own:
            return new, False, True
        return _unmarked(join_paragraphs(insert_own(mine, kit, own, KEPT_MARK)), block), False, True

    def plan_import_case(self, host, entry, cur, proto):
        """A 1.x install where the user's own instruction file imported a personalised builder-protocol.md."""
        side = self.p.entry_dir(host) / ENTRY_SIDE
        m = PERSONALIZE_RE.search(proto)
        ver = VERSION_RE.search(proto)
        if ver:
            self.note_version(ver.group(1))
            self.legacy_protocols.add(side.with_name("builder-protocol.md"))
        new = self.entry_text(host, m.group(2))
        replaced = IMPORT_RE.sub(READ_LINE, cur, count=1)
        self.add(Action("merge", entry, host, "core",
                        "Your instruction file imports the kit's old personalised protocol. Merge replaces only that import line "
                        "with the line that reads builder-kit-entry.md, and creates that file with your preferences.",
                        udiff(cur, replaced, entry.name) + "\n" + udiff(None, new, ENTRY_SIDE),
                        {"merge": {entry: replaced.encode("utf-8"), side: new.encode("utf-8")}, "mine": {}},
                        choices=["merge", "mine"], recommend="merge"))

    def note_version(self, v):
        if not self.from_version or version_tuple(v) < version_tuple(self.from_version):
            self.from_version = v

    def detect_adapted(self, host):
        """An adapted setup is one whose instructions are the kit's in shape but mostly in the user's own words."""
        for path in (self.p.entry(host), self.p.entry_dir(host) / "builder-protocol.md"):
            text = read_text(self.moved.get(fwd(path), path))
            if host == "grok-desktop" and text:
                text = strip_rule_head(text)
            if not text or not (VERSION_RE.search(text) or PERSONALIZE_RE.search(text)):
                continue
            paras = [q for q in paragraphs(PERSONALIZE_RE.sub("", text)) if len(q.split()) >= 6]
            if len(paras) < 4:
                continue
            kit_paras = {para_sha12(q) for q in paragraphs(self.kit.read("PROTOCOL.md").decode("utf-8"))}
            for h in HOSTS:
                kit_paras |= {para_sha12(q) for q in paragraphs(self.kit.read(KIT_ENTRY[h]).decode("utf-8"))}
            known = sum(1 for q in paras if para_sha12(q) in kit_paras or known_paragraph(q))
            if known * 10 < len(paras) * 3:
                self.adapted.add(host)
                return

    def _claim(self, target):
        """Reserve target so a later step does not plan it again. Return the path, or None when it is already reserved."""
        target = Path(target)
        if fwd(target) in self.planned:
            return None
        self.planned.add(fwd(target))
        return target

    def _write_kit_text(self, target, data, host, kind, rel, reason):
        """Plan target as the kit's data, with no question. data None plans nothing."""
        target = self._claim(target)
        if target is None or data is None:
            return None
        cur = read_bytes(target)
        cur_t, new_t = decode(cur), decode(data)
        if cur == data or (cur_t is not None and new_t is not None and norm(cur_t) == norm(new_t)):
            return self.same(target)
        if cur is None:
            act = Action("create", target, host, kind, "The kit's %s is not installed yet." % rel,
                         copy_note(rel, data), {"kit": {target: data}})
        else:
            act = Action("update", target, host, kind, reason,
                         udiff(cur_t, new_t, Path(rel).name) if cur_t is not None and new_t is not None else "A file that is not text.",
                         {"kit": {target: data}})
        act.base = {target: data}
        return self.add(act)

    def _pack_unedited(self, path, cur_t):
        """True when cur_t is a released pack, or the kit text this install last recorded, so the owner did not edit it."""
        if known_file_version(cur_t):
            return True
        rec = self.rec(path)
        if not rec or is_own_file(rec):
            return False
        for key in ("base", "kit_sha256"):
            raw = stored_text(self.p.builder, rec.get(key)) if rec.get(key) else None
            got = decode(raw) if raw else None
            if got is not None and norm(got) == norm(cur_t):
                return True
        return False

    def _plan_portion(self, target, host, kind, rel, mine_text, kit_bytes, base_text, cur_text, reason_owner):
        """Plan one half of a pack that still holds both halves in one file.

        mine_text is the owner's half only, never the whole old file. When there is no earlier kit text, mine and kit
        are the two choices: the new kit text is not treated as the ancestor, or every old line would look like an
        edit and the kit's updates would be dropped. The kit bytes are the ancestor stored for the next update."""
        target = self._claim(target)
        if target is None or kit_bytes is None:
            return None
        kit_text = decode(kit_bytes) or ""
        mine_text = mine_text or ""
        cur = read_bytes(target)
        name = Path(rel).name
        if base_text is None:
            if norm(mine_text) == norm(kit_text):
                # _claim already reserved the path; write without reserving twice.
                self.planned.discard(fwd(target))
                return self._write_kit_text(target, kit_bytes, host, kind, rel, reason_owner)
            mine_b = with_line_ends(mine_text, cur_text or mine_text)
            act = Action("update" if cur is not None else "create", target, host, kind,
                         "You changed this file before the hub's interface texts moved, and there is no earlier kit text "
                         "to merge with. kit uses the kit's text; mine keeps your lines, without the hub's interface texts "
                         "left in the record pack.",
                         udiff(cur_text if cur is not None else mine_text, kit_text, name),
                         {"mine": {target: mine_b}, "kit": {target: kit_bytes}},
                         choices=["mine", "kit"], recommend="kit",
                         extra={"kept": {"current": sha(cur if cur is not None else mine_b), "kit": sha(kit_bytes)}})
            act.base = {target: kit_bytes}
            return self.add(act)
        merged, clean = merge_pack(base_text, mine_text, kit_text)
        if norm(merged) == norm(kit_text):
            self.planned.discard(fwd(target))
            return self._write_kit_text(target, kit_bytes, host, kind, rel, reason_owner)
        owner, kit_delta = pack_changed(base_text, mine_text), pack_changed(base_text, kit_text)
        merged_b = with_line_ends(merged, cur_text or mine_text)
        if owner and not kit_delta:
            act = Action("update" if cur is not None else "create", target, host, kind, reason_owner,
                         udiff(cur_text if cur is not None else "", merged, name), {"kit": {target: merged_b}})
            act.base = {target: kit_bytes}
            return self.add(act)
        mine_b = with_line_ends(mine_text, cur_text or mine_text)
        how = ("Your changes and the kit's touch different lines, so merge keeps both." if clean else
               "You and the kit changed the same lines, so merge keeps yours.")
        before = cur_text if cur is not None else ""
        act = Action("update" if cur is not None else "create", target, host, kind,
                     "You changed this text and the kit's own text changed too. %s kit uses the kit's text (yours goes "
                     "to the backup); mine keeps yours, without the hub's interface texts left in the record pack." % how,
                     udiff(before, kit_text, name) + "\n\nWith merge:\n" + udiff(before, merged, name),
                     {"merge": {target: merged_b}, "kit": {target: kit_bytes}, "mine": {target: mine_b}},
                     choices=["merge", "kit", "mine"], recommend="merge",
                     extra={"kept": {"current": sha(cur if cur is not None else mine_b), "kit": sha(kit_bytes)}})
        act.base = {target: kit_bytes}
        return self.add(act)

    def plan_language_split(self, host, lang, iface, cur, cur_t, words, ui, rel, ui_rel):
        """Move an installed pack that still holds the Interface section into the two files.

        An unedited pack is replaced. An edited one keeps the owner's lines in the half they belong to, and the
        record pack is left without the hub's buttons."""
        mine_words, mine_ui = split_pack_text(cur_t)
        if self._pack_unedited(lang, cur_t):
            self._write_kit_text(lang, words, host, "language", rel,
                                 "Moves the hub's interface texts out of %s, which you had not changed." % rel)
            self._write_kit_text(iface, ui, host, "interface", ui_rel,
                                 "Installs the hub's interface texts from %s." % ui_rel)
            return
        base_t = None
        base_sha, base = self.base_of(lang, "language", rel, host)
        if base is not None:
            base_t = decode(base)
        elif base_sha:
            base_t = None
        if not base_t or not pack_has_interface(base_t):
            # No whole earlier text to merge against. Do not use the new kit file as that ancestor.
            self._plan_portion(lang, host, "language", rel, mine_words, words, None, cur_t,
                               "Keeps the record words you changed in %s." % rel)
            self._plan_portion(iface, host, "interface", ui_rel, mine_ui or "", ui, None, mine_ui or "",
                               "Keeps the hub's interface lines you changed, in %s." % ui_rel)
            return
        base_words, base_ui = split_pack_text(base_t)
        self._plan_portion(lang, host, "language", rel, mine_words, words, base_words, cur_t,
                           "Keeps the record words you changed and moves the hub's interface texts out of %s." % rel)
        self._plan_portion(iface, host, "interface", ui_rel, mine_ui or "", ui, base_ui or "", mine_ui or "",
                           "Keeps the hub's interface lines you changed, in %s." % ui_rel)

    def plan_language(self, host, code):
        """Plan one language: record words in builder-languages/, hub texts in builder-interface/.

        builder-interface/ sits beside the protocol, outside the folder the assistant is sent to. An installed pack
        that still holds an Interface section is split on this update, and nothing of that section is left behind."""
        rel = "languages/%s.md" % code
        ui_rel = "languages/interface/%s.md" % code
        words, ui = self.kit.read(rel), self.kit.read(ui_rel)
        d = self.p.entry_dir(host)
        lang = d / "builder-languages" / ("%s.md" % code)
        iface = d / "builder-interface" / ("%s.md" % code)
        cur = read_bytes(lang)
        cur_t = decode(cur) if cur else None
        if cur_t is not None and pack_has_interface(cur_t):
            self.plan_language_split(host, lang, iface, cur, cur_t, words, ui, rel, ui_rel)
            return
        self.kit_file(lang, words, host, "language", rel)
        if ui is not None:
            self.kit_file(iface, ui, host, "interface", ui_rel)

    def _plan_entry_texts(self, host):
        kit = self.kit
        d = self.p.entry_dir(host)
        self.detect_adapted(host)
        self.plan_entry(host)
        self.kit_file(d / "builder-protocol.md", kit.read("PROTOCOL.md"), host, "protocol", "PROTOCOL.md", "protocol")
        for rel in kit.files("project-template"):
            self.kit_file(d / "builder-template" / rel[len("project-template/"):], kit.read(rel), host, "", rel)
        for code in sorted(kit.packs):
            self.plan_language(host, code)

    def plan_host(self, host):
        """Plan an assistant's entry texts, skills and selected settings."""
        if host == "grok-desktop":
            return self.plan_desktop()
        p, kit, a = self.p, self.kit, self.a
        self._plan_entry_texts(host)
        for name in kit.skills():
            if name in OPTIONAL_SKILLS and name not in a.optional.get(host, []):
                continue
            for rel in kit.files("skills/" + name):
                self.kit_file(p.skills_dir(host) / rel[len("skills/"):], kit.read(rel), host, "skills", rel)
        if a.roles.get(host):
            for f in ROLE_FILES[host]:
                rel = "roles/%s/%s" % (ROLE_SOURCE.get(host, host), f)
                text = set_role_model(kit.read(rel).decode("utf-8"), host,
                                      a.role_models[host]["Helper" if "helper" in f else "Reviewer"])
                self.kit_file(p.agents_dir(host) / f, text.encode("utf-8"), host, "roles", rel)
        self.kit_file(p.kit_dir(host) / "install.py", kit.read("install.py"), host, "", "install.py", "installer")
        if a.needs_python(host) and kit.tracker:
            self.tree(self.tracker_dir(host), self.tracker_sources(), host, "",
                      "The kit hub's program and the kit's own copies of its texts, which the hub and the hooks use.")
        self.plan_settings(host)

    def plan_desktop(self):
        """Plan the desktop plugin, its companion texts and the shared skills.

        The manifest leaves rule, agent and hook discovery to the app.
        The shared skills stay outside the plugin to avoid loading twice.
        """
        host = "grok-desktop"
        p, kit, a = self.p, self.kit, self.a
        self.plan_moves(host)
        self._plan_entry_texts(host)
        manifest = {"name": "builder-kit",
                    "description": "Builder Kit instructions, helpers and hooks for the Grok Build desktop app.",
                    "version": kit.version}
        raw = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        self.kit_file(p.plugin_dir(host) / ".cursor-plugin" / "plugin.json", raw, host, "",
                      ".cursor-plugin/plugin.json", "plugin")
        for name in kit.skills():
            if name in OPTIONAL_SKILLS and name not in a.optional.get(host, []):
                continue
            for rel in kit.files("skills/" + name):
                self.kit_file(p.skills_dir(host) / rel[len("skills/"):], kit.read(rel), host, "skills", rel)
        if a.roles.get(host):
            for f in ROLE_FILES[host]:
                rel = "roles/%s/%s" % (ROLE_SOURCE[host], f)
                text = set_role_model(kit.read(rel).decode("utf-8"), host,
                                      a.role_models[host]["Helper" if "helper" in f else "Reviewer"])
                self.kit_file(p.agents_dir(host) / f, text.encode("utf-8"), host, "roles", rel)
        if a.needs_python(host) and kit.tracker:
            self.tree(self.tracker_dir(host), self.tracker_sources(), host, "",
                      "The kit hub's program and the kit's own copies of its texts, which the hub and the hooks use.")
        self.plan_settings(host)

    def tracker_dir(self, host):
        return self.p.kit_dir(host) / ("tracker-%s" % self.kit.version)

    def shortcut_tracker(self):
        """Return (host, installed trail.py) the Kit hub shortcut's launcher runs, or None when no assistant gets the
        kit hub: the assistant the manifest records for the launcher or the shortcut while it still gets the hub, else
        the first that does."""
        hosts = [h for h in self.a.hosts if self.a.needs_python(h) and self.kit.tracker]
        if not hosts:
            return None
        recorded = [(self.manifest.get(k) or {}).get("host") for k in ("launcher", "shortcut")]
        host = next((h for h in recorded if h in hosts), hosts[0])
        return host, self.tracker_dir(host) / "trail.py"

    def shortcut_wanted(self):
        """True when apply makes or replaces the Kit hub shortcut. The answer decides; an answers file written before
        the question has no line, and then an earlier shortcut on record or found with the kit's mark means yes."""
        if not self.a.hub:
            return False
        if self.a.shortcut or self.a.shortcut_asked:
            return self.a.shortcut
        if not hasattr(self, "_earlier_shortcut"):
            self._earlier_shortcut = earlier_shortcut(self.p, self.manifest)
        return self._earlier_shortcut

    def plan_handover(self):
        """Put the launcher in place of each earlier tracker's trail.py that the kit wrote and nobody changed, so a
        shortcut made before the launcher existed opens the current kit hub. The launcher passes its arguments on; the
        earlier program goes to the backup like any replaced file."""
        src = self.kit.tracker / "kit_hub_launch.py" if self.kit.tracker else None
        launch = load_launch_module(src) if src else None
        if launch is None:
            return
        template, files = read_text(src), self.manifest.get("files") or {}
        for h in self.a.hosts:
            if not self.a.needs_python(h):
                continue
            current, prefix = self.tracker_dir(h) / "trail.py", fwd(self.p.kit_dir(h)) + "/tracker-"
            for key in sorted(files):
                folder, _sep, rest = key[len(prefix):].partition("/")
                cur = read_bytes(key) if key.startswith(prefix) and rest == "trail.py" else None
                if cur is None or folder == self.kit.version or key in self.planned or not isinstance(files[key], dict):
                    continue
                self.planned.add(key)
                data = launch.filled(template, str(current), h).encode("utf-8")
                if cur == data:
                    self.same(key)
                elif files[key].get("sha256") != sha(cur):
                    self.notes.append("You changed %s, the program of an earlier kit hub, so it stays as it is, and a "
                                      "shortcut that names its folder still opens that earlier hub." % key)
                else:
                    self.add(Action("update", key, h, "", "A Kit hub shortcut made by an earlier version may start the "
                                    "program in this folder. The kit puts a small hand-over here that starts the current "
                                    "kit hub instead; the earlier program goes to the backup.",
                                    "Hands %s over to %s." % (key, fwd(current)), {"kit": {Path(key): data}}))

    def tracker_sources(self):
        kit, out = self.kit, []
        for p in sorted(kit.tracker.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc" and "tests" not in p.relative_to(kit.tracker).parts:
                rel = p.relative_to(kit.tracker).as_posix()
                if kit.tracker == kit.root and rel.split("/")[0] in ("global", "languages", "skills", "roles", "hooks", "project-template", "PROTOCOL.md", "install.py"):
                    continue
                out.append((rel, p))
        if kit.tracker != kit.root:
            for top in ("global", "languages", "skills", "roles", "hooks", "project-template"):
                for rel in kit.files(top):
                    out.append((rel, kit.path(rel)))
            for rel in ("PROTOCOL.md", "install.py"):
                out.append((rel, kit.path(rel)))
        return sorted(out)

    def python_for_hooks(self):
        if (self.kit.root / "python" / "SOURCE.txt").is_file():
            return fwd(self.p.private_python())
        priv = self.p.private_python()
        return fwd(priv) if priv.is_file() else fwd(Path(sys.executable).resolve())

    def plan_python(self):
        src = self.kit.root / "python"
        if not (src / "SOURCE.txt").is_file() or not any(self.a.needs_python(h) for h in self.a.hosts):
            return
        dst = self.p.builder / "python"
        first = (read_text(src / "SOURCE.txt") or "").split("\n")[0]
        have = (read_text(dst / "SOURCE.txt") or "").split("\n")[0]
        if have == first:
            return self.same(dst)
        sources = [(q.relative_to(src).as_posix(), q) for q in sorted(src.rglob("*")) if q.is_file() and not is_cache_file(q)]
        self.tree(dst, sources, "", "", "The kit's own Python (%s), which runs the kit hub and the hooks; nothing else uses it." % first)

    def plan_settings(self, host):
        """Hooks, the chat history setting and the projects list permission: one action per settings file."""
        a, p = self.a, self.p
        target = p.hooks_file(host)
        changes = []
        cur = read_text(target)
        try:
            data = json.loads(cur) if cur and cur.strip() else {}
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            wanted = a.hooks.get(host) or (host == "claude" and (a.keep_chats or a.projects_list))
            if wanted:
                self.notes.append("%s is not valid JSON, so the installer leaves it alone. Fix it and run plan again to add "
                                  "the kit's settings." % fwd(target))
            return
        new = json.loads(json.dumps(data))
        if a.hooks.get(host):
            tmpl = json.loads(self.kit.read("hooks/" + HOOK_TEMPLATE[host]).decode("utf-8"))
            trail = fwd(self.tracker_dir(host) / "trail.py")
            filled = fill_hooks(tmpl, host, self.python_for_hooks(), trail, a.block)
            events = filled[HOOK_BOX[host]]
            if host == "antigravity":
                drop_top_level_kit_hooks(new)
            box = new.setdefault(HOOK_BOX[host], {})
            for event, entries in events.items():
                kept = [e for e in box.get(event, []) if not is_kit_hook(e)]
                box[event] = kept + entries
            if host == "grok-desktop":
                # The app ignores a hooks file that has no version. One the owner already numbered stays as it is.
                new.setdefault("version", filled.get("version", 1))
            changes.append("the kit's hooks (%s)" % ("warn and stop" if a.block else "warn only"))
        if host == "claude" and a.keep_chats:
            if type(new.get("cleanupPeriodDays")) is not int or new["cleanupPeriodDays"] < 1:
                new["cleanupPeriodDays"] = 365
                changes.append("cleanupPeriodDays 365")
        if host == "claude":
            perms = new.get("permissions")
            allow = perms.get("allow") if isinstance(perms, dict) and isinstance(perms.get("allow"), list) else []
            broad = [r for r in allow if isinstance(r, str) and claude_rule_covers(r, self.p.home)]
            if broad:
                # Narrow any grant covering all of ~/.builder to protect the integrity records and saved answers.
                allow[:] = [r for r in allow if r not in broad]
                changes.append("narrows the edit permission for all of ~/.builder to ~/.builder/projects")
            if a.projects_list:
                allow = new.setdefault("permissions", {}).setdefault("allow", [])
                if NARROW_GRANT not in allow:
                    allow.append(NARROW_GRANT)
                    if not broad:
                        changes.append("the edit permission for ~/.builder/projects")
        out = json.dumps(new, indent=2, ensure_ascii=False) + "\n"
        if new == data:
            return self.same(target) if cur is not None else None
        self.add(Action("merge" if cur else "create", target, host, "hooks" if a.hooks.get(host) else "",
                        "Changes %s; every other setting stays as it is." % ", ".join(changes),
                        udiff(cur, out, target.name), {"kit": {target: out.encode("utf-8")}},
                        extra={"settings": changes}))

    def plan_codex_permission(self):
        if "codex" not in self.a.hosts:
            return
        target = self.p.dirs["codex"] / "config.toml"
        cur = read_text(target) or ""
        root = fwd(self.p.projects_dir)
        new, dropped = narrow_codex_roots(cur, self.p.home, root if self.a.projects_list else None)
        if new == cur:
            return
        added = root if self.a.projects_list and json.dumps(root) in new and json.dumps(root) not in cur else None
        if dropped:
            # A writable root covering all of ~/.builder would let the assistant modify the integrity records.
            reason = "Narrows Codex's write access: takes out %s, which reach%s all of %s%s." % (
                ", ".join(dropped), "es" if len(dropped) == 1 else "", fwd(self.p.builder),
                ", and adds %s, the projects list's own folder" % root if self.a.projects_list else "")
        else:
            reason = "Lets Codex edit the projects list folder, %s, and nothing else beyond its usual folders." % root
        self.add(Action("merge" if cur else "create", target, "codex", "", reason,
                        udiff(cur or None, new, "config.toml"), {"kit": {target: new.encode("utf-8")}},
                        extra={"config_lines": {"sandbox_workspace_write.writable_roots": added}} if added else None))

    def kit_skills_for_claude(self):
        """True when Claude Code's skills folder holds the kit's skills now or will after this plan."""
        if "claude" in self.a.hosts:
            return True
        found = read_text(self.p.skills_dir("claude") / "session-start" / "SKILL.md")
        return bool(found) and (known_file_version(found) is not None or norm(found) == norm(self.kit.read("skills/session-start/SKILL.md").decode("utf-8")))

    def plan_grok_config(self):
        """Grok Build's own settings: skip Claude Code's skills where the kit installs them there too, and let Grok
        Build edit the projects list folder without asking."""
        if "grok" not in self.a.hosts:
            return
        target = self.p.dirs["grok"] / "config.toml"
        cur = read_text(target)
        if cur is None and target.exists():
            self.notes.append("%s is not UTF-8 text, so the installer leaves it alone." % fwd(target))
            return
        grant = "Edit(%s/**)" % fwd(self.p.projects_dir) if self.a.projects_list else None
        new, changes, notes = grok_config(cur or "", self.kit_skills_for_claude(), grant)
        self.notes.extend("%s: %s" % (fwd(target), n) for n in notes)
        if new == (cur or ""):
            return self.same(target) if cur is not None else None
        lines = {}
        if GROK_SKIP_CLAUDE in changes:
            lines["compat.claude.skills"] = "false"
        if grant and any(c.startswith("Grok Build may edit the projects list") for c in changes):
            lines["permission.allow"] = grant
        self.add(Action("merge" if cur else "create", target, "grok", "", "Changes %s; every other setting stays as it is." % "; ".join(changes),
                        udiff(cur, new, "config.toml"), {"kit": {target: new.encode("utf-8")}},
                        extra={"config_lines": lines} if lines else None))

    def plan_projects(self):
        a = self.a
        found = []
        for folder in a.project_folders:
            base = Path(folder).expanduser()
            if not base.is_dir():
                self.notes.append("Project folder not found, so not searched: %s." % fwd(base))
                continue
            found.extend(find_projects(base, self.kit))
        seen = set()
        for pr in found:
            if pr["root"] in seen:
                continue
            seen.add(pr["root"])
            self.projects.append(pr)
        groups = {}
        for pr in self.projects:
            if pr["state"] == "no identity" and pr["tasks"]:
                groups.setdefault(pr["tasks"], []).append(pr["root"])
        for roots in groups.values():
            if len(roots) > 1:
                for pr in self.projects:
                    if pr["root"] in roots:
                        pr["copy_group"] = sorted(r for r in roots if r != pr["root"])
        if a.setup_project:
            self.plan_setup_project(Path(a.setup_project).expanduser())
        if a.projects_list:
            self.plan_projects_list()

    def plan_setup_project(self, folder):
        folder = project_folder(folder)
        words = self.kit.pack_words(self.a.records_language) if self.a.records_language != "en" else {}
        for rel in self.kit.files("project-template"):
            sub = rel[len("project-template/"):]
            if sub == "CLAUDE.md" and "claude" not in self.a.hosts:
                continue
            data = self.kit.read(rel)
            dest_rel = sub
            if sub.startswith("docs/"):
                name = sub[5:]
                dest_rel = "%s/%s" % (words.get("docs", "docs"), words.get(name, name))
                if name == "STATUS.md":
                    data = fill_project_block(data.decode("utf-8"), folder, self.today, self.a.records_language, words).encode("utf-8")
            elif sub.startswith("artifacts/"):
                dest_rel = "%s/%s" % (words.get("artifacts", "artifacts"), sub[len("artifacts/"):])
            target = folder / dest_rel
            refuse_links(folder, [target])
            if target.exists():
                self.same(target)
                continue
            self.add(Action("create", target, "", "project", "The project you asked to set up gets the kit's records and instructions.",
                            udiff(None, data.decode("utf-8"), Path(dest_rel).name) if sub == "docs/STATUS.md" else copy_note(rel, data),
                            {"kit": {target: data}}))

    def plan_projects_list(self):
        target = self.p.projects_list
        old = self.p.builder / "projects.md"
        cur = read_text(target)
        old_text = read_text(old) if cur is None else None
        text = cur if cur is not None else old_text if old_text is not None else "# Builder projects\n"
        add = []
        roots = [pr for pr in self.projects if pr["state"] in ("registered", "earlier format")]
        listed = {pr["root"] for pr in roots}
        found = [pr for pr in found_projects(self.p, self.kit) if pr["root"] not in listed]
        new_found = [pr["root"] for pr in found if ("- Folder: %s" % pr["root"]) not in text]
        if new_found:
            self.notes.append("The projects list gets %d project(s) the kit hub showed before the list existed: %s."
                              % (len(new_found), ", ".join(new_found)))
        roots += found
        if self.a.setup_project:
            folder = project_folder(self.a.setup_project)
            st, _d = status_files(folder, self.kit)
            info = describe_project(folder, read_text(st) or "", self.kit) if st is not None else {}
            if info.get("state") not in ("registered", "earlier format"):
                info = {"root": fwd(folder), "id": "", "about": "", "status": ""}
            roots.append(info)
        for pr in roots:
            if ("- Folder: %s" % pr["root"]) in text:
                continue
            pid = pr["id"] or "%s-%s" % (Path(pr["root"]).name, self.today)
            add.append("## %s\n- Folder: %s\n- About: %s\n- Works with: none\n- Status: %s (%s)\n" % (
                pid, pr["root"], pr.get("about") or "not described yet", pr.get("status") or "not described yet", self.today))
        if cur is not None and not add:
            return self.same(target)
        new = text.rstrip("\n") + "\n\n" + "\n".join(add) if add else text
        if old_text is not None:
            # Find the list at its legacy path to preserve project registrations when narrowing edit access.
            return self.add(Action("create", target, "", "",
                                   "Moves your projects list into its own folder, so the assistants may edit it and nothing "
                                   "else of ~/.builder, where the kit keeps its record of approved texts and your answers "
                                   "from the hub.",
                                   "Moves %s to %s.\n%s" % (fwd(old), fwd(target), udiff(old_text, new, "projects.md") if add else ""),
                                   {"kit": {target: new.encode("utf-8"), old: None}}))
        self.add(Action("create" if cur is None else "merge", target, "", "",
                        "The list of your projects that every assistant reads and keeps up to date.",
                        udiff(cur, new, "projects.md"), {"kit": {target: new.encode("utf-8")}}))

    def plan_retired(self):
        """Pages and copies earlier versions wrote that this version no longer uses: removed only on the owner's choice."""
        cands = []
        for h in self.a.hosts:
            kd = self.p.kit_dir(h)
            cands.append(kd / "dashboard.html")
            summ = kd / "state" / "summaries"
            if summ.is_dir():
                cands.extend(sorted(q for q in summ.rglob("*") if q.is_file()))
        cands.append(self.p.home / "Documents" / "Builder dashboard.html")
        for pr in self.projects:
            cands.append(Path(pr["root"]) / "artifacts" / "trail-map.html")
        if "codex" in self.a.hosts:
            old = self.p.dirs["codex"] / "skills"
            for name in self.kit.skills():
                f = old / name / "SKILL.md"
                if f.is_file() and known_file_version(read_text(f) or "") and (self.p.skills_dir("codex") / name / "SKILL.md").exists():
                    cands.append(f)
        for f in cands:
            if not f.is_file():
                continue
            cur = read_bytes(f)
            if self.kept(f, cur, b""):
                continue
            self.add(Action("remove", f, "", "", "An earlier version of the kit wrote this; this version no longer uses it. "
                            "kit removes it (a backup is kept); mine keeps it.", "Removes %s (%d bytes)." % (f.name, len(cur)),
                            {"mine": {}, "kit": {f: None}}, choices=["mine", "kit"], recommend="kit",
                            extra={"kept": {"current": sha(cur), "kit": sha(b"")}}))

    def kit_source(self, host, key):
        """Return the kit file an installed file was copied from, as a path inside the kit, or None for another file."""
        p = Path(key)
        places = [(self.p.skills_dir(host), "skills/")]
        for d in [self.p.entry_dir(host)] + self.p.legacy_entry_dirs(host):
            places += [(d / "builder-languages", "languages/"), (d / "builder-interface", "languages/interface/"),
                       (d / "builder-template", "project-template/")]
        for folder, prefix in places:
            try:
                return prefix + p.relative_to(folder).as_posix()
            except ValueError:
                continue
        return None

    def plan_dropped(self):
        """Kit files an earlier version installed that this kit no longer ships: removed only on the owner's choice,
        and only when nobody changed them; a changed one stays, and the notes say so."""
        kept = []
        for key, rec in sorted((self.manifest.get("files") or {}).items()):
            if not isinstance(rec, dict) or is_own_file(rec) or rec.get("host") not in self.a.hosts:
                continue
            rel = self.kit_source(rec["host"], key)
            cur = read_bytes(key)
            if rel is None or cur is None or self.kit.path(rel).exists() or self.kept(key, cur, b""):
                continue
            wrote, _text = self.base_of(key, rec.get("kind"))
            if not wrote or sha(cur) != wrote:
                kept.append(key)
                continue
            self.add(Action("remove", key, rec["host"], rec.get("kind") or "",
                            "The kit no longer ships this file, and you had not changed it. kit removes it (a backup is "
                            "kept); mine keeps it.", "Removes %s (%d bytes)." % (Path(key).name, len(cur)),
                            {"mine": {}, "kit": {Path(key): None}}, choices=["mine", "kit"], recommend="kit",
                            extra={"kept": {"current": sha(cur), "kit": sha(b"")}}))
        if kept:
            self.notes.append("The kit no longer ships %s, but you changed %s, so %s and nothing removes %s." % (
                ", ".join(kept), "it" if len(kept) == 1 else "them", "it stays" if len(kept) == 1 else "they stay",
                "it" if len(kept) == 1 else "them"))

    def run(self):
        for h in self.a.hosts:
            self.plan_host(h)
        self.plan_codex_permission()
        self.plan_grok_config()
        self.plan_python()
        self.plan_handover()
        self.plan_projects()
        self.plan_retired()
        self.plan_dropped()
        return self._finish()

    def run_host(self, host):
        """Plan one assistant only, as turning it on does: its texts, its settings and the kit's Python.

        The answers' other assistants, the projects and the pages of earlier versions are left out of this plan."""
        self.a.hosts = [host]
        self.plan_host(host)
        self.plan_codex_permission()
        self.plan_grok_config()
        self.plan_python()
        self.plan_dropped()
        return self._finish()

    def _finish(self):
        if self.yours_kept:
            n = len(self.yours_kept)
            self.notes.append("Your changes stay in %d kit file%s whose kit text did not change since %s installed: %s." % (
                n, "" if n == 1 else "s", "it was" if n == 1 else "they were", ", ".join(sorted(self.yours_kept))))
        if self.adapted:
            self.notes.append("Your setup has been adapted: it is in your own words, and an update would replace your version "
                              "with the English one. Every file of it is a choice below, and keeping yours is recommended. "
                              "What changed since your version is listed under Changes since your version.")
        for h in self.a.hosts:
            entry = self.p.entry(h)
            if h == "codex":
                for over in sorted(self.p.dirs["codex"].glob("AGENTS.override.md")):
                    self.notes.append("Codex reads %s before AGENTS.md, so it may take precedence over the kit." % fwd(over))
        if self.shortcut_tracker() and self.shortcut_wanted():
            self.notes.append("After apply, the installer puts the Kit hub shortcut on the desktop, or where your system "
                              "lists your apps when the desktop cannot take it, and says which. A shortcut the kit made "
                              "that already opens the hub through the launcher stays as it is, so any permission you "
                              "gave it stays too; an older one is replaced where it is.")
        if self.shortcut_tracker() and (self.shortcut_wanted() or self.p.builder.joinpath(LAUNCH_FILE).exists()):
            self.notes.append("After apply, the installer points %s, the file the Kit hub shortcut runs, at this "
                              "version's kit hub." % fwd(self.p.builder / LAUNCH_FILE))
        if not _git_ok():
            self.notes.append("Git is not installed. Each checkpoint saves a local Git commit so any change can be undone. "
                              "To install it: `winget install --id Git.Git -e` on Windows, `xcode-select --install` on macOS, "
                              "or the distribution's package manager on Linux. The installer does not install it.")
        order = {h: i for i, h in enumerate(("",) + HOSTS)}
        self.actions.sort(key=lambda x: (order.get(x.host, 9), KIND_ORDER.get(x.kind, 9), x.target))
        for i, act in enumerate(self.actions, 1):
            act.id = "a%d" % i
        return self


def _git_ok():
    git = git_program()
    if git is None:
        return False
    try:
        return subprocess.run([git, "--version"], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _sentence(s):
    s = " ".join(s.split())
    return s if s.endswith((".", "!", "?")) else s + "."


def _block_lines(block):
    out = []
    for _l, _v, raw in bullets(block):
        out.append(raw)
    return out


def set_role_model(text, host, choice):
    """Return a role file with its model line set from the Role models answer; auto and host default leave it unset."""
    text = plain_ends(text)
    c = (choice or "").strip()
    low = c.lower()
    if low in ("auto", "host default", ""):
        return text
    family = re.sub(r"\s+latest$", "", low).strip()
    if host == "claude":
        return re.sub(r"(?m)^# model:.*$", "model: %s" % family.split()[-1], text, count=1)
    if host == "codex":
        # Codex takes an exact model id; a family preference such as "Sol latest" stays a preference.
        if " " in family or low.endswith("latest"):
            return text
        return re.sub(r'(?m)^# model = ""$', 'model = "%s"' % family, text, count=1)
    if host in ("grok", "grok-desktop"):
        # Only an exact Grok Build model id goes into the file; a family such as "Grok latest" stays a preference.
        if not re.match(r"^grok-[a-z0-9.\-]+$", family):
            return text
        return re.sub(r"(?m)^# model:.*$", "model: %s" % family, text, count=1)
    tier = "flash_lite" if "lite" in family else "flash" if "flash" in family else "pro" if ("pro" in family or "neon" in family) else "inherit"
    return re.sub(r"(?m)^model: inherit$", "model: %s" % tier, text, count=1)


def is_kit_hook(entry):
    """True for a hook entry that runs the kit's `trail.py hook` command, at any depth."""
    if isinstance(entry, dict):
        return any(is_kit_hook(v) for v in entry.values())
    if isinstance(entry, list):
        return any(is_kit_hook(v) for v in entry)
    return isinstance(entry, str) and bool(KIT_HOOK_RE.search(entry))


def fill_hooks(tmpl, host, python, trail, block, system=None):
    """Return the hook template with this computer's Python and tracker, and --block when chosen.

    system is os.name unless given: outside Windows a JSON fallback is put in single quotes, because Antigravity runs
    hooks there with sh -c, which strips bare double quotes, while cmd on Windows would print single quotes."""
    posix = (system or os.name) != "nt"

    def fill(v):
        if isinstance(v, dict):
            return {k: fill(x) for k, x in v.items()}
        if isinstance(v, list):
            return [fill(x) for x in v]
        if isinstance(v, str):
            v = v.replace("{PYTHON}", python).replace("{TRAIL}", trail)
            if block:
                # sessionStart stays without --block. subagentStart is a permission hook: an empty answer must not
                # be forced with "|| exit 0", which the desktop app treats as a refusal.
                v = re.sub(r"(hook %s (?:PreToolUse|Stop|subagentStart|stop))\b" % re.escape(host), r"\1 --block", v)
            if posix:
                v = re.sub(r"\|\| echo (\{[^']*\})$", r"|| echo '\1'", v)
            return v
        return v
    return fill(tmpl)


def fill_project_block(text, folder, today, code, words):
    w = lambda k: words.get(k, k)
    text = plain_ends(text)
    text = text.replace("<short-name>-<YYYY-MM-DD>", "%s-%s" % (folder.name, today))
    text = text.replace("<absolute path of the folder that contains this docs/ folder>", fwd(folder))
    text = re.sub(r"(?m)^- Records language: en$", "- %s: %s" % (w("Records language"), code), text)
    if words:
        for k in ("Project id", "Project root", "Name", "About", "Works with", "Focus", "Next action", "Blocked on"):
            text = text.replace("**%s:**" % k, "**%s:**" % w(k))
        for k in ("Status", "Project", "Now", "Plans", "Tasks"):
            text = re.sub(r"(?m)^(#{1,2}) %s$" % k, lambda m: "%s %s" % (m.group(1), w(k)), text)
        for k in ("Goal", "Definition", "Tags", "State", "Owner", "Started", "Target", "Accept", "Review"):
            text = re.sub(r"(?m)^(\s*)- %s:" % k, lambda m: "%s- %s:" % (m.group(1), w(k)), text)
    return text



REPARSE_LINK_TAGS = (0xA000000C, 0xA0000003)  # Windows symbolic link and junction


def _is_link(path):
    """True when path itself is a symbolic link or a Windows junction, dangling or not."""
    if os.path.islink(str(path)):
        return True
    try:
        return getattr(os.lstat(str(path)), "st_reparse_tag", 0) in REPARSE_LINK_TAGS
    except OSError:
        return False


def link_inside(root, path):
    """Return the first link below root on the way to path, path included, or None.

    Reading or writing through such a link would copy an outside file into the project, or write outside it."""
    cur = Path(root)
    for part in Path(path).relative_to(root).parts:
        cur = cur / part
        if _is_link(cur):
            return cur
    return None


def refuse_links(root, paths):
    """Refuse when any path lies at or under a link below root, which must already be resolved. The last test is the
    tracker's own rule, so a kind of link the first test does not know is refused too."""
    for path in paths:
        path = Path(path)
        link = link_inside(root, path)
        if link is None and os.path.normcase(os.path.realpath(str(path))) != os.path.normcase(os.path.abspath(str(path))):
            link = path
        if link is not None:
            raise Refused("%s is a link. The installer does not read or write through links inside a project, so "
                          "nothing was changed. Replace the link with a real file or folder, then try again." % fwd(link))


def project_folder(folder):
    """Return a project folder resolved, refusing one that is itself a link. Links above it are kept, as a home
    folder under a link is ordinary."""
    given = Path(os.path.abspath(str(Path(folder).expanduser())))
    if _is_link(given):
        raise Refused("%s is a link. Name the project's real folder, so its records are read and written where they "
                      "are. Nothing was changed." % fwd(given))
    return given.resolve()


def _status_names(kit):
    names = [("docs", "STATUS.md")]
    for code in kit.packs:
        words = kit.pack_words(code)
        names.append((words.get("docs", "docs"), words.get("STATUS.md", "STATUS.md")))
    return names


def status_files(root, kit):
    """Return the status record of a project folder under any pack's names, or None. A record reached through a
    link counts as none, so a scan never reads it."""
    root = Path(root)
    for d, s in _status_names(kit):
        if (root / d / s).is_file() and link_inside(root, root / d / s) is None:
            return root / d / s, d
    return None, None


def found_projects(profile, kit):
    """Return the registered projects the kit hub has a stored view of, read from each view's project folder.

    A project the hub showed before the projects list existed is listed this way; any other project joins the list
    when the kit is set up in it again."""
    out, seen = [], set()
    store = profile.builder / "kit-hub"
    if not store.is_dir():
        return out
    for f in sorted(store.glob("project-*.json")):
        try:
            root = json.loads(f.read_text(encoding="utf-8")).get("summary", {}).get("root")
        except (OSError, ValueError, AttributeError):
            continue
        if not isinstance(root, str) or not root:
            continue
        folder = Path(root)
        if not folder.is_dir() or _is_link(folder):
            continue
        st, _d = status_files(folder, kit)
        if st is None:
            continue
        info = describe_project(folder, read_text(st) or "", kit)
        if info["state"] in ("registered", "earlier format") and info["root"] not in seen:
            seen.add(info["root"])
            out.append(info)
    return out


def find_projects(base, kit):
    out = []
    for dirpath, dirnames, _files in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        root = Path(dirpath)
        st, _d = status_files(root, kit)
        if st is None:
            continue
        text = read_text(st) or ""
        info = describe_project(root, text, kit)
        out.append(info)
    return out


def describe_project(root, text, kit):
    tasks = section(text, "Tasks")
    pid = re.search(r"\*\*[^*\n]*?(?:id|kimliği|ID)[^*\n]*:\*\*\s*(.+)", text)
    proot = re.search(r"\*\*Project root:\*\*\s*(.+)", text)
    about = re.search(r"\*\*About:\*\*\s*(.+)", text)
    focus = re.search(r"\*\*Focus:\*\*\s*(.+)", text)
    nxt = re.search(r"\*\*Next action:\*\*\s*(.+)", text)
    kit_shape = bool(re.search(r"(?m)^## ", text)) and ("## Tasks" in text or "## Now" in text or "## Project" in text)
    if not kit_shape:
        state = "not a kit project"
    elif "## Project" not in text and not proot:
        state = "no identity"
    elif proot and not _same_path(proot.group(1).strip(), root) and "any clone" not in proot.group(1):
        state = "root elsewhere"
    else:
        state = "earlier format" if migration_needed(root, kit) else "registered"
    return {"root": fwd(root.resolve()), "state": state, "tasks": norm(tasks), "id": pid.group(1).strip() if pid else "",
            "about": about.group(1).strip() if about and "<" not in about.group(1) else "",
            "status": "; ".join(x.group(1).strip() for x in (focus, nxt) if x and "<" not in x.group(1))}


def _same_path(a, b):
    na = os.path.normcase(os.path.normpath(str(a).replace("/", os.sep)))
    nb = os.path.normcase(os.path.normpath(str(Path(b).resolve())))
    return na == nb


def section(text, name):
    m = re.search(r"(?ms)^## %s[ \t]*$(.*?)(?=^## |\Z)" % re.escape(name), (text or "").replace("\r\n", "\n"))
    return m.group(1) if m else ""


def migration_needed(root, kit):
    try:
        mp = MigrationPlanner(kit, root, "2000-01-01", probe=True).run()
    except Refused:
        return False
    return bool(mp.actions)



TASK_RE = re.compile(r"^(\s*-\s+\[[ xX]\]\s+)(.*)$")
STATUS_WORDS = {"in progress": "doing", "in-progress": "doing", "wip": "doing", "started": "doing", "ongoing": "doing",
                "open": "todo", "pending": "todo", "not started": "todo", "to do": "todo",
                "finished": "done", "complete": "done", "completed": "done"}


class MigrationPlanner:
    """Plans the move of one project's records to the current format. Every changed file is first copied word for
    word into its archive; nothing is invented, and what cannot be converted mechanically is listed for a person."""

    def __init__(self, kit, root, today, copy_of=None, default_plan=None, probe=False):
        self.kit, self.root, self.today = kit, project_folder(root), today
        self.copy_of = project_folder(copy_of) if copy_of else None
        self.default_plan = default_plan
        self.probe = probe
        self.actions, self.notes, self.unchanged = [], [], []
        self.reasons = {}
        st, docs = status_files(self.root, kit)
        if st is None:
            # A record behind a link is not read, but the owner is told about the link rather than about no records.
            refuse_links(self.root, [self.root / d / s for d, s in _status_names(kit)])
            raise Refused("No Builder records in %s: there is no docs/STATUS.md. Name the project's own folder." % fwd(self.root))
        self.docs = self.root / docs
        self.code = "en"
        if (st.name, docs) != ("STATUS.md", "docs"):
            # English first: a pack that keeps some English names must not claim an English project.
            for code in sorted(kit.packs):
                words = kit.pack_words(code)
                if words.get("STATUS.md") == st.name and words.get("docs") == docs:
                    self.code = code
                    break
        self.words = kit.pack_words(self.code) if self.code != "en" else {}
        self.status_path = st

    def w(self, k):
        return self.words.get(k, k)

    def name(self, rec):
        return self.words.get(rec, rec)

    def template_header(self, rec):
        text = (read_text(self.kit.template / "docs" / rec) or "")
        m = re.match(r"(?s)(.*?<!--.*?-->\n)", text)
        return m.group(1) if m else None

    def replace_header(self, rec, text):
        """Return text with its HOW TO comment replaced by the current template's, for English records only."""
        if self.code != "en":
            return text
        new_head = self.template_header(rec)
        m = re.match(r"(?s)(\s*#[^\n]*\n.*?<!--.*?-->\n)", text)
        if not new_head or not m or "HOW TO USE THIS FILE" not in m.group(1):
            return text
        return new_head + text[m.end(1):]

    def run(self):
        texts, raws, eols = {}, {}, {}
        refuse_links(self.root, [self.docs / self.name(r) for r in list(RECORDS) + [ARCHIVE_OF[r] for r in RECORDS]])
        for rec in RECORDS:
            p = self.docs / self.name(rec)
            raws[rec] = read_text(p) if p.is_file() else None
            eols[rec] = "\r\n" if raws[rec] and "\r\n" in raws[rec] else "\n"
            texts[rec] = raws[rec].replace("\r\n", "\n") if raws[rec] is not None else None
        new = dict(texts)
        decisions_add, needs_lines = [], []
        if texts["STATUS.md"] is not None:
            new["STATUS.md"], decisions_add, needs_lines = self.convert_status(texts["STATUS.md"], texts["DECISIONS.md"] or "")
        if texts["DECISIONS.md"] is not None:
            new["DECISIONS.md"] = self.convert_decisions(texts["DECISIONS.md"], decisions_add)
        elif decisions_add:
            self.notes.append("The status record asks the user %d question(s), but there is no decisions record to hold them. "
                              "They stay in the status record as they are." % len(decisions_add))
        for rec in ("JOURNAL.md", "LESSONS.md", "RESEARCH.md"):
            if texts[rec] is not None:
                new[rec] = self.replace_header(rec, texts[rec])
        archives = {}
        for rec in RECORDS:
            if texts[rec] is None or new[rec] == texts[rec]:
                continue
            arc = self.docs / self.name(ARCHIVE_OF[rec])
            archives.setdefault(arc, read_text(arc) if arc.is_file() else None)
            stamp = "%s: %s before the move to Builder Kit %s" % (self.today, self.name(rec), self.kit.version)
            block = "### %s\n\nWord for word, copied by the installer before it changed the file.\n\n%s\n" % (
                stamp, fence(raws[rec], "text"))
            base = archives[arc]
            if base is None:
                base = "# %s\n" % self.name(ARCHIVE_OF[rec])[:-3]
            archives[arc] = base.rstrip("\n") + "\n\n" + block
        for arc, text in sorted(archives.items()):
            cur = read_text(arc)
            self.actions.append(Action("create" if cur is None else "update", arc, "", "",
                                       "Each record the move changes is first copied here word for word, so nothing is lost.",
                                       udiff(cur, text, arc.name), {"kit": {arc: text.encode("utf-8")}}))
        for rec in RECORDS:
            if texts[rec] is None or new[rec] == texts[rec]:
                continue
            p = self.docs / self.name(rec)
            self.actions.append(Action("update", p, "", "", self.reasons.get(rec, "Brings the record's guidance to the current format."),
                                       udiff(texts[rec], new[rec], p.name), {"kit": {p: new[rec].replace("\n", eols[rec]).encode("utf-8")}},
                                       extra={"original_sha": sha(fenced_form(raws[rec])), "archive": fwd(self.docs / self.name(ARCHIVE_OF[rec]))}))
        # The archives come first so apply writes them before it changes any record.
        for i, act in enumerate(self.actions, 1):
            act.id = "a%d" % i
        return self

    def convert_status(self, text, decisions):
        reasons = []
        out = text
        w = self.w
        if "## %s" % w("Project") not in out:
            if self.copy_of:
                pid, proot = self.identity_of(self.copy_of)
                reasons.append("adds the Project block of the original folder, as this folder is its copy")
            else:
                pid, proot = "%s-%s" % (self.root.name, self.today), fwd(self.root)
                reasons.append("adds the Project block, the folder's identity")
            # A blank line before the Records language line: readers join a line that follows a bold field into it.
            block = "## %s\n\n**%s:** %s\n**%s:** %s\n\n- %s: %s\n\n" % (w("Project"), w("Project id"), pid, w("Project root"), proot,
                                                                       w("Records language"), self.code)
            m = re.search(r"(?m)^## ", out)
            out = out[:m.start()] + block + out[m.start():] if m else out.rstrip("\n") + "\n\n" + block
        elif not re.search(r"(?m)^\s*-?\s*\**%s:?\**:?" % re.escape(w("Records language")), section(out, w("Project"))):
            m = re.search(r"(?ms)^## %s[ \t]*$(.*?)(?=^## |\Z)" % re.escape(w("Project")), out)
            body = m.group(1).rstrip("\n")
            out = out[:m.start(1)] + body + "\n\n- %s: %s\n\n" % (w("Records language"), self.code) + out[m.end(1):].lstrip("\n")
            reasons.append("adds the Records language line")
        tasks_sec = re.search(r"(?ms)^## %s[ \t]*$(.*?)(?=^## |\Z)" % re.escape(w("Tasks")), out)
        plans = []
        if tasks_sec:
            lines = tasks_sec.group(1).split("\n")
            new_lines = []
            for line in lines:
                m = TASK_RE.match(line)
                if not m:
                    new_lines.append(line)
                    continue
                body = m.group(2)
                ep = re.search(r"\[(?:epic|plan):\s*([^\]]+)\]", body)
                if ep:
                    plan = ep.group(1).strip()
                    body = body.replace(ep.group(0), "[plan: %s]" % plan, 1)
                elif self.default_plan:
                    plan = self.default_plan
                    body = re.sub(r"^(\[P\d\]\s*)", r"\1[plan: %s] " % plan, body) if re.match(r"^\[P\d\]", body) else "[plan: %s] %s" % (plan, body)
                else:
                    plan = None
                if plan and plan not in [x[0] for x in plans]:
                    plans.append((plan, []))
                if plan:
                    dict(plans)[plan].append(m.group(1).strip().startswith("- [x]") or m.group(1).strip().startswith("- [X]"))
                body = self.map_task_state(body)
                new_lines.append(m.group(1) + body)
            out = out[:tasks_sec.start(1)] + "\n".join(new_lines) + out[tasks_sec.end(1):]
            if any(re.search(r"\[epic:", l) for l in lines):
                reasons.append("turns epic tags into plans")
            unplanned = [l for l in new_lines if TASK_RE.match(l) and "[plan:" not in l]
            if unplanned:
                self.notes.append("%d task(s) name no plan. They show under Needs a plan until the assistant files each one "
                                  "under a plan, or run migrate again with --default-plan \"<name>\"." % len(unplanned))
        if "## %s" % w("Plans") not in out:
            blocks = []
            for plan, dones in plans:
                state = w("done") if dones and all(dones) else w("active")
                blocks.append("### %s\n- %s: %s\n- %s: %s\n- %s:\n- %s: %s\n- %s:\n- %s:\n- %s:\n" % (
                    plan, w("Goal"), TO_FILL, w("Definition"), TO_FILL, w("Tags"), w("State"), state, w("Owner"),
                    w("Started"), w("Target")))
            plans_sec = "## %s\n\n%s\n" % (w("Plans"), "\n".join(blocks) if blocks else "")
            if tasks_sec:
                m = re.search(r"(?m)^## %s[ \t]*$" % re.escape(w("Tasks")), out)
                out = out[:m.start()] + plans_sec + out[m.start():]
            else:
                out = out.rstrip("\n") + "\n\n" + plans_sec
            reasons.append("adds the Plans list%s, with each plan's goal and definition left to fill in" % (
                " (%d plan%s)" % (len(plans), "" if len(plans) == 1 else "s") if plans else ""))
        decisions_add, needs = [], []
        needs_sec = re.search(r"(?ms)^## %s[ \t]*$(.*?)(?=^## |\Z)" % re.escape(w("Needs from you")), out)
        if needs_sec:
            items = [l for l in needs_sec.group(1).split("\n") if re.match(r"^\s*(?:[-*]|\d+[.)])\s+", l)]
            convertible = [l for l in items if not re.search(r"\b%s-\d+\b" % re.escape(w("Q")), l)]
            if convertible:
                nxt = next_q(decisions + "\n" + (read_text(self.docs / self.name("decisions-archive.md")) or ""), w("Q"))
                kept_lines = [l for l in items if l not in convertible]
                for l in convertible:
                    body = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", l).strip()
                    m = re.match(r"^\*\*(?:Ask\s*\d+\s*[^\w\s]?\s*)?(.+?):?\*\*:?\s*(.*)$", body)
                    title, rest = (m.group(1).strip().rstrip(":"), m.group(2).strip()) if m else (body, "")
                    q = "%s-%d" % (w("Q"), nxt)
                    nxt += 1
                    decisions_add.append("%s | %s | %s: %s | %s: quoted from the status record's \"%s\" list: \"%s\"" % (
                        self.today, w("OPEN"), q, title, w("WHY ASKED"), w("Needs from you"), body))
                    needs.append("- %s: %s" % (q, title))
                rest = out[needs_sec.end(1):].lstrip("\n")
                new_sec = "\n\n" + "\n".join(kept_lines + needs) + ("\n\n" if rest else "\n")
                out = out[:needs_sec.start(1)] + new_sec + rest
                reasons.append("moves %d question(s) from \"%s\" into the decisions record as numbered open questions" % (
                    len(convertible), w("Needs from you")))
        out = self.replace_header("STATUS.md", out)
        if out != text and not reasons:
            reasons.append("brings the record's guidance to the current format")
        if reasons:
            self.reasons["STATUS.md"] = "The status record " + "; ".join(reasons) + "."
        return out, decisions_add, needs

    def map_task_state(self, body):
        m = re.search(r"\(([^()]*)\)\s*$", body)
        if not m:
            return body
        inner = m.group(1)
        parts = re.split(r"[;,]\s*", inner)
        head = parts[0].strip()
        mapped = STATUS_WORDS.get(head.lower())
        changed = False
        if mapped:
            parts[0] = mapped
            changed = True
        for i, part in enumerate(parts[1:], 1):
            om = re.match(r"^owner\s+(?!:)(.+)$", part.strip(), re.I)
            if om:
                parts[i] = "owner: %s" % om.group(1).strip()
                changed = True
        if not changed:
            return body
        sep = "; " if ";" in inner or any(p.startswith("owner:") for p in parts) else ", "
        return body[:m.start(1)] + sep.join(parts) + body[m.end(1):]

    def convert_decisions(self, text, add):
        reasons = []
        out = text
        w = self.w
        archive = read_text(self.docs / self.name("decisions-archive.md")) or ""
        nxt = next_q(text + "\n" + archive, w("Q")) + len(add)
        lines = out.split("\n")
        open_re = re.compile(r"^(\d{4}-\d{2}-\d{2})\s*\|\s*%s\s*\|(?!\s*%s-\d+)\s*(.*)$" % (re.escape(w("OPEN")), re.escape(w("Q"))))
        converted = 0
        answered = []
        idx = [i for i, l in enumerate(lines) if open_re.match(l)]
        for i in reversed(idx):
            m = open_re.match(lines[i])
            day = m.group(1)
            refs = [l for l in lines[:i] if (w("DECIDED") in l or w("WITHDRAWN") in l) and day in l]
            if refs:
                answered.append(lines[i])
                continue
            q = "%s-%d" % (w("Q"), nxt)
            nxt += 1
            lines[i] = "%s | %s | %s: %s" % (day, w("OPEN"), q, m.group(2))
            converted += 1
        if converted:
            reasons.append("numbers %d open question(s) in the current Q-n form, their words unchanged" % converted)
        if answered:
            self.notes.append("%d earlier open question(s) already have an answer that names them by date; they stay as they "
                              "are, so the answer still finds its question." % len(answered))
        out = "\n".join(lines)
        if add:
            body_start = _first_entry_index(out)
            out = out[:body_start] + "\n".join(add) + "\n" + out[body_start:]
            reasons.append("adds %d open question(s) moved from the status record" % len(add))
        out = self.replace_header("DECISIONS.md", out)
        if out != text and not reasons:
            reasons.append("brings the record's guidance to the current format")
        if reasons:
            self.reasons["DECISIONS.md"] = "The decisions record " + "; ".join(reasons) + "."
        return out

    def identity_of(self, folder):
        st, _d = status_files(folder, self.kit)
        text = read_text(st) if st else ""
        pid = re.search(r"\*\*Project id:\*\*\s*(.+)", text or "")
        proot = re.search(r"\*\*Project root:\*\*\s*(.+)", text or "")
        if not (pid and proot):
            raise Refused("The original folder %s has no Project block yet. Migrate the original first." % fwd(folder))
        return pid.group(1).strip(), proot.group(1).strip()


def next_q(text, letter="Q"):
    nums = [int(n) for n in re.findall(r"\b%s-(\d+)\b" % re.escape(letter), text or "")]
    return (max(nums) if nums else 0) + 1


def _first_entry_index(text):
    """Return where the first entry of a newest-first record goes: after its title and HOW TO comment."""
    pos = 0
    m = re.match(r"(?s)\s*#[^\n]*\n", text)
    if m:
        pos = m.end()
    m2 = re.match(r"(?s)\s*<!--.*?-->\n", text[pos:])
    if m2:
        pos += m2.end()
    while text[pos:pos + 1] == "\n":
        pos += 1
    return pos



def plan_data(planner, kind, profile, answers_path, answers_bytes, project=""):
    acts = [a.to_json() for a in planner.actions]
    data = {"kind": kind, "kit_version": planner.kit.version, "from_version": getattr(planner, "from_version", ""),
            "created": planner.today, "project": project, "file": fwd(profile.builder / PLAN_MD),
            "kit": fwd(planner.kit.root), "profile": profile.record(),
            "answers": fwd(answers_path) if answers_path else "", "answers_sha256": sha(answers_bytes) if answers_bytes else "",
            "options": getattr(planner, "options", {}),
            "actions": acts, "unchanged": sorted(planner.unchanged), "notes": planner.notes,
            "projects": getattr(planner, "projects", [])}
    if getattr(planner, "adapted", None):
        data["changes_since"] = changes_since(planner.kit.history(), planner.from_version)
    return data


def changes_since(history, version):
    out = []
    for m in re.finditer(r"(?ms)^## (\d+\.\d+(?:\.\d+)?)[^\n]*\n(.*?)(?=^## |\Z)", history or ""):
        if version_tuple(m.group(1)) > version_tuple(version):
            first = [l for l in m.group(2).split("\n") if l.startswith("- ")]
            out.append("%s: %d changes, see HISTORY.md" % (m.group(1), len(first)))
    return out


def render_md(data):
    """Return install-plan.md: what a person reads before anything is written."""
    kind_word = {"install": "First install", "update": "Update", "upgrade": "Upgrade from an earlier version",
                 "migrate": "Move one project's records to the current format"}[data["kind"]]
    L = ["# Builder Kit plan", "",
         "- Kind: %s (%s)" % (data["kind"], kind_word),
         "- Kit version: %s%s" % (data["kit_version"], " (now %s)" % data["from_version"] if data["from_version"] else ""),
         "- Made: %s" % data["created"]]
    if data["project"]:
        L.append("- Project: %s" % data["project"])
    else:
        L.append("- Home folder: %s" % data["profile"]["home"])
        L.append("- Answers: %s" % data["answers"])
    acts = data["actions"]
    choices = [a for a in acts if a["conflict"]]
    L += ["",
          "Nothing has been written yet. `install.py apply` does exactly what this plan lists, after it copies every file it "
          "changes to a backup. Each action below names its file, why, and the exact difference.", ""]
    if not acts:
        L += ["**Nothing to do.** Every file already matches the kit and your answers.", ""]
    else:
        L += ["## Summary", ""] + ["- %s" % s for s in _summary(data)] + [""]
    if choices:
        L += ["## Choices to make (%d)" % len(choices), "",
              "Each of these waits for your decision. Write one of the choices after `Choice:`; apply refuses while one is "
              "empty. `mine` keeps your version, `kit` uses the kit's, `merge` keeps your text and takes the kit's changes "
              "too.", ""]
        for a in choices:
            L += _md_block(a, True)
    rest = [a for a in acts if not a["conflict"]]
    blocks = [a for a in rest if a["diff"].startswith("--- ")]
    rows = [a for a in rest if not a["diff"].startswith("--- ")]
    if blocks:
        L += ["## Changes (%d)" % len(blocks), ""]
        for a in blocks:
            L += _md_block(a, False)
    if rows:
        L += ["## New files and copies (%d)" % len(rows), "", "| Id | Action | File | Why | Difference |", "| --- | --- | --- | --- | --- |"]
        for a in rows:
            L.append("| %s | %s | %s | %s | %s |" % (a["id"], a["action"], a["target"], _cell(a["reason"]), _cell(a["diff"])))
        L.append("")
    if data.get("projects"):
        L += ["## Projects found", "", "The plan changes no project. A project in an earlier format moves to the current one "
              "with its own plan: `install.py migrate <folder>`.", ""]
        for pr in data["projects"]:
            extra = ""
            if pr.get("copy_group"):
                extra = "; same tasks as %s, so one is probably a copy: migrate the original first, then the copy with --copy-of <original>" % ", ".join(pr["copy_group"])
            L.append("- %s: %s%s" % (pr["root"], pr["state"], extra))
        L.append("")
    if data.get("notes"):
        L += ["## Notes", ""] + ["- %s" % n for n in data["notes"]] + [""]
    if data.get("changes_since"):
        L += ["## Changes since your version", ""] + ["- %s" % n for n in data["changes_since"]] + [""]
    if data.get("unchanged"):
        L += ["## Already as planned (%d files)" % len(data["unchanged"]), "",
              "These match the kit and your answers, so nothing is done to them.", ""]
    return "\n".join(L).rstrip("\n") + "\n"


def _summary(data):
    """Return one line per folder: what the plan does there, in counts, for a person to read first."""
    base = data["project"] or data["profile"]["home"]
    groups = {}
    for a in data["actions"]:
        if not a["target"].startswith(base.rstrip("/") + "/"):
            # A project set up during an install lies outside the home: name its own folders.
            key = a["target"].rsplit("/", 1)[0]
        else:
            parts = a["target"][len(base):].lstrip("/").split("/")
            folder = "/".join(parts[:2]) if len(parts) > 2 else (parts[0] if len(parts) > 1 else "")
            key = (base.rstrip("/") + "/" + folder) if folder else base
        g = groups.setdefault(key, {})
        g[a["action"]] = g.get(a["action"], 0) + 1
    words = {"create": "new", "update": "changed", "merge": "merged", "remove": "to remove", "keep": "kept", "skip": "skipped"}
    out = []
    for folder, counts in sorted(groups.items()):
        out.append("%s: %s" % (folder, ", ".join("%d %s" % (n, words[k]) for k, n in sorted(counts.items()))))
    n_conf = sum(1 for a in data["actions"] if a["conflict"])
    out.append("%d choice%s wait for you." % (n_conf, "" if n_conf == 1 else "s") if n_conf else "No choice waits for you.")
    return out


def _cell(s):
    return s.replace("|", "\\|").replace("\n", " ")


def _md_block(a, conflict):
    verb = {"create": "Create", "update": "Update", "merge": "Merge into", "keep": "Keep", "skip": "Skip", "remove": "Remove"}[a["action"]]
    L = ["### %s. %s %s" % (a["id"], verb, a["target"]), "",
         "- Action: %s" % a["action"]]
    if a["host"]:
        L.append("- Assistant: %s" % HOST_LABEL.get(a["host"], a["host"]))
    if a["kind"]:
        L.append("- Group: %s" % a["kind"])
    L.append("- Why: %s" % a["reason"])
    if conflict:
        L.append("- Choices: %s" % ", ".join(a["choices"]))
        if a.get("recommend"):
            L.append("- Recommended: %s" % a["recommend"])
        L.append("- Choice: %s" % a.get("choice", ""))
    L += ["- Difference:", "", fence(a["diff"] or "(none)", "diff"), ""]
    return L


def read_md_choices(text):
    """Return {action id: choice} from the `- Choice:` lines of install-plan.md."""
    out, cur = {}, None
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        m = re.match(r"^### (a\d+)\.", line)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r"^- Choice:[ \t]*`?([A-Za-z]*)`?\s*$", line)
        if m and cur:
            out[cur] = m.group(1).lower()
    return out


RUNNABLE_HEADS = (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"\x7fELF", b"#!")


def is_cache_file(path):
    """Return True for a file Python writes by itself when it runs (__pycache__ folders, .pyc files): the kit neither
    ships nor checks these, or every hook run would look like a change."""
    p = Path(str(path))
    return "__pycache__" in p.parts or p.suffix == ".pyc"


def has_mode_bits():
    """Return True on systems where a file needs its mode bits set to run (macOS and Linux, not Windows)."""
    return os.name != "nt"


def looks_runnable(data):
    """Return True when data starts like a program: a Mach-O or ELF binary, or a script with a #! line."""
    return bool(data) and data.startswith(RUNNABLE_HEADS)


def write_atomic(path, data):
    """Replace path with data in one step. An existing file keeps its mode; a program (looks_runnable) is made
    runnable on systems with mode bits, because the temporary file starts as owner read and write only and the
    private Python's programs must run for the hooks and the kit hub."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        mode = os.stat(str(path)).st_mode & 0o7777
    except OSError:
        mode = None
    if has_mode_bits() and looks_runnable(data):
        mode = (mode or 0o644) | 0o755
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="." + path.name + ".", suffix=".part")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if mode is not None and has_mode_bits():
            os.chmod(tmp, mode)
        os.replace(tmp, str(path))
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def write_plan(builder, data):
    builder.mkdir(parents=True, exist_ok=True)
    write_atomic(builder / PLAN_JSON, (json.dumps(data, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    write_atomic(builder / PLAN_MD, render_md(data).encode("utf-8"))


def load_plan(builder):
    raw = read_text(builder / PLAN_JSON)
    if raw is None:
        raise Refused("There is no plan in %s. Run `install.py plan` (or `migrate <folder>`) first." % fwd(builder))
    try:
        data = json.loads(raw)
    except ValueError:
        raise Refused("%s is not a plan the installer wrote. Run plan again." % fwd(builder / PLAN_JSON))
    md = read_text(builder / PLAN_MD)
    if md is not None:
        for aid, choice in read_md_choices(md).items():
            for a in data["actions"]:
                if a["id"] == aid and a["conflict"]:
                    if choice and choice not in a["choices"]:
                        raise Refused("Action %s in install-plan.md has the choice `%s`; it can be %s." % (aid, choice, ", ".join(a["choices"])))
                    a["choice"] = choice
    return data



def load_manifest(builder):
    raw = read_text(builder / MANIFEST)
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _manifest_bytes(m):
    return (json.dumps(m, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def save_manifest(builder, m):
    """Write the manifest, then drop every kept text no record names any more."""
    write_atomic(Path(builder) / MANIFEST, _manifest_bytes(m))
    _prune_manifest_texts(builder, m)


def _prune_manifest_texts(builder, m):
    used = set()
    for rec in (m.get("files") or {}).values():
        if isinstance(rec, dict):
            used.update(v for k, v in rec.items() if k in ("sha256", "hooks", "kit_sha256", "whole", "base") and isinstance(v, str))
    # An assistant turned off keeps the records of its texts, so turning it on again merges as before.
    for state in (m.get("hosts") or {}).values():
        for info in ((state.get("files") or {}).values() if isinstance(state, dict) else ()):
            rec = info.get("record") if isinstance(info, dict) else None
            if isinstance(rec, dict):
                used.update(v for k, v in rec.items() if k in ("sha256", "hooks", "kit_sha256", "whole", "base") and isinstance(v, str))
    folder = Path(builder) / TEXTS
    try:
        candidates = list(folder.iterdir()) if folder.is_dir() else []
    except OSError:
        return
    for p in candidates:
        if re.fullmatch(r"[0-9a-f]{64}", p.name) and p.name not in used:
            try:
                p.unlink()
            except OSError:
                pass


# Repairs use the approved text stored by fingerprint. A check only reports differences and never
# repairs a file without the owner's choice.

INTEGRITY = "kit-integrity.json"
TEXTS = "kit-texts"
# The groups of kit texts whose changes are reported. The tracker copy, the private Python and the project template
# are the kit's too, but no assistant follows them as instructions, so verify alone checks them.
MANAGED = ("core", "protocol", "skills", "roles", "hooks", "language", "interface")
ROLE_SKILLS = ("role-orchestrator", "role-helper", "role-reviewer")
SOURCES = ("install", "update", "upgrade", "migrate", "hub edit", "assistant edit", "accepted", "restored", "kit restored",
           "yours")
# The approvals that mean the kit wrote its own text; every other source makes the text the owner's.
KIT_SOURCES = ("install", "update", "upgrade", "kit restored")
MODEL_LINE = re.compile(r"^\s*#?\s*model(?:_reasoning_effort)?\s*[:=]")
COMMAND_PATHS = re.compile(r'"([^"]*)" "([^"]*trail\.py)"')
REPAIRS = ("accept", "approved", "kit")


def now_iso():
    return datetime.now().replace(microsecond=0).isoformat()


def store_text(builder, data):
    """Keep data in the texts folder under its fingerprint and return the fingerprint."""
    digest = sha(data)
    path = Path(builder) / TEXTS / digest
    if not path.is_file():
        write_atomic(path, data)
    return digest


def stored_text(builder, digest):
    """Return the kept text with this fingerprint, or None when it is not kept or no longer matches it."""
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        return None
    data = read_bytes(Path(builder) / TEXTS / digest)
    return data if data is not None and sha(data) == digest else None


def hook_events(data, host):
    """Return the object of a settings file that maps hook events to entry lists, or None for another shape."""
    if not isinstance(data, dict):
        return None
    box = data.get(HOOK_BOX[host], {})
    return box if isinstance(box, dict) else None


def drop_top_level_kit_hooks(data):
    """Remove kit hooks at the top level of Antigravity CLI's hooks file.

    The CLI treats those entries as malformed named hooks and ignores the whole file.
    """
    for key in [k for k, v in data.items() if k != HOOK_BOX["antigravity"] and isinstance(v, list)]:
        data[key] = [e for e in data[key] if not is_kit_hook(e)]
        if not data[key]:
            del data[key]


def kit_hook_part(data, host):
    """Return the kit's hook entries of a settings file as canonical JSON bytes: b"" for none, None for broken JSON."""
    text = decode(data) if data is not None else ""
    if text is None:
        return None
    try:
        parsed = json.loads(text) if text.strip() else {}
    except ValueError:
        return None
    events = hook_events(parsed, host)
    if events is None:
        return None
    part = {ev: [e for e in ents if is_kit_hook(e)] for ev, ents in events.items() if isinstance(ents, list)}
    part = {ev: ents for ev, ents in part.items() if ents}
    return (json.dumps(part, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8") if part else b""


def set_kit_hooks(data, host, part):
    """Return settings bytes with the kit's hook entries replaced by those of part; every other key keeps its value.

    Raises:
        Refused: the settings file is not valid JSON, so nothing in it can be kept safely.
    """
    text = decode(data) if data is not None else ""
    try:
        parsed = json.loads(text) if text and text.strip() else {}
    except ValueError:
        parsed = None
    if hook_events(parsed, host) is None:
        raise Refused("The settings file is not valid JSON, so the kit's hooks cannot be put back into it. Fix it first.")
    if host == "antigravity":
        drop_top_level_kit_hooks(parsed)
    events = parsed.setdefault(HOOK_BOX[host], {})
    for ev in list(events):
        if isinstance(events[ev], list):
            events[ev] = [e for e in events[ev] if not is_kit_hook(e)]
    for ev, ents in (json.loads(part.decode("utf-8")) if part else {}).items():
        events[ev] = list(events.get(ev) or []) + ents
    for ev in [e for e, ents in events.items() if ents == []]:
        del events[ev]
    if host == "antigravity" and not events:
        del parsed[HOOK_BOX[host]]
    out = json.dumps(parsed, indent=2, ensure_ascii=False) + "\n"
    return (out.replace("\n", "\r\n") if "\r\n" in text else out).encode("utf-8")


def managed_path(profile, host, path):
    """True when path is one of the places the kit installs a text for host, reached without a link.

    The manifest sits in a folder an assistant may be asked to edit, so a repair never trusts the paths it names:
    only a file at a kit place may be written."""
    try:
        p = Path(path)
        rp = p.resolve()
    except (OSError, RuntimeError):
        return False
    if os.path.normcase(str(rp)) != os.path.normcase(str(p.absolute())):
        return False
    if rp in (profile.entry(host).resolve(), profile.hooks_file(host).resolve()):
        return True
    if host == "grok-desktop" and rp == (profile.plugin_dir(host) / ".cursor-plugin" / "plugin.json").resolve():
        return True
    for d in [profile.entry_dir(host).resolve()] + [x.resolve() for x in profile.legacy_entry_dirs(host)]:
        if rp in (d / ENTRY_SIDE, d / "builder-protocol.md"):
            return True
        if rp.parent in (d / "builder-languages", d / "builder-interface") and rp.suffix == ".md":
            return True
    if rp.parent == profile.agents_dir(host).resolve() and rp.name in ROLE_FILES[host]:
        return True
    try:
        return len(rp.relative_to(profile.skills_dir(host).resolve()).parts) >= 2
    except ValueError:
        return False


def text_form(profile, host, kind, path, data):
    """Return how a kit text is compared: entry, pointer, role, settings or text; None for a file that is no kit text.

    A pointer is the user's own instruction file, where the kit added only the line that reads its entry: only that
    line is the kit's, so only its removal is a change."""
    path = Path(path)
    if kind == "hooks":
        return "settings"
    if kind == "core":
        text = decode(data) or ""
        if path.name == ENTRY_SIDE or VERSION_RE.search(text):
            return "entry"
        return "pointer" if READ_LINE in text else None
    if kind == "roles" and path.parent.resolve() == profile.agents_dir(host).resolve():
        return "role"
    return "text"


def kit_rel(profile, host, kind, path, form):
    """Return the kit's own file a kit text comes from, as a path inside the kit, or None."""
    path = Path(path)
    if form == "entry":
        return KIT_ENTRY[host]
    if form == "settings":
        return "hooks/" + HOOK_TEMPLATE[host]
    if form == "role":
        return "roles/%s/%s" % (ROLE_SOURCE.get(host, host), path.name)
    if kind == "protocol":
        return "PROTOCOL.md"
    if kind == "language":
        return "languages/" + path.name
    if kind == "interface":
        return "languages/interface/" + path.name
    if kind in ("skills", "roles"):
        try:
            return "skills/" + path.resolve().relative_to(profile.skills_dir(host).resolve()).as_posix()
        except ValueError:
            return None
    return None


def approval_record(profile, kit, path, data, host, kind, action, source, when, old=None, settings=None):
    """Return the manifest record approving data (None: the file is approved as absent), keeping its texts.

    Returns None for a file that holds no kit text, such as the user's own instruction file without the kit's line."""
    builder = profile.builder
    form = (old or {}).get("form") if data is None else text_form(profile, host, kind, path, data)
    if form is None:
        return None
    rec = {"host": host, "kind": kind, "action": action, "source": source, "when": when, "form": form}
    if form == "settings":
        rec["settings"] = list(settings if settings is not None else (old or {}).get("settings") or [])
        rec["sha256"] = None if data is None else sha(data)
        if data is not None:
            rec["whole"] = store_text(builder, data)
            part = kit_hook_part(data, host)
            if part:
                rec["hooks"] = store_text(builder, part)
    elif form == "pointer":
        rec["sha256"] = None if data is None else sha(data)
        rec["line"] = data is not None and READ_LINE in (decode(data) or "")
    else:
        rec["sha256"] = None if data is None else store_text(builder, data)
    rel = kit_rel(profile, host, kind, path, form)
    raw = kit.read(rel) if (kit is not None and rel) else None
    if raw is not None:
        rec["kit_sha256"] = store_text(builder, raw)
    elif (old or {}).get("kit_sha256"):
        rec["kit_sha256"] = old["kit_sha256"]
    if (old or {}).get("base"):
        rec["base"] = old["base"]
    if (old or {}).get("yours") and data is not None:
        held = {para_sha12(p) for p in paragraphs(decode(data) or "")}
        rec["yours"] = [k for k in old["yours"] if k in held]
    return rec


def manifest_key(m, path):
    """Return the manifest's name for path, matching letter case loosely where the system does, or None."""
    files = m.get("files") or {}
    try:
        key = fwd(Path(path).resolve())
    except (OSError, RuntimeError):
        key = fwd(path)
    if key in files:
        return key
    low = os.path.normcase(key)
    return next((k for k in files if os.path.normcase(k) == low), None)


def _model_lines(text):
    return [l for l in (text or "").replace("\r\n", "\n").split("\n") if MODEL_LINE.match(l)]


def kit_text_of(profile, kit, key, rec, current, approved):
    """Return the kit's own text for one kit text as bytes, with the owner's install choices kept, or None.

    The entry keeps the preferences block, a role file its model lines and the hooks their paths and --block, because
    those are choices the owner made, not the kit's text."""
    host, form = rec.get("host"), rec.get("form")
    raw = stored_text(profile.builder, rec.get("kit_sha256"))
    if raw is None and kit is not None:
        rel = kit_rel(profile, host, rec.get("kind"), key, form)
        raw = kit.read(rel) if rel else None
    mine = decode(current) if current is not None else decode(approved) if approved is not None else None
    if form == "pointer":
        base = decode(current) or ""
        return (base.rstrip("\n") + "\n\n" + READ_LINE + "\n").encode("utf-8") if READ_LINE not in base else None
    if raw is None:
        return None
    text = decode(raw)
    if text is None:
        return raw
    if form == "entry" and mine:
        m_kit, m_mine = PERSONALIZE_RE.search(text), PERSONALIZE_RE.search(mine)
        if m_kit and m_mine:
            text = text[:m_kit.start(2)] + m_mine.group(2) + text[m_kit.end(2):]
    elif form == "role" and mine:
        keep = _model_lines(mine)
        out = []
        for line in plain_ends(text).split("\n"):
            out.append(keep.pop(0) if MODEL_LINE.match(line) and keep else line)
        text = "\n".join(out)
    elif form == "settings":
        found = None
        block = False
        for src in (current, approved):
            part = kit_hook_part(src, host) if src is not None else None
            if part:
                s = part.decode("utf-8")
                block = block or " --block" in s
                m = COMMAND_PATHS.search(s.replace('\\"', '"'))
                if m and not found:
                    found = (m.group(1), m.group(2))
        try:
            tmpl = json.loads(text)
        except ValueError:
            return None
        python, trail = found or ("{PYTHON}", "{TRAIL}")
        filled = fill_hooks(tmpl, host, python, trail, block)
        return kit_hook_part(json.dumps(filled).encode("utf-8"), host)
    result = text.encode("utf-8")
    return desktop_rule_bytes(result) if form == "entry" and host == "grok-desktop" else result


def text_title(profile, host, kind, key, form, own=False):
    """Return a plain name for a kit text, or for a file of the user's own (own), as the notice shows it."""
    p = Path(key)
    label = HOST_LABEL.get(host, host)
    if own:
        rel = kit_rel(profile, host, kind, key, form) or p.name
        parts = rel.split("/")
        if kind == "skills" and len(parts) > 1:
            return "Your skill %s%s for %s" % (parts[1], "" if parts[2:] == ["SKILL.md"] else ", file %s" % "/".join(parts[2:]), label)
        return "Your file %s for %s" % (p.name, label)
    if form == "entry":
        return "Builder instructions for %s" % label
    if form == "pointer":
        return "The line in your %s instructions that reads the kit's" % label
    if form == "settings":
        return "The kit's hooks in %s's %s" % (label, p.name)
    if form == "role":
        return "%s role file for %s" % ("Reviewer" if "reviewer" in p.name else "Helper", label)
    if kind == "protocol":
        return "Builder protocol for %s" % label
    if kind == "language":
        return "Language pack %s for %s" % (p.stem, label)
    if kind == "interface":
        return "Hub interface texts %s for %s" % (p.stem, label)
    rel = kit_rel(profile, host, kind, key, form) or p.name
    parts = rel.split("/")
    name = parts[1] if len(parts) > 1 else p.name
    extra = "" if parts[2:] == ["SKILL.md"] else ", file %s" % "/".join(parts[2:])
    return "Skill %s%s for %s" % (name, extra, label)


def text_id(profile, host, kind, key, form):
    """Return the id of a kit text in the integrity report: host, group word and name, stable until it is repaired."""
    p = Path(key)
    if form in ("entry", "pointer"):
        return "%s:entry:%s" % (host, p.name)
    if form == "settings":
        return "%s:hooks:%s" % (host, p.name)
    if form == "role":
        return "%s:role:%s" % (host, p.name)
    if kind == "protocol":
        return "%s:protocol:%s" % (host, p.name)
    if kind == "language":
        return "%s:language:%s" % (host, p.stem)
    if kind == "interface":
        return "%s:interface:%s" % (host, p.stem)
    rel = (kit_rel(profile, host, kind, key, form) or p.name).split("/", 1)[-1]
    return "%s:skill:%s" % (host, rel[:-len("/SKILL.md")] if rel.endswith("/SKILL.md") and rel.count("/") == 1 else rel)


def report_kind(kind, key):
    """Return the hub's group of a kit text: the role skills sit with the role files."""
    if kind == "skills" and Path(key).parent.name in ROLE_SKILLS:
        return "roles"
    return kind


def check_text(profile, kit, key, rec):
    """Compare one kit text with its approved version. Returns None when it matches, else the change it found.

    A file that matches but whose approved text was never kept (a manifest from before kept texts) has it kept now,
    so a later change can be put back."""
    builder, host, form = profile.builder, rec.get("host"), rec.get("form")
    data = read_bytes(key)
    approved = None
    if form == "settings":
        if not rec.get("hooks"):
            return None
        approved = stored_text(builder, rec["hooks"])
        if data is None:
            change, current = "missing", None
        else:
            current = kit_hook_part(data, host)
            if current is None:
                change = "broken"
            elif sha(current) == rec["hooks"]:
                return None
            else:
                was = json.loads(approved.decode("utf-8")) if approved else {}
                now = json.loads(current.decode("utf-8")) if current else {}
                change = "hook removed" if any(len(now.get(ev, [])) < len(ents) for ev, ents in was.items()) else "edited"
            if current is None:
                current = data
    elif form == "pointer":
        if not rec.get("line"):
            return None
        if data is None:
            change, current = "missing", None
        elif READ_LINE in (decode(data) or ""):
            return None
        else:
            change, current = "edited", data
        approved = kit_text_of(profile, kit, key, rec, data, None) if data is not None else None
    else:
        if rec.get("sha256") is None:
            if data is None:
                return None
            change, current = "added", data
        elif data is None:
            change, current = "missing", None
            approved = stored_text(builder, rec["sha256"])
        elif sha(data) == rec["sha256"]:
            if stored_text(builder, rec["sha256"]) is None:
                store_text(builder, data)
            return None
        else:
            approved = stored_text(builder, rec["sha256"])
            text = decode(data)
            if text is None:
                change = "broken"
            elif approved is not None and decode(approved) is not None and norm(text) == norm(decode(approved)):
                # Only the line ends differ, as when an editor or Git converts them: the words are the approved ones.
                return None
            else:
                change = "edited"
            current = data
    kit_t = kit_text_of(profile, kit, key, rec, data, approved)
    return {"change": change, "approved": approved, "current": current, "kit": kit_t}


def _as_text(data):
    if data is None:
        return None
    t = decode(data)
    return plain_ends(t) if t is not None else "(not text: %d bytes)" % len(data)


def run_check(profile, kit=None, write=True):
    """Compare every kit text and every text of the user's own that the manifest records with its approved version.

    Returns the report as it is written to ~/.builder/kit-integrity.json, with "total" (texts checked), a "key"
    (the manifest's path) and "yours" (a file of the user's own) on each item, and "yours": the user's own files
    and the kit texts holding paragraphs of theirs. None when there is no manifest yet. write=False leaves the file."""
    m = load_manifest(profile.builder)
    if not m.get("files"):
        return None
    prev = {}
    old = read_text(profile.builder / INTEGRITY)
    try:
        for it in (json.loads(old).get("items") or []) if old else []:
            if isinstance(it, dict) and it.get("id"):
                prev[it["id"]] = it
    except (ValueError, AttributeError):
        prev = {}
    items, total, yours = [], 0, []
    stamp = now_iso()
    for key, rec in sorted(m["files"].items()):
        if not isinstance(rec, dict) or rec.get("kind") not in MANAGED or rec.get("host") not in HOSTS:
            continue
        host = rec["host"]
        if not rec.get("form"):
            rec = dict(rec, form=text_form(profile, host, rec["kind"], key, read_bytes(key) or b"") or "text")
        if not managed_path(profile, host, key):
            continue
        total += 1
        own = is_own_file(rec)
        iid = text_id(profile, host, rec["kind"], key, rec["form"])
        if own or rec.get("yours"):
            yours.append({"id": iid, "host": host, "file": str(Path(key)), "key": key,
                          "title": text_title(profile, host, rec["kind"], key, rec["form"], own),
                          "paragraphs": None if own else len(rec["yours"])})
        found = check_text(profile, kit, key, rec)
        if found is None:
            continue
        if own:
            # The kit has no text of the user's own file, so restoring "the kit's text" has nothing to put back.
            found["kit"] = None
        cur_sha = sha(found["current"]) if found["current"] is not None else ""
        seen = prev.get(iid) or {}
        items.append({"id": iid, "host": host, "kind": report_kind(rec["kind"], key),
                      "title": text_title(profile, host, rec["kind"], key, rec["form"], own), "file": str(Path(key)),
                      "key": key, "change": found["change"], "yours": own,
                      "when": seen.get("when") if seen.get("current_sha") == cur_sha and seen.get("when") else stamp,
                      "current_sha": cur_sha, "approved": _as_text(found["approved"]), "current": _as_text(found["current"]),
                      "kit": _as_text(found["kit"])})
    report = {"checked": stamp, "total": total, "items": items, "yours": yours}
    if write:
        write_atomic(profile.builder / INTEGRITY, (json.dumps(report, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    return report


def short_path(profile, path):
    p = fwd(path)
    home = fwd(profile.home)
    return "~" + p[len(home):] if p.lower().startswith(home.lower() + "/") else p


def report_line(profile, report):
    """Return the one line a session starts with when kit texts changed outside the hub and the kit's routines."""
    if not report or not report["items"]:
        return ""
    names = ", ".join("%s (%s)" % (short_path(profile, it["file"]), it["change"]) for it in report["items"][:6])
    more = len(report["items"]) - 6
    return ("Builder Kit integrity: %d kit text%s changed outside the hub and the kit's routines: %s%s. Nothing was "
            "repaired. Review %s in the kit hub, or choose here: accept the change, restore the last approved version, "
            "or restore the kit's text." % (len(report["items"]), "" if len(report["items"]) == 1 else "s", names,
                                            " and %d more" % more if more > 0 else "", "it" if len(report["items"]) == 1 else "them"))


CLEAN_LINE = "Builder Kit integrity: every kit text matches what the owner approved; nothing to report."


def session_line(profile, kit=None, clean=False):
    """Run the check and return the line for the start of a session: empty when nothing is recorded yet or, unless
    clean is set, when everything matches (then CLEAN_LINE); one plain line when the check itself cannot run.

    It never raises, so it never stops a session."""
    try:
        report = run_check(profile, kit)
        if clean and report is not None and not report["items"]:
            return CLEAN_LINE
        return report_line(profile, report)
    except Exception as exc:  # noqa: BLE001
        return "Builder Kit integrity check skipped: %s." % (str(exc) or exc.__class__.__name__)


def approve_file(profile, kit, path, source, data=None):
    """Record the text of a kit file as approved and return its manifest name.

    data, when given, is the approved text instead of the file's own, so a change the file holds stays reported.
    Raises Refused for a file the manifest does not record as a kit text."""
    if source not in SOURCES:
        raise Refused("An approval comes from one of: %s." % ", ".join(SOURCES))
    m = load_manifest(profile.builder)
    key = manifest_key(m, path)
    rec = (m.get("files") or {}).get(key) if key else None
    if not isinstance(rec, dict) or rec.get("kind") not in MANAGED or not managed_path(profile, rec.get("host"), key):
        raise Refused("%s is not a kit text the manifest records, so there is nothing to approve." % fwd(path))
    body = read_bytes(key) if data is None else data
    new = approval_record(profile, kit, key, body, rec["host"], rec["kind"], "approve", source, now_iso(), old=rec)
    if new is None:
        raise Refused("%s holds no kit text any more, so there is nothing to approve." % fwd(path))
    m["files"][key] = new
    save_manifest(profile.builder, m)
    return key


def approve_write(profile, kit, path, before, after, change=None, source="hub edit"):
    """Record a change the hub or a kit routine made to a kit file, so the check does not report it.

    When the file already held a change nobody approved, the same change is made to the approved text instead, so the
    earlier change stays in the notice. change(old text) -> new text is that change; without it, or when it fails on
    the approved text, the file as written is approved. A file the manifest does not record is left alone."""
    m = load_manifest(profile.builder)
    key = manifest_key(m, path)
    rec = (m.get("files") or {}).get(key) if key else None
    if not isinstance(rec, dict) or rec.get("kind") not in MANAGED:
        return None
    form = rec.get("form") or text_form(profile, rec.get("host"), rec["kind"], key, after or b"")
    if form in ("settings", "pointer"):
        if form == "settings" and rec.get("hooks"):
            b_part, a_part = kit_hook_part(before, rec["host"]), kit_hook_part(after, rec["host"])
            if sha(b_part or b"") != rec["hooks"] and a_part == b_part:
                # The write left the kit's hooks alone, so a hooks change nobody approved stays reported.
                return _keep_hooks(profile, m, key, rec, after, source)
        return approve_file(profile, kit, key, source, data=after)
    if before is not None and rec.get("sha256") and sha(before) != rec["sha256"] and change is not None:
        approved = stored_text(profile.builder, rec["sha256"])
        if approved is not None and decode(approved) is not None:
            try:
                new = change(decode(approved))
            except Exception:  # noqa: BLE001
                new = None
            if isinstance(new, str):
                return approve_file(profile, kit, key, source, data=new.encode("utf-8"))
    return approve_file(profile, kit, key, source, data=after)


def _keep_hooks(profile, m, key, rec, after, source):
    """Approve a settings file's other contents while its kit hooks keep their earlier approval."""
    rec = dict(rec, sha256=sha(after) if after is not None else None, source=source, when=now_iso())
    if after is not None:
        rec["whole"] = store_text(profile.builder, after)
    m["files"][key] = rec
    save_manifest(profile.builder, m)
    return key


def is_own_file(rec):
    """True for the record of a whole file the user wrote, such as a skill of their own; a kit text that holds
    paragraphs of theirs carries the list "yours" instead."""
    return isinstance(rec, dict) and rec.get("source") == "yours" and "yours" not in rec


def _own_place(profile, key, installed=()):
    """Return (host, kind) for a file of the user's own at a place where the kit installs texts, or None.

    Codex and Grok Build share one skills folder, so an assistant in installed (those the manifest records) is tried
    first, and a file there goes to the one that is installed."""
    for host in sorted(HOSTS, key=lambda h: h not in installed):
        if not managed_path(profile, host, key):
            continue
        p = Path(key).resolve()
        if p.parent == (profile.entry_dir(host) / "builder-languages").resolve():
            return host, "language"
        if p.parent == (profile.entry_dir(host) / "builder-interface").resolve():
            return host, "interface"
        try:
            p.relative_to(profile.skills_dir(host).resolve())
            return host, "skills"
        except ValueError:
            continue
    return None


def record_yours(profile, path, paragraph=None, removed=False, kit=None):
    """Record a text the user wrote through the kit hub as theirs, run the check and return its manifest name.

    The kit hub's service calls this right after it saves the user's own text, so a later change made anywhere else
    is reported like any other, and an update leaves the text alone. With path alone, path is a whole file of the
    user's own at a place the kit installs texts, such as ~/.claude/skills/<name>/SKILL.md. With paragraph, path is
    a global file or the protocol the kit installed, and paragraph is the user's paragraph as saved in it: only that
    paragraph is approved, so another change the file holds stays reported. removed=True, called after the hub
    deleted the file or the paragraph, forgets it. Returns None while nothing is tracked (no manifest yet).

    Raises:
        Refused: path is a kit text and no paragraph was given; path is no place the kit installs texts; or the
            paragraph is not in the file.
    """
    m = load_manifest(profile.builder)
    if not m.get("files"):
        return None
    key = manifest_key(m, path) or fwd(Path(path).resolve())
    rec = m["files"].get(key)
    when = now_iso()
    if paragraph is None:
        if isinstance(rec, dict) and not is_own_file(rec):
            raise Refused("%s is a kit text, so a change to it is recorded as an edit of the kit's text, not as a text of "
                          "your own." % short_path(profile, key))
        if removed:
            m["files"].pop(key, None)
        else:
            installed = {r.get("host") for r in m["files"].values() if isinstance(r, dict) and not is_own_file(r)}
            place = (rec["host"], rec["kind"]) if rec else _own_place(profile, key, installed)
            data = read_bytes(key)
            if place is None or data is None:
                raise Refused("%s is not a file at a place where the kit installs texts, so it is not tracked." % short_path(profile, key))
            m["files"][key] = {"host": place[0], "kind": place[1], "form": "text", "action": "yours", "source": "yours",
                               "when": when, "sha256": store_text(profile.builder, data)}
        save_manifest(profile.builder, m)
        run_check(profile, kit)
        return key
    if not isinstance(rec, dict) or rec.get("kind") not in ("core", "protocol") or rec.get("form") not in ("entry", "text"):
        raise Refused("A paragraph of your own is recorded only in a global file or the protocol that the kit installed.")
    current = decode(read_bytes(key)) or ""
    approved = decode(stored_text(profile.builder, rec.get("sha256")))
    approved = current if approved is None else approved
    k = para_sha12(paragraph)
    cur_p, app_p = paragraphs(current), paragraphs(approved)
    if not removed and k not in {para_sha12(p) for p in cur_p}:
        raise Refused("That paragraph is not in %s. Save it first, then record it." % short_path(profile, key))
    rest = lambda ps: [para_sha12(p) for p in ps if para_sha12(p) != k]
    if rest(cur_p) == rest(app_p):
        # The file differs from its approved text only by this paragraph, so the file as it is becomes the approval.
        new = current
    elif removed:
        new = join_paragraphs([p for p in app_p if para_sha12(p) != k], approved)
    else:
        held = {para_sha12(p) for p in app_p}
        new = join_paragraphs(app_p if k in held else insert_own(cur_p, app_p, {k}), approved)
    out = approval_record(profile, kit, key, new.encode("utf-8"), rec["host"], rec["kind"], "yours", "yours", when, old=rec)
    mine = set(out.get("yours", []))
    out["yours"] = sorted(mine - {k} if removed else mine | {k})
    m["files"][key] = out
    save_manifest(profile.builder, m)
    run_check(profile, kit)
    return key


def backup_file(profile, path, label):
    """Copy path into a new folder under ~/.builder/backups and return the copy, or None for a missing file."""
    path = Path(path)
    if not path.is_file():
        return None
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    folder = profile.builder / "backups" / ("%s-%s" % (stamp, label))
    n = 2
    while folder.exists():
        folder = profile.builder / "backups" / ("%s-%s-%d" % (stamp, label, n))
        n += 1
    dst = folder / _backup_rel(path, profile)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(str(path), str(dst))
    write_atomic(folder / "backups.txt", ("%s <- %s\n" % (fwd(dst), fwd(path))).encode("utf-8"))
    return dst


def repair_plan(profile, kit, item, action):
    """Return (path, new bytes or None to remove) for one of the owner's repair choices, or raise Refused.

    accept writes nothing, so it returns (path, the file's own bytes)."""
    m = load_manifest(profile.builder)
    key = item["key"]
    rec = m["files"][key]
    host, form = rec["host"], rec.get("form") or "text"
    current = read_bytes(key)
    if action == "accept":
        return key, current
    if form == "settings":
        if action == "approved":
            part = stored_text(profile.builder, rec.get("hooks"))
            if part is None:
                raise Refused("The approved hooks were not kept, so they cannot be put back. Accept the change or restore the kit's text.")
        else:
            part = kit_text_of(profile, kit, key, rec, current, stored_text(profile.builder, rec.get("hooks")))
            if part is None:
                raise Refused("The kit's own hooks are not available here. Update the kit, then try again.")
        if current is not None and kit_hook_part(current, host) is None:
            whole = stored_text(profile.builder, rec.get("whole"))
            if action == "approved" and whole is not None:
                return key, whole
            raise Refused("%s is not valid JSON, so the kit's hooks cannot be put back into it. Fix it first." % short_path(profile, key))
        return key, set_kit_hooks(current, host, part)
    if form == "pointer":
        new = kit_text_of(profile, kit, key, rec, current, None)
        if current is None or new is None:
            raise Refused("%s is gone; it is your own file, so the kit does not write it again." % short_path(profile, key))
        return key, new
    if action == "approved":
        if rec.get("sha256") is None:
            return key, None
        data = stored_text(profile.builder, rec["sha256"])
        if data is None:
            raise Refused("The approved version of %s was not kept, so it cannot be put back. Accept the change or "
                          "restore the kit's text." % short_path(profile, key))
        return key, data
    data = kit_text_of(profile, kit, key, rec, current, stored_text(profile.builder, rec.get("sha256")))
    if data is None:
        raise Refused("The kit's own text of %s is not available here. Update the kit, then try again." % short_path(profile, key))
    return key, data


def find_item(profile, kit, name):
    """Return the waiting change named by its id or its file, after a fresh check, or raise Refused."""
    report = run_check(profile, kit)
    if report is None:
        raise Refused("There is no record of approved texts yet (%s). Install with the kit's installer first." % short_path(profile, profile.builder / MANIFEST))
    for it in report["items"]:
        if name == it["id"] or (os.path.normcase(fwd(name)) == os.path.normcase(fwd(it["file"]))):
            return it
    try:
        key = fwd(Path(name).expanduser().resolve())
    except (OSError, RuntimeError):
        key = name
    for it in report["items"]:
        if os.path.normcase(key) == os.path.normcase(it["key"]):
            return it
    raise Refused("No change waits for a choice under the name %s. Run `install.py check` to see the list." % name)


def repair(profile, kit, name, action, write=None):
    """Carry out one of the owner's choices on a reported change and return the line that says what happened.

    accept approves the text as it is; approved and kit back the file up, then write the chosen text. write(path,
    bytes) is the writer to use (the hub passes its own); without it the file is written through a temporary file."""
    if action not in REPAIRS:
        raise Refused("A repair is one of: accept, approved, kit.")
    item = find_item(profile, kit, name)
    key, new = repair_plan(profile, kit, item, action)
    where = short_path(profile, key)
    if action == "accept":
        approve_file(profile, kit, key, "accepted")
        run_check(profile, kit)
        return "Accepted: %s is the approved version now." % where
    copy = backup_file(profile, key, "repair")
    if new is None:
        Path(key).unlink()
    elif write is not None:
        write(key, new)
    else:
        write_atomic(key, new)
    approve_file(profile, kit, key, "restored" if action == "approved" else "kit restored")
    run_check(profile, kit)
    what = "the last approved version" if action == "approved" else "the kit's text"
    return "Restored %s of %s.%s" % (what, where, " The text before is in %s." % short_path(profile, copy) if copy else "")



INSTALLERS_NAME = "installers.json"
LOCATIONS = "Assistant locations"
# A program file may carry one of these endings on Windows; elsewhere it has none.
PROGRAM_SUFFIXES = ("", ".exe", ".cmd", ".bat", ".ps1")
# Used when installers.json is missing: the command names alone, which every maker's page gives.
HOST_COMMAND = {"claude": "claude", "codex": "codex", "antigravity": "agy", "grok": "grok", "grok-desktop": "Cursor"}
_INSTALLER_FACTS = {}


def installers():
    """Return the makers' install facts from installers.json (beside the kit's tracker), or {} when it is missing.

    The file says, per assistant, its command, settings folder, the folders its own installer uses, its version command
    and its download page and commands, as the maker's pages state them on the day in "checked"."""
    here = Path(__file__).resolve().parent
    for cand in (here / "tracker" / INSTALLERS_NAME, here / INSTALLERS_NAME):
        try:
            stamp = cand.stat().st_mtime_ns
        except OSError:
            continue
        got = _INSTALLER_FACTS.get(cand)
        if got and got[0] == stamp:
            return got[1]
        try:
            data = json.loads(cand.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        data = data if isinstance(data, dict) else {}
        _INSTALLER_FACTS[cand] = (stamp, data)
        return data
    return {}


def system_name():
    """Return this computer's system as installers.json names it: windows, macos or linux."""
    if sys.platform.startswith("win"):
        return "windows"
    return "macos" if sys.platform == "darwin" else "linux"


def host_facts(host):
    """Return the install facts of one assistant with every key present; Refused for an assistant the kit does not know."""
    if host not in HOSTS:
        raise Refused("%s is not an assistant the kit knows. It knows %s." % (host, ", ".join(HOST_LABEL[h] for h in HOSTS)))
    facts = dict((installers().get("hosts") or {}).get(host) or {})
    facts.setdefault("command", HOST_COMMAND[host])
    facts.setdefault("markers", [])
    facts.setdefault("folders", {})
    facts.setdefault("version", None)
    facts.setdefault("download", {})
    return facts


def _home_path(profile, text):
    p = str(text)
    return profile.home / p[2:] if p.startswith("~/") else Path(p)


def _find_program(name, folders, system):
    """Return the first file called name (with a program ending on Windows) in folders, or None. Nothing is run."""
    suffixes = PROGRAM_SUFFIXES if system == "windows" else ("",)
    for folder in folders:
        for suffix in suffixes:
            cand = Path(folder) / (name + suffix)
            try:
                if cand.is_file():
                    return cand.resolve()
            except OSError:
                continue
    return None


def _looks_like(host, folder, facts):
    """True when folder holds one of the files the assistant keeps in its settings folder, or the kit's entry for it."""
    try:
        if not folder.is_dir():
            return False
        if any((folder / m).exists() for m in facts["markers"]):
            return True
    except OSError:
        return False
    return bool(VERSION_RE.search(read_text(folder / ENTRY_NAME[host]) or ""))


def default_dir(profile, host):
    """Return the assistant's settings folder when nothing moves it: ~/.claude, ~/.codex, ~/.gemini, ~/.grok or ~/.cursor."""
    if host == "grok-desktop":
        return (profile.home / ".cursor").resolve()
    return (profile.home / (".gemini" if host == "antigravity" else "." + host)).resolve()


_RULE_HEAD = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.S)


def strip_rule_head(text):
    """Return text without one leading rule front matter block and the desktop note after it, so what remains
    compares with the kit text the other assistants share."""
    if not text:
        return text or ""
    found = _RULE_HEAD.match(text)
    if not found:
        return text
    body = text[found.end():]
    for note in (DESKTOP_RULE_NOTE, DESKTOP_RULE_NOTE.replace("\n", "\r\n")):
        if body.startswith(note):
            return body[len(note):]
    return body


def desktop_rule_bytes(data):
    """Return the desktop rule file: the shared kit text with the front matter the app requires and the note on
    where its other texts sit, once."""
    if not data or data.startswith(b"---"):
        return data
    body = strip_rule_head(data.decode("utf-8"))
    return (DESKTOP_RULE_HEAD + DESKTOP_RULE_NOTE + body).encode("utf-8")


def _plist_bundle(path):
    """Return an app bundle's identifier, or "" when the file is missing or not a property list."""
    try:
        raw = Path(path).read_bytes()
    except OSError:
        return ""
    try:
        data = plistlib.loads(raw)
    except Exception:
        return ""
    ident = data.get("CFBundleIdentifier") if isinstance(data, dict) else ""
    return ident if isinstance(ident, str) else ""


def _desktop_support(profile, system, machine):
    """The app's Application Support folder. It supports a find; by itself it does not mean the app is installed."""
    root = Path(machine) if machine else None
    if system == "macos":
        return (root / "Library" / "Application Support" / "Cursor") if root else (
            profile.home / "Library" / "Application Support" / "Cursor")
    if system == "windows":
        if root:
            return root / "AppData" / "Roaming" / "Cursor"
        appdata = os.environ.get("APPDATA", "")
        return Path(appdata) / "Cursor" if appdata else None
    return (root / ".config" / "Cursor") if root else (profile.home / ".config" / "Cursor")


def _desktop_apps(system, machine):
    """Return the app binary or bundle when its identifier or vendor folder says the desktop app is installed.

    grok-build is the small launcher inside the app. It is never one of these paths, and it is never the terminal tool."""
    root = Path(machine) if machine else None
    found = []
    if system == "macos":
        apps = (root / "Applications") if root else Path("/Applications")
        for name in DESKTOP_APP_NAMES:
            bundle = apps / name
            if _plist_bundle(bundle / "Contents" / "Info.plist") == GROK_APP_BUNDLE:
                found.append(bundle)
    elif system == "windows":
        folders = []
        if root:
            folders = [root / "LocalAppData" / "Programs" / "cursor", root / "ProgramFiles" / "cursor"]
        else:
            local, programs = os.environ.get("LOCALAPPDATA", ""), os.environ.get("ProgramFiles", "")
            if local:
                folders.append(Path(local) / "Programs" / "cursor")
            if programs:
                folders.append(Path(programs) / "cursor")
        for folder in folders:
            exe = folder / "Cursor.exe"
            try:
                if exe.is_file():
                    found.append(exe)
            except OSError:
                continue
    return found


def _detect_desktop(profile, system, machine):
    """Whether the Grok Build desktop app is installed. The terminal tool's command is not evidence, nor is grok-build."""
    facts = host_facts("grok-desktop")
    system = system or system_name()
    loc = host_locations(profile).get("grok-desktop", {})
    settings = located_profile(profile).dirs["grok-desktop"]
    command, found_by = None, None
    recorded = loc.get("command")
    if recorded and recorded.is_file() and recorded.name.lower() in ("cursor.exe", "cursor"):
        command, found_by = recorded.resolve(), "location"
    elif recorded and recorded.is_dir() and _plist_bundle(recorded / "Contents" / "Info.plist") == GROK_APP_BUNDLE:
        command, found_by = recorded.resolve(), "location"
    elif loc.get("settings") and _looks_like("grok-desktop", loc["settings"], facts):
        found_by = "location"
    if found_by is None:
        apps = _desktop_apps(system, machine)
        if apps:
            command, found_by = apps[0].resolve(), "folder"
    if found_by is None and _looks_like("grok-desktop", settings, facts):
        found_by = "settings"
    support = _desktop_support(profile, system, machine)
    try:
        support_found = bool(support and support.is_dir())
    except OSError:
        support_found = False
    down = facts["download"]
    return {"host": "grok-desktop", "installed": found_by is not None, "command": fwd(command) if command else None,
            "version_command": list(facts["version"]) if facts["version"] else None, "settings_dir": fwd(settings),
            "found_by": found_by, "support_dir": fwd(support) if support_found else None,
            "download": {"page": down.get("page"), "command": down.get(system), "system": system,
                         "checked": facts.get("checked") or installers().get("checked", "")}}


def _plist_value(path, key):
    """Return one string from a property list, or "" when the file is missing or the key is not a string."""
    try:
        data = plistlib.loads(Path(path).read_bytes())
    except Exception:
        return ""
    val = data.get(key) if isinstance(data, dict) else ""
    return val if isinstance(val, str) else ""


def _antigravity_bundle(path):
    """True when path is Antigravity.app and its Info.plist names the app.

    The getting started page says to launch the app from the applications menu and does not
    publish a bundle identifier, so the name in the property list is the check."""
    try:
        path = Path(path)
        if not path.is_dir() or path.name != "Antigravity.app":
            return False
    except OSError:
        return False
    plist = path / "Contents" / "Info.plist"
    return any(_plist_value(plist, key) == "Antigravity" for key in ("CFBundleName", "CFBundleExecutable", "CFBundleDisplayName"))


def _antigravity_app(system, machine):
    """Return the macOS app bundle when it names Antigravity, else None.

    machine, when set, stands in for the disk root so a test does not see this computer.
    Windows and Linux have no documented install folder."""
    if system != "macos":
        return None
    root = Path(machine) if machine else None
    bundle = ((root / "Applications") if root else Path("/Applications")) / "Antigravity.app"
    return bundle if _antigravity_bundle(bundle) else None


def _find_agy(profile, facts, system, search_path):
    """Return the agy program in search_path or in the folders the vendor's installer uses, or None."""
    path = os.environ.get("PATH", "") if search_path is None else search_path
    found = _find_program(facts["command"], [d for d in path.split(os.pathsep) if d.strip()], system)
    if found:
        return found
    folders = [_home_path(profile, f) for f in (facts["folders"].get(system) or [])]
    return _find_program(facts["command"], folders, system)


def _antigravity_flags(profile, facts, settings, system, machine, command, search_path):
    """Return whether the app, the agy command, or both are present.

    ~/.gemini/config and GEMINI.md are the app when agy is absent, because the app reads
    them and the command is optional. Next to agy they are the shared settings, not a second
    app. ~/.gemini/antigravity is the app's own data. A lone ~/.gemini/antigravity-cli is the
    CLI's folder."""
    bundle = _antigravity_app(system, machine)
    command_is_bundle = False
    if command is not None:
        try:
            command_is_bundle = _antigravity_bundle(Path(command))
        except OSError:
            command_is_bundle = False
        if command_is_bundle:
            bundle = Path(command)
    agy = None if command_is_bundle or command is None else command
    if agy is None:
        agy = _find_agy(profile, facts, system, search_path)
    try:
        has_app_data = (settings / "antigravity").is_dir()
        has_config = (settings / "config").exists()
        has_md = (settings / "GEMINI.md").is_file()
        has_cli_dir = (settings / "antigravity-cli").exists()
    except OSError:
        has_app_data = has_config = has_md = has_cli_dir = False
    cli = agy is not None or (has_cli_dir and bundle is None and not has_app_data and not has_config and not has_md)
    app = bundle is not None or has_app_data or ((has_config or has_md) and agy is None)
    surfaces = []
    if app:
        surfaces.append("app")
    if cli:
        surfaces.append("cli")
    return {"app": app, "cli": cli, "surfaces": surfaces}


def _recorded_kind(host, path):
    """Return "command" or "settings" for a path the owner recorded.

    A directory is the settings folder. An app bundle is a directory too, and it is the program."""
    if host == "grok-desktop" and path.is_dir() and _plist_bundle(path / "Contents" / "Info.plist") == GROK_APP_BUNDLE:
        return "command"
    if host == "antigravity" and _antigravity_bundle(path):
        return "command"
    return "settings" if path.is_dir() else "command"


def host_locations(profile):
    """Return {host: {"command": Path, "settings": Path}} from the `Assistant locations` answer in ~/.builder.

    A recorded folder is a settings folder, except the desktop app bundle, which is the program. Any other recorded
    path is the program. An answer that cannot be read counts as none, so a broken line never stops detection."""
    raw = parse_answers(read_text(profile.builder / ANSWERS_MD) or "").get(LOCATIONS, "")
    try:
        pairs = parse_locations(raw)
    except Refused:
        return {}
    out = {}
    for host, text in pairs:
        p = Path(text).expanduser()
        out.setdefault(host, {})[_recorded_kind(host, p)] = p
    return out


def located_profile(profile):
    """Return the profile with each recorded settings folder in place of an assistant's default folder.

    A folder given on the command line or by an environment variable differs from the default, so it is kept."""
    rec = profile.record()
    for host, loc in host_locations(profile).items():
        if loc.get("settings") and profile.dirs[host] == default_dir(profile, host):
            rec[host] = fwd(loc["settings"].resolve())
    return Profile.from_record(rec)


def detect_host(profile, host, search_path=None, system=None, machine=None):
    """Find whether an assistant is installed on this computer, without running it.

    Looks, in this order, at the location the owner recorded, the command on search_path (default: PATH), the folders
    the maker's installer uses on system (default: this computer's), and the assistant's settings folder. Returns
    {"host", "installed", "command": the program's path or None, "version_command": the maker's version command as a
    list, or None where the maker documents none, "settings_dir", "found_by": "location", "path", "folder", "settings",
    "app" or None, "download": {"page", "command", "system", "checked"}}. Antigravity also returns "app", "cli" and
    "surfaces" ("app", "cli" or both). Raises Refused for an assistant the kit does not know."""
    if host == "grok-desktop":
        return _detect_desktop(profile, system, machine)
    facts = host_facts(host)
    system = system or system_name()
    loc = host_locations(profile).get(host, {})
    settings = located_profile(profile).dirs[host]
    command, found_by = None, None
    if loc.get("command") and loc["command"].is_file():
        command, found_by = loc["command"].resolve(), "location"
    elif host == "antigravity" and loc.get("command") and _antigravity_bundle(loc["command"]):
        command, found_by = loc["command"].resolve(), "location"
    elif loc.get("settings") and _looks_like(host, loc["settings"], facts):
        found_by = "location"
    if command is None:
        path = os.environ.get("PATH", "") if search_path is None else search_path
        command = _find_program(facts["command"], [d for d in path.split(os.pathsep) if d.strip()], system)
        found_by = found_by or ("path" if command else None)
    if command is None:
        folders = [_home_path(profile, f) for f in (facts["folders"].get(system) or [])]
        command = _find_program(facts["command"], folders, system)
        found_by = found_by or ("folder" if command else None)
    if command is None and host == "antigravity":
        bundle = _antigravity_app(system, machine)
        if bundle is not None:
            command, found_by = bundle.resolve(), found_by or "app"
        else:
            try:
                app_data = (settings / "antigravity").is_dir()
            except OSError:
                app_data = False
            if app_data:
                found_by = found_by or "app"
    if found_by is None and _looks_like(host, settings, facts):
        found_by = "settings"
    down = facts["download"]
    result = {"host": host, "installed": found_by is not None, "command": fwd(command) if command else None,
              "version_command": list(facts["version"]) if facts["version"] else None, "settings_dir": fwd(settings),
              "found_by": found_by,
              "download": {"page": down.get("page"), "command": down.get(system), "system": system,
                           "checked": facts.get("checked") or installers().get("checked", "")}}
    if host == "antigravity":
        result.update(_antigravity_flags(profile, facts, settings, system, machine, command, search_path))
    return result


def _norm_text(text):
    return "\n".join(line.rstrip() for line in (text or "").replace("\r\n", "\n").split("\n")).strip()


def _role_opening(text):
    """Return the kit role's opening line, or "" when the file is not one."""
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        s = line.strip()
        if s.startswith("You are a helper:") or s.startswith("You are a reviewer:"):
            return s
    return ""


def _under(root, path):
    """Return path relative to root, or "" when it is outside root. A link that leaves root is outside."""
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except (OSError, ValueError):
        return ""


def import_duplicates(profile, kit_root):
    """Return kit texts an Antigravity migration copied into a plugin, or None.

    The app can copy Claude Code's and Codex's global instructions, skills and agents into
    ~/.gemini/config/plugins/<name>/. The vendor lets the owner leave items out before that
    write, and documents no file that keeps the kit's own copies out. A rules file counts when
    it carries the kit version line. A skill counts when its folder name is a kit skill and the
    body matches that skill. An agent counts when its name is a kit role file and its opening
    line matches. Any other plugin file is ignored. Nothing here is deleted or rewritten."""
    root = Path(kit_root) if kit_root else None
    plugins = profile.dirs["antigravity"] / "config" / "plugins"
    try:
        if root is None or not root.is_dir() or not plugins.is_dir():
            return None
    except OSError:
        return None
    skills = {}
    try:
        skill_dir = root / "skills"
        if skill_dir.is_dir():
            for folder in skill_dir.iterdir():
                body = read_text(folder / "SKILL.md")
                if body:
                    skills[folder.name] = _norm_text(body)
    except OSError:
        pass
    openings = set()
    try:
        role_root = root / "roles"
        if role_root.is_dir():
            for path in role_root.rglob("*"):
                if not path.is_file() or path.suffix.lower() not in (".md", ".toml"):
                    continue
                if path.stem not in ("builder-helper", "builder-reviewer", "builder_helper", "builder_reviewer"):
                    continue
                opening = _role_opening(read_text(path) or "")
                if opening:
                    openings.add(opening)
    except OSError:
        pass
    found = {}
    try:
        plugin_dirs = sorted((p for p in plugins.iterdir() if p.is_dir() and _under(plugins, p)), key=lambda p: p.name)
    except OSError:
        return None
    for plugin in plugin_dirs:
        hits = []
        try:
            paths = [p for p in plugin.rglob("*") if p.is_file()]
        except OSError:
            continue
        for path in paths:
            rel = _under(plugin, path)
            if not rel:
                continue
            try:
                if path.stat().st_size > (1 << 20):
                    continue
            except OSError:
                continue
            text = read_text(path)
            if not text:
                continue
            parts = rel.split("/")
            if parts[0] == "rules" and VERSION_RE.search(text):
                hits.append(rel)
            elif (len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md" and parts[1] in skills
                    and _norm_text(text) == skills[parts[1]]):
                hits.append(rel)
            elif parts[0] == "agents" and path.name in ("builder-helper.md", "builder-reviewer.md"):
                opening = _role_opening(text)
                if opening and opening in openings:
                    hits.append(rel)
        if hits:
            found[plugin.name] = sorted(set(hits))
    if not found:
        return None
    names = sorted(found)
    if len(names) == 1:
        plugin_name, files = names[0], found[names[0]]
    else:
        plugin_name = ", ".join(names)
        files = ["%s/%s" % (name, rel) for name in names for rel in found[name]]
    shown, rest = files[:8], files[8:]
    listing = ", ".join(shown)
    if rest:
        listing += ", and %d more" % len(rest)

    def clean(value):
        return " ".join(str(value).replace("<", "").replace(">", "").split())[:500]

    return {"plugin": clean(plugin_name), "files": clean(listing)}


def saved_answers(profile, kit=None):
    """Return the answers file's text, or when there is none the current setup's answers as a complete file, so that
    setting one line keeps every other answer instead of writing defaults with an empty name."""
    text = read_text(profile.builder / ANSWERS_MD)
    if text is not None:
        return text
    try:
        kit = kit or Kit(Path(__file__).resolve().parent)
    except Refused:
        return answers_template({}, None)
    values, notes = installed_answers(profile, kit)
    return answers_template(values, None, notes)


def _answer_text(text, label, value):
    eol = "\r\n" if "\r\n" in text else "\n"
    line = "- %s: %s" % (label, value)
    new, n = re.subn(r"(?m)^- %s:[^\r\n]*" % re.escape(label), lambda _m: line, text, count=1)
    if not n:
        why = next(w for k, _d, w in FIELDS if k == label)
        new = text.rstrip("\r\n") + eol + line + eol + "  Why: " + why + eol
    return new


def set_answer(profile, label, value):
    """Set one answer line, creating a complete answers file from the current setup if needed."""
    path = profile.builder / ANSWERS_MD
    write_atomic(path, _answer_text(saved_answers(profile), label, value).encode("utf-8"))


def set_host_location(profile, host, path):
    """Record where an assistant is installed, after checking that path is its program or its settings folder.

    path may be the program, a folder holding it, or the settings folder. The answer `Assistant locations` in
    ~/.builder/install-answers.md keeps it, replacing an earlier one of the same kind for this assistant, and detection,
    turning on and the hub use it from then on. Returns {"host", "kind": "command" or "settings", "path"}. Raises
    Refused with the reason, writing nothing, when path is missing or is not this assistant's."""
    facts = host_facts(host)
    label, name = HOST_LABEL[host], facts["command"]
    p = Path(str(path)).expanduser()
    if not str(path).strip() or not p.exists():
        raise Refused("%s: there is no file or folder there, so nothing was recorded." % fwd(p))
    p = p.resolve()
    if host == "grok-desktop" and p.is_dir() and _plist_bundle(p / "Contents" / "Info.plist") == GROK_APP_BUNDLE:
        kind, target = "command", p
    elif host == "antigravity" and _antigravity_bundle(p):
        kind, target = "command", p
    elif p.is_file():
        if p.stem.lower() != name.lower() or p.suffix.lower() not in PROGRAM_SUFFIXES:
            raise Refused("%s is not the %s program, which is called %s. Nothing was recorded." % (p.name, label, name))
        kind, target = "command", p
    else:
        # Every ending is tried: the folder may hold the program of any system.
        prog = _find_program(name, [p], "windows")
        located = located_profile(profile)
        other = next((h for h in HOSTS if h != host and located.dirs[h] == p), None)
        if prog is not None:
            kind, target = "command", prog
        elif p in (profile.home, profile.builder) or other:
            raise Refused("%s is %s, not %s's folder. Nothing was recorded." % (
                fwd(p), "%s's folder" % HOST_LABEL[other] if other else "a folder the kit itself uses", label))
        elif _looks_like(host, p, facts):
            kind, target = "settings", p
        else:
            raise Refused("%s does not look like %s's folder: it holds neither the program %s nor any of %s. Nothing was "
                          "recorded." % (fwd(p), label, name, ", ".join(facts["markers"]) or "its settings files"))
    raw = parse_answers(read_text(profile.builder / ANSWERS_MD) or "").get(LOCATIONS, "")
    try:
        pairs = parse_locations(raw)
    except Refused:
        pairs = []
    same_kind = lambda text: _recorded_kind(host, Path(text).expanduser()) == kind
    pairs = [(h, t) for h, t in pairs if not (h == host and same_kind(t))] + [(host, fwd(target))]
    set_answer(profile, LOCATIONS, "; ".join("%s=%s" % (HOST_LABEL[h], t) for h, t in pairs))
    return {"host": host, "kind": kind, "path": fwd(target)}


def host_states(profile):
    """Return {host: "on", "off" or "never"} for every assistant the kit knows.

    on: the assistant's instruction file, or the entry beside it, holds the kit's text. off: the manifest records it
    as turned off. never: neither, so turning it on is its first install."""
    located = located_profile(profile)
    hosts = load_manifest(located.builder).get("hosts") or {}
    out = {}
    for h in HOSTS:
        texts = [read_text(located.entry(h)) or "", read_text(located.entry_dir(h) / ENTRY_SIDE) or ""]
        if any(VERSION_RE.search(t) or PERSONALIZE_RE.search(t) for t in texts):
            out[h] = "on"
        elif isinstance(hosts.get(h), dict) and hosts[h].get("state") == "off":
            out[h] = "off"
        else:
            out[h] = "never"
    return out


def _listed_hosts(value):
    return [h for h in (host_from_word(w) for w in _assistant_words(value)) if h]


def _assistants_answer(text, host, on):
    listed = _listed_hosts(parse_answers(text or "").get("Assistants", ""))
    listed = [h for h in HOSTS if (h in listed and h != host) or (on and h == host)]
    return _answer_text(text, "Assistants", ", ".join(HOST_LABEL[h] for h in listed)).encode("utf-8")


def set_assistants(profile, host, on):
    """Save which assistants should be included in the next update."""
    path = profile.builder / ANSWERS_MD
    write_atomic(path, _assistants_answer(saved_answers(profile), host, on))


def answers_for(profile, kit, host):
    """Return (Answers for turning host on, the answers text): the saved answers, or the current setup's when none
    are saved, with host among the assistants.

    Raises:
        Refused: the answers lack a required line, such as the owner's name, so there is nothing to install from.
    """
    path = profile.builder / ANSWERS_MD
    text = read_text(path)
    if text is None:
        values, _notes = installed_answers(profile, kit)
        text = answers_template(values, kit)
    raw = parse_answers(text)
    listed = _listed_hosts(raw.get("Assistants", ""))
    raw["Assistants"] = ", ".join(HOST_LABEL[h] for h in HOSTS if h in listed or h == host)
    try:
        answers = Answers(raw, kit, path)
    except Refused as exc:
        raise Refused("Turning %s on needs your setup answers first. %s" % (HOST_LABEL[host], exc))
    return answers, text


def _restore_host(profile, m, host, undo=None):
    """Put back the texts a turn off backed up, where their place is still empty or holds what the turn off left there,
    with their records. Returns the paths put back; undo, when given, receives (path, its bytes before or None)."""
    state = (m.get("hosts") or {}).get(host)
    if not isinstance(state, dict) or state.get("state") != "off":
        return []
    backup = Path(state.get("backup") or "")
    files = m.setdefault("files", {})
    out = []
    for key, info in sorted((state.get("files") or {}).items()):
        if not isinstance(info, dict):
            continue
        target, rec = Path(key), info.get("record")
        if isinstance(rec, dict) and rec.get("form") in ("settings", "config"):
            # Rebuild the kit's hooks and settings from the current templates, where an update can preserve unrelated entries.
            continue
        src = backup / info["backup"] if info.get("backup") else None
        cur = read_bytes(target)
        if src is not None and src.is_file() and (cur is None or (info.get("left") and sha(cur) == info["left"])):
            if undo is not None:
                undo.append((target, cur))
            write_atomic(target, src.read_bytes())
            out.append(key)
            cur = read_bytes(target)
        if isinstance(rec, dict) and cur is not None and rec.get("kind") in MANAGED:
            files[key] = rec
    return out


def enable_host(profile, kit, host, today=None, choices=None, search_path=None, machine=None):
    """Turn one assistant on: install everything the kit gives it, through the same plan and apply as an install.

    Texts an earlier turn off backed up are put back first, and the installer's usual rules keep the owner's
    customisations, so a round trip loses nothing. A choice the plan would ask takes choices[target]. When any such
    choice is missing, nothing is changed and "asks" lists those actions (Action.to_json, the recommended choice
    preselected), so the owner decides and calls again with choices. Otherwise the manifest, the integrity record and
    the `Assistants` answer are updated. Returns {"host", "summary", "asks", "written", "backup", "choices", "restored",
    "notes"}. Raises Refused when the assistant is not installed and no location was recorded, when the answers are
    incomplete, or when a write failed. After any failure, putting texts back and planning included, every file and
    the manifest are back as they were before the call; an unexpected error is raised as it is."""
    if not kit.full:
        raise Refused("This copy of the installer can only migrate projects and verify. Fetch the kit to turn an assistant on.")
    found = detect_host(profile, host, search_path=search_path, machine=machine)
    label = HOST_LABEL[host]
    if not found["installed"]:
        down = found["download"]
        raise Refused("%s is not installed on this computer: there is no %s program and no %s folder. Install it from %s "
                      "(%s), or point to where it is installed, then turn it on again." % (
                          label, host_facts(host)["command"], found["settings_dir"], down.get("page") or "its maker's page",
                          down.get("command") or "the maker's installer"))
    prof = located_profile(profile)
    before = load_manifest(prof.builder)
    m = load_manifest(prof.builder)
    undo, manifest_saved, restored = [], [], []

    def put_back():
        # The plan is made on the texts put back from the backup, so they are written first; until the assistant is
        # really on, every file and the manifest go back to how the turn off left them.
        for path, data in reversed(undo):
            if data is not None:
                write_atomic(path, data)
            elif path.exists():
                path.unlink()
                try:
                    path.parent.rmdir()
                except OSError:
                    pass
        if manifest_saved:
            save_manifest(prof.builder, before)
    try:
        restored = _restore_host(prof, m, host, undo)
        if restored:
            save_manifest(prof.builder, m)
            manifest_saved.append(True)
        answers, text = answers_for(prof, kit, host)
        today = today or os.environ.get("BUILDER_KIT_TODAY") or date.today().isoformat()
        first = read_text(prof.entry(host)) is None and not restored
        planner = Planner(kit, prof, answers, today, load_manifest(prof.builder)).run_host(host)
        data = plan_data(planner, "install" if first and not planner.from_version else "update", prof,
                         prof.builder / ANSWERS_MD, text.encode("utf-8"))
        picked, asked, asks = {}, {}, []
        for act in planner.actions:
            if act.conflict:
                c = (choices or {}).get(act.target)
                if c in act.choices:
                    picked[act.id] = asked[act.target] = c
                else:
                    asks.append(act.to_json(act.recommend))
            else:
                picked[act.id] = "kit" if "kit" in act.outcomes else next(iter(act.outcomes))
        if asks:
            put_back()
            return {"host": host, "summary": "Turning %s on needs your choice for %d text(s); nothing was changed." % (
                        label, len(asks)),
                    "asks": asks, "written": [], "backup": "", "choices": {}, "restored": [], "notes": planner.notes}
        done, backup = write_planned(prof, kit, data, planner, picked, "enable-%s" % host)
    except (Refused, RolledBack, OSError) as exc:
        put_back()
        raise Refused(str(exc))
    except Exception:
        put_back()
        raise
    kept = ((before.get("hosts") or {}).get(host) or {}).get("own_protocol")
    if isinstance(kept, dict):
        _put_back_own_protocol(prof, kit, host, kept)
    m = load_manifest(prof.builder)
    m.setdefault("hosts", {})[host] = {"state": "on", "when": now_iso()}
    save_manifest(prof.builder, m)
    set_assistants(prof, host, True)
    run_check(prof, kit)
    again = ", %d put back from the last turn off" % len(restored) if restored else ""
    return {"host": host, "summary": "%s is on: %d file(s) written%s." % (label, len(done), again), "asks": [],
            "written": done, "backup": fwd(backup) if backup else "", "choices": asked, "restored": restored,
            "notes": planner.notes}


def _files_under(folder):
    try:
        return sorted(p for p in Path(folder).rglob("*") if p.is_file())
    except OSError:
        return []


def _without_read_line(text):
    """Return the owner's instruction file without the line the kit added to read its entry, and the blank line before."""
    eol = "\r\n" if "\r\n" in text else "\n"
    out = [l for l in text.replace("\r\n", "\n").split("\n") if l.strip() != READ_LINE]
    while len(out) > 1 and not out[-1].strip() and not out[-2].strip():
        out.pop()
    return eol.join(out)


def _settings_without_grant(data):
    """Return Claude Code settings bytes without the kit's projects list permission; empty lists it leaves go too."""
    text = decode(data) or ""
    try:
        parsed = json.loads(text) if text.strip() else {}
    except ValueError:
        return data
    perms = parsed.get("permissions") if isinstance(parsed, dict) else None
    if not isinstance(perms, dict) or not isinstance(perms.get("allow"), list) or NARROW_GRANT not in perms["allow"]:
        return data
    perms["allow"] = [r for r in perms["allow"] if r != NARROW_GRANT]
    if not perms["allow"]:
        del perms["allow"]
    if not perms:
        del parsed["permissions"]
    out = json.dumps(parsed, indent=2, ensure_ascii=False) + "\n"
    return (out.replace("\n", "\r\n") if "\r\n" in text else out).encode("utf-8")


def _array_without(inner, value):
    """Return the inside of a TOML array without the string value, or None when the array does not hold it.

    The kit adds a value as `, "value"` after the last one on a line, or as a line of its own, so taking out exactly
    that form leaves every other value, comma, comment and line as the owner wrote it."""
    if not any(_toml_value(m.group(0)) == value for m in TOML_TOKEN.finditer(inner) if m.group(0)[0] in "\"'"):
        return None
    tok = r"(?:%s|%s)" % (re.escape(json.dumps(value)), re.escape("'%s'" % value))
    for pattern in (r"(?m)^[ \t]*%s[ \t]*,?[ \t]*\n" % tok, r"[ \t]*,[ \t]*%s" % tok, r"%s[ \t]*,[ \t]*" % tok, tok):
        new, n = re.subn(pattern, "", inner, count=1)
        if n:
            return new
    return None


def _toml_drop(text, table, key, value):
    """Return TOML text without what the kit added: `key = value` in [table], or value inside the array `key = [...]`.

    An array the removal leaves empty goes, and so does a table it leaves empty. Every other line stays as it was."""
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    span = _toml_table(text, table)
    if span is None:
        return text.replace("\n", "\r\n") if crlf else text
    body = text[span[0]:span[1]]
    line = re.search(r"(?m)^[ \t]*%s[ \t]*=[ \t]*%s[ \t]*(?:#[^\n]*)?\n?" % (re.escape(key), re.escape(value)), body)
    arr = re.search(r"(?m)^[ \t]*%s[ \t]*=[ \t]*\[" % re.escape(key), body)
    close = next((m for m in TOML_TOKEN.finditer(body, arr.end()) if m.group(0) == "]"), None) if arr else None
    inner = _array_without(body[arr.end():close.start()], value) if close else None
    if line:
        body = body[:line.start()] + body[line.end():]
    elif inner is not None:
        if any(m.group(0)[0] in "\"'" for m in TOML_TOKEN.finditer(inner)):
            body = body[:arr.end()] + inner + body[close.start():]
        else:
            # Nothing but the kit's value was in the array, so the whole key line was the kit's.
            end = re.compile(r"[ \t]*(?:#[^\n]*)?\n?").match(body, close.end()).end()
            body = body[:arr.start()] + body[end:]
    if body.strip():
        new = text[:span[0]] + body + text[span[1]:]
    else:
        head = text.rfind("\n", 0, max(span[0] - 1, 0)) + 1
        before, after = text[:head].rstrip("\n"), text[span[1]:].lstrip("\n")
        new = "\n\n".join(x for x in (before, after.rstrip("\n")) if x)
        new = new + "\n" if new else ""
    return new.replace("\n", "\r\n") if crlf else new


def _config_without_kit_lines(data, lines):
    """Return a config.toml's bytes without the kit's lines: {"table.key": value or a list of values}."""
    text = decode(data)
    if text is None:
        return data
    for name, values in (lines or {}).items():
        table, _dot, key = name.rpartition(".")
        for value in (values if isinstance(values, list) else [values]):
            if value:
                text = _toml_drop(text, table, key, value)
    return text.encode("utf-8")


def _first_backup(profile, path):
    """Return the oldest backup of path in ~/.builder/backups, which is the file before the kit first changed it, or
    None when there is none, which means the kit created the file."""
    rel = _backup_rel(Path(path), profile)
    for folder in sorted(p for p in (profile.builder / "backups").glob("*") if p.is_dir()):
        data = read_bytes(folder / rel)
        if data is not None:
            return data
    return None


def _unrecorded_kit_lines(prof, host, config, recorded):
    """Return the lines the kit adds to host's config.toml, for an install made before the kit recorded them.

    Each is recognised by its exact text, unique to the kit through the projects list path. Grok Build's
    `skills = false` is not unique, so it counts only where the kit has a record of writing that file. A line already
    in the file before the kit first changed it is the owner's and stays."""
    grant = fwd(prof.projects_dir)
    if host == "codex":
        lines = {"sandbox_workspace_write.writable_roots": [grant]}
    elif host == "grok":
        lines = {"permission.allow": ["Edit(%s/**)" % grant]}
        if recorded:
            lines["compat.claude.skills"] = ["false"]
    else:
        return {}
    first = _first_backup(prof, config)
    if first is not None:
        lines = {name: [v for v in values if _config_without_kit_lines(first, {name: v}) == first]
                 for name, values in lines.items()}
    return lines


OWN_PROTOCOL_HEAD = ("<!-- Builder Kit: your own paragraphs of %s's protocol, kept while the kit is off for it. Turning "
                     "the kit on again puts them back where they were. -->")


def _protocol_path(prof, host):
    """Return host's installed protocol: at its place now, else at a place an earlier kit used when one is there."""
    here = prof.entry_dir(host) / "builder-protocol.md"
    return next((p for p in [here] + [d / "builder-protocol.md" for d in prof.legacy_entry_dirs(host)] if p.is_file()), here)


def _own_protocol(prof, kit, host, rec):
    """Return the owner's own paragraphs in host's protocol, each {"text", "after": the key of the paragraph before it,
    "yours": recorded as theirs}: those recorded as yours and those added between the kit's paragraphs."""
    cur = read_text(_protocol_path(prof, host))
    if cur is None:
        return []
    rec = rec if isinstance(rec, dict) else {}
    yours = set(rec.get("yours") or [])
    kit_t = decode(stored_text(prof.builder, rec.get("base")) or kit.read("PROTOCOL.md") or b"") or ""
    cur_p = paragraphs(cur)
    ck, kk = [para_sha12(p) for p in cur_p], [para_sha12(p) for p in paragraphs(kit_t)]
    added = set()
    for op, _i1, _i2, j1, j2 in difflib.SequenceMatcher(None, kk, ck, autojunk=False).get_opcodes():
        if op == "insert":
            added.update(ck[j1:j2])
    return [{"text": p, "after": ck[i - 1] if i else None, "yours": k in yours}
            for i, (p, k) in enumerate(zip(cur_p, ck)) if k in yours or k in added]


def _put_back_own_protocol(prof, kit, host, kept):
    """Put the owner's protocol paragraphs kept at turn off back after the paragraph each followed, record again those
    that were recorded as yours, and delete the kept file. Returns the paragraphs written back."""
    saved = Path(kept["file"])
    target = prof.entry_dir(host) / "builder-protocol.md"
    cur = read_text(target)
    if cur is None:
        return []
    text = read_text(saved)
    # The kept file is the owner's to read and edit while the kit is off, so its paragraphs win over the record.
    paras = [p for p in paragraphs(text) if not p.startswith("<!-- Builder Kit")] if text is not None else \
        [k["text"] for k in kept["paragraphs"]]
    after = {para_sha12(k["text"]): k.get("after") for k in kept["paragraphs"]}
    recorded = {para_sha12(k["text"]) for k in kept["paragraphs"] if k.get("yours")}
    out = paragraphs(cur)
    have = {para_sha12(p) for p in out}
    missing = [p for p in paras if para_sha12(p) not in have]
    for p in missing:
        spot = next((i for i in range(len(out) - 1, -1, -1) if para_sha12(out[i]) == after.get(para_sha12(p))), None)
        out.insert(len(out) if spot is None else spot + 1, p)
    if missing:
        write_atomic(target, join_paragraphs(out, cur).encode("utf-8"))
    m = load_manifest(prof.builder)
    rec = (m.get("files") or {}).get(manifest_key(m, target) or "") or {}
    for p in paras:
        if para_sha12(p) in recorded and para_sha12(p) not in (rec.get("yours") or []):
            record_yours(prof, target, paragraph=p, kit=kit)
    if saved.is_file():
        saved.unlink()
    return missing


def _host_backup_folder(profile, host):
    base = profile.builder / "backups" / ("%s-%s" % (date.today().isoformat(), host))
    folder, n = base, 2
    while folder.exists():
        folder = base.with_name("%s-%d" % (base.name, n))
        n += 1
    return folder


def _off_plan(prof, kit, host, states, files, keep_yours):
    """Return ({path: new bytes, None to remove}, the paths kept, notes) for turning host off; it writes nothing."""
    notes, kept, plan = [], [], {}
    entry, side = prof.entry(host), prof.entry_dir(host) / ENTRY_SIDE
    if side.is_file():
        plan[side] = None
        cur = read_text(entry)
        if cur is not None and READ_LINE in cur:
            plan[entry] = _without_read_line(cur).encode("utf-8")
    else:
        cur = read_text(entry)
        if host == "grok-desktop" and cur is not None:
            cur = strip_rule_head(cur)
        if cur is not None and (VERSION_RE.search(cur) or PERSONALIZE_RE.search(cur)):
            own = [p for p in Planner(kit, prof, None, "").own_paragraphs(cur) if p.strip() != KEPT_MARK] if keep_yours else []
            plan[entry] = ("\n\n".join(p.strip("\r\n") for p in own) + "\n").encode("utf-8") if own else None
    for d in [prof.entry_dir(host)] + prof.legacy_entry_dirs(host):
        for p in ([d / "builder-protocol.md"] + _files_under(d / "builder-template") + _files_under(d / "builder-languages")
                  + _files_under(d / "builder-interface")):
            if p.is_file():
                plan[p] = None
    skills = prof.skills_dir(host).resolve()
    shared = next((h for h in HOSTS if h != host and states[h] == "on" and prof.skills_dir(h).resolve() == skills), None)

    def in_skills(key):
        try:
            Path(key).resolve().relative_to(skills)
            return True
        except (ValueError, OSError):
            return False
    if shared:
        for key, rec in files.items():
            if isinstance(rec, dict) and rec.get("host") == host and in_skills(key):
                rec["host"] = shared
        notes.append("The skills stay in %s, because %s shares that folder and is still on." % (fwd(skills), HOST_LABEL[shared]))
    else:
        for name in kit.skills():
            for rel in kit.files("skills/" + name):
                path = skills / rel[len("skills/"):]
                if path.is_file():
                    rec = files.get(fwd(path.resolve()))
                    if keep_yours and rec is None and read_bytes(path) != kit.read(rel) and not known_file_version(read_text(path) or ""):
                        kept.append(fwd(path))
                    else:
                        plan[path] = None
        for key, rec in files.items():
            if isinstance(rec, dict) and rec.get("host") == host and in_skills(key) and Path(key).is_file():
                if keep_yours and (is_own_file(rec) or rec.get("action") == "keep"):
                    plan.pop(Path(key), None)
                    kept.append(key)
                else:
                    plan[Path(key)] = None
    for f in ROLE_FILES[host]:
        if (prof.agents_dir(host) / f).is_file():
            plan[prof.agents_dir(host) / f] = None
    if host == "grok-desktop":
        manifest = prof.plugin_dir(host) / ".cursor-plugin" / "plugin.json"
        if manifest.is_file():
            plan[manifest] = None
    hooks = prof.hooks_file(host)
    cur = read_bytes(hooks)
    part = kit_hook_part(cur, host) if cur is not None else b""
    if part is None:
        notes.append("%s is not valid JSON, so the kit's hook entries in it were left; fix it, then turn off again." % fwd(hooks))
    elif cur is not None:
        new = set_kit_hooks(cur, host, b"") if part else cur
        if host == "claude":
            new = _settings_without_grant(new)
        if host == "grok" and json.loads(decode(new) or "{}") in ({}, {"hooks": {}}):
            # Grok Build loads every JSON file here, so the kit can remove its separate hook file without touching the user's.
            new = None
        if host == "grok-desktop":
            parsed = json.loads(decode(new) or "{}")
            events = parsed.get("hooks") if isinstance(parsed, dict) else None
            if not isinstance(events, dict) or not any(isinstance(v, list) and v for v in events.values()):
                # The plugin file holds only the kit's events. An empty one would still be discovered.
                new = None
        if new != cur:
            plan[hooks] = new
    config = prof.dirs[host] / "config.toml"
    crec = files.get(fwd(config.resolve()))
    if config.is_file():
        lines = crec.get("lines") if isinstance(crec, dict) else None
        if lines is None:
            lines = _unrecorded_kit_lines(prof, host, config, isinstance(crec, dict))
        new = _config_without_kit_lines(read_bytes(config), lines)
        if new != read_bytes(config):
            plan[config] = new or None
    program = prof.kit_dir(host)
    try:
        Path(__file__).resolve().relative_to(program.resolve())
        kept.append(fwd(program))
        notes.append("The kit's program folder %s stays, because the kit hub runs from it; no assistant reads it." % fwd(program))
    except ValueError:
        for p in _files_under(program):
            plan[p] = None
    return plan, kept, notes


def disable_host(profile, kit, host, keep_yours=True):
    """Turn one assistant off: take out every text the kit installed for it, each kept in a backup first.

    That is the kit's instruction file (or its line in the owner's own file), the protocol, the project template, the
    language packs, the hub's interface texts, the skills, the role files, the kit's hook entries and permission lines, and the kit's program
    folder, kept while the hub runs from it. Hooks, settings and paragraphs that are not the kit's stay. keep_yours
    (the default) keeps the owner's own skills and paragraphs; False takes them out too. A skills folder that another
    assistant still on shares stays, and passes to it. The backup is ~/.builder/backups/<date>-<host>/. The manifest
    records the assistant as off with each text's record, so the integrity check stops checking those texts and turning
    it on again puts them back. Returns {"host", "summary", "removed", "changed", "kept", "backup", "notes"}. Raises
    Refused when the assistant is not on or a file operation fails. Failed writes roll back completed changes."""
    try:
        return _disable_host(profile, kit, host, keep_yours)
    except (OSError, RolledBack) as exc:
        raise Refused(str(exc)) from exc


def _disable_host(profile, kit, host, keep_yours):
    host_facts(host)
    label = HOST_LABEL[host]
    prof = located_profile(profile)
    states = host_states(prof)
    if states[host] != "on":
        raise Refused("%s is not on, so there is nothing to turn off." % label)
    m = load_manifest(prof.builder)
    files = m.setdefault("files", {})
    plan, kept, notes = _off_plan(prof, kit, host, states, files, keep_yours)
    proto = _protocol_path(prof, host)
    own = _own_protocol(prof, kit, host, files.get(manifest_key(m, proto) or "")) if keep_yours else []
    folder = _host_backup_folder(prof, host)
    writes = sorted(plan.items(), key=lambda kv: fwd(kv[0]))
    removed, changed, moved = [], [], {}
    for p, new in writes:
        if new is None:
            removed.append(fwd(p))
        else:
            changed.append(fwd(p))
        key = manifest_key(m, p) or fwd(p.resolve())
        moved[key] = {"backup": _backup_rel(p, prof).as_posix(), "left": sha(new) if new is not None else None}
        if isinstance(files.get(key), dict):
            moved[key]["record"] = files.pop(key)
    for key in [k for k, r in files.items() if isinstance(r, dict) and r.get("host") == host and k not in kept]:
        # A record whose file was already gone, or one of the program folder: it travels with the others.
        moved.setdefault(key, {"backup": None, "left": None})["record"] = files.pop(key)
    m.setdefault("hosts", {})[host] = {"state": "off", "when": now_iso(), "backup": fwd(folder),
                                       "keep_yours": bool(keep_yours), "files": moved}
    if own:
        # The protocol goes as a whole, so the owner's own paragraphs in it wait in ~/.builder, readable, not only in
        # the backup, which the owner may clear.
        saved = prof.builder / "yours" / ("%s-protocol.md" % host)
        writes.append((saved, join_paragraphs([OWN_PROTOCOL_HEAD % label] + [p["text"] for p in own]).encode("utf-8")))
        m["hosts"][host]["own_protocol"] = {"file": fwd(saved), "paragraphs": own}
        notes.append("Your own paragraphs of the protocol are kept in %s; turning %s on again puts them back." % (
            fwd(saved), label))
    answers = prof.builder / ANSWERS_MD
    writes.extend(((answers, _assistants_answer(saved_answers(prof, kit), host, False)),
                   (prof.builder / MANIFEST, _manifest_bytes(m))))
    _write_with_backup(writes, folder, prof, "Turning %s off" % label)
    _prune_manifest_texts(prof.builder, m)
    home = prof.home.resolve()
    stops = {home, prof.dirs[host].resolve(), prof.skills_dir(host).resolve(), (prof.dirs[host] / "config").resolve()}
    for p in sorted({Path(k).parent.resolve() for k in removed}, key=lambda x: -len(x.parts)):
        while p not in stops and home in p.parents:
            try:
                p.rmdir()
            except OSError:
                break
            p = p.parent
    session_line(prof, kit)
    return {"host": host, "summary": "%s is off: %d file(s) removed and %d changed; the backup is %s." % (
                label, len(removed), len(changed), fwd(folder)),
            "removed": removed, "changed": changed, "kept": kept, "backup": fwd(folder), "notes": notes}



def make_profile(args):
    fixed = os.environ.get("BUILDER_KIT_HOME")
    if fixed and args.home and fwd(Path(args.home).resolve()) != fwd(Path(fixed).resolve()):
        # A scratch profile set by the environment stays the only home, so a test can never reach a real one.
        raise Refused("BUILDER_KIT_HOME names %s, so --home cannot name another folder." % fwd(Path(fixed).resolve()))
    # A settings folder the owner pointed the kit to is used wherever no option or variable names another.
    return located_profile(Profile(home=args.home, claude_dir=args.claude_dir, codex_dir=args.codex_dir,
                                   gemini_dir=args.gemini_dir, grok_dir=args.grok_dir, cursor_dir=args.cursor_dir))


def today_of(args):
    return getattr(args, "today", None) or os.environ.get("BUILDER_KIT_TODAY") or date.today().isoformat()


def cmd_answers(args, kit, out):
    profile = make_profile(args)
    path = Path(args.answers) if args.answers else profile.builder / ANSWERS_MD
    if path.exists() and not args.force:
        raise Refused("%s already exists. Edit it, or add --force to start it again from the defaults." % fwd(path))
    values, notes = installed_answers(profile, kit)
    write_atomic(path, answers_template(values, kit, notes).encode("utf-8"))
    out("Wrote %s. Fill in the empty answers, then run `install.py plan`." % fwd(path))
    return EXIT_OK


def build_install_plan(kit, profile, answers_path, today):
    raw = read_bytes(answers_path)
    if raw is None:
        raise Refused("There is no answers file at %s. Run `install.py answers` first, then fill it in." % fwd(answers_path))
    answers = Answers(parse_answers(raw.decode("utf-8", "replace")), kit, answers_path)
    planner = Planner(kit, profile, answers, today, load_manifest(profile.builder)).run()
    installed = any(read_text(profile.entry(h)) and VERSION_RE.search(read_text(profile.entry(h)) or "") for h in answers.hosts)
    if planner.from_version and version_tuple(planner.from_version) < version_tuple(kit.version):
        kind = "upgrade"
    elif installed or planner.from_version:
        kind = "update"
    else:
        kind = "install"
    return plan_data(planner, kind, profile, answers_path, raw), planner


def cmd_plan(args, kit, out):
    if not kit.full:
        raise Refused("This copy of the installer can only migrate projects and verify. Fetch the kit to install or update.")
    profile = make_profile(args)
    answers_path = Path(args.answers) if args.answers else profile.builder / ANSWERS_MD
    data, _p = build_install_plan(kit, profile, answers_path, today_of(args))
    write_plan(profile.builder, data)
    summarise_plan(data, out)
    return EXIT_OK


def summarise_plan(data, out):
    acts = data["actions"]
    n_conf = sum(1 for a in acts if a["conflict"])
    out("Plan written: %s" % data["file"])
    if not acts:
        out("Nothing to do: everything already matches.")
        return
    counts = {}
    for a in acts:
        counts[a["action"]] = counts.get(a["action"], 0) + 1
    out("%d actions: %s." % (len(acts), ", ".join("%d %s" % (n, k) for k, n in sorted(counts.items()))))
    if n_conf:
        out("%d choice(s) wait for the owner: %s." % (n_conf, ", ".join(a["id"] for a in acts if a["conflict"])))


def cmd_choose(args, kit, out):
    profile = make_profile(args)
    data = load_plan(profile.builder)
    act = next((a for a in data["actions"] if a["id"] == args.id), None)
    if act is None or not act["conflict"]:
        raise Refused("The plan has no choice called %s." % args.id)
    if args.choice not in act["choices"]:
        raise Refused("%s can be %s, not %s." % (args.id, ", ".join(act["choices"]), args.choice))
    act["choice"] = args.choice
    write_plan(profile.builder, data)
    out("%s: %s." % (args.id, args.choice))
    return EXIT_OK


def replan(kit, data, today):
    """Plan again from the same answers and today's files; apply goes ahead only when this equals the stored plan."""
    profile = Profile.from_record(data["profile"])
    if data["kind"] == "migrate":
        opts = data.get("options") or {}
        mp = MigrationPlanner(kit, data["project"], data["created"], opts.get("copy_of"), opts.get("default_plan")).run()
        plan_list_entry(mp, profile, kit)
        mp.options = opts
        return plan_data(mp, "migrate", profile, None, None, project=data["project"]), mp
    return build_install_plan(kit, profile, Path(data["answers"]), data["created"])


def _comparable(data):
    keep = ("kind", "kit_version", "project", "answers_sha256")
    acts = [{k: v for k, v in a.items() if k != "choice"} for a in data["actions"]]
    return json.dumps([{k: data.get(k) for k in keep}, acts], sort_keys=True)


def cmd_apply(args, kit, out):
    profile = make_profile(args)
    data = load_plan(profile.builder)
    rec = Profile.from_record(data["profile"])
    if args.home and fwd(Path(args.home).resolve()) != data["profile"]["home"]:
        raise Refused("The plan was made for the home folder %s, not %s." % (data["profile"]["home"], fwd(Path(args.home).resolve())))
    missing = [a["id"] for a in data["actions"] if a["conflict"] and not a.get("choice")]
    if missing:
        raise Refused("The plan still waits for choices: %s. Write each one after `Choice:` in %s, then apply again." % (
            ", ".join(missing), fwd(rec.builder / PLAN_MD)))
    fresh, planner = replan(kit, data, data["created"])
    if _comparable(fresh) != _comparable(data):
        changed = sorted({a["target"] for a in fresh["actions"]} ^ {a["target"] for a in data["actions"]} |
                         {a["target"] for a in fresh["actions"] for b in data["actions"]
                          if a["id"] == b["id"] and {k: v for k, v in a.items() if k != "choice"} != {k: v for k, v in b.items() if k != "choice"}})
        raise Refused("Files changed since the plan was made, so it no longer describes this computer%s. Run plan again." % (
            ": " + ", ".join(changed[:10]) if changed else ""))
    choices = {a["id"]: (a.get("choice") or ("kit" if "kit" in a["outcomes"] else next(iter(a["outcomes"])))) for a in data["actions"]}
    try:
        done, backup = write_planned(rec, kit, data, planner, choices, data["kind"], out)
    except RolledBack as exc:
        out(str(exc))
        return EXIT_ROLLED_BACK
    saved = backup is not None
    backup = backup or rec.builder / "backups" / ("%s-%s" % (datetime.now().strftime("%Y-%m-%d-%H%M%S"), data["kind"]))
    applied = backup / "applied-plan"
    applied.mkdir(parents=True, exist_ok=True)
    for name in (PLAN_MD, PLAN_JSON):
        src = rec.builder / name
        if src.exists():
            shutil.move(str(src), str(applied / name))
    for line in done:
        out(line)
    out("%d file(s) written. Backups: %s. Manifest: %s." % (len(done), fwd(backup) if saved else "none needed",
                                                             fwd(rec.builder / MANIFEST)))
    if isinstance(planner, Planner):
        finish_hub_launcher(rec, planner, out)
    out("Next: run `install.py verify`%s." % (" " + data["project"] if data["kind"] == "migrate" else ""))
    return EXIT_OK


def tracker_env(home):
    """Return the environment the installed tracker runs in for this home folder. A home other than the running
    user's gets no desktop or data folder from this environment."""
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), PYTHONDONTWRITEBYTECODE="1")
    if Path(home).resolve() != Path.home().resolve():
        for name in ("XDG_DESKTOP_DIR", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "APPDATA"):
            env.pop(name, None)
    return env


def run_tracker_lines(argv, home, out):
    """Run the installed tracker with argv, pass on each line it prints, and return (exit code, lines); exit code 1
    and no lines when it could not be started, after saying so."""
    try:
        res = subprocess.run([sys.executable] + [str(a) for a in argv], env=tracker_env(home), capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        out("The kit hub's program could not be started (%s)." % exc)
        return 1, []
    lines = [line.strip() for line in (res.stdout + res.stderr).splitlines() if line.strip()]
    for line in lines:
        out(line)
    return res.returncode, lines


def make_shortcut(tracker, host, home, out, keep_desktop=False):
    """Run the installed tracker's shortcut command for this home folder and pass on what it says.

    Returns (its exit code, the shortcut's path or ""): 0 on the desktop, 2 where the system lists the user's apps, 1
    when none was made, 3 when keep_desktop is set and the system refused the desktop."""
    code, lines = run_tracker_lines([tracker, "--host", host, "shortcut"] + (["--keep-desktop"] if keep_desktop else []),
                                    home, out)
    path = next((l[len("Shortcut "):].strip() for l in lines if l.startswith("Shortcut ")), "")
    return code, path if code in (0, 2) else ""


def make_launcher(tracker, host, home, out):
    """Run the installed tracker's launcher command for this home folder; return True when the launcher was written."""
    code, lines = run_tracker_lines([tracker, "--host", host, "launcher"], home, out)
    return code == 0 and any(l.startswith("Launcher ") for l in lines)


def record_launcher(m, builder, host, tracker):
    """Record the launcher in manifest m when it is there, so verify can check what it starts."""
    path = Path(builder) / LAUNCH_FILE
    if path.is_file():
        m["launcher"] = {"path": fwd(path), "host": host, "tracker": fwd(tracker)}


def installer_command(home, *args):
    """Return the command line, quoted for this system's shell, that runs this installer for home with args."""
    argv = [sys.executable, str(Path(__file__).resolve()), "--home", str(home)] + list(args)
    return subprocess.list2cmdline(argv) if os.name == "nt" else " ".join(shlex.quote(a) for a in argv)


def shortcut_outcome(m, code, path, host, tracker, home, out, retry):
    """Record the shortcut a run of the tracker's shortcut command made in manifest m, and tell the assistant what to
    do next and the user where it is. retry is True for the second try after the system refused the desktop."""
    if path:
        m["shortcut"] = {"path": fwd(Path(path)), "host": host, "tracker": fwd(tracker)}
        if code == 2:
            out("For the assistant: tell the user where the shortcut is, from the lines above, without any command. For "
                "the user: The Kit hub shortcut is with your apps; open Kit hub from %s." % (
                    {"windows": "the Start menu", "mac": "Launchpad or Spotlight"}.get(shortcut_kind(), "the applications menu")))
        return
    if code == 3 and not retry:
        out("For the assistant: the system did not let this program use the Desktop, so the Kit hub shortcut was not "
            "made there yet. Tell the user the sentence below, wait until they say they are ready, then run `%s` "
            "yourself, once; if the Desktop is still refused, that puts the shortcut with the user's apps. For the "
            "user: If your computer asks whether this app may use your Desktop folder, please click Allow, then tell "
            "me when you are ready." % installer_command(home, "shortcut"))
        return
    # A shortcut on record stays recorded, so verify keeps checking that it is still there.
    out("For the assistant: the Kit hub shortcut was not made; the lines above say why. You can open the hub for the "
        "user with `%s %s --host %s serve`. For the user: The Kit hub shortcut could not be made, so I will open the hub "
        "for you when you need it." % (fwd(Path(sys.executable)), fwd(tracker), host))


def finish_hub_launcher(rec, planner, out):
    """After apply, point the launcher at the tracker just installed, and make or replace the Kit hub shortcut when the
    answers ask for it, keeping it on the desktop when the system refuses it there so the user can allow it first.

    A Kit hub shortcut that already starts the launcher is left as it is, since rewriting the launcher is enough: on
    macOS a permission the person gave the shortcut belongs to that very app, and a new one would lose it. Only a
    shortcut of an earlier kind, which starts one kit version's tracker, is replaced; `install.py shortcut` makes the
    shortcut again when the person asks."""
    target = planner.shortcut_tracker()
    if not target:
        return
    host, tracker = target
    wanted = planner.shortcut_wanted()
    m = load_manifest(rec.builder)
    found = found_kit_shortcuts(rec.home) if wanted else []
    if found and all(starts_launcher(p) for p in found):
        make_launcher(tracker, host, rec.home, out)
        recorded = (m.get("shortcut") or {}).get("path")
        keep = next((p for p in found if fwd(p) == recorded), found[0])
        m["shortcut"] = {"path": fwd(keep), "host": host, "tracker": fwd(tracker)}
        out("Kept the Kit hub shortcut %s as it is: it starts the hub through the launcher, which now opens this "
            "version." % keep)
    elif wanted:
        code, path = make_shortcut(tracker, host, rec.home, out, keep_desktop=True)
        shortcut_outcome(m, code, path, host, tracker, rec.home, out, retry=False)
    elif (rec.builder / LAUNCH_FILE).exists() or m.get("launcher"):
        make_launcher(tracker, host, rec.home, out)
    else:
        return
    record_launcher(m, rec.builder, host, tracker)
    write_atomic(rec.builder / MANIFEST, _manifest_bytes(m))


def installed_hub_tracker(profile, m):
    """Return (host, trail.py) of the kit hub the manifest's kit version installed, preferring the assistant recorded
    for the launcher or the shortcut, or None when none is installed."""
    recorded = [(m.get(k) or {}).get("host") for k in ("launcher", "shortcut")]
    for h in [h for h in recorded if h in HOSTS] + list(HOSTS):
        tracker = profile.kit_dir(h) / ("tracker-%s" % m.get("kit_version", "")) / "trail.py"
        if tracker.is_file():
            return h, tracker
    return None


def cmd_shortcut(args, kit, out):
    """Make the Kit hub shortcut again from the installed kit hub, as the second try after the desktop was refused:
    the desktop when the system now allows it, else where the system lists the user's apps."""
    profile = make_profile(args)
    m = load_manifest(profile.builder)
    found = installed_hub_tracker(profile, m)
    if not found:
        raise Refused("No installed kit hub was found. Install the kit with `Kit hub: on` first.")
    host, tracker = found
    code, path = make_shortcut(tracker, host, profile.home, out)
    m = load_manifest(profile.builder)
    shortcut_outcome(m, code, path, host, tracker, profile.home, out, retry=True)
    record_launcher(m, profile.builder, host, tracker)
    write_atomic(profile.builder / MANIFEST, _manifest_bytes(m))
    return EXIT_OK if path else EXIT_REFUSED


class RolledBack(Exception):
    """Writing a plan failed part way; every file was put back from its backup, and the message says where it stopped."""


def write_planned(rec, kit, data, planner, choices, label, out=None):
    """Back up every file the chosen outcomes change, write them, and record the result in the manifest.

    choices maps each action id to its outcome. Backups go to ~/.builder/backups/<time>-<label>/, with an index file.
    A migration commits the project's records in Git first. Returns (lines saying what was written, the backup folder or
    None when nothing needed one). Raises RolledBack on failure, with any paths that could not be restored."""
    out = out or (lambda s: None)
    writes = []
    for act in planner.actions:
        writes.extend(sorted(act.outcomes.get(choices[act.id], {}).items(), key=lambda kv: fwd(kv[0])))
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
    backup = rec.builder / "backups" / ("%s-%s" % (stamp, label))
    n = 2
    while backup.exists():
        backup = rec.builder / "backups" / ("%s-%s-%d" % (stamp, label, n))
        n += 1
    project = None
    if data["kind"] == "migrate":
        project = project_folder(data["project"])
    elif isinstance(planner, Planner) and planner.a.setup_project:
        project = project_folder(planner.a.setup_project)
    own = [p for p, _b in writes if project is not None and fwd(p).startswith(fwd(project) + "/")]
    if project is not None:
        refuse_links(project, own)
    if data["kind"] == "migrate":
        # Only the project's own records go into its Git; the projects list lives outside it.
        commit_first(project, own, out)
    manifest_path = rec.builder / MANIFEST

    def write_manifest():
        manifest = load_manifest(rec.builder)
        update_manifest(manifest, data, planner, choices, kit, rec)
        write_atomic(manifest_path, _manifest_bytes(manifest))
        return manifest

    done, saved, manifest = _write_with_backup(writes, backup, rec, "Apply", (manifest_path, write_manifest))
    _prune_manifest_texts(rec.builder, manifest)
    session_line(rec, kit)
    return done, (backup if saved else None)


def _write_with_backup(writes, backup, profile, operation, finish=None):
    writes = [(Path(path), new) for path, new in writes]
    saved = {}
    targets = list(dict.fromkeys(path for path, _new in writes))
    if finish:
        targets.append(finish[0])
    try:
        for path in targets:
            if path.exists():
                dst = backup / _backup_rel(path, profile)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(path), str(dst))
                saved[path] = dst
        if saved:
            path = backup / "backups.txt"
            index = "\n".join("%s <- %s" % (fwd(d), fwd(s)) for s, d in saved.items()) + "\n"
            write_atomic(path, index.encode("utf-8"))
    except OSError as exc:
        raise RolledBack("%s could not back up %s (%s). No target files were changed." %
                         (operation, fwd(path), exc)) from exc

    changed = {}
    done = []
    result = None
    try:
        for path, new in writes:
            if new is None:
                if path.exists():
                    path.unlink()
                    changed[path] = None
                done.append("Removed %s" % fwd(path))
            else:
                existed = path.exists()
                write_atomic(path, new)
                changed[path] = None
                done.append("%s %s" % ("Updated" if existed else "Created", fwd(path)))
        if finish:
            path, complete = finish
            result = complete()
    except Exception as exc:
        failures = []
        for target in reversed(changed):
            try:
                if target in saved:
                    _restore_backup(saved[target], target)
                else:
                    target.unlink(missing_ok=True)
            except OSError:
                failures.append(fwd(target))
        status = ("Could not put back %s." % ", ".join(failures) if failures else
                  "Every changed file was put back." if changed else "No target files were changed.")
        recovery = " Backups are in %s." % fwd(backup) if saved else ""
        raise RolledBack("%s failed at %s (%s). %s%s" % (operation, fwd(path), exc, status, recovery)) from exc
    return done, saved, result


def _restore_backup(source, target):
    fd, temp = tempfile.mkstemp(dir=str(target.parent), prefix="." + target.name + ".", suffix=".part")
    os.close(fd)
    try:
        shutil.copy2(source, temp)
        os.replace(temp, target)
    finally:
        Path(temp).unlink(missing_ok=True)


def _backup_rel(path, profile):
    try:
        return path.resolve().relative_to(profile.home)
    except ValueError:
        drive, rest = os.path.splitdrive(str(path.resolve()))
        return Path(drive.replace(":", "")) / rest.lstrip("\\/")


def commit_first(project, paths, out):
    """Commit the records the move will change, as they are now, so the move can be undone with Git."""
    if not _git_ok():
        out("Git is not installed, so the records were not committed first; the archive copies keep every word.")
        return
    # A copied repository can name a program to run as its file monitor.
    git = [git_program(), "-c", "core.fsmonitor=false", "-C", str(project)]
    top = subprocess.run(git + ["rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if top.returncode != 0:
        out("This project is not under Git, so nothing was committed first; the archive copies keep every word.")
        return
    existing = [str(p) for p in paths if Path(p).exists()]
    if not existing:
        return
    subprocess.run(git + ["add", "--"] + existing, capture_output=True, text=True)
    st = subprocess.run(git + ["diff", "--cached", "--quiet", "--"] + existing, capture_output=True)
    if st.returncode == 0:
        out("The records were already committed in Git.")
        return
    res = subprocess.run(git + ["commit", "-m", "Records before the move to the current Builder Kit format",
                          "--"] + existing, capture_output=True, text=True)
    if res.returncode != 0:
        raise Refused("Git could not commit the records first (%s). Fix that, or commit them yourself, then apply again."
                      % (res.stderr.strip().splitlines() or ["no message"])[-1])
    out("Committed the records in Git first.")


def update_manifest(m, data, planner, choices, kit, profile):
    """Record what an applied plan installed: each file's approved text, with the plan's kind as its source.

    A conflict the owner settled with "mine" approves the owner's own text, so the check does not report it."""
    m.setdefault("files", {})
    m.setdefault("kept", {})
    m.setdefault("projects", {})
    m.setdefault("history", [])
    when = now_iso()
    source = data["kind"]
    m["kit_version"] = kit.version
    m["last"] = {"action": data["kind"], "version": kit.version, "when": when}
    m["history"].append({"action": data["kind"], "version": kit.version, "when": when,
                         "from": data.get("from_version", ""), "project": data.get("project", "")})
    def with_base(rec, path):
        offered = act.base.get(path) if rec is not None else None
        if offered is not None:
            rec["base"] = store_text(profile.builder, offered)
        return rec

    for act in planner.actions:
        choice = choices[act.id]
        for new_key, old_key in (act.extra.get("moved") or {}).items():
            # A moved text keeps its record, approvals and kept choice; its earlier place's record goes with the file.
            for table in ("files", "kept"):
                if new_key not in m[table] and old_key in m[table]:
                    m[table][new_key] = m[table].pop(old_key)
        act.base = {fwd(p): b for p, b in act.base.items()}
        if choice == "mine" and "kept" in act.extra:
            m["kept"][act.target] = act.extra["kept"]
            old = m["files"].get(act.target)
            if act.kind in MANAGED and act.host in HOSTS:
                yours = isinstance(old, dict) and old.get("source") == "yours"
                rec = approval_record(profile, kit, act.target, read_bytes(act.target), act.host, act.kind,
                                      "yours" if yours else "keep", "yours" if yours else source, when, old=old)
                if rec is None:
                    m["files"].pop(act.target, None)
                else:
                    m["files"][act.target] = with_base(rec, act.target)
            for path, new in act.outcomes.get("mine", {}).items():
                if new is None:
                    m["files"].pop(fwd(path), None)
                    continue
                if act.extra.get("moved") and act.kind in MANAGED and act.host in HOSTS and fwd(path) == act.target:
                    # A moved kit text keeps the approval record made for it above.
                    continue
                m["files"][fwd(path)] = with_base({"sha256": sha(new), "host": act.host, "kind": act.kind,
                                                   "action": "keep", "when": when, "source": source}, fwd(path))
            if act.kind not in MANAGED and isinstance(old, dict) and act.target in act.base and not act.outcomes.get("mine"):
                kept_bytes = read_bytes(act.target)
                if kept_bytes is not None:
                    old.update(sha256=sha(kept_bytes), action="keep", when=when, source=source)
                with_base(old, act.target)
            continue
        m["kept"].pop(act.target, None)
        for path, new in act.outcomes.get(choice, {}).items():
            key = fwd(path)
            if new is None:
                m["files"].pop(key, None)
                continue
            if act.kind in MANAGED and act.host in HOSTS:
                approve = {fwd(p): b for p, b in act.approve.items()}.get(key, new)
                rec = approval_record(profile, kit, key, approve, act.host, act.kind, act.action, source, when,
                                      old=m["files"].get(key), settings=act.extra.get("settings"))
                if rec is not None:
                    m["files"][key] = with_base(rec, key)
                else:
                    m["files"].pop(key, None)
                continue
            entry = with_base({"sha256": sha(new), "host": act.host, "kind": act.kind, "action": act.action,
                               "when": when, "source": source}, key)
            if act.extra.get("settings") is not None:
                entry["form"] = "settings"
                entry["settings"] = act.extra["settings"]
            elif Path(key).name == "config.toml":
                entry["form"] = "config"
                # The lines the kit added, so turning the assistant off takes out exactly those.
                old_lines = (m["files"].get(key) or {}).get("lines") if isinstance(m["files"].get(key), dict) else None
                lines = dict(old_lines or {}, **(act.extra.get("config_lines") or {}))
                if lines:
                    entry["lines"] = lines
            elif fwd(Path(key).parent) == fwd(profile.projects_dir):
                # The projects list is the assistants' to keep up to date, so a later change is no difference.
                entry["form"] = "list"
            elif act.kind == "project":
                entry["form"] = "project"
            m["files"][key] = entry
    if isinstance(planner, Planner):
        for h in HOSTS:
            # Retain earlier hub folders on disk. Check only the version the kit uses.
            here = fwd(planner.tracker_dir(h)) + "/"
            if any(k.startswith(here) for k in m["files"]):
                prefix = fwd(profile.kit_dir(h)) + "/tracker-"
                for k in [k for k in m["files"] if k.startswith(prefix) and not k.startswith(here)]:
                    del m["files"][k]
    if data["kind"] == "migrate":
        m["projects"][data["project"]] = {"version": kit.version, "when": when, "originals": {
            a.target: {"sha": a.extra["original_sha"], "archive": a.extra["archive"]} for a in planner.actions if "original_sha" in a.extra}}


def archived_copies(text):
    """Return the word-for-word copies an archive holds: the body of each fenced block the migration wrote."""
    out = []
    for m in re.finditer(r"(?m)^(`{3,})text\n", text):
        run = m.group(1)
        end = text.find("\n" + run + "\n", m.end() - 1)
        if end == -1 and text.endswith("\n" + run):
            end = len(text) - len(run) - 1
        if end != -1:
            out.append(text[m.end():end + 1])
    return out


def cmd_verify(args, kit, out):
    profile = make_profile(args)
    m = load_manifest(profile.builder)
    if not m:
        out("No manifest at %s, so there is nothing to check against. Run plan and apply first." % fwd(profile.builder / MANIFEST))
        return EXIT_REFUSED
    if args.folder:
        return verify_project(project_folder(args.folder), m, kit, out)
    problems, ok = [], 0
    # Kit texts are judged by the same check the hub and the session start run, so the three always agree.
    report = run_check(profile, kit) or {"items": [], "total": 0}
    for it in report["items"]:
        problems.append("%s: %s (%s). Review it in the kit hub, or run `install.py repair %s accept|approved|kit`." % (
            it["change"].capitalize(), it["key"], it["title"], it["id"]))
    ok += report["total"] - len(report["items"])
    for path, rec in sorted(m.get("files", {}).items()):
        if not isinstance(rec, dict) or (rec.get("kind") in MANAGED and rec.get("host") in HOSTS) or rec.get("form") in ("list", "project"):
            continue
        if is_cache_file(path):
            continue
        data = read_bytes(path)
        if data is None:
            problems.append("Missing: %s (the plan installed it, and it is gone)." % path)
        elif rec.get("form") == "settings":
            try:
                json.loads(data.decode("utf-8"))
                ok += 1
            except ValueError:
                problems.append("Not valid JSON any more: %s." % path)
        elif rec.get("form") == "config":
            ok += 1
        elif sha(data) != rec["sha256"]:
            problems.append("Changed since it was installed: %s." % path)
        else:
            ok += 1
    for h in HOSTS:
        entry = profile.entry(h)
        side = profile.entry_dir(h) / ENTRY_SIDE
        target = side if side.is_file() else entry
        if fwd(target) not in m.get("files", {}):
            continue
        text = read_text(target) or ""
        if not PERSONALIZE_RE.search(text):
            problems.append("%s has no preferences block." % fwd(target))
        ver = VERSION_RE.search(text)
        if not ver or ver.group(1) != m.get("kit_version"):
            problems.append("%s does not name Kit version %s." % (fwd(target), m.get("kit_version")))
        d = profile.entry_dir(h)
        if not (d / "builder-protocol.md").is_file():
            problems.append("No builder-protocol.md beside %s." % fwd(target))
        packs = list((d / "builder-languages").glob("*.md")) if (d / "builder-languages").is_dir() else []
        if len(packs) < len(kit.packs):
            problems.append("builder-languages beside %s holds %d packs, not %d." % (fwd(target), len(packs), len(kit.packs)))
        faces = list((d / "builder-interface").glob("*.md")) if (d / "builder-interface").is_dir() else []
        if len(faces) < len(kit.packs):
            problems.append("builder-interface beside %s holds %d files, not %d." % (fwd(target), len(faces), len(kit.packs)))
        for pack in packs:
            if pack_has_interface(read_text(pack) or ""):
                problems.append("%s still holds the hub's interface texts." % fwd(pack))
        for sk in sorted(profile.skills_dir(h).glob("*/SKILL.md")) if profile.skills_dir(h).is_dir() else []:
            if fwd(sk) not in m["files"]:
                continue
            head = re.match(r"(?s)^---\n(.*?)\n---", (read_text(sk) or "").replace("\r\n", "\n"))
            if not head or not re.search(r"(?m)^name: \S", head.group(1)) or not re.search(r"(?m)^description: \S", head.group(1)):
                problems.append("%s has no name or description in its front matter." % fwd(sk))
    sc = m.get("shortcut")
    remake = installer_command(profile.home, "shortcut")
    if isinstance(sc, dict) and sc.get("path"):
        if os.path.lexists(sc["path"]):
            ok += 1
        elif not place_refused(sc["path"]):
            # A folder the system keeps from this program, such as the macOS Desktop, cannot be checked from here.
            problems.append("The Kit hub shortcut is missing: %s. Make it again with `%s`." % (sc["path"], remake))
    lr = m.get("launcher")
    launch = load_launch_module(kit.tracker / "kit_hub_launch.py") if kit and kit.tracker else None
    if isinstance(lr, dict) and lr.get("path") and launch is not None:
        text = read_text(lr["path"])
        started = launch.target(text) if text is not None else None
        if text is None:
            problems.append("The Kit hub launcher is missing: %s, so the shortcut cannot open the hub. Make it again with "
                            "`%s`." % (lr["path"], remake))
        elif not started or not Path(started[0]).is_file():
            problems.append("The Kit hub launcher %s starts %s, which is not installed, so the shortcut cannot open the "
                            "hub. Point it at the installed kit hub with `%s`." % (
                                lr["path"], started[0] if started else "nothing", remake))
        else:
            ok += 1
    for p in problems:
        out(p)
    if problems:
        out("%d file(s) match, %d problem(s). A changed kit text may be your own edit: accept it, or put back the "
            "approved version or the kit's text. Nothing was changed." % (ok, len(problems)))
        return EXIT_DIFFERS
    out("All %d installed files match what you approved (kit %s, last %s on %s)." % (
        ok, m.get("kit_version"), m.get("last", {}).get("action"), m.get("last", {}).get("when")))
    return EXIT_OK


def verify_project(root, m, kit, out):
    rec = m.get("projects", {}).get(fwd(root))
    if not rec:
        out("The manifest has no move of %s on record." % fwd(root))
        return EXIT_REFUSED
    problems = []
    inside = [Path(p) for p in list((rec.get("originals") or {}).keys()) +
              [i.get("archive", "") for i in (rec.get("originals") or {}).values()] + list(m.get("files", {}))
              if p and fwd(p).startswith(fwd(root) + "/")]
    refuse_links(root, inside)
    st, docs = status_files(root, kit)
    text = read_text(st) if st else ""
    if not text or not re.search(r"(?m)^## ", text):
        problems.append("No status record in %s." % fwd(root))
    lost = []
    for orig_path, info in sorted((rec.get("originals") or {}).items()):
        copies = archived_copies(read_text(info.get("archive", "")) or "")
        if info.get("sha") not in {sha(c) for c in copies}:
            lost.append("The archive %s has no word-for-word copy of the original %s." % (info.get("archive"), orig_path))
    for path, frec in sorted(m.get("files", {}).items()):
        if not path.startswith(fwd(root) + "/"):
            continue
        data = read_bytes(path)
        if data is None:
            problems.append("Missing: %s." % path)
        elif sha(data) != frec["sha256"]:
            problems.append("Changed since the move: %s (it may be newer work, which is fine)." % path)
    for p in problems + lost:
        out(p)
    if problems or lost:
        return EXIT_DIFFERS
    out("The move of %s checks out: every record and archive copy is as the plan wrote it." % fwd(root))
    return EXIT_OK


def plan_list_entry(mp, profile, kit):
    """Add the moved project to the projects list when the list exists and does not name its folder yet, so the kit
    hub shows it. A copy is left out: its first session decides whether it keeps the original's identity."""
    target = profile.projects_list
    text = read_text(target)
    folder = fwd(mp.root)
    if text is None or mp.copy_of or ("- Folder: %s" % folder) in text:
        return
    st, _d = status_files(mp.root, kit)
    info = describe_project(mp.root, read_text(st) or "", kit)
    entry = "## %s\n- Folder: %s\n- About: %s\n- Works with: none\n- Status: %s (%s)\n" % (
        info["id"] or "%s-%s" % (mp.root.name, mp.today), folder, info["about"] or "not described yet",
        info["status"] or "not described yet", mp.today)
    new = text.rstrip("\n") + "\n\n" + entry
    act = Action("merge", target, "", "", "Adds the project to the list of your projects, which the kit hub shows.",
                 udiff(text, new, "projects.md"), {"kit": {target: new.encode("utf-8")}})
    act.id = "a%d" % (len(mp.actions) + 1)
    mp.actions.append(act)


def cmd_migrate(args, kit, out):
    profile = make_profile(args)
    root = project_folder(args.folder)
    mp = MigrationPlanner(kit, root, today_of(args), args.copy_of, args.default_plan).run()
    plan_list_entry(mp, profile, kit)
    mp.options = {"copy_of": fwd(mp.copy_of) if mp.copy_of else None, "default_plan": args.default_plan}
    data = plan_data(mp, "migrate", profile, None, None, project=fwd(root))
    write_plan(profile.builder, data)
    summarise_plan(data, out)
    return EXIT_OK


def cmd_check(args, kit, out):
    """Compare the kit texts with their approved versions; exit 0 when they match or nothing is recorded, 3 otherwise.

    It never stops anything: an error is one line and exit 0, so a session that runs it carries on."""
    try:
        profile = make_profile(args)
        report = run_check(profile, kit)
    except Exception as exc:  # noqa: BLE001
        out("Builder Kit integrity check skipped: %s." % (str(exc) or exc.__class__.__name__))
        return EXIT_OK
    if report is None:
        if not args.line:
            out("No record of approved texts yet (%s), so nothing was checked." % short_path(profile, profile.builder / MANIFEST))
        return EXIT_OK
    if args.line:
        line = report_line(profile, report)
        if line:
            out(line)
        return EXIT_DIFFERS if report["items"] else EXIT_OK
    for it in report["items"]:
        out("%s  %s: %s (%s)" % (it["id"], it["change"], short_path(profile, it["file"]), it["title"]))
    if report["items"]:
        out("%d of %d kit texts changed outside the hub and the kit's routines. Nothing was repaired. For each, run "
            "`install.py repair <id> accept` in your own terminal (keep it), `approved` (restore the last approved "
            "version) or `kit` (restore the kit's text), or choose in the kit hub's change notice." % (len(report["items"]), report["total"]))
        return EXIT_DIFFERS
    out("All %d kit texts match what you approved." % report["total"])
    return EXIT_OK


OWNER_ONLY = ("Only the owner accepts a change to a kit text: in the kit hub's change notice, or by running this command "
              "in their own terminal and typing yes. Nothing was changed.")


def owner_confirms(question, out):
    """Return True only when a person at a terminal typed yes to question.

    An assistant runs commands without a terminal, so it cannot accept its own change or one it was asked to hide."""
    stdin = sys.stdin
    try:
        if stdin is None or not stdin.isatty():
            return False
    except (AttributeError, ValueError):
        return False
    out(question + " Type yes to confirm:")
    try:
        answer = stdin.readline()
    except (OSError, ValueError):
        return False
    return answer.strip().lower() == "yes"


def cmd_approve(args, kit, out):
    profile = make_profile(args)
    if not owner_confirms("Approve %s as it is now?" % args.file, out):
        raise Refused(OWNER_ONLY)
    key = approve_file(profile, kit, args.file, "assistant edit" if args.by == "assistant" else "hub edit")
    run_check(profile, kit)
    out("Approved: %s, as changed at your request." % short_path(profile, key))
    return EXIT_OK


def cmd_repair(args, kit, out):
    profile = make_profile(args)
    # A restore puts back a text the owner approved or the kit's own and keeps a backup, so it stays open to the assistant.
    if args.choice == "accept":
        item = find_item(profile, kit, args.item)
        if not owner_confirms("Accept the change to %s as its approved version?" % short_path(profile, item["key"]), out):
            raise Refused(OWNER_ONLY)
    out(repair(profile, kit, args.item, args.choice))
    return EXIT_OK


def _host_arg(word):
    host = host_from_word(word)
    if host is None:
        raise Refused("%s is not an assistant the kit knows. It knows %s." % (word, ", ".join(HOST_LABEL[h] for h in HOSTS)))
    return host


def cmd_detect(args, kit, out):
    found = detect_host(make_profile(args), _host_arg(args.host))
    label = HOST_LABEL[found["host"]]
    if found["installed"]:
        out("%s is installed (found by its %s). Program: %s. Settings folder: %s." % (
            label, {"location": "recorded location", "path": "command on the PATH", "folder": "install folder",
                    "settings": "settings folder", "app": "app"}[found["found_by"]], found["command"] or "not found",
            found["settings_dir"]))
    else:
        down = found["download"]
        out("%s was not found on this computer. Install it from %s with: %s. If it is installed elsewhere, run "
            "`install.py locate %s <folder or program>`." % (label, down["page"], down["command"], found["host"]))
    return EXIT_OK


def cmd_locate(args, kit, out):
    got = set_host_location(make_profile(args), _host_arg(args.host), args.path)
    out("Recorded %s's %s: %s." % (HOST_LABEL[got["host"]], "program" if got["kind"] == "command" else "settings folder", got["path"]))
    return EXIT_OK


def owner_picks(act, out):
    """Return the choice a person at a terminal typed for one planned action (empty for the recommended one), or None
    without a terminal. A word that is not a choice asks again."""
    stdin = sys.stdin
    try:
        if stdin is None or not stdin.isatty():
            return None
    except (AttributeError, ValueError):
        return None
    rec = act.get("recommend") or act["choices"][0]
    out("%s: %s" % (act["target"], act["reason"]))
    while True:
        out("Type %s, or press Enter for %s:" % (", ".join(act["choices"]), rec))
        try:
            line = stdin.readline()
        except (OSError, ValueError):
            return None
        if not line:
            return None
        word = line.strip().lower() or rec
        if word in act["choices"]:
            return word


def cmd_enable(args, kit, out):
    profile, host = make_profile(args), _host_arg(args.host)
    done = enable_host(profile, kit, host, today=today_of(args))
    if done["asks"]:
        # Each choice is the owner's: an assistant runs this without a terminal, so it gets the list and a refusal.
        picked = {}
        for act in done["asks"]:
            word = owner_picks(act, out)
            if word is None:
                raise Refused("Turning %s on needs the owner's choice for: %s. Run this command in your own terminal, "
                              "or choose in the kit hub under Settings, Assistants. Nothing was changed." % (
                                  HOST_LABEL[host], "; ".join("%s (%s, recommended %s)" % (
                                      a["target"], " or ".join(a["choices"]), a.get("recommend") or a["choices"][0])
                                      for a in done["asks"])))
            picked[act["target"]] = word
        done = enable_host(profile, kit, host, today=today_of(args), choices=picked)
        if done["asks"]:
            raise Refused("The plan changed while you chose, so nothing was changed. Run the command again.")
    out(done["summary"])
    for target, choice in sorted(done["choices"].items()):
        out("Chose %s for %s." % (choice, target))
    return EXIT_OK


def cmd_disable(args, kit, out):
    host = _host_arg(args.host)
    if not args.yes:
        raise Refused("Turning %s off removes every kit text it has (a backup is kept). Run it again with --yes to go "
                      "ahead." % HOST_LABEL[host])
    done = disable_host(make_profile(args), kit, host, keep_yours=not args.remove_yours)
    out(done["summary"])
    for note in done["notes"]:
        out(note)
    return EXIT_OK


def main(argv=None, out=None):
    out = out or (lambda s: print(s))
    ap = argparse.ArgumentParser(prog="install.py", description="Install, update and check the Builder Kit through a plan.")
    ap.add_argument("--home", help="the home folder to install into (default: yours, or BUILDER_KIT_HOME)")
    ap.add_argument("--claude-dir", help="Claude Code's folder (default ~/.claude, or CLAUDE_CONFIG_DIR)")
    ap.add_argument("--codex-dir", help="Codex's folder (default ~/.codex, or CODEX_HOME)")
    ap.add_argument("--gemini-dir", help="Antigravity CLI's folder (default ~/.gemini)")
    ap.add_argument("--grok-dir", help="Grok Build's folder (default ~/.grok, or GROK_HOME)")
    ap.add_argument("--cursor-dir", help="the Grok Build desktop app's settings folder (default ~/.cursor)")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("answers", help="write the answers file with defaults")
    s.add_argument("--answers", help="where to write it (default ~/.builder/install-answers.md)")
    s.add_argument("--force", action="store_true", help="start it again from the defaults")
    s = sub.add_parser("plan", help="write the plan from the answers; writes nothing else")
    s.add_argument("--answers", help="the answers file (default ~/.builder/install-answers.md)")
    s = sub.add_parser("choose", help="record a choice for one conflict")
    s.add_argument("id")
    s.add_argument("choice", choices=["mine", "kit", "merge"])
    sub.add_parser("apply", help="back up, then write exactly what the plan lists")
    s = sub.add_parser("verify", help="check installed files, or one migrated project")
    s.add_argument("folder", nargs="?")
    sub.add_parser("shortcut", help="make the Kit hub shortcut again from the installed kit hub: on the desktop when "
                   "the system allows it, else where it lists your apps")
    s = sub.add_parser("migrate", help="plan the move of one project's records to the current format")
    s.add_argument("folder")
    s.add_argument("--copy-of", help="the original project, when this folder is a copy of it")
    s.add_argument("--default-plan", help="a plan for the tasks that name none")
    s = sub.add_parser("check", help="compare the kit texts with their approved versions and write the integrity report")
    s.add_argument("--line", action="store_true", help="print only the one line a session starts with, or nothing")
    s = sub.add_parser("approve", help="the owner approves a kit text as it is now; asks for yes in a terminal")
    s.add_argument("file")
    s.add_argument("--by", choices=["assistant", "hub"], default="assistant", help="who made the change (default assistant)")
    s = sub.add_parser("repair", help="carry out the owner's choice on a reported change")
    s.add_argument("item", help="the change's id from `check`, or its file")
    s.add_argument("choice", choices=list(REPAIRS))
    s = sub.add_parser("detect", help="say whether an assistant is installed, and where to get it when it is not")
    s.add_argument("host")
    s = sub.add_parser("locate", help="record where an assistant is installed: its program or its settings folder")
    s.add_argument("host")
    s.add_argument("path")
    s = sub.add_parser("enable", help="turn one assistant on: install everything the kit gives it")
    s.add_argument("host")
    s = sub.add_parser("disable", help="turn one assistant off: remove every kit text it has, with a backup")
    s.add_argument("host")
    s.add_argument("--yes", action="store_true", help="go ahead; without it the command only says what it would do")
    s.add_argument("--remove-yours", action="store_true", help="also remove your own skills and paragraphs")
    args = ap.parse_args(argv)
    if not args.cmd:
        ap.print_help()
        return EXIT_USAGE
    try:
        kit = Kit(Path(__file__).resolve().parent)
    except Refused as e:
        if args.cmd != "check":
            out("Refused: %s" % e)
            return EXIT_REFUSED
        kit = None
    try:
        return {"answers": cmd_answers, "plan": cmd_plan, "choose": cmd_choose, "apply": cmd_apply,
                "verify": cmd_verify, "migrate": cmd_migrate, "check": cmd_check, "approve": cmd_approve,
                "repair": cmd_repair, "detect": cmd_detect, "locate": cmd_locate, "enable": cmd_enable,
                "disable": cmd_disable, "shortcut": cmd_shortcut}[args.cmd](args, kit, out)
    except Refused as e:
        out("Refused: %s" % e)
        return EXIT_REFUSED


# BEGIN EARLIER RELEASES (written by release/earlier_releases.py from the kit's Git history; do not edit by hand)
EARLIER = json.loads(
    "{\"files\":{\"0029fcda74bf\":\"3.0.1\",\"002f6ec2dbd7\":\"3.0.0\",\"0054324a3c18\":\"3.0.0\",\"0061ca6fc1fa\":\"3.0.0\",\"00879d3"
    "d3b34\":\"3.0.1\",\"008ee718d248\":\"3.0.0\",\"0094edec591c\":\"3.0.0\",\"00a5dced2f76\":\"3.0.1\",\"00ae92cc8dc3\":\"3.0.0\",\"01"
    "b09f7d59ab\":\"3.0.0\",\"01d3f7763015\":\"3.0.0\",\"01f7b0213dd7\":\"3.0.0\",\"01fcdb539cf2\":\"3.0.0\",\"020b91b5900c\":\"3.0.0"
    "\",\"02952d4238b8\":\"1.4\",\"02a3aec82ac5\":\"3.0.0\",\"02ceaca20169\":\"3.0.0\",\"02cfc50ea430\":\"3.0.0\",\"02fa756dd228\":\"3."
    "0.0\",\"0345ed2acf28\":\"3.0.0\",\"0378ea372ca1\":\"3.0.1\",\"03cec2ccb21b\":\"3.0.0\",\"03cf6ba59b35\":\"3.0.0\",\"03d59b9c6166"
    "\":\"3.0.1\",\"03e17c5aac93\":\"3.0.0\",\"041475c921d0\":\"3.0.0\",\"0417aa665708\":\"3.0.1\",\"041ee433711e\":\"3.0.0\",\"04258fe"
    "b0a6d\":\"3.0.0\",\"045669e2f74a\":\"3.0.0\",\"04b9b41db456\":\"3.0.0\",\"04ec9a6907f6\":\"3.0.0\",\"04f4fddb175a\":\"3.0.0\",\"04"
    "fe5ce08261\":\"3.0.0\",\"05058c03ae0b\":\"3.0.0\",\"052f462cbd33\":\"3.0.0\",\"0542157bc4a1\":\"3.0.0\",\"05752b6b0589\":\"3.0.0"
    "\",\"057bfe169358\":\"3.0.0\",\"05da2f5f6bc8\":\"3.0.0\",\"05fed326982f\":\"3.0.0\",\"0611bf87beb1\":\"3.0.0\",\"0623a4dcfe83\":\""
    "3.0.0\",\"066499da3f34\":\"3.0.0\",\"069fccddd36e\":\"3.0.0\",\"06aa9e995259\":\"3.0.0\",\"06fbcd3043c0\":\"3.0.0\",\"06fc2bfef6"
    "c9\":\"2.0.1\",\"07019fca5640\":\"3.0.0\",\"0715150111e2\":\"3.0.0\",\"0752a76b0f14\":\"3.0.0\",\"07813dbcdfae\":\"3.0.0\",\"078b7"
    "b553166\":\"3.0.0\",\"07d2ed362a26\":\"3.0.0\",\"07e4a15de403\":\"3.0.0\",\"07ed2e28a493\":\"3.0.0\",\"07ee42fff88c\":\"3.0.0\",\""
    "081edded8e5a\":\"3.0.1\",\"085c0cac1934\":\"3.0.0\",\"087d11a53311\":\"3.0.0\",\"08c33fa25993\":\"3.0.0\",\"08c92c3bfbc1\":\"3.0"
    ".0\",\"0938da05f3a2\":\"3.0.0\",\"0941bf4e02f4\":\"3.0.0\",\"095622350325\":\"3.0.0\",\"09849b504917\":\"3.0.0\",\"09b20bed7f14\""
    ":\"3.0.0\",\"09eb89384ff7\":\"3.0.0\",\"09f89196867b\":\"3.0.0\",\"09fdc2b68acb\":\"3.0.0\",\"0a212f261bb9\":\"3.0.0\",\"0a3a0128"
    "5365\":\"3.0.0\",\"0a461d8240da\":\"3.0.0\",\"0a4f076d4fa0\":\"3.0.0\",\"0a50a56db8f2\":\"3.0.0\",\"0a630a7ac543\":\"3.0.0\",\"0ab"
    "7fec7799a\":\"3.0.0\",\"0ad40bd05765\":\"3.0.0\",\"0adac6270052\":\"3.0.0\",\"0b2920852393\":\"3.0.0\",\"0b2bde4c6f47\":\"3.0.0\""
    ",\"0b5693295ff1\":\"3.0.0\",\"0b682f90e240\":\"3.0.1\",\"0b7be6869ab0\":\"3.0.0\",\"0b893ad6221d\":\"3.0.0\",\"0b89d8f39f6b\":\"3"
    ".0.1\",\"0be76903302a\":\"3.0.0\",\"0c55894f3f4e\":\"3.0.0\",\"0cdb16f7e2b6\":\"3.0.1\",\"0d3b1dd0a167\":\"3.0.0\",\"0d48b1cb3cb"
    "b\":\"3.0.0\",\"0d4ddeec330b\":\"3.0.0\",\"0dd26f22da05\":\"3.0.0\",\"0e137c106a74\":\"3.0.0\",\"0e5a0ee6148a\":\"3.0.0\",\"0e6703"
    "a6e9c2\":\"3.0.0\",\"0e95080df606\":\"3.0.0\",\"0e9c989139d4\":\"3.0.0\",\"0ea43c8e1fd6\":\"3.0.0\",\"0eaf116cd3f3\":\"3.0.0\",\"0"
    "ec36d3639e2\":\"3.0.0\",\"0ed1901762af\":\"3.0.0\",\"0f27e9cbc2aa\":\"3.0.0\",\"0f454d60067c\":\"3.0.0\",\"0f5a4ae291df\":\"3.0."
    "0\",\"0ff9aec799ce\":\"3.0.0\",\"100b61cdfcfd\":\"3.0.0\",\"104bbe5a3718\":\"3.0.1\",\"1063a5c86afa\":\"3.0.0\",\"108a13470efd\":"
    "\"3.0.0\",\"10a631a304cb\":\"3.0.0\",\"10b0b9f792a7\":\"3.0.0\",\"10c7a2460d3b\":\"3.0.0\",\"10d7ab8d87a2\":\"3.0.0\",\"11317de7c"
    "b8f\":\"3.0.0\",\"1135c37419bf\":\"3.0.0\",\"1152c7b80f15\":\"3.0.0\",\"118d8b5f7285\":\"3.0.1\",\"11f8a9ba3523\":\"3.0.0\",\"1233"
    "91b2726a\":\"3.0.0\",\"128b7db49bdd\":\"3.0.0\",\"12cd7f2e715d\":\"3.0.0\",\"12d8852dedd1\":\"3.0.0\",\"13022e802282\":\"3.0.0\","
    "\"1302e0622870\":\"3.0.0\",\"1329351c00dc\":\"3.0.0\",\"1329776c84bd\":\"3.0.0\",\"137ffba4a84e\":\"3.0.0\",\"13843ea41bd3\":\"3."
    "0.0\",\"13c98ab48d06\":\"3.0.0\",\"14386a3e73e5\":\"1.4\",\"146093b7e245\":\"2.1.0\",\"146b33e34f69\":\"3.0.0\",\"1485eda3cc2c\":"
    "\"3.0.0\",\"1494cccd18b6\":\"3.0.0\",\"14c79dc6a565\":\"2.3.0\",\"14ebac4146c6\":\"3.0.0\",\"14faa3c65d0b\":\"3.0.0\",\"14fe7064e"
    "026\":\"3.0.0\",\"15056597f81e\":\"3.0.0\",\"152ff99f183d\":\"3.0.0\",\"154dd500fc08\":\"3.0.0\",\"156324d193ff\":\"3.0.0\",\"15c1"
    "3c47c345\":\"3.0.0\",\"15c59bc0e52b\":\"3.0.0\",\"15de7ec1db8e\":\"3.0.0\",\"16001dec89e4\":\"3.0.0\",\"161a2ae5bc1c\":\"3.0.0\","
    "\"161b54458226\":\"3.0.1\",\"162cea7c70c6\":\"3.0.0\",\"1631b3798a30\":\"3.0.1\",\"172eb3c97da7\":\"2.1.0\",\"1741b67be0c8\":\"3."
    "0.0\",\"17cecc671fd0\":\"3.0.1\",\"1820c98fc36f\":\"3.0.0\",\"183a75c4fea8\":\"3.0.0\",\"191ac7e258ff\":\"3.0.0\",\"191ae7a6380c"
    "\":\"3.0.0\",\"192313f12ae6\":\"3.0.0\",\"19df07218c3c\":\"3.0.0\",\"19e7d611e9c8\":\"3.0.0\",\"19f405c093bb\":\"3.0.0\",\"1a07b27"
    "f664e\":\"3.0.0\",\"1a0c09b88af4\":\"3.0.0\",\"1a2a1a3cf927\":\"3.0.0\",\"1a59597e863e\":\"3.0.0\",\"1a806f8ad846\":\"3.0.0\",\"1a"
    "826cb01fc8\":\"3.0.0\",\"1aaed16206c6\":\"3.0.1\",\"1ab79c05bcf9\":\"3.0.0\",\"1acbca1fafeb\":\"3.0.0\",\"1b12f0e4492f\":\"3.0.0"
    "\",\"1b4bdbb4b1e5\":\"3.0.0\",\"1b71a42d933e\":\"2.1.0\",\"1b7949f0f040\":\"3.0.0\",\"1b9bff551c22\":\"3.0.0\",\"1bca79fdf6b7\":\""
    "3.0.0\",\"1bddba105549\":\"3.0.0\",\"1bf82e26d4ca\":\"3.0.0\",\"1c3b26f16b86\":\"3.0.1\",\"1c4a73835980\":\"3.0.1\",\"1c4a98464b"
    "ef\":\"3.0.0\",\"1c4b1b80a661\":\"3.0.0\",\"1c58fd4d10e8\":\"3.0.0\",\"1c8ce096bddc\":\"3.0.0\",\"1c99785fcd2c\":\"3.0.0\",\"1cf25"
    "43aa126\":\"3.0.0\",\"1d202c0e8abc\":\"3.0.0\",\"1d36452a55c7\":\"3.0.0\",\"1d6b3fe96f15\":\"3.0.0\",\"1d7af8a5bd2b\":\"3.0.0\",\""
    "1d87713ee725\":\"3.0.0\",\"1dbc69ca4836\":\"3.0.0\",\"1e0225ec45bd\":\"3.0.0\",\"1e185094365e\":\"3.0.0\",\"1e1c1ce948d4\":\"3.0"
    ".0\",\"1e45afbbd30d\":\"3.0.0\",\"1e6a72733894\":\"3.0.0\",\"1f7e7fc17ad1\":\"3.0.0\",\"1fd824333cb1\":\"3.0.0\",\"1fdb39056be9\""
    ":\"3.0.0\",\"1fdead52b23e\":\"2.0.1\",\"1fe9bc7db811\":\"3.0.0\",\"1fea6daad622\":\"3.0.0\",\"203a27b537df\":\"3.0.0\",\"20829bfa"
    "c4db\":\"3.0.0\",\"20b1119ce4cc\":\"3.0.1\",\"20b75007ecdc\":\"3.0.0\",\"20bc43c532e4\":\"3.0.0\",\"20c577b45863\":\"3.0.0\",\"20d"
    "bbe65ed1a\":\"3.0.0\",\"212b06985079\":\"3.0.0\",\"2147db6cb5a3\":\"3.0.0\",\"21a8dfa3266b\":\"3.0.0\",\"220cff1e2299\":\"3.0.0\""
    ",\"2212af7b492a\":\"3.0.0\",\"222dbcb735d8\":\"3.0.1\",\"2231d1e19dc6\":\"3.0.0\",\"224b2989803d\":\"3.0.0\",\"232c1291c1dc\":\"3"
    ".0.0\",\"2355e21e7908\":\"3.0.1\",\"23a7fdcdbfb6\":\"3.0.0\",\"23e6d13d63ed\":\"3.0.0\",\"24322af195d2\":\"3.0.0\",\"24487a4d351"
    "5\":\"3.0.0\",\"2463c23ba8cd\":\"3.0.0\",\"2466fdeaf63c\":\"3.0.0\",\"24748305a748\":\"3.0.0\",\"24799d0bc900\":\"3.0.0\",\"2487fd"
    "d37a65\":\"3.0.0\",\"24f5de9a13a7\":\"3.0.0\",\"253ba7a3ad57\":\"3.0.0\",\"2542089a1e37\":\"3.0.1\",\"254ff263b529\":\"3.0.0\",\"2"
    "55adb3f0c58\":\"3.0.0\",\"25669bbf3dad\":\"3.0.0\",\"2588359bfaa8\":\"3.0.0\",\"2592007d8b15\":\"3.0.0\",\"25f5bbc62541\":\"3.0."
    "0\",\"2626ac6b3647\":\"3.0.0\",\"26387949aa1b\":\"3.0.0\",\"269c06456329\":\"3.0.0\",\"26b242155b2d\":\"3.0.0\",\"26c56ddd5f34\":"
    "\"3.0.0\",\"26f0e3c31612\":\"3.0.0\",\"26fa48cf578a\":\"3.0.1\",\"270455a22f4a\":\"3.0.0\",\"2711133dab56\":\"3.0.0\",\"272240880"
    "d39\":\"3.0.0\",\"274616a9c1c9\":\"3.0.0\",\"27638cf5280d\":\"3.0.0\",\"277d0e82351b\":\"3.0.0\",\"27a09c259860\":\"3.0.0\",\"27c5"
    "1bd49253\":\"3.0.0\",\"27d0890d7468\":\"3.0.0\",\"280bb0f682b8\":\"2.3.1\",\"2845db37c7f3\":\"3.0.0\",\"286d3e5507e3\":\"3.0.0\","
    "\"287277630461\":\"3.0.0\",\"28da47840317\":\"3.0.0\",\"2933b16f1292\":\"3.0.0\",\"29668a6ecb31\":\"3.0.0\",\"29a29885226a\":\"3."
    "0.0\",\"2a11d6783c0c\":\"3.0.0\",\"2a2f4aad71c9\":\"3.0.0\",\"2a49d98213b4\":\"3.0.0\",\"2a4eb11e7de0\":\"3.0.0\",\"2a507d065b15"
    "\":\"3.0.0\",\"2a6456eb5cb8\":\"3.0.0\",\"2a6c64d2723a\":\"3.0.0\",\"2aa5f02988e4\":\"3.0.0\",\"2acf0d1b13b5\":\"3.0.0\",\"2ad951d"
    "2e596\":\"3.0.0\",\"2adc7184ae9f\":\"3.0.0\",\"2af28a3c9e8d\":\"3.0.0\",\"2af7aaad94d8\":\"3.0.0\",\"2b022ab58454\":\"3.0.0\",\"2b"
    "6110b37f8b\":\"3.0.1\",\"2c540698c46f\":\"3.0.0\",\"2cb2f9eeceb5\":\"3.0.0\",\"2d12dbcc14f2\":\"3.0.0\",\"2d17e6726d6c\":\"3.0.0"
    "\",\"2d1fbacbb854\":\"3.0.0\",\"2d336088cbec\":\"3.0.1\",\"2d89c9e9d8ac\":\"2.1.1\",\"2e13855fe394\":\"3.0.0\",\"2e1e4d420d15\":\""
    "3.0.0\",\"2e2fbc563272\":\"3.0.0\",\"2e3799f6d239\":\"2.1.0\",\"2e55897663d1\":\"3.0.0\",\"2e7cca19e76c\":\"3.0.0\",\"2ea2efce83"
    "c0\":\"3.0.0\",\"2f95e452760d\":\"3.0.0\",\"2f9c5e730763\":\"2.1.0\",\"2ff448567650\":\"3.0.0\",\"2ff826201320\":\"3.0.0\",\"3003f"
    "0a14e6c\":\"3.0.0\",\"301704ef7a48\":\"3.0.0\",\"302e466ea684\":\"3.0.0\",\"30a9cc5725f3\":\"2.3.0\",\"30b0d42fb8bb\":\"3.0.0\",\""
    "30ce027d5252\":\"3.0.0\",\"30d3467cccb2\":\"3.0.0\",\"30e2e46e4b3e\":\"3.0.0\",\"31437bab2b9d\":\"3.0.0\",\"31512cbe3a3f\":\"3.0"
    ".0\",\"3167154009ce\":\"2.2.0\",\"3175ec5aaf92\":\"3.0.1\",\"31944e67a8e0\":\"3.0.0\",\"31c26749dd9e\":\"3.0.0\",\"3228da97d7b7\""
    ":\"3.0.0\",\"326ffff2ad15\":\"3.0.0\",\"32a62f01ffa4\":\"3.0.0\",\"32bf509c66a0\":\"3.0.0\",\"32ecdd92538f\":\"3.0.0\",\"32f39750"
    "591b\":\"3.0.1\",\"331577cabee8\":\"3.0.0\",\"331670187346\":\"3.0.0\",\"33344473a115\":\"3.0.0\",\"33470dfcc470\":\"3.0.0\",\"335"
    "6e603f2e1\":\"3.0.0\",\"335cbb7c9881\":\"3.0.1\",\"33ca94a67942\":\"3.0.0\",\"33ecfaac1b4f\":\"3.0.0\",\"3406daa36c08\":\"3.0.0\""
    ",\"342a71a9b2ef\":\"3.0.1\",\"347e72aa34e3\":\"3.0.0\",\"34db5146fe9d\":\"3.0.0\",\"34e9568f3a10\":\"3.0.0\",\"34f9c20a0d1c\":\"3"
    ".0.0\",\"34fd56b78169\":\"3.0.0\",\"35004f509f5e\":\"3.0.1\",\"35349657886a\":\"3.0.1\",\"3540d0d92dbc\":\"3.0.0\",\"354ed4bdc32"
    "a\":\"3.0.0\",\"3571fe0c5218\":\"3.0.0\",\"3578a037e1cb\":\"3.0.0\",\"359396f0bdf4\":\"3.0.0\",\"35e0cf8626c4\":\"3.0.1\",\"36133d"
    "785df4\":\"3.0.0\",\"36389a7ecf5a\":\"3.0.0\",\"3652f1326d87\":\"3.0.0\",\"3665dff7fbf6\":\"2.1.0\",\"36a05b8d8130\":\"3.0.0\",\"3"
    "6b345fd9877\":\"3.0.0\",\"3736383f97e7\":\"3.0.1\",\"373a3fa54f54\":\"3.0.0\",\"373b097696a2\":\"3.0.1\",\"37ad5f47e117\":\"3.0."
    "0\",\"37b4de9c955e\":\"3.0.0\",\"37bc9b27e95c\":\"3.0.0\",\"37d1c6944bdd\":\"3.0.0\",\"38ac2c9cc3dc\":\"3.0.0\",\"38b8a9948291\":"
    "\"3.0.0\",\"38c6e01bfe28\":\"3.0.0\",\"392ae8d4fa52\":\"3.0.0\",\"399791e77d00\":\"3.0.0\",\"39a67c76f6fc\":\"3.0.0\",\"39da57f11"
    "f5e\":\"3.0.0\",\"3a24e81a3939\":\"3.0.0\",\"3a6665878414\":\"3.0.0\",\"3a673691629f\":\"3.0.0\",\"3aa174260c31\":\"3.0.0\",\"3aaf"
    "1141a146\":\"3.0.0\",\"3ac13ef1cb85\":\"3.0.0\",\"3b015ceaf4a2\":\"3.0.0\",\"3b10b216ddfd\":\"3.0.0\",\"3ba572154efe\":\"3.0.0\","
    "\"3be4255cb1c9\":\"3.0.1\",\"3bec60bbf4c4\":\"3.0.0\",\"3bf33ba258f2\":\"3.0.0\",\"3c024658e46a\":\"3.0.0\",\"3c4b0f038a6d\":\"3."
    "0.0\",\"3c71076c3f8c\":\"3.0.0\",\"3c74bda40fd3\":\"3.0.0\",\"3c809383e0f0\":\"3.0.0\",\"3c9c60f72999\":\"3.0.1\",\"3ca6c4fe15ba"
    "\":\"3.0.0\",\"3d1646a621b4\":\"3.0.0\",\"3d2d260f972e\":\"3.0.0\",\"3d387675b083\":\"3.0.0\",\"3d5f83e429b1\":\"3.0.0\",\"3d64a10"
    "2fc4d\":\"2.2.0\",\"3d6d497626e8\":\"3.0.0\",\"3d7183c97b18\":\"3.0.0\",\"3d8be828088b\":\"3.0.0\",\"3d9a0f287fc4\":\"2.1.0\",\"3d"
    "a7d46041ba\":\"2.1.0\",\"3dcbba8c60e6\":\"3.0.0\",\"3e1e76b514c0\":\"3.0.0\",\"3e4ca7242bdd\":\"3.0.0\",\"3e500c1e9c32\":\"3.0.1"
    "\",\"3ed5fde22376\":\"3.0.0\",\"3ee6820a03df\":\"3.0.0\",\"3f06619a05a7\":\"3.0.0\",\"3f1cfedf3490\":\"2.1.0\",\"3f2ee872b668\":\""
    "3.0.0\",\"3f4234a531b3\":\"3.0.0\",\"3f85fd3b5e41\":\"3.0.0\",\"3f95bd3fb38a\":\"3.0.0\",\"3f9db4c325f1\":\"3.0.0\",\"3fb8ec9fac"
    "d3\":\"3.0.0\",\"3fbbf20a0cd0\":\"3.0.0\",\"400586373938\":\"2.2.0\",\"400898dccd25\":\"3.0.0\",\"403763469091\":\"3.0.0\",\"405da"
    "47081fa\":\"3.0.0\",\"40610155ad02\":\"3.0.1\",\"40692aefdaa2\":\"3.0.0\",\"40a54ef02117\":\"2.0.1\",\"40b93e5db8b5\":\"2.1.0\",\""
    "40cf24c75237\":\"3.0.0\",\"40e2d0c5e9ed\":\"3.0.0\",\"40e541a8b860\":\"3.0.0\",\"410fe3fb8b19\":\"3.0.0\",\"4148ffb31c3a\":\"3.0"
    ".1\",\"417f4428f78a\":\"3.0.0\",\"418143f03349\":\"2.0.1\",\"41d396858612\":\"3.0.0\",\"4291d2d5e69d\":\"3.0.1\",\"42ca6f8d87f8\""
    ":\"3.0.0\",\"43393aa8e9bd\":\"1.4\",\"434f12edc233\":\"3.0.1\",\"4365ffaf7020\":\"3.0.0\",\"4391bcb7a623\":\"3.0.0\",\"43aea61987"
    "fd\":\"3.0.0\",\"43cc6338ffd1\":\"3.0.0\",\"43d77f2bcc16\":\"3.0.0\",\"440a84eb2bf6\":\"3.0.0\",\"443abbcc3683\":\"3.0.0\",\"4457a"
    "9ed8b6b\":\"2.0.1\",\"4473164a8e48\":\"3.0.0\",\"448e74f9e0b5\":\"3.0.0\",\"44a02ddc49b9\":\"3.0.0\",\"44b695cffa1d\":\"3.0.0\",\""
    "44ca61afaeff\":\"3.0.0\",\"450b3b492da8\":\"3.0.0\",\"4533f00dcc7b\":\"3.0.0\",\"454480427141\":\"3.0.0\",\"45aef3f73407\":\"3.0"
    ".0\",\"45bb82a68f26\":\"3.0.0\",\"45bf26e94980\":\"3.0.0\",\"460c22168139\":\"2.3.1\",\"4633b2c80ed3\":\"3.0.0\",\"4657158c43af\""
    ":\"3.0.0\",\"46602ad74e1f\":\"3.0.0\",\"4690f37ba0f8\":\"3.0.0\",\"46bcc888dd76\":\"3.0.0\",\"46d501dbf6ea\":\"3.0.0\",\"46d6e18b"
    "52df\":\"3.0.0\",\"47013a388418\":\"3.0.0\",\"472726b25901\":\"3.0.0\",\"47375e24701b\":\"3.0.0\",\"4743dfc93f9b\":\"3.0.0\",\"475"
    "b2e0a2575\":\"3.0.0\",\"476de8c0eefb\":\"3.0.0\",\"477a63c397d2\":\"3.0.1\",\"47978bbe539e\":\"3.0.0\",\"479944f9d912\":\"3.0.1\""
    ",\"479fb55d51dd\":\"3.0.0\",\"47ccefe2d243\":\"3.0.0\",\"47da8c45d2e2\":\"3.0.0\",\"47fcae4b4018\":\"3.0.0\",\"48297a853070\":\"1"
    ".4\",\"4829c6450958\":\"3.0.0\",\"4842059cbd01\":\"3.0.0\",\"486c205bd04f\":\"3.0.0\",\"48aa6ee7a449\":\"3.0.0\",\"491871f48de7\""
    ":\"3.0.0\",\"498bb33c25b8\":\"3.0.0\",\"49bfc3a2c804\":\"3.0.0\",\"49e78ea07344\":\"3.0.0\",\"4a06fe7a13e2\":\"3.0.0\",\"4a16261e"
    "534b\":\"3.0.0\",\"4a4c0168d442\":\"3.0.0\",\"4a8b27ce5994\":\"3.0.0\",\"4a9307d5cbdc\":\"3.0.0\",\"4a9b328467fa\":\"3.0.0\",\"4af"
    "55163df98\":\"3.0.0\",\"4b0189abf1fb\":\"2.0.1\",\"4b056dbfbcd6\":\"3.0.1\",\"4b14466625a1\":\"3.0.1\",\"4b15e77c71aa\":\"3.0.1\""
    ",\"4b5078980a18\":\"3.0.0\",\"4b5977676a12\":\"3.0.1\",\"4ba419320690\":\"3.0.0\",\"4beedcb4b116\":\"3.0.0\",\"4c1164c01470\":\"3"
    ".0.0\",\"4c1ecbea5deb\":\"3.0.0\",\"4c83632f10f4\":\"3.0.0\",\"4d05e53f2812\":\"3.0.0\",\"4d29fed37d49\":\"3.0.0\",\"4d58adf8d20"
    "e\":\"3.0.0\",\"4d9842db21a9\":\"3.0.0\",\"4dab9cb89619\":\"3.0.0\",\"4dfd5579ce84\":\"2.1.1\",\"4e0476f50f09\":\"2.0.1\",\"4e53c8"
    "63f9e3\":\"3.0.0\",\"4e5a02e1ba9f\":\"3.0.0\",\"4e79556ad338\":\"3.0.0\",\"4ea4ca1124da\":\"2.0.1\",\"4ea69af02e4e\":\"3.0.0\",\"4"
    "edbf71a90c5\":\"3.0.0\",\"4f48f598141b\":\"3.0.1\",\"4f73abad9c75\":\"3.0.0\",\"4fa16bd6d8a7\":\"3.0.0\",\"4fe15a2ed0b4\":\"3.0."
    "0\",\"4ff327daf27e\":\"3.0.0\",\"500d682a1106\":\"3.0.0\",\"50bca2456b02\":\"3.0.0\",\"50c46532becf\":\"3.0.0\",\"50df1006a491\":"
    "\"3.0.1\",\"515021243c4a\":\"3.0.0\",\"51a05c44f05d\":\"3.0.0\",\"51d9a0fa9388\":\"3.0.0\",\"51f789e4438b\":\"3.0.0\",\"51fa84a14"
    "e17\":\"3.0.0\",\"520c2aeebb21\":\"3.0.1\",\"5249b3d249c7\":\"3.0.0\",\"52571821656b\":\"3.0.0\",\"527d3513d17a\":\"3.0.0\",\"5290"
    "dac37037\":\"3.0.1\",\"529c25843bf1\":\"3.0.0\",\"52b71af88355\":\"3.0.0\",\"52c91462e91b\":\"3.0.0\",\"53bf3ad6792a\":\"3.0.0\","
    "\"53c1295dd7ac\":\"3.0.0\",\"53c304511106\":\"3.0.0\",\"544bcb60152c\":\"3.0.0\",\"5450cc9910af\":\"3.0.0\",\"54c224780200\":\"2."
    "0.1\",\"552f01b7cf3b\":\"3.0.0\",\"5537f10fbb40\":\"3.0.1\",\"5594de8b90fb\":\"2.0.1\",\"55cf345e2e10\":\"3.0.0\",\"55fb81d309a8"
    "\":\"3.0.0\",\"564393a280f5\":\"3.0.0\",\"564de67a280e\":\"3.0.1\",\"56cfc2eb00be\":\"3.0.0\",\"56e63aacbaca\":\"3.0.0\",\"56f6c4a"
    "af76b\":\"3.0.0\",\"57086c60db3c\":\"3.0.0\",\"570a8e6903d6\":\"3.0.0\",\"571d61d05acc\":\"3.0.0\",\"575305d7e508\":\"3.0.1\",\"57"
    "5866e7ca47\":\"3.0.0\",\"57a47dd60d2b\":\"3.0.0\",\"57ba846c5b5e\":\"3.0.0\",\"57dc0aa2e5c1\":\"3.0.0\",\"57f89034b7fa\":\"3.0.0"
    "\",\"5801b3048425\":\"3.0.0\",\"5812f327b3a2\":\"3.0.0\",\"5831ea58fb5f\":\"2.1.0\",\"587dda5f77e9\":\"3.0.0\",\"58cd5aa39330\":\""
    "3.0.0\",\"58cf0a2dff0a\":\"3.0.0\",\"58f07770290c\":\"3.0.0\",\"58f1155cddb6\":\"3.0.0\",\"5917e831a5bf\":\"3.0.0\",\"5930c6c5e1"
    "3c\":\"3.0.0\",\"59404fa75e1d\":\"3.0.0\",\"596c9ea7cd62\":\"3.0.0\",\"5993b78043fd\":\"3.0.1\",\"59a1cd1d56cf\":\"3.0.1\",\"59e27"
    "11db085\":\"3.0.0\",\"59ef53373e9a\":\"3.0.0\",\"5a1d3ad487f6\":\"3.0.0\",\"5a201e51d7d3\":\"3.0.0\",\"5a246a0c018b\":\"3.0.0\",\""
    "5a7842fe8323\":\"3.0.0\",\"5acd3db774b5\":\"3.0.0\",\"5ad3ec528c44\":\"3.0.0\",\"5afe6549acf8\":\"3.0.0\",\"5b44fe084877\":\"3.0"
    ".0\",\"5b6160f8efb7\":\"3.0.0\",\"5b7e1ac51cee\":\"3.0.0\",\"5b96f733d348\":\"3.0.1\",\"5ba326d89cd5\":\"3.0.0\",\"5bd08e6dbb17\""
    ":\"3.0.1\",\"5be98d7f5f4a\":\"3.0.0\",\"5c1c67ac9b73\":\"3.0.0\",\"5c3711f19b06\":\"3.0.0\",\"5c5407b66d4a\":\"3.0.0\",\"5c7042df"
    "2431\":\"3.0.0\",\"5ca275eb11d8\":\"3.0.0\",\"5cbbbfeb811d\":\"3.0.0\",\"5cbd924094c9\":\"3.0.0\",\"5cc3dc3735a1\":\"3.0.0\",\"5cd"
    "861ac9bca\":\"3.0.0\",\"5cff7d88f192\":\"3.0.0\",\"5d082c8050eb\":\"3.0.0\",\"5d59e7fc2fb0\":\"3.0.0\",\"5d8283d9d6e8\":\"3.0.0\""
    ",\"5d8c1aed0f3e\":\"3.0.0\",\"5d8de1d36706\":\"3.0.1\",\"5db229fefee7\":\"3.0.1\",\"5dd0030ba955\":\"3.0.0\",\"5dd0eaeb44d1\":\"3"
    ".0.0\",\"5df73c01de65\":\"2.1.1\",\"5e1d58234249\":\"3.0.0\",\"5e6d8be21ae5\":\"3.0.0\",\"5e831c97d8e3\":\"3.0.0\",\"5eaebedcf33"
    "f\":\"3.0.0\",\"5ecc786543d6\":\"3.0.0\",\"5ed65874b6cd\":\"3.0.0\",\"5f147b1c1e52\":\"3.0.0\",\"5f6226a711f4\":\"3.0.1\",\"5f7d09"
    "1bf551\":\"3.0.0\",\"5f9acb81dda4\":\"3.0.0\",\"5feac70aad15\":\"3.0.0\",\"60086f6fb5e8\":\"3.0.0\",\"60297c4101d5\":\"3.0.0\",\"6"
    "03a3037e871\":\"3.0.0\",\"60585d8d69b2\":\"1.4\",\"6070bc88c03f\":\"2.2.0\",\"607724a7eca0\":\"3.0.0\",\"607d2a94247c\":\"3.0.0\""
    ",\"6095c668df17\":\"3.0.0\",\"60f88e55d1e4\":\"3.0.0\",\"619c5987ff18\":\"3.0.0\",\"61f77ef44149\":\"3.0.0\",\"62029d15a9a2\":\"3"
    ".0.0\",\"6249b3bf5e8a\":\"3.0.0\",\"624a155cc4ca\":\"3.0.0\",\"62e35cdc4dfc\":\"3.0.0\",\"631c43640137\":\"3.0.1\",\"631c5d761e4"
    "d\":\"3.0.0\",\"6363d3e7860d\":\"3.0.0\",\"638834b64010\":\"2.3.0\",\"6391d42c8f7f\":\"3.0.0\",\"63b87ecc625c\":\"3.0.0\",\"63c352"
    "db4417\":\"3.0.0\",\"63e62153e0a6\":\"3.0.0\",\"63e93b4ec65f\":\"3.0.0\",\"640553b38683\":\"3.0.0\",\"6411437af8cb\":\"3.0.0\",\"6"
    "42ecd859bec\":\"3.0.0\",\"642f71f1822c\":\"3.0.0\",\"6456dc2570d4\":\"3.0.0\",\"6461f42bab37\":\"3.0.0\",\"64ce80c21113\":\"3.0."
    "0\",\"64e670d8439a\":\"3.0.0\",\"6502c3aaf44e\":\"3.0.0\",\"6503e2cc22fa\":\"3.0.1\",\"6505dfd2438e\":\"2.0.1\",\"652d09f46013\":"
    "\"3.0.0\",\"65cd6f569c9f\":\"3.0.0\",\"660221459542\":\"3.0.0\",\"660d886979d2\":\"3.0.0\",\"66190a4e586a\":\"3.0.0\",\"668497911"
    "5b6\":\"3.0.0\",\"66b0ee3fe7f8\":\"1.4\",\"66b5ae02ad37\":\"3.0.0\",\"66ddb8c3b5ec\":\"3.0.0\",\"6721884b171b\":\"3.0.0\",\"6749a2"
    "a33991\":\"3.0.0\",\"679b1dcc2bc0\":\"3.0.0\",\"679b8e460bd8\":\"3.0.0\",\"67eb4f529350\":\"3.0.0\",\"67eefa5c95f0\":\"3.0.0\",\"6"
    "7f5dddd3275\":\"3.0.0\",\"68123e0b2bb7\":\"3.0.0\",\"683a195468c2\":\"3.0.0\",\"6844f5c9be0d\":\"3.0.0\",\"689b8c62583c\":\"3.0."
    "0\",\"68b3dd9d8b85\":\"3.0.0\",\"68c93079244d\":\"3.0.0\",\"690d5c57bd3b\":\"3.0.1\",\"698ace9a9116\":\"3.0.0\",\"699f33111093\":"
    "\"3.0.0\",\"69df43e7af6e\":\"3.0.0\",\"6a01401d2db6\":\"3.0.0\",\"6a2a09e5ae34\":\"3.0.0\",\"6a380ce64524\":\"3.0.0\",\"6a6f72b23"
    "a27\":\"3.0.0\",\"6a771409e766\":\"3.0.0\",\"6a80fa9f4bdc\":\"3.0.0\",\"6a94829208ed\":\"3.0.0\",\"6ab2dfee0f29\":\"3.0.0\",\"6ab5"
    "5466f298\":\"3.0.0\",\"6acfd8bc2055\":\"3.0.0\",\"6b01bd5247b9\":\"3.0.0\",\"6b02eb5142a3\":\"2.3.0\",\"6b09133a2964\":\"3.0.0\","
    "\"6b0e0bd93d39\":\"3.0.0\",\"6b3fd016fd7b\":\"3.0.0\",\"6b4aee976383\":\"3.0.0\",\"6b9e790288b3\":\"3.0.0\",\"6ba7d047c03e\":\"3."
    "0.0\",\"6be4a5045517\":\"3.0.0\",\"6be8a636ddb3\":\"3.0.0\",\"6bf5bc352dd0\":\"3.0.0\",\"6bfd505f10cb\":\"3.0.0\",\"6c2d7d0fbec2"
    "\":\"3.0.0\",\"6c3db9258bd3\":\"3.0.0\",\"6cbc42c517cc\":\"3.0.0\",\"6cbee88281cd\":\"3.0.0\",\"6cd8d47ee2e2\":\"3.0.0\",\"6cd9150"
    "cc1ed\":\"3.0.0\",\"6cf6ec264bfc\":\"3.0.0\",\"6d322839b6f7\":\"3.0.0\",\"6d3269979432\":\"3.0.0\",\"6d8e0974f8f4\":\"3.0.0\",\"6d"
    "a82666ebaa\":\"3.0.0\",\"6db21cebdf79\":\"3.0.0\",\"6e0ac75eb40d\":\"3.0.0\",\"6e55e10b9db4\":\"3.0.0\",\"6e57cf889eca\":\"3.0.0"
    "\",\"6e752c4e2c0b\":\"3.0.0\",\"6edd11e27abd\":\"3.0.0\",\"6efaccbd0704\":\"3.0.0\",\"6f9f0083a9b4\":\"3.0.0\",\"6fad3ca42e6a\":\""
    "3.0.0\",\"6fb6b8c8b016\":\"3.0.1\",\"6fbefb51a023\":\"3.0.0\",\"70116f494ccc\":\"3.0.0\",\"703398a9abfd\":\"3.0.0\",\"703bb49e31"
    "70\":\"3.0.1\",\"706375e40ee0\":\"3.0.0\",\"70e80da76b3d\":\"3.0.0\",\"711234ea2160\":\"3.0.0\",\"711e6da4abc2\":\"3.0.0\",\"7143a"
    "6e088d8\":\"3.0.0\",\"71606075e3ed\":\"3.0.0\",\"7161848d3dde\":\"3.0.0\",\"717ebe096edd\":\"3.0.0\",\"719a5a3d4dd5\":\"3.0.0\",\""
    "71af03107d80\":\"3.0.1\",\"71b64e9dfb0c\":\"3.0.0\",\"71d3b42f0533\":\"3.0.0\",\"71e029621d04\":\"3.0.0\",\"71ebb61a7414\":\"3.0"
    ".0\",\"720dd3334e6e\":\"3.0.0\",\"722fda2828a9\":\"3.0.0\",\"7251143e2495\":\"3.0.0\",\"72a845e66fc6\":\"3.0.0\",\"72bc329869c2\""
    ":\"3.0.0\",\"72bdc484e83f\":\"3.0.0\",\"72d665c7b286\":\"3.0.0\",\"72fade756b91\":\"3.0.0\",\"730f9e55b2d9\":\"3.0.0\",\"731f182d"
    "5ecf\":\"3.0.0\",\"7355fd9f516e\":\"3.0.0\",\"736dbff2ed15\":\"3.0.1\",\"73a5c24adcb8\":\"3.0.1\",\"73c3bf785bba\":\"3.0.0\",\"73f"
    "24bf08d14\":\"3.0.0\",\"73f582adc8a6\":\"3.0.0\",\"7410e5f32658\":\"3.0.0\",\"748de7d1a866\":\"3.0.0\",\"74c32ea3feb8\":\"3.0.0\""
    ",\"74d5842307a5\":\"1.4\",\"74ffffe35c96\":\"3.0.0\",\"75ae26921a32\":\"3.0.0\",\"75c537ab3299\":\"3.0.0\",\"75cc563e0440\":\"3.0"
    ".0\",\"76201ba235a2\":\"2.3.0\",\"76204baba6f1\":\"3.0.0\",\"7621b6ff5731\":\"3.0.0\",\"7693e3ca5c71\":\"3.0.0\",\"76d2540ccc06\""
    ":\"3.0.0\",\"76d2beca698e\":\"3.0.0\",\"76dceaca1358\":\"3.0.0\",\"77079794ef78\":\"3.0.0\",\"775898e666dd\":\"3.0.0\",\"778a9274"
    "d184\":\"3.0.0\",\"77e84e57d60b\":\"3.0.1\",\"78038c9069ef\":\"3.0.0\",\"7820bdf05ffb\":\"3.0.1\",\"787472f8c64f\":\"3.0.0\",\"787"
    "a384f0091\":\"3.0.0\",\"78a3848f5ade\":\"3.0.0\",\"78a691797d2e\":\"3.0.0\",\"78ec1b377f8d\":\"3.0.0\",\"79228e919229\":\"3.0.0\""
    ",\"7960e099b68e\":\"3.0.0\",\"79ecb6c75636\":\"3.0.0\",\"79f7f3cf1140\":\"3.0.0\",\"7a131972b01b\":\"3.0.0\",\"7a2c1a0833a1\":\"3"
    ".0.0\",\"7a4c30b8b8c1\":\"3.0.0\",\"7a7321828644\":\"3.0.1\",\"7a9dc6c1a694\":\"3.0.0\",\"7ab452c2d76e\":\"3.0.0\",\"7b0045507aa"
    "5\":\"3.0.0\",\"7b457b62c429\":\"3.0.0\",\"7b51355274a9\":\"3.0.0\",\"7b561ac752e1\":\"2.0.1\",\"7b7574d1f9a3\":\"3.0.0\",\"7bb199"
    "f3cd61\":\"2.0.1\",\"7bfc88096814\":\"3.0.0\",\"7c14318113e1\":\"3.0.0\",\"7c2e4454c688\":\"3.0.0\",\"7c39c1404122\":\"3.0.0\",\"7"
    "c789ee216ae\":\"3.0.0\",\"7ca27f4fea97\":\"3.0.0\",\"7cd0f350fb3d\":\"3.0.0\",\"7cde0be1d952\":\"3.0.0\",\"7ce70cc0a939\":\"3.0."
    "0\",\"7cf27582a5f3\":\"2.3.1\",\"7d374c7ee5d0\":\"3.0.0\",\"7d3d351d84fe\":\"3.0.1\",\"7d478074f0a4\":\"3.0.0\",\"7d50ad5dbbb0\":"
    "\"3.0.0\",\"7d6c42f29adc\":\"3.0.1\",\"7da49ef913b5\":\"3.0.1\",\"7dc07600bf55\":\"3.0.0\",\"7e0db49d7238\":\"2.0.1\",\"7e3ec8542"
    "4ae\":\"3.0.0\",\"7e55d5aa8415\":\"3.0.0\",\"7e59db72bd40\":\"3.0.0\",\"7e65f644c9b5\":\"3.0.1\",\"7e90b08f2c59\":\"3.0.0\",\"7e97"
    "50b8e2d7\":\"3.0.0\",\"7eb64cec8fdd\":\"3.0.0\",\"7ee2d2a53a21\":\"3.0.0\",\"7ee679ad887a\":\"3.0.0\",\"7f184369d3cf\":\"3.0.0\","
    "\"7f3fea94c7b0\":\"3.0.1\",\"7f5251462225\":\"3.0.0\",\"7f59a516559d\":\"3.0.0\",\"7fc78b78241b\":\"3.0.0\",\"7fe4a3886e88\":\"3."
    "0.0\",\"7ff63ef02efc\":\"3.0.0\",\"80250d5b4afb\":\"1.4\",\"802e0ba4e178\":\"3.0.0\",\"80468fce6ef1\":\"3.0.0\",\"8054c49d26b1\":"
    "\"3.0.0\",\"80afc3523d9d\":\"3.0.0\",\"80e26697f21e\":\"1.4\",\"80e76163a333\":\"3.0.0\",\"80f42a9f547f\":\"3.0.0\",\"80f732098af"
    "6\":\"3.0.0\",\"811d73e40994\":\"3.0.0\",\"8135898b68ae\":\"3.0.0\",\"813f3d2f8a88\":\"3.0.0\",\"81877662374b\":\"3.0.0\",\"81cd95"
    "590000\":\"3.0.0\",\"81d3baa584f6\":\"3.0.0\",\"81e610ab6b05\":\"3.0.0\",\"82ac6e09589b\":\"3.0.0\",\"82f351bf986a\":\"3.0.0\",\"8"
    "31670069ce9\":\"3.0.0\",\"83193bbc8501\":\"3.0.0\",\"832788139dc9\":\"3.0.0\",\"8339251bb8ad\":\"3.0.0\",\"83752cdfe799\":\"3.0."
    "0\",\"83a8eed27981\":\"2.3.0\",\"83b6489dfaf5\":\"2.1.0\",\"84008437c5b0\":\"3.0.0\",\"8439588b7553\":\"3.0.0\",\"84511dddcdcc\":"
    "\"3.0.0\",\"84ab3d426db6\":\"1.4\",\"84b4a33493b2\":\"3.0.0\",\"84eddc326fbd\":\"3.0.0\",\"8533ef447219\":\"2.0.1\",\"858dc7b455b"
    "b\":\"3.0.0\",\"859a9bf55875\":\"3.0.0\",\"8628c7ecf383\":\"3.0.0\",\"862dfd351e3e\":\"3.0.0\",\"86552b2c4883\":\"3.0.0\",\"86676d"
    "9c50cf\":\"3.0.0\",\"866b09b73ac8\":\"3.0.0\",\"866b63b0a3c7\":\"3.0.0\",\"86d3280ef636\":\"3.0.0\",\"873494e34a56\":\"3.0.0\",\"8"
    "73e482b91ea\":\"3.0.0\",\"8752fa597a21\":\"3.0.0\",\"87615fc4dec4\":\"3.0.0\",\"876b8084eba8\":\"3.0.0\",\"87a719808412\":\"3.0."
    "0\",\"87ab709b33ff\":\"3.0.1\",\"889b13d52c50\":\"3.0.0\",\"88d0a3545aea\":\"3.0.0\",\"88ff665793ab\":\"3.0.0\",\"894bb244983a\":"
    "\"3.0.0\",\"89634e6c58d1\":\"3.0.0\",\"896e6a6bcc27\":\"3.0.0\",\"897b2f8331f0\":\"3.0.0\",\"899c3b4bdce3\":\"3.0.0\",\"89bfbe7c3"
    "59d\":\"3.0.0\",\"89efd6f3c41c\":\"3.0.0\",\"89fad7c2c241\":\"3.0.0\",\"8a38ee061694\":\"3.0.0\",\"8a78602d8178\":\"3.0.0\",\"8a93"
    "c3f59f4f\":\"3.0.0\",\"8afafd3b08e9\":\"3.0.1\",\"8b0bf493318f\":\"3.0.0\",\"8b1b165189ee\":\"3.0.0\",\"8b1c48ba9093\":\"3.0.0\","
    "\"8b2e38540aa8\":\"3.0.0\",\"8b465040ffb3\":\"3.0.0\",\"8b996ccf9fff\":\"3.0.0\",\"8bc255cb5013\":\"3.0.0\",\"8c2bcde10f28\":\"3."
    "0.0\",\"8c2e334a84c8\":\"3.0.0\",\"8c4fb2ac9c6e\":\"3.0.0\",\"8c662f83088f\":\"2.0.1\",\"8c66bd352973\":\"2.2.0\",\"8c8a1725b56c"
    "\":\"3.0.0\",\"8c8a3493e441\":\"3.0.0\",\"8c8e3a174edd\":\"3.0.0\",\"8ccca1d71ba6\":\"3.0.0\",\"8d588f410783\":\"3.0.0\",\"8d69157"
    "ad224\":\"3.0.0\",\"8d7937780e48\":\"3.0.0\",\"8d9410814689\":\"3.0.0\",\"8da2f46c285c\":\"3.0.0\",\"8dd63489f473\":\"3.0.0\",\"8e"
    "07e998109c\":\"3.0.0\",\"8e1751a0696a\":\"3.0.1\",\"8e262ea18db9\":\"3.0.0\",\"8e76554b01fd\":\"3.0.0\",\"8e77b6495861\":\"3.0.0"
    "\",\"8e8da29a4d02\":\"3.0.0\",\"8e9a4caa12c8\":\"3.0.0\",\"8f3477beaaf4\":\"3.0.0\",\"8f3b51fb5c87\":\"3.0.1\",\"8f7a75d0619d\":\""
    "3.0.0\",\"8fb9a85b0739\":\"3.0.0\",\"8fd53004b42e\":\"3.0.0\",\"8fd89a225973\":\"3.0.0\",\"8fffd25198d8\":\"2.1.0\",\"9009a9f481"
    "f8\":\"3.0.0\",\"905f6987472f\":\"3.0.0\",\"9095d62c9ed2\":\"3.0.0\",\"90ac45c920c0\":\"3.0.1\",\"90e8c0ba00e1\":\"3.0.0\",\"913ed"
    "0eb558f\":\"3.0.0\",\"9193e81c9dee\":\"3.0.0\",\"91e3d692489c\":\"2.2.0\",\"91e810b5ce54\":\"3.0.0\",\"926fd5a51476\":\"3.0.0\",\""
    "9275ef8b22a2\":\"3.0.0\",\"927b116d60f0\":\"3.0.0\",\"92ca8be00258\":\"3.0.0\",\"92e36911e2ba\":\"3.0.0\",\"92fcf1700a7b\":\"3.0"
    ".0\",\"9304e2cc65d3\":\"3.0.0\",\"93111574a8c3\":\"3.0.0\",\"933abd2d3267\":\"3.0.0\",\"9382816af578\":\"3.0.0\",\"9384828f0961\""
    ":\"3.0.0\",\"9391b61fbc7c\":\"3.0.0\",\"93cd4cf55121\":\"2.1.0\",\"93eaee86a730\":\"3.0.0\",\"9421b73781ed\":\"3.0.0\",\"9425e0ba"
    "c137\":\"3.0.0\",\"9444b681882f\":\"3.0.0\",\"94754742a1b3\":\"3.0.0\",\"947ef7e2eb49\":\"3.0.0\",\"94a26afe0e46\":\"1.4\",\"94afe"
    "d3d1a7b\":\"3.0.0\",\"94b11a395343\":\"3.0.0\",\"94b7103b2c37\":\"3.0.0\",\"94c5c444b582\":\"3.0.0\",\"94cb2d6f0891\":\"3.0.0\",\""
    "95200ee9685c\":\"3.0.1\",\"959d853dd202\":\"3.0.0\",\"95c8e73904b0\":\"3.0.0\",\"96232ebc7b12\":\"3.0.0\",\"968afaf3353e\":\"3.0"
    ".0\",\"96b654d01b09\":\"3.0.0\",\"96bdedc3db9f\":\"3.0.0\",\"970641780ca0\":\"3.0.0\",\"9716502e06f6\":\"3.0.1\",\"971d199f813a\""
    ":\"3.0.0\",\"973cf848813c\":\"3.0.0\",\"9756fc42e683\":\"3.0.1\",\"9757f7df8c51\":\"3.0.1\",\"97a52293598e\":\"3.0.0\",\"97a98237"
    "3ad5\":\"3.0.0\",\"97c97d2ae8f3\":\"3.0.0\",\"97d026bca8a9\":\"3.0.0\",\"97ecb9fd351d\":\"2.3.0\",\"9878db78f1d6\":\"3.0.0\",\"98c"
    "2ec1f2334\":\"3.0.0\",\"98f26c028345\":\"3.0.0\",\"992951bdcf18\":\"3.0.0\",\"9954a3f98893\":\"3.0.0\",\"996c4da0826a\":\"3.0.0\""
    ",\"99f79133c7d8\":\"3.0.0\",\"99fbb0363e6f\":\"3.0.0\",\"9a2a67013b87\":\"3.0.0\",\"9a367d307e0f\":\"3.0.0\",\"9aa10044849b\":\"3"
    ".0.0\",\"9ac1e6336cb3\":\"3.0.0\",\"9aeb56ab3008\":\"3.0.0\",\"9aff60806b85\":\"3.0.0\",\"9b1c19806014\":\"3.0.0\",\"9b44d1ef005"
    "d\":\"3.0.0\",\"9b6d786991bf\":\"3.0.0\",\"9b82b7ab41ec\":\"3.0.0\",\"9b8b96c29942\":\"3.0.0\",\"9b8eccefc838\":\"3.0.0\",\"9bb57d"
    "dd1012\":\"3.0.0\",\"9bd0e797151d\":\"3.0.1\",\"9bdd972fdb42\":\"3.0.0\",\"9be051d0427e\":\"3.0.0\",\"9c799032ddd8\":\"3.0.0\",\"9"
    "c9508264d5a\":\"3.0.0\",\"9ce57d1a88a7\":\"2.3.1\",\"9d47fccf6d62\":\"3.0.0\",\"9d635c63997b\":\"3.0.0\",\"9d89ce6980a2\":\"3.0."
    "1\",\"9d914e220426\":\"3.0.0\",\"9dfdc14fd76a\":\"3.0.1\",\"9e2d9c3ade4a\":\"3.0.1\",\"9e3ae7925279\":\"3.0.0\",\"9e4505cc2151\":"
    "\"2.1.0\",\"9e4ee2c3a0ff\":\"3.0.1\",\"9e7be8d61ab3\":\"3.0.1\",\"9eee7d8bb826\":\"3.0.0\",\"9f11b206be99\":\"3.0.0\",\"9f145bb16"
    "e75\":\"3.0.0\",\"9f2223d9f594\":\"3.0.0\",\"9f278a453e98\":\"3.0.1\",\"9f985336d1e4\":\"3.0.0\",\"9f9d6365ff8d\":\"3.0.0\",\"9f9f"
    "ea0c0460\":\"3.0.0\",\"9fdbaf760627\":\"3.0.0\",\"9fdf3871875e\":\"3.0.0\",\"9fed38c1662c\":\"3.0.0\",\"a03e04cc2b1c\":\"3.0.0\","
    "\"a057b55788ea\":\"3.0.0\",\"a088b4543d13\":\"3.0.0\",\"a166df22d484\":\"3.0.0\",\"a17ee8d8f297\":\"3.0.0\",\"a1c69a903555\":\"3."
    "0.0\",\"a1e29da59748\":\"3.0.0\",\"a1f3acf4c0e1\":\"3.0.0\",\"a2407e3472de\":\"3.0.0\",\"a24e439c4f08\":\"3.0.0\",\"a2536cabbaec"
    "\":\"3.0.0\",\"a26f993e1944\":\"3.0.0\",\"a2913c3c5876\":\"3.0.0\",\"a2ba41eb69b3\":\"3.0.0\",\"a2d374a4e3c7\":\"3.0.0\",\"a2e77f0"
    "3f548\":\"3.0.0\",\"a2f0f82013f1\":\"3.0.0\",\"a314276d0cad\":\"3.0.1\",\"a34e25475555\":\"3.0.0\",\"a35fca6fbb21\":\"3.0.0\",\"a3"
    "93b343d895\":\"3.0.0\",\"a3a486210e88\":\"3.0.0\",\"a3c6092b8b62\":\"3.0.0\",\"a3c9bda994c7\":\"3.0.0\",\"a42036e5b8dc\":\"3.0.0"
    "\",\"a445835b9351\":\"3.0.0\",\"a473262ea81f\":\"3.0.1\",\"a48871ff5634\":\"3.0.0\",\"a5293388fc5b\":\"2.1.0\",\"a52f0795ec71\":\""
    "3.0.0\",\"a530708f277c\":\"3.0.0\",\"a53614a4ad04\":\"3.0.0\",\"a53b88ba7c2b\":\"3.0.0\",\"a53f181238f6\":\"3.0.0\",\"a5756e0fe6"
    "78\":\"3.0.0\",\"a58263da536e\":\"3.0.0\",\"a5940970dab5\":\"3.0.0\",\"a5cc3f7c8b34\":\"3.0.0\",\"a5cfe0e9f7b9\":\"3.0.1\",\"a5edd"
    "fcbf99f\":\"1.4\",\"a6343ff33a7b\":\"3.0.0\",\"a682c915f7fc\":\"2.3.0\",\"a68743e04307\":\"3.0.0\",\"a697c967c41d\":\"3.0.0\",\"a6"
    "abaed4ae4b\":\"3.0.0\",\"a6b1af3b1e3e\":\"3.0.0\",\"a6b91cc7f13e\":\"3.0.0\",\"a6c90d2376cd\":\"3.0.0\",\"a6da2ec2ec1d\":\"3.0.0"
    "\",\"a76574162924\":\"3.0.0\",\"a782b411c860\":\"3.0.0\",\"a7abc504f161\":\"3.0.0\",\"a857d7fc223f\":\"3.0.0\",\"a865fa577213\":\""
    "2.2.0\",\"a86ab171d595\":\"3.0.0\",\"a873b699bdc3\":\"3.0.0\",\"a8d6cd75b0ff\":\"3.0.0\",\"a8df2ad6b2ec\":\"3.0.0\",\"a9154f93b6"
    "c0\":\"3.0.0\",\"a927216f7575\":\"3.0.0\",\"a94dae26291a\":\"3.0.0\",\"a95465da3dec\":\"2.1.0\",\"a9659f4af84b\":\"3.0.0\",\"a97e5"
    "5cf90e7\":\"3.0.0\",\"a9b8685dd91a\":\"2.0.1\",\"a9cad79e0a02\":\"3.0.0\",\"a9edfe6d4369\":\"3.0.0\",\"aa08fb9fb9df\":\"3.0.0\",\""
    "aa254e8a6471\":\"3.0.0\",\"aa30324c810d\":\"3.0.0\",\"aa5272b48b88\":\"3.0.0\",\"aa7540320da1\":\"3.0.0\",\"aaaf5ac884e9\":\"3.0"
    ".0\",\"aad382db2f89\":\"3.0.0\",\"aad75fad600e\":\"3.0.0\",\"aae61b5851bb\":\"3.0.0\",\"aaf237c50e51\":\"3.0.0\",\"ab120000ffb0\""
    ":\"3.0.0\",\"ab1a90398c7c\":\"3.0.0\",\"ab491a0bb4cc\":\"3.0.0\",\"ab86343e9ae5\":\"3.0.0\",\"ab98762d2c0f\":\"3.0.0\",\"ac3edbbe"
    "6193\":\"3.0.0\",\"ac541a57fb7e\":\"3.0.0\",\"ac7c120dde07\":\"3.0.0\",\"ac8ceebfc5d2\":\"3.0.0\",\"ac9bcf3af0c6\":\"3.0.0\",\"acb"
    "5a5805611\":\"3.0.0\",\"acf0e2d2617f\":\"3.0.0\",\"ad7d9ce3df36\":\"3.0.0\",\"ad854abdec66\":\"3.0.0\",\"ad89db3a0a03\":\"3.0.0\""
    ",\"adf41659fea6\":\"3.0.0\",\"ae09b065b91e\":\"3.0.1\",\"ae41d8a02dad\":\"3.0.0\",\"aebef84414f9\":\"3.0.1\",\"aec5914c26d7\":\"2"
    ".3.0\",\"aee95ab5ed16\":\"3.0.0\",\"aefe27cceaa1\":\"3.0.0\",\"af3b9b73fa6f\":\"3.0.0\",\"af68a1fe38a2\":\"3.0.0\",\"af6b3135994"
    "f\":\"2.0.1\",\"af7db3bf14ce\":\"3.0.0\",\"afa7eea64a10\":\"3.0.0\",\"b023c6acd994\":\"3.0.0\",\"b02a13b0ed0c\":\"3.0.0\",\"b03099"
    "677e1f\":\"3.0.0\",\"b037e02d2e37\":\"3.0.0\",\"b0466d24c134\":\"3.0.0\",\"b065bc030d7e\":\"3.0.0\",\"b08cd6e87a34\":\"3.0.0\",\"b"
    "08f9cf7c333\":\"3.0.0\",\"b0cd26cfd5d3\":\"3.0.0\",\"b106f9347836\":\"3.0.0\",\"b111b81548dd\":\"3.0.0\",\"b1303762d9be\":\"3.0."
    "0\",\"b149a52e0fa0\":\"3.0.0\",\"b161f53a0855\":\"3.0.1\",\"b166a36fc5e0\":\"3.0.0\",\"b1a0f13959ba\":\"3.0.0\",\"b1abb54a87d9\":"
    "\"3.0.0\",\"b1ae9c1c8185\":\"3.0.0\",\"b1d5d3a422cb\":\"3.0.1\",\"b224b5af8a42\":\"3.0.0\",\"b2332774dff8\":\"3.0.0\",\"b25d4b26a"
    "880\":\"3.0.1\",\"b2ddfb4a63ca\":\"3.0.1\",\"b2e96141b5fe\":\"3.0.0\",\"b3323613858b\":\"3.0.0\",\"b34bdbebcee2\":\"3.0.0\",\"b37e"
    "1b818e91\":\"3.0.0\",\"b38a2cba69b3\":\"3.0.0\",\"b3aec3bdb274\":\"3.0.0\",\"b43143df7a8d\":\"3.0.0\",\"b43ea5f2bcde\":\"3.0.0\","
    "\"b4610a90a603\":\"3.0.0\",\"b468a44b8de8\":\"3.0.0\",\"b4a7d500eba7\":\"3.0.0\",\"b4adbf8550ad\":\"2.0.1\",\"b4eea428ee15\":\"3."
    "0.0\",\"b51fc9d96911\":\"3.0.0\",\"b543caa3d518\":\"3.0.0\",\"b561b722025d\":\"3.0.0\",\"b56b079bef47\":\"3.0.0\",\"b5941504664b"
    "\":\"3.0.1\",\"b5954599076e\":\"3.0.0\",\"b5c7d12f2691\":\"3.0.0\",\"b5cb1efea8e0\":\"3.0.1\",\"b5d3fdf7f7df\":\"3.0.1\",\"b5d9c08"
    "a7080\":\"3.0.0\",\"b5e0feaabfed\":\"3.0.0\",\"b5e2912db4ee\":\"3.0.0\",\"b61b0b32795e\":\"3.0.0\",\"b625e3d4997d\":\"3.0.0\",\"b6"
    "41a322afbd\":\"3.0.0\",\"b64501f1d090\":\"3.0.0\",\"b65deeec9bd3\":\"2.1.1\",\"b65e0676a897\":\"3.0.0\",\"b70b37aa795d\":\"3.0.0"
    "\",\"b72f4b45946b\":\"3.0.0\",\"b77c559a7f87\":\"3.0.0\",\"b792bb3f31cd\":\"3.0.0\",\"b7a7d5aae62d\":\"3.0.0\",\"b7efe713c01a\":\""
    "3.0.0\",\"b7f55098625e\":\"3.0.0\",\"b809a9c06aa6\":\"3.0.0\",\"b858d127f4f8\":\"2.0.1\",\"b85d57b4330a\":\"3.0.0\",\"b882bb13f9"
    "f6\":\"3.0.0\",\"b89dd7e34d2e\":\"3.0.0\",\"b8fce85afff7\":\"3.0.0\",\"b91417c7a43b\":\"3.0.0\",\"b96c29e622af\":\"3.0.0\",\"b970d"
    "2c66031\":\"3.0.0\",\"b98600ea4098\":\"3.0.0\",\"b9a52ef9b5f4\":\"3.0.0\",\"b9be5822095c\":\"3.0.0\",\"b9cf20ec988c\":\"3.0.0\",\""
    "b9f80d3d0e0f\":\"3.0.0\",\"ba9d2ad7a096\":\"3.0.0\",\"baf4e69a3161\":\"3.0.0\",\"bb25121fc759\":\"3.0.0\",\"bbe5520213aa\":\"3.0"
    ".0\",\"bc033b0648f0\":\"3.0.0\",\"bc1514e3fa9d\":\"3.0.0\",\"bc292d2be349\":\"3.0.1\",\"bc40469c3bc2\":\"3.0.0\",\"bcbafea112e3\""
    ":\"3.0.0\",\"bcd171edff00\":\"3.0.0\",\"bcda8cade724\":\"3.0.0\",\"bcde33b957e9\":\"3.0.0\",\"bced0fba8f13\":\"2.0.1\",\"bd14fe3c"
    "4c61\":\"3.0.0\",\"bd51e8b35552\":\"3.0.0\",\"bd62ae8a8702\":\"2.0.1\",\"bd6f226fbf26\":\"3.0.0\",\"bd7d8cc2286e\":\"2.0.1\",\"bda"
    "55e7b3fc1\":\"3.0.0\",\"bda5e725fe00\":\"3.0.0\",\"bdb56c11c37e\":\"3.0.0\",\"bdec52115e22\":\"3.0.0\",\"bdeff74f47e1\":\"3.0.0\""
    ",\"be28d78c84c7\":\"3.0.0\",\"be422deba473\":\"3.0.0\",\"be6f140af99a\":\"3.0.0\",\"be83d897eae9\":\"3.0.0\",\"be94f8424090\":\"3"
    ".0.0\",\"bea6a667733f\":\"3.0.0\",\"bed4a468b3dc\":\"3.0.0\",\"bf046c1d436f\":\"3.0.0\",\"bf4792596545\":\"3.0.0\",\"bf813c40528"
    "5\":\"3.0.0\",\"bf8c28a6e487\":\"3.0.0\",\"bfb24bb5711b\":\"3.0.0\",\"bfd7b9723d52\":\"3.0.1\",\"bfdfab87d11b\":\"3.0.0\",\"c037f6"
    "a117ea\":\"2.1.0\",\"c049ace52042\":\"3.0.0\",\"c0553822ee18\":\"3.0.0\",\"c064b272389c\":\"3.0.0\",\"c075480099ad\":\"3.0.0\",\"c"
    "081d2d7f2ec\":\"3.0.0\",\"c0bf2d575624\":\"3.0.0\",\"c0c176048ef3\":\"3.0.0\",\"c0c778e187bc\":\"3.0.0\",\"c19cb971ce6c\":\"3.0."
    "1\",\"c1bfd725497b\":\"3.0.0\",\"c1d661577bdf\":\"3.0.0\",\"c2346f800edd\":\"3.0.0\",\"c2492f1928f0\":\"2.2.0\",\"c24cbc323ce7\":"
    "\"3.0.0\",\"c2678591cd94\":\"1.4\",\"c2709e484909\":\"3.0.0\",\"c2805d64c4bd\":\"3.0.0\",\"c2cc1587a84d\":\"3.0.0\",\"c2eecbb91a2"
    "e\":\"3.0.0\",\"c371762b92d8\":\"3.0.0\",\"c37ba2094aad\":\"3.0.0\",\"c3862b3fb3db\":\"3.0.0\",\"c42845dfbd4b\":\"3.0.0\",\"c44f13"
    "645282\":\"3.0.0\",\"c46dd9fe0436\":\"3.0.0\",\"c4a9d51659f4\":\"3.0.0\",\"c4b85e501fbe\":\"3.0.1\",\"c4c3117bc2d5\":\"3.0.0\",\"c"
    "537419f47dc\":\"3.0.0\",\"c5568a4611a1\":\"3.0.0\",\"c5a0561d0043\":\"2.3.0\",\"c5e3d94cdb5e\":\"3.0.0\",\"c603fc8ea8c2\":\"3.0."
    "0\",\"c61199ca3eb7\":\"3.0.0\",\"c633d295d4c9\":\"1.4\",\"c63eb2cf06f5\":\"3.0.0\",\"c63feed9604c\":\"2.1.0\",\"c6dadf1295bd\":\"3"
    ".0.0\",\"c76c98786245\":\"3.0.0\",\"c793e72098cb\":\"3.0.0\",\"c7a0ecd12187\":\"3.0.0\",\"c7a3efdd7490\":\"3.0.1\",\"c8732e7d5a3"
    "1\":\"3.0.0\",\"c8766c357784\":\"3.0.0\",\"c8793226d867\":\"3.0.0\",\"c8e7f7fb55cd\":\"3.0.0\",\"c904e5139381\":\"3.0.1\",\"c95aaa"
    "45d827\":\"3.0.0\",\"c960d777398f\":\"3.0.1\",\"c96ddb10c3fa\":\"3.0.0\",\"c979c75bd5ee\":\"3.0.0\",\"c99815132bf4\":\"3.0.0\",\"c"
    "9a219e84c32\":\"2.1.1\",\"c9e7a989babe\":\"3.0.0\",\"ca4fd17c1616\":\"3.0.0\",\"ca778a40905a\":\"3.0.0\",\"cab1fecc4903\":\"3.0."
    "0\",\"caf220e72b33\":\"3.0.0\",\"caf6feb6e2c0\":\"3.0.0\",\"cb2485a635a9\":\"3.0.0\",\"cb91e8c6d196\":\"3.0.0\",\"cbb8502e18e1\":"
    "\"3.0.0\",\"cbe659159efa\":\"3.0.0\",\"cbf1bccab271\":\"3.0.0\",\"cc1584623d90\":\"3.0.0\",\"cc168b314d4b\":\"3.0.0\",\"cc86ff084"
    "d25\":\"3.0.0\",\"ccaed38ac047\":\"3.0.0\",\"ccb5cf0dcdf2\":\"3.0.0\",\"cd15539d71f7\":\"3.0.0\",\"cd31fd575394\":\"3.0.0\",\"cd66"
    "3dc3831a\":\"3.0.0\",\"cdae6dcf3c8a\":\"3.0.0\",\"ce31ee496dc3\":\"3.0.0\",\"ce3519cde004\":\"3.0.0\",\"ce5ec1474237\":\"3.0.0\","
    "\"ce7c1078090a\":\"2.0.1\",\"ce83c9975cdb\":\"3.0.0\",\"ceaccc6d797f\":\"3.0.0\",\"ceadb68e667c\":\"3.0.0\",\"ced4fa14176b\":\"3."
    "0.1\",\"cefe1c1a8dec\":\"3.0.0\",\"cfa58e928ab8\":\"3.0.0\",\"cfb9968b6096\":\"3.0.0\",\"cfcb33c5e0eb\":\"3.0.1\",\"cfd8055bb795"
    "\":\"3.0.1\",\"d0017f737421\":\"3.0.0\",\"d00ef0d7c821\":\"3.0.0\",\"d01635208adc\":\"3.0.0\",\"d01c82126249\":\"3.0.0\",\"d020400"
    "008f4\":\"3.0.0\",\"d06dbd45010f\":\"3.0.1\",\"d085e351d798\":\"2.2.0\",\"d08ad693b36c\":\"3.0.0\",\"d0e52edd36f9\":\"3.0.0\",\"d1"
    "2941c34670\":\"3.0.0\",\"d1375b7e6489\":\"3.0.0\",\"d16758fcbdca\":\"3.0.0\",\"d175807d8cda\":\"3.0.0\",\"d1e2bfdb20c6\":\"3.0.0"
    "\",\"d1f7a337e5ce\":\"2.1.1\",\"d2652d8be9ce\":\"3.0.0\",\"d299a53e8408\":\"3.0.0\",\"d29ca80c68aa\":\"2.2.0\",\"d2c6d9ee5c41\":\""
    "3.0.0\",\"d2c8b8b0d81a\":\"3.0.0\",\"d2eab5695476\":\"3.0.0\",\"d300f19815dd\":\"3.0.0\",\"d306a494d818\":\"3.0.0\",\"d31b6e0147"
    "0b\":\"2.1.0\",\"d32af6ab3d45\":\"2.3.0\",\"d345f4b9b060\":\"3.0.0\",\"d35c18424e0d\":\"3.0.0\",\"d392c3e746f0\":\"3.0.0\",\"d3b7c"
    "bba13a1\":\"3.0.0\",\"d3c7db948cbe\":\"3.0.0\",\"d41c5975fd01\":\"3.0.0\",\"d455a9623ad1\":\"3.0.0\",\"d4588ee25c09\":\"3.0.0\",\""
    "d4591e4be36e\":\"3.0.0\",\"d483449c959c\":\"3.0.0\",\"d486be799207\":\"2.3.0\",\"d48b61e20781\":\"3.0.0\",\"d4fadcadefef\":\"3.0"
    ".0\",\"d50cedd1ad40\":\"3.0.0\",\"d51fa80e9280\":\"3.0.0\",\"d52307ce3f12\":\"3.0.0\",\"d53ef3b320b5\":\"3.0.0\",\"d54fd0af4fc4\""
    ":\"3.0.0\",\"d5bf4fffe441\":\"3.0.0\",\"d6122ba35c88\":\"3.0.0\",\"d6768a81935b\":\"3.0.0\",\"d6983506e23b\":\"3.0.0\",\"d6a69bea"
    "bd65\":\"3.0.0\",\"d727b17dfd96\":\"3.0.0\",\"d73aee8ee0b1\":\"3.0.0\",\"d758c4c23012\":\"3.0.0\",\"d77265dff461\":\"3.0.0\",\"d77"
    "3c3d1c077\":\"2.3.1\",\"d7804d43c7d3\":\"3.0.0\",\"d7825648de92\":\"3.0.0\",\"d7981f202551\":\"3.0.0\",\"d82b2cb2c753\":\"3.0.0\""
    ",\"d830cdc8f57c\":\"3.0.0\",\"d8604dd66a22\":\"3.0.0\",\"d86ff763b1f9\":\"3.0.0\",\"d8824d3a43e9\":\"3.0.0\",\"d88b716dc4fe\":\"3"
    ".0.0\",\"d8d7e6d48dff\":\"3.0.0\",\"d8e334bd4b8d\":\"3.0.0\",\"d8f3050e461a\":\"3.0.0\",\"d90ff2b72ef6\":\"3.0.0\",\"d94dc7d229a"
    "0\":\"3.0.0\",\"d9c92a223812\":\"3.0.0\",\"da25ec0e8424\":\"3.0.0\",\"da738f45a3d3\":\"3.0.0\",\"da783fd03b24\":\"3.0.0\",\"da84e9"
    "820ee4\":\"3.0.0\",\"da8c4661d173\":\"3.0.0\",\"da9534bcece2\":\"3.0.0\",\"daadb1845088\":\"3.0.0\",\"dacdf983e346\":\"2.0.1\",\"d"
    "ad47c55a20f\":\"3.0.0\",\"db24d577b2fe\":\"3.0.0\",\"db3c50149586\":\"3.0.1\",\"dbb7e628dc10\":\"3.0.0\",\"dc512df93fab\":\"3.0."
    "0\",\"dc5a71213685\":\"3.0.0\",\"dc60dad1f7ac\":\"3.0.0\",\"dc6462453d07\":\"3.0.0\",\"dcb9c8d11cbb\":\"3.0.0\",\"dcbce1d28506\":"
    "\"3.0.0\",\"dcc3e5ffc754\":\"3.0.0\",\"dce6966da43a\":\"3.0.0\",\"dd1e7fbc4372\":\"3.0.0\",\"dd45088d33ec\":\"3.0.0\",\"dd458d0cb"
    "06b\":\"3.0.0\",\"dd5a91058c0e\":\"3.0.0\",\"dd8e7d2596cb\":\"3.0.0\",\"ddcf25c577b6\":\"3.0.0\",\"de51c0b6846c\":\"3.0.0\",\"de60"
    "0bcea481\":\"3.0.0\",\"de7c4ac939ad\":\"3.0.0\",\"de89571cb53f\":\"3.0.0\",\"de97a4cc519a\":\"3.0.0\",\"def881df4b8c\":\"3.0.0\","
    "\"df333ec5e563\":\"3.0.0\",\"df3ca4fde8bb\":\"3.0.0\",\"df40e6e139f8\":\"3.0.0\",\"df4914fba163\":\"3.0.0\",\"dfb66f674b0b\":\"3."
    "0.0\",\"dfea19ce3340\":\"3.0.0\",\"dfecbb90f4bc\":\"3.0.0\",\"e00f84965fc3\":\"3.0.0\",\"e058cd820894\":\"3.0.0\",\"e0653b6f0438"
    "\":\"3.0.0\",\"e08009ec58d8\":\"3.0.0\",\"e0991a9f6917\":\"3.0.0\",\"e0da0910279c\":\"3.0.0\",\"e10ace01b298\":\"3.0.0\",\"e1221a8"
    "13ee8\":\"3.0.0\",\"e1225f8bf864\":\"3.0.0\",\"e12c881646f2\":\"3.0.0\",\"e12e84275149\":\"3.0.0\",\"e13dc3ebd709\":\"3.0.0\",\"e1"
    "7846b54857\":\"3.0.0\",\"e1a37f88e2a6\":\"3.0.1\",\"e1c092a4b918\":\"3.0.0\",\"e1c8b0cb1222\":\"3.0.0\",\"e1e1e4fdead0\":\"3.0.0"
    "\",\"e207fd30a854\":\"3.0.0\",\"e25d1b4530f3\":\"3.0.0\",\"e27306f7797c\":\"3.0.0\",\"e2bdebe9336d\":\"3.0.0\",\"e2e13e2f046b\":\""
    "3.0.0\",\"e2f237943b01\":\"3.0.0\",\"e30567b7eb06\":\"3.0.0\",\"e334806ae4f8\":\"3.0.0\",\"e3860f4b77c4\":\"3.0.0\",\"e3bc3575c9"
    "f6\":\"3.0.0\",\"e3cb5d30f091\":\"3.0.0\",\"e40997b21200\":\"3.0.1\",\"e40cb6eb567d\":\"3.0.0\",\"e40f7742e6b7\":\"3.0.0\",\"e4352"
    "489dc13\":\"3.0.0\",\"e44c30700085\":\"3.0.0\",\"e4606705e325\":\"3.0.0\",\"e46e41d24375\":\"3.0.1\",\"e48e5d344431\":\"3.0.0\",\""
    "e4b31e269325\":\"3.0.0\",\"e4cac646f553\":\"3.0.0\",\"e4d776f4a459\":\"3.0.0\",\"e50e16b73099\":\"3.0.0\",\"e51e67623565\":\"3.0"
    ".0\",\"e55b14172abc\":\"3.0.0\",\"e57e1cd2d5e8\":\"3.0.0\",\"e580eca78fea\":\"3.0.0\",\"e5c80bf801d1\":\"3.0.0\",\"e6137a6c41f4\""
    ":\"3.0.0\",\"e62dfab3b28f\":\"3.0.0\",\"e6446709ea53\":\"3.0.0\",\"e67d9d1a46c6\":\"2.2.0\",\"e6a77939895c\":\"3.0.0\",\"e72988ce"
    "485e\":\"3.0.0\",\"e73d6a1a2e16\":\"3.0.0\",\"e77b7c29c44a\":\"3.0.0\",\"e77e9193c147\":\"3.0.1\",\"e81974a91a13\":\"3.0.0\",\"e81"
    "c8b7263df\":\"3.0.0\",\"e84ea267354c\":\"3.0.0\",\"e874c9ddd6ed\":\"3.0.0\",\"e88c46c0055c\":\"3.0.0\",\"e8c96e383ee4\":\"3.0.0\""
    ",\"e8cbbe3f16bc\":\"3.0.0\",\"e8f6d5ac3376\":\"3.0.0\",\"e91eb53d4279\":\"3.0.0\",\"e93ca7260b0e\":\"3.0.0\",\"e94554d90784\":\"3"
    ".0.0\",\"e94ea297a16a\":\"3.0.0\",\"e985436e991f\":\"2.0.1\",\"e98eaeb57a53\":\"3.0.1\",\"e9a04f1d3769\":\"3.0.0\",\"e9ab1a182a0"
    "a\":\"3.0.0\",\"e9d0bad56cb5\":\"3.0.0\",\"e9d6ae1bc2ee\":\"3.0.0\",\"e9ef990f3415\":\"3.0.0\",\"ea0f974ff35e\":\"3.0.0\",\"ea1c71"
    "3b58e6\":\"2.1.0\",\"ea4cd8d7b2a5\":\"3.0.0\",\"ea5055f4a987\":\"3.0.0\",\"ea5bf7855e54\":\"3.0.0\",\"ead905c2de20\":\"3.0.0\",\"e"
    "ad9da5353b5\":\"3.0.0\",\"eafbb75e451f\":\"3.0.0\",\"eb6242631214\":\"3.0.1\",\"eb69745862aa\":\"3.0.0\",\"eb821b6ebf2a\":\"3.0."
    "0\",\"ebb3f2f6b411\":\"3.0.1\",\"ebbce0db454e\":\"3.0.0\",\"ec3e272117a1\":\"3.0.0\",\"ec635bac1f75\":\"3.0.1\",\"ec758b8f3978\":"
    "\"1.4\",\"ec86f33669fd\":\"2.1.0\",\"ec9006c8fb81\":\"3.0.0\",\"ecade333b1b3\":\"3.0.0\",\"ecbcf055508b\":\"3.0.0\",\"ecc20885347"
    "b\":\"3.0.0\",\"eccc6e7a7508\":\"3.0.0\",\"ecf0b684ca0f\":\"3.0.0\",\"ed00a2ed6a35\":\"3.0.1\",\"ed1ce5cc0cf0\":\"3.0.0\",\"ed483f"
    "ee406f\":\"3.0.0\",\"ed4edbd2246b\":\"3.0.0\",\"ed5d8293d2a9\":\"3.0.0\",\"ed6dd76e7a7f\":\"3.0.0\",\"ed83e1e01a7a\":\"3.0.1\",\"e"
    "d9488701735\":\"3.0.0\",\"edf425ef1555\":\"3.0.0\",\"ee045635e88e\":\"3.0.1\",\"ee2ff3e641ac\":\"3.0.0\",\"ee48c6c7173b\":\"3.0."
    "0\",\"ee66917160a6\":\"3.0.0\",\"ee81e956e8d7\":\"3.0.0\",\"ee8696b6a889\":\"3.0.0\",\"ee919467941f\":\"3.0.0\",\"ee91956c4498\":"
    "\"2.1.0\",\"eeb00ee42e94\":\"3.0.0\",\"eed81717cb0d\":\"3.0.0\",\"ef62017a146d\":\"3.0.0\",\"ef765c54d86f\":\"3.0.0\",\"ef9d29117"
    "6bc\":\"3.0.0\",\"f01a7356758c\":\"3.0.0\",\"f038ec35e2b5\":\"3.0.0\",\"f05f15ad9df1\":\"3.0.0\",\"f087598e574d\":\"3.0.0\",\"f08a"
    "987e3c52\":\"3.0.0\",\"f0caed2a8a3f\":\"2.3.1\",\"f0df6636b462\":\"3.0.0\",\"f0e6dc691d67\":\"3.0.0\",\"f125c556d3cd\":\"3.0.0\","
    "\"f190cd8886f1\":\"3.0.0\",\"f1dd3aeec8ca\":\"3.0.0\",\"f200c12db00b\":\"3.0.0\",\"f20cef05a33a\":\"3.0.0\",\"f221b0aa5dd1\":\"3."
    "0.1\",\"f22f879f0cb9\":\"3.0.1\",\"f23c25839275\":\"3.0.0\",\"f27c66ecb609\":\"3.0.0\",\"f283dcfd3923\":\"3.0.0\",\"f286b7b43e0a"
    "\":\"3.0.0\",\"f2e4526beddd\":\"3.0.0\",\"f2ee103b14f2\":\"3.0.0\",\"f2f6a7d258ca\":\"3.0.0\",\"f31090b027bf\":\"3.0.0\",\"f361bc3"
    "c37ea\":\"3.0.0\",\"f418f1259f76\":\"3.0.0\",\"f4a8723534d8\":\"3.0.0\",\"f4d284caa5db\":\"3.0.0\",\"f4e1666b9844\":\"3.0.0\",\"f5"
    "05817efc5b\":\"3.0.0\",\"f549e4ab71d4\":\"3.0.0\",\"f581ffe1aa1e\":\"3.0.0\",\"f5926501bd54\":\"3.0.0\",\"f5974e81e91e\":\"3.0.0"
    "\",\"f5b720dcea1d\":\"3.0.0\",\"f5bcc3113fd0\":\"3.0.0\",\"f5c127d3edc4\":\"3.0.0\",\"f618dcb14d2f\":\"3.0.1\",\"f61d61ec7969\":\""
    "3.0.0\",\"f63b5f2f9808\":\"3.0.0\",\"f64a8ab6eefc\":\"3.0.0\",\"f68a13c8bdcb\":\"3.0.0\",\"f69c57c0be5d\":\"3.0.0\",\"f6e84c0543"
    "93\":\"3.0.0\",\"f6eeb7a2a117\":\"3.0.0\",\"f71d4e788704\":\"3.0.0\",\"f72c2db5fd44\":\"3.0.0\",\"f7867a084dbe\":\"3.0.0\",\"f79ab"
    "25941d2\":\"3.0.0\",\"f7aef634fb32\":\"3.0.0\",\"f7c37703b5cc\":\"2.3.0\",\"f7d30d6dd185\":\"3.0.0\",\"f812e560d956\":\"3.0.0\",\""
    "f825d2127773\":\"3.0.0\",\"f885d7542c1d\":\"3.0.1\",\"f8b93aeaa8bf\":\"3.0.0\",\"f8dd43b89ebb\":\"3.0.0\",\"f91b1e876024\":\"3.0"
    ".0\",\"f91ee3b21687\":\"3.0.0\",\"f96c3d25ed6d\":\"3.0.0\",\"f984ff353dc9\":\"3.0.0\",\"f99b25a08ba5\":\"3.0.0\",\"f9accc682b6d\""
    ":\"3.0.0\",\"f9cebf77bec5\":\"3.0.0\",\"f9e85fa1985e\":\"3.0.0\",\"fa13a8dcde28\":\"2.1.0\",\"fa32d0d8ef3d\":\"3.0.0\",\"fa4a93d3"
    "0dd7\":\"3.0.0\",\"fa584c8fadc3\":\"3.0.0\",\"fa6a39b62b5e\":\"3.0.0\",\"fa918ad35218\":\"3.0.0\",\"fa9dc7a60fdb\":\"3.0.0\",\"faa"
    "e16334428\":\"1.5\",\"fafd8a78c906\":\"3.0.0\",\"fb13a969265e\":\"3.0.0\",\"fb3a9b10ddf5\":\"3.0.0\",\"fb527c3e90f9\":\"3.0.0\",\""
    "fb72e2ac1b9a\":\"3.0.0\",\"fbd148023b77\":\"3.0.0\",\"fbf24c6c06bf\":\"3.0.0\",\"fc24b70b2d21\":\"3.0.0\",\"fc5989d72bf6\":\"3.0"
    ".0\",\"fc5fa225fbe9\":\"2.0.1\",\"fc62e7fb77b7\":\"3.0.1\",\"fc6b25ed1578\":\"2.1.0\",\"fcd602acb869\":\"3.0.0\",\"fce27d04fe59\""
    ":\"3.0.0\",\"fd2853c50f06\":\"3.0.0\",\"fd2a7e7ebd88\":\"3.0.0\",\"fd8cd46886c2\":\"3.0.0\",\"fda458318d18\":\"3.0.0\",\"fdf845d5"
    "b14a\":\"3.0.0\",\"fe66faea34d2\":\"3.0.0\",\"fe6d125c74f3\":\"3.0.0\",\"fe9e6b6cf6ee\":\"3.0.0\",\"fec721fb5385\":\"3.0.0\",\"fee"
    "0de249a50\":\"3.0.0\",\"ff0e2aba5a59\":\"3.0.0\",\"ff1100cac28e\":\"3.0.0\",\"ff3872f1ba5f\":\"3.0.0\",\"ff736c0e2397\":\"3.0.0\""
    ",\"ff9f0e80dad3\":\"3.0.0\",\"ffd385aad300\":\"3.0.0\"},\"paras\":\"00fea2e26a97 0127601b5e21 02cdd23584b5 038abcf736a7 0"
    "39c35a6aa9f 041a4cd45978 04791e196227 04968df86c4c 04b69cb7312b 04e336041e59 05502276d5cc 05ceb32a41b7 05da91d"
    "ba083 067ce578a2d8 0681e4913079 06991a4018a4 06c460993f6e 06de3d335654 074fd939e86a 07d9d0002c2e 08d77ab49c25 "
    "091dcb59ef70 091eb6257775 0a4e49a7bc11 0bcdfc4a62e6 0be51230a127 0c920d53367f 0ccd0ef4001e 0d6bad4ecb82 0dcb51"
    "dd7a08 0dcc337ef3d7 0dd9524e6ce2 0fdcac99351e 11423c3d20aa 11aed30cfc0a 11ba9fc53998 130fa8da8fb3 16f9bf5f81d0"
    " 1892b58e65e8 18a4ceec050d 19317a73a25b 19e40785f983 1b598b7233cd 1beb209bcf4e 1bf70350e66c 1c64e454831a 1d40c"
    "e775fc9 1e07d2be010a 1f4b44599ecf 201c3265182f 208f32b750e1 21a35d4855ac 227364bd5031 22e900047562 263b8d2a77b"
    "3 266ddb310239 269daf0d7d4f 2712c095843f 27d4bea10be2 2913b1fc308e 29a01115f91c 29bbe508c087 2a216c9ff9ef 2a74"
    "8a7fe047 2c98442b9169 2cd6b92e9c81 2d36b87faef9 2e28c078d196 2f1a60c611f7 2f2cb0825ba6 3001c3f8a284 302d0aa36f"
    "10 30805fc641e1 309ac8a39493 30b86ab18db4 31eab9bbd652 346f8857f6b6 34feaee230a2 352d84056328 35ea45a1dd04 35f"
    "f901e3bdd 366036149a41 36aee3c30b07 36dd085eb676 3715f7b4bbe9 372cb200738d 37a4f3984941 380211a41d35 383447724"
    "3cd 387e1dea35db 3bbaeed3049a 3c4c6128bc22 3cc5f0a6307e 3d79c0687eaa 3dcd027770be 3ded53185b0f 3ed03030a396 40"
    "7a33ddea5c 40ab48d429f7 41f132520a91 423ce67de839 4246e704e749 425eb005d965 43512d2ef445 4357d4b1e9d0 441e4d98"
    "fa02 453eb90ea8f4 462ea92f514b 46328e438367 46953f95b181 47e9e50a67a0 4814ffe57e46 49113e7e933c 49ba5648e659 4"
    "b5403ab7085 4bde8c3cfeb2 4dd1c54d61ab 4ddba91509ce 4ee8889a5d00 5066f45f5cc4 50ffb353084a 51c2f08213b7 51dd36f"
    "6a6fc 5259afc78c25 52ba04f07525 5341c40de2ed 53ae40a53ce6 53c042a65162 54b3682fe4ff 5520d88a63dd 569149ef41e3 "
    "56df7c0bb58a 5734c0504287 573de9439652 576f0fcf656d 57af156627ca 57c6e0e45fe6 57cfe13a16d0 57d3190f63ae 583e8d"
    "d1e084 5a6aa5bd2956 5a715219919a 5bb55937145c 5c17968482c4 5c8721d01f0f 5cb6139a581c 5e1ccac42846 5e49c7d3ee99"
    " 5ea7ee363037 60edeed1f38c 615046feaf2b 61825e1dbf5f 61a29d845a09 6257f31f000f 62a0a1590b79 63622ae3634e 63fb4"
    "f33259c 666b4262e6bb 679bc5978a39 67b87b5d1275 68170aa9c635 68d9d684eeb9 697040f3d293 6baf5b17f873 6c6833d69fb"
    "a 6c9060c7baab 6ca66b3e19aa 6d6d29d2b1c3 6d7ba8f85891 6d94bd84f7ad 6dee0eabbbe2 6f17c2786d32 6f7f50af37d2 7076"
    "d4388caf 7127e98b80ff 730c16093724 741bc2f2fb11 745d97ff6403 74aa9109f720 74f80a8c30bf 76453e4eb3e3 76728126e1"
    "bb 7896232bd3ad 79d5cff41050 7b6262e3ec5b 7b72ced254d6 7c7a90832b28 7c981991a058 7cac2f36bc6c 7d01d399e499 7e5"
    "ec8bf1be5 7e7fcb26eee0 7f67ea4b4596 7f8f99e12b03 8024bf85c9fe 808fb1b35489 80e147deda61 80efbca87a97 8165015df"
    "24e 8195b8d0cd4f 8207e0d8456c 84e8268f1105 8513619e947c 85c2ffe9b198 876fe690f657 88235cf82370 89cef7dd21c1 89"
    "d4969c4079 8a0827f5facb 8a7f106d23e7 8a8cd49ec179 8a96239b7521 8b48b0f01776 8c29c82e9200 8c84181e968b 8e69d44c"
    "8226 8f2e582f82c1 8fb50c2fbfd7 904cda51b10e 907edaf3a6a2 90ac261e54a9 9141225d6077 935c3f62821e 937e304740ef 9"
    "3bacdc16851 95b338f12cab 97e5803b48f3 98bc6a29ba54 98d2e2e40914 996614df94a0 9a9562dcbe25 9b865b3447de 9bb963f"
    "affa7 9bfed98f8067 9c0d78e9fe6d 9c5bc646d252 9ccf99303b41 9d55a3ff9f01 9dfc140ef3e4 9e29bc62d6ca 9e4fd655aba1 "
    "9f8e58ada184 9fe3c0b356c0 a1052208f636 a2066ccff000 a2ba57a8cfed a2ff6140622e a37febf75fa1 a437a772705e a4fa34"
    "29354b a6328822e95e a93338c605ba a9952679ef70 aaf1ba382561 ab5d86478a7e abab42451140 abd2c8e4eaaf acde84b656e4"
    " ad2d4141c456 adad4ecbd4d0 adec6422e353 ae24066b6863 ae3c17c12d23 aecabb13eb89 afa773d01d07 b00794968476 b05be"
    "b462726 b159b23fcd17 b313204b66dc b38f2666658f b3e3dfc4325f b4556eaba000 b47d207bcabf b4a68ec7c004 b4ab5c0ebaf"
    "7 b5f69f278c1f b608b5d30211 b629c8ec35c7 b62f2dea43ff b67961314948 b6933c81a938 b77db7ee2160 b88aebed8409 b95d"
    "5c61c2f2 b9981ee06285 ba20d720ab10 ba818db0109b bbcf66b51de0 bc474bd9aa6a bc96baaf1e7a bcdd501a832b be643ea42f"
    "b3 be803d43a5b0 bf41d132e57d c0ae21fd5cc3 c143385b757d c1e4c98dc92f c28c653306e8 c2d6c11252ce c457f08a8ed8 c47"
    "98f17d904 c4872a60979a c557aef2190f c5b704e88693 c65213d382fc c685d351246c c69ea5f7b78a c6cdfed6b3d3 c6e92e425"
    "ea6 c7653307d579 c88da7f6bf8e c8c894242e3f c91349c4f3ca c932c3084188 c9cd994d0e8b c9fc20aed1ce ca05e09868a2 ca"
    "39366247e5 ca41f8738762 ccb2a08c8a45 cea2a0dd87f7 cecf31c5fe69 ced9384b1962 cef06829695e cf5282307706 cf5e0c83"
    "3e84 cf80a034b9e5 cf8a054500ce cf8c18d13c72 d12e74142583 d159556b4842 d19c06355068 d2103f0c0795 d2d1fcae87d0 d"
    "3803212809e d46d0a3f4256 d50feb66b817 d5b3733a5048 d5f9cf66230d d629dd759e51 d6da9bbc5272 d80d2a55b31e da5292c"
    "8727b da92ccd4a805 dc6952a2b34b dd691839bffe df54ccadb61f dfeee3e9e718 e0033f49822d e08dd5ad1586 e08e7102d431 "
    "e1217eab2fa0 e31ffe1d891a e34c0ef27079 e3f5d022201f e461658b42e0 e4b5f293bd7c e6b1175485c9 e83e7a982a1d e88749"
    "48fcac e9f4184787bd eb8696f7bbd8 eba39264d90d eca81950aac0 ecbef71a86a4 ee5829045df4 eef2e5c29a9c f1493350d198"
    " f26216514964 f37c827d1980 f3c6ce44b6be f45fe130697c f57106e0caf9 f5c4cafa08ad f6966d4538e4 f736ca4d8999 f82ac"
    "a5d29ac f87b21fe7019 f9e1f7c42f09 f9f6a10fe717 fa2e6c038031 fa5a26938c14 faed43245357 fb5d1da9f312 fc8c681af93"
    "d fce76c9b728b fd27032e252b fe5c497b700a fe72ea01c199 fed92b77487e feff9aee7e92 ff254f84e195 ff6ca7c848dd\",\"te"
    "xts\":\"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"
    "RgAb4ag+4JuAbwK+Cfgm4JvPvrLt//v/JM1B8A==\"}")
# END EARLIER RELEASES
EARLIER_PARAS = frozenset(EARLIER["paras"].split())

if __name__ == "__main__":
    sys.exit(main())
