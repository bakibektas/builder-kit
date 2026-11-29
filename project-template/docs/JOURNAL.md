# Journal

<!--
HOW TO USE THIS FILE

Append-only session log, newest first.

- At session start read the TOP entry only.
- At every checkpoint and at session end prepend one new entry above the others.
- Never edit or delete a past entry. If something recorded was wrong, say so in a new entry.
- Cap: about 150 lines. Past that, cut the oldest entries and paste them into
  `docs/journal-archive.md`, creating that file if needed. Never drop an entry.
- Keep entries tight. Detail belongs in the deliverable, not in the log.

Entry format:

### YYYY-MM-DD: <model used>, <session codename>
- **Task:** <plan name> / <task title>, <session codename> (<role: orchestrator, helper or reviewer>)
- **Summary:** <what actually got done, one or two sentences>
- **Decisions:** <decisions made, or "none"; anything direction-changing also goes in DECISIONS.md>
- **Blockers:** <what stopped progress, or "none">
- **Files/assets:** <files, documents, scenes, prefabs or artboards created or changed>
- **Next:** <the recommended next step for whoever picks this up>

A review entry, written by the task's reviewer before it sets the task's Review line:

### YYYY-MM-DD: Review: <task title>, <reviewer codename>
- **Task:** <plan name> / <task title>, <reviewer codename> (reviewer)
- **Result:** <passed or failed>
- **Findings:** <one item per Accept line: met or not met, with its evidence>
-->
