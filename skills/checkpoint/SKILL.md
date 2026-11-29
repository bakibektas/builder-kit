---
name: checkpoint
description: Save a Builder task's exact resume state in its project files when a task is done or still in flight, then continue without closing the task. Run it on your own initiative, not only when asked.
---

# checkpoint

Use the project's memory files so the next session can retrieve the handoff.

**Do this without being asked, before you report.** Before any reply that reports a
finished task, a change you made, or a stop, run this checkpoint, then end that reply with
one line: `checkpoint saved`. While a long task is in flight, run it after any edit that
changes behaviour and before the assistant shortens its own context. The user should
never have to remember to end a session for their work to be recorded, so do not wait for
session-end and do not wait to be told.
Before writing any project record, confirm you are still in the registered project
checked at session start: this folder's `docs/STATUS.md` Project root names this folder
(or reads `any clone of this repository`). If not, write nothing yet; follow the Builder
protocol's location check and write gate, naming the project and this folder.

1. Capture the project id and root, the current task, owner/session identity, requested
   outcome, decisions, changed files, completed checks, blockers, unfinished work and exact next step.
   Name the task as `<plan> / <task title>` and yourself as `<codename> (<role>)`, the role
   being orchestrator, helper or reviewer.
2. Read docs/STATUS.md again, then update only your own lines in it (the task's state, the
   exact next step, a `- Worked: <date> <codename> (<role>)` line under the task, and the
   `Trail` and `Parked` lines under Now while a side task or a parked idea exists) and add a
   docs/JOURNAL.md entry at the top, marked checkpoint, whose `- **Task:**` line reads
   `<plan> / <task title>, <codename> (<role>)`. Never mark a task done here: for each task
   you would close, check that every `Accept:` line is met and that its line reads
   `Review: passed by <name>, <date>`, with the review's JOURNAL entry present. A finished
   task without that passed review gets the status `review` and `Review: requested`, and
   the review runs as the protocol's "Review before done" sets out. If
   your instruction file names a projects list, bring this project's `Status` line there
   up to date. Record any unsaved decisions, lessons (always the lesson from a correction
   the user gave) and research in their existing records. Save substantive drafts in
   artifacts/ with draft in the filename. Preserve others' active tasks. If using
   decision questions or tracked asks, preserve the question and record its answer,
   withdrawal or resulting next step in the relevant record.
3. Apply the protocol's current decision-review setting. Reread the active decision
   file and archive before allocating any unsaved IDs or claiming a due batch. Finish
   eligible batches within scope or save the exact pending range, ownership, work already
   applied and next step. Preserve each OPEN question and wait for the confirmed answer
   before acting on the proposal.
4. Commit locally. Where you can run Git and HERE is inside a Git repository, stage by
   name the records and the files you changed for this task (never `git add -A` or
   `git add .`, never another session's or the user's other changes) and commit with a
   one-line message that starts with your codename, for example
   `Quiet Anvil: checkpoint, sign-up form posts to the list`. Never push, never skip the
   repository's hooks; if a hook or the commit fails, say so in one line and keep the work.
   If HERE has no repository, offer once to create one with `git init`.
5. Verify the written files before claiming the checkpoint was saved. If a write fails,
   report the failure and provide the exact unsaved handoff in the response.
6. Say it in one line, `checkpoint saved`, at the end of the reply, and continue. Keep the
   task active and the same codename. A checkpoint you took on your own initiative is worth
   one line, not a report.

After the assistant shortens its conversation context (compaction), run the location
check from session-start, then read the saved checkpoint and inspect current files. Account for changes made since
the checkpoint, including completed batch lines, claims and confirmed decision answers.
