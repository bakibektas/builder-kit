# Example: one compaction, before and after

A small project, a website for a neighbourhood bakery, after four weeks: 13 numbered
decisions, 3 rulings by the owner, 1 open question and 11 lessons. With the eleventh lesson
the count passed ten, so the orchestrator opened the task `Compact decisions and lessons` in
the Maintenance plan and a helper ran this skill.

## Decisions before

```text
2026-11-25 | OPEN | Q-1: Offer online pre-orders for weekend cakes? | OPTIONS: Q-1-A) yes, through an order form; Q-1-B) no, orders stay by phone | RECOMMEND: Q-1-B | WHY ASKED: the owner mentioned it; a form needs spam protection and a way to confirm orders | TAGS: product
2026-11-24 | agent-decision | D13: Netlify builds with Node 22 | WHY: Eleventy 3 needs Node 18 or newer; 22 is the current long-term release | TAGS: code, release
2026-11-21 | user-request | Every photo gets alt text written by the owner | WHY: the owner wants the descriptions in the shop's own words
2026-11-20 | agent-decision | D12: Add an allergen filter to the menu page | WHY: customers asked for it in the shop | TAGS: product
2026-11-18 | agent-decision | D11: The contact form becomes a mailto link | WHY: 40 spam messages in one week through Netlify Forms | REVISES: D9 | TAGS: code
2026-11-17 | user-request | No cookie banner and no tracking of any kind | WHY: the owner refuses tracking | TAGS: legal
2026-11-16 | agent-decision | Batch review D1-D10 (self review only): 10 kept, 0 improved, 0 changed, 0 pending. Changes: none | WHY: batch review
2026-11-15 | joint | D10: One serif font for headings, the system sans font for text | WHY: loads fast and matches the shop sign | TAGS: design
2026-11-13 | agent-decision | D9: The contact form runs on Netlify Forms | WHY: no server needed; 100 messages a month are free | TAGS: code
2026-11-12 | agent-decision | D8: Add an allergen column to the menu CSV | WHY: EU rules require allergen information for food that is sold | TAGS: data, legal
2026-11-10 | agent-decision | D7: The menu CSV uses commas, UTF-8 and a header row | WHY: the ordering partner's tool reads only comma CSV | REVISES: D4 | TAGS: data
2026-11-09 | agent-decision | D6: After looking at several options and talking it through, we basically decided that going forward the opening hours should be written once in a data file and used on every page, rather than typing them on each page, mainly so that they never disagree again | WHY: they were wrong on two pages last week | TAGS: content, data
2026-11-08 | agent-decision | D5: Host the site on the Netlify free plan | WHY: free, and it publishes on every push to Git | TAGS: release, cost
2026-11-06 | agent-decision | D4: Export the menu CSV with semicolons | WHY: German Excel opens semicolon files with a double click | TAGS: data
2026-11-05 | agent-decision | D3: The menu lives in one CSV file that the owner edits | WHY: the owner already keeps the menu in a spreadsheet | OPTIONS: A) one CSV file; B) a hosted content system | CHOSE: A | TAGS: data
2026-11-04 | joint | D2: Use the shop's own photos, no stock images | WHY: the owner wants real bakes on the site | TAGS: design, content
2026-11-03 | user-request | Prices are shown with VAT included | WHY: consumer prices in Germany must include VAT | TAGS: legal
2026-11-02 | agent-decision | D1: Build the site as static pages with Eleventy | WHY: no server to look after; the owner edits Markdown | OPTIONS: A) Eleventy static pages; B) WordPress | CHOSE: A | TAGS: code
```

## Decisions after

