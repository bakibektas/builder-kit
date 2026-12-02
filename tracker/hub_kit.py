# ABOUTME: Every kit-managed text the hub's Instructions settings can edit beyond the global files' paragraphs.
# ABOUTME: Also serves the integrity notice, the Kit setup page and the assistants' on and off switches through the installer.
"""The kit's texts per assistant, and the data of the integrity notice and the Kit setup page.

A kit text is one file the kit installs for an assistant: the protocol (one item per section), each skill, each role
file, the kit's entries in the hook settings and the language packs in use. Each item says whether it still matches the
kit's own copy, which lives beside the tracker (the same folders as in the kit: PROTOCOL.md, skills/, roles/, hooks/,
languages/). hub_service writes these files with its safe-write rules; this module only plans the new text.
"""
import difflib
import json
import os
import re
from pathlib import Path

# The groups of the Instructions settings, in the order the page shows them. "core" is the global file's paragraphs,
# which hub_service reads itself.
KINDS = ("core", "roles", "skills", "protocol", "hooks", "language")
# Skills the user installs only on request. Every other skill in the kit's skills/ folder is a default skill, so a
# missing one is listed as removed, with Put back.
OPTIONAL_SKILLS = ("full-audit", "job-search-research")
ROLE_SKILLS = ("role-orchestrator", "role-helper", "role-reviewer")
# The safety rail each text carries, named as in hub_service.RAILS, so a change to it asks for a confirmation.
SKILL_RAILS = {"role-orchestrator": "folder check", "session-start": "folder check", "checkpoint": "write rules",
               "role-helper": "task rules", "role-reviewer": "task rules", "start-helper": "task rules", "review-task": "task rules"}
PROTOCOL_RAILS = (("identity and communication", "reply opening"), ("check where you woke up", "folder check"),
                  ("write only in a registered project", "folder check"), ("task and session lifecycle", "task rules"))
HOOK_FILES = {"claude": "claude-settings.json", "codex": "codex-hooks.json", "antigravity": "antigravity-hooks.json",
              "grok": "grok-hooks.json", "grok-desktop": "grok-desktop-hooks.json"}
# A text longer than this is not offered for editing in the page; the file is still compared and listed.
MAX_TEXT = 400000

# The files the integrity checks and the installer write, and the hub only reads (tracker/README.md has their contract).
MANIFEST_NAME = "kit-manifest.json"
INTEGRITY_NAME = "kit-integrity.json"
PLAN_NAME = "install-plan.json"
INSTALLER_NAME = "install.py"
CHANGES = ("edited", "missing", "added", "hook removed", "broken")
PLAN_KINDS = ("install", "update", "upgrade", "migrate")
PLAN_ACTIONS = ("create", "update", "merge", "keep", "skip", "remove")
PLAN_CHOICES = ("mine", "kit", "merge")


class Refusal(ValueError):
    """A kit change the service will not make; hub_service turns it into its own Refused."""

    def __init__(self, message, status=400, key=None, args=None, **extra):
        super().__init__(message)
        self.message = message
        self.status, self.key, self.args, self.extra = status, key, args or {}, extra

    def __str__(self):
        # self.args holds the interface string's arguments, which replaced the exception's own message tuple.
        return self.message


def read_text(path):
    try:
        with open(path, "rb") as f:
            return f.read().decode("utf-8")
    except (OSError, UnicodeDecodeError, TypeError):
        return None


# Characters per token of the rough estimate. It is trail.CTX_DIV, the divisor of the session start context on the
# project page, so an instruction's weight and that figure agree; tests/test_instructions_table.py fails if they part.
TOKEN_DIV = 3.8


def estimate_tokens(text):
    """Return about how many tokens an assistant reads for text, by the session start context's estimate (0 for none)."""
    return int(round(len(text or "") / TOKEN_DIV))


# The groups of the shared settings table, by who loads a text: every role, one role, or any role when a task needs it.
# An older skill file may still say on-request; that name is the any group.
ROLE_GROUPS = ("global", "orchestrator", "helper", "reviewer", "any")
_ROLE_ALIAS = {"on-request": "any"}
_FRONT = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.S)
_ROLES_LINE = re.compile(r"^roles:[ \t]*(.*?)[ \t]*$", re.M)


def front_matter_roles(text):
    """Return the roles a skill's front matter names on its `roles:` line, in its order; unknown names are left out."""
    head = _FRONT.match(text or "")
    line = _ROLES_LINE.search(head.group(1)) if head else None
    names = [_ROLE_ALIAS.get(n.strip().lower(), n.strip().lower()) for n in line.group(1).split(",")] if line else []
    return [n for n in dict.fromkeys(names) if n in ROLE_GROUPS]


def instruction_roles(kind, name, rail, item, skill_roles=None):
    """Return (roles, start) for an instruction: the groups that load it and whether a role reads it when it starts.

    kind is the instruction's kind ("core", "protocol", "hooks", "language", "roles", "skills"), name its copy name
    ("skill:checkpoint", "role:builder-helper"), rail its safety rail, item the global paragraph's item name, and
    skill_roles a skill's front matter roles. The role switch and the safety rails of the global file reach every role;
    its other paragraphs and the protocol are the orchestrator's; the hooks run for every role; a language pack is read
    when the records need its words; a role file belongs to its role. A skill without roles is loaded on request."""
    if kind == "core":
        return (["global"], True) if rail or item == "load protocol" else (["orchestrator"], True)
    if kind == "hooks":
        return ["global"], True
    if kind == "protocol":
        return ["orchestrator"], True
    if kind == "language":
        return ["any"], False
    if name.startswith("role:"):
        return (["reviewer"] if "reviewer" in name else ["helper"]), True
    roles = list(skill_roles or []) or ["any"]
    return roles, name.startswith("skill:role-")


def copy_weight(copy):
    """Return the tokens one copy of an instruction adds: its own estimate, or 0 when it is removed and never read."""
    return 0 if copy.get("status") == "removed" else int(copy.get("tokens") or 0)


def _norm(s):
    return " ".join((s or "").split())


def _eol(text):
    return "\r\n" if "\r\n" in (text or "") else "\n"


def _block(s):
    """Return s with Windows line ends made plain, trailing spaces cut and blank lines at both ends dropped."""
    return "\n".join(l.rstrip() for l in (s or "").replace("\r\n", "\n").split("\n")).strip("\n")


