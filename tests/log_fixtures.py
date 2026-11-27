# ABOUTME: Writes made-up Claude Code, Codex and Antigravity CLI logs into a sandboxed profile for the tracker tests.
# ABOUTME: Each log has the shape the assistant writes, with small known token counts and no real conversation text.
"""Fixture logs for the tracker's token reading.

write_assistant_logs() returns the counts a correct reader must find for the project folder it was given."""

import json
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def jsonl(path, rows, tail=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(("".join(compact(r) + "\n" for r in rows) + tail).encode("utf-8"))


def compact(row):
    """Return a row as the assistants write it: JSON without spaces, one line."""
    return json.dumps(row, separators=(",", ":"))


def claude_dir(profile, folder):
    """Claude Code's folder for a working folder: every character but letters and digits becomes '-'."""
    return profile / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(folder))


def claude_message(cwd, t, mid, usage, content=None):
    return {"type": "assistant", "cwd": str(cwd), "timestamp": iso(t),
            "message": {"id": mid, "model": "claude-sonnet-5-5", "content": content or [{"type": "text", "text": "ok"}], "usage": usage}}


def codex_count(t, total):
    return {"timestamp": iso(t), "type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": total}}}


def codex_session(path, sid, cwd, t, totals):
    jsonl(path, [{"timestamp": iso(t), "type": "session_meta", "payload": {"id": sid, "cwd": str(cwd), "cli_version": "0.0.0"}},
                 {"timestamp": iso(t), "type": "turn_context", "payload": {"cwd": str(cwd), "model": "gpt-test"}},
                 {"timestamp": iso(t), "type": "event_msg", "payload": {"type": "token_count", "info": None}}]
          + [codex_count(t + i, total) for i, total in enumerate(totals)])


def antigravity_index(profile, workspaces):
    """Write Antigravity's conversation index: {conversation id: workspace folder}."""
    db = profile / ".gemini" / "antigravity-cli" / "conversation_summaries.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db))
    try:
        con.execute("CREATE TABLE IF NOT EXISTS conversation_summaries (conversation_id text, title text NOT NULL DEFAULT '', "
                    "workspace_uris text NOT NULL, last_modified_time datetime NOT NULL DEFAULT '')")
        for cid, folder in workspaces.items():
            con.execute("INSERT INTO conversation_summaries (conversation_id, workspace_uris) VALUES (?, ?)",
                        (cid, json.dumps([Path(folder).as_uri()])))
        con.commit()
    finally:
        con.close()


def antigravity_step(t, index, inp, cache, out, text="done"):
    head = {"step_index": index, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE", "created_at": iso(t),
            "model": "gemini-test", "input_tokens": inp, "cache_read_tokens": cache, "output_tokens": out}
    return compact(head)[:-1] + ',"content":' + text + "}\n"


def write_assistant_logs(profile, project, tag="a", now=None):
    """Write logs of all three assistants for project, plus logs of a sibling folder that must not count.

    Returns {assistant: {"tokens", "written", "sessions"}} as a correct reader reports them, and the paths it wrote."""
    now = now or time.time() - 3600
    project = Path(project)
    elsewhere = project.parent / (project.name + " copy")

    # Claude Code: one message split over two lines with the same id, a second message and one helper transcript.
    sid = "claude-%s" % tag
    folder = claude_dir(profile, project)
    session = folder / (sid + ".jsonl")
    jsonl(session, [
        {"type": "user", "cwd": str(project), "sessionId": sid, "timestamp": iso(now), "message": {"role": "user", "content": "Measure it"}},
        claude_message(project, now, "msg-%s-1" % tag, {"input_tokens": 10, "output_tokens": 5, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 1000}),
        claude_message(project, now + 1, "msg-%s-1" % tag, {"input_tokens": 10, "output_tokens": 20, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 1000},
                       [{"type": "tool_use", "id": "tool-%s" % tag, "name": "Read", "input": {}}]),
        {"type": "user", "cwd": str(project), "timestamp": iso(now + 2), "message": {"content": [{"type": "tool_result", "tool_use_id": "tool-%s" % tag, "content": "x"}]}},
        claude_message(project, now + 3, "msg-%s-2" % tag, {"input_tokens": 1, "output_tokens": 2, "cache_read_input_tokens": 500}),
    ])
    helper = folder / sid / "subagents" / ("agent-%s.jsonl" % tag)
    jsonl(helper, [claude_message(project, now + 4, "msg-%s-h" % tag, {"input_tokens": 3, "output_tokens": 4})])
    jsonl(claude_dir(profile, elsewhere) / ("claude-%s-other.jsonl" % tag),
          [claude_message(elsewhere, now, "msg-%s-x" % tag, {"input_tokens": 90000, "output_tokens": 9})])

    # Codex: running totals; the last one counts. The same session saved again with an older total counts once.
    day = datetime.fromtimestamp(now).strftime("%Y/%m/%d")
    codex_dir = profile / ".codex" / "sessions" / day
    first = {"input_tokens": 1000, "cached_input_tokens": 600, "output_tokens": 50, "reasoning_output_tokens": 10, "total_tokens": 1050}
    last = {"input_tokens": 3000, "cached_input_tokens": 2000, "cache_write_input_tokens": 0, "output_tokens": 200, "reasoning_output_tokens": 40, "total_tokens": 3200}
    codex = codex_dir / ("rollout-%s-codex-%s.jsonl" % (day.replace("/", "-"), tag))
    codex_session(codex, "codex-%s" % tag, project / "docs", now, [first, last])
    codex_session(codex_dir / ("rollout-%s-codex-%s-resumed.jsonl" % (day.replace("/", "-"), tag)), "codex-%s" % tag, project, now, [first])
    codex_session(codex_dir / ("rollout-%s-codex-%s-other.jsonl" % (day.replace("/", "-"), tag)), "codex-%s-other" % tag, elsewhere, now,
                  [dict(last, total_tokens=99999, input_tokens=99000)])

    # Antigravity CLI: the index names the folder; one step's text holds a raw line break, as real transcripts can.
    conv = "conv-%s" % tag
    antigravity_index(profile, {conv: project, conv + "-other": elsewhere})
    chunks = profile / ".gemini" / "antigravity-cli" / "brain" / conv / ".system_generated" / "logs" / "chunks" / "transcript_full"
    chunks.mkdir(parents=True, exist_ok=True)
    (chunks / "00000000.jsonl").write_bytes((
        compact({"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE", "created_at": iso(now), "content": "hi"}) + "\n"
        + antigravity_step(now, 1, 400, 100, 30) + antigravity_step(now, 2, 50, 0, 5, '"line one\nline two"')).encode("utf-8"))
    (chunks / "00000001.jsonl").write_bytes(antigravity_step(now, 3, 7, 0, 3).encode("utf-8"))
    other = profile / ".gemini" / "antigravity-cli" / "brain" / (conv + "-other") / ".system_generated" / "logs" / "chunks" / "transcript_full"
    other.mkdir(parents=True, exist_ok=True)
    (other / "00000000.jsonl").write_bytes(antigravity_step(now, 1, 80000, 0, 8).encode("utf-8"))

    expected = {"claude": {"tokens": 1640, "written": 26, "sessions": 1},
                "codex": {"tokens": 3200, "written": 200, "sessions": 1},
                "antigravity": {"tokens": 595, "written": 38, "sessions": 1}}
    return expected, {"claude": session, "codex": codex, "antigravity": chunks / "00000001.jsonl"}
