Story:
Round 1 trained the writer on OCR errors and scrambled web captures, and nothing told Jordan or constructor. Round 2 rebuilds the dataset from a fresh snapshot, and every noisy section must stop at `copium build`, with each drop counted by reason and reported to constructor, which owns the fix.

Business:
Read docs/designs/20261211-build-quality-filters.md. It is the brief, and its Solution is decided: five named filters in order, as datatrove runs them, `--format` on build, a `dropped` count per reason in dataset.json that accounts for every section, `excluded.jsonl` with ids and reasons, and `constructor-report.md` per swipe. Never write swipe text into a test, a fixture, or a committed file. Fixtures are invented text. Nothing rents a GPU in this Task.

Goal:
The design's "Files it changes" section, built as written.

Verification:
- `uv run pytest` passes, with a test per filter on invented text, one that keeps the clean look-alikes the design names (a `|` used as a separator), and one that every section of a fixture snapshot lands in train, held_out, or exactly one dropped reason.
- Each acceptance check in the design passes as written, run on a copy of data/ in /tmp, including its expected drop counts on the sales-v1 snapshot and swipe 8's line in constructor-report.md.
- `data/datasets/` in the repository gains no new dataset. Build the check datasets only in the /tmp copy.

Architecture:
* docs/designs/20261211-build-quality-filters.md, the brief
* copium/build.py, copium/plan.py, copium/cli.py, the build and plan path
* tests/test_build.py, tests/test_plan.py, tests/fixtures.py, the tests and fixtures you extend

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
