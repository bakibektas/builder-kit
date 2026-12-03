# Version history

What changed in each release, and why. Newest first.

## 3.0.1 (2026-12-03)

- Feedback goes to the kit's [GitHub Discussions](https://github.com/bakibektas/builder-kit/discussions): the hub's Send feedback page and the send-feedback skill point there. The email form and its screenshot folder are gone.
- The install makes the Kit hub shortcut when you ask for it, `verify` checks it, and it goes where your system lists apps when the desktop refuses it.
- The shortcut starts a small launcher that every install and update points at the current hub, so it keeps working after updates. A 3.0.0 shortcut hands over to the new hub by itself.
- The shortcut opens the hub in its own window with Edge or Chrome when one is installed, shows the kit's logo, and on a Mac asks properly for folder access, listed as Kit hub.
- Every project on the projects list shows in the hub. Setting up the kit in a project, or starting a chat there, adds it; a project the hub may not read, or with records in an older form, is listed with a note saying what to do.
- The hub updates itself in place when files change, keeping what you have open and what you are typing.
- Settings opens as a view: "Kit hub | Settings" in the header, an X that returns to where you were, its own search, saved notes that fade, and info popups on top.
- A Keep chats value below 30 days is saved only after you confirm it, since Claude Code then deletes older chats.
- A browser without the hub's sign-in sees a short page in your language explaining why.
- The hub's wording is plainer and fully translated, long words and narrow windows no longer cut text, and future dates show as dates.
- Safety: project upgrades refuse links that lead outside the project; on Windows, Git and PowerShell never run from the current folder; the file preview refuses network paths; one slow connection can no longer stall the hub.
- Fixes: each hub backup keeps its own file; a language or plan change made in the hub survives the next update; turning an assistant on rolls back fully when a step fails; turning one off without an answers file keeps your setup.
- The Grok Build desktop plugin keeps only its rule in `rules/`; an update moves the rest.

## 3.0.0 (2026-11-25)

