# Decisions archive

Original entries, word for word, newest copy first.

2026-11-09 | agent-decision | D6: After looking at several options and talking it through, we basically decided that going forward the opening hours should be written once in a data file and used on every page, rather than typing them on each page, mainly so that they never disagree again | WHY: they were wrong on two pages last week | TAGS: content, data
2026-11-12 | agent-decision | D8: Add an allergen column to the menu CSV | WHY: EU rules require allergen information for food that is sold | TAGS: data, legal
2026-11-10 | agent-decision | D7: The menu CSV uses commas, UTF-8 and a header row | WHY: the ordering partner's tool reads only comma CSV | REVISES: D4 | TAGS: data
2026-11-05 | agent-decision | D3: The menu lives in one CSV file that the owner edits | WHY: the owner already keeps the menu in a spreadsheet | OPTIONS: A) one CSV file; B) a hosted content system | CHOSE: A | TAGS: data
2026-11-06 | agent-decision | D4: Export the menu CSV with semicolons | WHY: German Excel opens semicolon files with a double click | TAGS: data
2026-11-13 | agent-decision | D9: The contact form runs on Netlify Forms | WHY: no server needed; 100 messages a month are free | TAGS: code
