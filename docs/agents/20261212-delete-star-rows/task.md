Story:
Two capture filters now check the same thing, so one of them never fires and every dataset reports a dead `star_rows: 0` count.

Business:
Since docs/agents/20261212-part-rendering, `star_rows` and `type_mismatch` both drop a block when a non-testimonial part holds a star row, and `type_mismatch` runs first, so `star_rows` counts 0 on every build. Decided: delete `star_rows` whole, with its `dropped` key, its tests and its mentions in README.md and ARCHITECTURE.md; `type_mismatch` keeps the check. Leave copium/review.py alone. Nothing rents a GPU.

Goal:
copium/filters.py  <- no star_rows
tests/             <- no star_rows tests; type_mismatch keeps the per-part star-row tests
README.md, ARCHITECTURE.md <- no star_rows

Verification:
- `uv run pytest` passes.
- `trace grep "star_rows" copium tests README.md ARCHITECTURE.md` finds nothing.

Architecture:
* copium/filters.py, copium/build.py, the filters and the dropped counts
* tests/test_filters.py, tests/test_build.py, the tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
