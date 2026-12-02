# Version history

What changed in each release, and why. Newest first.

## 3.0.0 (2026-11-25)

- **Antigravity CLI.** The kit now works with Google's Antigravity CLI (`agy`) alongside
  Claude Code and Codex, because Google moved individual accounts from Gemini CLI to it.
  It reads its instructions from `GEMINI.md`, the project's shared `AGENTS.md` and records,
  and the same skills. Select models separately for each host. [Installation targets](INSTALL.md#1-establish-the-target)
- **Grok Build.** The kit also works with xAI's Grok Build (`grok`), with its own entry,
  role files, hooks and token reading, set up so that it does not load the kit twice
  beside Claude Code. [Roles and hooks](INSTALL.md#roles-and-hooks)
- **Grok Build desktop app.** The kit also installs for the Grok Build desktop app, as a local plugin beside the `grok` terminal tool.
- **Antigravity app.** The kit recognises the Antigravity desktop app as well as the optional `agy` command. Both read the same files under `~/.gemini`, and the model list follows Google's model and plan pages.
- **Installed for all your projects.** The kit is always installed user-wide, so every
  project gets it. The install first checks that it runs in Claude Code, Codex or
  Antigravity CLI on your computer, because a chat window in a browser cannot install it.
- **An installer that works from a plan.** The kit's own program, `install.py`, installs
  and updates it: it writes an answers file, then a plan of every file with the reason and
  the exact difference, asks keep mine, use the kit's or merge where you have text of your
  own, backs up every file it changes and keeps a record of what you approved. The
  assistant only runs it and passes its questions on, so an install is the same every
  time and nothing is written that you have not seen. [Run the installer](INSTALL.md#2-run-the-installer)
- **Upgrades from every earlier version.** The installer recognises every release from 1.4
  on, carries the old preferences into the current lines, and moves each project's notes to
  the current format with a plan of its own, after copying each changed note word for word
  into its archive, so no earlier project is left behind.
- **Kit texts are checked.** At the start of every session and each time the kit hub is
  refreshed, the installer compares each kit text with the version you approved. A change
  made outside the kit hub and the kit's routines is reported, and put right only on your
  choice: keep it, restore the approved version or restore the kit's text, with a backup
  first. Without this, a text changed by another program would change how the assistant
  works without anyone noticing.
- **No task, no work.** Every piece of work has a task under a plan, with an owner and
  `Accept:` lines written before the first change. Finished work goes to review, a reviewer
  checks every Accept line and writes its findings in the journal, and only a passed review
  closes the task. This lets someone other than the one who did the work check it.
  [No task, no work](README.md#no-task-no-work)
- **Roles with their own rules.** Each assistant's instruction file is now a short core
  that starts by asking who started the session. The orchestrator, helper and reviewer
  rules are skills of their own, with two routines, start-helper and review-task. A helper
  no longer loads the orchestrator's long instructions, because with them it acted like an
  orchestrator and edited the project's notes.
- **Role files and hooks for each assistant.** Optional role files start a helper or a
  reviewer with only its role's rules and the model you chose. Optional hooks load the
  right role's rules, check that a helper's brief names a task, and warn when a task is
  closed without a review; they only warn unless you choose to stop the work. `trail.py
  check` reports the same problems for one project. [Roles and hooks](INSTALL.md#roles-and-hooks)
- **New folders set up by any model.** The project template is installed beside the
  protocol, and the assistant copies the notes from there, because small models often
  failed to set up a new folder without it.
- **Your language.** Replies, the names of the notes, what is written in them and the
  closing phrases follow the language you choose, and the notes can have a language of
  their own. Twenty languages come pre-translated as language packs, all installed, so
  every install uses the same words; corrections are welcome. Each project keeps its own
  notes language, and the switch-language routine renames and translates a project's
  notes when you change it. [Your language](README.md#your-language)
- **Hub texts apart from the packs.** A language pack now holds the words of the records and the phrases the assistant says. The hub's buttons and labels live in `languages/interface/`, which the assistant is not sent to read.
- **A local commit at every checkpoint.** Where Git is installed, each checkpoint commits
  the files it changed, so any change can be undone. The install suggests Git when it is
  missing, and fetches the kit by clone, archive download or file by file, asking the user
  to allow the network when the assistant's sandbox blocks it.
- **Questions keep their number.** Every question for you has a number that never changes,
  such as `Q-23`, with lettered options and a recommendation, so you can answer days later
  with just `Q-23-B`.
- **Kit hub.** One local page, `~/.builder/kit-hub.html`, shows every Builder project from
  all three hosts, with each project's full view one click away. It replaces the
  per-project `trail-map.html` pages and the per-host overviews, so you no longer open
  one page per project. It is off by default; a desktop shortcut is made only when you
  ask. A search box finds any decision, lesson, task, question, research or journal entry,
  and each project lists its decisions and lessons in force by area tag. It reads every
  pack's script, including full-width punctuation, and lays the page out right to left for
  Arabic, Urdu and Persian. Its interface follows the language you choose, it reads
  records in all 21 language packs, and each project can ask for its own notes language.
  Opened from its shortcut, it saves by itself: your answers to questions go into the
  project's decisions, requests for the assistant become tasks, and settings save at once.
  Its look comes from themes, folders of design tokens that you or your assistant can
  make, with your own name and logo in the header if you like.
  [Installation choice](INSTALL.md#kit-hub) · [Tracker guide](tracker/README.md)
- **Work ledger and plan usage.** The kit hub counts, for every task, who worked on it and
  in which role, its sessions, tokens, estimated cost, tool uses, decisions and reviews,
  read from each assistant's own logs. Plans add up their tasks and the project adds up its
  plans and the work not tied to a task, so the figures always match. The home page shows
  how much of the plan's usage limits is used, for Codex and, with the optional status
  line, for Claude Code. [Work ledger](tracker/README.md#work-ledger)
- **The kit's own texts in the kit hub.** Its settings list every text the kit installed,
  in six groups, each with its difference from the kit's text and a reset. A notice names
  the texts changed outside the kit, with the three repairs, and the Kit setup page shows
  the installer's plan with Apply and Verify, so the kit can be looked after without
  opening its files. [Kit texts](tracker/README.md#kit-texts-change-notices-and-kit-setup)
- **No Python to install on Windows and macOS.** Each release has one package per system
  (Windows, Mac with Apple chip, Mac with Intel) that carries its own Python, because
  installing Python fails for many people who do not program. The assistant downloads the
  package for the computer, checks its fingerprint and unpacks only its Python to
  `~/.builder/python`. Linux keeps the system's Python. [Release packages](tracker/README.md#release-packages)
- **Project records.** STATUS supports project descriptions, related projects, task
  grouping, and a list of open questions by number. Completed tasks can leave STATUS once their
  outcomes are recorded in project history.
- **Decision tracking.** Decisions carry numbers and area tags such as design or code, so
  they can be read by area. Every ten decisions the assistant reviews them, with a blind
  reviewer where the host can start one, because unchecked decisions drift over a long
  project.
- **How many before a review.** The hub sets how many decisions gather before a review and how many lessons before a compaction. Each number is 10 unless you change it, from 3 to 50, and it holds for every project.
- **Tidy notes, nothing lost.** A new routine, tidy-records, runs by itself after each
  review, after every ten of your rulings and when the decisions or lessons pass 1,000
  lines. It checks your rulings for conflicts and asks you about each one, shortens and
  merges entries where that reads better, and keeps every original word for word in an
  archive. It runs in a helper where the host allows, so the main chat stays focused.
  [Decision reviews](README.md#decision-reviews)
- **Model preferences.** Set models for the Orchestrator, Helper, Reviewer and Decision
  audit separately for each host. Plans or tiers are optional. Updates keep the existing
  block unless you approve a change. [Personal preferences](INSTALL.md#personal-preferences)
- **The projects list has a folder of its own.** It is `~/.builder/projects/projects.md`,
  and the assistant's edit permission covers only that folder, because the rest of
  `~/.builder` holds the record of approved texts and the backups. An update moves an
  earlier list and narrows its permission.
- **Project handoffs.** Authorized moves between projects can include a `MOVED.md`
  note in the previous location.
- **Evidence and verification.** Research records support local source paths and source
  versions. The shared protocol adds guidance on validating generated outputs, checking
  affected workflows, and independently verifying consequential findings.
- **Optional skills and guide.** Use [Full audit](skills/full-audit/SKILL.md) for
  project-wide reviews and [Job-search research](skills/job-search-research/SKILL.md)
  for evidence-backed candidate shortlists and campaign plans. Apply the
  [Design guide](editions/design/README.md) to individual projects.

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