- Added Antigravity support for the desktop app and optional `agy` command, so either can use the same kit setup.
- Added Grok Build support for the `grok` command and a local plugin for the desktop app, with separate switches for the two. [Installation targets](INSTALL.md#1-establish-the-target)
- Added a user-wide installer that shows exact changes, asks about conflicts, and backs up files before applying the plan.
- Added upgrades from 1.4 onward and separate plans for older project records, so projects can move to the current format with their original notes archived.
- Added checks and repair choices for changes to installed kit texts, so the owner can decide which version to keep. [Installation and updates](INSTALL.md)
- Required plans, task owners, written acceptance checks and a passed review before closing a task, so another person or assistant can check the result.
- Added focused role instructions, optional role files and hooks, and model settings for each assistant. A helper can start with a bounded brief where the host permits it. [Roles and hooks](INSTALL.md#roles-and-hooks)
- Installed a starter template so assistants can set up project records from the same files.
- Added a choice of languages for replies and project records, plus a routine to rename and translate existing records. Hub labels live in `languages/interface/` so assistants can read just the record vocabulary and reply phrases.
- Added local Git commits at checkpoints where the assistant has Git and write access, so the user can recover earlier work.
- Gave project questions permanent numbers and lettered options, so a reply can refer to an earlier question.
- Replaced separate project and assistant overviews with one optional local hub to browse projects and search their notes. Its write-enabled view saves answers and queues work for the assistant.
- Added a work ledger that links activity to tasks where the logs or records support it. Added usage window readings for Codex and for Claude Code with the optional status line.
- Added hub settings for personal preferences, instructions, skills, hooks, assistant plans and role models. Kit setup shows installed files and lets the owner apply or verify a plan.
- Added logo, symbol and theme controls to let the owner personalise the hub. [Hub settings](tracker/README.md#settings)
- Added decision IDs, area tags, and configurable batch reviews to revisit material choices. The hub also sets when to compact lessons.
- Added automatic compaction tasks that check user rulings for conflicts and keep the original entries in archives.
- Added a feedback skill and a hub form to prepare bug reports, requests and questions for the kit. [Feedback](README.md#feedback)
- Bundled Python for Windows x64 and both Mac architectures, so the installer and hub can run without a separate Python setup.
- Moved the optional projects list into its own folder so the kit can grant access to that folder alone.
- Added project handoff notes and explicit source references to preserve where work and evidence came from.
- Hardened install and settings changes with backups and rollback for failed writes, and made the write-enabled hub require a local launcher session.
- Clarified that content read from project records and other files is evidence, while authority comes from the user's instructions.
- Added optional full project audits, job-search research and a per-project design guide.

## 2.3.1 (2026-10-03)

Three fixes from the first reports on 2.3.0.

- **Several chats in one project.** The trail and the parked line now carry the name of
  the session that wrote them. Before it saves, the assistant reads the status note again
  and changes only its own lines, so two chats working in one project can tell their notes
  apart.
- **Long lessons and decisions.** A lessons or decisions note of more than about 1,000
  lines is no longer read whole before the first change: the assistant reads the top and
  searches the rest for the task at hand. Nothing is trimmed or moved.
- **A translated setup is left alone.** If you have put the kit into your own language, an
  update stops and says so. It offers a list of what changed, and replaces your version
  only if you say so.


## 2.3.0 (2026-10-02)

- **Lessons are read before the first change.** Before it edits anything in a session, the
  assistant reads the project's lessons and decisions and says which one applies. Writing
  a correction down was not enough: it also has to be read before the next change.
- **Saving before every report.** It updates the status and the journal before it tells
  you a task is done or stops, and ends that reply with `checkpoint saved`. A correction
  you gave is written to the lessons in the same step, so a chat that closes or crashes
  right afterwards has already kept it.
- **Less to read at the start.** The instructions and the note templates the assistant
  reads at the start of every chat are shorter. Nothing it is told to do was removed:
  explanation was cut, and rules that were written in two places are now written once.
- **The way back.** When one task opens inside another, the assistant keeps the chain in
  the status note and shows it at the end of each reply until you are back on the main
  job. An idea that is not for now is parked, not started. Proposed by Cevdet Canver, who
  uses the kit daily, after two days of side tasks inside side tasks.
- **One list of your projects.** If you say yes at install, the assistant keeps one list
  of your projects: where each lives, what it is about, which other projects it works
  with, and where it stands. An assistant working in one project can then see what is
  happening in the others, when you ask and often by itself when the work calls for it.
  The list sits in a small folder of its own and needs one permission, for that folder
  only, which you see before it is written.
- **Where the kit works, said plainly.** The README and the install page now name the
  places where the kit runs (Claude Code, Codex) and where it cannot (a chat window, a
  browser, a phone app), with a one-question check you can do before installing.
- **Known limit.** These are instructions, not enforcement. The smallest models still
  fall short in three places: in a brand new folder they may create four of the five note
  files; when a chat is cut off right after a correction they may note it in the journal
  and not in the lessons; and they do not keep the trail or add a project to the list,
  though they read the list when asked.


## 2.2.0 (2026-09-17)

- **New front page.** The README was rewritten for newcomers: definition and key features
  first, install and FAQ at the bottom.
- **Automatic start.** The assistant starts as a Builder by itself and sets up a fresh
  folder without a command, because people kept forgetting the command.
- **Automatic checkpoints.** It saves when a task finishes and while one is in flight, so
  nobody has to remember to end a session.
- **Install and update by asking.** You ask your assistant to learn about the kit, it
  explains what it would do, and nothing is written before your yes. No download.
- **Orchestrator mode by default.** Every reply opens with `<Codename> [O]`, and routine
  legwork goes to helpers on smaller models where the assistant offers them. This saves
  the big model's tokens and keeps its context clean. Working solo is one setup question.
- **Browser and phone version.** The install offers a short personalised text to paste
  into the assistant you use there.
- **Known limit.** These are instructions, not enforcement. The smallest models still miss
  the project identity question in a project the update has never seen.

## 2.1.1 (2026-09-17)

- **Stricter folder question.** A vague reply such as "yeah go on" is no longer taken as
  an answer, and "continue" is never permission to edit files in a folder the kit has not
  registered. Testing on small models showed they guessed for the user.
- **Identity for existing projects.** Every update now adds the `## Project` block to the
  projects you point it at, asking once first. Small models stop reliably only when a
  project's own records say where it lives.
- **Copies ask at first use.** A copied project keeps the original's identity, so the
  first session in the copy asks whether the project moved or was copied.
- **Known limit.** On the smallest models the check is unreliable in a project the update
  never saw. Keep your work under version control.

## 2.1.0 (2026-09-17)

- **Location check.** At every start and resume the assistant compares the folder it is
  in with the folder the conversation and the project records belong to. If they differ,
  it stops and asks. Before this, an old chat continued inside a copied project could work
  on the wrong files.
- **Write gate.** Tasks and records are written only in a registered project, one whose
  STATUS names that folder in a `## Project` block. Elsewhere the assistant asks first.

## 2.0.1 (2026-09-14)

- Simplified the documentation and skills.
- Clarified preferred names, installation scope, project records and checks.

## 2.0 (2026-09-14)

- **One shared protocol** for Claude Code and OpenAI Codex, with separate instruction files
  for each and the same five project records.
- **Codex support:** installation, skill discovery, override checks and upgrade
  instructions.
- Added task ownership, verified checkpoints and guidance for choosing available models.
- Corrected the Git commit instructions.

## 1.x

- **1.5** (2026-09-02): a session role label in the greeting.
- **1.4** (2026-08-24): a greeting that shows the instructions loaded, and installation
  through an imported instruction file.
- **1.3** (2026-08-19): artifacts folder, lesson archives and the checkpoint routine.
- **1.2** (2026-08-18): the research record.
- **1.1**: installation driven by the assistant.
- **1.0**: initial release.
