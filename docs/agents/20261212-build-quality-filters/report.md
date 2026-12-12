# build-quality-filters report

## Result

`copium build` now drops noisy sections through named filters. It also accounts for every section in the snapshot.

```text
copium/
├── filters.py   <- new: ordered filters, drop_reason(record, block), REASONS, QUALITY_REASONS
├── plan.py      <- usable_blocks keeps blocks whose drop_reason is None; MIN_WORDS moved to filters.py
├── build.py     <- --format, dropped count per reason, total, excluded.jsonl, constructor-report.md
└── cli.py       <- build --format, required and repeatable
tests/
├── test_filters.py  <- new: each filter drops invented text and keeps a near miss
└── test_build.py    <- every section lands once; excluded.jsonl; constructor-report.md; no --format is a usage error
ARCHITECTURE.md, README.md  <- build Decision and build --format
```

`build` checks each section in this order and drops it under the first reason that applies:

1. `flagged_swipe`
2. `no_fit`
3. `under_20_words`
4. `pipe_for_i`
5. `type_mismatch`
6. `star_rows`
7. `ui_lines`
8. `dup_lines`
9. `other_format`
10. `no_plan`

The `cli` summary line now prints `<N> dropped, see dataset.json` in place of `skipped without a plan`.

## Deviation: the star-row rule is wider than the design's wording

The design defines a star row as "a line made only of star characters, or starting with 3 or more stars". On sales-v1, that wording gives `type_mismatch` 14, not 17.

Three non-testimonial sections account for the difference:

- Two `demonstration` sections hold a rating line, a number followed by 5 stars.
- One `demonstration` section holds a line that is a lone `✦`.

The rule that reproduces every count the design measured is:

```python
RATING_STARS = "★☆⭐"
STARS = RATING_STARS + "✦✩✪✫✬✭✮✯✰*"
STAR_ROW = re.compile(rf"^(?:[{STARS}\s]+|[{STARS}]{{3,}}.*|.*[{RATING_STARS}]{{3,}}.*)$")
```

In words, a star row is a line made only of star characters, a line starting with 3 or more of them, or a line holding a run of 3 or more rating stars. This rule gives `type_mismatch` 17, `star_rows` 23, and 40 sections in the design's "any" column.

The design's "swipes" column says `type_mismatch` drops 9 swipes. These filters drop 6. No star set I tried reaches 9 while the section counts stay right. The acceptance checks do not use this column.

## Evidence

All builds ran in a copy of `data/` at `/tmp/copium-verify/filters/data`. The repository's `data/datasets/` still holds only `pages-v1`, `sales-v1` and `smoke`.

- `uv run pytest`: 81 passed. The new tests cover:
  - each filter, with a near miss it keeps, such as `Otter Harbor | All rights reserved`
  - a fixture snapshot where all 14 sections land in train, held_out or exactly one reason, with `total == blockCount`
- `copium build ... --name sales-v1-filtered --format sales_page --planner-model claude-opus-5-5`:
  - The summary line printed `1886 train, 162 held_out`.
  - Among the sales-v1 sections, `excluded.jsonl` gives `pipe_for_i` 427, `ui_lines` 62, `star_rows` 23, `type_mismatch` 17 and `dup_lines` 15. These are the design's numbers.
  - Across the whole snapshot, `dataset.json` gives `other_format` 2047 and `no_plan` 2. The design expected 2285 and 3, minus the sections the quality filters drop first.
- The `total == train + held_out + sum(dropped) == blockCount` check printed `ok`.
- `excluded.jsonl` has 9291 lines, which equals `sum(dropped)`. Its only key set is `swipeId, versionId, blockId, format, type, reason`.
- `grep -c '^- swipe '` on `constructor-report.md` gives 298, at least 39.
- Swipe 8's line in `constructor-report.md` reads, exactly as the design expects: `- swipe 8: type_mismatch 7 (blocks 186, 189, 192, 193, 9644, 31666, 31667); star_rows 5 (blocks 185, 188, 191, 194, 9656); ui_lines 5 (blocks 183, 9645, 9647, 31660, 39268)`
- `copium build ... --name no-format` exited 2 with `the following arguments are required: --format`. It created no `no-format` folder.
