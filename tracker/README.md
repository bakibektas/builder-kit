# Kit hub

The kit hub is an optional, off-by-default addition to Builder Kit 3.0.0. It is one web page on your computer, `~/.builder/kit-hub.html`, that shows every Builder project you render with Codex, Claude Code, Antigravity CLI or Grok Build.

The home view fits on one laptop screen. A line of totals at the top says how many questions wait for you, how many tasks are open, how many of those are in progress or blocked, and how many decisions, lessons and tokens the time window brought. Under the totals, in the same panel, a chart shows the tokens used per day, split by assistant; rest the pointer on a day to see its figures, or choose **Show as table**. A window longer than 120 days shows one bar per week. A blocked task is one whose state in `docs/STATUS.md` starts with `blocked`, such as `(blocked: waiting for the supplier)`; it is still open, and it shows in amber.

Below the totals, the questions waiting for you come first, oldest first, each with its project, when it was asked and a link that opens it. A project kept under a language pack shows its questions with the pack's letter, such as `F-2`.

Then a table has one row per project: what it is working on now, its open questions, its open tasks with a thin bar of the tasks done, in progress, blocked and to do, its decisions, lessons and tokens in the time window, when it was last active and which assistants worked on it. Rest the pointer on a project's current focus to see its latest journal entry. Last active is the newest dated journal entry, decision, open question or assistant log of the project; the times of its files count only when it has none of these, because copying or syncing a folder gives every file a new time. Select a column heading to sort by it; a count sorts from high to low first. Choose Active or All to list only the projects active in the last six months or every project. The table shows eight projects; **Show all projects** lists the rest.

The time window is the number of days the figures count back, today included. The control above the figures offers 7, 30 and 90 days, a box for any number of days up to 3650, and All time. A choice changes every figure, column heading and the chart on that view at once. The hub opens with the default you set under Settings, Dashboard, which offers the same choices.

Dates read as "today", "yesterday" or "3 days ago" for the last seven days, and as "19 Nov" before that. A date without a time of day counts in calendar days, so an entry of 24 November reads "3 days ago" all day on 27 November.

Select a project's row to open its view. Its header gives the project's name, its folder and when it was last rendered, with what the project is about under the name and a **Project settings** button at the top right. Below it, a line of figures shows the project's decisions, lessons and tokens in the time window, with a time window control of its own, so you can look at another period there without changing the hub's default. The same line shows the sessions, the assistants that worked on the project, what a session reads at its start and the estimated cost, all counted over all time. Rest the pointer on the assistants, or on the start figure, to see the details. A figure without a value is left out.

