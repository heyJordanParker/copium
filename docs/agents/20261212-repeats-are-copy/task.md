Story:
A sales page often prints its guarantee or buy box more than once, on purpose. Today copium build refuses any page where a section repeats, and drops sections whose lines repeat, so the writer would never learn where copy repeats.

Business:
Read the amendment at the end of docs/designs/20261212-build-refuses-dirty-sections.md (c493ef8). It is decided: build no longer refuses `repeat` and no longer drops `dup_lines`. `not_english` still refuses every non-testimonial section under lid.176 0.18. Clones are constructor's defect and its passing list keeps them out; build never guesses at them. Remove the code, its tests, and its docs whole, with no flag and no leftover reason name.
Measured with the current code: snapshot data/snapshots/2026-12-12T124255Z with --swipes data/census-passing-2026-12-12T1300.json has 178 repeats and 4 dup_lines drops; snapshot data/snapshots/2026-12-12T154116Z with --swipes data/census-passing-1535.json has 0 and 0.
Never put swipe text in a test or a fixture. Nothing rents a GPU.

Goal:
copium/
├── filters.py   <- no repeats(), no dup_lines; dirty_sections checks not_english only
├── build.py     <- refuse_dirty refuses on not_english only; dropped counts carry no dup_lines key
tests/
├── test_filters.py  <- repeat and dup_lines tests removed; a repeated section is not dirty
└── test_build.py    <- a snapshot with a section printed twice builds both as examples; a non-English body section still exits 1
README.md, ARCHITECTURE.md <- no repeat refusal, no dup_lines

Verification:
- `uv run pytest` passes, and the new build test fails on the code before your change.
- In a `mktemp -d` copy of data/, `uv run copium build data/snapshots/2026-12-12T124255Z --name sales-v2 --format sales_page --planner-model claude-opus-5-5 --swipes data/census-passing-2026-12-12T1300.json` exits 0, prints no `: repeat` line, and its dataset.json `dropped` has no `dup_lines` key.
- `trace grep "dup_lines|repeats\(" copium tests README.md ARCHITECTURE.md` finds nothing.

Architecture:
* docs/designs/20261212-build-refuses-dirty-sections.md, the decision
* copium/filters.py, copium/build.py, the code
* tests/test_filters.py, tests/test_build.py, the tests
* README.md, ARCHITECTURE.md, the docs

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
