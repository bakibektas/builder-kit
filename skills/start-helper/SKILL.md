---
name: start-helper
description: Start a Builder helper or reviewer the kit's way. Checks the task and its Accept lines, writes a brief that opens with Task: and Role:, starts a fresh helper with the host's own helper tool, and records it. Use every time you hand work to a helper.
roles: orchestrator
---

# start-helper

Run this as the orchestrator, each time you hand a part of the work to a helper or a
reviewer. If the `Helpers` preference says to work solo, or the host offers no helper tool,
do the work yourself instead and say so.

1. **The task comes first.** Find the task in `docs/STATUS.md`. If it is missing, write it
   under its plan (write the plan's block first), with an owner and at least one `Accept:`
   line that someone else could check. No Accept lines, no helper.
2. **Write the brief.** The helper reads only this brief: not the protocol, not the global
   instructions, not the records. So name everything it needs, in this order:
   1. `Task: <plan name> / <task title>` on the first line.
   2. `Role: helper`, or `Role: reviewer` for a review, on the second line.
   3. The task's goal in one or two sentences, and its `Accept:` lines, copied exactly.
   4. The files and folders it may change. A reviewer may change only the journal and the
      task's Review line.
   5. The decisions, lessons and project facts that apply (build and test commands, the
      conventions it must keep), quoted or summarised, each with where it comes from.
   6. How to report: under a page, the result, files changed, checks run, what is left,
      ending with the `Task:` and `Role:` lines.
3. **Start a fresh helper with the host's own helper tool,** with the model the `Role
   models` preference names for `Helper` or `Reviewer`:
   - **Claude Code:** the `Agent` tool, `subagent_type` `builder-helper` or
     `builder-reviewer`, the brief as the prompt. Never use a fork, which copies your whole
     conversation. Without the kit's role files, use `general-purpose`.
   - **Codex:** `spawn_agent` with `agent_type` `builder_helper` or `builder_reviewer`,
     `fork_turns` `none` (otherwise Codex copies your whole conversation), a `task_name`
     made of the task title in lowercase words joined by `_` and ending in `_helper` or
     `_reviewer`, and the brief as the message.
   - **Antigravity CLI:** `invoke_subagent` with `TypeName` `builder-helper` or
     `builder-reviewer`, `Role` `<task title> (helper)` or `(reviewer)`, `Workspace`
     `inherit`, and the brief as the prompt. Use only these two types, never `self` or a
     type you define: any other type runs your session's hooks and starts out told it is
     the orchestrator. Without the kit's role files, do the work yourself and say so.
   - **Grok Build:** `spawn_subagent` (Grok Build's subagent tool) with `subagent_type`
     `builder-helper` or `builder-reviewer`, a short `description` naming the task, and the
     brief as the `prompt`. Use only these two types: their files carry only the helper's
     rules. Without the kit's role files, do the work yourself and say so.
4. **Record it.** Add `- Worked: <date> <helper's codename or "helper"> (helper)` under the
   task (`(reviewer)` for a reviewer). When the report comes back, check the result
   against the Accept lines before you use it: a report is evidence, not proof.
5. **When it fails or comes back incomplete,** send it back with the missing points in a
   new brief that opens with the same two lines, or do the rest yourself and say so.
