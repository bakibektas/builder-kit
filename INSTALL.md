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

The installing is done by a small program that comes with the kit, `install.py`, not by
the assistant's own judgement. Four things worth knowing before you say yes:

- **You see a plan first.** The program writes a plan that lists every file it would
  create, change or leave alone, with the reason and the exact difference. Nothing is
  written before you have seen it and said yes.
- **Your own text stays yours.** Skills, paragraphs, themes and settings of your own are
  never touched, and a kit text you changed stays as you left it. When the kit's own text
  changed too, the plan asks you: keep yours, use the kit's, or merge the two. Your
  assistant passes the question on and never answers it for you.
- **Everything is backed up and recorded.** Every file the program changes is copied to
  `~/.builder/backups/` first. A record of what you approved, `~/.builder/kit-manifest.json`,
  lets the program check the install later: at the start of each session, and each time
  the kit hub opens, it compares every kit text with the version you approved. When
  something else changed one, you are told which, and nothing is put back until you choose.
- **You can read and edit both files.** Your answers are in `~/.builder/install-answers.md`
  and the plan in `~/.builder/install-plan.md`. You or your assistant may change them by
  hand before the plan is applied.

### What it will ask you, and why

Each question is a line in the answers file, with its reason under it. Your assistant
fills in what you have already told it and asks only for what is missing.

| It asks | Because |
|---|---|
| Are you talking to me in Claude Code, Codex, Antigravity CLI or Grok Build on your computer? | The kit is files on your computer. A chat window in a browser or phone app cannot install it. |
| Which assistants should I set up? | They keep their instructions in different folders. |
| What should I call you, what do you do, and how should I talk to you? | So it speaks to you by name, at your level, in the tone you like. |
| Which language do you speak, and which language should your project notes use? | Replies and the kit hub use the first; new projects' notes use the second. |
| One assistant in charge with helpers, or work solo? Which models for each role? | So you choose whether the assistant can delegate, and to which models. You can leave the models to the host. |
| Keep the role files and the hooks on? Should the hooks only warn, or also stop the work? | On by default. Role files give a helper only its task and its rules. Hooks load each session's role at the start and run small checks, such as a warning when a task is closed without a review. Warn is the default. |
| Turn on the kit hub? | Off by default. One page on your computer that shows all your projects. |
| Claude Code deletes chats after 30 days: may I keep them for a year? | A project you come back to after a month still has its chats and their token counts. |
| May I keep a list of your projects? | So that from any project you can ask what else is going on. It needs one edit permission for one small folder. |
| Which folders hold your existing projects? | So the plan can list them and say which ones need moving to the current format. |
| Which project folder, if you want one set up now? | It never guesses a folder. |

If it asks you something that is not on this list, it is fair to ask why before you
answer.

When it finishes it tells you what the program wrote, what it backed up, and what it
checked. If it claims the installation "works" without having opened a new session to
check, that part is unverified: ask it to say so plainly.

---

## For the assistant doing the installation

You run the kit's installer and pass its questions to the user. You never write a kit
file yourself, never edit the user's instruction, skill or settings files during an
install, and never decide a choice the plan leaves to the user. If something here seems
to call for writing a file by hand, stop and say so.

## 0. Fetch the kit, then explain it before installing anything

The user's first message is usually a question, not an order: "learn about the Builder Kit
at `<address>` and tell me what it would do if we installed it." Treat it as a question.

**First check where you are, and ask.** The kit installs only from a coding assistant that
runs on the user's computer with access to its files: Claude Code, Codex, Antigravity CLI
or Grok Build. Check your own tools first. If this host gives you no way to read and write
files on the user's computer (a chat window in an app or a browser, a phone app), say so
in one line and do not walk through an install you cannot perform: "I can't open folders
on your computer from here, so the kit can't be installed in this window. Open Claude
Code, Codex, Antigravity CLI or Grok Build on your computer and ask me again there." You
may still explain what the kit does. Never offer files to copy and paste as a substitute
install. If you can write files, still ask the user in your first answer which of the four
they are using, with its reason: "The kit lives in files on your computer, so it needs one
of these." A chat window with a file tool of its own can look like a local host; the
user's answer settles it.

