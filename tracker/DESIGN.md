# Design choices of the kit hub

This page records the choices behind the look and behaviour of the kit hub, and why each was made. Read it before you
change the hub or make a theme, so you know which choices are deliberate. How themes and design tokens work is in
[THEMING.md](THEMING.md).

## The hub saves things itself

- **No text to copy into a chat.** Every control either saves at once through the hub's own service, or adds a task
  to the project, which the assistant picks up.
- **A saved copy says once that it cannot save.** A file copy of the hub (opened without its service) cannot save, so
  the controls that would save are off, and one notice at the top of the Settings page, of the project settings and
  of a project page with such controls says so in plain words: "This is a saved copy of the hub, so it cannot save
  changes. To change settings, open the Kit hub from its desktop shortcut (or run trail.py serve)." On the Settings
  page a second line says that the settings which only change the look still work in that browser. There is no line
  under each control.
- **Settings that only change the look** (theme, light or dark, accent, text size, density, motion, name and logo,
  dashboard layout) apply at once. Through the service they are kept in `~/.builder/hub-settings.md`; in a file copy
  they stay in that browser.
- **The hub reopens where you left it**: the page, the project tab, its view, the opened plan and the scroll position.
  There is no "Open on" setting. An address that names a view wins over the remembered one, and a view that no longer
  exists opens home.

## Pages, not pop-ups

- **Settings is a page** of the hub with its own address (`#settings/appearance`) and the section list at its side.
  It has no heading or back link of its own: the header names it, "Kit hub | Settings", next to the logo.
- **The gear closes what it opened.** While Settings shows, the gear is an X named "Close settings". It returns to the
  view Settings was opened from (home, or a project with its tab and scroll position), and so does Escape when no
  field, popup or question has the focus. The browser's Back button works as on any page, and the logo or product
  name always goes home.
- **The search box follows the page.** In Settings it searches the settings (row names, help lines and values across
  every section) and keeps its own text; leaving Settings brings back the project search with its text.
- **Popups open on top.** An info popup opens in the browser's top layer beside its button and stays inside the
  window, so no panel, table or row that clips its content can cut it.
- **Rows open in place.** A change to review, a step of the install plan, a task and a decision each open under their
  own row instead of in a dialog, so the list stays in view.
- **Change notices live in Settings > Kit setup**, not on the home page. The settings button carries a yellow circle
  with the number of changes waiting; Kit setup carries the same number in the section list.

## Names a newcomer understands

- Labels say what something is or does in plain words: "Your saved version" and "The kit's original" instead of
  "approved"; "Adjust the theme" instead of "token overrides"; "Orchestrator mode" instead of "Helpers"; "Use the
  assistant's own setting" instead of "host default". Technical names appear only small, under the plain name, or in
  an "Advanced" detail.
- A choice button says what happens: "Keep the text as it is now", "Go back to your saved version", "Go back to the
  kit's original".
- No line that only repeats how saving works ("Each setting is saved when you change it."): a control shows "Saved" or
  what went wrong beside itself. "Saved" fades about four seconds later and is then removed, so a screen reader does
  not read it again; with reduced motion it goes without the fade. What went wrong and a question stay.

## Settings rows

Settings and project settings use the same row layout, so people can look in the same place for a control and its help.

- **A section** opens with its heading and one intro line under it. Its first row follows, or one group of rows
  (its own sub-heading and intro, then its rows) may lead the section. Nothing else comes before that.
- **A row** has its label on the left, on one line, in a label column of fixed width, and the control on the right.
  What the setting does is a help line directly under the control, in the control column, always in the same style.
  A help line is never beside a control, under the label or above the control.
- **The control fills its column.** Text fields, text areas and similar blocks take the whole width of the control
  column. Every select shares one width.
- **A switch stands alone** in the control column, and its help line says what it does, like every other row. Two
  related switches in one row (show the logo, show the name) are a labelled pair, in the one pair style.
- **A choice without a sensible default starts with nothing chosen.** The fields that depend on it follow the pick.
- **A link that leaves the hub** goes only to an http or https address and opens in a new window with
  `rel="noopener noreferrer"`. The Feedback button and Send feedback open the kit's GitHub Discussions this way; the
  hub sends no feedback itself.
- **A group of rows inside a section** (such as "Name and logo") has one sub-heading style and its own intro line.
- **A "?" button** is the only popup of its kind on a settings page. It is a real button, with an accessible name,
  placed in a heading. It opens on click and on Enter or Space, and closes on Escape, a click outside, or a second
  click. A click inside the popup does not close it, and focus stays on the button. `infoButton` in
  `templates/scripts/settings.js` is the only builder, and `tests/test_settings_rows.py` fails when another function
  builds that popup.

Why one layout: the meaning of a setting is always in one place, so a person learns where to look once; labels in
one column can be scanned down the page; and a shared builder stops each new section from copying whatever layout
was nearest. In the code, `row()` and `pair()` in `templates/scripts/settings.js` are the only builders of a row, and
`tests/test_settings_rows.py` fails when a section builds a row, a help line or a label column by hand, gives a switch
a label of its own, or leaves a text field narrower than its column. It also renders the hub in a browser and checks
every row it draws.

