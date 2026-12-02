# Design choices of the kit hub

This page records the choices behind the look and behaviour of the kit hub, and why each was made. Read it before you
change the hub or make a theme, so you know which choices are deliberate. How themes and design tokens work is in
[THEMING.md](THEMING.md).

Each choice names where it came from: the owner's review of the hub (with the date of the note), the theming system,
or accessibility needs.

## The hub saves things itself

- **No text to copy into a chat.** Every control either saves at once through the hub's own service, or adds a task
  to the project, which the assistant picks up. Source: owner's review, 30 November 2026.
- **A saved copy says once that it cannot save.** A file copy of the hub (opened without its service) cannot save, so
  the controls that would save are off, and one notice at the top of the Settings page, of the project settings and
  of a project page with such controls says so in plain words: "This is a saved copy of the hub, so it cannot save
  changes. To change settings, open the Kit hub from its desktop shortcut (or run trail.py serve)." On the Settings
  page a second line says that the settings which only change the look still work in that browser. There is no line
  under each control. Source: owner's review, 30 November 2026.
- **Settings that only change the look** (theme, light or dark, accent, text size, density, motion, name and logo,
  dashboard layout) apply at once. Through the service they are kept in `~/.builder/hub-settings.md`; in a file copy
  they stay in that browser. Source: an earlier review round.
- **The hub reopens where you left it**: the page, the project tab, its view, the opened plan and the scroll position.
  There is no "Open on" setting. An address that names a view wins over the remembered one, and a view that no longer
  exists opens home. Source: owner's review, 30 November 2026.

## Pages, not pop-ups

- **Settings is a page** of the hub with its own address (`#settings/appearance`), a back button and the section list
  at its side. Source: owner's review, 30 November 2026 (twice).
- **Rows open in place.** A change to review, a step of the install plan, a task and a decision each open under their
  own row instead of in a dialog, so the list stays in view. Source: owner's review, 29 November 2026.
- **Change notices live in Settings > Kit setup**, not on the home page. The settings button carries a yellow circle
  with the number of changes waiting; Kit setup carries the same number in the section list. Source: owner's review,
  30 November 2026.

## Names a newcomer understands

- Labels say what something is or does in plain words: "Your saved version" and "The kit's original" instead of
  "approved"; "Adjust the theme" instead of "token overrides"; "Orchestrator mode" instead of "Helpers"; "Use the
  assistant's own setting" instead of "host default". Technical names appear only small, under the plain name, or in
  an "Advanced" detail. Source: owner's review, 29 and 30 November 2026.
- A choice button says what happens: "Keep the text as it is now", "Go back to your saved version", "Go back to the
  kit's original". Source: owner's review, 29 November 2026.
- No line that only repeats how saving works ("Each setting is saved when you change it."): a control shows "Saved" or
  what went wrong beside itself. Source: owner's review, 30 November 2026.

## Settings rows

Every Settings section, and the project settings, is laid out the same way. Source: owner's ruling, 30 November 2026:
"Decide on one design and apply it everywhere."

- **A section** opens with its heading and one intro line under it. Its first row follows, or one group of rows
  (its own sub-heading and intro, then its rows) may lead the section. Nothing else comes before that.
- **A row** has its label on the left, on one line, in a label column of fixed width, and the control on the right.
  What the setting does is a help line directly under the control, in the control column, always in the same style.
  A help line is never beside a control, under the label or above the control.
- **The control fills its column.** Text fields, text areas, drop areas, the email preview and similar blocks take the
  whole width of the control column. Every select shares one width.
- **A switch stands alone** in the control column, and its help line says what it does, like every other row. Two
  related switches in one row (show the logo, show the name) are a labelled pair, in the one pair style.
- **A choice without a sensible default starts with nothing chosen.** The fields that depend on it follow the pick.
  In Send feedback no kind is chosen until the person picks one, and "Open in my email app" stays off until there is
  a kind and a title, with a help line that says so.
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

## Assistants on and off

Settings > Assistants turns the kit on or off for each assistant. Source: owner's review, 30 November 2026.

- **A tab for every assistant the kit supports** (Claude Code, Codex, Antigravity CLI, Grok Build), each with On or Off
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
texts in Settings > Instructions) is edited in one view. Source: owner's rulings, 30 November 2026.

