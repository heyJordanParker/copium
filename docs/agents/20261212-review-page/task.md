Story:
Jordan reviews each round by reading whole held-out pages the writer drafted, beside the originals, and scoring each one. His answers decide the next round and become training data later.

Business:
Read docs/designs/20261212-review-page.md. It is decided, with Jordan's criteria from jarvis: one card per held-out page with the page plan on top and the draft and original side by side; required page answers (score 1 to 7, worse / about the same / better than the original), two flags ticked only when true (ignores the plan, makes things up), an optional comment; the same form optional per section by clicking a draft section; `QUESTIONS` in copium/review.py as the only home of the criteria; answers appended to `data/datasets/<dataset>/reviews.jsonl` keyed by question name, last row per key winning; the report (pages scored, mean score, share about the same or better, each flag's count) shown in the page header and printed by .claude/loop/tick.py's REVIEW line.
A draft row is one held-out page: dpo/held_out.jsonl pairs carry `prompt` (the page plan as the user message), `chosen` (the original page), `rejected` (the draft), `adapter`, `swipeId`, `versionId`. Sections in both texts are separated by lines holding only `---`; split on them and pair sections by index with the plan's `sections`.
Round 1's marks.jsonl for sales-v1 stays readable by nothing new; the old Good or Bad form and `marks.jsonl` writing go. Never put swipe text in a test or a fixture. No paid spend.

Goal:
copium/review.py   <- QUESTIONS, the whole-page card, section forms, reviews.jsonl, report()
.claude/loop/tick.py <- REVIEW line from report(); a round's triage starts when every held-out page has a page answer
tests/test_review.py <- answers validated against QUESTIONS, last answer wins, report numbers, section answers
.claude/skills/verify/features/review.md <- how to drive the new page

Verification:
- `uv run pytest` passes; each new test fails on the code before your change.
- On an invented fixture dataset of 3 held-out pages, `uv run copium review <dataset> --adapter <adapter>` serves the page; with headless agent-browser you score page 1 (score 5, about the same, makes things up), score section 2 of page 1 (score 3), and leave pages 2 and 3; reload shows both answers; the header reads 1 of 3 pages scored, mean 5.0, 100% about the same or better, makes things up 1, ignores the plan 0. Save the screenshots beside report.md.
- `python3 .claude/loop/tick.py` prints that report on its REVIEW line for the fixture dataset.

Architecture:
* docs/designs/20261212-review-page.md, the decision
* copium/review.py, .claude/loop/tick.py, the page and the loop's count
* tests/test_review.py, the tests
* .claude/skills/verify/SKILL.md, .claude/skills/verify/features/review.md, how the page is driven

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
