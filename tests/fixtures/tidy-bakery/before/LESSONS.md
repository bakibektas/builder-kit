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

### Check pages on the owner's phone before showing them: 2026-11-20
- **Context:** The allergen filter looked fine on a laptop.
- **What failed:** On the owner's phone the filter buttons wrapped onto three lines.
- **What worked:** Checking on the phone first and making the buttons scroll sideways.
- **Mitigation:** Open every new page on the owner's phone before showing it.
- **Tags:** design, mobile, phone

### Add a honeypot field to every public form: 2026-11-18
- **Context:** The contact form received 40 spam messages in one week.
- **What failed:** The form had no spam protection at all.
- **What worked:** n/a (the form was replaced by a mailto link)
- **Mitigation:** Before any public form goes live, add a hidden honeypot field and test that it stops a bot submission.
- **Tags:** code, forms, spam

### Preview fonts on the owner's old Android phone: 2026-11-15
- **Context:** The heading font was chosen on a large screen.
- **What failed:** On the owner's old Android phone the font fell back to a default and looked wrong.
- **What worked:** Loading the font file from the site itself.
- **Mitigation:** Check font choices on the owner's old Android phone before agreeing on them.
- **Tags:** design, fonts, android

### Test the contact form from a phone on mobile data: 2026-11-13
- **Context:** The contact form was tested only on the office Wi-Fi.
- **What failed:** n/a
- **What worked:** A test message from a phone on mobile data arrived after two minutes.
- **Mitigation:** Send a test message through the contact form from a phone on mobile data before launch.
- **Tags:** code, forms, testing

### Ask the owner for the allergen list of each product: 2026-11-12
- **Context:** The menu CSV gained an allergen column.
- **What failed:** A first draft guessed allergens from product names; two were wrong.
- **What worked:** The owner filled in the column from the recipe cards.
- **Mitigation:** Never guess allergen information; ask the owner for it per product.
- **Tags:** legal, data, food

### Give the owner the Excel import steps with every comma CSV: 2026-11-10
- **Context:** The menu CSV switched to commas.
- **What failed:** Double-clicking the file in German Excel put every row into one column.
- **What worked:** Sending three short steps for Data, From Text, comma.
- **Mitigation:** With every comma CSV for the owner, send the Excel import steps.
- **Tags:** data, excel, csv

### Put a fact that appears on two pages into one data file: 2026-11-09
- **Context:** Opening hours were typed on the home page and the contact page.
- **What failed:** They disagreed after one was updated.
- **What worked:** One data file read by both pages.
- **Mitigation:** When the same fact appears on two pages, move it into one data file before changing it.
- **Tags:** content, data

### Open exported CSV files in the owner's Excel before handing them over: 2026-11-06
- **Context:** The first menu export opened with broken umlauts.
- **What failed:** The file was saved without a byte order mark, so Excel read it in the wrong encoding.
- **What worked:** Saving as UTF-8 with a byte order mark and opening it in the owner's Excel first.
- **Mitigation:** Open every CSV for the owner in their Excel version before sending it.
- **Tags:** data, excel, csv
