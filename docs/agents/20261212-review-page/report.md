# Review page: whole held-out pages, scored

Done, with one red test outside this change: `tests/test_pull.py::test_an_oversized_page_is_asked_again_with_half_the_limit` fails on an MCP "Server-sent event exceeded the 7000 byte limit" error. Nothing in `test_pull.py`, `copium/constructor.py` or `tests/fake_constructor.py` names review (`trace grep -c review` → no matches).

## What changed

- `copium/review.py`: `QUESTIONS` is the only home of the criteria. The page shows one card per held-out page of the adapter, in `held_out.jsonl` order: the piece plan, then each section's plan line above the draft section and the original section. Draft and original split on lines of only `---`. A note shows when the draft's section count differs from the plan's. The page form needs score and `vs_original`, and `Submit page` stays disabled until both are set. Clicking a draft section opens the same form for that section, all optional. `POST /reviews` validates against `QUESTIONS` and appends a row to `reviews.jsonl`: `adapter`, `swipeId`, `versionId`, `section` (null or the 0-based index), `responses`, `plan`, `draft`, `original`, `submittedAt`. `answers()` keeps the last row per (`versionId`, `section`). `report()` and `report_line()` give the header line. The Good or Bad form, `mark()`, `marks()` and the 20-page sample are gone. `marks.jsonl` is left on disk and read by nothing.
- `copium/cli.py`: `copium review <dataset> --adapter <a> --report` prints the report line.
- `.claude/loop/tick.py`: REVIEW prints the report per dataset and adapter by running `uv run copium review --report` (tick runs on system python3, which cannot import copium). The triage action fires when scored equals pages and pages is not 0.
- `tests/test_review.py`: the cards, 9 refused answers that break `QUESTIONS`, refused unknown page or section, last answer wins with the stored row shape, optional section answers, report numbers across adapters, and the `--report` CLI line.
- Docs: `.claude/skills/verify/features/review.md` rewritten; verify `SKILL.md`, `features/README.md`, `doctor.sh`, round `SKILL.md`, `loop.md`, `README.md`, `ARCHITECTURE.md` now describe scoring and `reviews.jsonl`.

## Evidence

- `uv run pytest -q` → 118 passed, 1 failed (test_pull, above).
- `tests/test_review.py` against HEAD's `copium/review.py` → 15 failed. Against the new one → 15 passed.
- Fixture: 3 invented pages (`/tmp/copium-fixture/make_fixture.py`), served with `uv run copium --data $run/data review fixture --adapter outputs/fixture --port 8765`, driven by headless agent-browser:
  - Page 1: clicked `5`, `about the same`, `makes things up`, then `Submit page`.
  - Page 1 section 2: clicked the draft section, then `3` and `Submit section 2`.
  - After reload: header `1 of 3 pages scored, mean 5.0, 100% about the same or better, ignores the plan 0, makes things up 1`. Page 1 top line `page scored · 1 of 3 sections scored`. Page radios still checked, and section 2's form holds `score=3`.
  - `reviews.jsonl`: `None {'score': 5, 'vs_original': 'about_the_same', 'flags': ['makes_things_up']}` and `1 {'score': 3, 'flags': []}`.
- `python3 .claude/loop/tick.py` with the fixture copied to `data/datasets/review-fixture` (then removed) printed `review-fixture  outputs/fixture  1 of 3 pages scored, mean 5.0, 100% about the same or better, ignores the plan 0, makes things up 1`, and `sales-v1  outputs/qwen3.5-9b-sft-lora  0 of 206 pages scored, ...`.
- Screenshots: [1-open.png](1-open.png), [2-after-reload.png](2-after-reload.png), [3-section-2-open.png](3-section-2-open.png), [4-header.png](4-header.png).

## Notes for the owner

- The report prints flags in `QUESTIONS` order: `ignores the plan`, then `makes things up`.
- A section submit sends `flags: []` when no flag is ticked.
- The full-page screenshot shows the sticky header partway down. That is the screenshot tool stitching the page. `4-header.png` shows the header at the top.
