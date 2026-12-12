Story:
Round 1 trained the writer on sections that repeat each other on one page and on garbled text. constructor owns cleaning the library, and jarvis decided copium's build never quietly filters such sections: it refuses to write a dataset and names each one, so constructor fixes them before any GPU spends on them.

Business:
Read docs/designs/20261212-build-refuses-dirty-sections.md (0bca8e4, amended 74bf014). It is the brief, and its Solution is decided: two checks, `not_english` (fastText lid.176 English probability under 0.18, on every section whose type is not `testimonials`) and `repeat` (whitespace-collapsed, case-folded text equal to an earlier such section of the same swipe version, for every type), run on every section `copium.filters.drop_reason` keeps. Any failure prints one line per offender (swipe, version, block, check; never text), exits non-zero, and writes nothing under data/datasets/<name>/. The model is a pinned download to ~/.cache/copium/lid.176.bin, checked by sha256, never in the repository; tests inject a fake predictor.
Measured on snapshot data/snapshots/2026-12-12T124255Z with `--swipes data/census-passing-2026-12-12T1300.json` (80 ids): 178 repeat lines across 19 swipes and 0 not_english lines, so that build exits 1 today.
Never put swipe text in a test or a fixture. Nothing rents a GPU in this Task.

Goal:
The design's "Files it changes" section, built as written, with the testimonials exemption.

Verification:
- `uv run pytest` passes, and each new test fails before its code exists, including one where a `testimonials` section in Spanish passes and a `body` section in Spanish fails.
- In a `mktemp -d` copy of data/, `uv run copium build data/snapshots/2026-12-12T124255Z --name sales-v2 --format sales_page --planner-model claude-opus-5-5 --swipes data/census-passing-2026-12-12T1300.json` prints 178 lines ending in `: repeat` and 0 ending in `: not_english`, exits 1, and leaves no data/datasets/sales-v2.
- A build on a fixture snapshot with no repeat writes its dataset exactly as before.

Architecture:
* docs/designs/20261212-build-refuses-dirty-sections.md, the brief
* copium/filters.py, copium/build.py, the filters and the build
* tests/test_filters.py, tests/test_build.py, tests/fixtures.py, the tests you extend
* pyproject.toml, uv.lock, the dependency

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
