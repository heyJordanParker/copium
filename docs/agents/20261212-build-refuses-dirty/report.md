# Report: build refuses dirty sections

`copium build` now runs `not_english` and `repeat` on every section it would train on, before it writes anything. If any section fails, it prints one line per offender to stderr, `swipe S version V block B: check`, sorted by swipe, version, block, and exits 1 with no dataset folder.

## Changes

- copium/filters.py:
  - The pinned model: `LID_URL`, `LID_SHA256`, and `LID_PATH` (`~/.cache/copium/lid.176.bin`).
  - `language_model()` downloads the model once through a `.part` file, checks its sha256, exits naming the file on a mismatch, and caches the loaded model.
  - `english_probability(text)` replaces newlines with spaces, asks for `k=176`, and returns the English score.
  - `not_english(record, block)` fails a section under 0.18, except for `testimonials`.
  - `normalized` collapses whitespace and case-folds. `repeats(sections)` yields every copy after the first within one version.
  - `dirty_sections(sections)` returns both checks' offenders, sorted.
- copium/build.py:
  - `kept_sections` yields the sections `drop_reason` keeps, in position order. It takes them only from swipes of the built formats that are in `--swipes`, when a list is given.
  - `refuse_dirty` prints each offender and exits 1.
  - `build` calls it before `planner_plans` and before any write.
- pyproject.toml and uv.lock: `fasttext-numpy2-wheel` 0.9.2.
- tests/conftest.py (new): an autouse fixture replaces `filters.english_probability` with `tests.fixtures.fake_english_probability`, so no test loads the model.
- tests/fixtures.py: invented Spanish (`spanish(count)`) and the fake predictor.
- tests/test_filters.py: 5 new tests:
  - invented English passes
  - a `body` section in Spanish fails
  - a `testimonials` section in Spanish passes
  - a repeat that differs only in case and spacing is caught
  - near misses (different punctuation, an added word, the same text in another version) are not repeats
- tests/test_build.py: a snapshot with one invented repeat and one Spanish body section exits 1, prints exactly those two lines, and leaves no data/datasets.

## Evidence

- `uv run pytest`: 103 passed.
- Red runs, on /tmp/copium-verify/dirty-red with the new filters and build code removed:
  - test_filters.py fails to import `dirty_sections`.
  - The new build test fails. The other 11 build tests pass.
- The real census build, in a `mktemp -d` copy of data/, using the command from the task:
  - exit 1
  - 178 lines, all ending in `: repeat`, and 0 ending in `: not_english`
  - no data/datasets/sales-v2
  - Per-swipe counts match the design's table: 2084 52, 2349 34, 2354 34, 1799 13, 1851 7, 22 6, 46/1794/1841/2503 5, 1795 3, 1843 2, and 16/18/42/1805/1808/1864/2427 1.
- The downloaded `~/.cache/copium/lid.176.bin` has sha256 `7e69ec54...362764e`, which matches the pin.
- The real model on invented text gives English 0.755 for the fixture sentence and 0.005 for the Spanish one. `not_english` is True for a Spanish `body` section and False for a Spanish `testimonials` section.
- A clean fixture build writes its dataset as before: the existing exact dataset.json test passes unchanged.
