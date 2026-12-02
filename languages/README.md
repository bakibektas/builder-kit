# Language packs

A language pack is one file that holds the words a project's records use and the phrases the assistant says: the names of the note files and folders, the headings and labels inside the notes, the short keywords of decision entries, the tag words and a few fixed sentences. The hub's buttons and labels are not in the pack. They live in `languages/interface/`, and the install copies them to `builder-interface/` beside the global entry, where the assistant is not sent. English is the reference pack. The other packs are machine-translated, and corrections are welcome.

## Two languages

The kit keeps two language settings, both chosen at install from the language you speak:

- **Language** is the language your assistant talks to you in, and the language of the kit hub's buttons, labels and settings.
- **Records language** is the language of your project notes: the names of their folders and files, their headings and what is written in them. It is the default for new projects. You can choose a different one from the language you talk in, for example to talk in Turkish and keep the notes in English.

You can change both later in the kit hub's settings, or by asking your assistant.

## All packs are installed

The install copies every pack into a `builder-languages/` folder beside the kit's instructions, for each assistant you set up. The hub's buttons and labels are copied from `languages/interface/` to `builder-interface/` beside the same instructions, and the assistant is not sent to that folder. The assistant takes every translated word from a pack and never invents its own, so the same notes have the same names in every install. It also recognises notes written under the names of any pack, so it never starts English notes beside Turkish ones. A language without a pack is not offered.

## Each project has its own records language

A project's status note holds a `Records language` line with the code of the language its notes are written in. A new project takes your Records language. A project without the line is read by the name of its status note, else as English.

## Switching a project to another language

Change the Records language on the project's page in the kit hub, or ask your assistant. At the next session in that project, the assistant makes the switch its first task, with the switch-language skill:

1. It commits the notes as they are, so the switch can be undone.
2. It renames the notes folder, the note files and the deliverables folder to the new pack's names.
3. It translates the headings, labels, keywords, tags and the letters in front of decision and question numbers with the packs, and translates the text of each entry. Numbers stay the same.
4. It renames the archive files but keeps their content word for word, because an archive keeps what was written.
5. It sets the project's Records language, commits again and tells you in one line.

The kit hub shows the project throughout, even when a switch stopped half way.

## The packs

| Code | Language | Language in English |
| --- | --- | --- |
| en | English | English |
| zh | 简体中文 | Chinese (Simplified) |
| es | Español | Spanish |
| hi | हिन्दी | Hindi |
| ar | العربية | Arabic |
| pt | Português | Portuguese |
| bn | বাংলা | Bengali |
| ru | Русский | Russian |
| ja | 日本語 | Japanese |
| de | Deutsch | German |
| fr | Français | French |
| tr | Türkçe | Turkish |
| ko | 한국어 | Korean |
| it | Italiano | Italian |
| id | Bahasa Indonesia | Indonesian |
| vi | Tiếng Việt | Vietnamese |
| ur | اردو | Urdu |
| fa | فارسی | Persian |
| mr | मराठी | Marathi |
| te | తెలుగు | Telugu |
| ta | தமிழ் | Tamil |