1. Fetch the kit yourself from the address the user gave, into a scratch folder. The user
   downloads nothing, unzips nothing, and never works inside the kit's folder. Try these
   in order and stop at the first that works:
   - `git clone --depth 1 https://github.com/bakibektas/builder-kit <scratch folder>`;
   - without Git, download the archive with the shell and unpack it:
     `https://github.com/bakibektas/builder-kit/archive/refs/heads/main.zip`
     (`curl -L -o` on macOS and Linux, `Invoke-WebRequest -OutFile` in PowerShell);
   - read the files one by one with the host's web tools from
     `https://raw.githubusercontent.com/bakibektas/builder-kit/main/<path>`.
   If the host's sandbox blocks the network, ask the user to approve that one command and
   say why: "I need to download the kit from GitHub; your assistant runs commands without
   internet unless you allow it." Only when every route is refused, tell the user what
   blocked it and which host setting allows it.
2. Read README.md, INSTALL.md and PROTOCOL.md before you describe them. Describe what you
   read, not what a kit like this usually contains.
3. Answer in plain words, leading with what was asked: what it would add, which folders it
   would write in (the assistant's own settings folder, and a project folder only when
   the user names one), what it changes about the way you work, and what it does not do.
4. Answer "is it safe?" specifically: the installer shows a plan before it writes, backs up
   every file it changes, and keeps the user's own text unless the user chooses otherwise.
   The kit hub and the hooks run local Python code; say so if the user asks about them.
5. Install nothing until the user says yes. "Tell me about it" is not a yes.
6. If the network fetch is unavailable or denied, say so plainly and stop. Do not
   reconstruct the kit from memory, and do not describe a version you have not read.

## 1. Establish the target

The kit is installed user-wide in every case, so it works in every project the user opens.
A project folder the user names is set up on top of it, never instead of it; the installer
has no project-only mode. When the user asks for one project only, say in one line that the
kit is made to be installed user-wide and that their other projects would otherwise get
nothing, put their folder in the `Set up a project` answer, and carry on with the steps
below. The plan then shows them both parts before anything is written; if they decline the
user-wide part there, apply nothing. Never invent a project path.

For Antigravity (App and CLI), the desktop app is enough: do not require `agy`, and do not install it, change its sign-in or add an API key. When the app asks what to import from Claude Code or Codex, leave out the kit's global instructions, skills and agents. The app's Customizations view lists the kit's rules and skills. Check `agy` only when the user uses the CLI. The same holds for Grok Build's
`grok`: check with `grok version`, and never set `XAI_API_KEY`, which is billed per use.
Grok Build has two installs. The terminal tool is the `grok` command, and its settings are in
`~/.grok`. The desktop app is separate. The kit installs it as a local plugin at
`~/.cursor/plugins/local/builder-kit/`, and the skills stay in `~/.agents/skills/` with Codex
and the terminal tool. `grok-build` inside the app is only a launcher, not the terminal tool.
When the kit is on for the desktop app and also for Claude Code or Codex, turn off
Third-Party Imports under Settings, then Agents, so the app does not load the kit a second time.
For Codex, the plan names any
`AGENTS.override.md` that takes precedence over the kit; say so, and change nothing about it.

The installer writes to these places, and nowhere else:

| Source | Claude Code destination | Codex destination | Antigravity destination | Grok Build destination |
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
| Projects list (optional) | `~/.builder/projects/` | `~/.builder/projects/` | `~/.builder/projects/` | `~/.builder/projects/` |
| Grok Build settings (only when needed) | none | none | none | `$GROK_HOME/config.toml`: `skills = false` under `[compat.claude]` beside Claude Code, and the projects list folder in the `[permission]` allow list |

The sixteen default skill folders, each containing SKILL.md: checkpoint, create-theme,
log-lesson, next-task, premortem, research-method, review-task, role-helper,
role-orchestrator, role-reviewer, send-feedback, session-end, session-start, start-helper,
switch-language and tidy-records. The send-feedback skill writes the user's feedback, bug
report, feature request or question as an email to feedback-address-removed@example.invalid and sends it only after
the user has seen it and said yes. A project you set up gets the template's `AGENTS.md`,
five `docs/` records and `artifacts/` starter, plus `CLAUDE.md` when Claude Code is chosen.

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
   differ, delete both downloads, use nothing, and tell the user. Unpack it into the
   scratch folder and run the package's own `install.py` with its `python/python.exe`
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
   that answer in the answers file and run `plan` again. A user who says "use the
   defaults" or "go with your recommendation" has chosen the recommended ones; say which.
