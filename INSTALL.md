# Install or update the Builder Kit

## For the person installing the kit

Start with [How to install](README.md#how-to-install). Your assistant fetches the kit,
explains the plan and asks for approval. The manual steps depend on
[which assistant you use](#choose-the-assistant).

## For the assistant doing the installation

Run the installer and relay the user's choices. Use the installer for the kit's files.
You fill in the answers file with the user's preferences and may enter their choices
in the plan. Let the user decide each conflict.

## 0. Fetch the kit, then explain it before installing anything

Treat the first question about the kit as a request to read and explain it. Check for
local file and shell access and confirm which assistant the user is in. Explain that
the kit's instructions and notes live on their computer. If this session cannot reach
those files or run the installer, explain the kit and direct the user to a supported
local session in [Requirements](README.md#requirements).

1. Fetch the kit yourself from the address the user gave, into a scratch folder. The user
   downloads nothing, unzips nothing, and never works inside the kit's folder. Try these
   in order and stop at the first that works:
   - `git clone --depth 1 https://github.com/bakibektas/builder-kit <scratch folder>`;
   - without Git, download the archive with the shell and unpack it:
     `https://github.com/bakibektas/builder-kit/archive/refs/heads/main.zip`
     (`curl -L -o` on macOS and Linux, `Invoke-WebRequest -OutFile` in PowerShell);
   - for the initial explanation, read the files with the host's web tools at
     `https://raw.githubusercontent.com/bakibektas/builder-kit/main/<path>`. To install,
     you need the full tree or a matching release package.
   If the host's sandbox blocks the network, ask the user to approve that one command and
   say why: "I need to download the kit from GitHub; your assistant runs commands without
   internet unless you allow it." Only when every route is refused, tell the user what
   blocked it and which host setting allows it.
2. Read README.md, INSTALL.md and PROTOCOL.md before you describe them. Describe what you
   read, not what a kit like this usually contains.
3. Answer in plain words, leading with what was asked: what it would add, which folders it
   would write in (the assistant's settings folder, `~/.builder/`, and any project
   folder the user names), and what changes about the way you work.
4. Explain that the plan lists proposed install changes. The kit hub and hooks run local
   Python code. See [what the plan does with existing files](#what-the-plan-does-with-the-users-existing-setup).
5. Install nothing until the user says yes. "Tell me about it" is not a yes.
6. If the network fetch is unavailable or denied, say so plainly and stop. Do not
   reconstruct the kit from memory, and do not describe a version you have not read.

## 1. Establish the target

The installer sets up each chosen assistant for the current user. If the user names a
project, put its path in `Set up a project` so the plan can add the project files too.
The user-wide setup and the project setup appear in the same plan. If the user
declines the user-wide setup, apply nothing.

### Choose the assistant

Before planning, check that the user can open a local session in the assistant they
want to set up. When the location is unclear, run `<python> <kit>/install.py detect <host>`.
See [how to record a location](#turn-one-assistant-on-or-off) if detection needs help.
Set `Assistants` to the corresponding label below. Separate multiple labels with commas.
The last column shows what needs the user after you apply the plan.

| Assistant | Answer and detection key | Fresh-session check |
|---|---|---|
| Claude Code | `Claude Code` (`claude`) | Open a fresh local session in the project. Verify the instructions and a kit skill load. The user approves any file or shell permission prompt. |
| Codex | `Codex` (`codex`) | If hooks are enabled, the user opens a fresh interactive session, runs `/hooks` and trusts the listed kit hooks. Check for `AGENTS.override.md`. It can take precedence over the kit entry. Leave it as it is and explain the plan's warning. |
| Antigravity | `Antigravity (App and CLI)` (`antigravity`) | The app alone is enough. Open **Customizations**, then **Installed**, to verify the rule and a skill. Use `agy` only if the user also uses the terminal tool. |
| Grok Build terminal | `Grok Build` (`grok`) | Confirm the terminal tool with `grok version`. Start a fresh session in the project and use `grok inspect` to see which instructions it loads. |
| Grok Build desktop | `Grok Build Desktop` (`grok-desktop`) | The user reloads the desktop window or restarts the app, opens **Customize** and checks that the kit's rule is always applied and the shared skill appears once. Check the local plugin permission if it is missing. |

For Antigravity, leave kit rules, skills and agents out if the app offers to import
Claude Code or Codex customizations. For an existing import, the hub's **Assistants**
page can name duplicate kit files inside the imported plugin. Show the user which
copies to remove and leave their unrelated files in place. The app and command use
one kit configuration. [Antigravity rules](https://antigravity.google/docs/rules/)

For Grok Build desktop, allow local plugin imports if the app requires it. On a
managed Enterprise installation, an administrator controls that setting. If the kit is
also on for Claude Code or Codex, the user turns off **Third-Party Imports** under
**Settings**, **Agents**, to avoid loading the kit twice. The desktop app's
`grok-build` launcher and the `grok` terminal tool are separate. Installing the desktop
plugin needs only the app. [Grok Build local plugins](https://docs.grok.com/build/agents-window/plugins)

### Installation locations

The table covers the standard Claude Code, Codex, Antigravity and Grok Build terminal
installations. The plan shows the paths on the user's computer, including any settings
folder the user moved.

| Source | Claude Code destination | Codex destination | Antigravity destination | Grok Build terminal destination |
|---|---|---|---|---|
| Global entry | `global/CLAUDE.md` → `~/.claude/CLAUDE.md` | `global/AGENTS.md` → `$CODEX_HOME/AGENTS.md`, default `~/.codex/AGENTS.md` | `global/GEMINI.md` → `~/.gemini/GEMINI.md` | `global/GROK.md` → `$GROK_HOME/AGENTS.md`, default `~/.grok/AGENTS.md` |
| `PROTOCOL.md` | `builder-protocol.md` beside the global entry | `builder-protocol.md` beside the global entry | `builder-protocol.md` beside the global entry | `builder-protocol.md` beside the global entry |
| All 21 language packs, `languages/<code>.md` | `builder-languages/` beside the global entry | `builder-languages/` beside the global entry | `builder-languages/` beside the global entry | `builder-languages/` beside the global entry |
| Hub interface texts, `languages/interface/<code>.md` | `builder-interface/` beside the global entry | `builder-interface/` beside the global entry | `builder-interface/` beside the global entry | `builder-interface/` beside the global entry |
| Project template, `project-template/` | `builder-template/` beside the global entry | `builder-template/` beside the global entry | `builder-template/` beside the global entry | `builder-template/` beside the global entry |
| The installer itself, `install.py` | `builder-kit/install.py` beside the global entry | `builder-kit/install.py` beside the global entry | `builder-kit/install.py` beside the global entry | `builder-kit/install.py` beside the global entry |
| Sixteen default skill folders in `skills/` | `~/.claude/skills/` | `~/.agents/skills/` | `~/.gemini/config/skills/` | `~/.agents/skills/`, shared with Codex |
| Role files, `roles/<host>/` (on by default) | `~/.claude/agents/` | `$CODEX_HOME/agents/`, default `~/.codex/agents/` | `~/.gemini/config/agents/` | `$GROK_HOME/agents/`, default `~/.grok/agents/` |
| Hooks, `hooks/` (on by default) | merged into `~/.claude/settings.json` | merged into `$CODEX_HOME/hooks.json` | merged into `~/.gemini/config/hooks.json` | its own file, `$GROK_HOME/hooks/builder-kit.json` |
| Kit hub and hooks program (with the hooks or the kit hub) | `builder-kit/tracker-<version>/` beside the global entry | the same | the same | the same |
| Answers, plan, manifest, approved texts, integrity report, backups | `~/.builder/` | `~/.builder/` | `~/.builder/` | `~/.builder/` |
| Projects list (on by default) | `~/.builder/projects/` | `~/.builder/projects/` | `~/.builder/projects/` | `~/.builder/projects/` |
| Grok Build settings (only when needed) | none | none | none | `$GROK_HOME/config.toml`: `skills = false` under `[compat.claude]` beside Claude Code, and the projects list folder in the `[permission]` allow list |

For the Grok Build desktop app, the plan uses `~/.cursor/plugins/local/builder-kit/` by
default. It installs `.cursor-plugin/plugin.json`, the always-applied rule
`rules/builder-kit.mdc`, and the selected role files and `hooks/hooks.json`. Skills go in
`~/.agents/skills/`, shared with Codex and Grok Build terminal. With hooks or the hub on,
the tracker and its kit source files go in `~/.cursor/builder-kit/tracker-<version>/`.
The app registers every Markdown file under the plugin's `rules/` folder as a rule, so
`rules/` holds only `builder-kit.mdc`. The plugin's `builder/` folder holds
`builder-protocol.md`, `builder-template/`, `builder-languages/` and `builder-interface/`,
which the rule and the session-start skill read, so a desktop-only install is complete. A
line after the rule's front matter names that folder. An
update from 3.0.0 moves these files out of `rules/`; a file there that the kit did not
write stays, and a kit text the user changed moves with the change kept.

The sixteen default skill folders, each containing SKILL.md: checkpoint, create-theme,
log-lesson, next-task, premortem, research-method, review-task, role-helper,
role-orchestrator, role-reviewer, send-feedback, session-end, session-start, start-helper,
switch-language and tidy-records. The feedback skill helps the user write a post for the
kit's [GitHub Discussions](https://github.com/bakibektas/builder-kit/discussions), which
the user then posts. [Feedback](README.md#feedback)

A project you set up gets the template's `AGENTS.md`, five `docs/` records and an
`artifacts/` starter, plus `CLAUDE.md` when Claude Code is chosen.

## 2. Run the installer

Do these steps in order. Each command prints what it did; read it before the next step.

1. **Choose the Python.** Run the installer with any Python 3.8 or later: `python3`, or
   `py -3` in Windows PowerShell. On Windows and macOS, when the kit hub or the hooks are
   wanted, or when this computer has no Python, use the kit's own Python instead: download
   the release package for this computer and `SHA256SUMS.txt` from
   `https://github.com/bakibektas/builder-kit/releases/download/v<version>/`, where the
   version is the `Kit version` line of the fetched `global/CLAUDE.md`. The package is
   `builder-kit-<version>-windows-x64.zip` when `$env:PROCESSOR_ARCHITECTURE` is `AMD64`,
   and `builder-kit-<version>-macos-arm64.tar.gz` or `-macos-x64.tar.gz` when `uname -m`
   prints `arm64` or `x86_64`. Check its SHA-256 against its line in `SHA256SUMS.txt`
   (`Get-FileHash -Algorithm SHA256` in PowerShell, `shasum -a 256` on macOS); if they
   differ, stop and tell the user. If the package for this version is unavailable, use
   system Python and the fetched kit if possible. Otherwise see section 7. Unpack a
   verified package into the scratch folder and run its `install.py` with `python/python.exe`
   (Windows) or `python/bin/python3` (macOS). The installer then copies that Python to
   `~/.builder/python/` for the kit hub. No Python at all: see section 7.
2. **Write the answers file.** Run `<python> <kit>/install.py answers`. It writes
   `~/.builder/install-answers.md` with every question, its reason, the defaults, and the
   answers an earlier install already holds. Fill in what the user has told you in this
   conversation. Ask once, in one message in the user's language, for every answer that is
   still missing or that you would otherwise guess; give each question its reason from the
   file. Use the user's words; never infer a preference from the model you are, a plan
   name or an account default. Leave the defaults when the user says so.
3. **Make the plan.** Run `<python> <kit>/install.py plan`. It reads the answers and this
   computer and writes `~/.builder/install-plan.md` (for people) and `install-plan.json`
   (for the kit hub). It writes nothing else. If it refuses, it says why, usually an
   answer to fill in; fix that line of the answers file and run it again.
4. **Show the plan.** Read `install-plan.md` and tell the user, in plain words: how many
   files it creates and changes, and in which folders; every line under **Choices to
   make**, with its file, its reason, each choice and the recommended one; and every note.
   Offer to show any difference. Do not summarise a choice away.
5. **Change the plan only as the user says.** For each choice the user makes, run
   `<python> <kit>/install.py choose <id> <mine|kit|merge>`, or write it after `Choice:` in
   `install-plan.md`. When the user wants something else installed or left out, change
   that answer in the answers file and run `plan` again. If the user approves the recommended choices you showed, record each one.
6. **Apply.** Run `<python> <kit>/install.py apply`. It refuses while a choice is empty, or
   when a file changed since the plan was made; then run `plan` again and show what
   changed. Otherwise it backs up every file it touches, writes exactly what the plan
   lists, records the manifest and prints each file. With `Desktop shortcut: yes` it then
   makes the [Kit hub shortcut](#kit-hub) and prints where it went. A line that starts with
   `For the assistant:` is for you: do what it says, and pass on the sentence after
   `For the user:` in the user's language. Never ask the user to type a command.
7. **Verify.** Run `<python> <kit>/install.py verify` and pass on what it says. With
   `Desktop shortcut: yes`, check the shortcut as [Kit hub](#kit-hub) says before you report
   the install as done.
8. **Check a fresh session.** Use the host's checks in [Choose the assistant](#choose-the-assistant).
   In a known project, ask the assistant which files it actually read. Check the opening
   for the codename and, in orchestrator mode, `[O]`. If you can test with an empty folder
   the user authorizes, check that it can also create the five records. Report file
   verification and fresh-session behavior separately. Say which checks remain unverified.

**Exit codes.** Codes 0 and 1 mean success and refusal. Code 2 means a command-line error.
Code 3 means the verification found differences. Code 4 means apply failed. Read its
rollback report for any path it could not restore.

**Undo.** Use the matching `backups.txt` under `~/.builder/backups/` to restore files the
installer replaced or removed. Review `install-plan.md` before removing any files the
plan created, especially if you have edited them since. The folder `~/.builder/feedback/`
may hold screenshots that kit 3.0.0 saved for feedback emails; it can be deleted.

### What the plan does with the user's existing setup

Before it plans anything, the installer looks at what each assistant already has: its
instruction file, its skills, its role files and its hook settings. Each file falls into
one of these cases:

| What is there | What the plan does |
|---|---|
| Nothing | Creates the kit's file. |
| An unedited kit file recognized from an earlier release | Updates it as part of the plan. |
| A user file at a path a kit file would use | Recommends keeping it and shows the available choices. |
| The kit's file as the user changed it, while the kit's own text stayed the same | Leaves it alone; the notes name it. |
| The kit's file with paragraphs the user only added, while the kit's own text changed | Takes the kit's new text and keeps each of the user's paragraphs after the paragraph it followed, with no question. |
| The kit's file as the user changed it, while the kit's own text changed too | A choice: `merge` keeps the user's changes and takes the kit's, `kit` uses the kit's, `mine` keeps the user's. A role file or project template installed before the kit kept its earlier text gets that text from the installer's record of earlier releases; without it, only `mine` or `kit`. |
| A theme the user changed in the kit hub's folder | Kept the same way; a new version's folder gets the user's theme. |
| The user's own instruction file, without the kit | A choice: `merge` keeps it and adds one line that reads the kit's entry, `kit` replaces it, `mine` leaves it and installs no kit for that assistant. |
| Hook settings with the user's own hooks | Adds the kit's entries and keeps every other entry and setting, with no question. |
| A file an earlier version wrote that this version no longer uses | A choice: `mine` keeps it, `kit` removes it (a backup is kept). A file the user changed is never offered for removal; the notes name it. |

A choice the user settles with `mine` is remembered, so the next plan does not ask again
until either side changes. Whatever the user chooses becomes the approved version of that
file in the manifest.

### After the install: the checks and the user's changes

The manifest records approved versions of installed kit texts, such as the instruction
file, protocol, skills, roles, kit hooks and language packs. A copy of
each approved text is kept in `~/.builder/kit-texts/`, so it can be put back. Below,
`<installer>` is the installed copy, `builder-kit/install.py` beside the instruction file,
and `<python>` the Python of step 1. Two things keep the manifest current: the installer
and the kit hub's settings (each save there is approved). A kit text the assistant changed,
even at the user's request, stays reported until the user accepts it in the kit hub.

`<python> <installer> check` compares each kit text with its approved version and writes
`~/.builder/kit-integrity.json`, which the kit hub's notice reads. The session-start hook
can run it. The session-start skill asks the assistant to run it if the hook gave no
result and the installer is available. The hub checks when it renders or opens settings
with the installer available. A deleted skill, a hook removed from the settings and a file that cannot be
read count as changes too. `verify` also reports integrity differences. When the
check cannot run, it says so in one line and the session carries on.

For each change, the user chooses one of three repairs in the kit hub, or runs
`<python> <installer> repair <id> <choice>`: `accept` makes the text as it is the approved
version, `approved` puts back the last approved version, and `kit` puts back the kit's own
text. Nothing is repaired without that choice. A restore copies the text it replaces into
`~/.builder/backups/` first. The assistant may run a restore when the user asks for it.
`accept`, and the installer's `approve` command, work only in a terminal where a person
types yes; run by an assistant, they change nothing and say where the user accepts.

### Personal preferences

The answers file holds them, one line each, and the installer writes them into the
preferences block of each assistant's instruction file. Introduce the four roles before
asking the user to pick models:

| Role | What it does |
|---|---|
| Orchestrator | Leads the work, plans it, talks with you and checks the result. |
| Helper | Implements a bounded task with a clear deliverable. |
| Reviewer | Checks a deliverable against its requirements and evidence. |
| Decision audit | Checks batches of decisions and handles record compaction when delegated. In blind mode it gets the decision statements and evidence in fresh context. |

Choose a rolling family as `<family> latest`, a supported exact model ID, `auto` to
choose a suitable available model, or `host default`. Plan names help suggest models.
Ask for no billing details or credentials. `Decision review: auto` uses the default
count and selects a blind review, or self review in solo mode. You can set
`Decision review: every N, with a blind reviewer` or `every N, no blind reviewer`, and
`Lesson compaction: every N` independently. See [what the counts do](tracker/README.md#decision-ledger).

Language and Records language take one
of the language packs listed in `languages/README.md`; when the user's language has none,
say so and ask which listed language to use instead. The pack holds the record words and
phrases; the hub's buttons and labels are installed from `languages/interface/` into
`builder-interface/` beside the global entry, where the assistant is not sent. Tell the user in one line that both
languages can be changed later in the kit hub's settings, or by asking the assistant.

### Roles and hooks

**Role files** give a purpose-built helper or reviewer its role instructions. How much
context the host adds depends on the host. The installer sets a model in the file
where the host supports it and the answer provides a suitable selector.

| Host | What the role files can do | What they cannot do |
|---|---|---|
| Claude Code (2.1.271 or later) | Keep the global and project instruction files away from the helper (`omitClaudeMd`); limit its tools; set its model and leave out the helper tool, so a helper starts no helpers | Limit the reviewer's edits to two files: the reviewer hook does that |
| Codex | Give the helper its role's rules and model | Keep the global `AGENTS.md` away from a helper; limit tools or make a role read-only |
| Antigravity CLI | Keep rules, skills and hooks away from the helper (`inheritCustomizations: false`); give it the tools its role needs (without a tools line a helper gets only a few read-only tools); set a model tier | Set an exact model; run the kit's hooks inside the helper |
| Grok Build terminal | Give the helper its role's rules and, from a model id such as `grok-build-0.1`, its model | Grok Build does not document whether a helper of a kit type still loads the global `AGENTS.md`; that file's first rule sends a helper to its brief, so the helper is instructed to keep to its role |
| Grok Build desktop | Install helper and reviewer definitions in the local plugin | A fresh app session must confirm the role is available and the intended model actually ran |

**Hooks** are small checks the assistant runs by itself: depending on the host, they can load the right role's
rules, check a helper's brief, or warn about a missing task review. They use Python.
`Hooks mode: stop` enables blocking on the events that support it. The installer merges only the kit's
entries into the settings file and keeps every other entry. In Codex the user must trust
each hook once with `/hooks`. Antigravity CLI has no helper start or stop event, and keeps
the kit's entries under their own hook name, `builder-kit`, beside the user's named hooks.
For Antigravity's kit helper types, keep `inheritCustomizations: false`. Use the kit's
bounded brief and check what the current session can launch.

Grok Build terminal reads the kit's hooks from `~/.grok/hooks/builder-kit.json` by default.
Its documentation says it shows the assistant no text from a hook: it ignores what a
session start hook prints, and only a refusal before a tool stops anything. So on Grok
Build the hooks refuse a helper start that breaks the rules when `Hooks mode` is `stop`,
and do nothing visible with `warn`. The role switch, the model check and the integrity
check come from the instructions and the session-start skill instead, and
`trail.py check <project>` lists what the warnings would have said. Grok Build runs a
project's own hooks only after the user trusts the folder with `/hooks-trust`; the kit's
hooks are personal ones, which need no project trust. The desktop plugin has separate
`sessionStart`, `subagentStart` and `stop` hooks. In stop mode the last two can block.
The kit's Claude Code hooks step aside if either Grok Build surface runs them.

**Grok Build beside Claude Code.** Grok Build also reads Claude Code's instruction files,
skills, role files and hook settings. The kit keeps the two apart:

- **Skills.** Grok Build reads the kit's skills from `~/.agents/skills/`, the copy Codex
  uses too. Where Claude Code has the kit's skills, the installer adds `skills = false`
  under `[compat.claude]` in `~/.grok/config.toml`, the switch Grok Build documents, so it
  lists each skill once. Grok Build then also leaves out the user's own Claude Code
  skills; the plan says so, and a `skills` line the user already wrote there stays.
- **Hooks.** Grok Build sets `GROK_HOOK_EVENT` for every hook it runs. The kit's Claude
  Code hooks see it and do nothing, and the kit's Grok Build hooks run instead.
- **Instructions.** Grok Build documents its global rules in `~/.grok/` only. A project's
  `CLAUDE.md` from the kit is a short pointer to the project's `AGENTS.md`, which Grok
  Build reads anyway. If Grok Build still shows the assistant the Claude Code entry, the
  Grok Build entry says to follow its own file.
- **Role files.** Grok Build reads `~/.claude/agents/` too, so two files may be named
  `builder-helper`. Its documentation does not say which one wins; both carry the same
  rules, word for word.

What Grok Build does not document, and a first live session must check with
`grok inspect`: whether it reads `~/.claude/CLAUDE.md` and the hooks in
`~/.claude/settings.json`, which role file wins, and how it runs a hook command on Windows.

What a run without a window cannot show:

- **Antigravity CLI headless (`agy -p`).** It shows no question, so a helper start the kit
  warns about runs anyway and nobody sees the question. The kit repeats the warning to the
  assistant before its next step and asks it to tell the user, so it reaches the
  transcript and the assistant's reply. A read of the kit's skills outside the project is
  refused there unless the settings allow it; the interactive window asks the first time.
- **`codex exec`.** It prints only the assistant's final message, not the hooks' messages
  for the person. The start text and the warnings before a helper start reach the
  assistant and come back in its reply; the warnings when a helper or a turn ends do not.
  After such a run, `trail.py check <project>` lists what those warnings would have said.

Two Codex settings decide whether the kit's work can run there:

- On Windows, Codex refuses every shell command unless its `config.toml` has a
  `[windows]` table with `sandbox = "unelevated"`, or the user has set up its Windows
  sandbox.
- In its usual `workspace-write` mode, on every system, Codex keeps each project's `.git`
  folder read-only, so the assistant cannot commit. The user commits, or allows that one
  session the access it needs. Report a checkpoint as uncommitted if the host blocks Git.

`trail.py check <project>` prints the task rules a project breaks and exits with 0 when
none is broken, 3 when some are, and 1 when it cannot check.

### Kit hub

Set `Kit hub: on` to include the tracker. After apply, render a registered project from
the installed tracker. [Render a project](tracker/README.md#render-a-project)

The hub shows every project in the projects list. When the hub is built or opened, it
renders each listed project it has no view of yet, so a project set up before the hub
shows too. The kit's session-start hook and `trail.py init` add a registered project
that is missing from the list.

Ask whether the user wants a desktop shortcut that opens the hub so it can save, and write
the answer in `Desktop shortcut`. On `yes`, `apply` makes it and prints `Shortcut <path>`.
The shortcut runs `~/.builder/kit-hub-launch.py`, which every install and update points at
the hub it installed, so the shortcut keeps working after an update.
When macOS refuses the Desktop (it keeps the Desktop private to the apps the user allowed),
`apply` makes nothing yet and prints a `For the assistant:` line. Ask the user, in their
language, to click Allow if the computer asks whether this app may use the Desktop folder.
When they say they are ready, run the `install.py shortcut` command that line gives, once,
yourself. If the Desktop is still refused, or there is no desktop folder, the shortcut goes
where the system lists the user's apps, and a `Not on the desktop:` line says why and how to
open it. Before you report
the install as done, run `<python> <tracker>/trail.py --host <host key> shortcut --check`.
It prints `Shortcut <path>` and exits with 0 only when the shortcut exists. Tell the user
where the shortcut is; when it is not on the desktop, pass on the reason and what to do. When
no shortcut could be made, say so, and open the hub for the user with the `serve` command
the installer printed whenever they need it.
The hub opens in its own window with Microsoft Edge or Google Chrome when one is installed,
else as a tab in the default browser; any current browser works (Safari, Chrome, Edge,
Firefox). [The shortcut command](tracker/README.md#desktop-shortcut)

On a Mac, the Documents, Desktop and Downloads folders, iCloud Drive and network or
removable drives are private to the apps the user allowed, and the hub is its own app,
Kit hub, separate from the assistant. The first time the hub reads a project in such a
place, macOS asks whether Kit hub may use that folder. Before the user first opens the hub,
tell them in their language: when the Mac asks whether Kit hub may access a folder, click
Allow; if they clicked Don't Allow, they can turn on Kit hub later under System Settings,
Privacy & Security, Files and Folders. Until then the hub lists such a project with a note
and the view it saved last, if any, and shows the project in full by itself once allowed,
without being opened again. Each chat that starts or ends in a project also saves its view
for the hub, since the assistant can read its own project folder. A listed project whose
records are in an older form is listed with a note too: the next chat in it brings the
records up to date. [Projects and the current format](#4-projects-identity-and-the-current-format)

### Full audit and Design guide

Add `full-audit` to the `Optional skills` answer only when the user selects it. When the
user chooses the [Design guide](editions/design/README.md) for a specific project, review
its instructions with them and apply the agreed guidance in that project's own instruction
file, after showing the change.

### Job-search research

Add `job-search-research` to the `Optional skills` answer when the user selects it. Keep
candidate data in the user's private campaign workspace.

## 3. Updates

"Update the Builder protocol" uses the saved answers, including preferences saved in the
kit hub. Fetch the current kit and run `answers` only if no answers file exists. Ask for
any missing answers, then run `plan`, show the plan, choose, `apply`, `verify`, and report.
The installer recognises every earlier version from 1.4 on,
moves the old preferences into the current lines (for example `Trail HTML` becomes `Kit
hub` and `Address` becomes the preferred name), and uses the same
[file choices](#what-the-plan-does-with-the-users-existing-setup) as a first install.

**The Kit hub shortcut follows the update.** An answers file written before the
`Desktop shortcut` question has no line for it. Then the installer answers `yes` when the
manifest records a shortcut or it finds one the kit made, and `no` otherwise; do not ask.
`apply` points the launcher at the new hub and replaces a shortcut the kit made where it
is. The plan also puts a small hand-over in place of each earlier hub's program, so a
shortcut from kit 3.0.0 that the installer cannot reach, such as one on a Mac Desktop it
may not open, still opens the new hub. Handle the `For the assistant:` lines as in
[Kit hub](#kit-hub).

**A setup the user has translated is left alone.** When the instructions are in the user's
own words, the plan says so and makes every file a choice, with keeping theirs
recommended. Say: "Your setup has been adapted. It is in your own words, and an update
would replace your version with the English one." Offer the list of changes the plan gives,
and install the official version only if the user chooses it.

### Turn one assistant on or off

Open **Settings**, **Assistants** to turn kit support on or off for an assistant.
Grok Build has separate **Desktop** and **Terminal**
switches on one tab. The same operations are available on the command line:

```sh
python3 install.py detect codex             # is it installed, and where to get it if not
python3 install.py locate codex <folder or program>
python3 install.py enable codex
python3 install.py disable codex --yes      # add --remove-yours to remove your own texts too
```

**Turning on.** The first time, the kit checks that the assistant is installed on this
computer, without starting it. It looks for the assistant's program on the PATH, in the
folder its maker's installer uses, and for its settings folder. When it finds none of them,
it asks you to point to where the assistant is installed, its program or its settings
folder, and refuses a folder that is not that assistant's, saying why. It keeps the place
in the `Assistant locations` answer of `~/.builder/install-answers.md` and uses it from
then on. If the assistant is not installed at all, it shows the maker's page and the install
command for your system:

| Assistant | Maker's page | Program | Settings folder |
|---|---|---|---|
| Claude Code | [code.claude.com/docs/en/setup](https://code.claude.com/docs/en/setup) | `claude` | `~/.claude`, or `CLAUDE_CONFIG_DIR` |
| Codex | [developers.openai.com/codex/cli](https://developers.openai.com/codex/cli) | `codex` | `~/.codex`, or `CODEX_HOME` |
| Antigravity (App and CLI) | [antigravity.google/docs/getting-started](https://antigravity.google/docs/getting-started) | `agy`, optional | `~/.gemini` |
| Grok Build terminal | See `tracker/installers.json` | `grok` | `~/.grok`, or `GROK_HOME` |
| Grok Build desktop | See `tracker/installers.json` | Grok Build desktop app | `~/.cursor` by default |

The kit's [installer catalogue](tracker/installers.json) records the setup guidance for
each system. Turning an assistant on plans the files for that target and adds it to your
`Assistants` answer after apply. Where the plan would ask
you a question, turning on changes nothing until you choose: the hub shows each choice under
the switch with the recommended one selected, and `enable` asks in your terminal and refuses
without one.

**Turning off.** The hub asks whether you are sure first, and the command needs `--yes`.
Turning off removes every text the kit installed for that assistant: the global file (or,
when the file is your own, only the line the kit added to it), the protocol, the language
packs, the project template, the kit's skills, the role files, the kit's hook entries and
the settings lines the kit added (in an install from before the kit recorded them, the kit's
exact lines), and the kit's program folder. It keeps:

- your own hooks, settings and paragraphs; your own paragraphs stay in your instruction file, and those of the protocol wait in `~/.builder/yours/<assistant>-protocol.md` until you turn it on again;
- your own skills, unless you choose to remove them too;
- a skills folder still used by Codex or either Grok Build surface;
- the kit's program folder while the kit hub runs from it.

Every file it removes or changes is copied first into `~/.builder/backups/<date>-<assistant>/`.
The manifest records the assistant as off, so the integrity check no longer reports its
files as missing, and the assistant leaves your `Assistants` answer.

**Turning on again** puts your versions back from that backup before it installs, so the
texts you had changed come back changed, and the kit's newer texts merge with them as in an
update.

## 4. Projects: identity and the current format

The plan lists every project it finds under the `Project folders` answer, and says which
ones are in an earlier format. Each moves with its own plan, one project at a time:

1. Run `<python> <kit>/install.py migrate <project folder>`. It writes the plan of the move
   and nothing else.
2. Show the plan as in section 2, step 4. It says what changes in each record, shows each
   change as a difference, and lists what it could not convert, for the user to decide.
3. Run `apply`, then `verify <project folder>`.

When there is a projects list, the plan also adds the project to it.

The move keeps every word. Before it changes a record it copies the record word for word
into its archive file beside it, and where the project is under Git it commits the
records first. It adds the `## Project` block (the folder's identity) when it is missing,
the Records language line, and the `## Plans` list, with one block per plan the tasks name
and each plan's goal and definition marked `<to fill in>`. It numbers old open questions
in the `Q-n` form and moves the "Needs from you" asks into the decisions record as open
questions, quoting their words. It never invents content and never guesses tags. Tasks
that name no plan show under Needs a plan; `--default-plan "<name>"` files them under a
plan the user names.

## 5. Give existing projects an identity (every update)

The plan marks folders whose tasks are identical as probably copies of each other. Ask
the user which one is the original: "Two folders with identical notes are usually one
copied from the other, and getting this right is what stops an old chat editing the copy
by mistake." Migrate the original first, then each copy with
`--copy-of <original folder>`, which gives the copy the original's identity, so the first
session there asks whether it was moved or copied. If the user cannot identify the
original, leave those folders pending. The assistant can offer to migrate other older
projects when the user opens a session in them.

## 6. Claude Code chat history and the projects list

`Keep Claude Code chats for a year: yes` sets `cleanupPeriodDays` to 365 in Claude Code's
`settings.json` when there is no valid retention setting. An existing valid value stays.

`Projects list: yes` creates
`~/.builder/projects/projects.md`, names it in each instruction file, adds the projects
found, and adds one edit permission for that folder only. Every install and update adds
the registered projects it finds: under `Project folders`, the `Set up a project` folder
(also a project set up before the list existed), and the projects the kit hub has a view
of. `migrate`, `init` and the session-start hook add their project too. The plan reads no
assistant conversations. The permission is `Edit(~/.builder/projects/**)`
for Claude Code, the folder in `writable_roots` of Codex's `config.toml`, and an allow
rule with the folder's full path in the `[permission]` list of Grok Build's `config.toml`.
Antigravity uses its normal permission prompts. The rest of `~/.builder` stays outside the
kit's grant. It holds the manifest, the installer answers and the backups. Earlier installs kept the list in
`~/.builder/projects.md` and granted all of `~/.builder`: the plan moves the list, changes
the line in each instruction file, and narrows that permission to the projects folder. To
undo: set the answer to `no` and run the installer again, which sets the instruction
files' line back to `none`; then remove the permission line by hand and delete
`~/.builder/projects/`.

## 7. No Python at all

Explain that the installer needs Python 3.8 or later. First try the matching release
package on Windows or macOS. If the user agrees to install Python separately, use
[Python.org](https://www.python.org/downloads/) on Windows or macOS, or the Linux
distribution's package manager. Once Python is available, resume at section 2.

## 8. Offer the browser version, once, at the end

After a successful install, offer once: "Do you also use an assistant in a browser? I can
write you a short personalised version of these habits to paste into its custom
instructions." On yes, write a plain text file named `builder-browser-instructions.txt`
into the project the user chose, and tell them where it is. If they chose no project,
ask where to put it or give them the text in chat. Build it from their answers:
their name, role, tone and language, then the few habits that work with no files at all,
in the second person. `PREFERENCES.txt` in the kit is the longer reference to draw from.
Say that a plain browser assistant cannot read or write their project, and that pasting it
into the settings is theirs to do. Do not state a character limit you have not checked in
that vendor's current documentation. On no, skip this and do not raise it again.
