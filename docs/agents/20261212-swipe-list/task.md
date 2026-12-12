Story:
Round 2 must train only on the sales pages constructor's census passed. constructor publishes that set as a JSON list of swipe ids after each census, and it will not flag the other pages, because they are usable swipes with cut defects being fixed. Each later census writes a new list, and the next round takes the newest one. Today copium has no way to plan or build from a list of swipes, so it would plan and train on pages constructor has not passed.

Business:
Decision: copium/cli.py `plan` and `build` take `--swipes <file>`, a JSON list of swipe ids as strings or integers. With it, only those swipes are planned and built. Without it, both behave exactly as today.
Precedent: Hugging Face datatrove's list-based filters (its URL filter reads a block or allow list from a file and drops every document outside it, counting the drops), the same pipeline build's quality filters copy.
First principles: the census is constructor's judgment of which pages are clean, and constructor owns every fact about a swipe. Training only on passing pages keeps cut defects such as FAQ questions without answers, page chrome and merged items out of the writer's copy. Planning only those pages avoids paying the planner for sections of pages that are about to be re-cut into new versions.
In build, a section of a swipe outside the list drops as `not_in_swipes`, counted in dataset.json's `dropped` like every other reason, so every section still lands in exactly one place. dataset.json records the list file's name and its id count. A swipe outside the list is not a capture defect, so `not_in_swipes` stays out of constructor-report.md.
Measured on snapshot data/snapshots/2026-12-12T124255Z with data/census-passing-2026-12-12T1300.json (87 ids): all 87 are sales_page, 4 are flagged, and their 3100 sections split into 1962 usable, under_20_words 826, pipe_for_i 198 (all on swipe 2088, `| Verified Reviewer` lines), flagged_swipe 84, star_rows 12, ui_lines 8, no_fit 6, dup_lines 4. None of the 1962 is planned yet.
Never put swipe text in a test or a fixture. Nothing rents a GPU in this Task. Do not run `copium plan` against the planner; the orchestrator runs it.

Goal:
```text
copium/cli.py        ~ plan --swipes <file>; build --swipes <file>
copium/plan.py       ~ the sections plan selects come only from listed swipes when a list is given
copium/build.py      ~ not_in_swipes drop reason; dataset.json records swipesFile and swipesCount
tests/test_plan.py   + plan with a list plans only listed swipes, using the fake planner
tests/test_build.py  + build with a list keeps listed swipes, drops the rest as not_in_swipes, and every section lands once; constructor-report.md has no not_in_swipes line; no list matches today's output
README.md            ~ --swipes on plan and build
```

Verification:
- `uv run pytest` passes, and each new test fails before its code exists.
- In a `mktemp -d` copy of data/, `uv run copium build data/snapshots/2026-12-12T124255Z --name check --format sales_page --planner-model claude-opus-5-5 --swipes data/census-passing-2026-12-12T1300.json` writes a dataset.json whose `not_in_swipes` count equals the sales-page sections of the 69 unlisted sales swipes plus every other-format section dropped first by `other_format`, whose total equals the snapshot's block count, and whose swipesCount is 87.
- The same build without `--swipes` gives the same train and held_out counts as before the change.

Architecture:
* copium/cli.py, copium/plan.py, copium/build.py, the plan and build path
* tests/test_plan.py, tests/test_build.py, tests/fixtures.py, tests/fake_planner.py, the tests you extend

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
