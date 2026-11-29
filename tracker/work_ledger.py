# ABOUTME: Ties each piece of assistant usage and each record event to a task, and sums tasks into plans and the project.
# ABOUTME: Pure functions over plain data, so the sums can be checked without logs, records or a page.
"""The work ledger of a Builder project.

Input is plain data the tracker gathers: the tasks of the status record, usage units read from the assistants' logs
(one per helper session or per stretch of an orchestrator session between two checkpoints) and record events (Worked
lines, journal entries, decisions with a TASK field, reviews). build() returns metrics per task, per plan, for work not
tied to a task, and for the project. Tokens, tools, decisions, reviews and cost of a plan are the sums of its tasks; the
project's are the sums of its plans plus the work not tied to a task. Agents and sessions are counted as distinct
names and ids, so a session that worked on two tasks counts once in their plan.
"""

import re
from datetime import datetime, timezone

USAGE_FIELDS = ("input", "output", "cache_write", "cache_read")
ROLES = ("orchestrator", "helper", "reviewer")
UNTIED = "__untied__"
# A task reference shorter than this is not matched by its start alone: "UI" would match too many titles.
PREFIX_MIN = 8


def norm(text):
    """Return text as it is compared: lower case, without Markdown marks, quotes or repeated spaces."""
    text = re.sub(r"[*_`\"'“”‘’]", "", text or "")
    return " ".join(text.lower().split()).strip(" .:;,")


def slug(text):
    """Return the letters and digits of text in lower case, joined by underscores, as Codex task names are written."""
    return "_".join(re.findall(r"[^\W_]+", (text or "").lower()))


def split_ref(text):
    """Split a task reference "<plan> / <task title>" into (plan, title); a reference without a plan gives ("", text)."""
    text = (text or "").strip()
    m = re.match(r"^(.+?)\s+/\s+(.+)$", text)
    return (m.group(1).strip(), m.group(2).strip()) if m else ("", text)


def parse_task_line(value):
    """Read a journal Task line, "<plan> / <task title>, <codename> (<role>)", into {"plan", "title", "who", "role"}.

    Each part may be missing: a line without a role keeps its last comma part in the title, because a title may hold
    commas of its own while a codename comes only before a role."""
    value = (value or "").strip()
    role, who = "", ""
    m = re.match(r"^(.*?)\s*[(（]\s*([^()（）]+?)\s*[)）]\s*[.。]?$", value)
    # Only a kit role closes the line; any other words in brackets belong to the title.
    if m and m.group(2).strip().lower() in ROLES:
        value, role = m.group(1), m.group(2).strip().lower()
        parts = re.split(r"\s*[,，、،]\s*", value)
        if len(parts) > 1:
            who, value = parts[-1].strip(), ", ".join(parts[:-1])
    plan, title = split_ref(value)
    return {"plan": plan, "title": title, "who": who, "role": role}


class TaskIndex:
    """Find the status record's task that a reference names.

    tasks: [{"key", "title", "plan"}]. A reference matches a task whose title it names exactly (compared by norm); among
    several, the one in the named plan wins. Then a Codex-style slug of the title, then a unique title that starts the
    reference or that the reference starts. Anything else becomes a task of its own that the record no longer holds,
    keyed by plan and title, so its work stays visible instead of being guessed onto another task."""

    def __init__(self, tasks):
        self.tasks = list(tasks)
        self.by_title, self.by_slug = {}, {}
        for t in self.tasks:
            self.by_title.setdefault(norm(t["title"]), []).append(t)
            self.by_slug.setdefault(slug(t["title"]), []).append(t)
        self.ghosts = {}

    def _pick(self, found, plan):
        if len(found) > 1 and plan:
            inplan = [t for t in found if norm(t.get("plan")) == norm(plan)]
            if inplan:
                return inplan[0]
        return found[0] if found else None

    def find(self, title, plan=""):
        """Return the task a reference names, or a task kept only in the ledger; None for an empty reference."""
        if not norm(title):
            return None
        hit = self._pick(self.by_title.get(norm(title), []), plan)
        if hit is None:
            hit = self._pick(self.by_slug.get(slug(title), []), plan)
        if hit is None:
            want = norm(title)
            starts = [t for t in self.tasks if len(norm(t["title"])) >= PREFIX_MIN and len(want) >= PREFIX_MIN
                      and (want.startswith(norm(t["title"])) or norm(t["title"]).startswith(want))]
            if len(starts) == 1:
                hit = starts[0]
        if hit is not None:
            return hit
        gk = "ledger:%s/%s" % (norm(plan), norm(title))
        if gk not in self.ghosts:
            self.ghosts[gk] = {"key": gk, "title": title.strip(), "plan": plan.strip(), "ghost": True}
        return self.ghosts[gk]


