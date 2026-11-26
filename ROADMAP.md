# Roadmap

Version 3.0.0 ships instructions for Claude Code, Codex, and Antigravity CLI, seven default
skills and standalone project memory in five files. Optional additions include Full audit,
Job-search research, the Design guide and a local HTML dashboard. The dashboard
supports manual rendering in all three hosts and opt-in hooks in Claude Code.
See the [dashboard guide](tracker/README.md).

## Next: repeatable installation and release validation

An installer program could track which files belong to the kit, create backups and
compare old kit files, user edits and updated kit files before merging changes. Before
replacing installation by the assistant, it needs tests for previewing changes, repeating
an install without duplicates, custom paths and restoring backups. Tests across supported
command-line application versions should use separate test configuration folders and
confirm that each assistant actually finds the installed instructions and skills.

## Localization

Personal language already governs conversation and entries. Translating structural file
names, headings and ritual names needs a stable mapping so mixed-language teams can
still share records and commands. Keep English structural names until that exists.

## Other assistants

Add instruction files for other assistants people use, including local models. Verify
that each assistant finds the instructions and skills and can save project records.
Reuse the shared protocol instead of maintaining separate copies of the same rules.
An assistant that reads text can follow the habits;
tool access and enforcement still need separate verification.