- **Each instruction once.** Each instruction is listed once, with small assistant tags (the name and a dot in
  the assistant's chart colour) for every assistant where it is active.
- **Marks.** A text with an active copy that differs from the kit's original is marked Customized, and a text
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

## The Instructions table

Settings > Instructions shows every instruction as one table, so a person sees at a glance which texts weigh most.
Source: owner's review, 1 December 2026.

- **Groups are roles.** The owner's words: "create the list and the instructions according to roles, keeping common
  ones as global, placing dedicated instructions of roles accordingly". The groups are Global (what every role gets),
  Orchestrator, Helper, Reviewer and On request (skills any role loads only when a task needs them). A skill names its
  groups on a `roles:` line in its front matter; the other texts go by what loads them (`hub_kit.instruction_roles`):
  the role switch and the safety rails of the global file and the hooks are Global, the rest of the global file and
  the protocol are the orchestrator's, a role file belongs to its role, and a language pack is On request. A text of
  two roles shows in both groups with a note, and its tokens count once in the total.
- **A token bar above the table** has one part per group, each as long as the group's tokens and in its own colour
  (`--kh-chart-instr-*`, told apart by the theme check like the chart series). Colour is never the only cue: a legend
  of buttons names each group with its tokens, and each part has the same words as its accessible label and its
  tooltip. Selecting a group, by its part or its
  legend button, shows that group's instructions as the parts and in a list with their tokens, and filters the table
  to the group; selecting it again, the bar again, or All groups goes back.
- **Token counts are estimates**, made like the session start context on a project page (`trail.CTX_DIV`, about 3.8
  characters per token), so they are shown with ≈ and read aloud as "about n tokens". An instruction weighs as much as
  its largest active copy; a removed copy weighs nothing.
- **+ Instruction and + Skill** stand side by side above the table. Each opens its own form in place under them, one
  form at a time, with Cancel at the bottom left and Add it at the bottom right.
- **Each row** starts with a mark in each of its groups' colours, followed by its name, marks and assistant tags,
  origin (Kit default for unchanged texts and Custom for edited or added texts), priority, a bar that compares its
  token weight with the largest instruction, and Edit. Priority shows when an assistant reads the text (1 Always,
  2 At start, 3 When needed, 4 On request). Edit opens the full-width view described in "Editing a kit text". On a
  phone, origin, priority and weight move under the name.
- **Select Instruction, Origin, Priority or Weight** in the sticky header to sort by that column, then select it
  again to reverse the sort. Origin puts Kit default first on the first selection and keeps the heaviest texts first
  within each origin. The table opens with the heaviest instructions first.

The `instr-core` part of `templates/scripts/settings.js` groups rows, totals their weights, and supplies their
origin, priority and sort order. `tests/test_instructions_table.py` runs it in Node and checks that
`hub_kit.estimate_tokens` uses the same divisor as the session start estimate.

## Kit setup says what each step does

Source: owner's review, 1 December 2026.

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

Each kind of control has one look, set by its own design tokens, and is used the same way everywhere. Source: owner's
review, 30 November 2026, and the theming system.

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

A project's name looks like a button because it is the only way into the project. Source: owner's review,
30 November 2026.

## Readable text

- **No text meant to be read is smaller than 14 pixels**: help lines, file paths, dates, table cells and chart labels.
  Only the number inside a badge or a counter may be 12 pixels, never less. The floor is part of the type scale
  (`--kh-size-floor`, `--kh-size-floor-micro`), so it holds at every text size a user can pick, and every theme
  inherits it. Source: owner's review, 30 November 2026; accessibility.
- **Text contrast is at least 4.5 to 1** against its background (WCAG AA), in light and dark mode, in every shipped
  theme; large text and the edges of controls at least 3 to 1. Quiet text is quieter by colour, never by being too
  pale to read. Source: owner's review, 30 November 2026; accessibility.
- `trail.py theme check` measures both and refuses a theme that falls short. Source: owner's review,
  30 November 2026.
- File paths show in the code style, one per line when there are several. Source: owner's review, 30 November 2026.

## Tables and lists

- Every table header stays in view while its rows scroll. Source: owner's review, 30 November 2026.
- An opened row shows its whole title and its details sit under the row's main column, never under the narrow columns
  before it. A closed row may cut a long title, with the full text on hover. Source: owner's review, 30 November 2026.
- Decisions show in one table style in every view (number, date, decision, why or state). Source: owner's review,
  30 November 2026.
- After a compaction the decision list shows the record as it is now: each summary line once, marked Compacted, opening
  to the originals it covers. Entries added since the last compaction carry a New mark, and the tab counts them.
  Archived lessons say why they left (merged into another, or retired). Source: owner's review, 30 November 2026.
- A tag filter shows the ten most used tags and keeps the rest behind More tags; a chosen tag stays in view. Source:
  owner's review, 30 November 2026.

## The decision trail map

The map fills the space it has and moves like a canvas: drag to pan, the wheel to zoom, arrows and the plus and minus
keys from the keyboard. Reviews and compactions are thin markers on the line, not decision boxes, and a replaced
decision is drawn as replaced. Source: owner's review, 30 November 2026.

## Files

A file previews in the form that fits it: Markdown rendered, an HTML page rendered in a frame where its scripts never
run, images, PDFs, text and code with line numbers, JSON lists and CSV as tables. Any other file shows its type with
Open and Download. Source: owner's review, 30 November 2026.

## Themes and white label

- The look is built only from design tokens in three layers (base, semantic, component), so a theme changes the look
  without touching the page. Source: the theming system.
- A user can set a logo (SVG, PNG, JPEG, WebP, GIF, AVIF or ICO, or a bundled symbol) and choose to show the logo, the name or both; one of them
  always stays on. There is no size limit for the person. A large photo is cropped and shrunk in the browser, and the service still refuses a stored file above 512 KB. An uploaded SVG is cleaned of scripts and outside links before it is saved. Source: owner's review,
  2 December 2026; security.