def _with_eol(text, eol):
    return text.replace("\n", eol) if eol != "\n" else text


# ---------------------------------------------------------------- where the files are
def kit_root(paths):
    """Return the folder that holds the kit's own copies: the parent of the kit's global/ folder, or None."""
    return os.path.dirname(os.path.abspath(paths.defaults_dir)) if paths.defaults_dir else None


def entry_dir(paths, host):
    """Return the folder of the assistant's global entry, where the protocol and builder-languages/ sit."""
    g = paths.global_file(host)
    return os.path.dirname(g) if g else paths.host_home(host)


def skills_dir(paths, host):
    if host == "claude":
        return os.path.join(paths.host_home("claude"), "skills")
    if host in ("codex", "grok", "grok-desktop"):
        # The terminal tool and the desktop app read ~/.agents/skills too, so they share Codex's copy.
        return os.path.join(paths.home, ".agents", "skills")
    return os.path.join(paths.home, ".gemini", "config", "skills")


def agents_dir(paths, host):
    if host == "antigravity":
        return os.path.join(paths.home, ".gemini", "config", "agents")
    if host == "grok-desktop":
        return os.path.join(paths.host_home(host), "plugins", "local", "builder-kit", "agents")
    return os.path.join(paths.host_home(host), "agents")


def hooks_path(paths, host):
    if host == "claude":
        return os.path.join(paths.host_home("claude"), "settings.json")
    if host == "codex":
        return os.path.join(paths.host_home("codex"), "hooks.json")
    if host == "grok":
        return os.path.join(paths.host_home("grok"), "hooks", "builder-kit.json")
    if host == "grok-desktop":
        return os.path.join(paths.host_home(host), "plugins", "local", "builder-kit", "hooks", "hooks.json")
    return os.path.join(paths.home, ".gemini", "config", "hooks.json")


def _listdir(folder):
    try:
        return sorted(os.listdir(folder))
    except OSError:
        return []


def language_codes(personalize, languages):
    """Return the pack codes in use by one assistant: its Language, then its Records language when that differs."""
    from_line = re.compile(r"\(\s*([A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*)\s*\)")
    out = []
    for label in ("Language", "Records language"):
        m = from_line.search((personalize.get(label) or "").split(".")[0])
        code = m.group(1).lower() if m else ""
        if code and code in languages and code not in out:
            out.append(code)
    return out or ["en"]


def file_specs(paths, host, personalize=None):
    """Return the kit files of one enabled assistant: [{id, kind, name, path, kit, form, optional, rail}].

    form says how the file splits into items: "sections" (the protocol), "whole", "role" (whole, its model lines are the
    user's install choice) or "hooks" (only the kit's entries of a settings file). An optional file is listed only
    when installed; a default one is listed as removed when missing."""
    root = kit_root(paths)
    if not root:
        return []
    out = []

    def add(fid, kind, name, path, kit, form, optional=False, rail=""):
        if read_text(kit) is None:
            return
        if optional and not os.path.isfile(path):
            return
        out.append({"id": fid, "kind": kind, "name": name, "path": path, "kit": kit, "form": form, "optional": optional, "rail": rail})

    # The desktop app loads one plugin rule. A protocol file in its settings folder is not how that app reads the kit.
    if host != "grok-desktop":
        add("kit:%s:protocol" % host, "protocol", "builder-protocol.md", os.path.join(entry_dir(paths, host), "builder-protocol.md"),
            os.path.join(root, "PROTOCOL.md"), "sections")
    for name in _listdir(os.path.join(root, "skills")):
        kit = os.path.join(root, "skills", name, "SKILL.md")
        add("kit:%s:skill:%s" % (host, name), "roles" if name in ROLE_SKILLS else "skills", name,
            os.path.join(skills_dir(paths, host), name, "SKILL.md"), kit, "whole", name in OPTIONAL_SKILLS, SKILL_RAILS.get(name, ""))
    role_host = "grok" if host == "grok-desktop" else host
    for name in _listdir(os.path.join(root, "roles", role_host)):
        add("kit:%s:role:%s" % (host, name), "roles", name, os.path.join(agents_dir(paths, host), name),
            os.path.join(root, "roles", role_host, name), "role", True, "task rules")
    hp = hooks_path(paths, host)
    kit_hooks = os.path.join(root, "hooks", HOOK_FILES[host])
    if read_text(kit_hooks) is not None and kit_entries(read_text(hp), host):
        out.append({"id": "kit:%s:hooks" % host, "kind": "hooks", "name": os.path.basename(hp), "path": hp, "kit": kit_hooks,
                    "form": "hooks", "optional": True, "rail": "task rules"})
    if host != "grok-desktop":
        for code in language_codes(personalize or {}, paths.languages):
            add("kit:%s:language:%s" % (host, code), "language", code + ".md", os.path.join(entry_dir(paths, host), "builder-languages", code + ".md"),
                os.path.join(root, "languages", code + ".md"), "whole")
    return out


def file_map(paths, personalize):
    """Return {file id: path} of every kit file of every enabled assistant: the service's allow-list for kit texts.

    personalize is a function that reads the PERSONALIZE values of a global file's text."""
    out = {}
    for host, _label, path in paths.enabled_hosts():
        for spec in file_specs(paths, host, personalize(read_text(path) or "")):
            out[spec["id"]] = spec["path"]
    return out


# ---------------------------------------------------------------- the protocol, one item per section
def _title_key(title):
    return re.sub(r"[^\w ]+", "", _norm(title).lower().replace("`", "")).strip() or "section"


def sections(text):
    """Return [(key, title, first line, end line, text)] for a Markdown file split at its '## ' headings.

    The part before the first heading is "_intro". A heading inside a fenced code block is not a section."""
    lines = (text or "").splitlines(True)
    heads, fence = [], False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and re.match(r"^##\s+\S", line):
            heads.append(i)
    out, seen = [], {}
    first = heads[0] if heads else len(lines)
    if "".join(lines[:first]).strip():
        out.append(("_intro", "", 0, first, "".join(lines[:first])))
    for n, h in enumerate(heads):
        end = heads[n + 1] if n + 1 < len(heads) else len(lines)
        title = lines[h].strip()[2:].strip()
        key = _title_key(title)
        seen[key] = seen.get(key, 0) + 1
        out.append((key if seen[key] == 1 else "%s #%d" % (key, seen[key]), title, h, end, "".join(lines[h:end])))
    return out