def empty_metrics():
    """Return the figures of a task, plan or the project before anything was added."""
    return {"agents": {}, "sessions": set(), "models": {}, "tools": {}, "decisions": 0, "reviews": [], "first": 0.0,
            "last": 0.0, "log": [], "days": {}, "adays": {}, "by_assistant": {}, "helpers": 0}


def _add_models(dst, models):
    for m, v in (models or {}).items():
        d = dst.setdefault(m, {"calls": 0, "input": 0, "output": 0, "cache_write": 0, "cache_read": 0})
        for k in d:
            d[k] += int((v or {}).get(k) or 0)


def tokens_of(models):
    """Return all tokens of a {model: usage} map: input, output, cache written and cache read."""
    return sum(int((v or {}).get(f) or 0) for v in (models or {}).values() for f in USAGE_FIELDS)


def _seen(m, t):
    if t:
        m["first"] = min(m["first"], t) if m["first"] else t
        m["last"] = max(m["last"], t)


def _agent(m, who, role, session, assistant):
    """Note an agent: by codename when one is known, otherwise by its session, with each role it had."""
    key = ("name", who.lower()) if who else ("session", session or "")
    a = m["agents"].setdefault(key, {"who": who, "roles": set(), "assistants": set(), "sessions": set()})
    if role:
        a["roles"].add(role)
    if assistant:
        a["assistants"].add(assistant)
    if session:
        a["sessions"].add(session)


def add_unit(m, u):
    """Add one usage unit to a set of figures, with a log line."""
    _add_models(m["models"], u.get("models"))
    for name, n in (u.get("tools") or {}).items():
        m["tools"][name] = m["tools"].get(name, 0) + int(n or 0)
    for d, n in (u.get("days") or {}).items():
        m["days"][d] = m["days"].get(d, 0) + int(n or 0)
    a = u.get("assistant") or ""
    if a:
        _add_models(m["by_assistant"].setdefault(a, {}), u.get("models"))
        ad = m["adays"].setdefault(a, {})
        for d, n in (u.get("days") or {}).items():
            ad[d] = ad.get(d, 0) + int(n or 0)
    if u.get("session"):
        m["sessions"].add(u["session"])
    if u.get("kind") == "helper":
        m["helpers"] += 1
    _agent(m, u.get("who") or "", u.get("role") or "", u.get("agent") or u.get("session") or "", a)
    _seen(m, u.get("t0"))
    _seen(m, u.get("t1"))
    m["log"].append({"t": u.get("t1") or u.get("t0") or 0, "t0": u.get("t0") or 0, "kind": "helper" if u.get("kind") == "helper" else "session",
                     "who": u.get("who") or "", "role": u.get("role") or "", "assistant": a, "text": u.get("label") or "",
                     "tokens": tokens_of(u.get("models")), "tools": sum(int(n or 0) for n in (u.get("tools") or {}).values()),
                     "how": u.get("how") or "", "why": u.get("why") or "", "task": u.get("_task"), "plan": u.get("_plan")})


def add_event(m, ev):
    """Add one record event (worked, journal, decision or review) to a set of figures, with a log line."""
    kind = ev.get("kind")
    if kind == "decision":
        m["decisions"] += 1
    elif kind == "review":
        m["reviews"].append({"result": ev.get("result") or "", "who": ev.get("who") or "", "t": ev.get("t") or 0})
    if ev.get("who"):
        _agent(m, ev["who"], ev.get("role") or ("reviewer" if kind == "review" else ""), "", "")
    _seen(m, ev.get("t"))
    m["log"].append({"t": ev.get("t") or 0, "t0": ev.get("t") or 0, "kind": kind, "who": ev.get("who") or "", "role": ev.get("role") or "",
                     "assistant": "", "text": ev.get("text") or "", "tokens": 0, "tools": 0, "result": ev.get("result") or "",
                     "anchor": ev.get("anchor") or "", "day": ev.get("day") or "", "task": ev.get("_task"), "plan": ev.get("_plan")})


def merge(dst, src):
    """Add the figures of src into dst: sums for usage, tools, decisions and reviews, unions for agents and sessions."""
    _add_models(dst["models"], src["models"])
    for name, n in src["tools"].items():
        dst["tools"][name] = dst["tools"].get(name, 0) + n
    for d, n in src["days"].items():
        dst["days"][d] = dst["days"].get(d, 0) + n
    for a, ms in src["by_assistant"].items():
        _add_models(dst["by_assistant"].setdefault(a, {}), ms)
    for a, ds in src["adays"].items():
        ad = dst["adays"].setdefault(a, {})
        for d, n in ds.items():
            ad[d] = ad.get(d, 0) + n
    dst["sessions"] |= src["sessions"]
    dst["decisions"] += src["decisions"]
    dst["reviews"] += src["reviews"]
    dst["helpers"] += src["helpers"]
    for key, a in src["agents"].items():
        b = dst["agents"].setdefault(key, {"who": a["who"], "roles": set(), "assistants": set(), "sessions": set()})
        b["roles"] |= a["roles"]
        b["assistants"] |= a["assistants"]
        b["sessions"] |= a["sessions"]
    _seen(dst, src["first"])
    _seen(dst, src["last"])
    dst["log"] += src["log"]


