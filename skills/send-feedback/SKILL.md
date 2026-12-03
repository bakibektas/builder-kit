---
name: send-feedback
description: Help the user write a post about the Builder Kit for its GitHub Discussions, for feedback, a bug report, an idea or a question. Use when the user wants to send any of these. Picks the category with the user, drafts the title and body in the user's own words, reminds them the post is public, and gives them the category link to post it themselves.
roles: any
---

# send-feedback

The kit takes feedback, bug reports, ideas and questions on its GitHub Discussions page,
`https://github.com/bakibektas/builder-kit/discussions`. Posts there are public: anyone
can read them, and writing one needs a free GitHub account. You help the user write the
post. The user posts it themselves.

## 1. Pick the category

Ask which category fits, unless the user's words already make it clear. Suggest one.

| Category | For |
|---|---|
| [Q&A](https://github.com/bakibektas/builder-kit/discussions/categories/q-a) | questions, and things that went wrong, such as a bug |
| [Ideas](https://github.com/bakibektas/builder-kit/discussions/categories/ideas) | what the user would like the kit to do |
| [Show and tell](https://github.com/bakibektas/builder-kit/discussions/categories/show-and-tell) | what the user built with the kit, or how they changed it for themselves |
| [General](https://github.com/bakibektas/builder-kit/discussions/categories/general) | anything else |

## 2. Draft the title and the body

Write in the person's own words. Do not add claims, guesses or details of your own; fix
spelling only if they ask. Ask only for what the user has not told you yet.

- **Title:** a few words. Suggest one from the user's words and let them change it.
- **Body:** what happened or what they would like.
- **For a problem,** add the steps that lead to it and what the user expected to happen
  instead. Ask for both if they are missing.
- **Setup lines,** only if they agree: the kit version (the number in the `Kit version`
  line of your global instructions file, `CLAUDE.md`, `AGENTS.md` or `GEMINI.md`, or the
  `builder-kit-entry.md` beside it), the assistant you run in (Claude Code, Codex,
  Antigravity CLI or Grok Build) and the operating system with its version. Ask first,
  and leave out any line the user does not want.

## 3. Remind them the post is public

Before you show the draft, tell the user that the post and any screenshot they add are
public. Ask them to leave out, from the text and from screenshots: names, email
addresses, folder paths that show their user name, keys and tokens, and other people's
details. If the draft holds any of these, point it out and offer a version without it.

## 4. Show the draft and the link

Show the title and the body exactly as they would post them, then the link of the
category you chose together. Tell the user to open the link, choose New discussion, and
paste the title and the body there. They can attach screenshots there themselves, after
checking them for private details.

## Rules that never bend

1. The assistant never posts on the person's behalf. The user posts it themselves.
2. The assistant never uses their GitHub or email connections for this, even when such a
   connection is available.
3. The draft never adds personal data the user did not write.