6. **Apply.** Run `<python> <kit>/install.py apply`. It refuses while a choice is empty, or
   when a file changed since the plan was made; then run `plan` again and show what
   changed. Otherwise it backs up every file it touches, writes exactly what the plan
   lists, records the manifest and prints each file.
7. **Verify.** Run `<python> <kit>/install.py verify` and pass on what it says.
8. **Report.** Say where the files went, what was backed up, any choice the user made, and
   what is left to do. Then start a fresh session for each assistant if you can, ask it to
   name the files it loaded, and check that its first reply opens with `<Codename> [O]`
   and that its skills are listed (`/skills` in Claude Code and Codex). Where you could not,
   report **files verified; fresh-session loading unverified**.

Exit codes: 0 done; 1 refused, nothing written; 2 a command-line mistake; 3 verify found
differences; 4 apply failed and put every file back. To undo an install, restore the files
listed in the `backups.txt` of its folder under `~/.builder/backups/`.

### What the plan does with the user's existing setup

Before it plans anything, the installer looks at what each assistant already has: its
instruction file, its skills, its role files and its hook settings. Each file falls into
one of these cases:

| What is there | What the plan does |
|---|---|
| Nothing | Creates the kit's file. |
| The kit's file, as any earlier release wrote it | Updates it without a question. |
| The user's own file, such as a skill they added | Leaves it alone. |
| The kit's file as the user changed it, while the kit's own text stayed the same | Leaves it alone; the notes name it. |
| The kit's file with paragraphs the user only added, while the kit's own text changed | Takes the kit's new text and keeps each of the user's paragraphs after the paragraph it followed, with no question. |
| The kit's file as the user changed it, while the kit's own text changed too | A choice: `merge` keeps the user's changes and takes the kit's, `kit` uses the kit's, `mine` keeps the user's. A role file or project template installed before the kit kept its earlier text gets that text from the installer's record of earlier releases; without it, only `mine` or `kit`. |
| A theme the user changed in the kit hub's folder | Kept the same way; a new version's folder gets the user's theme. |
| The user's own instruction file, without the kit | A choice: `merge` keeps it and adds one line that reads the kit's entry, `kit` replaces it, `mine` leaves it and installs no kit for that assistant. |
| The kit's entry with paragraphs the user added | Takes the kit's new text and keeps each of the user's paragraphs after the kit paragraph it followed, with no question. |
| Hook settings with the user's own hooks | Adds the kit's entries and keeps every other entry and setting, with no question. |
| A file an earlier version wrote that this version no longer uses | A choice: `mine` keeps it, `kit` removes it (a backup is kept). A file the user changed is never offered for removal; the notes name it. |

A choice the user settles with `mine` is remembered, so the next plan does not ask again
until either side changes. Whatever the user chooses becomes the approved version of that
file in the manifest.

### After the install: the checks and the user's changes

The manifest records the approved version of every kit text: the instruction file, the
protocol, each skill, the role files, the kit's hooks and the language packs. A copy of
each approved text is kept in `~/.builder/kit-texts/`, so it can be put back. Below,
`<installer>` is the installed copy, `builder-kit/install.py` beside the instruction file,
and `<python>` the Python of step 1. Two things keep the manifest current: the installer
and the kit hub's settings (each save there is approved). A kit text the assistant changed,
even at the user's request, stays reported until the user accepts it in the kit hub.

`<python> <installer> check` compares each kit text with its approved version and writes
`~/.builder/kit-integrity.json`, which the kit hub's notice reads. It runs at the start of
every session, through the session-start hook where the kit's hooks are installed and as a
step of the session-start skill everywhere, and each time the kit hub is rendered or its
settings open. A deleted skill, a hook removed from the settings and a file that cannot be
read count as changes too. `verify` uses the same check, so the two always agree. When the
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
| Decision audit | Reviews a batch of decisions. In blind mode it gets the decision statements and underlying evidence in fresh context, without the original reasoning. |

