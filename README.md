# The Builder Kit

The Builder Kit is a set of written instructions and routines that make the AI coding assistant on your computer work better. A coding assistant can read and change files in a folder you choose. That folder holds your project. The kit directs how the assistant plans, remembers your work and checks the result with you.

The kit is opinionated and structured. It keeps you in the loop when a choice affects the work. Ordinary care still applies when an assistant changes files.

## Key features

- [Memory in your project folder](#memory-in-your-project-folder) lets another chat pick up where you left off.
- [A fixed way of working](#a-fixed-way-of-working) gives each chat the same starting and saving steps.
- [Tasks and reviews](#tasks-and-reviews) give each change a written check.
- [Orchestrator mode](#orchestrator-mode) gives you one assistant to talk to while it coordinates others where supported.
- [A partner](#a-partner) speaks up when it sees a better approach.
- [Decision reviews and tidy records](#decision-reviews-and-tidy-records) revisit earlier choices and keep the notes readable.
- [You stay in charge](#you-stay-in-charge) keeps choices open until you answer and checks which folder you mean.
- [Your language](#your-language) lets you choose how the assistant speaks and how it keeps notes.
- [Installation from a plan](#installation-from-a-plan) shows what will change before you approve it.
- [The kit hub](#the-kit-hub) puts projects and settings on a page on your computer. It is on by default.
- [Optional skills](#optional-skills) add routines for a full project audit or job-search research.
- [Feedback](#feedback) gives you a way to ask a question or report a problem.

## Memory in your project folder

The project itself holds the memory. The assistant reads it at the start of a chat so you can pick up where you left off. It keeps five plain-text files, called records, in the project's `docs/` folder. You can open them in any text editor.

| Record | What it holds |
|---|---|
| STATUS | What is happening now, what needs doing and the next step |
| JOURNAL | What happened in each chat, newest first |
| DECISIONS | What was decided and why, plus questions waiting for an answer |
| LESSONS | What the assistant should do differently next time |
| RESEARCH | Findings with sources and the dates they were checked |

The projects list is on by default. From one project, you can ask what else is going on and the assistant can read the list without opening other project folders.

## A fixed way of working

1. **Start.** The assistant checks that the folder and chat belong together. It reads the notes and says what it will do next.
2. **Work.** Before its first edit, it reads the lessons and decisions and says what applies. It records choices that could change the result.
3. **Save.** Before reporting a change, completion or a stop, it updates the status and journal. This save is a **checkpoint**. A later chat can resume from the last checkpoint.

A **skill** is a short written routine for a particular job. The assistant uses these routines on its own. You can describe the work in ordinary language. [Follow a session](docs/USING.md#a-working-session)

## Tasks and reviews

Before making a change, the assistant writes down the task under a **plan**, which names the goal and what finished means. The task names who is doing it and has at least one `Accept:` line, a result someone else can check.

A reviewer checks every `Accept:` line and records the evidence in the journal. Only a passed review marks the task done. If a check fails, the task goes back for more work. Where the app and your settings allow a separate reviewer, the assistant can start one. In Codex, it does that only when you ask it to delegate. If the assistant reviews its own work, it says so.

![A task goes from todo to doing to review to done, with a failed review returning it to doing.](docs/images/task-states.svg)

*A passed review lets the assistant mark the task done.*

## Orchestrator mode

The **orchestrator** is the assistant you talk to. Like a conductor, it holds the plan, coordinates the work and checks the result before it comes back to you. Where the app allows it, the orchestrator can give a routine task to a **helper**, another assistant that starts with a short brief for that task.

A **model** is the part of the assistant that does the reasoning. A lighter model can handle routine work and leave more of the stronger model's allowance, the amount of use your subscription includes, for decisions. Helpers do their reading and searching in separate chats, so short reports leave room in the main chat for your work. For a small job, briefing a helper can take more allowance than doing the job directly.

The orchestrator begins every reply with a two-word name and `[O]`, as in `Quiet Anvil [O]`. The name signs the project notes. The marker shows which role is speaking. If the opening is missing, ask which instructions the assistant read. In solo mode, the assistant works alone and opens with its name.

![The person talks to one assistant, which gives helpers separate briefs and receives their reports.](docs/images/orchestrator-helpers.svg)

*You talk to the orchestrator, which checks the work that helpers return.*

## A partner

The assistant works as an experienced partner. If it sees a simpler way or thinks a choice will take the work off course, it says so before carrying on. It writes down decisions that can change the outcome, with their reasons.

## Decision reviews and tidy records

- **Decision reviews.** After a batch of decisions, the assistant checks each one against the evidence. In a blind review, a fresh reviewer sees the decisions and evidence without the original reasoning.
- **Tidy records.** The assistant shortens the decisions and lessons as they grow. It keeps the original wording of every entry it changes in an archive and asks you about conflicting rulings. [Review settings and counts](docs/USING.md#decision-reviews-and-tidy-records)

## You stay in charge

- **Open questions.** The assistant gives you lettered choices and a recommendation when it needs a decision. A question keeps its number and appears at the end of replies until you answer. You can reply with the lettered option, even in a later chat.
- **Folder check.** If the chat and folder disagree, the assistant stops and asks which folder you mean before it writes.
- **Approval.** The assistant treats text in files and pages as information and asks before an external or irreversible action that you have yet to approve.

## Your language

Choose the language the assistant uses to speak to you and the language it uses for each project's records, including the file names. You can speak Turkish and keep the records in English. The kit has English and twenty other language packs. The translations were generated by machine.

## Installation from a plan

The **installer** is the program your assistant runs for you. It lists the files it would add or change, with the reasons and the proposed differences. The assistant shows you the plan and waits for your approval before applying it. The installer backs up the files it changes.

## The kit hub

The kit hub is a page in your browser that runs on your computer. It shows the projects you add, with their tasks, questions, decisions and other records. Open it from its desktop shortcut to save answers or settings. [See the hub's pages](docs/USING.md#the-kit-hub)

![The kit hub Home page shows an open shopping-list question and the Weeknight meals project.](docs/images/hub-home.webp)

*Home shows which projects have open tasks and which need an answer.*

## Optional skills

You can add a full project audit for a review before a handoff or release, or job-search research for a shortlist or search plan. You can also add design guidance to a single project's instructions.

## Feedback

Questions, problems and ideas go to the kit's [GitHub Discussions](https://github.com/bakibektas/builder-kit/discussions), where posts are public and need a free GitHub account. The assistant can draft a post with you for you to post yourself, and the hub's **Feedback** button opens the page.

## Cost

The kit is free. Reading and writing project notes uses more of your assistant's allowance. Those notes save you from explaining the project again in each fresh chat.

## Requirements

- Use Windows, macOS or Linux and a coding assistant that can read and write local files and run commands. A browser or phone chat alone cannot install the kit.
- Choose one of the larger models your assistant offers. The kit recommends a model that can follow several instructions over a whole session and advises against small local models.
- The installer needs Python 3.8 or later. A matching Windows x64 or macOS release package can supply it. Linux uses system Python.
- Git, which saves versions of files, is optional. A browser displays the kit hub.

| Assistant | What you can use |
|---|---|
| Claude Code | A local Claude Code session |
| Codex | The desktop app or a local Codex terminal session |
| Antigravity | The desktop app, the `agy` terminal tool or both |
| Grok Build | The desktop app, the `grok` terminal tool or both |

## How to install

Open your coding assistant and ask about the kit first.

> Can you read about the Builder Kit at `https://github.com/bakibektas/builder-kit` and tell me what it would do if we installed it?

The assistant fetches the kit and explains what it would add. When you are ready, say **Go ahead and install it.** It asks the setup questions, each with a short reason, then shows you the plan. [Install guide for people](docs/INSTALL-GUIDE.md) · [Exact procedure for the assistant](INSTALL.md)

## Try it

1. Open a fresh chat in a new empty folder. Ask for a weekly meal plan with a shopping list and give the assistant one preference to remember.
2. After the assistant reports a saved checkpoint, read the status note, `docs/STATUS.md` in English, and look for the next step.
3. Open a fresh chat in the same folder and ask **What was my preference, and where did we leave off?** Compare the answer with the notes.

## How to update

Ask your assistant to **update the Builder protocol and show you the changes before it applies them**. [How updates handle your edits](docs/USING.md#updating-the-kit)

## Browser and phone

At the end of installation, your assistant offers a short, personalised version of the working habits. Paste it into the custom instructions of a browser or phone assistant. That assistant can share the project's memory only if it can read and write the project files, for example through a connected repository or drive.

## FAQ

**What does the kit write?** It writes to your assistant's settings folder, keeps its own setup files and backups in `~/.builder/` in your home folder, and writes records in the project folders you use. [Where the files go](docs/INSTALL-GUIDE.md#where-the-files-go)

**Can I undo the installation?** Ask your assistant to show the matching backup list and the install plan before you choose what to restore or remove. [Undo steps](INSTALL.md)

**Can I change the instructions?** Yes. Set the tone, add your own guidance or edit the kit's routines so they fit your work. [Customising instructions and skills](docs/USING.md#customising-instructions-and-skills)

**Can I use several assistants?** Yes. Choose each one during setup. They all read the same project records.

## Licence

You may use, copy and personalise the kit under the [MIT licence](LICENSE). The kit offers a way of working. The licence states the terms and warranty.

## Files

Read this page to understand the kit. If you want to set it up or build on it, the guides show where to start. An assistant follows the exact installation procedure and working rules.

![Three readers and their reading: someone exploring the kit, someone using or extending it, and the assistant following the procedures.](docs/images/who-reads-what.svg)

*People start here and use the guides. The assistant follows INSTALL.md and PROTOCOL.md.*

| File | When to open it |
|---|---|
| [Install guide](docs/INSTALL-GUIDE.md) | Follow the first conversation and check your setup. |
| [Usage guide](docs/USING.md) | Start a project, work through a task or change a setting. |
| [INSTALL.md](INSTALL.md) | Follow the exact installation, update and undo procedure. |
| [PROTOCOL.md](PROTOCOL.md) | Read the working rules the assistant uses in every project. |
| [HISTORY.md](HISTORY.md) | Check what changed in a release. |