Instructions, Skills and Hooks share one list builder, `listTable()` in the same file. Each page passes its own
rows. The builder draws the token bar, the sticky sortable header and the rows, including the edit view under a row.
`tests/test_instructions_table.py` fails when one of those pages draws its list any other way.

## Assistants on and off

Settings > Assistants turns the kit on or off for each assistant.

- **A tab for every assistant the kit supports** (Claude Code, Codex, Antigravity (app and terminal), Grok Build), each with On or Off
  beside its name, so a person sees at once which assistants have the kit.
- **The switch comes first.** At the top of each tab, the row "Builder Kit for <name>" holds a switch, with a help line
  that says what On or Off means for that assistant. An assistant that is off shows only this row and its state; the
  rest of its tab appears once it is on.
- **Turning on checks first.** The first time, the hub asks whether the assistant is installed. When it is, the kit is
  installed for it and the files written are listed. When it is not, two choices open under the row: "Show where it is
  installed" (a path field; when the place is not the assistant's, the installer's own words say why) and "How to
  install it" (the maker's page as a link and the install command for this computer, with a Copy button for the
  command only).
- **Turning off asks first, in place.** "Are you sure?" opens under the row, never as a browser dialog. It says what is
  removed (the kit's instructions, skills, role files and hooks for that assistant) and what stays (the person's own
  texts, and a backup in `~/.builder/backups` that turning on again puts back), with Cancel at the left and Turn off at
  the right.

## Editing a kit text

Every text that has a kit original (the paragraphs of the global files, the skills, role files and the other kit
texts in Settings > Instructions) is edited in one view.

- **Each instruction once.** Each instruction is listed once. The Assistants column holds one coloured dot, in
  that assistant's chart colour, for every assistant where it is active. The dot's name is its label and its tooltip.
- **Marks.** A text with an active copy that differs from the kit's original is marked Customised, and a text
  the person added is marked Yours.
- **One column per assistant.** Under the text's name and description, the edit view shows one column for each
  enabled assistant that has the text, side by side where they fit and stacked on a phone. Each column holds the
  assistant's name, its file path, the difference between the kit's original and that assistant's copy, open as the
  view opens (removed lines red, added lines green, a summary line, unchanged lines folded), and its own "Restore kit
  version". A copy that is the kit's original says so in its column.
- **Under the columns**, "Edit the text" (it opens one text box for the shared text and becomes "Hide the text") and
  "Restore all"; then the text box when it is open; then "Cancel" at the bottom left and "Save" at the bottom right.
  Save stays off until the text changed.
- **Save writes every copy.** The copies are identical by default, and Save writes the text in the box to every
  assistant's copy that holds it. Once the box holds a change, it is compared with the kit's original under the box.
  Hooks and role files are worded for each assistant on its own, so for them the box edits the copy of one assistant,
  picked above the box, and Save writes only that copy.
- **Restore kit version** asks once, naming the copy, then puts the kit's original back in that assistant's copy only.
  **Restore all** asks once, naming the copies, then does the same for every copy that differs. Like every save of the
  hub, both keep a backup of each file and record the write, so the check for changed kit texts stays right. Codex and
  Grok Build share one skills folder, so their columns show the same file and a restore there restores both. There is
  no way to copy one assistant's text over another's.

A paragraph the user wrote has no kit original, so its view lists the files and opens with the text box and the same
action row. The user's own skills keep their two fields (when to use it, its steps), and the change review keeps its
own choices and offers no edit. In the code, `instRow()` in `templates/scripts/settings.js` builds this view, and
`tests/test_settings_rows.py` fails when another function builds its parts or when the difference hides behind a
toggle.

## The shared settings table

Settings lists instructions, skills and hooks on three pages, in that order, and each page draws its list through
the one builder `listTable()`.

- **Instructions** keeps the texts that are instructions: the global file's paragraphs, the protocol sections, the
  role files, the language pack and the owner's own paragraphs. User personalisation stays at the top. The add
  button is + Instruction.
- **Skills** lists every skill, the kit's and the owner's. A skill's role groups come from its `roles:` line. The
  add button is + Skill.
- **Hooks** lists the kit's hook entries, one row per assistant: what each runs, on which event, for which assistant.
  Origin is Kit default or Custom when the owner changed it. Priority is the event order (1 Session start, 2 Before
  a tool, 3 After a tool, 4 Stop). Weight is the tokens a hook adds to the conversation, or none, and none sorts
  last. Edit shows the entry and can turn that one check off or restore the kit's version, through the same save as
  the other texts. It never runs the check. The page's intro line says hooks are small checks the assistant runs by
  itself. Hooks has no add button.