For each role the answer is a model family as `<family> latest`, `auto` (the kit picks an
available model where the host allows it) or `host default`. With ample allowance, the
strongest model in every role works well; to save allowance, a strong orchestrator and
lighter helpers. Plan names are optional and used only to suggest models; ask for no
billing details, credentials or API keys. Decision review needs no question: `auto` saves
a blind reviewer, or none when the user works solo. The count is the number set in the kit hub (10 unless you change it).
`Lesson compaction` is `every N` for how many new lessons gather before they are compacted, with the same number.
Language and Records language take one
of the language packs listed in `languages/README.md`; when the user's language has none,
say so and ask which listed language to use instead. The pack holds the record words and
phrases; the hub's buttons and labels are installed from `languages/interface/` into
`builder-interface/` beside the global entry, where the assistant is not sent. Tell the user in one line that both
languages can be changed later in the kit hub's settings, or by asking the assistant.

### Roles and hooks

**Role files** make the host start a helper or reviewer with only its task and its role's
rules, so it does not carry the user's long instructions. The installer sets each file's
model from the Helper and Reviewer answers; with `auto` or `host default` it leaves the
model to the orchestrator or the host.

| Host | What the role files can do | What they cannot do |
|---|---|---|
| Claude Code (2.1.271 or later) | Keep the global and project instruction files away from the helper (`omitClaudeMd`); limit its tools; set its model and leave out the helper tool, so a helper starts no helpers | Limit the reviewer's edits to two files: the reviewer hook does that |
| Codex | Give the helper its role's rules and model | Keep the global `AGENTS.md` away from a helper; limit tools or make a role read-only |
| Antigravity CLI | Keep rules, skills and hooks away from the helper (`inheritCustomizations: false`); give it the tools its role needs (without a tools line a helper gets only a few read-only tools); set a model tier | Set an exact model; run the kit's hooks inside the helper |
| Grok Build | Give the helper its role's rules and, from a model id such as `grok-build-0.1`, its model | Grok Build does not document whether a helper of a kit type still loads the global `AGENTS.md`; that file's first rule sends a helper to its brief, so the helper keeps to its role either way |

**Hooks** are small checks the assistant runs by itself: at the start they load the right
role's rules, when a helper starts they check its brief names a task, and when a turn ends
they warn if a task was closed without a review. They need Python, which the installer
takes care of. `Hooks mode: stop` also refuses a helper start that breaks the rules and
keeps a turn going once while a rule is broken. The installer merges only the kit's
entries into the settings file and keeps every other entry. In Codex the user must trust
each hook once with `/hooks`. Antigravity CLI has no helper start or stop event, and keeps
the kit's entries under their own hook name, `builder-kit`, beside the user's named hooks.
On Antigravity CLI, a helper of any type other than the kit's two runs the session's
hooks, so the start text only says: follow the `Role:` line of the first message when
there is one, and otherwise load the orchestrator's rules.

Grok Build reads the kit's hooks from a file of their own, `~/.grok/hooks/builder-kit.json`.
Its documentation says it shows the assistant no text from a hook: it ignores what a
session start hook prints, and only a refusal before a tool stops anything. So on Grok
Build the hooks refuse a helper start that breaks the rules when `Hooks mode` is `stop`,
and do nothing visible with `warn`. The role switch, the model check and the integrity
check come from the instructions and the session-start skill instead, and
`trail.py check <project>` lists what the warnings would have said. Grok Build runs a
project's own hooks only after the user trusts the folder with `/hooks-trust`; the kit's
hooks are personal ones, which need no trust.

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
  session full access (`sandbox_mode = "danger-full-access"`).

`trail.py check <project>` prints the task rules a project breaks and exits with 0 when
none is broken, 3 when some are, and 1 when it cannot check.

### Kit hub

