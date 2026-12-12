Story:
Each section's plan on Jordan's review page is one dense run-on line, so he cannot scan what the section was meant to do.

Business:
jarvis (18212): lay each section's plan out like the page plan, one labeled line per field: Section (number and type in words), Goal, Points (one point per line), Parts (the part names in words, in order, repeated runs collapsed as "Bullet ×3"), Tone, Length ("About 400 words"). Same look as the page plan's labeled rows. Nothing else on the page changes. Never put swipe text in a test or a fixture. No paid spend.

Goal:
copium/review.py      <- section plan as labeled rows
tests/test_review.py  <- each label present on its own row; points one per row; repeated parts collapsed

Verification:
- `uv run pytest` passes; the new test fails on the code before your change.
- A screenshot of one section of the invented 3,000-word page, beside report.md.

Architecture:
* copium/review.py, tests/test_review.py, the page and its tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
