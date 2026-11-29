# The Builder Kit

The Builder Kit gives the AI coding assistant on your computer instructions and routines
to remember your project between chats, follow the same steps each time and treat you as
a partner. The core uses plain-text files. An optional kit hub shows all your projects'
records and deliverables on one page in your browser. The kit is free and
yours to change.

**Key features**

- **[Memory](#memory):** your assistant keeps notes in your project folder and reads them
  before it starts, so a new chat picks up where the last one stopped.
- **[A fixed way of working](#a-fixed-way-of-working):** the same routines every session,
  run by the assistant itself, with no commands for you to remember.
- **[Orchestrator mode](#orchestrator-mode):** set models for planning, implementation
  and review in each host, or work solo.
- **[A partner](#a-partner):** it pushes back when it thinks you are wrong, and logs every
  decision.
- **[Decision reviews](#decision-reviews):** every ten decisions your assistant reviews
  them, with an independent reviewer where your assistant can start one.
- **[Your language](#your-language):** your assistant talks, names its notes and writes
  them in the language you choose.
- **[You stay in charge](#you-stay-in-charge):** it shows you what it will do and waits for
  your yes.

Jump to: [Cost and savings](#cost-and-savings) · [Requirements](#requirements) ·
[How to install](#how-to-install) · [Optional tools and guidance](#optional) · [Where it comes from](#where-it-comes-from) ·
[FAQ](#faq)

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
can be undone; the install offers to set Git up if it is missing.

**Notes that stay tidy.** Long projects pile up decisions and lessons. Your assistant tags
each one by area, such as design or code, and every so often tidies them by itself: it checks
your rulings for conflicts and asks you about each one, merges entries on the same subject
and keeps every original word for word in an archive. Nothing is lost, and the notes stay
short enough to read.

**The way back.** Real work wanders: one task opens inside another, and a third inside
that. Your assistant keeps the chain in STATUS and shows it at the end of its replies
while a side task is open:

> **Trail:** launch > SEO > cover images > **members page** | back to: lane plan, go live

An idea that is not for now is parked on its own line instead of being started.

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

**Each role gets only its own rules.** A chat you start is the orchestrator, and it loads the
orchestrator's rules. A helper it starts gets a brief that names its task and its role, and
the short rules of a helper or a reviewer, not the orchestrator's long instructions. Where
your assistant supports it, the kit adds role files for the helper and the reviewer. With
your yes it also adds hooks: small checks your assistant runs by itself, which warn when a
task is closed without a review or a helper is started without a task.
[Roles and hooks](INSTALL.md#roles-and-hooks)

---

## A partner

The kit takes your assistant as a partner, and keeps everything logged.

A partner helps you find the better idea instead of building the first one. It tells you
when it thinks your judgment is off, before it carries on and not after. It writes down
what you decided and why, so neither of you has to hold it in your head.

A partner, not a servant.

### Decision reviews

Every ten decisions, your assistant stops and reviews them: what to keep, what to improve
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

- Before installing or updating, it lists what it would write and waits for your yes.
- If something other than you changes one of the kit's instructions, it tells you which at
  the start of the next session and in the kit hub, and puts nothing back until you choose.
- Before a piece of work, it agrees the next step with you.
- If something does not add up, for example you carry on an old chat inside a copied
  project folder, it stops and asks instead of guessing.
- Every question for you has a number that never changes, like `Q-23`, with lettered
  answers and a recommendation. Open questions stay at the end of its replies until you
  answer, and you can reply with just `Q-23-B`, even days later.

---

## Cost and savings

The kit is free. Reading and keeping notes is not: your assistant uses more of its
allowance at the start of every chat and while it works. In our test over three chats, a
run with the kit used about three times the tokens of a run without it on Sonnet, and
about twice on Haiku. The bet is that you get more than that back.

| | Without the kit | With the kit |
|---|---|---|
| Start of each chat | You explain the project again | It reads its notes first: extra reading |
| While it works | Nothing is written down | It keeps the notes current: extra writing |
| Mistakes you already corrected | Remembered only if your assistant has its own memory, on that one computer | Written into the project's own notes and read before the next change |
| Wrong turns | Found late, with work already built on them | The next step is agreed with you first |
| Routine legwork | Done in the working session | Can be handed to the helper model you choose where your host supports it |
| A chat that closes or crashes | The thread is lost | The last save is already in your project |

We have not measured the net effect, and it will differ from project to project. A short
one-off chat costs more with the kit. A project that runs over many sessions is
where it can pay back.

---

## Requirements

- **Claude Code, OpenAI Codex, or Antigravity CLI on your computer.** The host needs
  access to the project folder. Antigravity CLI is Google's `agy` command, which replaced
  Gemini CLI for individual Google accounts.
- **Not sure you are in the right place?** Ask your assistant: *Can you see the folders on
  my computer?* If it lists them or offers to open one, you are. If it says it has no
  access to your files, open one of the supported coding assistants with the project folder.
- **A capable model.** Choose from the models your host actually exposes. A plan name by
  itself does not establish a model's availability or API access.
- **Local models.** Check whether the model can reliably follow the instructions and
  use the file and shell tools your workflow needs.
- **For the optional kit hub.** You need a browser. On Windows and macOS the kit brings its own
  Python; on Linux it uses Python 3. The core needs no Python or hooks. See the
  [kit hub guide](tracker/README.md#python).

---

## How to install

Open Claude Code, Codex or Antigravity CLI on your computer. A chat window in a browser
or phone app cannot install the kit, because the kit is files on your computer. Then
type:

> **Learn about the Builder Kit at https://github.com/bakibektas/builder-kit and tell me
> what it would do if we installed it.**

It reads the kit for itself and tells you in plain words what it would add and where. Ask
it anything you like before deciding. *Is this safe to install? Can I undo it?* are fair
questions, and it answers them before it touches a single file.

When you are satisfied, say so:

> **Go ahead and install it.**

It asks for your personal preferences, models and optional plan names in your language,
and sets the kit up for all your projects. It also asks whether to turn on the kit hub,
which is off by default. The kit's own installer then writes a plan of every file it would
change, your assistant shows it to you, and nothing is written before your yes. At the end it
offers to write a short version of these habits for the assistant you use in a browser or
on your phone, ready to copy and paste if you want it. After that, open
the project you want to work on and just say what you want. Your assistant finds its notes
by itself, or sets them up if there are none, and tells you so.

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
tells you what would change before it changes anything. On the first upgrade to v3 it can
offer to add missing model and review preferences. Your existing preferences and project
notes are preserved. A change to your preferences needs your approval.

## Optional

The core includes fifteen shared skills. The following additions are available separately.

### Full audit and Design guide

- [Full audit](skills/full-audit/SKILL.md) plans and runs a broad, evidence-based review
  of a project.
- [Design](editions/design/README.md) describes project-level design practices.

See [installation](INSTALL.md#full-audit-and-design-guide) for skill locations and how
to apply the Design guide.

### Job-search research

The optional skill researches live vacancies, pay, role requirements and work
authorisation for a candidate in a target market. It can produce an audited shortlist
or a self-contained HTML plan. Install the whole skill folder to keep its references
and report template. [Job-search research](skills/job-search-research/SKILL.md) ·
[Installation](INSTALL.md#job-search-research)

### Kit hub

The kit hub is one page on your computer, `~/.builder/kit-hub.html`, that shows every
Builder project. Select a project to see its tasks, sessions, lessons, decisions,
research and files. It is off by default. Render a project with Claude Code, Codex, or
Antigravity CLI to add it. Each render counts the tokens every assistant used on the
project, read from that assistant's own logs on your computer. Claude Code users can also
opt in to hooks to collect usage per task and refresh the hub. A decision card can prepare a reply for you to copy into your assistant
chat. The install can put a shortcut on your desktop, so one click opens every project.
Builder's project memory and decision review also work with the hub off.
[Installation choice](INSTALL.md#kit-hub) · [Tracker guide](tracker/README.md) ·
[Upgrade and removal](tracker/README.md#upgrade-or-remove)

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

**What does it put on my computer?** The core copies instructions and skills to
the location you choose and keeps project notes in your project folder. The optional
projects list has its own file and can have a dedicated edit permission. If you turn on
the kit hub, it copies a Python tracker and HTML templates, on Windows and macOS also a
private Python in `~/.builder/python`, and writes the hub page when you render a project. [Installation](INSTALL.md) · [Kit hub files](tracker/README.md#render-a-project)

**What does it cost?** The kit is free. It uses more of your assistant's allowance for
reading and writing notes: see [Cost and savings](#cost-and-savings).

**Does it control my assistant?** Yes. It directs the order of the work, what gets written
down, and when it stops to check with you.

**Is it safe?** It is an opinionated, structured way of working that keeps you in the
loop. The ordinary care you take with any AI assistant still applies: keep your work
backed up.

**Can I change it?** Yes, and you are encouraged to. An assistant works best when it is
shaped to your needs and preferences, so change the rules as you see fit, or ask your
assistant to. An update does not overwrite your changes: it shows you where the new
version differs from yours, and you decide.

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

Builder Kit v3 (3.0.0) · 2026-11-25. Supports **Claude Code**, **OpenAI Codex**, and **Antigravity CLI**.

| File | What's inside |
|---|---|
| [INSTALL.md](INSTALL.md) | Exactly what gets installed where, and how existing files are kept |
| [ETHOS.md](ETHOS.md) | Why this discipline exists, and the kind of collaborator it's aiming to be |
| [PROTOCOL.md](PROTOCOL.md) | The shared working rules all three hosts follow |
| [skills/](skills/session-start/SKILL.md) | Fifteen default routines, plus optional Full audit and Job-search research |
| [roles/](roles/claude/builder-helper.md) and [hooks/](hooks/claude-settings.json) | Helper and reviewer role files and optional hooks for each assistant |
| [editions/](editions/README.md) | Optional guidance for design projects |
| [tracker/](tracker/README.md) | Optional kit hub: Python tracker and HTML templates |
| [HISTORY.md](HISTORY.md) | Every version: what changed, and why |
| [ROADMAP.md](ROADMAP.md) | What isn't built yet |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Where to ask a question, share an idea or report a problem |
| [TRADEMARKS.md](TRADEMARKS.md) | The kit hub's default logo is a mark, not part of the licence |
| [project-template/](project-template/AGENTS.md) | The starter notes a new project begins with |
