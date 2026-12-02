# The Builder Kit

The Builder Kit is a set of written instructions and routines that make the AI coding
assistant on your computer work better: it remembers your project between chats, follows the
same steps each time, checks its work before calling it done and treats you as a partner.
The core is plain-text files. An optional kit hub shows all your projects on one page in
your browser. The kit is free and yours to change.

**Key features**

- **[Memory](#memory):** your assistant keeps notes in your project folder and reads them
  before it starts, so a new chat picks up where the last one stopped.
- **[A fixed way of working](#a-fixed-way-of-working):** the same routines every session,
  run by the assistant itself, with no commands for you to remember.
- **[No task, no work](#no-task-no-work):** every piece of work gets a task with written
  checks before it starts, and is done only after a review.
- **[Orchestrator mode](#orchestrator-mode):** one assistant talks with you and hands
  bounded tasks to helpers, and each helper starts with only its own role's rules.
- **[A partner](#a-partner):** it pushes back when it thinks you are wrong, and logs every
  decision.
- **[Decision reviews](#decision-reviews):** after the number set in the kit hub (10 unless you change it) decisions your assistant reviews
  them, with an independent reviewer where your assistant can start one.
- **[Your language](#your-language):** your assistant talks, names its notes and writes
  them in the language you choose.
- **[You stay in charge](#you-stay-in-charge):** it agrees each step with you and asks
  when something does not add up.
- **[Installed from a plan](#installed-from-a-plan):** a small program installs and
  updates the kit from a plan you read first, and tells you when something changes the
  kit's texts.
- **[Kit hub](#kit-hub):** an optional page in your browser shows every project: plans,
  tasks, questions, decisions and the work done on each task.
- **[Optional skills](#optional-skills):** a full project audit, job-search research and a
  design guide, added only if you choose them.
- **Feedback:** ask your assistant to send a bug report, a feature request, feedback or a
  question about the kit; it writes the email to feedback-address-removed@example.invalid and sends it after your yes.

Jump to: [Cost and savings](#cost-and-savings) · [Requirements](#requirements) ·
[How to install](#how-to-install) · [FAQ](#faq)

---

## Memory

Without the kit, a new chat knows nothing about yesterday. With it:

**Thursday. You:** *Keep going.*

> **Quiet Anvil [O]:** Picking up: connect the sign-up form to the email list. You asked
> me not to add packages without checking first, so I'll ask.

The memory is your project itself: five small notes in your project folder, which you can
open in any text editor.

- **STATUS** is what we're working on now, and the exact next step.
- **JOURNAL** is what happened, one entry per session.
- **DECISIONS** is why we changed course, and when.
- **LESSONS** is the corrections you made, so they don't come back.
- **RESEARCH** is what we looked up, with sources and dates.

Your assistant saves into them as it works, when a piece of work is finished and partway
through a long one, without being asked. If a chat closes or crashes, the last save is
already there. Where Git is installed, every save is also a local commit, so any change
can be undone; the install suggests Git if it is missing.

**Notes that stay tidy.** Long projects pile up decisions and lessons. Your assistant tags
each one by area, such as design or code, and every so often tidies them by itself: it checks
your rulings for conflicts and asks you about each one, merges entries on the same subject
and keeps every original word for word in an archive. Nothing is lost, and the notes stay
short enough to read.

**The way back.** Real work wanders: one task opens inside another, and a third inside
that. Your assistant keeps the chain in STATUS and, while a side task is open, ends its
replies with a `Trail:` line that shows the chain and what to go back to. An idea that is
not for now is parked on its own line instead of being started.

**All your projects in one list.** If you say yes at install, your assistant keeps one
list of your projects: where each one lives, what it is about, which other projects it
works with, and where it stands. An assistant working in one project can then see what is
happening in the others. Ask *what else is going on?* from anywhere, or mention another
project, and it looks there. It often looks by itself when what you ask for lives in
another project.

---

## A fixed way of working

The kit directs the order of the work, the same way every session:

1. Check which project it is in.
2. Read the notes.
3. Agree the next step with you.
4. Do the work, and record what changed.
5. Hand over cleanly, so the next chat can start from the notes.

Your assistant runs these routines by itself. You never type a command for them. Your first
message can simply be *"keep going"*.

---

## No task, no work

Every piece of work goes through the same five steps, and each one is written down in
STATUS:

1. **A plan.** Every task belongs to a plan, which has a goal and says what done looks
   like.
2. **A task.** Before the first change, the work has a task with an owner and at least one
   `Accept:` line: something that must be true when the work is finished, worded so that
   someone else can check it.
3. **The work.** Each turn of work adds a line under the task saying who worked on it, and
   in which role.
4. **A review.** Finished work waits in review. A reviewer checks every Accept line and
   writes its findings in JOURNAL. The reviewer is a separate helper where your assistant
   can start one; otherwise your assistant reviews its own work and says so.
5. **Done.** Only a passed review closes a task. A failed one sends it back, with the
   findings as the next step.

The kit hub marks a task that was closed without a passed review, and the optional hooks
warn about it at the end of a turn.

---

## Orchestrator mode

By default the kit sets your assistant up as an **orchestrator**: the one that talks with
you, plans the work, hands the routine parts to helper assistants, and checks what comes
back before it reports to you.

During setup, choose a model for each role in each host you use. The **Orchestrator**
leads, plans, and checks the work. A **Helper** implements a bounded task. A **Reviewer**
checks a deliverable. A **Decision audit** reviews batches of decisions and uses fresh
context in blind mode. You can use the strongest available model for all four, conserve
its allowance by giving routine tasks to lighter models, or let the host pick. A
separate reviewer can run on the same model if the host supports fresh context. If you
prefer to work solo, say so during setup. [Model preferences](INSTALL.md#personal-preferences)

**How you can tell.** Every reply opens with a name and a marker, like `Quiet Anvil [O]`.

- **The name** is the one your assistant gave itself for this piece of work. It signs the
  notes with it, so you can always see who did what.
- **`[O]`** means it is working as the orchestrator.
- **If that opening is missing,** the kit's instructions most likely did not load in this
  chat, and you know to check before anything goes wrong.

Helpers never talk to you. They report to the orchestrator, and it answers for their work.

**Each role gets only its own rules.** A chat you start is the orchestrator, and it loads
the orchestrator's rules. A helper gets a brief that opens with its task and its role, and
the short rules of a helper or a reviewer instead of the orchestrator's instructions. A
helper works only on the task its brief names, and a reviewer changes nothing but its
findings and the task's review line.

**Role files and hooks, if you want them.** Role files tell your assistant to start a
helper with only its role's rules and, where the assistant allows, on the model you chose
for that role. Hooks are small
checks your assistant runs by itself: they load the right role's rules at the start, check
that a helper's brief names a task, and warn when a task is closed without a review. They
only warn, unless you ask them to stop the work. The four assistants support this to
different degrees: Codex cannot keep your main instructions away from a helper,
Antigravity CLI has no hook for the moment a helper starts, and Grok Build shows the
assistant no text from a hook, so there a hook can only refuse a helper start.
[Roles and hooks](INSTALL.md#roles-and-hooks)

---

## A partner

The kit takes your assistant as a partner, and keeps everything logged.

A partner helps you find the better idea instead of building the first one. It tells you
when it thinks your judgment is off, before it carries on and not after. It writes down
what you decided and why, so neither of you has to hold it in your head.

A partner, not a servant.

### Decision reviews

After the number set in the kit hub (10 unless you change it) decisions, your assistant stops and reviews them: what to keep, what to improve
and what to change, with the evidence for each. Where your assistant can start a second
one in a fresh chat, that second assistant reviews them blind: it sees the decisions and
the evidence, but not the reasoning behind them. Changes that need your yes come to you
as questions.

---

## Your language

Choose a language at install and the whole kit follows it: your assistant's replies, the
names of the notes in your project folder, what it writes in them and the short phrases it
ends its replies with. You can keep the notes in a different language from the one you
talk in. Each project can also have its own notes language: change it in the project's settings
in the kit hub, or ask your assistant. The assistant then saves the old version and renames
and translates that project's notes as its first task. Projects you started before keep
their notes as they are until you change them. Twenty languages besides English come
pre-translated as language packs, so names and phrases are the same in every install and
nothing is guessed. The packs are machine translations, and corrections are welcome.

---

## You stay in charge

The kit keeps you in the loop, so your decisions are what steer the work.

- Before a piece of work, it agrees the next step with you.
- If something does not add up, for example you carry on an old chat inside a copied
  project folder, it stops and asks instead of guessing.
- Every question for you has a number that never changes, like `Q-23`, with lettered
  answers and a recommendation. Open questions stay at the end of its replies until you
  answer, and you can reply with just `Q-23-B`, even days later.

---

## Installed from a plan

The kit's own installer, `install.py`, does the installing and updating. Your assistant
runs it and passes its questions on to you.

- **A plan first.** The installer lists every file it would create or change, with the
  reason and the exact difference. Nothing is written before your yes.
- **Your text stays yours.** Your own skills, paragraphs, themes and hub settings are never
  touched, and a kit text you changed stays as you left it. When the kit's own text changed
  too, the plan shows both and asks you: keep yours, use the kit's, or merge the two. Your
  assistant never answers for you.
- **Backups and a record.** Every file it changes is copied first, and a record keeps the
  version of each kit text that you approved.
- **Upgrades from any earlier version.** It recognises every release from 1.4 on and keeps
  your preferences and your own paragraphs. It moves each project's notes to the current
  format with a plan of its own, after copying each note it changes word for word into an
  archive.
- **Changes are noticed.** At the start of every session, and each time the kit hub is
  refreshed, it compares each kit text with the version you approved. If something else
  changed one, your assistant tells you which and puts nothing back until you choose: keep
  the change, restore your approved version, or restore the kit's own text.

[What the installer does](INSTALL.md#2-run-the-installer)

---

## Kit hub

The kit hub is one page on your computer, `~/.builder/kit-hub.html`, that shows every
Builder project. It is off by default; you can turn it on at install.

- **Home:** the questions waiting for you, open tasks, decisions, lessons, tokens per day
  for each assistant, and one row per project.
- **Each project:** its plans with their tasks and reviews, its questions, decisions,
  lessons, research, journal and files, and a search across all of them.
- **Work ledger:** for every task, who worked on it and in which role, its sessions,
  tokens, estimated cost and tool uses. A plan adds up its tasks and the project adds up
  its plans. Work that cannot be tied to a task is shown as not tied, never guessed. All
  of it is read from each assistant's own logs on your computer.
- **Plan usage:** how much of your subscription's usage limits is used, and when they
  reset, for Codex, and for Claude Code where the kit's optional status line runs.
  The kit reads no such figure for Antigravity CLI or Grok Build.
- **Answers and settings:** opened from its desktop shortcut, the hub saves. You can
  answer a question, and requests for your assistant become tasks in the project. In its
  settings you can edit every kit text, see how it differs from the kit's own and reset
  it. Its Kit setup page shows the installer's plan, with Apply and Verify.
- **Your look and language:** pick a theme, or ask your assistant to make one from your
  brand, and show your own name and logo in the header. The hub shows its buttons in your
  language, reads notes in all 21 languages, and runs right to left for Arabic, Urdu and
  Persian.

Your assistant adds a project to the hub when it renders it, in Claude Code, Codex,
Antigravity CLI or Grok Build. In Claude Code you can also turn on hooks that refresh the hub by
themselves. The install offers a shortcut on your desktop that opens the hub in one
click. Memory and decision reviews work with the hub off.
[Installation choice](INSTALL.md#kit-hub) · [Kit hub guide](tracker/README.md)

---

## Optional skills

The core includes sixteen shared skills. These are added only if you choose them at install:

- [Full audit](skills/full-audit/SKILL.md) plans and runs a broad, evidence-based review
  of a project.
- [Job-search research](skills/job-search-research/SKILL.md) researches live vacancies,
  pay, role requirements and work authorisation for a candidate in a target market, and
  can produce an audited shortlist or a self-contained HTML plan.
- The [Design guide](editions/design/README.md) describes design practices that your
  assistant adds to one project's own instructions, after showing you the change.

[Installation](INSTALL.md#full-audit-and-design-guide)

---

## Cost and savings

The kit is free. Reading and keeping notes is not: your assistant uses more of its
allowance at the start of every chat and while it works.

| | Without the kit | With the kit |
|---|---|---|
| Start of each chat | You explain the project again | It reads its notes first: extra reading |
| While it works | Nothing is written down | It keeps the notes current: extra writing |
| Mistakes you already corrected | Remembered only if your assistant has its own memory, on that one computer | Written into the project's own notes and read before the next change |
| Wrong turns | Found late, with work already built on them | The next step is agreed with you first |
| Routine legwork | Done in the working session | Can be handed to the helper model you choose where your host supports it |
| A chat that closes or crashes | The thread is lost | The last save is already in your project |

A short one-off chat costs more with the kit. A project that runs over many sessions is
where it can pay back.

---

## Requirements

- **Claude Code, OpenAI Codex, Antigravity (App and CLI) or Grok Build on your computer.** The host
  needs access to the project folder. Antigravity is the desktop app, and the optional `agy` command; both read `~/.gemini`. Grok Build is xAI's `grok` command
  and, separately, the Grok Build desktop app, which the kit installs as a local plugin.
- **Not sure you are in the right place?** Ask your assistant: *Can you see the folders on
  my computer?* If it lists them or offers to open one, you are. If it says it has no
  access to your files, open one of the supported coding assistants with the project folder.
- **A capable model.** Choose from the models your host actually exposes. A plan name by
  itself does not establish a model's availability or API access.
- **Local models.** Check whether the model can reliably follow the instructions and
  use the file and shell tools your workflow needs.
- **Python for the installer.** The installer is a small Python program, and any Python
  3.8 or later runs it. On Windows and macOS, when the computer has no Python or you want
  the kit hub or the hooks, your assistant downloads the kit's release package, which
  brings its own Python. On Linux the kit uses Python 3. Once installed, the instructions
  work without Python; the kit hub, the hooks and the check at the start of a session use
  it. [Python for the kit hub](tracker/README.md#python)
- **For the optional kit hub,** a browser.

---

## How to install

Open Claude Code, Codex, Antigravity CLI or Grok Build on your computer. A chat window in
a browser or phone app cannot install the kit, because the kit is files on your computer.
Then type:

> **Learn about the Builder Kit at https://github.com/bakibektas/builder-kit and tell me
> what it would do if we installed it.**

It reads the kit for itself and tells you in plain words what it would add and where. Ask
it anything you like before deciding. *Is this safe to install? Can I undo it?* are fair
questions, and it answers them before it touches a single file.

When you are satisfied, say so:

> **Go ahead and install it.**

It asks for your preferences in your language, each question with the reason it asks,
then shows you the installer's plan and waits for your yes. The kit is set up for all your
projects. At the end it offers to write a short version of these habits for the assistant
you use in a browser or on your phone, ready to copy and paste if you want it. After that,
open the project you want to work on and just say what you want. Your assistant finds its
notes by itself, or sets them up if there are none, and tells you so.

---

## Try it in ten minutes

No project yet? Use an empty folder, with nothing at stake.

1. Make a new empty folder and open it in your assistant.
2. Ask for something small, for example: *Help me plan a simple weekly meal planner. Just
   the plan, no code.*
3. Correct it once, about anything: *Don't use technical words with me.*
4. Close the chat completely.
5. Open a new chat in the same folder and say: *Keep going.*

It should tell you where you stopped, and keep off the technical words. Delete the folder
when you're done. Nothing else on your computer changes.

---

## How to update

The Builder Kit is updated regularly, as the assistants change and as we learn what works.
Staying current takes one sentence. Ask your assistant: **Update the Builder protocol.** It
runs the same installer, so you see the plan before anything changes, and a project whose
notes are in an earlier format is offered the move at its next session.

---

## Browser and phone assistants

The way of working carries over to any assistant: the partnership, the honest pushback,
the plain answers. The memory usually does not. A plain browser or phone assistant cannot
save notes into your project. One that you have connected to your files, for example
through GitHub or a cloud drive, may be able to.

The short version your assistant offers at the end of the install is made for this. Paste
it into the custom instructions of the assistant you use there.

---

## Where it comes from

The kit grew out of the way I have worked with AI assistants since 2023.

- **2023.** I asked ChatGPT to end every answer with a confidence level, a source count
  and the weights behind it, to track the quality of the answer and where it came from.
- **January 2025.** In Cursor I asked for a readme and a project log "and put all of our
  history there". The next chat started by reading them. Those were the first project
  notes.
- **October 2025.** I started a repository of my own for these instructions. One of the
  first rules was to address me by my name in every reply.
- **November 2025.** Each assistant got a codename, so the chat log shows who is
  speaking. Later that month the notes moved into a database, so the assistants would
  stop editing several files by hand.

That setup runs on my computer every day and has grown much larger. The kit is its
written part: the notes and the rules, without the database and the tools around it.

- **August 2026.** I asked for a general version for other people. The first version,
  private, was built on 13 August. Version 1.4, on 24 August, made the greeting by your
  name a rule with a purpose: if the greeting is missing, the instructions did not load.
  I had seen assistants with the kit installed skip it. The first public version, 1.4,
  came out on 27 August.
- **September 2026.** 2.0 added OpenAI Codex next to Claude Code. A friend copied a
  project, carried on the old chat inside the copy, and the assistant worked on the wrong
  files. Since 2.1.0 the kit checks which folder it is in. In 2.2.0 the assistant starts
  by itself, because people kept forgetting the start command, and every reply opens
  with the assistant's codename and `[O]`.
- **October 2026.** In 2.3.0 the assistant reads the lessons before its first change, and
  keeps the way back, which was proposed by someone who uses the kit every day. 2.3.1
  came out on 3 October, after the first reports on 2.3.0.

Every version, with what changed and why, is in [HISTORY.md](HISTORY.md).

---

## FAQ

**What does it put on my computer?** The installer copies the instructions, skills,
language packs, the project template and a copy of itself into each assistant's settings
folder, and keeps your
answers, its plan, its record and its backups in `~/.builder`. Role files, hooks and the
projects list, in `~/.builder/projects/`, are added only if you say yes. Project notes go
in your project folder. If you turn on the kit hub, it also copies a Python tracker and
HTML templates, on Windows and macOS a private Python in `~/.builder/python`, and writes
the hub page when you render a project. [Installation](INSTALL.md#1-establish-the-target)

**Can I undo it?** Yes. Every file the installer changed is copied into
`~/.builder/backups/` first, with a list of what it copied, so your assistant can put back
each file it changed. [Installation](INSTALL.md#2-run-the-installer)

**What does it cost?** The kit is free. It uses more of your assistant's allowance for
reading and writing notes: see [Cost and savings](#cost-and-savings).

**Does it control my assistant?** Yes. It directs the order of the work, what gets written
down, and when it stops to check with you.

**Is it safe?** It is an opinionated, structured way of working that keeps you in the
loop. The ordinary care you take with any AI assistant still applies: keep your work
backed up.

**Can I change it?** Yes, and you are encouraged to. An assistant works best when it is
shaped to your needs and preferences, so change the rules as you see fit, in the kit hub's
settings or by asking your assistant. A change you make another way is reported at the
next session start, and one answer keeps it. An update does not overwrite your changes: it
shows you where the new version differs from yours, and you decide.

**What if I copy a project folder?** If you carry on an old chat inside the copy, your
assistant stops and asks which one you mean, and changes nothing until you answer.

**Can I turn orchestrator mode off?** Yes. Tell your assistant you prefer it to work solo.

**Why does the install offer to keep Claude Code chats for a year?** Claude Code deletes
chats after 30 days by default, so a project you leave for a month would lose its chats and
their token counts. The change happens only if you say yes.

---

## Licence and disclaimer

This kit is free to use, copy, personalise and iterate on as you see fit. It is an
opinionated way of working between a person and an AI, not a product and not a guarantee.

You are the human in the loop, so stay mindful of what an AI assistant could damage or
lose on your system. The kit offers no guarantee against the mistakes of an AI or of a
person. It is a structured way of working, not a promise about the outcome.

The formal wording is the standard MIT licence, in [LICENSE](LICENSE). The "b" logo of the kit hub is
a mark, not covered by that licence: see [TRADEMARKS.md](TRADEMARKS.md).

---

## Files in this kit

Builder Kit v3 (3.0.0) · 2026-11-25. Supports **Claude Code**, **OpenAI Codex**, **Antigravity (App and CLI)** and **Grok Build**.

| File | What's inside |
|---|---|
| [INSTALL.md](INSTALL.md) | What the installer asks, where it writes, and how it keeps your files |
| [install.py](install.py) | The installer: answers, plan, apply, verify, project moves and the checks of the kit's texts |
| [ETHOS.md](ETHOS.md) | Why this discipline exists, and the kind of collaborator it's aiming to be |
| [PROTOCOL.md](PROTOCOL.md) | The shared working rules all four hosts follow |
| [global/](global/CLAUDE.md) | The short instruction file each assistant loads first |
| [skills/](skills/session-start/SKILL.md) | Sixteen default routines, plus optional Full audit and Job-search research |
| [roles/](roles/claude/builder-helper.md) and [hooks/](hooks/claude-settings.json) | Helper and reviewer role files and optional hooks for each assistant |
| [languages/](languages/README.md) | The 21 language packs |
| [project-template/](project-template/AGENTS.md) | The starter notes a new project begins with |
| [editions/](editions/README.md) | Optional guidance for design projects |
| [tracker/](tracker/README.md) | Optional kit hub: Python tracker, HTML templates and themes |
| [PREFERENCES.txt](PREFERENCES.txt) | The longer reference for the short browser and phone version |
| [HISTORY.md](HISTORY.md) | Every version: what changed, and why |
| [ROADMAP.md](ROADMAP.md) | What isn't built yet |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Where to ask a question, share an idea or report a problem |
| [TRADEMARKS.md](TRADEMARKS.md) | The kit hub's default logo is a mark, not part of the licence |
| [tests/](tests/test_setup.py) and [release/](release/build_packages.py) | The kit's tests, and the build of the release packages |
