---
name: switch-language
description: Move one project's records to another records language. Commits first, renames the records folder, the record files and the artifacts folder to the target language pack's names, translates headings, labels, keywords, tags, ID prefixes and the text of entries, keeps archives word for word, sets the project's Records language and commits again. Runs as the first task when ~/.builder/hub-settings.md asks for a switch, or when the user asks.
roles: on-request
---

# Switch language

Each project writes its records in one language, its records language. The `Records
language` line in the `## Project` block of its status record holds the language's code,
for example `en` or `tr`. This routine moves a project's records from one language to
another. It can always be undone, because it commits before it changes anything.

## When it runs

- **A request from the kit hub.** At session start, after the location check passes,
  `~/.builder/hub-settings.md` has a `## Project languages` section with a line
  `- <project id>: <code>` for this project, and the code differs from the project's
  records language. The hub writes that line when the user picks a new records language
  on the project's page. The switch is then your first task.
- **A request in chat.** The user asks you to move this project's records to another
  language.

Run it yourself, in the project's folder. Offer only languages that have a pack in
`builder-languages/` beside the protocol. When the asked language has none, say so and
stop.

## The words you use

Two packs give every word: the old pack, for the project's current records language, and
the new pack, for the target. Both are in `builder-languages/` (`en.md` is English). Each
pack line reads `- <key> = <word>`. The key is the same in every pack, so the same key
gives the old word and its new word. In the Turkish pack, for example, `- docs = belgeler`
and `- D = K`. Use each word exactly as the new pack gives it; never invent one.

## Rules that never bend

1. **Commit first.** The switch starts with a commit of the records as they are, so the
   user can go back to them.
2. **Archives keep their words.** An archive file (`decisions-archive.md`,
   `lessons-archive.md`, `journal-archive.md`, `research-archive.md`, or the old pack's
   name for one) is renamed only. Its content stays word for word, because an archive keeps
   the record as it was written.
3. **Numbers stay.** An ID changes its prefix only: `D12` becomes `K12`, `Q-3-B` becomes
   `S-3-B`. Never renumber.
4. **What never changes:** dates, codenames, commands, code, the `Project id` and
   `Project root` values, and links and paths outside the project.
5. **Only the records.** Change the records folder, its files, the artifacts folder's name
   and nothing else. The deliverables inside the artifacts folder keep their content. The
   project's instruction files and code stay as they are.

## Steps

1. **Check.** Read the project's status record. Note its records language and the target
   code, and check that both packs exist. If they are the same, there is nothing to do:
   say so in one line and stop.
2. **Commit first.** Commit the records folder and the artifacts folder as they are, with
   the message `Records before switching to <code>`, with `--allow-empty` when nothing
   changed, so the commit always marks where the switch began. Name the paths; leave other
   people's uncommitted work alone. Without Git, copy both folders to `.tmp/before-language-switch/`
   in the project and say so.
3. **Rename.** Rename the records folder, each record and archive file, and the artifacts
   folder to the new pack's names from its `## Names` section. Use `git mv` so the history
   follows each file. A file that no pack names keeps its name. When two names differ only
   in letter case, rename through a temporary name, because Windows and macOS treat them
   as one name.
4. **Translate the live records** (status, journal, decisions, lessons, research, not the
   archives):
   - every heading, label, task state, decision type and field, review line word and tag,
     from the old pack's word to the new pack's word for the same key;
   - every ID prefix, including references to IDs that sit in an archive;
   - record names in the text, such as `docs/DECISIONS.md`, and links to files in the
     artifacts folder, to their new names;
   - the text of each entry, and the guidance comment at the top of each record, into the
     target language. Keep its meaning, names and numbers.
5. **Finish.** Set the `Records language` line to the new code, with the label the new
   pack gives. Check: every record and archive has its new name, no old pack heading or
   label is left in a live record, the same ID numbers are there as before, and after
   `git add` of the records folder, `git diff --cached -M --name-status HEAD` shows each
   archive as `R100`, a rename with no change. Commit with the message
   `Records switched to <code>`. Tell the user in one line, for example: "Moved this
   project's records to Türkçe (tr): 5 records and 2 archives renamed, entries translated.
   The commit before the switch keeps the English version."

Leave the line in `hub-settings.md` as it is. It now matches the project, so it asks for
nothing more.

## When it was interrupted

A chat can end in the middle of a switch. The names show where it stopped, so finish from
there rather than starting again:

- No `Records before switching` commit yet: start at step 2.
- Some files have new names and others old ones: rename the rest (step 3).
- All names are new, but a live record still has old pack headings: translate that record
  and the ones after it (step 4). A record that already reads in the target language is
  done; do not translate it again.
- The `Records language` line has the new code, but there is no `Records switched` commit:
  run the checks of step 5 and commit.

## Before and after

Before, `docs/STATUS.md` in English:

```text
## Project

**Project id:** plotter-2026-11-02
**Project root:** D:/work/plotter
- Records language: en

## Now

**Focus:** Calibrate the pen lift
**Next action:** Measure the lift at three speeds (see D4)
```

After, `belgeler/DURUM.md` in Turkish:

```text
## Proje

**Proje kimliği:** plotter-2026-11-02
**Proje klasörü:** D:/work/plotter
- Kayıt dili: tr

## Şimdi

**Odak:** Kalem kaldırmayı ayarla
**Sonraki adım:** Kaldırmayı üç hızda ölç (bkz. K4)
```

A decision line, before and after:

```text
2026-11-03 | agent-decision | D4: Use the existing CSV export | WHY: the deadline is Friday | TAGS: code, data
2026-11-03 | asistan-kararı | K4: Mevcut CSV dışa aktarımını kullan | NEDEN: son tarih cuma | ETİKETLER: kod, veri
```