The project's tabs are Plans, Questions, Decisions, Lessons, Research, Journal, Ledger and Files, and Plans opens first. Every task belongs to a plan. A plan is a block in the `## Plans` list of the status record, with its goal, what done looks like, its area tags, its state, its owner and its dates, and a task names its plan with `[plan: <name>]`. A record without that list, whose tasks only name a plan with `[plan: <name>]` or the older `[epic: <name>]`, still shows each plan they name. The status record's next action stays on top of the Plans tab as one line. Each plan is a row with its goal under its name and its progress, such as 2 of 5 done, and its tasks in progress, in review or blocked. Select it to see its facts, the [work](#work-ledger) on it so far and its tasks in one table. The chips above the table show all open tasks, which is where the table starts, or only those in progress, blocked, to do or done; when a task of the plan is in review or has a review line, a Needs review chip and a Review column join them. A task is in review when its status is `review` or its Review line reads `requested`: the work is finished and waits for its review. Type in the filter box to find a task by any word, select a column heading to sort by it, and select a task to see why it matters, what it waits for when it is blocked, what it is accepted on, its review, the findings of each review the journal holds for it, with a link to that journal entry, who worked on it and when, its owner and its dates, and its figures and work log from the [work ledger](#work-ledger). Tasks that name no plan wait in the last row, **Needs a plan**, drawn as a warning, until the assistant files each one under a plan. On a phone each task folds into two lines. Decisions, Lessons, Research and Journal are compact tables with a filter; select a row to see the rest of the entry, such as a decision's reasons and options. The Journal tab also lists each session, with the work of the orchestrator and its helpers. An answer given in the hub reads as "Q-7 answered: Free above 50 euros". A [search box](#search) at the top of the page finds entries in every project, and the gear beside it opens the [settings](#settings).

The core install leaves the hub to your explicit choice. When it is on, you run a manual render to add a project's records and deliverables to the hub. Codex, Claude Code, Antigravity CLI and Grok Build support manual rendering. Claude Code can also collect usage and refresh the hub through separately enabled hooks.

## Python

The tracker is a Python program that uses only Python's standard library. On Windows and macOS it runs with a private Python that comes in the kit's release package, so you install nothing. On Linux, and as a fallback when the package cannot be downloaded, it runs with the system's Python 3.

| System | Python the tracker uses | How you get it |
| --- | --- | --- |
| Windows (x64) | `~/.builder/python/python.exe`, that is `.builder\python\python.exe` in your user profile | From the `windows-x64` [release package](#release-packages) |
| macOS, Apple chip | `~/.builder/python/bin/python3` | From the `macos-arm64` [release package](#release-packages) |
| macOS, Intel | `~/.builder/python/bin/python3` | From the `macos-x64` [release package](#release-packages) |
| Linux | `python3` | Your distribution's software manager, or ask your administrator for its `python3` package. Check with `python3 --version`. |
| Fallback on Windows or macOS | the system's Python 3 | The Python.org installer. Check with `py -3 --version` in PowerShell or `python3 --version` on macOS. [Python downloads](https://www.python.org/downloads/) |

The system's Python route has been tested on macOS with Python 3.9.6.

### Release packages

Each kit release on GitHub has one package per system and a list of their fingerprints:

| File | What it holds |
| --- | --- |
| `builder-kit-<version>-windows-x64.zip` | The kit, and in `python/` the official Windows embeddable Python from Python.org |
| `builder-kit-<version>-macos-arm64.tar.gz` | The kit, and in `python/` a Python for Macs with an Apple chip, from the python-build-standalone project |
| `builder-kit-<version>-macos-x64.tar.gz` | The same for Macs with an Intel processor |
| `SHA256SUMS.txt` | The SHA-256 of each package, one line each |

A SHA-256 is a fingerprint of a file: any change to the file changes it. Each package's `python/SOURCE.txt` names its Python version, the address it came from and that file's own fingerprint. The build that makes the packages refuses any Python whose fingerprint differs from the one it pins.

Your assistant downloads the package for your computer from the release that matches your installed kit version, checks its fingerprint against `SHA256SUMS.txt`, and unpacks only its `python/` folder to `~/.builder/python/`. If the fingerprints differ it stops and tells you. These are the same steps as commands, run from the folder that holds the two downloads. Set the version to the `Kit version` of your installation.

**macOS**

```sh
builder_version=3.0.0
builder_package="builder-kit-$builder_version-macos-$( [ "$(uname -m)" = arm64 ] && echo arm64 || echo x64 ).tar.gz"
builder_release="https://github.com/bakibektas/builder-kit/releases/download/v$builder_version"
curl -fL -o "$builder_package" "$builder_release/$builder_package"
curl -fL -o SHA256SUMS.txt "$builder_release/SHA256SUMS.txt"

expected=$(awk -v f="$builder_package" '$2 == f {print $1}' SHA256SUMS.txt)
actual=$(shasum -a 256 "$builder_package" | awk '{print $1}')
if [ -z "$expected" ] || [ "$expected" != "$actual" ]; then
  echo "Fingerprint mismatch: $builder_package was not unpacked."
elif [ -e "$HOME/.builder/python" ]; then
  echo "Already exists: $HOME/.builder/python"
else
  mkdir -p "$HOME/.builder" && tar -xzf "$builder_package" "builder-kit-$builder_version/python" &&
    mv "builder-kit-$builder_version/python" "$HOME/.builder/python" && "$HOME/.builder/python/bin/python3" --version
fi
```

**Windows PowerShell**

```powershell
$BuilderVersion = '3.0.0'
$BuilderPackage = "builder-kit-$BuilderVersion-windows-x64.zip"
$BuilderRelease = "https://github.com/bakibektas/builder-kit/releases/download/v$BuilderVersion"
Invoke-WebRequest -Uri "$BuilderRelease/$BuilderPackage" -OutFile $BuilderPackage
Invoke-WebRequest -Uri "$BuilderRelease/SHA256SUMS.txt" -OutFile 'SHA256SUMS.txt'

$Expected = (Get-Content 'SHA256SUMS.txt' | Where-Object { $_ -like "*  $BuilderPackage" }) -replace '\s.*$', ''
$Actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $BuilderPackage).Hash.ToLower()
$BuilderPrivate = Join-Path $env:USERPROFILE '.builder\python'
if (-not $Expected -or $Expected -ne $Actual) {
    Write-Host "Fingerprint mismatch: $BuilderPackage was not unpacked."
} elseif (Test-Path -LiteralPath $BuilderPrivate) {
    Write-Host "Already exists: $BuilderPrivate"
} else {
    Expand-Archive -LiteralPath $BuilderPackage -DestinationPath 'builder-kit-package'
    New-Item -ItemType Directory -Path (Split-Path $BuilderPrivate) -Force | Out-Null
    Move-Item -LiteralPath "builder-kit-package\builder-kit-$BuilderVersion\python" -Destination $BuilderPrivate
    & (Join-Path $BuilderPrivate 'python.exe') --version
}
```

If `~/.builder/python` already exists, these commands say so and change nothing. On a kit update, compare the first line of the new package's `python/SOURCE.txt` with `~/.builder/python/SOURCE.txt`; when they differ, rename the old folder to a backup name, repeat the move, and delete the backup once `trail.py version` runs.

The private Windows Python ignores the `PYTHONPATH` and `PYTHONHOME` settings, so another Python on the computer cannot change it. Its programs are signed by the Python Software Foundation, which Windows Smart App Control accepts. On a Mac with an Apple chip its programs carry the basic signature macOS requires there. Files that your assistant downloads with `curl` are not marked as downloaded, so Gatekeeper does not ask about them; a package you download yourself in a browser is marked, and macOS may then refuse its Python.

## Copy the tracker

Download and extract the Builder Kit 3.0.0 release or open its checkout. Run the commands below from the kit folder containing `tracker/`. Select `codex`, `claude`, `antigravity` or `grok` for the assistant you will render with. Each assistant uses its own copy of the tracker, and every copy writes to the same hub. Keep `trail.py`, `hub_service.py`, `hub_kit.py`, `hub_theme.py`, `templates/` and `themes/` together. The commands also copy the kit's `global/`, `skills/`, `roles/` and `hooks/` folders and its `PROTOCOL.md` into the tracker folder, so the settings can tell which of your instructions still match the kit's own text, and its `languages/` folder, so the hub can read records and show its interface in every [language](#languages). The versioned destination keeps earlier tracker code available for rollback. The first lines choose the private Python when `~/.builder/python` holds it, and the system's Python otherwise.

**macOS and Linux**

```sh
builder_python="$HOME/.builder/python/bin/python3"
[ -x "$builder_python" ] || builder_python=python3
builder_host=codex
builder_dir=".$builder_host"
[ "$builder_host" = antigravity ] && builder_dir=".gemini"
builder_tracker="$HOME/$builder_dir/builder-kit/tracker-3.0.0"

if [ -e "$builder_tracker" ] || [ -L "$builder_tracker" ]; then
  printf 'Already exists: %s\n' "$builder_tracker"
else
  mkdir -p "${builder_tracker%/*}" && cp -R ./tracker "$builder_tracker" && cp -R ./global "$builder_tracker/global" &&
    cp -R ./languages "$builder_tracker/languages" && cp -R ./skills ./roles ./hooks ./PROTOCOL.md "$builder_tracker/"
fi
"$builder_python" "$builder_tracker/trail.py" version
```

**Windows PowerShell**

```powershell
$BuilderPython = Join-Path $env:USERPROFILE '.builder\python\python.exe'
if (-not (Test-Path -LiteralPath $BuilderPython)) { $BuilderPython = py -3 -c 'import sys; print(sys.executable)' }
$BuilderHost = 'codex'
$BuilderDir = if ($BuilderHost -eq 'antigravity') { '.gemini' } else { ".$BuilderHost" }
$BuilderBase = Join-Path $env:USERPROFILE "$BuilderDir\builder-kit"
$BuilderTracker = Join-Path $BuilderBase 'tracker-3.0.0'

if (Test-Path -LiteralPath $BuilderTracker) {
    Write-Host "Already exists: $BuilderTracker"
} else {
    New-Item -ItemType Directory -Path $BuilderBase -Force -ErrorAction Stop | Out-Null
    Copy-Item -LiteralPath '.\tracker' -Destination $BuilderTracker -Recurse -ErrorAction Stop
    Copy-Item -LiteralPath '.\global' -Destination (Join-Path $BuilderTracker 'global') -Recurse -ErrorAction Stop
    Copy-Item -LiteralPath '.\languages' -Destination (Join-Path $BuilderTracker 'languages') -Recurse -ErrorAction Stop
    foreach ($BuilderPart in 'skills', 'roles', 'hooks', 'PROTOCOL.md') {
        Copy-Item -LiteralPath ".\$BuilderPart" -Destination (Join-Path $BuilderTracker $BuilderPart) -Recurse -ErrorAction Stop
    }
}
& $BuilderPython (Join-Path $BuilderTracker 'trail.py') version
```

Expect `3.0.0`. If the destination already exists and you need to replace its contents, move it to a backup name first and repeat the copy. If you already run another tracker in Claude Code, review the upgrade notes before your first render with `claude`.

These examples use the default host directories. With a custom `CODEX_HOME`, `CLAUDE_CONFIG_DIR` or `GROK_HOME`, put `builder-kit/tracker-3.0.0` under that directory and adjust the example paths. Antigravity CLI keeps its files in `.gemini`, so its tracker goes in `~/.gemini/builder-kit/tracker-3.0.0`.

## Render a project

Use the root of an existing Builder project with a registered `docs/STATUS.md`. Register an older project before rendering it. If the recorded project root refers to another folder, resolve that identity in Builder before using the dashboard. [Project identity and migration](../INSTALL.md#5-give-existing-projects-an-identity-every-update)

In the same terminal as the install, substitute your project path for the example.

```sh
"$builder_python" "$builder_tracker/trail.py" --host "$builder_host" render "/path/to/My Builder Project"
```

```powershell
$BuilderProject = 'C:\Projects\My Builder Project'
& $BuilderPython (Join-Path $BuilderTracker 'trail.py') --host $BuilderHost render $BuilderProject
```

Open `~/.builder/kit-hub.html` in your browser. On Windows, `~` means your user profile, so the page is in `C:\Users\<your name>\.builder\`. Rerun `render` after changing the records or deliverables.

Each render saves the project's view in `~/.builder/kit-hub/`, one file per project folder, and then rebuilds the hub from all of those files. Any of the four assistants can render a project. The hub shows each project folder once, from its most recent render. A copied folder that still carries the original's Project id appears as a project of its own until you resolve its identity. The `~/.builder` folder sits beside `.claude`, `.codex`, `.gemini` and `.grok` and also holds the optional projects list, `projects/projects.md`.

The tracker also stores deliverable previews under `artifacts/.dashboard/` and writes `artifacts/task-history.md` when it has task history to report. It reads project records, deliverables, any existing `artifacts/usage-log.jsonl` for charts, and the assistants' own logs for [token counts](#token-counts). Manual rendering leaves the records and usage log as they are.

The hub shows HTML artifacts as source text, so open trusted standalone pages such as Job Search reports directly in your browser.

### Task rules warnings

The kit's instructions say that no task is done before its review passed, and that every helper works on a task named in its brief. The tracker checks what it can see in the records and logs, and warns about two things:

- **A task marked done without a passed review.** Its row in the Plans tab is marked, its plan's row and the home page count it, and a note at the top of the Plans tab names the count. The check applies only to a status record that uses review lines, where at least one task carries an `Accept:` or `Review:` line. An older record from before the review rule is not flagged.
- **A helper that worked without a task.** The tracker reads the `Task:` and `Role:` lines at the start of each Claude Code helper's brief, from the helper's own log beside the session. A helper whose brief has no `Task:` line is counted in the same note. Helpers recorded by an older tracker are not counted. Codex hides a helper's brief in its log, Antigravity CLI keeps no helper hook, and Grok Build's hooks pass no text on, so this check covers Claude Code helpers only.

The `render` command prints each warning after the paths, as a line that starts with `Warning:`. With the optional Claude Code hooks below, the Stop hook shows a warning at the end of a turn, once, when it first appears.

`trail.py check <project>` checks the same rules without rendering, and one more: a task in progress, or in review, with no `Accept:` line. It prints one line per problem, starting with `Problem:`, or `No task rule problems.`. Add `--json` for the problems as JSON. It exits with 0 when no rule is broken, 3 when some are, and 1 when it cannot check, for example because the folder is not a registered project.

`trail.py hook <host> <event>` is the kit's role and task hook for Claude Code (`claude`), Codex (`codex`), Antigravity CLI (`antigravity`), Grok Build (`grok`) and the Grok Build desktop app (`grok-desktop`). The desktop app's plugin hooks use `sessionStart`, `subagentStart` and `stop`, and answer in the app's own shape. It reads the event's JSON on standard input and answers in the host's own format: at session start it adds the `role-orchestrator` skill's text, at a helper's start it checks the brief and adds the helper's rules where no kit role file carries them, and at the end of a turn it warns about the problems above, once. `--block` refuses a helper start that breaks the rules and keeps a turn going once while a rule is broken. It never stops the host on its own error: it prints one line to standard error and lets the host carry on. Grok Build reads only a refusal before a tool, so there `--block` refuses a bad helper start and the rest is left to the instructions. A Claude Code hook that Grok Build runs, which it marks with `GROK_HOOK_EVENT`, does nothing, because the kit's Grok Build hooks cover that session. The install guide sets these hooks up. [Roles and hooks](../INSTALL.md#roles-and-hooks)

The tracker runs locally. Generated files can contain text from project records and deliverables, full local paths, task and session details, and historical usage data embedded in the HTML. Review the pages and their sources before sharing them.

In a project's Questions tab, each open question shows its options. When the hub was opened from its [shortcut](#desktop-shortcut) or with `trail.py serve`, write a comment first if you like, then choose an option: the hub saves your answer at once. It adds a `DECIDED` entry, in the project's records language, to the project's decisions record, and lists the same answer in `~/.builder/hub-answers.md` with the date, the project, the question, your choice, your comment and a fingerprint of the decisions record right after the write. The question then shows as answered. Your assistant treats such an entry as your answer only when it finds it in `hub-answers.md`, which sits outside every project, so no project file can make up an answer for you. An answered question keeps its card, with **Undo answer**. When the decisions record is exactly as the hub left it, undo takes the hub's entry out again; when it changed since, the hub adds a `WITHDRAWN` entry that names the answer, so the record keeps its history. Either way `hub-answers.md` gets a line for the same question that ends with `Undone: yes`, and the question is open again. A question without options has a **Save answer** button for your written answer. Opened as a file, the hub cannot save, so each card offers **Copy answer for chat** instead.

Work that needs the assistant becomes a task. The Decisions tab has a **Compact decisions** button and the Lessons tab a **Compact lessons** button. Each adds its own task to the Maintenance plan in the project's status record, `[P2] [plan: Maintenance] Compact the decisions record (asked from the kit hub)` or the same for the lessons record, which the assistant picks up like any other task. When the record has a plans list without Maintenance, the hub adds Maintenance to it. While that task is open, the button is off and says that the compaction is in the Maintenance plan, and **Show the task** beside it opens the Plans tab with that task open and highlighted.

### Search

The search box stays at the top of the page; press `/` to jump to it. On the home view it searches every project; in a project's view it searches only that project. It finds decisions, lessons, tasks, open questions, research and journal entries by any word in them, by ID such as `D14` or `Q-23`, and by area tag. Every word you type must appear. Results show the kind of entry, the project, the date, the ID and a short extract with your words marked, newest first. An ID you type exactly comes first. Select a result to open the entry in its project and tab; a task opens in its plan, highlighted.

Search works offline. Each render stores a short text index of the project's records, and the page searches it in your browser. The index keeps the first 200 characters of an entry's title and the next 300 of its text, so a word further down a long entry is not found.

### Decisions and lessons by area

The Decisions and Lessons tabs each have a **By area** view. It lists the decisions or lessons in force, one row per area tag in this order: product, design, code, data, content, research, process, cost, legal, release, then other tags and untagged. Each row shows the area, how many entries it holds and its latest entry; select the row to see every entry. An entry appears once, under its first area tag, with any other tags beside it. Each entry shows its ID, date, text, and its reason (Why) or Mitigation.

An entry is in force when it is in `docs/DECISIONS.md` or `docs/LESSONS.md` itself, not only in an archive. A decision that a later entry names in `REVISES`, or that a compacted line names among its IDs, is left out. So are batch review, consistency check and tidy lines, and lessons marked superseded or retired.

### Languages

The kit has a language pack for each of 21 languages, English included. A pack holds the words of the records and the phrases the assistant says. The hub reads its buttons and labels from `languages/interface/` beside the tracker and from `builder-interface/` beside each assistant's instructions, and the assistant's packs are the record words in `builder-languages/`.

The hub uses two languages, and they can differ:

- **Language** is the language of the hub's buttons, labels and headings, and of your assistant's replies. A word that a pack does not have yet shows in English.
- **Records language** is the language a project keeps its records in: its folder and file names, headings, labels and entries. Each project has its own, so the hub can show projects in several languages at once. A new project starts in the records language you set for new projects.

A project's entries show as they are written, in the project's own language. Field names, tags and tab names show in your Language. IDs such as `D14` stay as they are in the files, so you and the assistant name the same entry.

To move one project's records to another language, open **Project settings** at the top right of the project's view and choose its records language. The hub saves this request as one line under `## Project languages` in `~/.builder/hub-settings.md`, and Project settings says the switch is requested until the records are moved. The hub never changes the project's records itself. At the start of the next session in that project, the assistant commits the records first, so the switch can be undone, then renames the folders and files to the new pack's names, translates the records and tells you in one line. Archive files keep their text word for word and only get the new names. Without the [settings service](#open-the-hub-with-the-settings-service), the hub shows the request as text to paste into your assistant's chat. You can also ask your assistant for the switch in chat.

While a switch is half done, the hub reads the project under its old names and its new ones, so the project never disappears from the hub.

With a language pack, a project kept under the pack's names shows its tags, IDs and labels in the pack's words, and a search finds them by the pack's words or the English ones.

The hub reads records in every pack's script. It accepts the full-width marks Chinese and Japanese writers use, such as `：` and `｜`, and it finds a file or folder name whichever way the computer stored its letters, without renaming anything. With the Arabic, Urdu or Persian pack the page runs right to left, while numbers stay right-aligned and charts keep time running to the right; a search also matches letters written in more than one way, such as the forms of alef or a Persian and an Arabic yeh.

### Decision ledger

Open **Decisions → Ledger** to see the configured review mode, next decision ID, completed batch ranges, archive count, duplicate IDs, and progress toward the oldest batch. The numbered originals in `docs/DECISIONS.md` and `docs/decisions-archive.md` supply the batch count. Completed review ranges provide coverage and preserve evidence of issued IDs. An authorized `Batch review from` cutoff sets the start of batch scheduling.

The tracker reads the active `Decision review` bullet in the `PERSONALIZE` block for the selected host. A review runs after the number set in the kit hub (10 unless you change it) new decisions. The value also says who reviews: `every 10, with a blind reviewer` or `every 10, no blind reviewer` are the stored defaults, and the number in the value is the count. Lessons compact after the number set in the kit hub (10 unless you change it) new lessons. An absent or unrecognized value, including an older `off`, `per decision` or translated value, is shown as `every 10, with a blind reviewer`. An older project `Batch review at` line is ignored.

A project's own entry takes precedence over the user-wide one. The renderer checks the selected host's user configuration and the registered project's root. It supports Codex's same-directory `AGENTS.override.md`, Claude Code's import of the shared `AGENTS.md`, the `GEMINI.md` and `AGENTS.md` files Antigravity CLI reads by itself, and the `AGENTS.md` and `CLAUDE.md` files Grok Build reads in a project. It reads a separate `builder-kit-entry.md` when the active file loads it using the Builder setup instructions. Conflicting entries at the same scope fall back to `every 10, with a blind reviewer`. [Codex instruction files](https://learn.chatgpt.com/docs/agent-configuration/agents-md)

Manual renders display whether a batch is due. A Claude Code Stop hook can add a reminder for the oldest complete, conflict-free range when it is due. Reviewers and completion are handled in the Builder conversation and recorded in the decision files. The review procedure works without the kit hub. [Decision review protocol](../PROTOCOL.md#decisions-and-review)

To exercise the same installation and render path with example records in a temporary folder, run `"$builder_python" -m unittest discover -s tests` from the kit checkout. In Windows PowerShell use `& $BuilderPython -m unittest discover -s tests`. The release packages leave the tests out, so this needs the checkout.

## Token counts

Every render counts the tokens Claude Code, Codex, Antigravity (App and CLI) and Grok Build used on the project. It reads them from each assistant's own logs on this computer, so no hooks are needed. A conversation belongs to the project when it worked in the project's folder, or in a folder inside it that no other project holds. The hub shows the total on each project, a split by assistant in the home view's chart, and each assistant's sessions and tokens in each project's line of figures.

| Assistant | Logs it reads | Folder of each conversation |
| --- | --- | --- |
| Claude Code | `~/.claude/projects/` (or `CLAUDE_CONFIG_DIR`), including helper transcripts | The working folder recorded in the transcript |
| Codex | `~/.codex/sessions/` (or `CODEX_HOME`); each session counts once, from its last running total | The working folder in the session's first line |
| Antigravity (App and CLI) | `~/.gemini/antigravity-cli/brain/`, one folder per conversation. App conversations under `~/.gemini/antigravity/` are not counted yet. | The workspace in Antigravity's conversation index, `conversation_summaries.db`, opened read-only |
| Grok Build | `~/.grok/sessions/` (or `GROK_HOME`), one folder per working folder holding one folder per session; its `usage.json` per turn, `chat_history.jsonl` for tools and checkpoints, and a helper's `meta.json` in its parent's `subagents/` folder | The working folder in the session's `summary.json`, else the folder name. xAI documents only the `sessions` folder; the files inside follow a local Grok Build session, and a session that does not match them is skipped |

The Antigravity app and the `agy` command read the same files under `~/.gemini`. The chart uses the `agy` logs. Google documents the app transcript at `~/.gemini/antigravity/brain/<conversation>/` and does not document a usage format inside it, so those conversations are not counted yet.

The tracker keeps what it counted in `log-tokens.json` in its `state` folder, with each log's size and time. A render reads only new or grown logs, and counts stay after an assistant deletes its logs. Claude Code deletes chats after 30 days unless its `cleanupPeriodDays` setting keeps them longer. For Claude Code the hub shows the larger of its logs and the usage the hooks recorded, because both count the same sessions. A hook render stops reading new logs after a few seconds and the next render reads the rest.

Codex stores its older sessions compressed. Python 3.14 or later reads them, and the private Python of the release packages is 3.14 or later. With the system's Python on Linux or as the fallback, an older Python cannot read them, and the project view says how many it could not read. The tracker keeps only token counts, tool names and counts, model names, times, session names, log paths, working folders, and the few lines named below that tie work to a task (a helper's `Task:` and `Role:` lines, a checkpoint's Task line, a reply's codename), never other conversation text.

### Work ledger

The work ledger counts, for every task, the agents that worked on it and their roles, its sessions, its tokens (input, output, read from the cache and written to the cache) and estimated cost, its tool uses by tool, the decisions made on it, its reviews, its first and last activity, and a log of who did what when. A plan's figures add up its tasks, and the project's figures add up its plans and the work not tied to any task. The project's line of figures and its row on the home page show the same totals. Counts of agents and sessions count each one once, so a session that worked on two tasks of a plan counts once in that plan.

The tracker reads it from the logs each assistant already keeps and from the project's records, so it needs no hooks and no command from you. It works with the helpers each assistant starts by itself: Claude Code's subagents, Codex's subagents, Antigravity CLI's agents and Grok Build's subagents.

| Work | How it is tied to a task |
| --- | --- |
| A helper's session (a Claude Code helper transcript beside its session, a Codex sub-session, an Antigravity CLI helper conversation, a Grok Build subagent session) | The `Task:` line at the start of its brief, with its role from the `Role:` line. Codex hides a helper's brief in its log, so there the `Task:` line its report ends with counts, and then its task name (the task title in lowercase words joined by `_`, as the start-helper skill names it) |
| An orchestrator's session | Each checkpoint it writes: the journal entry's `- **Task:**` line in the file edit, with its time from the log. The work up to a checkpoint belongs to the task that checkpoint names. A session whose log shows no checkpoint is tied by the journal, when that codename's orchestrator entries of that day name one task |
| A Claude Code session the optional hooks recorded | The task the hooks recorded for each reply. Log usage beyond what the hooks recorded stays not tied |
| Worked lines, journal entries with a Task line, review entries, and decisions with a `TASK:` field | The task they name |

A reference that names a task the status record no longer holds keeps its work under that task, shown in its plan as no longer in the status record. Work that cannot be tied to a task is never dropped or guessed: the project's **Ledger** tab shows it as **Not tied to a task**, with why, such as work after a session's last checkpoint or a helper whose brief named no task. The Ledger tab shows the project's totals, the sums by plan that add up to them, and the complete log, newest first, which you can filter by plan, task, agent and role; it lists the newest 2,000 lines, and its sums count every line. Records from before the kit asked for these lines have no Task lines to read, so their work shows as not tied to a task.

### Plan usage

The home page shows, for each assistant that exposes it on this computer, how much of its plan's usage windows is used, when each window resets and how old the reading is:

| Assistant | Where the reading comes from |
| --- | --- |
| Claude Code | Claude Code gives its plan's five-hour and weekly use only to a status line command. The tracker's optional `statusline` (see [Optional Claude Code automation](#optional-claude-code-automation)) saves the latest reading, so it shows only where that status line is installed and has run |
| Codex | The latest plan limits Codex writes into its own session logs, read from its newest sessions |
| Antigravity CLI | Not shown: it keeps no such figure in its files on this computer |
| Grok Build | Not shown: xAI documents no such figure in its files on this computer |

A window whose reset time has passed is left out, because its reading is no longer true.

## Settings

The gear at the top right of the hub opens its settings. The categories are on the left; select one to see its settings on the right.

| Category | What you can set | Saved in |
| --- | --- | --- |
| Appearance | the hub's name and logo, the theme (a new theme starts as a full copy of the default), light or dark, accent colour, text size, density, reduced motion, and every theme token | `~/.builder/hub-settings.md` |
| Language | the [Language](#languages) of the hub and of your assistant's replies, and the records language for new projects | `~/.builder/hub-settings.md` and the PERSONALIZE block of each enabled assistant's global file |
| Dashboard | what the hub opens on, the default time window (7, 30 or 90 days, any number of days, or all time), visible columns, sort order, whether inactive projects are listed | `~/.builder/hub-settings.md` |
| Assistants | a switch for each assistant that turns it on or off, with the installation check the first time ([Assistants on and off](#assistants-on-and-off-and-each-instruction-side-by-side)); for each enabled assistant: its plan, the model for each role, helpers or work solo. Each tab carries that assistant's colour, and the name stays beside it | that assistant's global file; the installer writes what a switch turns on or off |
| Instructions | your name, role and tone, then the instructions: the global file's paragraphs, the protocol, the role files, the language pack and your own paragraphs, in the shared table. [Kit texts](#kit-texts-change-notices-and-kit-setup) | the PERSONALIZE block, and that assistant's global file, protocol, role files and language packs |
| Skills | every skill, the kit's and your own, in the same table, with + Skill | that assistant's skills folder |
| Hooks | the kit's hook entries, one per assistant, in the same table. Edit can turn one check off or restore the kit's version. It never runs the check | that assistant's hook settings |
| Decisions | how many decisions gather before a review, the decision reviewer (a blind reviewer or self review), and how many lessons gather before a compaction | the PERSONALIZE block of each enabled assistant's global file, and `~/.builder/install-answers.md` |
| Projects | the entries of your projects list, and whether the hub shows each project | `~/.builder/projects/projects.md` |
| Data and privacy | how long Claude Code keeps chats (`cleanupPeriodDays`), whether each assistant's logs are read for token counts, clearing the token cache | Claude Code's `settings.json`, `~/.builder/hub-settings.md` |
| Kit setup | what the kit installed for each enabled assistant, the last install or update, what the latest check of the kit texts found, and the installer's plan with a choice for each conflict, Apply and Verify. [Kit setup](#kit-texts-change-notices-and-kit-setup) | the installer writes the plan, the manifest and the backups |
| Send feedback | an email to feedback-address-removed@example.invalid in the send-feedback skill's format, opened in your email app; a link that would pass 2,000 characters, which some email apps cut, keeps the start of your text and the technical lines whole, and the service saves the full text as `message.txt` beside the images | images and a cut text in `~/.builder/feedback/<date>-<title>/` |
| About | the kit version, how many language packs are installed, and the files the settings use | nothing; it only shows |

User personalization (name, role, tone) sits at the top of Instructions, and a ? button beside that heading and beside an assistant's name names the files a change is written to.

An enabled assistant is one whose global instruction file holds the Builder entry: `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md` or `~/.grok/AGENTS.md`, or `builder-kit-entry.md` beside it. The Instructions category compares each paragraph with the same file in the kit's `global/` folder that you copied beside the tracker. Four safety rails ask you to confirm before a change is saved: the folder check, which stops work in the wrong project; the write rules, which keep the records up to date; the reply opening, which shows that the instructions loaded; and the task rules, which tie each piece of work to a task and its review.

Each project's own settings are behind the **Project settings** button on its page: its records language and whether the hub shows it. They are saved in `~/.builder/hub-settings.md` and `~/.builder/projects/projects.md`. An install from before the projects list had its own folder keeps it in `~/.builder/projects.md`; the hub reads and writes that file until the installer moves it.

A hidden project, a new theme or a changed token override shows from the next render.

### Kit texts, change notices and Kit setup

**Kit texts.** Instructions, Skills and Hooks are three pages. Each draws its own rows through one shared table: a token bar (headed Token counts), then columns Name, Assistants, Role, Origin, Priority, Weight and Edit. The files come in six kinds:

| Kind | What it holds |
| --- | --- |
| Core and safety rails | The paragraphs of the assistant's global file |
| Roles | The `role-orchestrator`, `role-helper` and `role-reviewer` skills, and the role files when they are installed |
| Skills | Every other skill of the kit |
| Protocol | `builder-protocol.md`, one item for each `##` section |
| Hooks | The kit's entries in the assistant's hook settings, when they are installed |
| Language | The language packs the assistant uses: its Language and its Records language |

The files are where the install put them, as the target table of [INSTALL.md](../INSTALL.md#1-establish-the-target) lists. Each page has its own token bar and its own rows. The groups are Global (what every role gets: the role switch and the safety rails of the global file), Orchestrator, Helper, Reviewer, and Any role (texts any role loads on request, including the language pack and a skill with no role of its own). Hooks are Global because they run for every role. Priority "3 Kit ritual" is a skill of the kit's own routine that a role runs when its task needs it. Each skill names its groups on a `roles:` line in its front matter, for example `roles: orchestrator`, and the hub reads that line; a text of two roles shows in both groups and counts once in the total. Origin shows Kit default for unchanged kit texts and Custom for texts you edited or added. Selecting a part of the token bar, or a group in the Role column's dropdown, shows only that group. A token count is an estimate, made the same way as the session start context on a project page (about 3.8 characters per token), so it is shown with ≈. The table opens with the heaviest rows first. Select the name, Origin, Priority or Weight to sort, then select it again to reverse the sort. A row with no weight sorts last. **+ Instruction** sits on the Instructions heading and opens the form for a paragraph of your own. **+ Skill** sits on the Skills heading. One form is open at a time. Each row has a name, one coloured dot per assistant that has the text, its role groups, its origin and priority, its weight against the largest row, and an Edit button. Each assistant's copy is compared with the kit's own copy, which the copy commands above put beside the tracker. An item whose copy differs in any assistant is marked Customized. Its edit view has one column per enabled assistant, with that assistant's file, the difference between the kit's text and its copy, and Restore kit version for that copy alone; under the columns, Edit the text opens one box whose Save writes every copy, and Restore all puts the kit's text back in every copy that differs. A missing default skill, or a missing protocol, shows as removed in that assistant's column, and Restore kit version puts it back. Role files, hooks and the optional skills `full-audit` and `job-search-research` are listed only when they are installed. A role file's model lines and the `--block` of the hooks are choices made at install, so they never count as a change, and a reset keeps them. The hooks item edits only the kit's own entries, written as JSON: your own entries and every other setting keep their values, and the file is written again with two-space indentation.

Some of these texts carry a safety rail too, and ask for a confirmation before a change is saved: the `role-orchestrator` and `session-start` skills and the protocol sections that start "Check where you woke up" and "Write only in a registered project" carry the folder check; the "Identity and communication" section carries the reply opening; the `checkpoint` skill carries the write rules; and the `role-helper`, `role-reviewer`, `start-helper` and `review-task` skills, the role files, the hooks and the "Task and session lifecycle" section carry the task rules.

**Change notices.** The change icon with its count marks the gear, each Settings category a change concerns (Instructions for an instruction or a language pack, Skills for a skill, Hooks for a hook file, Appearance for a theme file, Assistants for a role file, and Kit setup for every change) and each row it concerns, which links to its review in Kit setup. When a kit text was changed outside the hub and the kit's routines, a notice at the top of the home view and of the settings names each change: the text, its file, the assistant, what happened and when it was noticed. Review opens the difference, compared with the last approved version or with the kit's text, and three choices: **Accept this change** (the text as it is becomes the approved version), **Restore the last approved version** and **Restore the kit's text**. Nothing is repaired until you choose one. The notice reads two files, and shows nothing until both exist: `~/.builder/kit-manifest.json`, the record of approved texts that the installer starts, and `~/.builder/kit-integrity.json`, the report of the latest check. Until then the notice area is empty and the Kit setup category says that change tracking starts with the installer.

The check is the installer's own: `install.py check`, from the kit's copies beside the tracker. It runs each time the hub is rendered and each time its settings open, at the start of each session through the kit's session-start hook, and when you or your assistant run it. It compares every kit text the manifest records with its approved version: the global file, the protocol, every skill, the role files, the kit's entries in the hook settings and the language packs. A deleted skill counts as `missing`, a kit hook taken out of the settings as `hook removed`, and a file that cannot be read as `broken`. Only the line ends differing is no change. In the user's own instruction file, where the kit added only the line that reads its entry, only the removal of that line counts. The Kit setup category says what the latest check found. When the check cannot run, the hub still opens and shows the last report it has, and Kit setup says why in one line. Without `install.py` beside the tracker, the hub reads the report as it is.

Every change the hub saves to a kit text is recorded as approved, with `hub edit` as its source, so the next check does not report it. When the file already held a change nobody approved, the hub makes its own change to the approved text as well, so that earlier change stays in the notice. The manifest names the source of every approval: `install`, `update`, `upgrade` or `migrate` from the installer, `hub edit`, `assistant edit` (you ran `install.py approve` in your own terminal and typed yes), `accepted`, `restored`, `kit restored` or `yours`. The approved texts themselves are kept in `~/.builder/kit-texts/`, one file per text, named by its SHA-256.

**Your own texts.** A skill of your own, or a paragraph of your own in a global file or the protocol, is yours: an update never changes or removes it. After the service saves such a text, it records it with the installer's `record_yours(profile, path, paragraph=None, removed=False, kit=None)`, where `profile` and `kit` are the installer's `Profile` and `Kit` for the hub's home, as for `approve_write`:

| Call | What it records |
| --- | --- |
| `record_yours(profile, path)` | A whole file of your own, such as `~/.claude/skills/<name>/SKILL.md`, at a place where the kit installs texts. Its manifest record has the source `yours`. |
| `record_yours(profile, path, paragraph=text)` | One paragraph of your own, as saved, in a global file or the protocol. Only that paragraph is approved, so any other change the file holds stays in the notice. The file's record lists the paragraph's fingerprint under `yours`. |
| the same with `removed=True` | Called after the service deleted the file or the paragraph: the record forgets it. |

It writes the manifest, runs the check and returns the file's name in the manifest, or `None` while nothing is tracked yet. It refuses, raising the installer's `Refused`, a kit text named without a paragraph (a change to a kit text is recorded with `approve_write`), a path at no place where the kit installs texts, and a paragraph that is not in the file. Once recorded, a change made to your text anywhere else is reported like any other change, and **Restore the kit's text** has nothing to put back for a file of your own.

`kit-integrity.json` is a JSON object:

```
{"checked": "2026-11-29T08:12:00Z",
 "items": [{"id": "claude:skill:checkpoint", "host": "claude", "kind": "skills", "title": "Checkpoint skill",
            "file": "/Users/sam/.claude/skills/checkpoint/SKILL.md", "change": "edited", "when": "2026-11-28T21:05:00Z",
            "approved": "the text approved last", "current": "the text now", "kit": "the kit's own text"}]}
```

| Field | Meaning |
| --- | --- |
| `checked` | When the check ran, as an ISO 8601 date and time |
| `id` | A name for the change that stays the same until it is repaired; the hub sends it back with the owner's choice |
| `host` | `claude`, `codex`, `antigravity` or `grok` |
| `kind` | The group of the text: `core`, `roles`, `skills`, `protocol`, `hooks`, `language` or `interface` |
| `title` | A plain name for the text; without it the hub shows the file name |
| `file` | The file's absolute path |
| `change` | `edited`, `missing`, `added`, `hook removed` or `broken` (the file cannot be read) |
| `when` | When the change was first noticed |
| `approved`, `current`, `kit` | The last approved text, the text now and the kit's text; `null` where there is none, for example `current` of a missing file |

The check also writes `total` (the number of kit texts it compared), `yours` (a list of your own files and of the kit texts holding paragraphs of yours, each with `id`, `host`, `file`, `key`, `title` and `paragraphs`, the number of your paragraphs, or `null` for a whole file) and, on each item, `key` (the file as the manifest names it), `current_sha` and `yours` (`true` for a file of your own); the hub ignores them unless it marks your texts. The hub leaves out an item without an `id` or a `file`, or with another `change`; it shows at most 500 items and cuts a text after 400,000 characters. From the manifest it reads only `last`: `{"action": "install", "version": "3.0.0", "when": "2026-11-27T18:40:00Z"}`, where `action` is `install`, `update`, `upgrade` or `migrate`.

Through the settings service, a choice in the review sends `{"kind": "repair", "item": "<id>", "action": "accept"}` to the service, with `approved` or `kit` as the other actions. The service refuses it when the file changed since the page read it, or when the change is no longer in the report, and writes only a file at a place the kit installs a text, whatever the report or the manifest names. It runs the installer's repair: **accept** writes nothing and records the text as it is; **approved** and **kit** copy the file into `~/.builder/backups/<date and time>-repair/` first, then write the chosen text through a temporary file and record it as approved. The kit's text keeps your install choices: the preferences block of the global file, the model lines of a role file and the paths and `--block` of the hooks. Opened as a file, the hub makes the choice a line of text to paste into the assistant's chat instead, and the assistant runs `install.py repair <id> approved` or `kit`. Only you accept a change: `install.py repair <id> accept` and `install.py approve` ask for yes in a terminal, so run by an assistant they change nothing and say so in one line. A kit text your assistant changed at your request stays reported until you accept it in the hub's change notice or in your own terminal. Without `install.py` beside the tracker, the service answers that repairs can be saved once change tracking is installed.

**Kit setup.** The Kit setup category shows, for each enabled assistant, the kit version its global file names, the global file, how many of the kit's default skills are installed, the role files, whether the hooks are installed and whether they only warn or also stop work, and the language packs in use. Below that comes the last install or update, from the manifest. Then comes the plan of the next install, update or project upgrade, which `install.py plan` writes. The hub reads the plan only when `install.py` sits in the folder that holds the kit's copies beside the tracker; until then the page says that planning and applying arrive with the installer.

The plan is `~/.builder/install-plan.json`, written beside `install-plan.md` by `install.py`, its only writer:

```
{"kind": "update", "kit_version": "3.0.0", "from_version": "2.3.1", "created": "2026-11-29T08:20:00Z", "project": "",
 "actions": [{"id": "a1", "action": "merge", "target": "~/.claude/CLAUDE.md", "host": "claude", "kind": "core",
              "reason": "You added a paragraph of your own. Merge keeps it below the kit's new core.",
              "diff": "--- now/CLAUDE.md\n+++ after/CLAUDE.md\n@@ -1,3 +1,4 @@\n...", "conflict": true,
              "choices": ["mine", "kit", "merge"], "choice": "merge"}]}
```

| Field | Meaning |
| --- | --- |
| `kind` | `install`, `update`, `upgrade` (from an earlier version) or `migrate` (one project's records) |
| `kit_version`, `from_version` | The version the plan installs, and the one installed now (empty for a first install) |
| `created` | When the plan was made |
| `project` | The project's folder, for `migrate` only |
| `id` | A name for the action, unique in the plan |
| `action` | `create`, `update`, `merge` (your text kept, the kit's taken in too), `keep` (your version stays), `skip` or `remove` |
| `target`, `host`, `kind` | The file, its assistant and its group, as in the integrity report |
| `reason` | One plain sentence: why this action |
| `diff` | The exact difference, as a unified difference from the file now to the file after the plan |
| `conflict`, `choices`, `choice` | `true` when the owner decides; the choices offered, out of `mine`, `kit` and `merge`; the choice made so far, or empty |

The hub leaves out an action with another `action` or without a `target`, and shows at most 2,000. Choices to make come first, each with Keep mine, Use the kit's and Merge as the plan offers them; then every other action, each with its target, reason and Show the difference. **Update the kit files** stays off while a choice is missing; it runs the installer's `apply`, which backs up each file first and then makes exactly the changes the plan lists. **Check the setup** runs the installer's `verify` and says what it checked, from the installer's own report: the number of kit files it checked and, when some differ, the installer's line for each. Through the service, a choice sends `{"kind": "plan-choice", "id": "a1", "choice": "kit"}`, Update the kit files sends `{"kind": "setup", "action": "apply"}` and Check the setup sends `{"kind": "setup", "action": "verify"}`; opened as a file, the hub cannot save and these buttons are off. The service runs `install.py choose`, `apply` or `verify` from the folder that holds the kit's copies, against the hub's home, and when the installer refuses, the page shows the installer's own words. The plan may hold more fields than the table names, such as `recommend`, the choice the installer suggests; the hub may ignore them.

### Assistants on and off, and each instruction side by side

**The switches.** `state()["assistants"]` has one row for each assistant the kit knows, on or not:

| Field | Meaning |
| --- | --- |
| `key`, `label` | `claude`, `codex`, `antigravity` or `grok`, and its name |
| `state` | `on` (its global file holds the kit's entry), `off` (turned off, its texts are in a backup) or `never` |
| `first_time` | `true` when it was never on, so turning it on starts with the installation check |
| `detect` | What `detect_host` found, below, or `null` without an installer that has it |

The page sends one of four requests, each with `"host"`. None needs file hashes, because the installer reads each file just before it writes it and keeps a backup:

| Request | What happens | `info["assistant"]` |
| --- | --- | --- |
| `{"kind": "assistant-detect", "host"}` | Looks again, writes nothing | the `detect_host` result |
| `{"kind": "assistant-location", "host", "path"}` | Records the program or the settings folder the owner pointed to | `{"host", "kind": "command" or "settings", "path"}` |
| `{"kind": "assistant-on", "host", "choices"}` | Turns the assistant on; while a choice of the plan is missing from `choices` (`{target: choice}`), changes nothing and returns `asks`, the plan's actions to choose, which the page shows under the switch in Kit setup's row style | `{"host", "summary", "asks", "written", "backup", "choices", "restored", "notes"}` |
| `{"kind": "assistant-off", "host", "confirm": true, "keep_yours": true}` | Turns it off; `keep_yours: false` removes the owner's own skills and paragraphs too | `{"host", "summary", "removed", "changed", "kept", "backup", "notes"}` |

Without `"confirm": true`, turning off is refused with status 428 and the key `confirm assistant off` (argument `host`), so the page asks "Are you sure?" and sends it again. When the installer refuses, for example an assistant that is not installed or a folder that is not the assistant's, the status is 409 and the message is the installer's own words, which say what to do. Without an installer that can do this, the status is 501 and the key `assistants not ready`. After a request, read the state again: the files and the instruction lists change.

The installer's functions behind them, for the hub and for tests (`profile` and `kit` are the installer's `Profile` and `Kit`, as for `record_yours`):

| Function | Contract |
| --- | --- |
| `detect_host(profile, host, search_path=None, system=None)` | Never runs the assistant. Looks at the recorded location, the program on `search_path` (default `PATH`), the folders its maker's installer uses on `system` (`windows`, `macos` or `linux`, default this computer's) and its settings folder. Returns `{"host", "installed", "command", "version_command", "settings_dir", "found_by", "download": {"page", "command", "system", "checked"}}`. `found_by` is `location`, `path`, `folder`, `settings` or `null`; `version_command` is a list, or `null` where the maker documents none. |
| `set_host_location(profile, host, path)` | `path` is the program, a folder holding it, or the settings folder. Refuses, writing nothing, a missing path, another program, another assistant's folder and a folder with none of the assistant's files. Records it in the `Assistant locations` answer. |
| `enable_host(profile, kit, host, today=None, choices=None, search_path=None)` | Refuses an assistant that is not installed, naming the maker's page and command. Puts back the texts of the last turn off, plans that assistant alone with the installer's rules, takes `choices[target]` where the plan would ask and, while one is missing, changes nothing and returns those actions as `asks`; otherwise applies with backups, puts back the protocol paragraphs of your own kept at turn off, updates the manifest (`hosts.<host>.state` is `on`), the integrity report and the `Assistants` answer. |
| `disable_host(profile, kit, host, keep_yours=True)` | Refuses an assistant that is not on. Backs up and removes the kit's texts, as INSTALL.md's [Turn one assistant on or off](../INSTALL.md#turn-one-assistant-on-or-off) lists, into `~/.builder/backups/<date>-<host>/`. Moves the manifest records into `hosts.<host>.files`, so the check skips them and turning on puts them back. Keeps the protocol paragraphs of your own in `~/.builder/yours/<host>-protocol.md`, recorded under `hosts.<host>.own_protocol`, until the next turn on. |
| `host_states(profile)` | `{host: "on", "off" or "never"}` |

A settings folder the owner pointed to becomes that assistant's folder for the hub too: `Paths.host_home` uses its environment variable's folder first, then the recorded folder, then `~/.<host>`. The facts behind detection are in `installers.json` beside the tracker: per assistant its program, settings folder and the files in it, the folders of its maker's installer, its version command and its download page and commands, with the date they were checked on the makers' pages.

**Each instruction side by side.** `state()["copies"]` lists every instruction once, with the copy of each enabled assistant beside the others, for an edit view with one column per assistant:

| Field | Meaning |
| --- | --- |
| `id` | `core:<paragraph key>` for a paragraph of the global files; `kit:<name>:<key>` for a kit text, where `<name>` is `skill:<skill>`, `protocol`, `hooks`, `language:<code>` or `role:builder-helper` and `role:builder-reviewer` whatever the role file's format |
| `kind`, `key`, `title`, `tkey`, `item`, `rail` | As on the items in `hosts` |
| `hosts` | The enabled assistants that have the instruction active, that is not removed |
| `differs` | `true` when their copies differ |
| `copies` | `{host: {"path", "file", "key", "status", "text", "tref", "default", "dref"}}`: where the copy is, the file id and key a change names it by, its status as in `hosts`, its text, and the kit's original for that copy where it differs from the copy (empty where the copy is the original). A long text comes as `tref` or `dref`, the key of its text in `state()["texts"]` |

Every assistant's global file holds the same instruction text, so a paragraph's copies match until the owner edits one. A change to an instruction is saved in every enabled assistant's copy that holds the same text. With `"only": true`, an `item` or `kit` change writes only the copy it names (the `host` of an `item`, the `file` of a `kit` change), which is how a column's Restore kit version sends `"reset": true` for one assistant. Codex and Grok Build share `~/.agents/skills`, so a skill they both have is one file, written once.

### Themes

The hub's look comes from a theme: a folder of design tokens, the named colours, sizes and type of every element on the page. The kit has two, Default and High contrast, in the tracker's `themes/` folder; your own go in `~/.builder/themes/`, and one with a kit theme's name takes its place. The + button under Appearance creates `~/.builder/themes/<name>/` as a full copy of the default theme. Choose one under Appearance, Theme. Ask your assistant to make one for you, for example "make my kit hub look like my brand": it follows the create-theme skill. You can also run the commands yourself:

```sh
"$builder_python" "$builder_tracker/trail.py" theme new my-brand --from default
"$builder_python" "$builder_tracker/trail.py" theme check my-brand
```

`theme new` creates `~/.builder/themes/my-brand/`, starting from another theme. `theme check` checks a theme: known token names only, a light and a dark value for every colour, text contrast of at least 4.5 to 1 against its surface, chart colours that people can tell apart, and a safe logo. `theme tokens` prints every token with its default and meaning.

Under Appearance, Name and logo, you can show your own name and logo in the header and the browser tab: the logo is one file in `~/.builder/brand/`, such as `logo.svg` or `logo.png`, including a bundled symbol saved as SVG. The page carries every logo inside itself, and an SVG is cleaned of scripts and outside links first. A theme written as a `## Theme <name>` section of `hub-settings.md`, as before, still works. [Kit hub themes](THEMING.md)

Opened from its shortcut or with `trail.py serve`, the hub saves each setting as soon as you change it, or leave its field, and "Saved" appears beside it. An instruction paragraph is the exception: it is saved with its own Save button, because it is edited as text. Settings that only change how the page looks (Appearance and Dashboard) change the page at once in every case. When the hub is opened as a file, settings that only change the view stay in the browser, and every other control is off.

### Open the hub with the settings service

Run the `serve` command in the same terminal as the install:

```sh
"$builder_python" "$builder_tracker/trail.py" serve
```

```powershell
& $BuilderPython (Join-Path $BuilderTracker 'trail.py') serve
```

The command starts a small service on your own computer and opens the hub in your browser. The service listens only on `127.0.0.1`, on a free port. To connect, the browser opens a launcher page in `~/.builder` that only you can read; it hands the service a one-time key, and the browser gets a cookie that the page's scripts cannot read and no other website can send. The service refuses any request without that cookie, and any change that does not come from the hub page itself. It stops after 30 minutes without use, when you choose **Stop the service** under Settings, About, or when you press Ctrl+C in the terminal. Use `--idle` with a number of minutes to change the wait, and `--no-open` to print the launcher page's location without opening a browser; open that file in your browser yourself, and run `serve` again if it has been used.

The service writes only these files: the enabled assistants' global instruction files, the other texts the kit installed for them (the protocol, the kit's skills, the role files, the kit's entries in their hook settings and the language packs they use), `~/.builder/hub-settings.md`, the projects list, `~/.builder/hub-answers.md`, `~/.builder/install-answers.md` (an update rebuilds the preferences block from it), the change tracking's own files (`kit-manifest.json`, `kit-integrity.json` and `kit-texts/` in `~/.builder`, which the installer's code writes for it), the `cleanupPeriodDays` key in Claude Code's `settings.json`, leaving every other key in that file as it was, the files the installer writes when you turn an assistant on or off, and in a rendered, registered project only these things: an answer added to its decisions record, or taken out again or withdrawn there when you undo it, and a task added to its status record. It never follows a link, so a record reached through one is left alone. Before its first change to a file, it copies the file into `~/.builder/backups/<date and time>/`. Just before writing, it reads the file again and refuses the change when the file changed since the page read it, for example because an assistant edited it meanwhile; reload the settings and make the change again. Each file is written whole through a temporary file, so a reader never sees half of it.

## Desktop shortcut

A shortcut on the desktop opens the hub with one click, through the settings service, so the hub can save. The tracker makes it only when you ask, by running the `shortcut` command in the same terminal as the install:

```sh
"$builder_python" "$builder_tracker/trail.py" shortcut
```

```powershell
& $BuilderPython (Join-Path $BuilderTracker 'trail.py') shortcut
```

The shortcut starts the service with the private Python, or the system's Python on Linux, and opens the hub in your browser, with no terminal window left open. On Windows it is `Kit hub.lnk`, which runs the windowless `pythonw.exe`; on macOS it is `Kit hub.app`, a small AppleScript application; on Linux it is `kit-hub.desktop`. On Windows the desktop is the `Desktop` folder in your user profile, or `OneDrive\Desktop` when OneDrive keeps your desktop. On macOS and Linux it is `~/Desktop`, or the desktop folder named in your XDG user folder settings. The command replaces only a shortcut it made itself, and removes the older `Kit hub.html` page it made, which opened the hub without saving. If you already have a different file of the same name there, the command stops and leaves your file as it is. The hub opened as a file, without the shortcut, says so in one line at the top: "Open the hub from its shortcut to save changes."

## Optional Claude Code automation

Use the Claude installation of the tracker. The hooks read the JSON Claude Code supplies to them. Usage hooks use local Claude transcripts to record session and subagent usage. The Stop hook also shows the [task rules warnings](#task-rules-warnings) as a message at the end of a turn; it only warns and never stops the assistant. The status line is optional. Codex, Antigravity CLI and Grok Build use the manual command above.

The hooks follow the `Kit hub` line in the `PERSONALIZE` block of your Claude instruction file. With `Kit hub: off` they still record usage, but they leave the hub as it is. An older `Trail HTML: on` or `Trail HTML: off` line counts as the same setting. A manual render always updates the hub, because you asked for it.

Back up `~/.claude/settings.json` before editing it. If you already use `CLAUDE_CONFIG_DIR`, use `settings.json` there and adjust the script path. In the existing `hooks` object, append the tracker entry to each event's array, or add that event if it is absent. Keep unrelated entries and settings. Add the `statusLine` only if you want it and have reviewed any existing one. With a fresh settings file, the following is a complete example for macOS with the private Python. On Linux, and with the fallback, put `python3` in place of the quoted `"$HOME/.builder/python/bin/python3"`; if Claude Code cannot find `python3`, use the quoted absolute path to the interpreter you verified.

```json
{
  "hooks": {
    "Stop": [{"hooks": [{"type": "command", "command": "\"$HOME/.builder/python/bin/python3\" \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" stop", "timeout": 30}]}],
    "SubagentStop": [{"hooks": [{"type": "command", "command": "\"$HOME/.builder/python/bin/python3\" \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" subagent", "timeout": 30}]}],
    "PostToolUse": [{"hooks": [{"type": "command", "command": "\"$HOME/.builder/python/bin/python3\" \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" notify", "timeout": 10}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "\"$HOME/.builder/python/bin/python3\" \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" notify", "timeout": 10}]}]
  },
  "statusLine": {"type": "command", "command": "\"$HOME/.builder/python/bin/python3\" \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" statusline"}
}
```

On Windows, use the absolute paths of the private Python and the script with forward slashes, and keep the escaped double quotes around each in JSON. For example, the `Stop` command is `"command": "\"C:/Users/Your Name/.builder/python/python.exe\" \"C:/Users/Your Name/.claude/builder-kit/tracker-3.0.0/trail.py\" stop"`. With the fallback, put `py -3` in place of the quoted Python path. Use the same form with `subagent`, `notify` and `statusline`. Keep the path quoted if it contains spaces. See the host's documentation for settings scope, shell selection and troubleshooting. [Claude Code hooks reference](https://code.claude.com/docs/en/hooks) · [Claude Code status line](https://code.claude.com/docs/en/statusline#windows-configuration)

Check the edited file with `"$builder_python" -m json.tool "$HOME/.claude/settings.json"`. In PowerShell, use `& $BuilderPython -m json.tool (Join-Path $env:USERPROFILE '.claude\settings.json')`. Start a new Claude Code session in a registered project and run a test turn. Check that the tracker added an entry to `artifacts/usage-log.jsonl` and refreshed the kit hub.

## Upgrade or remove

- If a previous installation already tracks these projects, keep its tracker files and settings. To try the new renderer alongside it, use `--host codex` on a separate, registered test project. Before switching real projects over, back up the previous installation's `builder-kit` folder and each project's previews and usage log.
- Earlier versions wrote one page per project, `artifacts/trail-map.html`, and one overview per assistant, `builder-kit/dashboard.html` with its summaries in `builder-kit/state/summaries/`. On Claude Code they could also write `Builder dashboard.html` in `Documents`. Version 3.0.0 writes none of these and never deletes them. The kit hub shows everything they showed, so you can delete them. Render each project once to add it to the hub.
- Enable one set of tracker hooks at a time. To switch versions, replace the old tracker entries in your backed-up Claude settings with the reviewed entries for the new version. Keep earlier usage logs if you want their history in the dashboard.
- To remove the tracker, remove only its commands from Claude's `hooks` arrays and remove or restore its `statusLine` if you installed it. Verify the JSON. To recover a previous installation, restore its settings entries and point them at its retained tracker directory.
- Remove `tracker-3.0.0` only after its hook references are removed. Keep `usage-log.jsonl` for historical data. You can remove the generated `~/.builder/kit-hub.html`, the `~/.builder/kit-hub/` folder, `task-history.md`, the `artifacts/.dashboard/` previews and the desktop shortcut if you no longer want them. Keep your project records, the projects list in `~/.builder/projects/` and any other files in `builder-kit/`. You can also remove `~/.builder/hub-settings.md` and the backups in `~/.builder/backups/` that the settings service made.