- **The columns**, in order, are Name (Instruction on the Instructions page), Assistants, Role, Origin, Priority,
  Weight and Edit. Assistants is one coloured dot per assistant that has the text, with the assistant's name as the
  dot's label and tooltip, and a colour key under the header. Role shows each row's groups as a small mark in the
  group's colour with its name. The Role header is a dropdown (All roles, then each group with its token total) that
  filters the table and the token bar. Texts any role loads on request show Any role, in a neutral colour, and form
  one neutral part of the token bar. On request is not a role group. Priority "3 Kit ritual" is a skill of the kit's
  own routine that a role runs when its task needs it. On a narrow screen, Assistants, Role, Origin, Priority and
  Weight move under the name.
- **The token bar** stays above each page's own rows. Its heading is Token counts. Each part keeps its tooltip, and
  selecting a part selects that group, in step with the Role dropdown. The legend chips above the table are gone.
- **The add button** of Instructions and of Skills sits on the page heading's line, aligned to the end. The form it
  opens appears under the heading. One form is open at a time.
- **Sorting** is per page. Select the name, Origin, Priority or Weight to sort, then select it again to reverse.
  The table opens with the heaviest rows first. A row with no weight sorts last.
- **An older link** that opened a skill or a hook on Instructions opens that row's page instead.

Token counts are estimates, made like the session start context on a project page (`trail.CTX_DIV`, about 3.8
characters per token). The `instr-core` part of `templates/scripts/settings.js` groups rows and supplies origin,
priority and sort order. `tests/test_instructions_table.py` runs it in Node.

## Kit setup says what each step does


- The plan's intro line says in one sentence what the plan is: "Update to kit 3.0.0, planned 30 Nov: the changes below
  are waiting for you."
- The main action is "Update the kit files", with the help line "The installer listed above exactly what it would
  change. This backs up each file first, then makes those changes."
- "Check the setup" says what it checked, from the installer's own report: "Checked 54 kit files: all match the kit's
  text or your approved versions", or how many differ with the installer's line for each. A report the hub cannot
  read shows word for word under "The installer could not check the setup."
- In the Installed block, role files and hooks that are not installed carry a help line saying that they are optional
  and how to turn them on.

## One look per kind of control

Each kind of control has one look, set by its own design tokens, and is used the same way everywhere.

| Kind | Look | Used for |
| --- | --- | --- |
| Primary button | filled in the accent | the one main action of a place, such as Update the kit files |
| Secondary button | outlined | every other action |
| Tab | text with a line under the chosen tab | a project's sections |
| Second-level tab | the same, smaller, inside a tab | views inside a section, such as List, By area, Ledger, Trail map; one tab per assistant in Settings > Assistants |
| Segmented control | buttons joined on a track | a choice between two or three settings, such as light or dark |
| Filter chip | small rounded outline | filtering a list by a tag or a state |
| Back button | outlined with a left arrow | back to all projects, back to all research |
| Project link | outlined like a button | a project's name in the projects table, the only way into the project |
| Switch | a sliding toggle | a setting that is on or off |
| Colour control | a swatch beside its colour code, kept in step both ways | every colour setting |

A project's name looks like a button because it is the only way into the project.

## Readable text

- **No text meant to be read is smaller than 14 pixels**: help lines, file paths, dates, table cells and chart labels.
  Only the number inside a badge or a counter may be 12 pixels, never less. The floor is part of the type scale
  (`--kh-size-floor`, `--kh-size-floor-micro`), so it holds at every text size a user can pick, and every theme
  inherits it.
- **Text contrast is at least 4.5 to 1** against its background (WCAG AA), in light and dark mode, in every shipped
  theme; large text and the edges of controls at least 3 to 1. Quiet text is quieter by colour, never by being too
  pale to read.
- `trail.py theme check` measures both and refuses a theme that falls short.
- File paths show in the code style, one per line when there are several.

## Tables and lists

- Every table header stays in view while its rows scroll.
- An opened row shows its whole title and its details sit under the row's main column, never under the narrow columns
  before it. A closed row may cut a long title, with the full text on hover.
- Decisions show in one table style in every view (number, date, decision, why or state).
- After a compaction the decision list shows the record as it is now: each summary line once, marked Compacted, opening
  to the originals it covers. Entries added since the last compaction carry a New mark, and the tab counts them.
  Archived lessons say why they left (merged into another, or retired).
- A tag filter shows the ten most used tags and keeps the rest behind More tags; a chosen tag stays in view.

## The decision trail map

The map fills the space it has and moves like a canvas: drag to pan, the wheel to zoom, arrows and the plus and minus
keys from the keyboard. Reviews and compactions are thin markers on the line, not decision boxes, and a replaced
decision is drawn as replaced.

## Files

A file previews in the form that fits it: Markdown rendered, an HTML page rendered in a frame where its scripts never
run, images, PDFs, text and code with line numbers, JSON lists and CSV as tables. Any other file shows its type with
Open and Download.

## Themes and white label

- The look is built only from design tokens in three layers (base, semantic, component), so a theme changes the look
  without touching the page.
- A user can set a logo (SVG, PNG, JPEG, WebP, GIF, AVIF or ICO, or a bundled symbol) and choose to show the logo, the name or both; one of them
  always stays on. A large photo is cropped and shrunk in the browser without an upload limit on the original. The service
  refuses a stored file above 512 KB. It removes scripts and outside links from an SVG before saving it.
