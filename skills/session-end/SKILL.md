---
name: session-end
description: Close owned Builder tasks, save deliverables and lessons, and write a verified handoff in the project's files. Use when wrapping up a working session.
roles: orchestrator
---

# session-end

Use the project's memory files. The user controls the scope; this ritual
does not itself authorize publishing, pushing or deleting files.
This is the fuller close, not the first time anything is written: checkpoints have already
saved the work as it went, so a session that never reaches this skill still leaves a
usable handoff on disk.
Before writing any project record, confirm you are still in the registered project
checked at session start: this folder's `docs/STATUS.md` Project root names this folder
(or reads `any clone of this repository`). If not, write nothing yet; follow the Builder
protocol's location check and write gate, naming the project and this folder.

1. Update only tasks you own. Mark a task done only when every `Accept:` line is met and
   its line reads `Review: passed by <name>, <date>`. For finished work whose review has
   not passed, run the review-task skill if the session allows it; otherwise leave it in
   `review` and list it in your report as "still in review", with what its review needs. Mark blocked work with its actual reason, and unfinished
   work todo with an exact resume step. Preserve other owners.
   Before removing a finished task from STATUS, verify that its title, completion date
   and outcome are saved in JOURNAL or another project task history.
2. Update docs/STATUS.md and add a docs/JOURNAL.md entry at the top (date/model/codename plus Summary,
   Decisions, Blockers, Files/assets, Next), and record relevant decisions and research.
   Follow the protocol's decision-review setting after saving new decisions. Recheck the
   ledger for completed ranges before doing further review and hand over any pending
   range or OPEN approval with its exact next step. Save deliverables in artifacts/.
   Archive older entries without losing them.
3. Start the tidy-records skill if one of its triggers is met. Review corrections and
   useful discoveries. Search and merge lessons in docs/LESSONS.md
   with specific actions to prevent repeat mistakes. Add proven recurring rules to the
   shared project instruction file (AGENTS.md in the kit's template), keeping one copy
   for both assistants.
4. Re-read saved updates. If writing failed, report what was not saved and include the
   intended handoff in the response. A promise to save is not proof that a file was saved.
5. Inspect the diff and validation results. Commit locally, as at every checkpoint, where
   Git is available; never push. Add new files by explicit path. For exclusively owned files use `git commit -m "<message>" -- <paths>`.
   If a file also contains someone else's edits, stage only your changed sections and
   commit without file paths at the end of the command. Use a distinct
   committer and a final `Codename: <Two Words>` trailer. Recheck the resulting commit.
6. Clean only your own known scratch files within verified project paths when appropriate.
   Never sweep a shared .tmp directory or another contributor's edits.

Report `Project: <id> at <root>`, what was delivered, where it lives, what was checked, what you
delegated, the tasks still in review, limitations, any files that could not be saved, and what remains. Distinguish local edits, committed work and published
work. Do not call the task complete merely because the session is ending.
