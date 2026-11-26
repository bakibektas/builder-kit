# Trail HTML dashboard

Trail HTML is an optional, off-by-default addition to Builder Kit 3.0.0. The core install leaves dashboard setup to your explicit choice. When enabled, run a manual render to turn a project's records and deliverables into a local HTML page and refresh an all-projects overview for the selected host. Codex, Claude Code, and Gemini CLI support manual rendering. Claude Code can also collect usage and refresh the pages through separately enabled hooks.

## Install Python

The tracker uses Python 3 and its standard library. It has been tested on macOS with Python 3.9.6. Use a supported Python release for a new installation and check it in the terminal where you will run the tracker.

| System | Check | If Python is missing |
| --- | --- | --- |
| macOS | `python3 --version` | Download the macOS installer from Python.org and open the `.pkg`. Open a new terminal and repeat the check. |
| Linux | `python3 --version` | Use your distribution's software manager or ask your administrator to install its `python3` package. Repeat the check. |
| Windows | `py -3 --version` in PowerShell | Use the Windows download from Python.org and follow its installation steps. Open a new PowerShell window and repeat the check. If your working command is `python --version` instead, substitute `python` for `py -3` below. |

[Python downloads](https://www.python.org/downloads/)

## Copy the tracker

Download and extract the Builder Kit 3.0.0 release or open its checkout. Run the commands below from the kit folder containing `tracker/`. Select `codex`, `claude`, or `gemini` for the host whose overview you want to use. Keep `trail.py` and `templates/` together. The versioned destination keeps earlier tracker code available for rollback.

**macOS and Linux**

```sh
builder_host=codex
builder_tracker="$HOME/.$builder_host/builder-kit/tracker-3.0.0"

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
$BuilderBase = Join-Path $env:USERPROFILE ".$BuilderHost\builder-kit"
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

These examples use the default host directories. With a custom `CODEX_HOME` or `CLAUDE_CONFIG_DIR`, put `builder-kit/tracker-3.0.0` under that directory and adjust the example paths. With a custom `GEMINI_CLI_HOME`, use its `.gemini` subdirectory for the tracker and overview. [Gemini CLI configuration](https://github.com/google-gemini/gemini-cli/blob/main/docs/reference/configuration.md)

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

Open these files in your browser and rerun `render` after changing the records or deliverables.

| Page | Location |
| --- | --- |
| Project dashboard | `artifacts/trail-map.html` inside the project |
| Codex overview | `~/.codex/builder-kit/dashboard.html` |
| Claude Code overview | `~/.claude/builder-kit/dashboard.html` |
| Gemini CLI overview | `~/.gemini/builder-kit/dashboard.html` |

On Windows, `~` here means your user profile. The three overviews use separate host state. The project dashboard reflects the host selected for its most recent render.

Each successful render refreshes the selected project's entry in the overview. The tracker stores deliverable previews under `artifacts/.dashboard/`, writes `artifacts/task-history.md` when it has task history to report, and keeps per-project summaries under the selected host's `builder-kit/state/`. It reads project records, deliverables and any existing `artifacts/usage-log.jsonl` for charts. Manual rendering leaves the records and usage log as they are and skips host transcripts.

The dashboard shows HTML artifacts as source text, so open trusted standalone pages such as Job Search reports directly in your browser.

The tracker runs locally. Generated files can contain text from project records and deliverables, full local paths, task and session details, and historical usage data embedded in the HTML. Review the pages and their sources before sharing them.

In the dashboard's Decisions tab, open Awaiting to review the options and draft a reply. Choose **Copy answer for chat**, then paste and send the draft in your trusted chat to confirm it. The dashboard can also display legacy answers already saved in project files. Confirm those answers in chat before the assistant acts on them.

### Decision ledger

Open **Decisions → Ledger** to see the configured review mode, next decision ID, completed batch ranges, archive count, duplicate IDs, and progress toward the oldest batch. The numbered originals in `docs/DECISIONS.md` and `docs/decisions-archive.md` supply the batch count. Completed review ranges provide coverage and preserve evidence of issued IDs. An authorized `Batch review from` cutoff sets the start of batch scheduling.

The tracker reads the active `Decision review` bullet in the `PERSONALIZE` block for the selected host. The four values are `every 10, with a blind reviewer`, `every 10, no blind reviewer`, `per decision`, and `off`. An absent or unrecognized setting, including a bare legacy `every 10` or a translated value, is treated as `off` until one of the four values is recorded. An existing project `Batch review at` threshold or `off` applies to either batch mode.

For a project-only install, the active project entry takes precedence. The renderer checks the selected host's user configuration and the registered project's root. It supports Codex's same-directory `AGENTS.override.md`, Claude Code's and Gemini CLI's imports of the shared `AGENTS.md`, and Gemini CLI's configured `context.fileName` entries alongside `GEMINI.md`. It reads a separate `builder-kit-entry.md` when the active file loads it using the Builder setup instructions. Conflicting entries at the same scope fall back to `off`. [Codex instruction files](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Gemini CLI context files](https://geminicli.com/docs/cli/gemini-md/)

Manual renders display whether a batch is due. A Claude Code Stop hook can add a reminder for the oldest complete, conflict-free range when batch mode is active. Reviewers and completion are handled in the Builder conversation and recorded in the decision files. The review procedure works without Trail HTML. [Decision review protocol](../PROTOCOL.md#decisions-and-review)

To exercise the same installation and render path with example records in a temporary folder, run `python3 -m unittest discover -s tests` from the kit checkout. In Windows PowerShell use `py -3 -m unittest discover -s tests`.

## Optional Claude Code automation

Use the Claude installation of the tracker. The hooks read the JSON Claude Code supplies to them. Usage hooks use local Claude transcripts to record session and subagent usage. The status line is optional. Codex and Gemini CLI use the manual command above.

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

Check the edited file with `python3 -m json.tool "$HOME/.claude/settings.json"`. In PowerShell, use `py -3 -m json.tool (Join-Path $env:USERPROFILE '.claude\settings.json')`. Start a new Claude Code session in a registered project and run a test turn. Check that the tracker added an entry to `artifacts/usage-log.jsonl` and refreshed the project and overview pages. The Claude tracker can also create `Builder dashboard.html` in your local `Documents` folder as a shortcut to the overview.

## Upgrade or remove

- If a previous installation already tracks these projects, keep its tracker files and settings. To try the new renderer alongside it, use `--host codex` on a separate, registered test project. Before switching real projects over, back up the previous installation's `builder-kit` folder and each project's generated dashboard, previews and usage log. The Claude overview and per-project outputs keep their existing names, and the renderer refreshes recognized generated pages in place.
- Enable one set of tracker hooks at a time. To switch versions, replace the old tracker entries in your backed-up Claude settings with the reviewed entries for the new version. Keep earlier usage logs if you want their history in the dashboard.
- To remove the tracker, remove only its commands from Claude's `hooks` arrays and remove or restore its `statusLine` if you installed it. Verify the JSON. To recover a previous installation, restore its settings entries and point them at its retained tracker directory.
- Remove `tracker-3.0.0` only after its hook references are removed. Keep `usage-log.jsonl` for historical data. You can remove the generated `trail-map.html`, `task-history.md`, `artifacts/.dashboard/` previews, the selected host's `dashboard.html`, and the optional `Documents` shortcut if you no longer want them. Keep your project records and any other files in `builder-kit/`.
