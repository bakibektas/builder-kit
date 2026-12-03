# Using the Builder Kit

Open the folder that holds your project and start a chat in the assistant you set up. Tell it what you want to do in that folder. The assistant runs the starting, saving and review routines itself. [Installing the kit](INSTALL-GUIDE.md) · [The assistant's working rules](../PROTOCOL.md)

## Contents

- [Set up a project](#set-up-a-project)
- [A working session](#a-working-session)
- [Orchestrator mode with helpers](#orchestrator-mode-with-helpers)
- [Decision reviews and tidy records](#decision-reviews-and-tidy-records)
- [The kit hub](#the-kit-hub)
- [Updating the kit](#updating-the-kit)
- [Customising instructions and skills](#customising-instructions-and-skills)
- [Turning an assistant off](#turning-an-assistant-off)

## Set up a project

Open a fresh chat in a folder without a status record and make a specific request, even if you only want a plan. The assistant adds the five project records, reports which files it created and continues with your request. It keeps existing files. If you named the project during installation, that setup can also add project instructions and a folder for deliverables.

![A project folder with five records in docs and a separate artifacts folder for deliverables.](images/project-folders.svg)

*The records stay with your work so a fresh chat in the folder can pick it up.*

### The project records

These are the English file names. You can open a `.md` file in a text editor. If a project uses another records language, it can have different folder names, file names and headings.

| Record | What it holds | When the assistant reads it |
|---|---|---|
| `docs/STATUS.md` | Project identity, current focus, plans, tasks and the next step | At the start of a chat |
| `docs/JOURNAL.md` | Checkpoints and reviews, newest first | The latest entry at the start |
| `docs/DECISIONS.md` | Important choices and reasons, open questions and decision reviews | Before the first edit |
| `docs/LESSONS.md` | What worked and what to do next time | Before the first edit |
| `docs/RESEARCH.md` | Findings, sources, dates checked and remaining uncertainty | Search before doing new research |

Finished deliverables go in `artifacts/` with a date and title. Archives beside the records keep older entries word for word. Instructions that apply to this project belong in its `AGENTS.md`. A project set up with the installer for Claude Code also gets a `CLAUDE.md` that points to it.

### Bring in an existing project

| What the assistant finds | What you do |
|---|---|
| Project files and no status record | Give your first request in a fresh chat. The assistant adds the records beside your existing files. |
| Records that identify this folder | Check the project name and path it reports. Give it a new task or ask it to pick up the recorded next step. |
| A status record with no project identity | Choose whether the assistant should add the identity or stop. |
| A chat or record pointing to another folder | Read both paths. Choose whether to start fresh, switch back or identify a move or copy, as the question asks. |
| Older records that already identify the project | Review the separate plan to move them to the current format. You can keep working with the earlier records. |

![The assistant compares the current project folder, the folder from earlier chat messages and the root in the status record.](images/location-check.svg)

*The folder check runs at each start and resume before the assistant changes files.*

The installer moves older records one project at a time. It shows what it would change and what it could not convert. If you approve, it archives the original records word for word and commits them first where Git is available. If two projects look like copies, identify the original before approving a move. [Exact project migration steps](../INSTALL.md)

## A working session

A session is one chat. A checkpoint is a saved record of progress and the exact next step. Say you ask for a printable weekly schedule. Here is how that request moves from the first message to a saved handoff.

![A working session moves through start, task, work, review, done and session end, with checkpoints before reports.](images/session-flow.svg)

*A checkpoint records progress before the assistant reports it.*

### Session start

The assistant checks the folder and reads the status record and latest journal entry. It reports the project, the last checkpoint, any blockers and the next step. A specific request, such as the schedule, can take priority over the step in the notes. If you say only **Keep going** and the next step is unclear, the assistant names the recorded step and asks what you want.

The assistant signs its records with a two-word name. In orchestrator mode, where the main assistant leads the work, replies open with that name and `[O]`. In solo mode, they open with its name alone. If the opening is missing, ask which instructions loaded. [Check your assistant](INSTALL-GUIDE.md#check-that-it-worked)

### Tasks and acceptance checks

The assistant writes the goal as a plan and puts the task under that plan. It names who owns the task and writes at least one `Accept:` line before work begins. If the check misses what you meant, correct it while it is still easy to change.

```text
Accept: All seven days appear on one printed page.
```

Before the first change, the assistant reads decisions and lessons and says which entry applies, or that no recorded lesson applies. If you correct the assistant during the task, it records the lesson at its next checkpoint.

### Decisions and questions

The assistant records a choice that can change the outcome while the work is still in view. It writes the reason and gives the decision a permanent number. Decisions you approve together also get a number. A direction you give on your own is recorded as your ruling.

When the assistant needs you to choose, it records an open question with a permanent number, lettered options and a recommendation. You can answer with the label alone, such as `Q-3-B`, in this chat or a later one. The question reappears until you answer. You can also answer on the kit hub.

![The Questions tab shows an open shopping-list question with a reason, a comment box and three lettered choices.](images/hub-questions.webp)

*The Questions tab gives you a place to choose an option and add a comment.*

### Reviews

When the work looks finished, the assistant moves the task to review. Where your app and settings allow, a separate reviewer checks the work. Codex starts one only if you ask it to delegate. If the assistant reviews its own work, it says so.

For the schedule, the reviewer can open the print preview to see whether all seven days fit. It records the evidence for each check in the journal. A pass records the reviewer's name and date and lets the assistant mark the task done. If a check fails, the task goes back for work and the findings become the next step. [Review rules](../PROTOCOL.md)

### Checkpoints

Before reporting a finished task, a change or a stop, the assistant updates the status and adds a journal entry. It verifies both and ends its reply with `checkpoint saved` in English. During longer work it also saves after an edit that changes behaviour. It makes a local Git commit, a saved version of the changed files, where Git and permissions allow. If the commit is blocked, it reports what saved and what stayed uncommitted.

A later chat can read the last saved checkpoint. If the assistant shortens a long conversation while it is still working, it checks the folder again and reads the checkpoint before resuming.

If you open a side task before finishing another, the assistant writes the chain and the way back in the status record. It shows that chain at the end of replies while the side task is open. If you raise something for later, it parks the idea until you ask to start it.

### Session end

When you wrap up, the assistant checks what it saved, records deliverables and lessons, and updates only its own tasks. It closes tasks whose reviews passed, keeps tasks awaiting review in review, records why work is blocked and leaves an exact next step for unfinished work. Its final handoff says what it delivered, what it checked and what remains.

## Orchestrator mode with helpers

The orchestrator can hand off a routine task when its result and checks are clear, it can run separately from other work, and your app can start a helper. You can say **Work solo** to keep the work with one assistant. The assistant also works in your chat when a short job would take more effort to hand off.

1. The orchestrator records the task and its acceptance checks.
2. It gives the helper a short brief with the result, the files the helper may change and the earlier choices and lessons that apply.
3. Where the app allows it, the helper starts in a fresh conversation, follows the brief and returns a short report.
4. The orchestrator inspects the result and checks the important claims before reporting to you.

In Codex, ask for delegation when you want a helper. In other assistants, availability depends on what the app or session can launch. You can change the usual helper mode and the models for each role under **Settings**, then **Assistants**, or ask the assistant to help update those preferences.

## Decision reviews and tidy records

The assistant reviews the oldest due batch of numbered decisions against the original task and evidence. A blind review adds a fresh reviewer who sees the decisions and evidence without the original reasons. If that reviewer cannot start, the assistant leaves the review pending or asks you to approve another approach. The review does not give the assistant permission to change what you agreed.

Tidying the records, also called **compaction**, keeps a short account of what applies today. Before the assistant shortens or replaces an entry, it copies the original into a decision or lesson archive. Decision and question numbers stay. If two of your rulings conflict, it asks you which one to follow.

![The assistant copies original decisions and lessons to an archive and keeps a concise account in the active note.](images/compaction.svg)

*The archive keeps the original words. The active note shows what applies today.*

The decision and lesson counts both start at ten. A finished decision review, a record over 1,000 lines or a **Compact** request from the hub can also prompt tidying. Under **Settings**, then **Decisions**, set each count from 3 to 50 and choose the kind of reviewer. [Exact decision rules](../PROTOCOL.md)

![Decisions settings showing separate counts for decision reviews and lesson compaction and a choice of reviewer.](images/decision-settings.webp)

*Choose who reviews decisions and how often the assistant reviews decisions or tidies lessons.*

## The kit hub

The kit hub is on by default. Open it from the **Kit hub** desktop shortcut to save an answer or change a setting; opened that way, the page updates itself in place when records or settings change, without reloading or closing what you opened. The shortcut opens the hub in its own window with Microsoft Edge or Google Chrome when one is installed, or else as a tab in your default browser; any current browser works (Safari, Chrome, Edge, Firefox). Otherwise ask the assistant to add a project or refresh it after the records change. A saved copy of the page carries a banner and opens for reading.

### Home

Home shows which projects have open tasks and questions. Select a time window to see recent activity, or sort projects by a column. Use the search box or press `/` to search across projects. Search from inside a project stays within its records.

The chart counts tokens, the units assistants use to count text, from the local logs it can read. For Antigravity and Grok Build, those counts come from terminal logs. Use **Settings**, then **Data and privacy**, to choose the logs the hub reads.

### Project pages

| Tab | What you can do |
|---|---|
| Plans | Open a task to see its owner, acceptance checks and review findings. |
| Questions | Answer a question from the desktop shortcut. **Undo answer** reopens it. |
| Decisions | Read choices and their reasons. **Ledger** within Decisions shows progress through review batches. |
| Lessons | Look up current and archived advice. **Compact** on Decisions or Lessons adds a task for the assistant to do. |
| Research and Journal | Read findings with their sources or follow what happened in a particular chat. |
| Ledger | See work activity by task or plan, with usage and cost estimates where the records allow. |
| Files | Find deliverables and preview supported files in the writable hub. |

![The Plans tab for the invented Weeknight meals project shows the next action above a plan with two tasks.](images/hub-plans.webp)

*The Plans tab puts the next action above the project's plans.*

![The Decisions tab for the invented Weeknight meals project shows a decision to plan seven dinners and the reason beside it.](images/hub-decisions.webp)

*The Decisions tab shows what the project chose and why.*

When you answer in the hub, it saves the answer to the project's decisions record and to a separate file in the kit's home folder. The assistant checks that separate file before treating the answer as yours. [How hub answers are checked](../PROTOCOL.md)

### Settings

Open the gear at the top right. The header then reads **Kit hub | Settings**, and the gear becomes an X: select it, or press Escape, to go back to the page you opened Settings from. The browser's Back button works too, and the logo or product name always goes to home. While Settings is open, the search box searches the settings by name, help text or value. When a setting is saved, a green **Saved** note shows beside it for about four seconds.

Under **Language** you can set the language for replies and the hub, and choose a default records language for new projects. To change one existing project, open **Project settings** in that project. The assistant translates and renames its current records at the next session and keeps the archives word for word.

| Page | What you can do |
|---|---|
| Appearance | Change the hub's name, logo, theme or colours. |
| Dashboard and Projects | Choose the default time window, columns and projects to show. |
| Assistants | Set helper mode and role models or turn kit support on or off. |
| Instructions, Skills and Hooks | Edit instructions and routines or manage automatic checks. |
| Decisions | Change the decision review and lesson compaction counts. |
| Kit setup | See what is installed, check changes and review the installer plan. |
| Send feedback | Find the links to the kit's [GitHub Discussions](https://github.com/bakibektas/builder-kit/discussions), where you post questions, problems and ideas yourself. Posts there are public. |

## Updating the kit

Ask the assistant to **Update the Builder protocol**. It fetches the current kit, reuses your saved choices and asks for anything it still needs. It shows the update plan and waits for your approval before applying and checking the files. If the kit text and your edits overlap, the plan gives you a choice. It keeps paragraphs you added. If you translated the setup into your own words, it recommends keeping your version. [Exact update steps](../INSTALL.md)

## Customising instructions and skills

- Under **Settings**, then **Instructions**, set your name, role and tone. Add your own paragraph or open a kit instruction to edit it. Check which assistants the edit will affect before you save.
- Open **Skills** to read, add or edit routines. Open **Hooks** to manage automatic checks your assistant supports.
- Put rules for a single project in its own instructions. Ask the assistant to add them when they become part of the way you work.

![Instructions settings show the fields for name, role and tone above a list of installed instructions.](images/hub-instructions.webp)

*Set the reply style above the list of instructions.*

If you edit a kit text outside the hub, **Kit setup** can show the difference. You can accept your text, restore the last version you approved or restore the kit's version. A restore keeps a backup first. [How the installer checks its files](../INSTALL.md)

## Turning an assistant off

From the desktop shortcut, open **Settings**, then **Assistants**. Select the assistant, turn kit support off and confirm. Grok Build has separate **Desktop** and **Terminal** switches. You can also ask the assistant to turn off kit support for you.

The kit backs up each file it changes, removes its instructions and automatic checks for that assistant, and keeps your own settings, paragraphs and project records. A shared skills folder stays while another enabled assistant uses it. Turning the kit back on restores your saved customisations and shows you any choices before applying changes. [Exact on and off steps](../INSTALL.md)
