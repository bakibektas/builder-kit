# Installing the Builder Kit

Your coding assistant fetches the kit, runs the installer and checks the result. You ask it to explain the kit, choose the settings and approve the files it will change. The assistant follows the exact procedure in [INSTALL.md](../INSTALL.md).

## Before you start

Open a supported assistant on your computer. It needs access to local files and a way to run commands. See [Requirements](../README.md#requirements) for the assistants, Python and the operating systems. If the assistant asks to allow a download, it tells you what it is fetching and why.

## Start with a question

> Can you read about the Builder Kit at `https://github.com/bakibektas/builder-kit` and tell me what it would do if we installed it?

The assistant reads the kit and tells you what it would add, which folders it would write to and how it would work with you. When you want to proceed, say **Go ahead and install it.** This lets it prepare the setup answers and the proposed changes. It asks you to approve those changes before it applies them.

![Installation moves from the first question through setup, plan approval, file verification and a fresh-chat check.](images/install-flow.svg)

*You make the choices. The assistant prepares the plan, installs the files and verifies them.*

## The setup questions

The kit hub is a page in your browser that runs on your computer and displays your project records. The assistant uses what you have already told it and asks for the remaining answers in one message, in your language. Each question comes with a short reason. You can answer in ordinary sentences and say which suggested settings to keep.

![An assistant asks what name to use in replies and what language to use for project notes, explaining both questions.](images/setup-conversation.svg)

*The name is for replies. The records language is for the project files.*

If you choose models yourself, the **orchestrator** leads the conversation, a **helper** does an assigned task, and a **reviewer** checks the result. The **decision audit** model checks a batch of decisions and can tidy the records. A **hook** is an automatic check the assistant's app runs at particular times. A **skill** is a short written routine.

| Question | Why it matters | Starting choice |
|---|---|---|
| Which assistants should use the kit? | Each assistant loads its instructions from a different place. | You pick at least one. |
| Where is an assistant the kit cannot find? | The installer needs the app, program or settings folder to put files where they will load. | The kit asks only if detection needs help. |
| What should the assistant call you? | It uses this name in replies. | You choose. |
| What do you do and what tone would you like? | Your role helps set the detail and your tone shapes how it speaks. | Role left open. Tone is direct, sincere and professional. |
| Which language should replies and the hub use? Which language should new project records use? | You can keep the files in the language your team reads. | English for replies and the hub. Records use the same language unless you choose another. |
| May the main assistant use helpers? Should any assistant work differently? | It can hand off routine tasks when the app allows it. | Orchestrator mode for each assistant. You can choose solo mode. |
| What subscription plans and role models should it use? | Plan names help suggest available models. The role choices set which model does each job. | Plan names are skipped. The lead uses the app's usual model and the other roles use an automatic choice. |

| Question | Why it matters | Starting choice |
|---|---|---|
| How often should the assistant review decisions and tidy lessons? Should another assistant review the decisions? | The counts decide when the assistant revisits earlier work. | Both counts start at ten. The decision review adds a fresh reviewer unless you work solo. |
| Do you want the kit hub and the projects list? | The hub displays project records. The list helps the assistant find other projects and feeds the hub's project view. | Hub on and projects list on. You can turn either off. |
| Do you want files for helper and reviewer roles, and automatic checks? | The role files define the jobs. The checks can flag problems such as a missing review. | Roles and checks are on. The checks default to warn mode. Where the app supports it, you can choose stop mode. |
| Do you want a full project audit or job-search research routine? | These skills support work beyond the daily project routine. | Neither. |
| If you use Claude Code, should it keep chats for a year? | Longer retention keeps older chats available. | Keep the current setting. Choosing yes keeps an existing valid setting too. |
| Where should it look for existing projects, and is there one folder to set up now? | Listing projects helps you see what is there. Setting up a folder adds its changes to the plan. | Neither. Name the folders you want it to use. |

## The plan and your choices

The assistant tells you how many files the plan would add or change, where they would go and what choices you need to make. Ask to see the proposed differences for any file. You can change an answer and ask for a revised plan.

| What is already there | What the plan offers |
|---|---|
| Your own main instruction file | You can keep it and add a line that loads the kit, use the kit's file, or keep yours alone and leave the kit off for that assistant. |
| A kit file you edited | If the kit's copy stayed the same, yours stays in place. If both changed, you choose which version or available merge to use. |
| Paragraphs you only added | The installer keeps them alongside the updated kit text. |
| Your own settings and automatic checks | The installer keeps them when adding the kit's entries. |

When the plan matches your choices, approve it. The installer backs up the files it replaces, applies the approved changes and runs a file check. If a target file changed while you were reading the plan, the assistant shows you a fresh one. [Exact installation and backup steps](../INSTALL.md)

## Where the files go

![Three locations receive files: the assistant's settings, the kit's folder inside your home folder and the project folder.](images/install-folders.svg)

*The project folder holds the records that a later chat can read.*

- **The assistant's settings folders** hold the instructions, working rules, routines, assistant roles, automatic checks, language files and starter records, as laid out in the plan.
- **The kit's folder**, `~/.builder/` inside your home folder, holds the answers, plan, approved copies and backups. It also holds the hub page and the projects list in `projects/projects.md` when enabled.
- **A project named at install time** gets its project instructions, five records and a folder for deliverables. In a fresh chat inside a folder with no status record, the assistant creates just the five records by default. [Exact installation locations](../INSTALL.md)

## Check that it worked

The assistant reports the installer's file check. Open a fresh chat in a project folder to check what the assistant actually loads. Ask **Which project is this, which files did you read, and what is the next step?** Look for the two-word name the assistant signs the notes with. In orchestrator mode the name is followed by `[O]`. In solo mode it appears alone. Compare its answer with the folder you opened.

### Claude Code

Open a local Claude Code session. Check that it can name the instruction file it loaded, usually `CLAUDE.md`, and find a kit routine such as the one that reads the project at session start. Approve any file or command access you want it to have.

### Codex

Open a fresh interactive Codex session. If you enabled automatic checks, open the hooks list with `/hooks` and trust the kit entries you approved. Ask which instructions it loaded. The usual entry is `AGENTS.md`. A file named `AGENTS.override.md` can take precedence, so ask Codex to explain the plan's warning if you see one.

### Antigravity app or terminal tool

The app and the `agy` terminal tool share one setup. In the app, open **Customizations**, then **Installed**, and look for the kit rule and a skill. In a fresh terminal session, ask which rule and skill loaded. If the app offers to import Claude Code or Codex customisations, leave the kit's rules, skills and role files out of the import so each loads once.

### Grok Build desktop app

Reload the window or restart the app. Open **Customize** and check that the kit's rule is always applied and the shared skill appears once. If asked, allow the local plugin, a folder of instructions the app can load. If Claude Code or Codex also has the kit, turn off **Third-Party Imports** under **Settings**, **Agents**, to avoid duplicate rules.

### Grok Build terminal tool

Select **Grok Build** during setup for the terminal tool. The assistant checks it with `grok version` and uses `grok inspect` in a fresh session to check which instructions loaded. Select both setup targets if you use both the app and the terminal. The desktop app can use the kit on its own.

### Kit hub

If you kept the hub on and accepted the offer to make a desktop shortcut, open it. Under **Settings**, then **Kit setup**, look for the installed version and the result of the check. The assistant can also report the result in chat.

![Kit setup shows the installed version, last install date and a successful file match check.](images/hub-setup.webp)

*Kit setup shows the result of the file check.*

## If something goes wrong

- If the assistant cannot fetch the kit, read the reason it reports. If it asks to allow the download, approve it to continue.
- If the plan will not apply, the assistant reports a missing answer, an unsettled choice or a file that changed. Ask it to show the revised plan before applying.
- If the first reply does not have the expected opening, ask which instruction files the fresh chat actually read.
- To undo the install, ask to see the matching backup list and the files the plan created before you decide what to restore or remove. [Undo steps](../INSTALL.md)
- To ask a question or report a problem, post in the kit's [GitHub Discussions](https://github.com/bakibektas/builder-kit/discussions). Posts there are public, so leave out private details; your assistant can help you write the post.

After a successful install, the assistant offers a short version for a [browser or phone](../README.md#browser-and-phone). To start work on your computer, open your project and give your assistant its first request. [Using the Builder Kit](USING.md)
