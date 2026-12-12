Story:
Jordan's review must show the draft column as a reader sees it, like the original column already does, and both columns must read the same parts the writer trained on.

Business:
copium/render.py (from docs/agents/20261212-part-rendering/task.md, landed) holds `parse_page(text)`, which turns a page in copium's part markup into sections of `{type, parts}`. Decided: both columns of a card read their parts with `parse_page`: the draft from the row's `rejected`, the original from the row's `chosen`. The `block_letters` lookup of record blocks goes, since the original's parts now arrive with it. A draft that does not parse shows as plain paragraphs with the note "This draft is not in the page format." Title, site, url and sourceUrl still come from the record. Never put swipe text in a test or a fixture. No paid spend.

Goal:
copium/review.py      <- both columns from parse_page; block_letters removed; unparsable-draft note
tests/test_review.py  <- a tagged draft renders its headline, bullets and quote; an unparsable draft shows the note

Verification:
- `uv run pytest` passes; each new test fails on the code before your change.
- The invented 3,000-word page, with its draft also in part markup, shows both columns rendered by part type: screenshots of the top, a middle section and the page form beside report.md.

Architecture:
* docs/designs/20261212-copy-parts.md (last amendment), docs/designs/20261212-review-page.md, the decisions
* copium/render.py, the parser
* copium/review.py, tests/test_review.py, the page and its tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
