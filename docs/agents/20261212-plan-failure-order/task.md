Story:
`copium plan` lists the sections the planner could not answer in a different order on each run, and one test fails whenever two planner answers arrive out of order. Each such failure costs a full suite rerun and hides which test failed.

Business:
Read docs/designs/20261212-flaky-test.md (commits feab59d and 3026ec3). It is the brief, and its Solution is decided: `plan_one` returns its failure tuple or None, and `plan_sections` builds the list from `asyncio.gather`'s results, which keep the order of the sections given. The test that proves it waits on an `asyncio.Event`, never a sleep.

Goal:
The design's "Files changed" section, built as written.

Verification:
- The design's new test fails on today's code every run, and passes after the change.
- `uv run pytest tests/test_plan.py` passes 10 runs in a row.
- `uv run pytest` passes.

Architecture:
* docs/designs/20261212-flaky-test.md, the brief
* copium/plan.py, plan_sections and plan_one
* tests/test_plan.py, tests/fake_planner.py, the tests and the fake planner

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
