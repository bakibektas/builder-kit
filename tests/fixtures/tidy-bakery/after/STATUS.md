# Status

<!--
HOW TO USE THIS FILE

The present only: overwrite it freely, never append history here. Cap: about 40 lines.

- Plans: each plan is a block under `## Plans`: `### <plan name>`, then `- Goal:`,
  `- Definition:` (what done looks like), `- Tags:` (area tags), `- State:` (`proposed`,
  `active`, `done` or `parked`), `- Owner:`, `- Started:` and `- Target:` (dates).
  Write the block before adding a task to the plan. Set `State: done` only when the
  definition is met and every task of the plan is done.
- Tasks: `- [ ] [P0] [plan: <plan name>] <title>: <why it matters> (status; owner: <codename>)`.
  Every task names a plan from the list above. Priorities: P0 urgent or blocking, P1 high,
  P2 normal. Statuses: `todo`, `doing`, `review`, `blocked: <reason>`, `done <date>`.
- Under a task, indented: one `- Accept: <requirement>` line per requirement, written
  before any work starts; one `- Review:` line: `none`, `requested`, `passed by <name>,
  <date>` or `failed by <name>, <date>`; and one `- Worked: <date> <codename> (<role>)`
  line each time someone starts or finishes a turn of work on it (role: `orchestrator`,
  `helper` or `reviewer`).
- Finished work moves to `review` with `Review: requested`. The reviewer checks every
  Accept line, writes the findings in JOURNAL and sets the Review line. A task becomes
  done only when every Accept line is met and its review passed; a failed review sends
  it back to `doing`.
- A task marked `(asked from the kit hub)` is a utility task the user added on the kit
  hub's page, such as compacting a record. It belongs to the Maintenance plan. Pick it up
  like any other task.
- A completed task can leave this list once its title, completion date and outcome are
  saved in JOURNAL or another project task history.
- In every record, refer to people by role, never by name, and keep personal data out.
- Delete the EXAMPLE blocks in these records once real content exists.
- The Project block is this folder's identity. Project id: a short name plus the setup
  date, e.g. `cnc-plotter-2026-09-17`.
- Name, About and Works with are optional and can be filled in as the project develops.
- Records language: the code of the language these records are written in, e.g. `en` or
  `tr`. Their names and words come from that language pack. To change it, ask the
  assistant or use the project's settings in the kit hub; the switch-language skill
  renames and translates the records.
- If questions to the user are open, add a `## Needs from you` section that lists
  them by their `Q-<n>` number and title, one line each. The question itself lives as an
  OPEN entry in DECISIONS. Remove the line once the answer is recorded there.
-->

## Project
**Project id:** corner-bakery-2026-11-02
**Project root:** {root}
**Name:** Corner Bakery website
**About:** Website for a neighbourhood bakery: menu, opening hours, photos and contact.
**Works with:** none
- Records language: en

## Now
**Focus:** Launch the site before the Christmas orders start.
**Next action:** Answer Q-1 on online pre-orders.
**Blocked on:** nothing

## Needs from you
- Q-1: Offer online pre-orders for weekend cakes?

## Plans
### Website launch
- Goal: The bakery's site is live with menu, hours, photos and contact.
- Definition: All pages pass the owner's phone check and the site is published on Netlify.
- Tags: product, code
- State: active
- Owner: orchestrator
- Started: 2026-11-02
- Target: 2026-12-10

### Maintenance
- Goal: Keep the project records short and exact.
- Definition: Ongoing.
- Tags: process
- State: active
- Owner: orchestrator
- Started: 2026-11-30
- Target: none

## Tasks
- [ ] [P0] [plan: Website launch] Allergen filter on the menu page: customers asked for it (doing; owner: orchestrator)
  - Accept: the filter hides every product that contains the chosen allergen
  - Review: none
- [ ] [P1] [plan: Website launch] Owner's alt text for all photos: the owner's ruling of 21 Nov (todo)
  - Accept: every photo has alt text the owner approved
  - Review: none
- [x] [P1] [plan: Maintenance] Compact decisions and lessons: 11 lessons since the last tidy mark (done 2026-11-30; owner: helper)
  - Accept: the eight checks of tidy-records pass and the report shows each one
  - Accept: only DECISIONS.md, LESSONS.md and their two archives changed
  - Review: passed by reviewer, 2026-11-30
  - Worked: 2026-11-30 helper (helper)
  - Worked: 2026-11-30 reviewer (reviewer)