def agents_view(m):
    """Return (count, [{"who", "roles", "assistants"}]) for a set of figures.

    A helper known only from its session (its log names no codename) may be the same agent as a helper a Worked line
    names, so per role the unnamed sessions count only beyond the named agents of that role that no log session holds."""
    named = [a for k, a in m["agents"].items() if k[0] == "name"]
    unnamed = [a for k, a in m["agents"].items() if k[0] == "session"]
    keep = []
    for role in sorted({r for a in unnamed for r in a["roles"]} | {""}):
        group = [a for a in unnamed if (min(a["roles"]) if a["roles"] else "") == role]
        spare = len([a for a in named if role in a["roles"] and not a["sessions"]]) if role else 0
        keep += group[spare:]
    shown = sorted(named, key=lambda a: a["who"].lower()) + keep
    return len(shown), [{"who": a["who"], "roles": sorted(a["roles"], key=lambda r: ROLES.index(r) if r in ROLES else 9),
                         "assistants": sorted(a["assistants"])} for a in shown]


def roles_count(m):
    """Return {role: number of agents} for a set of figures, from agents_view."""
    out = {}
    for a in agents_view(m)[1]:
        for r in a["roles"] or ["unknown"]:
            out[r] = out.get(r, 0) + 1
    return out


def epoch(value):
    """Return epoch seconds of an ISO time or a YYYY-MM-DD day (noon UTC, so a day sorts inside itself), or 0."""
    if isinstance(value, (int, float)):
        return float(value)
    s = (value or "").strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return datetime(int(s[:4]), int(s[5:7]), int(s[8:10]), 12, tzinfo=timezone.utc).timestamp()
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def build(tasks, units, events):
    """Return the ledger: {"tasks": {key: figures}, "plans": {plan key: figures}, "untied": figures, "project": figures,
    "task_info": {key: task}, "plan_names": {plan key: name}}.

    tasks: the status record's tasks as {"key", "title", "plan"} (plan '' when the task names none).
    units: usage, each with "ref" ({"title", "plan"} or None), "assistant", "kind" (orchestrator or helper), "session",
        "who", "role", "models", "tools", "days", "t0", "t1" (epoch), and "why" when it is tied to no task.
    events: record events, each with "kind", "ref", "who", "role", "t" (epoch) and "text".
    A unit or event whose reference names no task of the record is kept under a task of its own (see TaskIndex)."""
    index = TaskIndex(tasks)
    per_task, untied = {}, empty_metrics()
    info = {t["key"]: t for t in tasks}

    def target(ref):
        if not ref or not norm(ref.get("title")):
            return None
        t = index.find(ref.get("title"), ref.get("plan") or "")
        info.setdefault(t["key"], t)
        return t

    for u in units:
        t = target(u.get("ref"))
        if t is None:
            add_unit(untied, dict(u, _task=None, _plan=None))
        else:
            add_unit(per_task.setdefault(t["key"], empty_metrics()), dict(u, _task=t["key"], _plan=norm(t.get("plan"))))
    for ev in events:
        t = target(ev.get("ref"))
        if t is None:
            continue
        add_event(per_task.setdefault(t["key"], empty_metrics()), dict(ev, _task=t["key"], _plan=norm(t.get("plan"))))
    plans, names = {}, {}
    for key, t in info.items():
        pk = norm(t.get("plan"))
        names.setdefault(pk, (t.get("plan") or "").strip())
        dst = plans.setdefault(pk, empty_metrics())
        if key in per_task:
            merge(dst, per_task[key])
    project = empty_metrics()
    for pm in plans.values():
        merge(project, pm)
    merge(project, untied)
    for m in list(per_task.values()) + list(plans.values()) + [untied, project]:
        m["log"].sort(key=lambda r: (r["t"] or 0, r["kind"]))
    return {"tasks": per_task, "plans": plans, "untied": untied, "project": project, "task_info": info, "plan_names": names, "index": index}


def totals(m, cost=None):
    """Return the plain figures of a set of figures: tokens by kind, tool uses, decisions, reviews, sessions, agents,
    first and last activity, and the estimated cost when a cost function of a {model: usage} map is given."""
    t = {f: sum(int(v.get(f) or 0) for v in m["models"].values()) for f in USAGE_FIELDS}
    out = dict(t, tokens=sum(t.values()), tool_uses=sum(m["tools"].values()), decisions=m["decisions"],
               reviews=len(m["reviews"]), sessions=len(m["sessions"]), agents=agents_view(m)[0], first=m["first"], last=m["last"],
               helpers=m["helpers"])
    if cost is not None:
        out["cost"] = cost(m["models"])
    return out