def first_sentence(text):
    """Return the first sentence of the first paragraph that is not a heading, without Markdown marks."""
    for para in re.split(r"\n\s*\n", (text or "").replace("\r\n", "\n")):
        p = para.strip()
        if not p or p.startswith(("#", "---", "```", "|", "<!--")):
            continue
        p = re.sub(r"[*`_]", "", " ".join(p.split()))
        m = re.match(r"^.*?[.!?:](?=\s|$)", p)
        s = m.group(0) if m else p
        return s if len(s) <= 160 else s[:159] + "…"
    return ""


def _protocol_rail(title):
    low = title.lower()
    return next((rail for start, rail in PROTOCOL_RAILS if low.startswith(start)), "")


def section_items(text, kit_text):
    """Return one item per protocol section: key, title, text, status, default and rail, as hub_service's paragraphs.

    A section whose heading the user renamed is matched to the kit section it mostly resembles."""
    mine = sections(text)
    kit = sections(kit_text)
    kit_map = {k: (t, body) for k, t, _a, _b, body in kit}
    items, have = [], set()
    for k, title, _a, _b, body in mine:
        have.add(k)
        d = kit_map.get(k)
        status = "default" if d and _norm(d[1]) == _norm(body) else "changed" if d else "added"
        items.append({"key": k, "title": title, "text": _block(body), "status": status, "default": _block(d[1]) if d else ""})
    missing = [(i, k, t, body) for i, (k, t, _a, _b, body) in enumerate(kit) if k not in have]
    for it in items:
        if it["status"] != "added" or not missing:
            continue
        best = max(missing, key=lambda m: difflib.SequenceMatcher(None, _norm(m[3]), _norm(it["text"])).ratio())
        if difflib.SequenceMatcher(None, _norm(best[3]), _norm(it["text"])).ratio() >= 0.6:
            it.update(status="changed", default=_block(best[3]), kit_key=best[1])
            missing.remove(best)
    for i, k, t, body in missing:
        items.append({"key": k, "title": t, "text": "", "status": "removed", "default": _block(body), "after": kit[i - 1][0] if i else ""})
    for it in items:
        it["rail"] = _protocol_rail(it["title"] or "")
        it["summary"] = first_sentence(it["text"] or it["default"])
    return items


def set_section(text, key, new_text, kit_text):
    """Return text with the section named key replaced by new_text; empty new_text removes it.

    A section the file lacks is put back after the kit section that comes before it in the kit's own file."""
    eol = _eol(text)
    lines = (text or "").splitlines(True)
    body = _block(new_text)
    secs = sections(text)
    for n, (k, _t, a, b, _body) in enumerate(secs):
        if k == key:
            if not body:
                return "".join(lines[:a] + lines[b:])
            tail = eol if n + 1 < len(secs) else ""
            return "".join(lines[:a]) + _with_eol(body, eol) + eol + tail + "".join(lines[b:])
    if not body:
        return text or ""
    order = [k for k, _t, _a, _b, _x in sections(kit_text)]
    mine = {k: (a, b) for k, _t, a, b, _x in secs}
    at = 0 if key == "_intro" else len(lines)
    if key in order:
        for prev in reversed(order[:order.index(key)]):
            if prev in mine:
                at = mine[prev][1]
                break
    head = "".join(lines[:at])
    if head and not head.endswith(("\n", "\r")):
        head += eol
    if head and not head.endswith(eol + eol):
        head += eol
    rest = "".join(lines[at:])
    return head + _with_eol(body, eol) + eol + (eol if rest else "") + rest


# ---------------------------------------------------------------- whole files, role files and hook entries
MODEL_LINE = re.compile(r"^\s*#?\s*model(?:_reasoning_effort)?\s*[:=]")


def _without_models(text):
    return "\n".join(l for l in _block(text).split("\n") if not MODEL_LINE.match(l))


def role_reset(current, kit_text):
    """Return the kit's role file text with the user's model lines kept, since the install sets them from Role models."""
    mine = [l for l in _block(current).split("\n") if MODEL_LINE.match(l)]
    out = []
    for line in _block(kit_text).split("\n"):
        if MODEL_LINE.match(line) and mine:
            out.append(mine.pop(0))
        else:
            out.append(line)
    return "\n".join(out)


# The key whose object maps hook events to entries. Antigravity CLI reads each top-level key as a named hook, so the
# kit's events sit under a name of their own there and the user's named hooks stay apart.
HOOK_BOX = {"claude": "hooks", "codex": "hooks", "antigravity": "builder-kit", "grok": "hooks", "grok-desktop": "hooks"}


def _events(data, host):
    """Return the object of a hook settings file that maps hook events to entry lists, or {}."""
    box = data.get(HOOK_BOX[host]) if isinstance(data, dict) else None
    return box if isinstance(box, dict) else {}


def _commands(entry):
    if not isinstance(entry, dict):
        return []
    found = [entry.get(k) for k in ("command", "commandWindows")]
    hooks = entry.get("hooks")
    for h in hooks if isinstance(hooks, list) else ():
        if isinstance(h, dict):
            found += [h.get(k) for k in ("command", "commandWindows")]
    return [c for c in found if isinstance(c, str)]


def is_kit_entry(entry, host):
    """Identify existing kit entries by their command prefix and exact host."""
    prefix = r'^(?:cmd /d /c ")?"[^"\r\n]+" "[^"\r\n]*trail\.py" hook %s ' % re.escape(host)
    return any(re.match(prefix, command) for command in _commands(entry))


def kit_entries(text, host):
    """Return {event: [the kit's entries]} found in a hook settings file, or {} for none or a file that is not JSON."""
    try:
        data = json.loads(text) if text else None
    except ValueError:
        return {}
    out = {}
    for event, entries in _events(data, host).items():
        mine = [e for e in entries if is_kit_entry(e, host)] if isinstance(entries, list) else []
        if mine:
            out[event] = mine
    return out


PATHS_IN_COMMAND = re.compile(r'"([^"]*)" "([^"]*trail\.py)"')