```text
2026-11-30 | agent-decision | Tidy: 1 tagged, 1 shortened, 3 merged into 1, 2 archived as replaced; lessons: 4 merged into 2, 1 retired | WHY: tidy | TAGS: process
2026-11-25 | OPEN | Q-1: Offer online pre-orders for weekend cakes? | OPTIONS: Q-1-A) yes, through an order form; Q-1-B) no, orders stay by phone | RECOMMEND: Q-1-B | WHY ASKED: the owner mentioned it; a form needs spam protection and a way to confirm orders | TAGS: product
2026-11-24 | agent-decision | D13: Netlify builds with Node 22 | WHY: Eleventy 3 needs Node 18 or newer; 22 is the current long-term release | TAGS: code, release
2026-11-21 | user-request | Every photo gets alt text written by the owner | WHY: the owner wants the descriptions in the shop's own words | TAGS: content
2026-11-20 | agent-decision | D12: Add an allergen filter to the menu page | WHY: customers asked for it in the shop | TAGS: product
2026-11-18 | agent-decision | D11: The contact form becomes a mailto link | WHY: 40 spam messages in one week through Netlify Forms | REVISES: D9 | TAGS: code
2026-11-17 | user-request | No cookie banner and no tracking of any kind | WHY: the owner refuses tracking | TAGS: legal
2026-11-16 | agent-decision | Batch review D1-D10 (self review only): 10 kept, 0 improved, 0 changed, 0 pending. Changes: none | WHY: batch review
2026-11-15 | joint | D10: One serif font for headings, the system sans font for text | WHY: loads fast and matches the shop sign | TAGS: design
2026-11-12 | agent-decision | D3, D7, D8: The menu lives in one CSV file the owner edits: commas, UTF-8, a header row and an allergen column (D7 replaced D4's semicolons) | WHY: the owner keeps the menu in a spreadsheet; the ordering partner's tool reads only comma CSV; EU rules require allergen information | TAGS: data, legal | COMPACTED: docs/decisions-archive.md 2026-11-30
2026-11-09 | agent-decision | D6: Opening hours are written once in a data file and used on every page | WHY: they were wrong on two pages last week | TAGS: content, data | COMPACTED: docs/decisions-archive.md 2026-11-30
2026-11-08 | agent-decision | D5: Host the site on the Netlify free plan | WHY: free, and it publishes on every push to Git | TAGS: release, cost
2026-11-04 | joint | D2: Use the shop's own photos, no stock images | WHY: the owner wants real bakes on the site | TAGS: design, content
2026-11-03 | user-request | Prices are shown with VAT included | WHY: consumer prices in Germany must include VAT | TAGS: legal
2026-11-02 | agent-decision | D1: Build the site as static pages with Eleventy | WHY: no server to look after; the owner edits Markdown | OPTIONS: A) Eleventy static pages; B) WordPress | CHOSE: A | TAGS: code
```

| Entries | Result | Why |
|---|---|---|
| D1, D2, D5, D10 | kept as they are | unique subjects, already short |
| D3, D7, D8 | merged into one line | one subject, the menu CSV; the line says the rule in force and names all three |
| D4 | archived as replaced | D7 replaced it and says so (REVISES: D4); the merged line names it too |
| D9 | archived as replaced | D11 replaced it and says so (REVISES: D9) |
| D6 | shortened | same decision and reason in 14 words instead of 45 |
| D11, D12, D13 | left alone | newer than the last batch review (D1 to D10) |
| the three user rulings | left alone, one tag added | user rulings are never reworded |
| Q-1 | left alone | open questions are never touched |

## docs/decisions-archive.md after

```text
2026-11-09 | agent-decision | D6: After looking at several options and talking it through, we basically decided that going forward the opening hours should be written once in a data file and used on every page, rather than typing them on each page, mainly so that they never disagree again | WHY: they were wrong on two pages last week | TAGS: content, data
2026-11-12 | agent-decision | D8: Add an allergen column to the menu CSV | WHY: EU rules require allergen information for food that is sold | TAGS: data, legal
2026-11-10 | agent-decision | D7: The menu CSV uses commas, UTF-8 and a header row | WHY: the ordering partner's tool reads only comma CSV | REVISES: D4 | TAGS: data
2026-11-05 | agent-decision | D3: The menu lives in one CSV file that the owner edits | WHY: the owner already keeps the menu in a spreadsheet | OPTIONS: A) one CSV file; B) a hosted content system | CHOSE: A | TAGS: data
2026-11-06 | agent-decision | D4: Export the menu CSV with semicolons | WHY: German Excel opens semicolon files with a double click | TAGS: data
2026-11-13 | agent-decision | D9: The contact form runs on Netlify Forms | WHY: no server needed; 100 messages a month are free | TAGS: code
```

## Lessons

Before: 11 lessons. After: 8.

| Entries | Result | Why |
|---|---|---|
| Check pages on the owner's phone; Preview fonts on the owner's old Android phone | merged into one | both fire when something visual is shown to the owner |
| Give the owner the Excel import steps; Open exported CSV files in the owner's Excel | merged into one | both fire when a CSV goes to the owner |
| Test the contact form from a phone on mobile data | retired | the contact form was replaced by a mailto link (D11) |
| Add a honeypot field to every public form | kept | still true for future forms; Q-1 asks about an order form |
| the two lessons from the last seven days | left alone | open work |
| Put a fact that appears on two pages into one data file; Ask the owner for the allergen list | kept, suggested for AGENTS.md | fixed habits of the project |

The merged lessons, as they read after:

```text
### Check every page and font on the owner's old Android phone before showing it: 2026-11-20
- **Context:** A heading font (15 Nov) and the allergen filter (20 Nov) looked right on a large screen.
- **What failed:** On the owner's old Android phone the font fell back to a default and the filter buttons wrapped onto three lines.
- **What worked:** Loading the font file from the site itself; making the filter buttons scroll sideways; checking on the phone first.
- **Mitigation:** Open every new page and every font choice on the owner's old Android phone before showing it or agreeing on it.
- **Tags:** design, phone

### Open every CSV for the owner in their Excel and send the import steps: 2026-11-10
- **Context:** Menu exports for the owner, first with semicolons (6 Nov), then with commas (10 Nov).
- **What failed:** Saved without a byte order mark, umlauts broke; as comma CSV, a double click in German Excel put every row into one column.
- **What worked:** Saving as UTF-8 with a byte order mark, opening it in the owner's Excel first, and sending three short steps for Data, From Text, comma.
- **Mitigation:** Before sending a CSV to the owner, save it as UTF-8 with a byte order mark, open it in their Excel version, and send the import steps with it.
- **Tags:** data, excel, csv
```

