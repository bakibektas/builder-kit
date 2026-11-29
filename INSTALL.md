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
  a dedicated edit permission if you choose them. The optional kit hub brings its own
  Python on Windows and macOS and has manual commands for all three hosts. Claude Code
  hooks are a separate choice.
  [Kit hub setup](#kit-hub)

### What it will ask you, and why

The installer reuses choices you have already given. It asks for any missing personal
preferences together. Here is what can come up and why.

| It asks | Because |
|---|---|
| Are you talking to me in Claude Code, Codex or Antigravity CLI on your computer? | The kit is files on your computer. A chat window in a browser or phone app cannot install it. |
| What should I call you? | So it speaks to you by name, and never has to ask again. |
| What do you do, and how should I talk to you (tone, language)? | So it speaks to you in the language and level of detail you prefer. Your project notes use the same language unless you choose another. |
| Which plans or tiers do you use, and which models should work in each role? | So it can propose a setup that fits your hosts and allowance. You can skip the plan names and let each host use its defaults. |
| One assistant in charge with help, or work solo? | So you choose whether the assistant can delegate. This is part of the same preferences question. |
| Add the role files for helpers and reviewers, and the hooks? Should the hooks only warn, or also stop the work? | Role files give a helper only its task and its rules. Hooks are small checks the assistant runs by itself, for example a warning when a task is closed without a review. They need Python. Warn is the default. |
| Turn on the kit hub? | Off by default. Turn it on if you want one page on your computer that shows all your projects. |
| Python is not installed: may I install it? | Only on Linux, or when the kit's own Python cannot be downloaded, and only if you turn on the kit hub or the hooks. The hub is built by a small Python program; on Windows and macOS the kit brings its own. |
| Claude Code deletes chats after 30 days: may I keep them for a year? | Only for Claude Code. A project you come back to after a month still has its chats, and the kit hub still has their token counts. |
| Which assistants should I set up: Claude Code, Codex, Antigravity CLI, or a combination? | They keep their instructions in different folders. |
| Which project folder, if you want one set up now? | It never guesses a folder; your notes go where you say and nowhere else. |
| You already have instructions of your own here: merge, keep separate, or skip? | So it does not quietly paint over something you wrote yourself. |
| Which folders hold your older projects? | Projects set up by an older version are missing the line that tells a project apart from a copy of it, and it can only add that line to folders you point it at. |
| Which of these folders is the original? | Two folders with identical notes are usually one copied from the other, and getting this right is what stops an old chat editing the copy by mistake. |
| May I keep a list of your projects, and update it without asking each time? | So that from any project you can ask what else is going on. It needs one permission, for one small folder that holds only that list, and you see the exact line first. |
| Git is not installed: may I install it? | Every checkpoint is saved as a local Git commit, so any change can be undone. |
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

**First check where you are, and ask.** The kit installs only from a coding assistant that
runs on the user's computer with access to its files: Claude Code, Codex or Antigravity
CLI. Check your own tools first. If this host gives you no way to read and write files on
the user's computer (a chat window in an app or a browser, a phone app), say so in one
line and do not walk through an install you cannot perform: "I can't open folders on your
computer from here, so the kit can't be installed in this window. Open Claude Code,
Codex, or Antigravity CLI on your computer and ask me again there." You may still explain
what the kit does. Never offer files to copy and paste as a substitute install. If you can
write files, still ask the user in your first answer which of the three they are using,
with its reason: "The kit lives in files on your computer, so it needs one of these." A
chat window with a file tool of its own can look like a local host; the user's answer
settles it.

1. Fetch the kit yourself from the repository address the user gave, into a scratch
   location. The user downloads nothing, unzips nothing, and never has to open or work
   inside the kit's own folder. Try these in order and stop at the first that works:
   - `git clone --depth 1 https://github.com/bakibektas/builder-kit <scratch folder>`;
   - without Git, download the archive with the shell and unpack it:
     `https://github.com/bakibektas/builder-kit/archive/refs/heads/main.zip`
     (`curl -L -o` on macOS and Linux, `Invoke-WebRequest -OutFile` in PowerShell);
   - read the files one by one with the host's web tools from
     `https://raw.githubusercontent.com/bakibektas/builder-kit/main/<path>`.
   If the host's sandbox blocks the network, ask the user to approve that one command and
   say why: "I need to download the kit from GitHub; your assistant runs commands without
   internet unless you allow it." Codex, for example, asks for approval when a command must
   leave its sandbox. Only when every route is refused, tell the user what blocked it and
   which host setting allows it.
2. Read README.md, INSTALL.md and PROTOCOL.md before you describe them. Describe what you
   read, not what a kit like this usually contains.
3. Answer in plain words, leading with what was asked rather than a feature list: what it
   would add, which folders it would write in, what it changes about the way you work, and
   what it does not do. Name both destinations concretely: the assistant's own settings
   folder, and the project folder the user chooses.
4. Answer "is it safe?" specifically. The core adds instructions, skills and, when
   requested, local project records. After fetching the kit, the core can be installed
   offline. Explain which files the install touches and how to restore the backups.
   If the user asks about the kit hub, explain that it runs local Python code and
   writes a local HTML page that can contain project data. On Windows and macOS that
   Python comes from the kit's own release and is checked against its published
   fingerprint before it is unpacked. Describe the optional Claude Code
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

Determine which of Claude Code, Codex, and Antigravity CLI the user wants from their request
and the host they are using. Antigravity CLI is Google's local `agy` command, which
replaced Gemini CLI for individual Google accounts. Verify that the user's `agy` is
signed in and can run a fresh session. A plan name or `agy --version` alone only helps
identify the setup. Do not install `agy`, change its sign-in, add an API key or turn on
paid overages as part of this install.
Ask only for missing choices that affect the installation, and give each question a
one-line reason as you ask it; the reasons are listed at the top of this file.
The kit is installed user-wide (global) in every case, so it works in every project the user
opens. A project folder the user names is set up on top of it, never instead of it. When the
user asks for one project only, say in one line that the kit is made to be installed user-wide
and that their other projects would otherwise get nothing, then do what the user chooses. Do not invent a project path. Inspect existing
instructions first.

- Run `git --version`. If Git is missing, suggest installing it, with its reason: "Git
  keeps a local history of your projects and their notes, so any change can be undone; the
  kit saves one at every checkpoint." On a yes, use the official route for the system:
  `winget install --id Git.Git -e` on Windows, `xcode-select --install` on macOS, the
  distribution's package manager on Linux. Install nothing without the user's yes.
- For standalone setup, use the paths below. Run `claude --version`, `codex --version`,
  or `agy --version` for each selected host. If a command is unavailable, report that
  the command-line application could not be checked. File preparation may continue if
  requested. Confirm working installations in section 7.
- For Codex, inspect applicable AGENTS.override.md files and report if they take
  precedence over AGENTS.md. Do not remove overrides or edit config.toml to force this kit to load.

| Source | Claude Code destination | Codex destination | Antigravity CLI destination |
|---|---|---|---|
| Global entry | `global/CLAUDE.md` → `~/.claude/CLAUDE.md` | `global/AGENTS.md` → `$CODEX_HOME/AGENTS.md`, default `~/.codex/AGENTS.md` | `global/GEMINI.md` → `~/.gemini/GEMINI.md` |
| `PROTOCOL.md` | `builder-protocol.md` beside the global entry | `builder-protocol.md` beside the global entry | `builder-protocol.md` beside the global entry |
| All 21 language packs, `languages/<code>.md` | `builder-languages/` beside the global entry | `builder-languages/` beside the global entry | `builder-languages/` beside the global entry |
| Project template, `project-template/` | `builder-template/` beside the global entry | `builder-template/` beside the global entry | `builder-template/` beside the global entry |
| Fifteen default skill folders in `skills/` | `~/.claude/skills/` | `~/.agents/skills/` | `~/.gemini/config/skills/` |
| Role files, `roles/<host>/` (optional, [Roles and hooks](#roles-and-hooks)) | `~/.claude/agents/` | `$CODEX_HOME/agents/`, default `~/.codex/agents/` | `~/.gemini/config/agents/` |
| Hooks, `hooks/` (optional, [Roles and hooks](#roles-and-hooks)) | merged into `~/.claude/settings.json` | merged into `$CODEX_HOME/hooks.json` | merged into `~/.gemini/config/hooks.json` |

User instructions and skills apply across the user's projects; project instructions and
skills apply within one chosen project. The remaining targets and the invocation form:

| Component | Claude Code | Codex | Antigravity CLI |
|---|---|---|---|
| Project skills alternative | `.claude/skills/` | `.agents/skills/` | `.agents/skills/` |
| Project instructions | `CLAUDE.md` imports shared `AGENTS.md` | `AGENTS.md` | `AGENTS.md`, read directly |
| Explicit skill | `/checkpoint` or name | `$checkpoint` or name | Ask for `checkpoint` by name |

The global templates are a small core: the role switch and the safety rails. They do not
include the protocol. The orchestrator reads `builder-protocol.md` before its first edit,
and loads its rules from the `role-orchestrator` skill, so a helper never carries either.
Never turn the read instruction into an include: helpers would then load the protocol too,
and Antigravity CLI cuts each instruction file off at 24 KB, while the protocol is longer.
[Claude Code memory files](https://code.claude.com/docs/en/memory#import-additional-files)

For Codex, the documented portable skill path is `.agents/skills`; some deployments also
expose legacy `.codex/skills`. Check actual discovery and avoid duplicates. Respect a
custom CODEX_HOME for instructions; do not assume it relocates the documented user skill
directory. Applicable AGENTS.override.md files can take precedence over an AGENTS.md
file. See the
[official instruction guide](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
and [official skills guide](https://learn.chatgpt.com/docs/build-skills).

For Antigravity CLI, the user-wide instruction file is `~/.gemini/GEMINI.md` and user
skills go in `~/.gemini/config/skills/`. In a project it loads `GEMINI.md` and
`AGENTS.md` from the working folder and each parent folder up to the repository root, and
project skills from `.agents/skills/`. Workspace skills take precedence over user skills.
In a project shared with Codex, one `.agents/skills/` copy serves both hosts. Check
existing skills before sharing or moving any. The built-in `agy-customizations` skill in
`agy` describes these locations for the installed version; check it if they seem to differ.

If Antigravity CLI asks whether to trust the project, leave that decision with the user.
Report any instructions or skills that the current trust setting prevents it from
loading.

For a manual install, follow this target mapping and the conflict checks below: copy the
personalized instruction file, PROTOCOL.md as builder-protocol.md, the project template as
`builder-template/` and the language packs as `builder-languages/` beside it, and the fifteen
default skill folders into the user-wide locations. The assistant copies records from `builder-template/` when it sets up a new
folder. Copy the template into a project folder only when the user names one. Leave the fetched copy unchanged while you install from it; it
is a scratch source, not a folder the user keeps working in.

On Windows resolve `~` from the user's profile directory. Use PowerShell literal paths;
do not repurpose HOME, CODEX_HOME or another system variable. Honor an existing custom
Claude configuration directory if the environment supplies one. Install skills in the
user-wide location for each host. Check any older Codex skill locations before adding
another copy.

## 2. Prepare a reviewable change

**First, before anything is written, check for an adapted setup.** Some users have
translated the kit into their own language. Look at the installed protocol, the
instruction file, the skills folder and the project records. The setup is adapted if the
protocol or instruction file is not in English or is a rewrite of the kit's text, if there
are skill folders not named like the kit's fifteen whose content is the kit's routines, or
if a project's `docs/STATUS.md` has the kit's shape under headings that no language pack
gives. If it is, pause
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
instruction file's PERSONALIZE block and ask the [kit hub question](#kit-hub)
in the same message. On the first upgrade from a pre-v3 version, offer
to add the missing plan, role model and decision review preferences in the same prompt,
and the two language lines, both set to the language the old `Language` line names.
Include the kit hub choice if there is no earlier hub or dashboard choice or known enabled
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
Helper or Decision audit model also makes sense for demanding work. Opus, Astra or Gemini Neon for
the coordinator and Sonnet, Sol, Gemini Argon or Gemini Flash for a helper are examples
only where the host exposes those model choices. A reviewer can use the same model as the original assistant if it has the
fresh context required for a blind review.

Decision review is part of the kit, not a question: every ten decisions the assistant
reviews them. Save `every 10, with a blind reviewer` when the host can start a reviewer in
fresh context, and `every 10, no blind reviewer` when it cannot or the user works solo.
Tell the user in one line which one you saved and why.

Translate this reply template into the user's language. Include one role line for each
relevant host. `unknown` and `skip` are valid for plans. For each role accept a model
family as `<family> latest`, `auto`, or `host default`. Also accept one choice for all roles or `work solo` for
delegation. `auto` lets Builder select an available model when the host allows it.
`host default` leaves model selection to the host. If the user skips model choices on
a fresh install, use `host default` for the Orchestrator and `auto` for the other roles.
If they skip delegation, the default is to use helpers where available and permitted.

```text
Name, role, tone, language: …
Language for project notes, if not the same: …
Plans I use (Claude, OpenAI/Codex, Google AI, or skip): …
Claude Code families (Orchestrator / Helper / Reviewer / Decision audit; e.g. Opus latest or Sonnet latest): …
Codex families (Orchestrator / Helper / Reviewer / Decision audit; e.g. Astra latest or Sol latest): …
Antigravity CLI families (Orchestrator / Helper / Reviewer / Decision audit; e.g. Gemini Neon latest or Gemini Flash latest): …
Helpers (orchestrator with helpers / work solo): …
Turn on the kit hub? (yes / no, off if skipped): …
```

Plan names are optional context for allowance and come from what the user actually uses.
Ask for plan or tier names only. Check model IDs, available selections and reviewer
capabilities in the configured host before committing to a setup. A plan name alone
establishes neither a model selection nor API access. Browser subscriptions and configured
coding hosts can have different access. If a requested choice cannot be verified, say so
and let the user confirm a fallback or retain it as an unverified preference. Never infer
a preference or entitlement from the current chat model, account defaults, or a plan
name. Ask for no billing details, account credentials, or API keys.

Set up the two languages from the language the user gave. `Language` is the language the
assistant speaks and the kit hub shows. `Records language` is the default for new
projects: the names of their folders and files, their headings and what is written in
them. Set both lines to that language, written in its own name with its code, for example
`- Language: Türkçe (tr). Replies and the kit hub use it.` When the user chose another
language for project notes in the same reply, use that one for `Records language`. Offer
only the languages in `languages/README.md`: each has a pack that holds every translated
word, so no assistant has to guess a name. When the user's language has none, say so and
ask which listed language to use instead.

Copy all 21 packs into `builder-languages/` beside the protocol of each enabled assistant,
whatever the user chose: each project can have its own records language, and the
assistant recognises records written in any of them. Keep `builder-template/` in English;
the assistant renames and translates the records with the right pack when it sets up a
project. Existing projects keep their names and language. Tell the user in one line that
both languages can be changed later in the kit hub's settings, or by asking the assistant.

Use the canonical field labels `Language:`, `Records language:`, `Plans:`, `Role models:`,
`Decision review:` and `Kit hub:` inside the PERSONALIZE block. An older `Trail HTML:` line is the same setting;
in an approved merge, rename it to `Kit hub:` and keep its value. Keep the role labels and mode values shown
above even when the prompt is translated. For multiple hosts in a field, put each
host's entry on the same line, separated by `; `. Keep the user's other personal rules
and any existing host choices during an approved merge. The examples below show one
host with default values.

```text
- Plans: Codex=unknown
- Role models: Codex (Orchestrator=host default, Helper=auto, Reviewer=auto, Decision audit=auto)
- Decision review: every 10, with a blind reviewer
- Kit hub: off
```

Save named choices in family form for all four roles, including when one answer covers
all roles. Use the same family wording in any new delegation rule. If a fresh answer
gives a version, confirm the intended rolling family before saving it. The ID used
to verify access belongs to the current run.

Use the same shape with `Claude Code` or `Antigravity CLI` as the host where applicable.
An explicit `Helpers: work solo` takes precedence over role model choices. Recording a
model preference does not switch the running model or change host settings.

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
  For Claude Code, Codex or Antigravity CLI, use
  `Read builder-kit-entry.md beside this file and follow its Builder protocol.` Keep the shared protocol beside the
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
7. If adding Codex or Antigravity CLI beside Claude, carry preferences only when requested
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

Copy the chosen instruction file, shared protocol, the project template as
`builder-template/` and the 21 language packs as `builder-languages/` beside them, and the
fifteen default skill folders, each containing SKILL.md: checkpoint, create-theme, log-lesson,
next-task, premortem, research-method, review-task, role-helper, role-orchestrator,
role-reviewer, session-end, session-start, start-helper, switch-language and tidy-records. Copy only the files reviewed for this install.
Write each file yourself, with your file tools or the shell; never hand the user a script or
commands to run in place of the install.
The core install is offline once you have the source files. Python and hooks belong to
the optional roles and hooks and the optional kit hub setup below. The core can add the projects-list settings
allowance described below when the user requests it.

For an explicitly named fresh project, copy the project template's shared `AGENTS.md`,
five `docs/` records, and `artifacts/` starter. Copy `CLAUDE.md` for Claude Code when
selected. Antigravity CLI reads the shared `AGENTS.md` directly and needs no wrapper.
Preserve existing instructions and records.
Keep project purpose, conventions and actual build or test commands in shared `AGENTS.md`.
Fill the `## Project` block in `docs/STATUS.md` with a new Project id, the project's
absolute path as Project root and the `Records language` preference as its Records
language, with the records named and translated by that language's pack. The assistant needs that block to identify this project
before writing records there.

When Claude Code is selected, keep `@./AGENTS.md` in its project wrapper.

Some retained template headers use older guidance: save lessons only at session end,
put project rules in CLAUDE.md or always give a confidence percentage. Follow PROTOCOL.md:
save corrections promptly, keep shared project rules in AGENTS.md when multiple assistants
use it, and explain confidence through evidence. Percentages are optional. Preserve
existing records and do not rewrite historical entries during installation.

### Roles and hooks

Offer these after the core files, one host at a time, in the same message as the other
choices. Each comes with a one-line reason. Install nothing the user did not say yes to.

**Why the roles exist.** The orchestrator, the session the user started, follows the global
file, the protocol and the `role-orchestrator` skill. A helper it starts should get only its
brief and its role's rules. Role files make the host start a helper with exactly that.

**Role files.** Reason to give: "These tell your assistant how to start a helper or a
reviewer with only its task and its rules, so it does not carry your long instructions or
our whole conversation." Copy the two files of the host from `roles/` into the folder in
the table in section 1. Before copying, set each file's model from the user's `Role models`
line: for `Helper` and `Reviewer`, put the model the user named in place of the commented
model line (Claude Code `model: <alias or id>`, Codex `model = "<id>"`, Antigravity CLI
`model: <flash or pro>`). For `auto` or `host default`, leave the line commented (Claude
Code, Codex) or `inherit` (Antigravity CLI): then the orchestrator picks, or the host does.

| Host | What the role files can do | What they cannot do |
|---|---|---|
| Claude Code (2.1.271 or later) | Keep the global and project instruction files away from the helper (`omitClaudeMd`); limit its tools; set its model and leave out the helper tool, so a helper starts no helpers | Limit the reviewer's edits to two files: the reviewer hook below does that |
| Codex | Give the helper its role's rules and model | Keep the global `AGENTS.md` away from a helper (the core's first paragraph tells a helper to skip it); limit tools or make a role read-only |
| Antigravity CLI | Keep rules, skills and hooks away from the helper (`inheritCustomizations: false`); set a model tier | Set an exact model; run the kit's hooks inside the helper |

**Hooks.** Reason to give: "Hooks are small checks your assistant runs by itself: at the
start they load the right role's rules, when a helper starts they check its brief names a
task, and when a turn ends they warn if a task was closed without a review." Hooks need
Python: use the kit hub's Python steps in [Kit hub](#kit-hub) (the kit's own Python on
Windows and macOS, otherwise the system's), and copy the tracker as the tracker guide says,
even when the kit hub stays off. If Python is missing, a hook prints one line saying the
checks did not run, and the assistant carries on.

Ask one more question when the user says yes: "Should the checks only warn, or also stop
the work? Warn is the default." On **stop**, add ` --block` after the event name in the
`PreToolUse` and `Stop` commands. Then a helper start that breaks the rules is refused, and
a turn that ends with a broken task rule goes on once so the assistant can put it right.

Take the host's file from `hooks/`. Put the Python path in place of `{PYTHON}` and the path
of `trail.py` in the tracker folder in place of `{TRAIL}`, both absolute, with forward
slashes. Back up the settings file first, then add each event's entries to the file's
existing arrays and keep everything else. Read the file back and check that it is valid
JSON. Show the user the exact entries before writing.

| Host | Settings file | Events | Note |
|---|---|---|---|
| Claude Code | `~/.claude/settings.json`, `hooks` object | SessionStart, SubagentStart, PreToolUse, SubagentStop, Stop | The `PreToolUse` check also stops a reviewer editing anything but the journal and STATUS |
| Codex | `$CODEX_HOME/hooks.json`, default `~/.codex/hooks.json` | SessionStart, SubagentStart, PreToolUse, SubagentStop, Stop | The user must trust each hook once with `/hooks`; Codex skips a hook that changed until it is trusted again. Codex hides a helper's brief from hooks, so only its type, `fork_turns` and `task_name` are checked |
| Antigravity CLI | `~/.gemini/config/hooks.json` | SessionStart, PreToolUse, PreInvocation, Stop | There is no helper start or stop event. A warning at helper start asks the user to confirm; warnings at the end of a turn appear before the next reply |

On updates, keep the user's choices: the role files they installed, the hooks, and warn or
stop. Show the differences in the role files and hook entries and replace them only on the
user's yes. To remove the hooks, delete only the kit's entries (their commands name
`trail.py hook`) and check the JSON.

To check the setup, start a fresh session in a registered project. The opening reply should
follow the orchestrator's rules. Ask it to start a helper for a small task; with hooks, a
brief without `Task:` and `Role:` lines draws a warning. `trail.py check <project>` prints
the task rules a project breaks and exits with 0 when none is broken, 3 when some are, and
1 when it cannot check.

### Full audit and Design guide

- Add [full-audit](skills/full-audit/SKILL.md) only when the user explicitly selects it.
  Use the same target mapping, discovery checks, backups and conflict handling as for
  the default skills. Include its SKILL.md in the target list and use the user-wide skills
  location. On updates, include Full audit when its installation
  is known or the user requests it.
- When the user chooses the [Design guide](editions/design/README.md) for a specific
  project, review its relevant instructions and proposed
  changes with them. Apply the agreed guidance in that project's existing instruction
  file. For a shared project, keep it in AGENTS.md and verify that each selected host
  reads it through the mapping above.
  Keep the guide's scope local to the selected project.

### Job-search research

Add [job-search-research](skills/job-search-research/SKILL.md) when the user
selects it. Use the same user-wide skills location, discovery checks,
backups and conflict handling as for the default skills. Copy the whole skill folder,
including `reference/` and `templates/`. Include the individual files in the target
list. On updates, include the skill when its installation is known or the user requests
it. Keep candidate data in the user's private campaign workspace.

### Kit hub

When the preferences prompt includes the kit hub, ask in the user's language whether to
turn it on. Explain that it is one local page, `~/.builder/kit-hub.html`, that shows every
Builder project with its full records, and that it is off by default. Reuse any earlier
choice. Record `Kit hub: on` or `Kit hub: off` in a fresh or explicitly approved
PERSONALIZE block. If the user says no or skips it, leave it off.
Install no tracker files or templates, skip Python and hooks, and generate no hub, unless the user chose the kit's hooks in [Roles and hooks](#roles-and-hooks), which need the tracker and Python.
The project records, decision reviews and Job-search research HTML reports work
independently of this option.

If the user turns it on, give the hub its Python. The hub is built by a small Python
program, and the user should not have to install Python for it.

**Windows and macOS: the kit's own Python.** Each kit release has one package per system.
A package holds the kit and, in its `python/` folder, a Python for that system. Do every
step yourself with your own tools; never hand the user a script or commands to run.

1. Choose the package for this computer. On Windows, `$env:PROCESSOR_ARCHITECTURE` is
   `AMD64`: the package is `windows-x64`. On macOS, `uname -m` prints `arm64` for an
   Apple chip, package `macos-arm64`, or `x86_64` for Intel, package `macos-x64`. Any
   other processor has no package: use the fallback below.
2. Take the version from the `Kit version` line of the instruction file you installed,
   for example `3.0.0`, so the Python comes from the same release as the kit.
3. Download two files from that release into the scratch folder where you fetched the
   kit: the package,
   `https://github.com/bakibektas/builder-kit/releases/download/v<version>/builder-kit-<version>-<package>.zip`
   (`.tar.gz` on macOS), and `SHA256SUMS.txt` from the same address.
4. Check the package's fingerprint, its SHA-256, against the package's line in
   `SHA256SUMS.txt`. In PowerShell:
   `(Get-FileHash -Algorithm SHA256 -LiteralPath <package>).Hash.ToLower()`. On macOS:
   `shasum -a 256 <package>`. If the two differ, stop: delete both downloads, unpack
   nothing, and tell the user that the download does not match the fingerprint the kit
   published, so you did not use it.
5. Unpack only the package's `python/` folder, to `~/.builder/python/`. On Windows that
   is `.builder\python` in the user's profile.
6. Copy the tracker as the tracker guide says, then run `trail.py version` with that
   Python: `~/.builder/python/python.exe` on Windows, `~/.builder/python/bin/python3` on
   macOS. Expect the kit version.

The tracker guide has these steps as full commands. [Release packages](tracker/README.md#release-packages)

If the download is refused or blocked, ask the user to allow the network for it, with its
reason: "I need to download the kit hub's Python from the kit's GitHub release; your
assistant runs commands without internet unless you allow it." Only when the user says no,
or the download still fails, use the fallback below, and say why.

**Linux, and the fallback.** Use the system's Python: run `python3 --version`, or
`py -3 --version` in Windows PowerShell. If Python 3 is missing, suggest installing it,
with its reason: "The kit hub is built by a small Python program, so it needs Python 3 on
this computer." On a yes, use the official route for the system. On Windows, run
`winget search Python.Python` to find the current Python 3 package, then
`winget install --id <that package id> -e`. On macOS, run `xcode-select --install`, as the
system's developer tools include Python 3, or use the installer from python.org. On Linux,
use the distribution's package manager. Install nothing without the user's yes. After an
install, open a new terminal and repeat the check. If the user says no, keep the kit hub
choice, skip the tracker files, and say that the hub needs Python before it can be built.
When Codex is selected and this Python is older than 3.14, also say that Codex stores its
older sessions compressed, and that Python 3.14 or later is needed to count their tokens.

Then follow the [tracker guide](tracker/README.md) for the versioned tracker files and
manual rendering with Claude Code, Codex, or Antigravity CLI. Every tracker command uses
the Python chosen here.
Keep `trail.py` and its HTML templates together. Review the target paths and changes
before installing. Verify the hub at its
[documented location](tracker/README.md#render-a-project).

After the first render, suggest a desktop shortcut with its reason: "May I put a shortcut
to the kit hub on your desktop? One click opens every project." Make it only when the user
says yes, with the [shortcut command](tracker/README.md#desktop-shortcut).

Use manual rendering by default. Where Claude Code is selected, offer manual rendering or
[optional hooks](tracker/README.md#optional-claude-code-automation). Make those settings
changes only when the user selects hook automation and has reviewed the specific edits.
Codex and Antigravity CLI use manual rendering.

Each render also reads how many tokens Claude Code, Codex and Antigravity CLI used, from
their own logs on this computer, so the hub shows tokens for every assistant without hooks.
[Token counts](tracker/README.md#token-counts)

The gear at the top right of the hub opens its settings; they save only when the hub is opened
with `trail.py serve`, otherwise each change is shown as text to paste into the assistant's chat.
Its Language category changes both languages. A project's own page has a Records language
control for that project; the assistant moves the project's records to the chosen language
as its first task in the next session there.
[Settings](tracker/README.md#settings)

On updates, keep the prior choice and manual or hook setup unless the user asks to
change it. On Windows and macOS with the kit hub on, download and check the new release's
package as in steps 1 to 4. Compare the first line of its `python/SOURCE.txt`, such as
`Python 3.15.2`, with the same line in `~/.builder/python/SOURCE.txt`. When they match,
keep the installed Python. When they differ or that file is missing, stop a running
`trail.py serve`, rename `~/.builder/python` to a backup name, unpack the new `python/` in
its place, run `trail.py version` with it, and then delete the backup. Preserve a known enabled dashboard from an older version even if it has no
`Kit hub:` or `Trail HTML:` field. Tell the user that the pages older versions wrote can
be deleted, as the [upgrade notes](tracker/README.md#upgrade-or-remove) describe. For a
requested opt-out, follow the [removal steps](tracker/README.md#upgrade-or-remove),
preserve project records and apply an approved edit to set `Kit hub: off`.

### Claude Code chat history

This applies only where Claude Code is selected. Claude Code keeps each chat on this
computer for 30 days by default and then deletes it. Its `cleanupPeriodDays` setting sets
that number of days. A project left alone for a month loses its chats, and the kit hub
loses their token counts. [Claude Code settings](https://code.claude.com/docs/en/settings)

Read `cleanupPeriodDays` in the user settings file: `~/.claude/settings.json`, or
`settings.json` in the folder `CLAUDE_CONFIG_DIR` names when it is set. If the value is
already 365 or more, keep it and do not ask. Otherwise offer the change once, in the same
message as the preference questions of section 2, with its reason: "Claude Code deletes
chats you have not used for 30 days. May I set it to keep them for a year, so a project you
come back to still has its chats and their token counts?"

On a yes, the settings file joins the target list. Copy it to a backup beside it first. Then add the
`cleanupPeriodDays` key with the value 365, or change only that key if it exists. Keep
every other setting as it is. Without a settings file, create one that holds only this
key. Read the file back and confirm that it is still valid JSON. On a no, change nothing,
and do not offer it again on updates.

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
   add only the approved line, and preserve the rest of the file. In Antigravity CLI, use the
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
decision review mode, optional plan and kit hub choice match what the user approved.
Check that the shared protocol is beside the instruction file, that `builder-languages/`
beside it holds all 21 packs, and that file references work. Check each installed skill's YAML `name` and `description` and verify its referenced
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
and access. Check that the fifteen core skills and each selected optional skill are enabled
and available using the host's own discovery.

- **Claude Code** uses the slash-command picker. Use `/skills` if the installed version
  offers it, or type `/` and look for the installed skill names. [Claude Code skills](https://code.claude.com/docs/en/skills)
- **Codex CLI** uses `/skills`. Inspect the choices there. [Codex commands](https://developers.openai.com/codex/cli/slash-commands)
- **Antigravity CLI** may not list its loaded files by name. Ask the fresh session what
  its instructions say about the reply opening, check that it opens with `<Codename> [O]`,
  and ask it to list the Builder skills it can use.

If the user chose role files or hooks, check them as [Roles and hooks](#roles-and-hooks)
says. If the user turned on the kit hub, verify manual rendering, the desktop shortcut if the
user asked for one, and any explicitly installed Claude Code hooks. Report **files verified; fresh-session loading unverified** for each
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
