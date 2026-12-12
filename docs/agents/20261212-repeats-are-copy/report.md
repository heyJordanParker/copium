# Report: repeats are copy

`copium build` no longer refuses a page whose section repeats, and no longer drops sections whose lines repeat. `not_english` still refuses every non-testimonials section whose English score is under 0.18.

## Changes

- copium/filters.py: `dup_lines`, `normalized` and `repeats` are deleted. `QUALITY_FILTERS` is pipe_for_i, type_mismatch, star_rows, ui_lines. `dirty_sections` returns only `not_english` offenders.
- copium/build.py: unchanged. `refuse_dirty` already prints what `dirty_sections` returns, and the `dropped` keys come from `REASONS`, so `dup_lines` no longer appears.
- tests/test_filters.py:
  - Removed: the two dup_lines tests and the two repeat tests.
  - Added: `test_a_section_printed_twice_on_its_page_is_not_dirty` and `test_lines_a_section_repeats_do_not_drop_it`.
- tests/test_build.py:
  - New: `test_a_section_printed_twice_on_its_page_builds_as_two_examples`.
  - Renamed: `test_a_build_with_a_non_english_body_section_exits_1_names_it_and_writes_nothing`, without its repeat.
  - `NO_DROPS`, the every-section count test and the swipe-list test no longer use `dup_lines`. Their "Again." fixtures are now plain blocks.
- README.md and ARCHITECTURE.md: `dup_lines` removed from the filter lists. Neither file mentioned the repeat refusal.

## Evidence

- `uv run pytest`: 102 passed.
- The tests on a /tmp/copium-verify/repeats-red copy, with filters.py and build.py from HEAD c493ef8: 7 failed. They include the new build test, the 2 new filter tests, and the 4 tests whose drop counts no longer include dup_lines.
- The real census build, in a `mktemp -d` copy of data/, using the command from the task:
  - exit 0, and 0 `: repeat` lines
  - `dup_lines` is not in `dropped`
  - 1697 train, 249 held_out
  - total 32517, equal to the block count
  - The dropped counts are flagged_swipe 3532, no_fit 360, other_format 6518, not_in_swipes 4370, under_20_words 15299, pipe_for_i 227, type_mismatch 4, star_rows 108, ui_lines 148, no_plan 5.
- `trace grep "dup_lines|repeats\(" copium tests README.md ARCHITECTURE.md`: no matches.