docs/lessons-archive.md after:

```text
Retired 2026-11-30: the contact form was replaced by a mailto link (D11), so there is no form to test.

### Test the contact form from a phone on mobile data: 2026-11-13
- **Context:** The contact form was tested only on the office Wi-Fi.
- **What failed:** n/a
- **What worked:** A test message from a phone on mobile data arrived after two minutes.
- **Mitigation:** Send a test message through the contact form from a phone on mobile data before launch.
- **Tags:** code, forms, testing

Merged 2026-11-30 into: Open every CSV for the owner in their Excel and send the import steps

### Open exported CSV files in the owner's Excel before handing them over: 2026-11-06
- **Context:** The first menu export opened with broken umlauts.
- **What failed:** The file was saved without a byte order mark, so Excel read it in the wrong encoding.
- **What worked:** Saving as UTF-8 with a byte order mark and opening it in the owner's Excel first.
- **Mitigation:** Open every CSV for the owner in their Excel version before sending it.
- **Tags:** data, excel, csv

Merged 2026-11-30 into: Open every CSV for the owner in their Excel and send the import steps

### Give the owner the Excel import steps with every comma CSV: 2026-11-10
- **Context:** The menu CSV switched to commas.
- **What failed:** Double-clicking the file in German Excel put every row into one column.
- **What worked:** Sending three short steps for Data, From Text, comma.
- **Mitigation:** With every comma CSV for the owner, send the Excel import steps.
- **Tags:** data, excel, csv

Merged 2026-11-30 into: Check every page and font on the owner's old Android phone before showing it

### Preview fonts on the owner's old Android phone: 2026-11-15
- **Context:** The heading font was chosen on a large screen.
- **What failed:** On the owner's old Android phone the font fell back to a default and looked wrong.
- **What worked:** Loading the font file from the site itself.
- **Mitigation:** Check font choices on the owner's old Android phone before agreeing on them.
- **Tags:** design, fonts, android

Merged 2026-11-30 into: Check every page and font on the owner's old Android phone before showing it

### Check pages on the owner's phone before showing them: 2026-11-20
- **Context:** The allergen filter looked fine on a laptop.
- **What failed:** On the owner's phone the filter buttons wrapped onto three lines.
- **What worked:** Checking on the phone first and making the buttons scroll sideways.
- **Mitigation:** Open every new page on the owner's phone before showing it.
- **Tags:** design, mobile, phone
```

## The report

```text
Compaction of DECISIONS.md and LESSONS.md, 2026-11-30
Before: DECISIONS 18 entries (13 numbered, 3 user rulings, 1 open question, 1 review line); LESSONS 11 lessons.
After: DECISIONS 15 entries plus the Tidy line; LESSONS 8 lessons.
Merged: D3, D7, D8 into one line; lessons "Check pages on the owner's phone" and "Preview fonts on the owner's
  old Android phone" into one; "Give the owner the Excel import steps" and "Open exported CSV files" into one.
Shortened: D6
Archived: D4 (replaced by D7), D9 (replaced by D11); lesson "Test the contact form" (retired: form replaced, D11)
New questions: none (3 user rulings, below the ten that start a consistency check)
Suggested for AGENTS.md: "Put a fact that appears on two pages into one data file"; "Ask the owner for the
  allergen list of each product"
Checks: 1 yes, 2 yes, 3 yes, 4 yes, 5 yes, 6 yes, 7 yes, 8 yes
| Check | Result | Details |
|---|---|---|
| 1 Nothing lost | yes | 6 decisions and 5 lessons left the records; each is compared with its archive word for word |
| 2 Every number | yes | 14 D and Q numbers before, each in the record or archived and named |
| 5 User rulings | yes | 3 user rulings, same text (a tag may be added) |
| 6 Open work | yes | 7 fixed decisions and 2 lessons of the last seven days, unchanged except tags |
| 8 Format | yes | 15 decision lines with a date, who, the text and a WHY field |
Checks 3, 4 and 7 are judged by reading the result, as the tidy-records skill says.
Task: Maintenance / Compact decisions and lessons
Role: helper
```

## What changed for the reader

- The decisions record reads as the rules in force: the menu CSV is one line instead of four
  entries spread over a week, and two replaced decisions no longer look current.
- The decision trail and the ledger are the same as before, because they read the originals
  from the record and the archive together. The trail gains one mark for the compaction.
- Entries written after this run sit above the `Tidy` line or the tidy mark and count towards
  the next one.
