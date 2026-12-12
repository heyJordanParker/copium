# Report: delete star_rows

`star_rows` is gone. `type_mismatch` keeps the check, dropping a block when a part that is not a testimonial holds a star row. Datasets no longer report a `star_rows` count.

## Changes

- copium/filters.py: the `star_rows` function and its entry in `QUALITY_FILTERS` are deleted. `QUALITY_REASONS` and `REASONS` derive from the filter list, so dataset.json's `dropped` and constructor-report.md lose the key on their own.
- copium/build.py: unchanged. Its `dropped` keys come from `REASONS`.
- tests/test_build.py: `NO_DROPS` and the every-section count test no longer list `star_rows`.
- tests/test_filters.py: `test_star_rows_keeps_a_footnote_asterisk` becomes `test_type_mismatch_keeps_a_footnote_asterisk`, with the same assertion. The per-part star-row tests for `type_mismatch` stay.
- README.md and ARCHITECTURE.md: `star_rows` is removed from the filter lists. README says `type_mismatch` reads only parts that are not testimonials.

## Evidence

- `uv run pytest`: 149 passed. One earlier run had 3 test_review failures while the review lane was editing copium/review.py. test_review then passed alone, 22 of 22, and the full rerun passed.
- `trace grep "star_rows" copium tests README.md ARCHITECTURE.md`: no matches.
