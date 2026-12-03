# Kit hub

The kit hub is an optional browser page for Builder projects on your computer. Turn it
on during [installation](../INSTALL.md#kit-hub). Start with a render to add a project.
Open the hub from its [desktop shortcut](#desktop-shortcut) to save changes.

## Home and project views

- **Home** shows open questions, project activity, tasks, decisions, lessons and a chart
  of token use from the logs the tracker can read. Change the date window or switch the
  chart to a table. Choose **Active** to show projects active in the last six months,
  or **All** to show every rendered project. Select a column heading to sort it.
- **Plans** shows each plan's tasks, checks, review findings and who worked on them.
  Filter by task state or select a task to open its details. Older tasks with no plan
  appear under **Needs a plan**.
- **Questions** lets you answer a project's open questions. With the hub open from its
  shortcut, select an option or save a written answer. The hub records the answer in
  the project and in `~/.builder/hub-answers.md`. **Undo answer** reopens the question.
  [How the assistant verifies a hub answer](../PROTOCOL.md#questions-for-the-user)
- **Decisions** shows original and compacted entries, a trail map and the review ledger.
  **Lessons** shows current and archived lessons. The compact buttons add a task to the
  project's Maintenance plan for the assistant to pick up.
- **Research**, **Journal**, **Ledger** and **Files** open the project's findings, session
  notes, work activity and deliverables. The served hub can preview supported file
  types, including HTML in a sandboxed frame.

### Projects the hub cannot read

The hub lists every project in the projects list. When it cannot show one in full, the
project's row says why, and a note above the projects table says what to do:

- **The system refuses the folder.** On macOS the Documents, Desktop and Downloads folders,
  iCloud Drive and network or removable drives are private to the apps you allowed, and the
  hub opened from its shortcut is an app of its own, Kit hub. Click **Allow** when macOS
  asks, or turn on Kit hub under System Settings > Privacy & Security > Files and Folders.
  Until then the hub keeps the project's last saved view, marked as possibly out of date.
  On opening, the hub waits a few seconds for your answer before it builds the page; after
  that the open page looks again every few checks and when you come back to it, and shows
  the project without a reload.
- **The records are in an older form.** The next chat in the project brings them up to
  date, and the project then shows in full.

A folder that is gone or holds no kit records is left out. The error log,
`builder-kit/state/errors.log` in the assistant's folder, names each listed project the hub
leaves out or shows only in part, and why, once until the reason changes.

Each chat that starts or ends in a project saves the project's view for the hub, because
the assistant can read its own project folder. It skips that when the project's records
have not changed since the view it saved last.

### Search

Select the search box or press `/`. The home search covers every rendered project; in
Settings the box searches the settings instead, by name, help text or value.
In a project it searches that project's decisions, lessons, tasks, questions, research
and journal. Searches can use words, tags and IDs. Each render indexes an excerpt of
each entry, so a word deep in a long entry may be missing from the results.

### Decisions and lessons by area

In either tab, **By area** groups entries still in force by their first area tag.
Open a group to see each entry's reason or mitigation. A superseded or archived
entry still has its history in the records.

### Decision ledger

In a project, open **Decisions**, then **Ledger** to see how far the oldest batch
has progressed, its review mode, the next decision ID, completed ranges and any
duplicate IDs. The tracker counts numbered decisions from the decision record and
its archive. The assistant runs and records the review.

**Settings**, **Decisions** sets the decisions before a review, who reviews, and the
lessons before compaction. Each count starts at 10 and accepts whole numbers from
3 to 50. Both are saved in the installer answers and each enabled assistant's
preferences. A user-approved project preference can override the user-wide value.
[Review and compaction rules](../PROTOCOL.md#decisions-and-review)

### Languages

The hub reads the project's notes in its own records language. The buttons and field
labels follow your interface language. The kit keeps those labels in
`languages/interface/`, installed to `builder-interface/` for the standard assistant
setups. The record vocabulary and reply phrases are in the
[language packs](../languages/README.md).

To move a project's records to a different language, open **Project settings** and
select a records language. The hub saves the request in `~/.builder/hub-settings.md`.
The assistant does the move at its next session in that project. You can also ask
the assistant directly. [How the switch works](../skills/switch-language/SKILL.md)

## Python

Use the Python selected at [installation](../INSTALL.md#2-run-the-installer). With the
matching release package, the private interpreter is
`~/.builder/python/python.exe` on Windows x64 or `~/.builder/python/bin/python3` on
macOS. Linux and installations without the private interpreter use system Python.

### Release packages

The Windows x64 and macOS Apple chip and Intel packages include the kit and a copy
of Python. Each package includes `python/SOURCE.txt`, which records the version
and source of its Python. See the [installer's fingerprint check](../INSTALL.md#2-run-the-installer).

## Copy the tracker

The installer copies the tracker when you enable the hub or the kit's hooks. Use the
copy listed in the install plan. The default locations are below. Replace
`<version>` with your installed version.

| Host key | Tracker directory |
|---|---|
| `claude` | `~/.claude/builder-kit/tracker-<version>/` |
| `codex` | `~/.codex/builder-kit/tracker-<version>/` |
| `antigravity` | `~/.gemini/builder-kit/tracker-<version>/` |
| `grok` | `~/.grok/builder-kit/tracker-<version>/` |
| `grok-desktop` | `~/.cursor/builder-kit/tracker-<version>/` |

If you use custom assistant directories, take the actual tracker path from the plan.
Run `<python> <tracker>/trail.py version` to check the copy before using it. In these
examples, replace the placeholders with your paths and quote paths containing spaces.

## Render a project

Use the root of a registered Builder project. If its recorded root differs from its
actual folder, resolve the identity first. [Project identity](../INSTALL.md#5-give-existing-projects-an-identity-every-update)

```text
<python> <tracker>/trail.py --host <host key> render <project folder>
```

Open `~/.builder/kit-hub.html` in your browser. The tracker keeps a separate snapshot
per project folder in `~/.builder/kit-hub/` and rebuilds the hub from those snapshots.
Run the command again when records or deliverables change. Rendering changes no records;
`init` adds the project to the projects list when the list has no entry for its folder,
and so does the session-start hook. The hub shows each
project in the projects list: when the hub is built or opened, a listed project without a
snapshot is rendered first. The tracker can write
deliverable previews under `artifacts/.dashboard/` and task history to
`artifacts/task-history.md`.

Generated files can contain local paths, project notes, deliverables and usage figures.
Review their contents before sharing them.

### Task rules warnings

The Plans view marks a task closed without a passed review when the project uses
acceptance or review lines. The render also checks for Claude Code helper transcripts
whose brief lacks a task. Other assistants' helper logs do not feed that warning.

Run `<python> <tracker>/trail.py check <project folder>` to check without rendering.
It also reports tasks in progress or review that lack an acceptance line. It exits
with 0 for no problems, 3 for problems and 1 if it cannot check the project.

## Token counts

The tracker reads usage from local logs. Each row shows the source it can read.
Use **Settings**, **Data and privacy** to choose which assistant logs to read or
to clear cached totals.

**Keep chats** there sets Claude Code's `cleanupPeriodDays`: each time Claude Code starts,
it deletes chats older than that many days, and their token counts go with them. The hub
saves the number when you press Enter or leave the field. A number below 30, Claude
Code's own default, is saved only after you confirm it in place.

| Assistant | Logs read for token counts |
|---|---|
| Claude Code | Session and helper transcripts in `~/.claude/projects/` or the configured equivalent. The tracker also reads earlier kit usage logs. |
| Codex | Session logs in `~/.codex/sessions/` or the configured equivalent. Older compressed logs require Python 3.14 or later. |
| Antigravity | Logs from `agy` in `~/.gemini/antigravity-cli/`. The app's conversations are outside these counts. |
| Grok Build | Terminal sessions in `~/.grok/sessions/` or the configured equivalent. This reader covers the terminal log format. |

The tracker keeps a cache so it can count new or updated logs on later renders and
retain totals from logs the assistant has deleted. Plan usage windows appear only
when a current reading is available. Codex stores readings in its local logs.
Claude Code needs the [optional status line](#optional-claude-code-automation).
The hub estimates cost from usage data where it has enough information.

### Work ledger

A project's **Ledger** shows sessions, roles, tokens, estimated cost, tool uses
and a work log where the records provide them. It ties work to a task through the
helper's brief or report, an orchestrator checkpoint, or another task reference in
the logs or project records. In Codex it can use the helper's report or task name
when the brief is absent from the log.

A plan adds up its tasks. The project includes that work and any work the tracker
could not tie to a task. Filter the ledger by plan, task, assistant or role.

## Settings

Open settings with the gear at the top right. While they are open, the header reads
**Kit hub | Settings** and the gear becomes an X; the X or Escape returns to the page
you came from, and the logo goes home. Use the shortcut or `serve` to save
changes to files. In the file view, controls that require writing are disabled.
View controls can still change how the page looks in your browser.

| Page | What you can do |
|---|---|
| Instructions | Set your name, role and tone under **User personalisation**. Inspect and edit the installed instructions or add a paragraph of your own. |
| Skills | Inspect, edit and add skills. |
| Hooks | Review the kit's automatic checks, turn one off or restore the original. The editor accepts the installed kit commands for those events. |
| Decisions | Set the [review and compaction counts](#decision-ledger). |
| Appearance | Set the name, logo, symbol, theme and display preferences. [Themes](#themes) |
| Assistants | Enable or disable kit support for an assistant and set its plan, helper mode and role models. |
| Kit setup | See what is installed, review changes to installed texts, and check or apply an installer plan. |
| Language | Set the language of your assistant's replies and the hub, and the initial records language for new projects. |
| Dashboard | Set the default date window, visible columns, sort order and which projects to show. The hub remembers its last view. |
| Projects | Review the optional projects list, each project by its name with its id and folder below, and choose which projects to show. |
| Data and privacy | Choose which logs to read, clear the token cache and set Claude Code's chat retention. |
| Send feedback | Open the kit's GitHub Discussions and its categories. [Send feedback](#send-feedback) |
| About | See the kit version and settings files, or stop the local service. |

### Kit texts, change notices and Kit setup

Instructions, Skills and Hooks list the installed texts by assistant, role, origin, priority
and estimated size. Use the role filter or sort the columns. Open a row to compare each
assistant's copy with the kit version. An edit can update matching copies, and you can
restore the kit text for a single assistant. Confirm edits to instructions that guard where
the assistant works, when it writes, how replies open or how it reviews tasks.

When the installer finds an outside edit to a kit text, the gear and **Kit setup** show
the number of changes to review. Open the change to see the saved version, the kit's
original and the differences. You choose to keep the changed text or restore either
version. [What the installer checks and how repair works](../INSTALL.md#after-the-install-the-checks-and-the-users-changes)

**Kit setup** also lists the installed version, rules, skills, roles, hooks and languages
where available. If there is a plan, review its choices and differences before using
**Update the kit files** or **Check the setup**. The first runs the installer with
the approved choices. The second runs file verification.

### Assistants on and off, and each instruction side by side

The kit can check where an assistant is installed and ask you to point to it when
it cannot find it. Review any conflicts when turning it on. Grok Build has **Desktop**
and **Terminal** switches on the same tab. Model choices are preferences, so the
assistant checks which models the current session can use.
[What turning an assistant on or off does](../INSTALL.md#turn-one-assistant-on-or-off)

### Themes

Under **Appearance**, edit the logo to choose an image, a bundled symbol or the
kit logo. The photo editor can crop and resize large pictures. You can set a
symbol's colour and choose whether to show the hub's name, its logo, or both.

The theme selector includes **Default**, **High contrast** and themes you create.
Use **Adjust the theme** to search and edit the named values that set colours,
fonts, spacing and other details. Settings that save to a custom theme stay in
`~/.builder/themes/`. [Theme files and commands](THEMING.md)

### Send feedback

The header's **Feedback** button and this page open the kit's
[GitHub Discussions](https://github.com/bakibektas/builder-kit/discussions) in a new
window, where you post questions, problems and ideas yourself. Posts there are public;
the page lists what to leave out and shows the kit version and operating system for you
to copy. The hub sends nothing.

### Open the hub with the settings service

```text
<python> <tracker>/trail.py --host <host key> serve
```

The service listens on your computer at `127.0.0.1` and opens the hub in its own window,
without address bar or tabs, with Microsoft Edge or Google Chrome when one is installed,
or else as a tab in your default browser. Any current browser shows the hub: Safari,
Chrome, Edge or Firefox.
A local launcher starts the authenticated browser session. Its key works once.
The service requires that session to serve the hub and checks the origin on writes.
Another browser, or the same one after the service restarted, gets a page in the hub's
language that asks you to use the shortcut again, or, when there is no shortcut, to ask your
assistant to open the Kit hub.
It refuses a conflicting write when a record changed since the page read it.
While the page is open and visible, it asks the service every few seconds, and when you
come back to its tab, whether a file it shows changed: the projects list, a project's
records, the settings or the kit's texts. On a change it fetches the fresh content once and
updates only what changed, in place, without reloading: open sections, tabs, sort, scroll
and typed text stay, and a part you are editing updates when you finish. After a kit update
it offers a reload instead.
Use **Stop the service** in **About** or press Ctrl+C in the terminal to stop it.
Use `--no-open` to print the launcher path if you want to open it yourself.

## Desktop shortcut

Ask your assistant to make the shortcut, or run:

```text
<python> <tracker>/trail.py --host <host key> shortcut
```

It creates **Kit hub.lnk** on Windows, **Kit hub.app** on macOS, or
**kit-hub.desktop** on Linux, each with the kit's logo as its icon. Opening it runs the
service so the hub can save. On macOS, if the system tools that make the icon fail, the
shortcut keeps the system's default icon and works the same.

On macOS the app is named Kit hub in Privacy & Security, keeps the same identifier each
time it is made, and tells macOS in one sentence why it asks for your Documents, Desktop or
Downloads folder or a network or removable drive: it reads the kit's records in your
project folders to show them. The command then signs the app again on your computer, with
no developer identity, because macOS may refuse to open an app changed after it was signed.
When the signing tool is missing or refuses, the shortcut is kept as made.

The shortcut does not start the tracker directly. It runs the launcher,
`~/.builder/kit-hub-launch.py`, a small file that only you can read and change. The
launcher names the tracker to start and the assistant it belongs to, and starts that
tracker's `serve` from the tracker's own folder. The tracker lives in a folder named after
its version, so a new version means a new folder. Every install and update points the
launcher at the tracker it installed, so the same shortcut opens the new hub without being
changed. The shortcut command points the launcher at its own tracker, and
`trail.py --host <host key> launcher` does only that.

If the tracker the launcher names is missing, the launcher shows a short message (a window
on Windows and macOS, a notice on Linux when the system has a tool for one) that asks you to
have your assistant update the kit or make the shortcut again.

A shortcut the command made before is replaced where it is, on the desktop or among your
apps. An update leaves a shortcut that already starts the launcher as it is and only points
the launcher at the new tracker, so a permission you gave the shortcut, such as a macOS
privacy setting, stays. A shortcut made by kit 3.0.0 starts the 3.0.0 tracker directly. An
update replaces it where it is, and also puts the launcher in place of the 3.0.0 tracker's
`trail.py`, passing on what the shortcut asks for. So a 3.0.0 shortcut the update cannot
reach opens the current hub too.

When the desktop cannot take the shortcut, the command puts it where the system lists
your apps and says why:

| System | Where it goes instead | How to open it |
|---|---|---|
| Windows | The Start menu's Programs folder | Kit hub in the Start menu |
| macOS | `Applications` in your home folder | Launchpad, Spotlight, or drag it to the desktop or the Dock |
| Linux | `~/.local/share/applications` | Kit hub in the applications menu |

On macOS the desktop is private to the apps you allowed in System Settings > Privacy &
Security > Files and Folders. Allow the app the command ran in and run it again to put the
shortcut on the desktop. With `--keep-desktop`, a desktop the system refuses gets nothing
and the command exits with 3, so the person can allow it before the next try; the installer
works this way.

The command exits with 0 when the shortcut is on the desktop, 2 when it went to the apps
folder, 3 as just described, and 1 when none could be made; then it prints the `serve`
command to use instead.
Add `--check` to change nothing and print where the shortcut is: it exits with 0 when it
finds one and 1 when it does not.

## Optional Claude Code automation

Claude Code can collect usage and refresh the hub with its tracker hooks. The
optional status line supplies the plan usage reading. The examples below are for
a system Python and the default tracker path. Use the interpreter and path in your
install plan. Merge only the entries you want into `settings.json`, with a backup
first. Keep existing settings and hooks. The `Stop` command writes usage and refreshes
the hub when it is on. The notify hooks pass a reminder about hub answers to Claude
Code. Use the kit's [role and task hooks](../INSTALL.md#roles-and-hooks) for task checks.

```json
{
  "hooks": {
    "Stop": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.1/trail.py\" stop", "timeout": 30}]}],
    "SubagentStop": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.1/trail.py\" subagent", "timeout": 30}]}],
    "PostToolUse": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.1/trail.py\" notify", "timeout": 10}]}],
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.1/trail.py\" notify", "timeout": 10}]}]
  },
  "statusLine": {"type": "command", "command": "python3 \"$HOME/.claude/builder-kit/tracker-3.0.1/trail.py\" statusline"}
}
```

On Windows, use absolute paths for both the Python executable and the script, with
escaped double quotes around paths. Verify the settings JSON, then run a test turn
in Claude Code in a registered project and check for a new usage-log entry.

## Upgrade or remove

Use the [installer](../INSTALL.md#3-updates) to update the tracker. If you have added
the Claude Code automation above by hand, update its paths or remove its entries
before removing the old tracker directory. Keep `artifacts/usage-log.jsonl` if you
want historical usage.

Version 3 writes a shared hub in place of the old `trail-map.html` and
`dashboard.html` previews. Render a project to add it to the hub. You can remove
those old previews after you have kept anything you want from them. To remove the
hub itself, remove its shortcut, `~/.builder/kit-hub.html` and the generated
snapshots in `~/.builder/kit-hub/`. Keep the project records and any settings you
want to use again.
