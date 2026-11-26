# Install or update the Builder Kit

## If you are the person, not the assistant

You do not need this page, and you do not need to download anything. Open your AI coding
assistant and ask it about the kit first:

> **Learn about the Builder Kit at https://github.com/bakibektas/builder-kit and tell me
> what it would do if we installed it.**

It fetches the kit, reads it, and explains it back to you: what it would add, where, and
what it changes. Ask whatever you want before deciding, including *is this safe to
install?* and *how do I undo it?*. When you are ready, say **go ahead and install it**.

To update later, say **update the Builder protocol**. Nothing to re-download by hand.

The rest of this page is the recipe your assistant follows. Four things worth knowing
before you say yes:

- **A setup you have translated is left alone.** If your copy of the kit is in your own
  language, an update stops and tells you. It offers a list of what changed, and replaces
  your version only if you say so.
- **It shows you the list first.** Every file it wants to write, before it writes one.
- **Nothing you already have is thrown away.** Existing instructions are kept, and
  anything it replaces is copied to a backup beside the original first.
- **The core copies text files.** It can also set up a projects list and, where supported,
  a dedicated edit permission if you choose them. The optional dashboard has its own
  Python setup and manual commands for all three hosts. Claude Code hooks are a separate choice.
  [Dashboard setup](#trail-html-dashboard)

### What it will ask you, and why

The installer reuses choices you have already given. It asks for any missing personal
preferences together. Here is what can come up and why.

| It asks | Because |
|---|---|
| What should I call you? | So it speaks to you by name, and never has to ask again. |
| What do you do, and how should I talk to you (tone, language)? | So it speaks to you in the language and level of detail you prefer. |
| Which plans or tiers do you use, and which models should work in each role? | So it can propose a setup that fits your hosts and allowance. You can skip the plan names and let each host use its defaults. |
| One assistant in charge with help, or work solo? | So you choose whether the assistant can delegate. This is part of the same preferences question. |
| How often should we review recorded decisions? | So you choose the review effort and whether to include a fresh, independent assessment. |
| Enable the local Trail HTML dashboard? | Off by default. Enable it if you want `trail-map.html` and a local overview of your projects. |
| Which assistants should I set up: Claude Code, Codex, Gemini CLI, or a combination? | They keep their instructions in different folders. |
| Everywhere, or just one project? | These habits can be your default for all your work, or stay inside a single folder; your answer decides where the files go. |
| Which project folder? | It never guesses a folder; your notes go where you say and nowhere else. |
| You already have instructions of your own here: merge, keep separate, or skip? | So it does not quietly paint over something you wrote yourself. |
| Which folders hold your older projects? | Projects set up by an older version are missing the line that tells a project apart from a copy of it, and it can only add that line to folders you point it at. |
| Which of these folders is the original? | Two folders with identical notes are usually one copied from the other, and getting this right is what stops an old chat editing the copy by mistake. |
| May I keep a list of your projects, and update it without asking each time? | So that from any project you can ask what else is going on. It needs one permission, for one small folder that holds only that list, and you see the exact line first. |
| Here is every file I want to write, go ahead? | Nothing is written before you have seen the whole list. |
| Do you also use an assistant in a browser? | So it can hand you a short personalised version of these habits to paste there, at the end. |

If it asks you something that is not on this list, it is fair to ask why before you
answer.

When it finishes it should tell you where each file went, what it backed up, and
anything it skipped. If it claims the installation "works" without having opened a new
session to check, that part is unverified: ask it to say so plainly.

---

## For the assistant doing the installation

## 0. Fetch the kit, then explain it before installing anything

The user's first message is usually a question, not an order: "learn about the Builder Kit
at `<address>` and tell me what it would do if we installed it." Treat it as a question.

**First check where you are.** If this host gives you no way to read and write files on
the user's computer (a chat window in an app or a browser, a phone app), say so in one
line and do not walk through an install you cannot perform: "I can't open folders on your
computer from here, so the kit can't be installed in this window. Open Claude Code,
Codex, or Gemini CLI on your computer and ask me again there." You may still explain
what the kit does.

1. Fetch the kit yourself from the repository address the user gave, with the tools this
   host actually exposes: clone it, or read its files over the network. Put the copy in a
   scratch location. The user downloads nothing, unzips nothing, and never has to open or
   work inside the kit's own folder.
2. Read README.md, INSTALL.md and PROTOCOL.md before you describe them. Describe what you
   read, not what a kit like this usually contains.
3. Answer in plain words, leading with what was asked rather than a feature list: what it
   would add, which folders it would write in, what it changes about the way you work, and
   what it does not do. Name both destinations concretely: the assistant's own settings
   folder, and the project folder the user chooses.
4. Answer "is it safe?" specifically. The core adds instructions, skills and, when
   requested, local project records. After fetching the kit, the core can be installed
   offline. Explain which files the install touches and how to restore the backups.
   If the user asks about the dashboard, explain that it runs local Python code and
   writes HTML pages that can contain project data. Describe the optional Claude Code
   hooks separately. Say what you have verified.
5. Install nothing until the user says yes. "Tell me about it" is not a yes. Answer
   follow-up questions and offer the install again; do not press.
6. If the network fetch is unavailable or denied, say so plainly and stop. Do not
   reconstruct the kit from memory, and do not describe a version you have not read.
7. **Updating** is one sentence from the user: "update the Builder protocol." Fetch the
   current kit from the same address, compare it with what is installed, say what would
   change, and on a yes run sections 2 to 7 as an update, including section 5 for existing
   projects. The user never downloads a folder.

## 1. Establish the target

Read README.md, PROTOCOL.md and the selected instruction templates in `global/` before
writing. Install the core and any optional components the user requests. The user's
scope and prior choices govern this workflow.

Determine which of Claude Code, Codex, and Gemini CLI the user wants from their request
and the host they are using. Gemini CLI is the local `gemini` command. The Gemini web
app and Antigravity have different setup paths. Google ended legacy Gemini CLI access
through individual Google AI Pro, Ultra and free Code Assist plans. Standard or
Enterprise organization access and supported paid API authentication may still work.
Verify that the user's configured Gemini CLI can run a fresh session. A plan name or
`gemini --version` alone only helps identify the setup. Do not install Antigravity or
change authentication as part of this install. [Google's transition announcement](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)
Ask only for missing choices that affect the installation, and give each question a
one-line reason as you ask it; the reasons are listed at the top of this file.
A user-wide (global) installation applies across projects; a project-only installation
applies in one chosen folder. Determine which the user wants, or whether they want both user-wide defaults and
project setup. Do not invent a project path. Inspect existing instructions first.

- For standalone setup, use the paths below. Run `claude --version`, `codex --version`,
  or `gemini --version` for each selected host. If a command is unavailable, report that
  the command-line application could not be checked. File preparation may continue if
  requested. Confirm working installations in section 7.
- For Codex, inspect applicable AGENTS.override.md files and report if they take
  precedence over AGENTS.md. Do not remove overrides or edit config.toml to force this kit to load.

| Source | Claude Code destination | Codex destination | Gemini CLI destination |
|---|---|---|---|
| Global entry | `global/CLAUDE.md` → `~/.claude/CLAUDE.md` | `global/AGENTS.md` → `$CODEX_HOME/AGENTS.md`, default `~/.codex/AGENTS.md` | `global/GEMINI.md` → `~/.gemini/GEMINI.md` |
| `PROTOCOL.md` | `builder-protocol.md` beside the global entry | `builder-protocol.md` beside the global entry | `builder-protocol.md` beside the global entry |
| Seven default skill folders in `skills/` | `~/.claude/skills/` | `~/.agents/skills/` | `~/.agents/skills/` or `~/.gemini/skills/` |

User instructions and skills apply across the user's projects; project instructions and
skills apply within one chosen project. The remaining targets and the invocation form:

| Component | Claude Code | Codex | Gemini CLI |
|---|---|---|---|
| Project skills alternative | `.claude/skills/` | `.agents/skills/` | `.agents/skills/` or `.gemini/skills/` |
| Project instructions | `CLAUDE.md` imports shared `AGENTS.md` | `AGENTS.md` | `GEMINI.md` imports shared `AGENTS.md` |
| Explicit skill | `/checkpoint` or name | `$checkpoint` or name | Ask for `checkpoint` by name |

Keep the adjacent `@./builder-protocol.md` import in the Claude Code and Gemini CLI
global templates. Codex follows the explicit read instruction in its global template.
[Claude Code memory files](https://code.claude.com/docs/en/memory#import-additional-files) ·
[Gemini CLI context files](https://geminicli.com/docs/cli/gemini-md/)

For Codex, the documented portable skill path is `.agents/skills`; some deployments also
expose legacy `.codex/skills`. Check actual discovery and avoid duplicates. Respect a
custom CODEX_HOME for instructions; do not assume it relocates the documented user skill
directory. Applicable AGENTS.override.md files can take precedence over an AGENTS.md
file. See the
[official instruction guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
and [official skills guide](https://learn.chatgpt.com/docs/build-skills).

For Gemini CLI, `GEMINI_CLI_HOME` replaces the home directory for both `.gemini/` and
`.agents/`. With the override, the global entry goes in `$GEMINI_CLI_HOME/.gemini/GEMINI.md`
and the shared user skill alias is `$GEMINI_CLI_HOME/.agents/skills/`. If the user has
changed `context.fileName`, use `/memory show` to verify all active files. Gemini CLI
can load the default `GEMINI.md` in addition to configured names. Merge Builder
preferences into one approved active file and ask the user to resolve conflicting
values. Keep the protocol beside that file. Workspace skills take
precedence over user skills, and `.agents/skills/` takes precedence over `.gemini/skills/`
within either scope. Use one portable `.agents/skills/` copy for Codex and Gemini CLI when
they resolve to the same directory. Check existing discoveries before sharing or moving
any skill. [Configuration](https://geminicli.com/docs/reference/configuration/) ·
[Context files](https://geminicli.com/docs/cli/gemini-md/) · [Agent Skills](https://geminicli.com/docs/cli/skills/)

If Gemini CLI asks whether to trust the project, leave that decision with the user.
Report any instructions or skills that the current trust setting prevents it from
loading. [Trusted folders](https://geminicli.com/docs/cli/trusted-folders/)

For a manual install, follow this target mapping and the conflict checks below: copy the
personalized instruction file, PROTOCOL.md as builder-protocol.md, and the seven default
skill folders into one chosen user or project location. Copy the project template only to a
project the user chooses. Leave the fetched copy unchanged while you install from it; it
is a scratch source, not a folder the user keeps working in.

On Windows resolve `~` from the user's profile directory. Use PowerShell literal paths;
do not repurpose HOME, CODEX_HOME or another system variable. Honor an existing custom
Claude configuration directory if the environment supplies one. For project-only skills,
use the target project's skill directory from the table above. Choose one discovery
location per host, either user-wide or project-only. Check any older Codex skill
locations before adding another copy.

## 2. Prepare a reviewable change

**First, before anything is written, check for an adapted setup.** Some users have
translated the kit into their own language. Look at the installed protocol, the
instruction file, the skills folder and the project records. The setup is adapted if the
protocol or instruction file is not in English or is a rewrite of the kit's text, if there
are skill folders not named like the kit's seven whose content is the kit's routines, or
if a project's `docs/STATUS.md` has the kit's shape under other headings. If it is, pause
the core install or update. Preserve the existing instructions, skills and project
records, and skip section 5. Say plainly: "Your setup has been adapted. It is in your own
words, and an update would replace your version with the English one." Then offer two
things. One is a list of what changed since their version (they have a version line), made
from `HISTORY.md` and by comparing the kit's files with theirs, so they can carry the
changes over by hand. The other is installing the official version anyway, which you do
only if they say so, after a backup of every file you replace.

A separately requested [Full audit](#full-audit-and-design-guide) or
[Job-search research](#job-search-research) skill can be installed in an adapted setup
if the selected location has no conflicting or equivalent skill. Keep the adapted setup
intact.

List every exact target file and same-named skill folder. Read only the named
instruction/skill targets; never inspect credential stores. Preserve the source checkout.
Prepare personalized copies in a project-local scratch directory, not by editing the kit.

For an existing installation, recognize the `Kit version` line and PERSONALIZE markers.
Capture the entire existing block verbatim before transforming anything. If markers are
missing or malformed, treat the file as custom: show a proposed merge, do not guess the
boundary or erase user text. Preserve all existing personal rules.

For a fresh install, use [Personal preferences](#personal-preferences) to fill the
instruction file's PERSONALIZE block and ask the [Trail HTML question](#trail-html-dashboard)
in the same message. On the first upgrade from a pre-v3 version, offer
to add the missing plan, role model and decision review preferences in the same prompt.
Include the Trail HTML choice if there is no earlier dashboard choice or known enabled
setup. Reuse any existing answers. Show the exact additions or edits and apply them
only when the user approves that merge. Otherwise keep the existing block byte-for-byte,
including its delimiters, whitespace and line endings. Skip the preference prompt on
later updates or repeats unless the user asks to change preferences or installs a new
target that needs them. If an update finds versioned role choices, offer a one-time
migration showing the exact family preference for each affected role and any matching
delegation rule. Apply only approved edits. If the user declines, keep the pins and
skip the offer on repeats. Leaving the new choices unset is valid.

Show a concise target list and diffs for conflicts. If authorization already covers an
exact replacement or merge, apply it. Otherwise ask once for the concrete unresolved
conflict. Routine copying into an empty, requested target needs no repeated confirmation.

### Personal preferences

Ask once in the user's language, with one editable reply. Include only unanswered
fields. Explain that the answers personalize the instructions the assistant reads at the
start of each session. Ask about helpers here, once. The browser-only `PREFERENCES.txt`
is for a requested browser setup. Project details come from the user's existing request
and the work itself, so they do not need to be part of this prompt.

Introduce the four roles before asking the user to pick models.

| Role | What it does |
|---|---|
| Orchestrator | Leads the work, plans it, talks with you and checks the result. |
| Helper | Implements a bounded task with a clear deliverable. |
| Reviewer | Checks a deliverable against its requirements and evidence. |
| Decision audit | Reviews a batch of decisions. In blind mode it gets the decision statements and underlying evidence in fresh context. The original reasoning, recommendations and self-review are withheld. |

Offer a couple of useful starting points. With ample allowance, the user may want their
strongest available model in all four roles. To conserve its allowance, they can use a
strong coordinator and lighter models for routine implementation and checks. A strong
Helper or Decision audit model also makes sense for demanding work. Opus or Astra for the
coordinator and Sonnet or Sol for a helper are examples only where the host exposes those
model choices. A reviewer can use the same model as the original assistant if it has the
fresh context required for a blind review.

Explain the decision review choices and store the selected value as listed here.

| Option | Saved value | Tradeoff |
|---|---|---|
| 1 | `every 10, with a blind reviewer` | Batches ten decisions and adds a fresh, independent assessment. Requires a host that can actually launch a reviewer in fresh context and consumes additional allowance. |
| 2 | `every 10, no blind reviewer` | Batches ten decisions for the current assistant to review. Keeps the batch cadence with less overhead. |
| 3 | `per decision` | Brings each material proposed decision to you for approval before acting on it. Gives you the most immediate oversight and interrupts work more often. |
| 4 | `off` | Disables planned decision reviews. Decisions are still recorded. This is the fallback if no mode is selected. |

Suggest option 1 if the host can run a fresh reviewer and the user wants the extra
assessment. In solo mode, options 2 to 4 need no separate assistant.

Translate this reply template into the user's language. Include one role line for each
relevant host. `unknown` and `skip` are valid for plans. For each role accept a model
family as `<family> latest`, `auto`, or `host default`. Also accept one choice for all roles or `work solo` for
delegation. `auto` lets Builder select an available model when the host allows it.
`host default` leaves model selection to the host. If the user skips model choices on
a fresh install, use `host default` for the Orchestrator and `auto` for the other roles.
If they skip delegation, the default is to use helpers where available and permitted.

```text
Name, role, tone, language: …
Plans I use (Claude, OpenAI/Codex, Gemini, or skip): …
Claude Code families (Orchestrator / Helper / Reviewer / Decision audit; e.g. Opus latest or Sonnet latest): …
Codex families (Orchestrator / Helper / Reviewer / Decision audit; e.g. Astra latest or Sol latest): …
Gemini CLI families (Orchestrator / Helper / Reviewer / Decision audit; e.g. Gemini Pro latest or Gemini Flash latest): …
Helpers (orchestrator with helpers / work solo): …
Decision review (1 / 2 / 3 / 4): …
Enable local Trail HTML? (yes / no, off if skipped): …
```

Plan names are optional context for allowance and come from what the user actually uses.
Ask for plan or tier names only. Check model IDs, available selections and reviewer
capabilities in the configured host before committing to a setup. A plan name alone
establishes neither a model selection nor API access. Browser subscriptions and configured
coding hosts can have different access. If a requested choice cannot be verified, say so
and let the user confirm a fallback or retain it as an unverified preference. Never infer
a preference or entitlement from the current chat model, account defaults, or a plan
name. Ask for no billing details, account credentials, or API keys.

Use the canonical field labels `Plans:`, `Role models:`, `Decision review:` and
`Trail HTML:` inside the PERSONALIZE block. Keep the role labels and mode values shown
above even when the prompt is translated. For multiple hosts in a field, put each
host's entry on the same line, separated by `; `. Keep the user's other personal rules
and any existing host choices during an approved merge. The examples below show one
host with default values.

```text
- Plans: Codex=unknown
- Role models: Codex (Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto)
- Decision review: off
- Trail HTML: off
```

Save named choices in family form for all four roles, including when one answer covers
all roles. Use the same family wording in any new delegation rule. If a fresh answer
gives a version, confirm the intended rolling family before saving it. The ID used
to verify access belongs to the current run.

Use the same shape with `Claude Code` or `Gemini CLI` as the host where applicable.
An explicit `Helpers: work solo` takes precedence over role model choices. Recording a
model preference does not switch the running model or change host settings.

For a project-only setup, keep project preferences in the block described in section 6.
In a shared project, omit subscription tiers unless the user asks to record them there.
An existing or separately requested user-wide install can keep those details private to
the user's local instructions.

## 3. Handle existing content

- **Already identical:** leave it alone and report no change. A repeat install should
  create no duplicate loading lines, redundant copies or unnecessary backups.
- **Kit-owned update:** preserve personalization and review any other local edits. The
  version marker alone does not prove all text is replaceable. Preserve local skill
  changes unless the user has explicitly chosen their replacement. Every update also
  runs section 5 for the user's existing projects.
- **Existing custom instruction file:** propose a small merge, use a separate BuilderKit
  entry file, or skip. For a separate entry file, install the personalized instruction
  template as `builder-kit-entry.md`. Add one approved line to the custom file.
  For Claude Code or Codex, use `Read builder-kit-entry.md beside this file and follow its Builder protocol.`
  For Gemini CLI, use `@./builder-kit-entry.md`. Keep the shared protocol beside the
  separate entry. Record that the custom instruction file loads it, and update the
  entry on future runs. Preserve the custom instruction file.
- **Protected or read-only target:** leave it untouched and report the conflict. Do not
  change permissions or bypass a denied write to force the installation.

Before changing an existing target, make an exact backup next to it with date, time and a
unique suffix. Create the backup only if its path is unused; two updates in one day must not overwrite the
first backup. Back up modified skill files too. Never replace an entire skill directory
blindly: it may contain personal resources. Preserve unrelated files and folders.

## 4. Upgrade a 1.x installation

1. Detect whether the old personalized protocol is CLAUDE.md or builder-protocol.md.
   The latter was loaded by a custom CLAUDE.md using `@builder-protocol.md`.
2. Capture its PERSONALIZE block verbatim and inspect local edits outside that block.
3. For the direct case, prepare the current Claude entry with that block, plus PROTOCOL.md as
   builder-protocol.md. Back up old content before the reviewed replacement.
4. For the old import case, prepare builder-kit-entry.md with the preserved block and
   PROTOCOL.md as builder-protocol.md. Propose replacing only the old import line in the
   custom CLAUDE.md with the ordinary read instruction from section 3. Leave all other
   custom content untouched. Apply only once the concrete migration is authorized.
5. Copy changed skill files under the same names after handling local modifications.
6. Never replace project STATUS, JOURNAL, DECISIONS, LESSONS, RESEARCH or artifacts during
   an upgrade. Section 5 adds the `## Project` block; that is the only change 2.1 needs in
   a project. Offer a separate
   project-instruction migration if Codex should share an existing Claude project's facts.
   Do not overwrite project-specific notes with placeholders.
7. If adding Codex or Gemini CLI beside Claude, carry preferences only when requested
   and prepare the approved entry and skill location for each added host.

## 5. Give existing projects an identity (every update)

From 2.1 a project's `docs/STATUS.md` carries a `## Project` block: its id and the folder
it lives in. Projects set up by an older kit do not have one. Without it the assistant
cannot tell a project from a copy of it, and in live testing a small model resumed old
work in a copied folder and overwrote files there. This step closes that for every
project you are shown. Run it on every update, including an update from 2.1.0, and
after a 1.x upgrade.

1. Ask once: "Which folder or folders hold your Builder Kit projects? Projects set up by
   an older version are missing the line that tells a project apart from a copy of it,
   and I can only add it to folders you point me at. I will look for projects beneath
   them and change nothing until you confirm." Reuse folders the user
   already named. If the user declines, skip this step and say that the assistant will
   ask about the identity the first time it starts in each older project.
2. Find every `docs/STATUS.md` beneath those folders. Skip `.git`, `node_modules`, other
   dependency and build folders, and anything you cannot read. Do not follow links out of
   the named folders. A kit project's STATUS.md has `## Now` and `## Tasks` sections;
   list any other STATUS.md as "not a kit project, skipped".
3. Look for copies before you list anything. Take every found project that has no
   `## Project` block and compare its `## Tasks` section with each other one. Identical
   task lines mean one folder is probably a copy of the other; call them a **copy group**.
   Folders whose names differ only by a suffix such as `-fork`, `-copy` or `-old` are
   also a copy group. Copies are the case this step exists for: an older conversation
   resumed in the wrong one of them is how files get overwritten.
4. Show one list, one line per project folder, as absolute paths:
   - **will add:** no `## Project` block and not in a copy group. Show the block you will
     add: `Project id` = the folder's name plus today's date (`cnc-plotter-2026-09-17`),
     `Project root` = the folder's absolute path.
   - **copy group:** list its folders together and ask which one is the original. The
     original gets its own block. Every other folder in the group gets the original's
     block, unchanged: the original's id and the original's root. That is what a copy
     made after this update would carry, so the first session in each copy asks "moved
     or copy?" and registers it with a `Copied from` line when the user says "a copy".
     Do not register a copy under its own root here: in live testing a small model
     resumed old work in a copy that was registered as its own project, even with a
     `Copied from` line, and edited its files in 5 of 6 runs. If the user does not know
     which folder is the original, treat the one whose `docs/` files changed least
     recently as the original, and say so.
   - **already set:** the block exists and its root is this folder, or reads
     `any clone of this repository`. No change.
   - **moved or copied since 2.1:** the block exists but its root is another folder.
     Change nothing; the assistant asks "moved or copy?" in that folder at the next
     session start. Say so.
   - **skipped:** not a kit project, or unreadable.
5. Ask once, in one message: "Add the identity to the N projects above? For each copy
   group, which folder is the original? Getting the original right is what stops a
   later conversation editing the copy by mistake." Wait for the answer. On yes, insert only the
   block (heading, id and root) above `## Now`. Change nothing
   else in the file and nothing else in the project. The report lists every file changed,
   and a project under Git shows the lines in its diff. On no, change nothing.
6. Re-read each changed STATUS.md and confirm its root: its own folder, or for a copy,
   the original's folder.

Be honest about the limit: this step can only change the projects it was pointed at.
Tell the user: "Projects outside these folders still lack an identity. The assistant will
ask to add one, before doing anything else, the first time it starts in each of them."
That question is the backstop in PROTOCOL.md; it is not a substitute for this step.
A copy made after this step carries the original's root, so the assistant will ask
whether it was moved or copied. Do not say the projects "can no longer be mistaken for
copies": the identity makes a mistake visible to the assistant, it does not prevent one.

## 6. Copy the files and set up an optional project

Copy the chosen instruction file, shared protocol and the seven default skill folders,
each containing SKILL.md: checkpoint, log-lesson, next-task, premortem, research-method,
session-end and session-start. Copy only the files reviewed for this install.
The core install is offline once you have the source files. Python and hooks belong to
the optional dashboard setup below. The core can add the projects-list settings
allowance described below when the user requests it.

For an explicitly named fresh project, copy the project template's shared `AGENTS.md`,
five `docs/` records, and `artifacts/` starter. Copy `CLAUDE.md` for Claude Code and
`GEMINI.md` for Gemini CLI when selected. If Gemini CLI already loads `AGENTS.md` as a
project context file, reuse it. For a different configured name, merge the approved
loader into its existing context file. Preserve existing instructions and records.
Keep project purpose, conventions and actual build or test commands in shared `AGENTS.md`.
Fill the `## Project` block in `docs/STATUS.md` with a new Project id and the project's
absolute path as Project root. The assistant needs that block to identify this project
before writing records there.

For a project-only setup with no global Builder protocol, put PROTOCOL.md in the project
as `builder-protocol.md`. Add this startup instruction and the agreed PERSONALIZE block
to shared `AGENTS.md`.

> At every session start or resume, load `builder-protocol.md` from this project's root
> beside `AGENTS.md`. Apply the PERSONALIZE settings in this file. Use the protocol's
> codename and reply opening, location check and write gate. Read `docs/STATUS.md` in the
> folder identified by that check before other project records. Follow the protocol for
> project memory, checkpoints and reviews. Use the installed Builder skills by name,
> starting with `session-start` once the protocol is loaded.

When Claude Code or Gemini CLI is selected, keep `@./AGENTS.md` in its project wrapper.
In this project-only setup, also add `@./builder-protocol.md` to the wrapper so the host
can load the project copy directly. Verify that both imports load. In Codex, verify the
root `AGENTS.md` directs it to this project's protocol.

Some retained template headers use older guidance: save lessons only at session end,
put project rules in CLAUDE.md or always give a confidence percentage. Follow PROTOCOL.md:
save corrections promptly, keep shared project rules in AGENTS.md when multiple assistants
use it, and explain confidence through evidence. Percentages are optional. Preserve
existing records and do not rewrite historical entries during installation.

### Full audit and Design guide

- Add [full-audit](skills/full-audit/SKILL.md) only when the user explicitly selects it.
  Use the same target mapping, discovery checks, backups and conflict handling as for
  the default skills. Include its SKILL.md in the target list and confirm the intended
  user-wide or project-only scope. On updates, include Full audit when its installation
  is known or the user requests it.
- When the user chooses the [Design guide](editions/design/README.md) for a specific
  project, review its relevant instructions and proposed
  changes with them. Apply the agreed guidance in that project's existing instruction
  file. For a shared project, keep it in AGENTS.md and verify that each selected host
  reads it through the mapping above.
  Keep the guide's scope local to the selected project.

### Job-search research

Add [job-search-research](skills/job-search-research/SKILL.md) when the user
selects it. Use the same user-wide or project-only skills location, discovery checks,
backups and conflict handling as for the default skills. Copy the whole skill folder,
including `reference/` and `templates/`. Include the individual files in the target
list. On updates, include the skill when its installation is known or the user requests
it. Keep candidate data in the user's private campaign workspace.

### Trail HTML dashboard

When the preferences prompt includes Trail HTML, ask in the user's language whether to
enable the local dashboard. Explain that it creates `artifacts/trail-map.html` for a
project and a local overview, and is off by default. Reuse any earlier choice. Record
`Trail HTML: on` or `Trail HTML: off` in a fresh or explicitly approved PERSONALIZE
block. If the user says no or skips it, leave it off.
Install no tracker files or templates, skip Python and hooks, and generate no dashboard
pages. The project records, decision reviews and Job-search research HTML reports work
independently of this option.

If the user enables the dashboard, follow the [tracker guide](tracker/README.md) for
Python, the versioned tracker files and manual rendering with Claude Code, Codex, or
Gemini CLI.
Keep `trail.py` and its HTML templates together. Review the target paths and changes
before installing. Verify the project dashboard and overview at the
[documented output locations](tracker/README.md#render-a-project).

Use manual rendering by default. Where Claude Code is selected, offer manual rendering or
[optional hooks](tracker/README.md#optional-claude-code-automation). Make those settings
changes only when the user selects hook automation and has reviewed the specific edits.
Codex and Gemini CLI use manual rendering.

On updates, keep the prior choice and manual or hook setup unless the user asks to
change it. Preserve a known enabled dashboard from an older version even if it has no
`Trail HTML:` field. For a requested opt-out, follow the
[removal steps](tracker/README.md#upgrade-or-remove), preserve project records and apply
an approved edit to set `Trail HTML: off`.

### The projects list (optional)

Offer it once, with its reason: "May I keep a list of your projects, so that from any
project you can ask what else is going on? It is one text file in a small folder of its
own, `.builder` in your home folder. To update it without asking you each time I need one
permission, for that folder only." On no, leave `Projects list: none` in the PERSONALIZE
block and change nothing else. On yes:

1. Create `.builder/projects.md` in the user's home folder with the single line
   `# Builder projects`, unless it already exists. The same list can serve each host.
2. Write the file's absolute path into the `Projects list` bullet of the PERSONALIZE block
   in each installed instruction file. The assistant uses the list only when that bullet
   names a path.
3. Show the exact permission line and the settings file it goes into, and add it on a
   yes. Check the host's current documentation for the exact form first; do not copy it
   from this page unchecked. At the time of writing: for Claude Code, one allow rule for
   edits in that folder, `Edit(~/.builder/**)`, under `permissions.allow` in the user
   settings file; for Codex, the folder's absolute path under `writable_roots` in the
   `[sandbox_workspace_write]` table of its config file. Back the settings file up first,
   add only the approved line, and preserve the rest of the file. In Gemini CLI, use the
   normal host permission prompts for list access and edits. If the user chooses the
   list without a dedicated permission, use existing host permissions.
4. Add an entry for each project that section 5 found and each project this install set
   up, in the format PROTOCOL.md gives. Take `About` and `Status` from the project's
   `docs/STATUS.md`; where it says nothing, write `not described yet`.

To undo: remove the permission line, set the bullet back to `none`, and delete the
`.builder` folder.

## 7. Verify, then report

Re-read the installed targets. Verify that personalization survived byte-for-byte apart
from any explicitly approved edits. Confirm that each requested host's role models,
decision review mode, optional plan and Trail HTML choice match what the user approved.
Check that the shared protocol is beside the instruction file and that file references
work. Check each installed skill's YAML `name` and `description` and verify its referenced
files. Confirm that no unrelated file changed and the five project memory files are
present, a set-up project's STATUS.md Project root is that project's folder, and all
existing project records are preserved. List the projects that received an identity in
section 5, the copies that now carry their original's identity and will ask "moved or
copy?" at their next session, and the folders that were not searched. If a projects list
was set up, confirm the file exists, the bullet names its absolute path, and the
permission line is in the settings file exactly as shown to the user.

Start a fresh session in the intended project for each selected host. Ask it to name the
loaded instruction files and project records and invoke `session-start`. Verify that it
can read the adjacent protocol. A fresh assistant reply also checks working authentication
and access. Check that the seven core skills and each selected optional skill are enabled
and available using the host's own discovery.

- **Claude Code** uses the slash-command picker. Use `/skills` if the installed version
  offers it, or type `/` and look for the installed skill names. [Claude Code skills](https://code.claude.com/docs/en/skills)
- **Codex CLI** uses `/skills`. Inspect the choices there. [Codex commands](https://developers.openai.com/codex/cli/slash-commands)
- **Gemini CLI** uses `/memory show` to display the loaded instruction text. Use
  `/skills list` in that session or `gemini skills list --all` from the project folder
  to check skills. [Gemini CLI commands](https://geminicli.com/docs/reference/commands/) ·
  [Agent Skills](https://geminicli.com/docs/cli/skills/)

If the user enabled Trail HTML, verify manual rendering and any explicitly installed
Claude Code hooks. Report **files verified; fresh-session loading unverified** for each
host where you could check the files only.

Report exact targets, installed version, preserved preferences, backups, skipped conflicts,
validation performed and remaining steps.

To undo, restore the exact pre-install backups and remove only known kit-owned additions
after review. Keep project memory. Never erase whole configuration or skills directories.

## 8. Offer the browser version, once, at the end

Some of the same person's work happens in an assistant on a website rather than on their
computer. After a successful install, offer once:

"Do you also use an assistant in a browser? I can write you a short personalised version
of these habits to paste into its custom instructions."

On yes, write a plain text file into the project the user chose, named
`builder-browser-instructions.txt`, and tell them where it is. Build it from the answers
they already gave: their name, role, tone and language, then the few habits that work with
no files at all, written in the second person. Keep it short and specific to them, not a
copy of the protocol. `PREFERENCES.txt` in the kit is the longer reference to draw from;
what you hand the user is the short personalised version of it.

Be straight about the limits. A custom-instructions field holds a limited amount of text,
and how much differs by vendor and changes: do not paste pages into one, and do not state
a character limit you have not checked in that vendor's current documentation. Say that a
plain browser assistant cannot read or write their project, so anything it produces comes
back by hand, and that pasting it into the settings is theirs to do. If the user has
connected that assistant to their files, for example through GitHub or a cloud drive, say
that it may be able to keep the notes too, and that this depends on the connection and is
not something the kit sets up or has tested. On no, skip this and do
not raise it again.