def _placeholders(value):
    """Return a hook value with the Python and tracker paths written as the kit's {PYTHON} and {TRAIL}, and without
    --block, so an installed entry compares equal to the kit's own entry."""
    if isinstance(value, dict):
        return {k: _placeholders(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_placeholders(v) for v in value]
    if isinstance(value, str):
        value = PATHS_IN_COMMAND.sub('"{PYTHON}" "{TRAIL}"', value).replace(" --block", "")
        return re.sub(r"\|\| echo '(\{[^']*\})'$", r"|| echo \1", value)
    return value


def hook_paths(entries):
    """Return (python, trail, block) as the installed entries name them, or (None, None, False)."""
    block = False
    found = None
    for groups in entries.values():
        for g in groups:
            for c in _commands(g):
                block = block or " --block" in c
                m = PATHS_IN_COMMAND.search(c)
                if m and not found:
                    found = (m.group(1), m.group(2))
    return (found[0], found[1], block) if found else (None, None, block)


def kit_hook_text(kit_text, host, python, trail, block):
    """Return the kit's entries as JSON text, with real paths and --block where the installed entries use them."""
    events = _events(json.loads(kit_text), host)

    def fill(v):
        if isinstance(v, dict):
            return {k: fill(x) for k, x in v.items()}
        if isinstance(v, list):
            return [fill(x) for x in v]
        if isinstance(v, str):
            v = v.replace("{PYTHON}", python or "{PYTHON}").replace("{TRAIL}", trail or "{TRAIL}")
            if block:
                v = re.sub(r"(hook %s (?:PreToolUse|Stop|subagentStart|stop))\b" % re.escape(host), r"\1 --block", v)
            if os.name != "nt":
                v = re.sub(r"\|\| echo (\{[^']*\})$", r"|| echo '\1'", v)
            return v
        return v
    return json.dumps(fill(events), indent=2, ensure_ascii=False)


def set_hook_entries(text, host, new_entries):
    """Return the settings file text with the kit's entries replaced by new_entries ({event: [entry]}).

    Every other key and entry keeps its value; the file is written again with two-space indentation."""
    try:
        data = json.loads(text) if text and text.strip() else {}
    except ValueError:
        raise Refusal("The hook settings file is not valid JSON, so it was left unchanged.", key="hooks file not json")
    if not isinstance(data, dict):
        raise Refusal("The hook settings file is not valid JSON, so it was left unchanged.", key="hooks file not json")
    before = json.loads(json.dumps(data))
    if not isinstance(data.get(HOOK_BOX[host], {}), dict):
        raise Refusal("The hook settings file is not valid JSON, so it was left unchanged.", key="hooks file not json")
    events = data.setdefault(HOOK_BOX[host], {})
    for event in list(events):
        if isinstance(events[event], list):
            events[event] = [e for e in events[event] if not is_kit_entry(e, host)]
            if not events[event] and event not in new_entries and event in kit_entries(text, host):
                del events[event]
    for event, entries in new_entries.items():
        if not isinstance(events.get(event, []), list):
            raise Refusal("The hook settings file is not valid JSON, so it was left unchanged.", key="hooks file not json")
        events[event] = list(events.get(event, [])) + entries
    if host == "antigravity" and not events:
        del data[HOOK_BOX[host]]
    out = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    # Everything that is not the kit's must come out exactly as it went in.
    if _non_kit(before, host) != _non_kit(json.loads(out), host):
        raise Refusal("Saving would change settings that are not the kit's, so the file was left unchanged.", key="hooks other changed")
    return _with_eol(out, _eol(text))


def _non_kit(data, host):
    """Return a parsed hook settings file without the kit's entries, empty event lists and an emptied events object."""
    data = json.loads(json.dumps(data))
    events = data.get(HOOK_BOX[host])
    if isinstance(events, dict):
        for event in list(events):
            if isinstance(events[event], list):
                events[event] = [e for e in events[event] if not is_kit_entry(e, host)]
                if not events[event]:
                    del events[event]
        if not events:
            del data[HOOK_BOX[host]]
    return data


def _hook_without_timeout(entry):
    if isinstance(entry, dict):
        return {key: _hook_without_timeout(value) for key, value in entry.items()
                if key != "timeout" or type(value) is not int or value < 1}
    if isinstance(entry, list):
        return [_hook_without_timeout(value) for value in entry]
    return entry


def parse_hook_text(text, allowed):
    """Read hook entries whose event, structure and commands match the allowed templates.

    The page may omit entries or change timeouts. Raise Refusal for other edits."""
    try:
        data = json.loads(text) if (text or "").strip() else {}
    except ValueError:
        raise Refusal("The hook entries must be JSON: an object of events, each a list of entries.", key="hooks not json")
    if not isinstance(data, dict) or not all(isinstance(v, list) for v in data.values()):
        raise Refusal("The hook entries must be JSON: an object of events, each a list of entries.", key="hooks not json")
    for event, entries in data.items():
        expected = [_hook_without_timeout(entry) for template in allowed for entry in template.get(event, [])]
        for e in entries:
            if _hook_without_timeout(e) not in expected:
                raise Refusal("Each entry must run trail.py hook, so only the kit's own entries change here.", key="hooks not kit")
    return {k: v for k, v in data.items() if v}


def front_description(text):
    """Return the description line of a skill's front matter, or ''."""
    m = re.match(r"^---\s*\n(.*?)\n---", (text or "").replace("\r\n", "\n"), re.S)
    d = re.search(r"^description:\s*(.+)$", m.group(1), re.M) if m else None
    return first_sentence(d.group(1).strip().strip("'\"")) if d else ""


def assistant_pack(text):
    """Return the record words of a language pack, without a trailing Interface section.

    An install from before the split still holds the hub's buttons in the same file. The Instructions page counts and
    shows only the words the assistant reads. The line ends of text are kept. A file that does not hold that section
    is returned as it is."""
    if not text:
        return text or ""
    plain = text.replace("\r\n", "\n")
    if plain.startswith("## Interface\n") or plain == "## Interface":
        body = ""
    else:
        at = plain.find("\n## Interface\n")
        if at < 0:
            return text
        body = plain[:at + 1]
    return body.replace("\n", "\r\n") if "\r\n" in text else body


def spec_items(spec, languages=None):
    """Return the items of one kit file, each with the file id, kind, path, rail and a title or title key."""
    cur, kit = read_text(spec["path"]), read_text(spec["kit"]) or ""
    if spec["kind"] == "language":
        # The row weighs the words the assistant reads, not the hub's buttons, even when an old file still holds both.
        cur = None if cur is None else assistant_pack(cur)
        kit = assistant_pack(kit)
    base = {"file": spec["id"], "kind": spec["kind"], "path": spec["path"], "name": spec["name"], "title": ""}
    if spec["form"] == "sections":
        if cur is None:
            items = [{"key": "", "title": "", "tkey": "kit protocol file", "text": "", "status": "removed", "default": kit,
                      "rail": "", "summary": first_sentence(sections(kit)[0][4] if sections(kit) else kit)}]
        else:
            items = section_items(cur, kit)
            for it in items:
                if it["key"] == "_intro":
                    it["tkey"] = "kit protocol intro"
        return [dict(base, **it) for it in items]
    host = spec["id"].split(":")[1]
    if spec["form"] == "hooks":
        entries = kit_entries(cur, host)
        python, trail, block = hook_paths(entries)
        mine = json.dumps(entries, indent=2, ensure_ascii=False)
        same = json.dumps(_placeholders(entries), sort_keys=True) == json.dumps(_events(json.loads(kit), host), sort_keys=True)
        default = kit_hook_text(kit, host, python, trail, block)
        return [dict(base, key="", tkey="kit hooks", summary_key="kit hooks summary", text=mine, status="default" if same else "changed",
                     default="" if same else default, rail=spec["rail"], block=block)]
    if cur is None:
        status, text = "removed", ""
    elif spec["form"] == "role":
        status, text = ("default" if _norm(_without_models(cur)) == _norm(_without_models(kit)) else "changed"), cur
    else:
        status, text = ("default" if _norm(cur) == _norm(kit) else "changed"), cur
    item = dict(base, key="", text=_block(text), status=status, rail=spec["rail"], default=_block(kit) if status != "default" else "")
    if spec["kind"] in ("skills", "roles") and spec["form"] == "whole":
        item.update(title=spec["name"].replace("-", " ").capitalize(), summary=front_description(cur if cur is not None else kit), skill=spec["name"])
    elif spec["form"] == "role":
        role = "reviewer" if "reviewer" in spec["name"] else "helper"
        item.update(tkey="kit role file " + role, summary_key="kit role file %s summary" % role)
    elif spec["kind"] == "language":
        code = spec["name"][:-3]
        item.update(tkey="kit language pack", targs={"name": (languages or {}).get(code, code)}, summary_key="kit language pack summary", code=code)
    if len(item["text"]) > MAX_TEXT or len(item["default"]) > MAX_TEXT:
        item.update(text="", default="", too_long=True)
    return [item]


def items(paths, host, personalize=None):
    """Return every kit text of one enabled assistant except its global file's paragraphs, in the page's order."""
    out = []
    for spec in file_specs(paths, host, personalize):
        for it in spec_items(spec, paths.languages):
            # The kit's own text travels only where it differs, to keep the page small.
            if it["status"] == "default":
                it["default"] = ""
            out.append(it)
    order = {k: i for i, k in enumerate(KINDS)}
    return sorted(out, key=lambda it: order.get(it["kind"], 99))


# ---------------------------------------------------------------- one change from the page
def plan_change(paths, change, personalize):
    """Return (file id, function(old text) -> new text) for a "kit" change, or raise Refusal.

    change: {"file": file id, "key": the section's key or "" for a whole file, "text", "reset", "confirm"}.
    personalize reads the PERSONALIZE values of a global file's text."""
    fid = str(change.get("file") or "")
    parts = fid.split(":")
    host = parts[1] if len(parts) > 2 else ""
    spec = None
    for h, _label, path in paths.enabled_hosts():
        if h == host:
            spec = next((s for s in file_specs(paths, h, personalize(read_text(path) or "")) if s["id"] == fid), None)
    if spec is None:
        raise Refusal("The service does not write %s." % fid, 403)
    key = str(change.get("key") or "")
    item = next((it for it in spec_items(spec, paths.languages) if it["key"] == key), None)
    if item is None:
        raise Refusal("No text named '%s' in %s." % (key, spec["path"]), 404)
    if item["rail"] and not change.get("confirm"):
        raise Refusal("This text carries a safety rail. Confirm the change first.", 428, key="confirm rail first", args={"rail": item["rail"]},
                      rail=item["rail"])
    reset = bool(change.get("reset"))
    text = str(change.get("text") or "")
    kit = read_text(spec["kit"]) or ""
    if spec["form"] == "sections":
        if not key:
            return fid, lambda old: kit if reset or old is None else _with_eol(_block(text), _eol(old)) + _eol(old)
        new = item["default"] if reset else text
        if reset and not new:
            raise Refusal("The kit has no text for this section.", key="no kit text")
        return fid, lambda old: set_section(old or "", key, new, kit)
    if spec["form"] == "hooks":
        def commands(old):
            current = kit_entries(old, host)
            mod = installer(paths)
            if mod is not None:
                profile = installer_profile(paths, mod)
                manifest = mod.load_manifest(profile.builder)
                record = (manifest.get("files") or {}).get(mod.manifest_key(manifest, spec["path"])) or {}
                approved = mod.stored_text(profile.builder, record.get("whole"))
                if approved:
                    prior = kit_entries(approved.decode("utf-8"), host)
                    python, trail, _block = hook_paths(prior)
                    if python and trail:
                        return python, trail, hook_paths(current or prior)[2]
            return hook_paths(current)

        if reset:
            def fn(old):
                python, trail, block = commands(old)
                return set_hook_entries(old, host, json.loads(kit_hook_text(kit, host, python, trail, block)))
            return fid, fn

        def fn(old):
            python, trail, _block = commands(old)
            allowed = [json.loads(kit_hook_text(kit, host, python, trail, block)) for block in (False, True)]
            return set_hook_entries(old, host, parse_hook_text(text, allowed))
        return fid, fn
    if reset:
        if spec["form"] == "role":
            return fid, lambda old: _with_eol(role_reset(old or "", kit), _eol(old or kit)) + _eol(old or kit)
        return fid, lambda old: kit
    if not _block(text):
        raise Refusal("A kit file cannot be saved empty. Use Reset to the kit's text instead.", key="kit text empty")
    return fid, lambda old: _with_eol(_block(text), _eol(old or kit)) + _eol(old or kit)


# ---------------------------------------------------------------- integrity notice and Kit setup page
def _load_json(path, limit=8 << 20):
    try:
        if os.path.getsize(path) > limit:
            return None
    except OSError:
        return None
    try:
        return json.loads(read_text(path) or "")
    except ValueError:
        return None


def _s(v, n=2000):
    return v[:n] if isinstance(v, str) else ""


def _t(v):
    return v[:MAX_TEXT] if isinstance(v, str) else None


_INSTALLERS = {}


def load_installer(path):
    """Return the kit's installer module loaded from path, or None when it is not one (an older or partial copy).

    The installer owns the manifest and the integrity check, so the hub and the hooks use its code rather than a copy
    of it. Loading leaves no compiled file beside it."""
    try:
        stamp = os.stat(path).st_mtime_ns
    except OSError:
        return None
    got = _INSTALLERS.get(path)
    if got and got[0] == stamp:
        return got[1]
    import importlib.util
    import sys
    keep = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("builder_kit_installer_%d" % len(_INSTALLERS), path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:  # noqa: BLE001
        mod = None
    finally:
        sys.dont_write_bytecode = keep
    if mod is not None and not all(hasattr(mod, n) for n in ("run_check", "repair", "approve_write", "Profile", "Kit")):
        mod = None
    _INSTALLERS[path] = (stamp, mod)
    return mod


def installer(paths):
    """Return the installer beside the kit's copies, or None."""
    root = kit_root(paths)
    return load_installer(os.path.join(root, INSTALLER_NAME)) if root else None


def installer_profile(paths, mod):
    """Return the installer's view of this hub's home and assistant folders."""
    return mod.Profile(home=paths.home, claude_dir=paths.host_home("claude"), codex_dir=paths.host_home("codex"),
                       gemini_dir=paths.host_home("antigravity"), grok_dir=paths.host_home("grok"),
                       cursor_dir=paths.host_home("grok-desktop"), env={})


def installer_kit(paths, mod):
    try:
        return mod.Kit(kit_root(paths))
    except Exception:  # noqa: BLE001
        return None


def check(paths):
    """Run the integrity check when the manifest and the installer are both there; return an error line or ""."""
    mod = installer(paths)
    if mod is None or not os.path.isfile(os.path.join(paths.builder, MANIFEST_NAME)):
        return ""
    try:
        mod.run_check(installer_profile(paths, mod), installer_kit(paths, mod))
    except Exception as exc:  # noqa: BLE001
        # The notice then shows the last report it has; the page must open whatever the check met.
        return "The integrity check could not run: %s" % (str(exc) or exc.__class__.__name__)
    return ""


def repair_map(paths):
    """Return {"repair:<id>": file} for each change the integrity report lists at a place the kit installs a text."""
    mod = installer(paths)
    data = _load_json(os.path.join(paths.builder, INTEGRITY_NAME)) if mod else None
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        return {}
    profile = installer_profile(paths, mod)
    out = {}
    for it in data["items"][:500]:
        if isinstance(it, dict) and _s(it.get("id"), 300) and it.get("host") in mod.HOSTS and isinstance(it.get("file"), str):
            if mod.managed_path(profile, it["host"], it["file"]):
                out["repair:" + it["id"]] = it["file"]
    return out


def record_write(paths, path, before, after, change):
    """Record a change the hub saved to a kit text as approved, so the next check does not report it as outside.

    A failure here never undoes the saved change: the next check then lists it, and the owner can accept it."""
    mod = installer(paths)
    if mod is None or not os.path.isfile(os.path.join(paths.builder, MANIFEST_NAME)):
        return
    enc = lambda t: None if t is None else t.encode("utf-8")
    try:
        mod.approve_write(installer_profile(paths, mod), installer_kit(paths, mod), path, enc(before), enc(after), change)
    except Exception:  # noqa: BLE001
        pass


def record_yours(paths, path, paragraph=None, removed=False):
    """Record a skill or paragraph the owner wrote in the hub as theirs, so updates leave it alone and an outside change
    to it is reported. paragraph names one paragraph inside a kit file; removed says the hub just deleted it.

    Does nothing without a manifest or with an installer older than record_yours; a failure never undoes the save."""
    mod = installer(paths)
    if mod is None or not hasattr(mod, "record_yours") or not os.path.isfile(os.path.join(paths.builder, MANIFEST_NAME)):
        return
    try:
        mod.record_yours(installer_profile(paths, mod), path, paragraph=paragraph, removed=removed, kit=installer_kit(paths, mod))
    except Exception:  # noqa: BLE001
        pass


def repair(paths, item, action):
    """Carry out the owner's choice on one reported change and return the installer's line, or raise Refusal."""
    mod = installer(paths)
    if mod is None:
        raise Refusal("Repairs can be saved once change tracking is installed.", 501, key="repair not ready")
    if action not in mod.REPAIRS:
        raise Refusal("A repair is accept, approved or kit.")
    try:
        return mod.repair(installer_profile(paths, mod), installer_kit(paths, mod), item, action)
    except mod.Refused as exc:
        raise Refusal(str(exc), 409)


def integrity(paths):
    """Return what the integrity notice shows: {"tracking": manifest present, "checked": when, "items": [...]}.

    The check runs first, so the notice is never older than this call. Until ~/.builder/kit-manifest.json exists no
    change is tracked, so the list stays empty whatever else is there."""
    builder = paths.builder
    if not os.path.isfile(os.path.join(builder, MANIFEST_NAME)):
        return {"tracking": False, "checked": "", "items": []}
    error = check(paths)
    data = _load_json(os.path.join(builder, INTEGRITY_NAME))
    out = []
    for it in (data.get("items") if isinstance(data, dict) and isinstance(data.get("items"), list) else [])[:500]:
        if not isinstance(it, dict) or not _s(it.get("id")) or not _s(it.get("file")) or it.get("change") not in CHANGES:
            continue
        out.append({"id": _s(it["id"], 200), "file": _s(it["file"]), "host": _s(it.get("host"), 40), "title": _s(it.get("title"), 200),
                    "kind": it.get("kind") if it.get("kind") in KINDS else "", "change": it["change"], "when": _s(it.get("when"), 40),
                    "approved": _t(it.get("approved")), "current": _t(it.get("current")), "kit": _t(it.get("kit")),
                    "approved_source": "", "approved_when": ""})
    _approval_facts(paths, out)
    return {"tracking": True, "checked": _s((data or {}).get("checked"), 40) if isinstance(data, dict) else "", "items": out,
            "error": error}


def _approval_facts(paths, items):
    """Fill each notice item's approved_source and approved_when from the manifest: who last approved the file's text
    (the installer, a save in the hub, the owner's acceptance) and when, so the page can name "your saved version"."""
    mod = installer(paths)
    if mod is None or not items:
        return
    try:
        m = mod.load_manifest(Path(paths.builder))
        files = m.get("files") or {}
        for it in items:
            rec = files.get(mod.manifest_key(m, it["file"]) or "")
            if isinstance(rec, dict):
                it["approved_source"] = _s(rec.get("source"), 40)
                it["approved_when"] = _s(rec.get("when"), 40)
    except Exception:  # noqa: BLE001  the names are a courtesy; the notice works without them
        pass


# ---------------------------------------------------------------- assistants on and off, and copies side by side
ANSWERS_NAME = "install-answers.md"
LOCATIONS_LINE = re.compile(r"(?m)^-\s+Assistant locations:[ \t]*(.*?)\s*$")
# The words the installer's answers use for each assistant, lower case.
HOST_WORDS = {"claude": ("claude", "claude code"), "codex": ("codex",),
              "antigravity": ("antigravity", "antigravity cli", "antigravity (app and cli)", "agy", "gemini"),
              "grok": ("grok", "grok build", "grok cli", "grok build cli"),
              "grok-desktop": ("grok-desktop", "grok build desktop", "grok build app")}
ASSISTANT_CHANGES = ("assistant-detect", "assistant-location", "assistant-on", "assistant-off")
_LOCATIONS = {}


def _program_folder(folder):
    """True when folder is an application bundle.

    A bundle is a program even though it is a folder, so recording it must not move the assistant's settings."""
    if os.path.basename(folder).lower().endswith(".app"):
        return True
    return os.path.isfile(os.path.join(folder, "Contents", "Info.plist"))


def recorded_settings(builder):
    """Return {host: settings folder} from the `Assistant locations` answer in ~/.builder/install-answers.md.

    Only folders count: a recorded program does not move the assistant's settings. An application bundle is a program.
    Read again when the file changes."""
    path = os.path.join(builder, ANSWERS_NAME)
    try:
        stamp = os.stat(path).st_mtime_ns
    except OSError:
        return {}
    got = _LOCATIONS.get(path)
    if got and got[0] == stamp:
        return got[1]
    m = LOCATIONS_LINE.search(read_text(path) or "")
    out = {}
    for part in (m.group(1) if m else "").split(";"):
        word, _eq, folder = part.partition("=")
        host = next((h for h, words in HOST_WORDS.items() if word.strip().lower() in words), None)
        folder = os.path.expanduser(folder.strip())
        if host and folder and os.path.isdir(folder) and not _program_folder(folder):
            out[host] = os.path.abspath(folder)
    _LOCATIONS[path] = (stamp, out)
    return out


def assistants(paths, hosts):
    """Return one row per assistant the kit knows, for the page's on and off switches.

    hosts is [(key, label)]. Each row is {"key", "label", "state": "on", "off" or "never", "first_time": never turned on,
    "detect": install.detect_host's result or None}. Without an installer that has detect_host, state comes from the
    instruction files alone and detect is None."""
    mod = installer(paths)
    states, rows, profile = {}, [], None
    if mod is not None and hasattr(mod, "detect_host"):
        profile = installer_profile(paths, mod)
        try:
            states = mod.host_states(profile)
        except Exception:  # noqa: BLE001  the switches still show from the instruction files
            states = {}
    enabled = {k for k, _l, _p in paths.enabled_hosts()}
    for key, label in hosts:
        detect = None
        if mod is not None and hasattr(mod, "detect_host"):
            try:
                detect = mod.detect_host(profile, key)
            except Exception:  # noqa: BLE001  one assistant's odd folder must not hide the others
                detect = None
        state = states.get(key) or ("on" if key in enabled else "never")
        row = {"key": key, "label": label, "state": state, "first_time": state == "never", "detect": detect}
        if key == "antigravity" and profile is not None and mod is not None and hasattr(mod, "import_duplicates"):
            # A migration plugin may hold a second copy of the kit. The scan only reports it.
            try:
                dup = mod.import_duplicates(profile, kit_root(paths))
            except Exception:  # noqa: BLE001  the switches still show when the plugin folder cannot be read
                dup = None
            if dup:
                row["import_duplicate"] = dup
        rows.append(row)
    return rows


def assistant_change(paths, change):
    """Carry out one of the page's assistant requests through the installer and return what it says.

    change is {"kind": "assistant-detect" | "assistant-location" | "assistant-on" | "assistant-off", "host", and
    "path" for a location, "choices" ({target: choice}) for on, "confirm" and "keep_yours" for off}. Turning on returns
    the installer's "asks" and changes nothing while a choice is missing. Turning off asks for confirm first (Refusal
    428, so the page asks "are you sure"). Raises Refusal 501 without an installer that can do it, 409 with the
    installer's own words when it refuses."""
    kind, host = str(change.get("kind") or ""), str(change.get("host") or "")
    mod = installer(paths)
    if mod is None or not hasattr(mod, "enable_host"):
        raise Refusal("Turning assistants on and off arrives with the installer.", 501, key="assistants not ready")
    if kind == "assistant-off" and not change.get("confirm"):
        raise Refusal("Turning an assistant off removes every kit text it has. Confirm first.", 428, key="confirm assistant off",
                      args={"host": host})
    profile, kit = installer_profile(paths, mod), installer_kit(paths, mod)
    try:
        if kind == "assistant-detect":
            return mod.detect_host(profile, host)
        if kind == "assistant-location":
            return mod.set_host_location(profile, host, str(change.get("path") or ""))
        if kit is None:
            raise Refusal("The kit's own copies are not here, so nothing can be installed.", 501, key="assistants not ready")
        if kind == "assistant-on":
            picked = change.get("choices")
            picked = {str(k): str(v) for k, v in picked.items()} if isinstance(picked, dict) else None
            return mod.enable_host(profile, kit, host, choices=picked)
        if kind == "assistant-off":
            return mod.disable_host(profile, kit, host, keep_yours=change.get("keep_yours") is not False)
    except mod.Refused as exc:
        raise Refusal(str(exc), 409)
    raise Refusal("Unknown assistant request: %s" % kind)


def _copy_name(fid):
    """Return the part of a kit file id that names the same text in every assistant: "skill:checkpoint", "protocol",
    "hooks", "language:en", or "role:builder-helper" for every assistant's helper role file whatever its format."""
    rest = str(fid).split(":", 2)[2] if str(fid).count(":") >= 2 else str(fid)
    if rest.startswith("role:"):
        return "role:" + os.path.splitext(rest[5:])[0].replace("_", "-")
    return rest


def copies(hosts):
    """Return every instruction once, with each enabled assistant's copy of it side by side.

    hosts is hub_service.state()'s "hosts" list. Each entry is {"id", "kind", "key", "title", "tkey", "item", "rail",
    "hosts": the assistants that have it active, "differs": whether those copies differ, "tokens": the estimate of its
    largest active copy, "roles" and "start" as instruction_roles gives them, "copies": {host: {"path", "file", "key", "status", "text", "tref", "default", "dref",
    "tokens"}}}. "file" and "key" name the copy in a change; "default"
    is the kit's original for that copy where it differs from the copy, else empty. A long text travels as "tref" or
    "dref", the key of the state's shared "texts", as in "hosts"."""
    out, index = [], {}
    for h in hosts:
        rows = [("core:" + it["key"], "core", it, h["file"], "global:" + h["key"]) for it in h.get("items") or []]
        rows += [("kit:%s:%s" % (_copy_name(it["file"]), it["key"]), it["kind"], it, it["path"], it["file"]) for it in h.get("kit") or []]
        for gid, kind, it, path, fid in rows:
            if gid not in index:
                index[gid] = {"id": gid, "kind": kind, "key": it["key"], "title": it.get("title") or "", "tkey": it.get("tkey") or "",
                              "item": it.get("item") or "", "rail": it.get("rail") or "", "copies": {},
                              "name": "" if kind == "core" else _copy_name(it["file"]), "skill_roles": []}
                out.append(index[gid])
            if not index[gid]["skill_roles"]:
                index[gid]["skill_roles"] = list(it.get("roles") or [])
            # A paragraph of the global file always carries its kit text; an unchanged one needs none beside it.
            default = "" if kind == "core" and it.get("status") == "default" else it.get("default") or ""
            # A long text has moved to the shared texts by now, so its weight comes from the estimate made before.
            tokens = it["tokens"] if "tokens" in it else estimate_tokens(it.get("text"))
            index[gid]["copies"][h["key"]] = {"path": path, "file": fid, "key": it["key"], "status": it.get("status") or "",
                                             "text": it.get("text") or "", "tref": it.get("tref") or "", "default": default,
                                             "dref": it.get("dref") or "", "tokens": tokens}
    for c in out:
        active = {k: v for k, v in c["copies"].items() if v["status"] != "removed"}
        c["hosts"] = list(active)
        c["differs"] = len({v["tref"] or _norm(v["text"]) for v in active.values()}) > 1
        c["tokens"] = max([copy_weight(v) for v in c["copies"].values()] or [0])
        c["roles"], c["start"] = instruction_roles(c["kind"], c.pop("name"), c["rail"], c["item"], c.pop("skill_roles"))
    # A role file, where one is installed, is what its role starts with; the role skill then waits until it is needed.
    filed = {r for c in out if c["start"] and c["kind"] == "roles" and c["id"].startswith("kit:role:") for r in c["roles"]}
    for c in out:
        if c["kind"] == "roles" and c["id"].startswith("kit:skill:role-") and set(c["roles"]) & filed:
            c["start"] = False
    return out


def _plan(data):
    """Return the install plan in the shape the page reads, or None for a file that is not one."""
    if not isinstance(data, dict) or data.get("kind") not in PLAN_KINDS or not isinstance(data.get("actions"), list):
        return None
    acts = []
    for a in data["actions"][:2000]:
        if not isinstance(a, dict) or a.get("action") not in PLAN_ACTIONS or not _s(a.get("target")):
            continue
        choices = [c for c in (a.get("choices") or []) if c in PLAN_CHOICES] if isinstance(a.get("choices"), list) else []
        conflict = bool(a.get("conflict")) and bool(choices)
        acts.append({"id": _s(a.get("id"), 200) or _s(a["target"]), "action": a["action"], "target": _s(a["target"]), "host": _s(a.get("host"), 40),
                     "kind": a.get("kind") if a.get("kind") in KINDS else "", "reason": _s(a.get("reason")), "diff": _t(a.get("diff")) or "",
                     "conflict": conflict, "choices": choices, "choice": a.get("choice") if a.get("choice") in choices else ""})
    return {"kind": data["kind"], "kit_version": _s(data.get("kit_version"), 40), "from_version": _s(data.get("from_version"), 40),
            "created": _s(data.get("created"), 40), "project": _s(data.get("project")), "file": _s(data.get("file")), "actions": acts}


def setup(paths):
    """Return what the Kit setup page shows besides the installed files: whether the installer is there, the last
    install or update from the manifest, and the plan waiting to be applied."""
    root = kit_root(paths)
    installer = bool(root) and os.path.isfile(os.path.join(root, INSTALLER_NAME))
    manifest = _load_json(os.path.join(paths.builder, MANIFEST_NAME))
    last = manifest.get("last") if isinstance(manifest, dict) and isinstance(manifest.get("last"), dict) else None
    if last is not None:
        last = {"action": last.get("action") if last.get("action") in PLAN_KINDS else "", "version": _s(last.get("version"), 40),
                "when": _s(last.get("when"), 40)}
    plan_path = os.path.join(paths.builder, PLAN_NAME)
    plan = _plan(_load_json(plan_path)) if installer else None
    return {"installer": installer, "tracking": manifest is not None, "last": last, "plan": plan, "plan_file": plan_path}
