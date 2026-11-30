# Roadmap

Version 3.0.0 ships instructions for Claude Code, Codex, Antigravity CLI and Grok Build,
sixteen default skills, project memory in five files, an installer that works from a plan,
21 language packs and the optional kit hub. This page lists what is not built or not yet checked.

## Role files and hooks in live Codex and Antigravity CLI sessions

The role files and hooks were run end to end in Claude Code. For Codex and Antigravity CLI
they follow each vendor's documentation and are tested offline only. They need a run in a
live session of each, with a separate test profile, before anyone relies on them there.

## A first live Grok Build session

Grok Build's instructions, role files, hooks and log reading follow xAI's documentation
and a local Grok Build session folder, and are tested offline only. A live session with a
separate test profile must check what the documentation leaves open: which instruction
files and role files `grok inspect` lists beside Claude Code's, whether a hook's text
reaches the assistant, how a hook command runs on Windows, and whether a session's token
counts include its helpers'.

## Helpers without a task, outside Claude Code

The kit hub counts helpers whose brief named no task only for Claude Code, because Codex
hides a helper's brief in its log and Antigravity CLI has no hook when a helper starts.


## Language packs read by native speakers

The 20 packs besides English are machine translations. Corrections from people who speak
the language are welcome.

## Other assistants

Add instruction files for other assistants people use, including local models. Verify
that each assistant finds the instructions and skills and can save project records.
Reuse the shared protocol instead of maintaining separate copies of the same rules.
An assistant that reads text can follow the habits;
tool access and enforcement still need separate verification.
