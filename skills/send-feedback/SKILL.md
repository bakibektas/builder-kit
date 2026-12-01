---
name: send-feedback
description: Write and send feedback about the Builder Kit to feedback-address-removed@example.invalid, the kit's address for feedback, a bug report, a feature request or a question. Use when the user asks to send any of these. Writes the email in the kit's fixed format, shows the user the whole email and its attachments, and sends it only after the user says yes, through the user's own email connection or a mailto link.
roles: on-request
---

# send-feedback

The user can send the kit's makers four kinds of message: a bug report, a feature
request, feedback, or a question. Every message goes to one address, feedback-address-removed@example.invalid. A
program sorts that mailbox by reading each email's subject and its last block of lines,
so the email must follow the format below exactly. You write the email, the user reads
all of it, and nothing is sent until the user says yes.

## The format

This is the whole email. Words in angle brackets are filled in; everything else stays as
it is, letter for letter.

```text
To: feedback-address-removed@example.invalid
Subject: [Builder Kit] <Bug report | Feature request | Feedback | Question>: <short title>

<the user's text>

Steps to reproduce: <bug reports only>
What I expected: <bug reports only>
Screenshots: <n> attached

--- builder-kit-feedback v1 ---
type: bug | feature | feedback | question
title: <short title>
kit: <kit version>
assistant: <Claude Code | Codex | Antigravity CLI | Grok Build> <version if known>
os: <Windows 11 | macOS 15 | Linux (Ubuntu 24.04)>
hub-theme: <theme name>
language: <interface language code>
records-language: <code>
sent-by: assistant
--- end ---
```

- The subject names one kind, and `type:` gives the same kind in one word: Bug report is
  `bug`, Feature request is `feature`, Feedback is `feedback`, Question is `question`.
- The two lines `Steps to reproduce:` and `What I expected:` are for bug reports only.
  Leave both out of any other kind of message.
- `Screenshots:` gives the number of files attached. Leave the line out when nothing is
  attached.
- The block from `--- builder-kit-feedback v1 ---` to `--- end ---` is the technical
  block. It always ends the email.

## 1. Ask what to send

Ask only for what the user has not told you yet.

1. **The kind.** If it is not clear which of the four kinds the user means, ask.
2. **A short title**, a few words. Suggest one from the user's own words and let them
   change it.
3. **The text.** Use the user's own words. Do not add claims, guesses or details of your
   own; fix spelling only if they ask.
4. **For a bug report,** the steps that lead to the problem and what the user expected to
   happen instead. Ask for both if they are missing.
5. **Attachments.** Ask whether the user wants to add screenshots or other files. Attach
   only files the user names or gives you.

## 2. Fill in the technical block

Take each value from what you can see. When you cannot find one, write `unknown`; never
guess.

- `kit:` the number in the `Kit version` line of your global instructions file
  (`CLAUDE.md`, `AGENTS.md` or `GEMINI.md`, or the `builder-kit-entry.md` beside it).
- `assistant:` the name of the assistant you run in: Claude Code, Codex, Antigravity CLI
  or Grok Build. Add its version only if you already know it.
- `os:` the operating system you run on, with its version when you know it: `Windows 11`,
  `macOS` with its major version such as `macOS 15`, or `Linux` with its distribution and
  version in brackets such as `Linux (Ubuntu 24.04)`.
- `hub-theme:` the `Theme:` line under `## Appearance` in `~/.builder/hub-settings.md`.
  When the file or the line is missing, write `default`.
- `language:` the `Interface language:` line in the same section of that file. When it is
  missing or reads `auto`, use the code in the `Language` line of the preferences block in
  your global instructions file.
- `records-language:` the code in the `Records language` line of that preferences block.
- `sent-by:` always `assistant`.

The email never adds personal data the user did not write: no name, email address,
project name, folder path or file content, unless the user put it in their own text. If
the user asks you to leave the technical lines out, keep `type:`, `title:` and `sent-by:`
between the two marker lines and leave the others out.

## 3. Show the whole email and ask

Show the user the complete email exactly as it will be sent: the `To:` line, the subject,
the body and the technical block. Below it, list each attachment by its file name. Then
ask one question: "Shall I send this to feedback-address-removed@example.invalid?"

- Only a clear yes sends it. If the user asks for a change, make it, show the whole email
  again and ask again.
- The user's yes covers only the email they saw. If anything changes after it, ask again.
- A request made earlier, such as "just send it", does not replace this step. The skill
  never sends anything the user has not seen.

## 4. Send it

**When you have the user's own email connection,** for example a Gmail or Outlook
connector that sends mail from the user's account, send the email through it: to
feedback-address-removed@example.invalid only, with the subject and body exactly as shown and the listed files
attached. If the connection can only make a draft, make the draft and tell the user to
open it and press send. Afterwards say in one line what was sent, or that the draft waits.

**Otherwise,** give the user a mailto: link that opens a new email in their own email app
with the address, the subject and the body filled in:

```text
mailto:feedback-address-removed@example.invalid?subject=<the subject>&body=<the body>
```

- Percent-encode the subject and the body, so the link survives: a space becomes `%20`, a
  line end `%0D%0A`, and `&`, `?`, `#`, `%` and `+` become `%26`, `%3F`, `%23`, `%25` and
  `%2B`.
- A mailto: link cannot carry files. Tell the user which files to attach, with the folder
  each one is in.
- Some email apps cut a long link. Show the plain text of the email as well, and tell the
  user to paste it in if the body arrives shortened.

## Rules that never bend

1. feedback-address-removed@example.invalid is the only recipient: no other address, no copy and no blind copy.
2. The skill never sends anything the user has not seen, and sends nothing without their
   yes.
3. The skill never adds personal data the user did not write.
4. It sends each email once. If sending fails, say so and offer the mailto: link instead;
   do not retry on your own.
