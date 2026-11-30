# Lessons

<!--
HOW TO USE THIS FILE

Newest first, live only. A lesson is a rule that changes future behaviour; if it would not
change what you do next time, do not write it. Kept under 1,000 lines by the tidy-records
routine; originals stay word for word in docs/lessons-archive.md. Start the Tags field
with one area tag: product, design, code, data, content, research, process, cost, legal or
release.

- Write one after every correction from the user, without exception. Also after a wrong path
  you had to back out of, after something that worked notably better than the obvious
  approach, and after discovering an undocumented constraint.
- Check for a near-duplicate first. If one exists, MERGE into it and sharpen its mitigation
  rather than adding a second entry.
- Supersede, never overwrite. Write the new entry first, then MOVE the old entry into
  docs/lessons-archive.md, creating that file if it does not exist, with one line prepended:
  "Superseded YYYY-MM-DD by: <new entry title>". A lesson that no longer applies moves the
  same way. Never delete an entry; move it.
- When a lesson has hardened into a standing rule, add a one-line entry for it in the
  project's AGENTS.md as well.
- Read this file in full before the first edit of a session and say which entry applies, or
  "no recorded lesson applies".
- The title is an instruction, not a topic. The mitigation must name when to act and what
  to do, scoped to the evidence: a one-off preference is not a universal rule.

Entry format:

### <short imperative title>: YYYY-MM-DD
- **Context:** <the situation, one line>
- **What failed:** <what went wrong, or "n/a">
- **What worked:** <what actually helped>
- **Mitigation:** <the rule to follow next time: must be actionable>
- **Tags:** <comma, separated, tags>
-->

<!-- tidy-mark 2026-11-30: lessons above this line are new since this compaction -->

### Ask before adding any third-party script: 2026-11-25
- **Context:** A map widget for the shop's address was about to be added.
- **What failed:** The widget loads tracking from its provider, which the owner's no-tracking ruling forbids.
- **What worked:** A static map image with a link to the map service.
- **Mitigation:** Before adding any script or embed from another site, check what it loads and ask the owner.
- **Tags:** legal, privacy, embeds

### Pin the Node version in netlify.toml: 2026-11-24
- **Context:** The first Netlify build failed after Eleventy 3 was installed.
- **What failed:** Netlify used an old default Node version.
- **What worked:** Setting NODE_VERSION in netlify.toml.
- **Mitigation:** When a build tool needs a newer runtime, pin the version in netlify.toml in the same change.
- **Tags:** code, netlify, deploy

### Draft alt text for the owner to correct: 2026-11-22
- **Context:** Alt text for 30 photos was needed before launch.
- **What failed:** n/a
- **What worked:** Writing a short draft per photo that the owner corrected in ten minutes.
- **Mitigation:** Write alt text as a marked draft and hand it to the owner to correct; never publish it as final.
- **Tags:** content, a11y, images

### Check every page and font on the owner's old Android phone before showing it: 2026-11-20
- **Context:** A heading font (15 Nov) and the allergen filter (20 Nov) looked right on a large screen.
- **What failed:** On the owner's old Android phone the font fell back to a default and the filter buttons wrapped onto three lines.
- **What worked:** Loading the font file from the site itself; making the filter buttons scroll sideways; checking on the phone first.
- **Mitigation:** Open every new page and every font choice on the owner's old Android phone before showing it or agreeing on it.
- **Tags:** design, phone

### Add a honeypot field to every public form: 2026-11-18
- **Context:** The contact form received 40 spam messages in one week.
- **What failed:** The form had no spam protection at all.
- **What worked:** n/a (the form was replaced by a mailto link)
- **Mitigation:** Before any public form goes live, add a hidden honeypot field and test that it stops a bot submission.
- **Tags:** code, forms, spam

### Ask the owner for the allergen list of each product: 2026-11-12
- **Context:** The menu CSV gained an allergen column.
- **What failed:** A first draft guessed allergens from product names; two were wrong.
- **What worked:** The owner filled in the column from the recipe cards.
- **Mitigation:** Never guess allergen information; ask the owner for it per product.
- **Tags:** legal, data, food

### Open every CSV for the owner in their Excel and send the import steps: 2026-11-10
- **Context:** Menu exports for the owner, first with semicolons (6 Nov), then with commas (10 Nov).
- **What failed:** Saved without a byte order mark, umlauts broke; as comma CSV, a double click in German Excel put every row into one column.
- **What worked:** Saving as UTF-8 with a byte order mark, opening it in the owner's Excel first, and sending three short steps for Data, From Text, comma.
- **Mitigation:** Before sending a CSV to the owner, save it as UTF-8 with a byte order mark, open it in their Excel version, and send the import steps with it.
- **Tags:** data, excel, csv

### Put a fact that appears on two pages into one data file: 2026-11-09
- **Context:** Opening hours were typed on the home page and the contact page.
- **What failed:** They disagreed after one was updated.
- **What worked:** One data file read by both pages.
- **Mitigation:** When the same fact appears on two pages, move it into one data file before changing it.
- **Tags:** content, data