With `Kit hub: on`, the installer copies the kit hub's program beside each assistant's
entry and, on Windows and macOS, the kit's own Python to `~/.builder/python/`. Then render
a project as the [tracker guide](tracker/README.md#render-a-project) says, and offer once:
"May I put a shortcut to the kit hub on your desktop? One click opens every project." Make
it only on a yes, with the [shortcut command](tracker/README.md#desktop-shortcut). The
hub's settings page also shows the installer's plan, with Apply and Verify buttons.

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
hub`, `Address` becomes the preferred name), keeps the user's own preference lines and
paragraphs, updates the kit's own text where the user had not changed it, and asks only
where both the user and the kit changed the same file. Files an earlier version wrote that this one no longer uses, such as old hub
pages, are listed for removal only as a choice.

**A setup the user has translated is left alone.** When the instructions are in the user's
own words, the plan says so and makes every file a choice, with keeping theirs
recommended. Say: "Your setup has been adapted. It is in your own words, and an update
would replace your version with the English one." Offer the list of changes the plan gives,
and install the official version only if the user chooses it.

### Turn one assistant on or off

Each assistant can be turned on or off by itself: on installs everything the kit gives that
assistant, and off takes all of it out again. The kit hub has a switch for each assistant
at the top of its tab under Settings, Assistants, and these commands do the same:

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
| Grok Build | [docs.x.ai/build/overview](https://docs.x.ai/build/overview) | `grok` | `~/.grok`, or `GROK_HOME` |

The install commands for each system are in the kit's `tracker/installers.json`, as each
maker's page gave them on the date it names. Then the kit installs that assistant's global
file, protocol, language packs, project template, skills, and the role files and hooks your
answers ask for, through the same plan as an install, and adds the assistant to your
`Assistants` answer. Your earlier changes stay by the rules above. Where the plan would ask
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
- a skills folder that another assistant still on uses as well (Codex and Grok Build share one);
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
session there asks whether it was moved or copied. If the user does not know, treat the
folder whose records changed least recently as the original, and say so. Projects outside
the named folders are offered the move by the assistant at their first session.

## 6. Claude Code chat history and the projects list

`Keep Claude Code chats for a year: yes` sets `cleanupPeriodDays` to 365 in Claude Code's
`settings.json` and keeps every other setting. `Projects list: yes` creates
`~/.builder/projects/projects.md`, names it in each instruction file, adds the projects
found, and adds one edit permission for that folder only: `Edit(~/.builder/projects/**)`
for Claude Code, the folder in `writable_roots` of Codex's `config.toml`, and an allow
rule with the folder's full path in the `[permission]` list of Grok Build's `config.toml`.
Antigravity CLI uses its normal permission prompts. The rest of `~/.builder` stays outside every
permission, because it holds the manifest, the answers given in the kit hub and the
backups, which no assistant should change by itself. An earlier install kept the list in
`~/.builder/projects.md` and granted all of `~/.builder`: the plan moves the list, changes
the line in each instruction file, and narrows that permission to the projects folder. To
undo: set the answer to `no` and run the installer again, which sets the instruction
files' line back to `none`; then remove the permission line by hand and delete
`~/.builder/projects/`.

## 7. No Python at all

This is rare: Linux without `python3`, or a release package that cannot be downloaded.
Say so, with the reason: "The kit's installer is a small Python program, so it needs
Python 3 on this computer." Offer the official route and install nothing without the
user's yes: `winget search Python.Python` then `winget install --id <that id> -e` on
Windows, `xcode-select --install` on macOS, the distribution's package manager on Linux.
After an install, open a new terminal and start again at section 2.

Only as a last resort, when the user says no, install by hand: write the plan yourself in
`~/.builder/install-plan.md`, one line per file of the target table in section 1 with its
action and reason, show it to the user, and on a yes carry it out one file at a time,
showing each step. Back up every existing file first, and keep the user's own text exactly
as the installer would: show each conflict and wait for the user's choice.

## 8. Offer the browser version, once, at the end

After a successful install, offer once: "Do you also use an assistant in a browser? I can
write you a short personalised version of these habits to paste into its custom
instructions." On yes, write a plain text file named `builder-browser-instructions.txt`
into the project the user chose, and tell them where it is. Build it from their answers:
their name, role, tone and language, then the few habits that work with no files at all,
in the second person. `PREFERENCES.txt` in the kit is the longer reference to draw from.
Say that a plain browser assistant cannot read or write their project, and that pasting it
into the settings is theirs to do. Do not state a character limit you have not checked in
that vendor's current documentation. On no, skip this and do not raise it again.
