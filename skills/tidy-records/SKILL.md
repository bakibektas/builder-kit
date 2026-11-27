---
name: tidy-records
description: Keep docs/DECISIONS.md and docs/LESSONS.md tidy and consistent. Tags entries by area, checks new user rulings against earlier decisions, shortens wordy entries, merges same-topic entries where that reads better, moves verbatim originals to the archives and keeps each record under 1,000 lines. Runs by itself after each ten-decision review, after every ten user rulings and when either record passes 1,000 lines. Best run by a helper with a fresh context.
---

# Tidy records

The decisions and lessons records are read at the start of every session, by people and by
assistants. This routine keeps them short enough to read and exact enough to trust. It never
loses anything: every original stays, word for word, in an archive.

## When it runs

The orchestrator starts it by itself, without asking the user, when any of these happens:

- a batch review line has just been written to `docs/DECISIONS.md`;
- ten `user-request` entries have been added since the last `Consistency check` line;
- `docs/DECISIONS.md` or `docs/LESSONS.md` has passed 1,000 lines.

Where the host can start a helper with a fresh context, the orchestrator gives it this skill,
the project folder and the trigger, and waits for its report. Otherwise the orchestrator saves
a checkpoint and runs the steps itself. The pack of the project's records language, in
`builder-languages/` beside the protocol, gives the file names, keywords and tag words; use
them in place of the English ones below.

## Rules that never bend

1. **Lossless.** Before you change or move an entry, copy it word for word to the top of the
   archive (`docs/decisions-archive.md` or `docs/lessons-archive.md`, created if missing), then
   read the archive back and confirm the copy matches. The archive only grows.
2. **Numbers stay.** Every `D` and `Q` number keeps its number. A merged or summary entry names
   every number it covers. Never renumber, never reuse.
3. **Meaning stays.** A shortened or merged entry still says what was decided, why, what it
   replaced, and which decision is in effect now. A retired decision keeps a line that says what
   retired it.
4. **User rulings are the user's.** Never reword a `user-request` into something it did not say,
   and never settle a conflict between rulings yourself. A conflict becomes a question to the
   user.
5. **The format is read by tools.** Keep the one-line form
   `YYYY-MM-DD | <type> | <ID>: <text> | WHY: <reason> | TAGS: <tags>` with its optional
   `OPTIONS`, `CHOSE`, `REVISES` and `COMPACTED` fields, so the dashboard's decision view keeps
   working.
6. **Only the four files.** Change nothing outside the two records and their two archives.

## Steps

1. Read both records and both archives in full. Note the highest `D` and `Q` numbers and count
   the entries.
2. **Tag.** Give every entry without tags one or two area tags from this list, the first being
   the main one: product, design, code, data, content, research, process, cost, legal, release.
   Decisions get `| TAGS: <tags>`; lessons get them first in their `Tags` field.
3. **Check user rulings** (when ten were added since the last check). Compare each new
   `user-request` with earlier decisions and rulings that share a tag. For each real conflict,
   add an OPEN entry with the next `Q` number, naming both entries, with the options: keep the
   newer, keep the older, or keep both with their scopes written out. Then add one line:
   `YYYY-MM-DD | agent-decision | Consistency check: user rulings through <date>: <n> conflicts, <Q numbers or none> | WHY: consistency check | TAGS: process`
4. **Shorten.** Rewrite an entry that is longer than it needs to be into its shortest exact
   form (see "How an entry reads"). Archive the original first.
5. **Merge, where it reads better.** Entries on one subject with the same main tag may become
   one entry that states the rule now in force and names every number it covers. Archive the
   originals first and add `| COMPACTED: <archive file> <date>`. Leave unique entries alone:
   tidy and consistent is the goal, not fewer lines.
6. **Close answered questions.** An OPEN question whose answer was recorded before the last two
   batch reviews moves word for word to the archive. Its DECIDED entry stays in the record.
7. **Keep under 1,000 lines.** If a record is still above 1,000 lines, move its oldest entries
   to the archive, word for word, until it is near 900, and leave one summary entry per moved
   block that names the numbers and the rules still in force.
8. **Lessons.** Apply steps 2, 4, 5 and 7 to `docs/LESSONS.md`. A merged lesson keeps the
   sharpest Mitigation. A lesson that no longer applies moves to the archive with the line
   `Superseded YYYY-MM-DD by: <title>` or `Retired YYYY-MM-DD: <reason>`.
9. **Verify.** Every number present before is present after, in the record or in the archive
   and named by an entry in the record. Every archive copy matches its original. Every decision
   line still has the form in rule 5. Then add one line:
   `YYYY-MM-DD | agent-decision | Tidy: <n> tagged, <n> shortened, <n> merged, <n> archived | WHY: tidy | TAGS: process`
10. **Report** to the orchestrator in under ten lines: what changed, any new questions, and
    anything you could not verify.

## How an entry reads

Every entry is written this way from the start, not only when it is tidied:

- One decision per line. A lesson has its fields, one line each.
- Say what was decided and why. Leave out how you got there and words that carry nothing
  ("basically", "it was decided that", "in order to", "going forward").
- Name the thing: the file, feature, number or person's role. Keep numbers and dates.
- WHY is the one reason a later reader needs.

Before:

```text
2026-11-03 | agent-decision | D14: After looking at several options and discussing it, we basically decided that going forward it would be better to use the existing CSV export rather than building a new API endpoint, mainly because of time | WHY: it saves time and the API can come later if needed
```

After:

```text
2026-11-03 | agent-decision | D14: Use the existing CSV export, no new API endpoint | WHY: the deadline is Friday; the endpoint can follow | TAGS: code, data
```

A merge of three entries on one subject:

```text
2026-11-27 | agent-decision | D9, D14, D22: Exports are CSV only, UTF-8 with a header row (D22 replaced D9's semicolons) | WHY: the client's tools read only this | TAGS: data | COMPACTED: docs/decisions-archive.md 2026-11-27
```

A conflict found in step 3:

```text
2026-11-27 | OPEN | Q-31: The 2026-11-20 ruling "all pages in dark mode" conflicts with the 2026-10-02 ruling "print pages stay light". Which holds? | OPTIONS: Q-31-A) newer: all dark; Q-31-B) older: print stays light; Q-31-C) both: dark on screen, light for print | RECOMMEND: Q-31-C | WHY ASKED: the print stylesheet is next | TAGS: design
```
