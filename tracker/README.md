# Kit hub

The kit hub is an optional, off-by-default addition to Builder Kit 3.0.0. It is one web page on your computer, `~/.builder/kit-hub.html`, that shows every Builder project you render with Codex, Claude Code or Antigravity CLI. Its home view lists your projects, their recent activity, the decisions waiting for your answer and the totals. Select a project to see its full view, with the tabs Epics, Sessions, Lessons, Decisions, By tag, Research and Artifacts. A [search box](#search) at the top of the page finds entries in every project.

The core install leaves the hub to your explicit choice. When it is on, you run a manual render to add a project's records and deliverables to the hub. Codex, Claude Code and Antigravity CLI support manual rendering. Claude Code can also collect usage and refresh the hub through separately enabled hooks.

## Install Python

The tracker uses Python 3 and its standard library. It has been tested on macOS with Python 3.9.6. Use a supported Python release for a new installation and check it in the terminal where you will run the tracker.

| System | Check | If Python is missing |
| --- | --- | --- |
| macOS | `python3 --version` | Download the macOS installer from Python.org and open the `.pkg`. Open a new terminal and repeat the check. |
| Linux | `python3 --version` | Use your distribution's software manager or ask your administrator to install its `python3` package. Repeat the check. |
| Windows | `py -3 --version` in PowerShell | Use the Windows download from Python.org and follow its installation steps. Open a new PowerShell window and repeat the check. If your working command is `python --version` instead, substitute `python` for `py -3` below. |

[Python downloads](https://www.python.org/downloads/)

## Copy the tracker

Download and extract the Builder Kit 3.0.0 release or open its checkout. Run the commands below from the kit folder containing `tracker/`. Select `codex`, `claude`, or `antigravity` for the assistant you will render with. Each assistant uses its own copy of the tracker, and every copy writes to the same hub. Keep `trail.py` and `templates/` together. The versioned destination keeps earlier tracker code available for rollback.

**macOS and Linux**

```sh
builder_host=codex
builder_dir=".$builder_host"
[ "$builder_host" = antigravity ] && builder_dir=".gemini"
builder_tracker="$HOME/$builder_dir/builder-kit/tracker-3.0.0"

if [ -e "$builder_tracker" ] || [ -L "$builder_tracker" ]; then
  printf 'Already exists: %s\n' "$builder_tracker"
else
  mkdir -p "${builder_tracker%/*}" && cp -R ./tracker "$builder_tracker"
fi
python3 "$builder_tracker/trail.py" version
```

**Windows PowerShell**

```powershell
$BuilderHost = 'codex'
$BuilderDir = if ($BuilderHost -eq 'antigravity') { '.gemini' } else { ".$BuilderHost" }
$BuilderBase = Join-Path $env:USERPROFILE "$BuilderDir\builder-kit"
$BuilderTracker = Join-Path $BuilderBase 'tracker-3.0.0'

if (Test-Path -LiteralPath $BuilderTracker) {
    Write-Host "Already exists: $BuilderTracker"
} else {
    New-Item -ItemType Directory -Path $BuilderBase -Force -ErrorAction Stop | Out-Null
    Copy-Item -LiteralPath '.\tracker' -Destination $BuilderTracker -Recurse -ErrorAction Stop
}
py -3 (Join-Path $BuilderTracker 'trail.py') version
```

Expect `3.0.0`. If the destination already exists and you need to replace its contents, move it to a backup name first and repeat the copy. If you already run another tracker in Claude Code, review the upgrade notes before your first render with `claude`.

These examples use the default host directories. With a custom `CODEX_HOME` or `CLAUDE_CONFIG_DIR`, put `builder-kit/tracker-3.0.0` under that directory and adjust the example paths. Antigravity CLI keeps its files in `.gemini`, so its tracker goes in `~/.gemini/builder-kit/tracker-3.0.0`.

## Render a project

Use the root of an existing Builder project with a registered `docs/STATUS.md`. Register an older project before rendering it. If the recorded project root refers to another folder, resolve that identity in Builder before using the dashboard. [Project identity and migration](../INSTALL.md#5-give-existing-projects-an-identity-every-update)

In the same terminal as the install, substitute your project path for the example.

```sh
python3 "$builder_tracker/trail.py" --host "$builder_host" render "/path/to/My Builder Project"
```

```powershell
$BuilderProject = 'C:\Projects\My Builder Project'
py -3 (Join-Path $BuilderTracker 'trail.py') --host $BuilderHost render $BuilderProject
```

Open `~/.builder/kit-hub.html` in your browser. On Windows, `~` means your user profile, so the page is in `C:\Users\<your name>\.builder\`. Rerun `render` after changing the records or deliverables.

Each render saves the project's view in `~/.builder/kit-hub/`, one file per project folder, and then rebuilds the hub from all of those files. Any of the three assistants can render a project. The hub shows each project folder once, from its most recent render. A copied folder that still carries the original's Project id appears as a project of its own until you resolve its identity. The `~/.builder` folder sits beside `.claude`, `.codex` and `.gemini` and also holds the optional projects list, `projects.md`.

The tracker also stores deliverable previews under `artifacts/.dashboard/` and writes `artifacts/task-history.md` when it has task history to report. It reads project records, deliverables, any existing `artifacts/usage-log.jsonl` for charts, and the assistants' own logs for [token counts](#token-counts). Manual rendering leaves the records and usage log as they are.

The hub shows HTML artifacts as source text, so open trusted standalone pages such as Job Search reports directly in your browser.

The tracker runs locally. Generated files can contain text from project records and deliverables, full local paths, task and session details, and historical usage data embedded in the HTML. Review the pages and their sources before sharing them.

In a project's Decisions tab, open Awaiting to review the options and draft a reply. Choose **Copy answer for chat**, then paste and send the draft in your trusted chat to confirm it. The dashboard can also display legacy answers already saved in project files. Confirm those answers in chat before the assistant acts on them.

### Search

The search box stays at the top of the page. On the home view it searches every project; in a project's view it searches only that project. It finds decisions, lessons, tasks, open questions, research and journal entries by any word in them, by ID such as `D14` or `Q-23`, and by area tag. Every word you type must appear. Results show the kind of entry, the project, the date, the ID and a short extract with your words marked, newest first. An ID you type exactly comes first. Select a result to open the entry in its project and tab.

Search works offline. Each render stores a short text index of the project's records, and the page searches it in your browser. The index keeps the first 200 characters of an entry's title and the next 300 of its text, so a word further down a long entry is not found.

### Decisions and lessons by tag

The **By tag** tab lists the project's decisions and lessons in force, grouped by area tag in this order: product, design, code, data, content, research, process, cost, legal, release, then other tags and untagged. Each group shows its count. An entry appears once, under its first area tag, with any other tags beside it. Each entry shows its ID, date, text, and its WHY or Mitigation.

An entry is in force when it is in `docs/DECISIONS.md` or `docs/LESSONS.md` itself, not only in an archive. A decision that a later entry names in `REVISES`, or that a compacted line names among its IDs, is left out. So are batch review, consistency check and tidy lines, and lessons marked superseded or retired.

With a language pack, a project kept under the pack's names shows its tags, IDs and labels in the pack's words, and a search finds them by the pack's words or the English ones.

### Decision ledger

Open **Decisions → Ledger** to see the configured review mode, next decision ID, completed batch ranges, archive count, duplicate IDs, and progress toward the oldest batch. The numbered originals in `docs/DECISIONS.md` and `docs/decisions-archive.md` supply the batch count. Completed review ranges provide coverage and preserve evidence of issued IDs. An authorized `Batch review from` cutoff sets the start of batch scheduling.

The tracker reads the active `Decision review` bullet in the `PERSONALIZE` block for the selected host. Review every ten decisions is always on, so the value only says who reviews: `every 10, with a blind reviewer` or `every 10, no blind reviewer`. An absent or unrecognized value, including an older `off`, `per decision` or translated value, is shown as `every 10, with a blind reviewer`. An older project `Batch review at` line is ignored.

A project's own entry takes precedence over the user-wide one. The renderer checks the selected host's user configuration and the registered project's root. It supports Codex's same-directory `AGENTS.override.md`, Claude Code's import of the shared `AGENTS.md`, and the `GEMINI.md` and `AGENTS.md` files Antigravity CLI reads by itself. It reads a separate `builder-kit-entry.md` when the active file loads it using the Builder setup instructions. Conflicting entries at the same scope fall back to `every 10, with a blind reviewer`. [Codex instruction files](https://learn.chatgpt.com/docs/agent-configuration/agents-md)

Manual renders display whether a batch is due. A Claude Code Stop hook can add a reminder for the oldest complete, conflict-free range when it is due. Reviewers and completion are handled in the Builder conversation and recorded in the decision files. The review procedure works without the kit hub. [Decision review protocol](../PROTOCOL.md#decisions-and-review)

To exercise the same installation and render path with example records in a temporary folder, run `python3 -m unittest discover -s tests` from the kit checkout. In Windows PowerShell use `py -3 -m unittest discover -s tests`.

## Token counts

Every render counts the tokens Claude Code, Codex and Antigravity CLI used on the project. It reads them from each assistant's own logs on this computer, so no hooks are needed. A conversation belongs to the project when it worked in the project's folder, or in a folder inside it that no other project holds. The hub shows the total on each project, a split by assistant on the home view, and a table per assistant in each project's view.

| Assistant | Logs it reads | Folder of each conversation |
| --- | --- | --- |
| Claude Code | `~/.claude/projects/` (or `CLAUDE_CONFIG_DIR`), including helper transcripts | The working folder recorded in the transcript |
| Codex | `~/.codex/sessions/` (or `CODEX_HOME`); each session counts once, from its last running total | The working folder in the session's first line |
| Antigravity CLI | `~/.gemini/antigravity-cli/brain/`, one folder per conversation | The workspace in Antigravity's conversation index, `conversation_summaries.db`, opened read-only |

The tracker keeps what it counted in `log-tokens.json` in its `state` folder, with each log's size and time. A render reads only new or grown logs, and counts stay after an assistant deletes its logs. Claude Code deletes chats after 30 days unless its `cleanupPeriodDays` setting keeps them longer. For Claude Code the hub shows the larger of its logs and the usage the hooks recorded, because both count the same sessions. A hook render stops reading new logs after a few seconds and the next render reads the rest.

Codex stores its older sessions compressed. Python 3.14 or later reads them; with an older Python the project view says how many it could not read. The tracker keeps only token counts, model names, times, session names, log paths and working folders, never conversation text.

## Desktop shortcut

A shortcut on the desktop opens every project with one click. The tracker makes it only when you ask, by running the `shortcut` command in the same terminal as the install:

```sh
python3 "$builder_tracker/trail.py" shortcut
```

```powershell
py -3 (Join-Path $BuilderTracker 'trail.py') shortcut
```

The command writes `Kit hub.html` on your desktop. It is a small page that opens the hub. On Windows the desktop is the `Desktop` folder in your user profile, or `OneDrive\Desktop` when OneDrive keeps your desktop. On macOS and Linux it is `~/Desktop`, or the desktop folder named in your XDG user folder settings. The command replaces only a shortcut it made itself. If you already have a different file called `Kit hub.html` there, the command stops and leaves your file as it is.

## Optional Claude Code automation

Use the Claude installation of the tracker. The hooks read the JSON Claude Code supplies to them. Usage hooks use local Claude transcripts to record session and subagent usage. The status line is optional. Codex and Antigravity CLI use the manual command above.

The hooks follow the `Kit hub` line in the `PERSONALIZE` block of your Claude instruction file. With `Kit hub: off` they still record usage, but they leave the hub as it is. An older `Trail HTML: on` or `Trail HTML: off` line counts as the same setting. A manual render always updates the hub, because you asked for it.

Back up `~/.claude/settings.json` before editing it. If you already use `CLAUDE_CONFIG_DIR`, use `settings.json` there and adjust the script path. In the existing `hooks` object, append the tracker entry to each event's array, or add that event if it is absent. Keep unrelated entries and settings. Add the `statusLine` only if you want it and have reviewed any existing one. With a fresh settings file, the following is a complete example for macOS or Linux. If Claude Code cannot find `python3`, use the quoted absolute path to the interpreter you verified.

```json
{
  "hooks": {
    "Stop": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" stop", "timeout": 30}]}],
    "SubagentStop": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" subagent", "timeout": 30}]}],
    "PostToolUse": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" notify", "timeout": 10}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" notify", "timeout": 10}]}]
  },
  "statusLine": {"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.0/trail.py\" statusline"}
}
```

On Windows, use your absolute script path with forward slashes and keep the escaped double quotes around it in JSON. For example, the `Stop` command is `"command": "py -3 \"C:/Users/Your Name/.claude/builder-kit/tracker-3.0.0/trail.py\" stop"`. Use the same form with `subagent`, `notify` and `statusline`. Keep the path quoted if it contains spaces. See the host's documentation for settings scope, shell selection and troubleshooting. [Claude Code hooks reference](https://code.claude.com/docs/en/hooks) · [Claude Code status line](https://code.claude.com/docs/en/statusline#windows-configuration)

Check the edited file with `python3 -m json.tool "$HOME/.claude/settings.json"`. In PowerShell, use `py -3 -m json.tool (Join-Path $env:USERPROFILE '.claude\settings.json')`. Start a new Claude Code session in a registered project and run a test turn. Check that the tracker added an entry to `artifacts/usage-log.jsonl` and refreshed the kit hub.

## Upgrade or remove

- If a previous installation already tracks these projects, keep its tracker files and settings. To try the new renderer alongside it, use `--host codex` on a separate, registered test project. Before switching real projects over, back up the previous installation's `builder-kit` folder and each project's previews and usage log.
- Earlier versions wrote one page per project, `artifacts/trail-map.html`, and one overview per assistant, `builder-kit/dashboard.html` with its summaries in `builder-kit/state/summaries/`. On Claude Code they could also write `Builder dashboard.html` in `Documents`. Version 3.0.0 writes none of these and never deletes them. The kit hub shows everything they showed, so you can delete them. Render each project once to add it to the hub.
- Enable one set of tracker hooks at a time. To switch versions, replace the old tracker entries in your backed-up Claude settings with the reviewed entries for the new version. Keep earlier usage logs if you want their history in the dashboard.
- To remove the tracker, remove only its commands from Claude's `hooks` arrays and remove or restore its `statusLine` if you installed it. Verify the JSON. To recover a previous installation, restore its settings entries and point them at its retained tracker directory.
- Remove `tracker-3.0.0` only after its hook references are removed. Keep `usage-log.jsonl` for historical data. You can remove the generated `~/.builder/kit-hub.html`, the `~/.builder/kit-hub/` folder, `task-history.md`, the `artifacts/.dashboard/` previews and the desktop shortcut if you no longer want them. Keep your project records, `~/.builder/projects.md` and any other files in `builder-kit/`.
