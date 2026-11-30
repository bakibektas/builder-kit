# Lessons archive

Original lessons, word for word, newest copy first.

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
