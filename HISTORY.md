# Version history

What changed in each release, and why. Newest first.

## 3.0.1 (2026-12-03)

- Feedback goes to the kit's [GitHub Discussions](https://github.com/bakibektas/builder-kit/discussions). The hub's Feedback button opens it, and the send-feedback skill helps you write a post that you post yourself. The email form, its screenshot folder and the feedback address are gone: a mailbox of private emails and screenshots was the maintainer's to protect, and the address could be imitated.
- The Kit hub shortcut is now an install answer that `apply` carries out and `verify` checks. When the desktop refuses it, the shortcut goes where the system lists your apps, with the reason. Before, the assistant had only been told to offer it, so a shortcut the user asked for could be missing. [Desktop shortcut](tracker/README.md#desktop-shortcut)
- The Kit hub shortcut opens the current hub after every update. It runs a small launcher, `~/.builder/kit-hub-launch.py`, which each install and update points at the tracker it installed, so an update does not need to reach the shortcut. An update replaces a 3.0.0 shortcut where it is, and puts a hand-over in place of the 3.0.0 tracker's program, so a 3.0.0 shortcut the installer may not reach, such as one on a Mac Desktop, opens the current hub too. The 3.0.0 shortcut named the tracker folder of its own version and kept opening that hub. [Desktop shortcut](tracker/README.md#desktop-shortcut)
- The hub shows every project in the projects list, and install, update, `migrate`, `init` and the session-start hook add registered projects missing from the list. A project set up before the hub had not shown. Setting the kit up again in such a project lists it with its own id and description; the installer reads no assistant conversations to find projects.
- Upgrading or setting up a project refuses when its folder, its `docs` folder or a record, archive or template target is a link, and names the link. Following it could read a file from outside the project or write outside it.
- On Windows the installer and the tracker no longer run a `git` or `powershell` program placed in the current folder; Git is called by its full path.
- Turning an assistant back on from the hub puts every file back as it was when any step fails, as it promises.
- Turning an assistant off or recording its location when the answers file is missing starts from the installed answers, so the next On is not refused for missing setup answers.
- The setup question about keeping Claude Code chats says that `yes` keeps an existing setting and sets 365 days only when none is set.
- The Grok Build desktop plugin keeps only `builder-kit.mdc` in `rules/` and its support files in `builder/`, as the app treats every Markdown file under `rules/` as a rule and showed about 50 extra rules. An update moves the files of a 3.0.0 install.
- The hub opened from its shortcut updates itself in place when records, settings or kit texts change on disk, without reloading the page, so open sections, tabs, sort, scroll position, typed text and open confirmations stay. A reload had closed them, and a part being edited now waits until the edit ends. After a kit update the hub offers a reload instead of taking one.
- A Keep chats number below 30 days is saved only after the user confirms it, on Enter or on leaving the field. Claude Code deletes older chats the next time it starts, so a slip of the keyboard could delete chat history.
- Each file the hub changes or deletes keeps its own backup. Two own skills, or two themes, changed in one hub session had shared one backup name, so the first original was lost. Deleting a theme now backs it up first.
- Changing the hub's language keeps the records language you see. The next update had moved the records to the new language as well.
- A plan or helpers choice made in the hub stays after an update when the answers file names the assistant by a short name, such as `Claude`.
- The hub's file preview checks that an address lies inside a registered project before it touches the disk, and refuses network addresses. On Windows, testing such an address could send the user's sign-in details to another computer.
- One slow connection no longer holds the hub: each request runs on its own.
- The session-start model check repeats the Orchestrator setting only when it names a model, since the setting comes from a project's instruction file.
- The desktop shortcut shows the kit's logo on Windows, macOS and Linux, instead of the system's default icon.
- The shortcut opens the hub in its own window, without address bar or tabs, with Microsoft Edge or Google Chrome when one is installed, and otherwise in the default browser. A browser without the hub's sign-in gets a page in the hub's language saying why, instead of a line of code.
- The hub lists a project whose folder the system does not let it read, as macOS does with Documents until you allow the Kit hub, with a note saying what to do and the view it saved last, and shows the project by itself once allowed. It had left such a project out without a word. A project with records in an older form is listed with a note too, each chat that starts or ends in a project saves its view for the hub, the macOS shortcut says why it asks for these folders and shows as Kit hub in the privacy settings, and an empty hub says in plain words how to add a project. [Projects the hub cannot read](tracker/README.md#projects-the-hub-cannot-read)
- Settings is a view of the hub: the header reads "Kit hub | Settings" in place of the page's heading and back link, the gear becomes an X that (like Escape) returns to the page and scroll position Settings was opened from, the logo always goes home, and the search box searches the settings while they are open. A green "Saved" note fades after about four seconds, and info popups open on top so the Settings panel no longer cuts them.
- The hub's wording is plainer and fully translated. Journal links show as links; field names keep their capitals ("Nächster Schritt"); plan names, the Antigravity label, theme names, the light and dark mode and list separators follow the interface language; dates and roles read one way everywhere; task search results read as sentences; Settings, Projects names each project by its name; the reviewer and audit model rows have their own help; and "render", file paths and command names gave way to plain sentences. Without a Kit hub shortcut, the texts that pointed to one ask you to have your assistant open the hub instead. An update leaves a shortcut that already starts the launcher as it is, so a permission you gave it on a Mac stays.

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
