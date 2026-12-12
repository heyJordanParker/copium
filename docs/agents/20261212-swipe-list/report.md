# Report: plan and build take --swipes

`copium plan` and `copium build` now take `--swipes <file>`, a JSON list of swipe ids as strings or integers. Without it, both behave as before.

## Changes

- copium/plan.py: `read_swipes(path)` returns the ids as a set of ints. `pending_sections` and `plan` take `swipes`, and skip any record whose swipeId is not listed.
- copium/build.py: `build(..., swipes_file=None)`. A section of a swipe whose format is built and whose id is not listed drops as `not_in_swipes`, checked before every other reason. A swipe of another format still drops as before, mostly as `other_format`. The `dropped` key sits after `other_format` and appears only with a list. dataset.json gains `swipesFile` (the file name) and `swipesCount`. `constructor_report` lists only quality reasons, so `not_in_swipes` never appears there.
- copium/cli.py: `--swipes` on `plan` and `build`.
- README.md: `--swipes` on both usage lines, and one sentence on what it does.
- tests: `test_plan_with_a_swipe_list_plans_only_listed_swipes`, `test_build_with_a_swipe_list_keeps_listed_swipes_and_drops_the_rest_as_not_in_swipes`, `test_build_without_a_swipe_list_records_no_list`. The existing exact dataset.json test still passes unchanged, which proves no list matches today's output.

## Evidence

- `uv run pytest`: 95 passed.
- The 3 new tests in a /tmp/copium-verify/swipe-list-red copy with the `--swipes` arguments removed from cli.py: 3 failed.
- Real data, in a `mktemp -d` copy of data/, snapshot 2026-12-12T124255Z, planner claude-opus-5-5:
  - With `--swipes data/census-passing-2026-12-12T1300.json`: swipesCount 80, not_in_swipes 4370, other_format 6493, total 32517, equal to blockCount 32517. 4 train, 0 held_out.
  - A direct count of the snapshot: 76 unlisted sales swipes with 4370 sections. not_in_swipes matches it exactly.
  - Without `--swipes`: 22 train, 0 held_out, other_format 6493, total 32517. The no-list code path is unchanged.

## Deviation from the task's numbers

The list file holds 80 ids today, not 87. Its modification time is 14:43, after the task was written, so constructor rewrote it. All 80 ids are sales pages in the snapshot, which leaves 76 unlisted sales swipes, not 69. The checks above use the file as it is now.

`not_in_swipes` counts only sections of unlisted swipes of the built formats. Other-format sections keep their old reasons (6493 `other_format` here, the rest flagged_swipe or a filter reason that fires first), so the total stays exactly the block count.

Only 4 sections reach train because the listed swipes are not planned yet: no_plan is 1943.
