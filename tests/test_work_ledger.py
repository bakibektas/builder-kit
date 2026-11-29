# ABOUTME: Tests the work ledger: usage and record events tied to tasks, plans summed from tasks, the project from plans.
# ABOUTME: Uses made-up Claude Code, Codex and Antigravity CLI logs in a sandboxed profile, never real logs.
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from log_fixtures import antigravity_index, claude_dir, compact, iso, jsonl

KIT = Path(__file__).resolve().parents[1]
TRACKER = KIT / "tracker"


def load_ledger():
    spec = importlib.util.spec_from_file_location("work_ledger_under_test", TRACKER / "work_ledger.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WL = load_ledger()
PLAN = "Launch the shop"


def usage(n, out=0):
    return {"m": {"calls": 1, "input": n, "output": out, "cache_write": 0, "cache_read": 0}}


class TestLedgerModule(unittest.TestCase):
    def test_task_line_parts(self):
        self.assertEqual(WL.parse_task_line("Launch the shop / Build the cart, Quiet Anvil (orchestrator)"),
                         {"plan": "Launch the shop", "title": "Build the cart", "who": "Quiet Anvil", "role": "orchestrator"})
        # A title may hold commas and brackets of its own; only a kit role closes the line.
        self.assertEqual(WL.parse_task_line("Shop / Fix tax, VAT (urgent)"),
                         {"plan": "Shop", "title": "Fix tax, VAT (urgent)", "who": "", "role": ""})
        self.assertEqual(WL.parse_task_line("Write the terms")["title"], "Write the terms")

    def test_task_index_matches_title_slug_and_keeps_unknown_tasks(self):
        idx = WL.TaskIndex([{"key": "a", "title": "Build the **cart**", "plan": "Shop"}, {"key": "b", "title": "Build the cart", "plan": "Blog"},
                            {"key": "c", "title": "Write the terms", "plan": "Shop"}])
        self.assertEqual(idx.find("build the cart", "Blog")["key"], "b")
        self.assertEqual(idx.find("write_the_terms")["key"], "c")
        ghost = idx.find("Order the boxes", "Shop")
        self.assertTrue(ghost["ghost"])
        self.assertIs(idx.find("order the boxes", "shop"), ghost)
        self.assertIsNone(idx.find("  "))

    def test_plans_sum_their_tasks_and_the_project_adds_untied_work(self):
        tasks = [{"key": "t1", "title": "Build the cart", "plan": "Shop"}, {"key": "t2", "title": "Write the terms", "plan": "Shop"},
                 {"key": "t3", "title": "Draft a post", "plan": "Blog"}]
        units = [
            {"assistant": "claude", "kind": "orchestrator", "session": "s1", "ref": {"title": "Build the cart", "plan": "Shop"}, "who": "Quiet Anvil",
             "role": "orchestrator", "models": usage(100), "tools": {"Edit": 2}, "days": {"2026-11-28": 100}, "t0": 10.0, "t1": 20.0},
            {"assistant": "codex", "kind": "helper", "session": "s1", "agent": "h1", "ref": {"title": "write_the_terms", "plan": ""}, "role": "reviewer",
             "models": usage(40), "tools": {"Read": 1}, "days": {"2026-11-28": 40}, "t0": 30.0, "t1": 40.0},
            {"assistant": "antigravity", "kind": "orchestrator", "session": "s2", "ref": {"title": "Draft a post", "plan": "Blog"}, "who": "Calm Owl",
             "role": "orchestrator", "models": usage(7), "tools": {}, "days": {"2026-11-29": 7}, "t0": 50.0, "t1": 60.0},
            {"assistant": "claude", "kind": "orchestrator", "session": "s3", "ref": None, "why": "no checkpoint", "models": usage(5), "tools": {"Bash": 1},
             "days": {"2026-11-29": 5}, "t0": 70.0, "t1": 80.0},
            {"assistant": "claude", "kind": "orchestrator", "session": "s4", "ref": {"title": "Order boxes", "plan": "Shop"}, "models": usage(3),
             "tools": {}, "days": {"2026-11-29": 3}, "t0": 90.0, "t1": 91.0},
        ]
        events = [{"kind": "decision", "ref": {"title": "Build the cart", "plan": ""}, "t": 15.0, "text": "D1"},
                  {"kind": "review", "ref": {"title": "Write the terms", "plan": "Shop"}, "who": "Calm Owl", "role": "reviewer", "result": "passed", "t": 45.0},
                  {"kind": "worked", "ref": {"title": "Build the cart", "plan": "Shop"}, "who": "Quiet Anvil", "role": "orchestrator", "t": 12.0}]
        L = WL.build(tasks, units, events)
        tot = lambda m: WL.totals(m, lambda models: WL.tokens_of(models) / 1000.0)
        project, untied = tot(L["project"]), tot(L["untied"])
        plans = {k: tot(m) for k, m in L["plans"].items()}
        for field in ("tokens", "input", "output", "tool_uses", "decisions", "reviews", "cost", "helpers"):
            with self.subTest(field=field):
                self.assertAlmostEqual(project[field], sum(p[field] for p in plans.values()) + untied[field])
                for pk, pm in L["plans"].items():
                    keys = [k for k, t in L["task_info"].items() if WL.norm(t.get("plan")) == pk]
                    self.assertAlmostEqual(tot(pm)[field], sum(tot(L["tasks"][k])[field] for k in keys if k in L["tasks"]))
        self.assertEqual(project["tokens"], 155)
        self.assertEqual(plans["shop"]["tokens"], 143)
        self.assertEqual(untied["tokens"], 5)
        self.assertEqual(sum(L["project"]["days"].values()), 155)
        self.assertEqual({a: sum(d.values()) for a, d in L["project"]["adays"].items()}, {"claude": 108, "codex": 40, "antigravity": 7})
        # A reference to a task the record no longer holds keeps its work under that task, in its plan.
        ghost = next(k for k, t in L["task_info"].items() if t.get("ghost"))
        self.assertEqual(tot(L["tasks"][ghost])["tokens"], 3)
        cart = L["tasks"]["t1"]
        self.assertEqual([r["kind"] for r in cart["log"]], ["worked", "decision", "session"])
        self.assertEqual(WL.agents_view(cart)[1], [{"who": "Quiet Anvil", "roles": ["orchestrator"], "assistants": ["claude"]}])
        self.assertEqual(plans["shop"]["sessions"], 2)  # s1 worked on two tasks of the plan and counts once
        self.assertEqual(project["sessions"], 4)

    def test_an_unnamed_helper_session_and_a_named_helper_without_a_log_count_once(self):
        m = WL.empty_metrics()
        WL.add_unit(m, {"kind": "helper", "session": "s1", "agent": "h1", "role": "helper", "models": usage(1), "assistant": "claude"})
        WL.add_event(m, {"kind": "worked", "who": "Swift Heron", "role": "helper", "t": 1.0})
        WL.add_event(m, {"kind": "worked", "who": "Quiet Anvil", "role": "orchestrator", "t": 1.0})
        n, ags = WL.agents_view(m)
        self.assertEqual(n, 2)
        self.assertEqual(WL.roles_count(m), {"helper": 1, "orchestrator": 1})


STATUS = """# Status

## Project

**Project id:** ledger-shop-2026-11-29
**Project root:** {root}
**Name:** Corner shop
**About:** A small web shop.

## Now

**Focus:** Launch the shop.
**Next action:** Finish the cart.
**Blocked on:** nothing

## Plans

### Launch the shop
- Goal: Open the shop
- Definition: Customers can buy
- State: active

## Tasks

- [ ] [P1] [plan: Launch the shop] Build the cart: Customers can pay (doing; owner: Quiet Anvil)
  - Accept: The cart totals the items
  - Worked: 2026-11-29 Quiet Anvil (orchestrator)
  - Worked: 2026-11-29 helper (helper)
- [ ] [P2] [plan: Launch the shop] Write the terms: Legal text (review; owner: Quiet Anvil)
  - Accept: The terms page exists
  - Review: requested
- [ ] [P2] [plan: Launch the shop] Pick a font: Brand look (doing; owner: Copper Finch)
  - Accept: One font is chosen
"""

JOURNAL = """# Journal

### 2026-11-29: Review: Write the terms, Calm Owl
- **Task:** Launch the shop / Write the terms, Calm Owl (reviewer)
- **Result:** passed
- **Findings:** The terms page exists: met.

### 2026-11-29: Opus, Quiet Anvil
- **Task:** Launch the shop / Build the cart, Quiet Anvil (orchestrator)
- **Summary:** The cart totals work.
"""

DECISIONS = """# Decisions

2026-11-29 | agent-decision | D2: Totals include tax | WHY: The law asks for it | TAGS: product | TASK: Build the cart
2026-11-29 | agent-decision | D1: Use a sans font | WHY: Readable | TAGS: design | TASK: Pick a font
"""


def claude_reply(cwd, t, mid, inp, out, content):
    return {"type": "assistant", "cwd": str(cwd), "timestamp": iso(t),
            "message": {"id": mid, "model": "claude-sonnet-5-5", "content": content, "usage": {"input_tokens": inp, "output_tokens": out}}}


def write_logs(profile, project, now):
    """Write one project's logs for all three assistants. Returns the tokens each task must get, and the untied total."""
    folder = claude_dir(profile, project)
    journal_write = {"type": "tool_use", "id": "tool-w", "name": "Write", "input": {
        "file_path": str(project / "docs" / "JOURNAL.md"),
        "content": "### 2026-11-29: Opus, Quiet Anvil\n- **Task:** Launch the shop / Build the cart, Quiet Anvil (orchestrator)\n"}}
    # The orchestrator: two replies up to its checkpoint (Build the cart), one after it (not tied).
    jsonl(folder / "s1.jsonl", [
        {"type": "user", "cwd": str(project), "timestamp": iso(now), "message": {"role": "user", "content": "Build the cart"}},
        claude_reply(project, now + 1, "m1", 100, 10, [{"type": "text", "text": "Quiet Anvil [O] Starting."}]),
        claude_reply(project, now + 10, "m2", 200, 500, [journal_write]),
        {"type": "user", "cwd": str(project), "timestamp": iso(now + 11), "message": {"content": [{"type": "tool_result", "tool_use_id": "tool-w", "content": "ok"}]}},
        claude_reply(project, now + 20, "m3", 50, 5, [{"type": "text", "text": "checkpoint"}]),
    ])
    sub = folder / "s1" / "subagents"
    jsonl(sub / "agent-h1.jsonl", [
        {"type": "user", "cwd": str(project), "timestamp": iso(now + 12), "message": {"role": "user", "content":
                                                                                   "Task: Launch the shop / Write the terms\nRole: reviewer\nAccept: The terms page exists"}},
        claude_reply(project, now + 13, "h1", 30, 7, [{"type": "tool_use", "id": "tool-r", "name": "Read", "input": {}}]),
    ])
    (sub / "agent-h1.meta.json").write_text(json.dumps({"agentType": "builder-reviewer", "description": "Review the terms"}), encoding="utf-8")
    jsonl(sub / "agent-h2.jsonl", [
        {"type": "user", "cwd": str(project), "timestamp": iso(now + 14), "message": {"role": "user", "content": "Tidy the notes please"}},
        claude_reply(project, now + 15, "h2", 4, 1, [{"type": "text", "text": "ok"}]),
    ])
    # A session the tracker's hooks recorded: 600 tokens under Pick a font; the 400 the hooks missed stay not tied.
    jsonl(folder / "s2.jsonl", [
        claude_reply(project, now + 30, "n1", 600, 0, [{"type": "text", "text": "a"}]),
        claude_reply(project, now + 31, "n2", 400, 0, [{"type": "text", "text": "b"}]),
    ])
    usage_log = project / "artifacts" / "usage-log.jsonl"
    usage_log.parent.mkdir(parents=True, exist_ok=True)
    usage_log.write_text(compact({"kind": "turn", "ts": iso(now + 30), "session_id": "s2", "codename": "Copper Finch", "task": "Pick a font",
                                  "epic": PLAN, "models": {"claude-sonnet-5-5": {"calls": 1, "input": 600, "output": 0, "cache_write": 0, "cache_read": 0}},
                                  "tool_uses": 0, "tools": {}, "first_ts": iso(now + 30), "last_ts": iso(now + 30)}) + "\n", encoding="utf-8")

    # Codex: the orchestrator's patch writes a checkpoint (Pick a font); the growth after it is not tied.
    day = time.strftime("%Y/%m/%d", time.localtime(now))
    cdir = profile / ".codex" / "sessions" / day
    patch = {"input": "*** Begin Patch\n*** Update File: docs/JOURNAL.md\n+### 2026-11-29: gpt, Copper Finch\n"
                      "+- **Task:** Launch the shop / Pick a font, Copper Finch (orchestrator)\n*** End Patch"}
    limits = {"limit_id": "codex", "primary": {"used_percent": 36.0, "window_minutes": 10080, "resets_at": int(now + 3 * 86400)},
              "secondary": {"used_percent": 12.0, "window_minutes": 300, "resets_at": int(now + 3 * 3600)}}
    jsonl(cdir / "rollout-c1.jsonl", [
        {"timestamp": iso(now), "type": "session_meta", "payload": {"id": "c1", "cwd": str(project), "cli_version": "0.0.0"}},
        {"timestamp": iso(now), "type": "turn_context", "payload": {"cwd": str(project), "model": "gpt-test"}},
        {"timestamp": iso(now + 1), "type": "response_item", "payload": {"type": "message", "role": "assistant",
                                                                          "content": [{"type": "output_text", "text": "Copper Finch [O] On it."}]}},
        {"timestamp": iso(now + 2), "type": "response_item", "payload": {"type": "custom_tool_call", "name": "apply_patch", "input": patch["input"]}},
        {"timestamp": iso(now + 3), "type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {
            "input_tokens": 1000, "cached_input_tokens": 400, "output_tokens": 100, "total_tokens": 1100}}}},
        {"timestamp": iso(now + 4), "type": "event_msg", "payload": {"type": "token_count", "rate_limits": limits, "info": {"total_token_usage": {
            "input_tokens": 1500, "cached_input_tokens": 600, "output_tokens": 150, "total_tokens": 1650}}}},
    ])
    # A Codex helper: its brief is encrypted, so its task comes from its task name; its role from the kit role type.
    jsonl(cdir / "rollout-c2.jsonl", [
        {"timestamp": iso(now + 5), "type": "session_meta", "payload": {"id": "c2", "cwd": str(project), "source": {"subagent": {"thread_spawn": {
            "parent_thread_id": "c1", "depth": 1, "agent_path": "root/write_the_terms_reviewer", "agent_nickname": "Euler", "agent_role": "builder_reviewer"}}}}},
        {"timestamp": iso(now + 5), "type": "turn_context", "payload": {"cwd": str(project), "model": "gpt-test"}},
        {"timestamp": iso(now + 5), "type": "response_item", "payload": {"type": "message", "role": "user",
                                                                          "content": [{"type": "input_text", "text": "gAAAAABencrypted"}]}},
        {"timestamp": iso(now + 6), "type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {
            "input_tokens": 300, "cached_input_tokens": 100, "output_tokens": 20, "total_tokens": 320}}}},
    ])

    # Antigravity CLI: an orchestrator whose tool call writes a checkpoint, and a helper whose first step carries its brief.
    antigravity_index(profile, {"conv-orch": project, "conv-help": project})

    def step(index, t, inp, cache, out, rest, kind="PLANNER_RESPONSE", source="MODEL"):
        head = {"step_index": index, "source": source, "type": kind, "status": "DONE", "created_at": iso(t), "model": "gemini-test",
                "input_tokens": inp, "cache_read_tokens": cache, "output_tokens": out}
        return compact(head)[:-1] + rest + "}\n"
    calls = json.dumps([{"name": "write_to_file", "args": {"TargetFile": "docs/JOURNAL.md", "CodeContent":
                                                          "### 2026-11-29: Gemini, Calm Owl\n- **Task:** Launch the shop / Build the cart, Calm Owl (orchestrator)\n"}}])
    brain = profile / ".gemini" / "antigravity-cli" / "brain"
    orch = brain / "conv-orch" / ".system_generated" / "logs" / "chunks" / "transcript_full"
    orch.mkdir(parents=True)
    (orch / "00000000.jsonl").write_bytes((
        compact({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE", "created_at": iso(now), "content": "go"}) + "\n"
        + step(1, now + 1, 40, 10, 5, ',"content":"Calm Owl [O] Working.","tool_calls":' + calls)
        + step(2, now + 2, 20, 0, 2, ',"content":"done"')).encode("utf-8"))
    helper = brain / "conv-help" / ".system_generated" / "logs" / "chunks" / "transcript_full"
    helper.mkdir(parents=True)
    (helper / "00000000.jsonl").write_bytes((
        compact({"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "status": "DONE", "created_at": iso(now + 3),
                 "content": "sender=conv-orch\nTask: Launch the shop / Build the cart\nRole: helper\nTotal the cart."}) + "\n"
        + step(1, now + 4, 70, 0, 7, ',"content":"Done."')).encode("utf-8"))
    return {"Build the cart": 810 + 55 + 77, "Write the terms": 37 + 320, "Pick a font": 600 + 1100}, 55 + 5 + 400 + 550 + 22


class TestCodexForkedHelper(unittest.TestCase):
    """A Codex helper started with its parent's history copies the parent's turns into its own log first."""

    def test_the_copied_parent_turns_are_not_the_helpers_own(self):
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("trail_under_test", TRACKER / "trail.py")
        trail = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(trail)
        now = time.time() - 600
        temporary = tempfile.TemporaryDirectory(prefix="builder-fork-")
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "rollout-fork.jsonl"

        def msg(t, role, text):
            return {"timestamp": iso(t), "type": "response_item", "payload": {"type": "message", "role": role,
                                                                              "content": [{"type": "input_text", "text": text}]}}
        jsonl(path, [
            {"timestamp": iso(now), "type": "session_meta", "payload": {"id": "c9", "parent_thread_id": "c1", "source": {"subagent": {
                "thread_spawn": {"parent_thread_id": "c1", "depth": 1, "agent_path": "/root/write_the_terms", "agent_role": "default"}}}}},
            # The parent's history, copied: its own meta, its user's request, its reply and its helper start.
            {"timestamp": iso(now), "type": "session_meta", "payload": {"id": "c1", "cwd": "x"}},
            msg(now, "user", "Task: Launch the shop / Pick a font\nRole: helper"),
            msg(now, "assistant", "Copper Finch [O] Starting a helper."),
            {"timestamp": iso(now), "type": "response_item", "payload": {"type": "function_call", "name": "spawn_agent", "arguments": "{}"}},
            {"timestamp": iso(now), "type": "event_msg", "payload": {"type": "turn_aborted"}},
            # The helper's own turn.
            {"timestamp": iso(now + 1), "type": "turn_context", "payload": {"model": "gpt-test"}},
            {"timestamp": iso(now + 2), "type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "input": "x"}},
            msg(now + 3, "assistant", "Wrote the terms.\n\nTask: Launch the shop / Write the terms\nRole: helper"),
            {"timestamp": iso(now + 4), "type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": {
                "input_tokens": 300, "cached_input_tokens": 100, "output_tokens": 20, "total_tokens": 320}}}},
        ])
        e = {}
        trail._read_codex(str(path), e)
        self.assertEqual(e.get("h"), 1)
        self.assertEqual(e.get("par"), "c1")
        self.assertNotIn("cn", e)
        self.assertFalse((e.get("b") or {}).get("task"))
        self.assertEqual(e["echo"]["task"], "Launch the shop / Write the terms")
        tools = {}
        for seg in e["sg"]:
            for name, n in seg["tl"].items():
                tools[name] = tools.get(name, 0) + n
        self.assertEqual(tools, {"exec": 1})


class TestAntigravityHelperBrief(unittest.TestCase):
    """Antigravity CLI hands a helper its brief in a message envelope whose header shares the brief's first line."""

    def test_the_task_line_after_the_envelope_header_is_read(self):
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("trail_under_test_ag", TRACKER / "trail.py")
        trail = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(trail)
        temporary = tempfile.TemporaryDirectory(prefix="builder-agy-")
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "00000000.jsonl"
        envelope = ("<SYSTEM_MESSAGE>\n[Message] timestamp=2026-11-29T18:09:12Z sender=conv-orch priority=MESSAGE_PRIORITY_HIGH "
                    "content=Task: Launch the shop / Build the cart\nRole: helper\n\nTotal the cart.\n</SYSTEM_MESSAGE>")
        path.write_bytes((compact({"step_index": 0, "source": "SYSTEM", "type": "SYSTEM_MESSAGE", "status": "DONE",
                                   "created_at": iso(time.time() - 60), "content": envelope}) + "\n").encode("utf-8"))
        e = {}
        trail._read_antigravity(str(path), e)
        self.assertEqual((e.get("h"), e.get("par")), (1, "conv-orch"))
        self.assertEqual(e["b"], {"task": "Launch the shop / Build the cart", "role": "helper"})

        # A helper that inherits the hooks gets their injected steps first; its envelope follows them.
        def system(index, text):
            return compact({"step_index": index, "source": "SYSTEM_SDK", "type": "SYSTEM_MESSAGE", "status": "DONE",
                            "created_at": iso(time.time() - 60), "content": text}) + "\n"
        path.write_bytes((system(0, "Injected by a SessionStart hook: Builder Kit role pack.") + system(1, "Injected by a PreInvocation hook.")
                          + system(2, envelope)
                          + compact({"step_index": 3, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
                                     "created_at": iso(time.time() - 50), "content": "Hi. sender=nobody"}) + "\n").encode("utf-8"))
        e = {}
        trail._read_antigravity(str(path), e)
        self.assertEqual((e.get("h"), e.get("par")), (1, "conv-orch"))
        self.assertEqual(e["b"]["task"], "Launch the shop / Build the cart")


class TestLedgerRender(unittest.TestCase):
    """End to end: the installed tracker renders a project whose logs come from all three assistants."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="builder-ledger-")
        self.addCleanup(temporary.cleanup)
        self.sandbox = Path(temporary.name).resolve()
        self.profile = self.sandbox / "profile"
        (self.profile / ".builder").mkdir(parents=True)
        self.project = self.sandbox / "corner shop"
        docs = self.project / "docs"
        docs.mkdir(parents=True)
        (docs / "STATUS.md").write_text(STATUS.format(root=self.project), encoding="utf-8")
        (docs / "JOURNAL.md").write_text(JOURNAL, encoding="utf-8")
        (docs / "DECISIONS.md").write_text(DECISIONS, encoding="utf-8")
        self.env = os.environ.copy()
        for name in ("BUILDER_NO_STATUS_WRITE", "TRAIL_DISPLAY_ROOT"):
            self.env.pop(name, None)
        self.env.update(HOME=str(self.profile), USERPROFILE=str(self.profile), CODEX_HOME=str(self.profile / ".codex"),
                        CLAUDE_CONFIG_DIR=str(self.profile / ".claude"), BUILDER_PROJECTS_LIST=str(self.profile / ".builder" / "projects.md"),
                        BUILDER_TEMPLATE=str(self.sandbox / "unused template"), PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", TRAIL_STATS="1")
        installed = self.profile / ".codex" / "builder-kit" / "tracker-3.0.0"
        shutil.copytree(TRACKER, installed, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(KIT / "languages", installed / "languages")
        self.script = installed / "trail.py"
        self.now = time.time() - 3600

    def render(self):
        result = subprocess.run([sys.executable, str(self.script), "--host", "codex", "render", str(self.project)], cwd=self.sandbox, env=self.env,
                                capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        stats = json.loads(next(line[6:] for line in result.stdout.splitlines() if line.startswith("STATS ")))
        hub = (self.profile / ".builder" / "kit-hub.html").read_text(encoding="utf-8")
        summary = json.loads(next((self.profile / ".builder" / "kit-hub").glob("project-*.json")).read_text(encoding="utf-8"))["summary"]
        return stats, hub, summary

    def test_each_assistants_work_is_tied_to_its_task_and_every_sum_agrees(self):
        want, untied = write_logs(self.profile, self.project, self.now)
        state = self.profile / ".claude" / "builder-kit" / "state"
        state.mkdir(parents=True)
        (state / "limits.json").write_text(json.dumps({"ts": time.time() - 120, "five_hour_pct": 23, "five_hour_reset": time.time() + 7200,
                                                       "week_pct": 66, "week_reset": time.time() + 3 * 86400}), encoding="utf-8")
        stats, hub, summary = self.render()
        work = stats["work"]
        tasks = work["tasks"]
        for title, tokens in want.items():
            with self.subTest(task=title):
                self.assertEqual(tasks[title]["tokens"], tokens)
        self.assertEqual(work["untied"]["tokens"], untied)
        self.assertEqual(work["untied_why"], ["after checkpoint", "brief no task", "not recorded by hooks"])
        total = sum(want.values()) + untied
        self.assertEqual(work["project"]["tokens"], total)

        # The sums: plan from its tasks, project from its plans and the untied work, for every additive figure.
        for field in ("tokens", "input", "output", "cache_read", "cache_write", "tool_uses", "decisions", "reviews", "cost"):
            with self.subTest(field=field):
                self.assertAlmostEqual(work["plans"][PLAN][field], sum(t[field] for t in tasks.values() if t["plan"] == PLAN), places=5)
                self.assertAlmostEqual(work["project"][field], sum(p[field] for p in work["plans"].values()) + work["untied"][field], places=5)
        # Every figure the strip and the home view show equals the ledger.
        self.assertEqual(summary["totals"]["tokens"], total)
        self.assertEqual(sum(n for d in summary["adays"].values() for n in d.values()), total)
        self.assertEqual({a: sum(d.values()) for a, d in summary["adays"].items()}, {"claude": 1907, "codex": 1970, "antigravity": 154})
        self.assertEqual(summary["totals"]["sessions"], work["project"]["sessions"])
        self.assertEqual(stats["tokens"], total)

        cart = tasks["Build the cart"]
        self.assertEqual(cart["decisions"], 1)
        self.assertEqual(cart["sessions"], 2)  # the Antigravity helper belongs to its parent's session
        self.assertEqual(cart["tools"], {"Write": 1, "write_to_file": 1})
        self.assertEqual(cart["agents"], 3)
        self.assertEqual([(a["who"], a["roles"]) for a in cart["agents_list"]],
                         [("Calm Owl", ["orchestrator"]), ("Quiet Anvil", ["orchestrator"]), ("", ["helper"])])
        terms = tasks["Write the terms"]
        self.assertEqual((terms["reviews"], terms["helpers"]), (1, 2))
        self.assertEqual(terms["tools"], {"Read": 1})
        self.assertIn(("Calm Owl", ["reviewer"]), [(a["who"], a["roles"]) for a in terms["agents_list"]])
        self.assertEqual(tasks["Pick a font"]["decisions"], 1)
        self.assertEqual(tasks["Pick a font"]["tools"], {"apply_patch": 1})

        view = re.search(r'<template data-project="[^"]+"[^>]*>(.*?)</template>', hub, re.S).group(1)
        for visible in ("Work on this plan", "Agents by role: 3 orchestrators, 1 helper, 3 reviewers", "Work log", "Sums by plan",
                        "Not tied to a task", "Project total", "Complete log", 'data-lf="plan"', 'data-lf="task"', 'data-lf="who"', 'data-lf="role"',
                        "(tied by its checkpoint)", "(tied by its Codex task name)", "(after the session&#x27;s last checkpoint)"):
            with self.subTest(visible=visible):
                self.assertIn(visible, view)
        ledger = view.split('id="proj-panel-ledger"', 1)[1].split("</section>", 1)[0]
        for part in [ledger] + re.findall(r'<div class="pwork">.*?</dl></div>', view) + re.findall(r'<div class="tacc tlog">.*?</ol></div>', view):
            self.assertNotIn("n/a", part)
            self.assertNotRegex(part, r"<dd>0</dd>|>0 tokens<")
        home = hub.split("<template", 1)[0]
        for visible in ("Plan usage", "Claude Code</b> 5-hour window 23% used", "week 66% used", "Codex</b> 5-hour window 12% used", "week 36% used"):
            with self.subTest(visible=visible):
                self.assertIn(visible, home)
        self.assertNotIn("Antigravity CLI</b>", home)

        # A second render reads the cache and changes nothing.
        again, _hub, _summary = self.render()
        self.assertEqual(again["work"]["project"], work["project"])
        self.assertEqual(again["work"]["tasks"]["Build the cart"]["tokens"], want["Build the cart"])

    def test_logs_that_grow_keep_their_checkpoint_segments(self):
        want, untied = write_logs(self.profile, self.project, self.now)
        self.render()
        # The orchestrator works on and writes a second checkpoint naming Pick a font: the reply before it, and the
        # earlier reply after the first checkpoint, now belong to Pick a font.
        mark = {"type": "tool_use", "id": "tool-w2", "name": "Edit", "input": {
            "file_path": "docs/JOURNAL.md", "old_string": "- **Task:** Launch the shop / Build the cart, Quiet Anvil (orchestrator)",
            "new_string": "- **Task:** Launch the shop / Pick a font, Quiet Anvil (orchestrator)\n\n- **Task:** Launch the shop / Build the cart, Quiet Anvil (orchestrator)"}}
        with (claude_dir(self.profile, self.project) / "s1.jsonl").open("a", encoding="utf-8") as f:
            f.write(compact(claude_reply(self.project, self.now + 40, "m4", 1000, 400, [mark])) + "\n")
        stats, _hub, summary = self.render()
        work = stats["work"]
        self.assertEqual(work["tasks"]["Pick a font"]["tokens"], want["Pick a font"] + 55 + 1400)
        self.assertEqual(work["tasks"]["Build the cart"]["tokens"], want["Build the cart"])
        self.assertEqual(work["untied"]["tokens"], untied - 55)
        self.assertEqual(summary["totals"]["tokens"], sum(want.values()) + untied + 1400)

    def test_no_quota_is_shown_where_no_assistant_exposes_one(self):
        stats, hub, _summary = self.render()
        self.assertNotIn('data-fig="quota"', hub)
        # The records still give the plan its agents, decisions and reviews, without any log.
        self.assertIn('class="pwork"', hub)


if __name__ == "__main__":
    unittest.main()
