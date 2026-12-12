# calibrate report

## Result

`copium calibrate` and `copium build --min-score` are built from the brief's "How build uses the score" and "Calibration" sections. The proven-run rule is left out, as the task says.

```text
copium/
├── calibrate.py  + calibration_set, spearman (average ranks for ties), agreement, market_rho, passing_rho, write_calibration
├── build.py      ~ --min-score: unscored and below_min_score drops on train-split sales swipes; refuses without a passing calibration; dataset.json gains minScore and rho
└── cli.py        + copium calibrate <snapshot>; ~ build --min-score N
tests/
├── test_calibrate.py  + the set is stable, spans scores 1-5, fills a thin score from the nearest, takes only clean swipes, hides scores; spearman with ties; the CLI round trip; refuses an unscored snapshot
└── test_build.py      ~ weak and unscored swipes leave train, held_out keeps them; refuses without a file, with empty ranks, below 0.6
README.md, ARCHITECTURE.md  ~ calibrate, --min-score, constructor owns the score
```

How the pieces behave:

- `copium calibrate <snapshot>` takes the snapshot name or its folder.
  - On the first run it writes `data/calibration/<snapshot>.jsonl`. Each row holds `versionId`, `swipeId`, `url` and `rank: null`, and rows are ordered by the sha256 of `copium-calibrate-v1:<versionId>`.
  - The `url` is the snapshot manifest's `constructorUrl` without `/mcp`, plus `/swipes/<swipeId>`. That matches constructor's own `/swipes/:id` route.
  - Once every rank is filled, it prints Jordan's rho with `passes` or `misses` against the 0.6 bar. It also prints the `ad_run_days` vs `copy_strength` rho, or `no swipe has both`.
- Jordan's rho correlates the negated rank against the score, because rank 1 is the strongest.
- `--min-score` refuses in three cases, each exiting 1 with the calibration file path before any folder is created:
  - the calibration file does not exist
  - a rank is empty
  - rho is below 0.6
- `unscored` and `below_min_score` apply only to `sales_page` swipes in the train split, after `other_format` and before `no_plan`.
- Without `--min-score`, `dataset.json` has no `minScore`, no `rho`, and no new dropped keys. The existing exact-equality test pins this.

## Evidence

All runs on a copy of `data/` at `/tmp/copium-verify/calibrate/data`:

- `copium build <snapshot> --name check --format sales_page --planner-model claude-opus-5-5` printed `1886 train, 162 held_out`, the same as before.
- The same build with `--min-score 3` exited 1 with `--min-score needs a ranked calibration file, and .../calibration/2026-12-11T035810Z.jsonl does not exist: run copium calibrate first`. No `check3` folder was created.
- `copium calibrate 2026-12-11T035810Z` exited 1 with `no sales swipe in .../2026-12-11T035810Z carries tags.copy_strength`.
- `uv run pytest`: 91 passed.

Spearman values are checked by hand:

- `[1,2,3,4,5]` against `[1,2,2,4,5]` gives 9.5 / sqrt(10 x 9.5) = 0.9747.
- The CLI test ranks 20 swipes 1 to 20 against 5 tied score groups of 4. That gives sqrt(640 / 665) = 0.98.

Each new test fails on the code before this change:

- `tests/test_calibrate.py` imports `copium.calibrate`, which did not exist.
- Every `--min-score` test asserts train rows or a message containing the calibration file or its rank state. Before this change, argparse rejected `--min-score` with exit 2 and a usage message, so those assertions fail.
- The refusal tests assert on message text for that reason. A bare `SystemExit` would also pass on argparse's rejection.

## Queue: eligibility counts only quality drops

`calibration_set` now takes unflagged sales swipes with no section dropped under a `QUALITY_REASONS` filter. Short sections, `no_fit`, `other_format` and `no_plan` no longer exclude a swipe.

```diff lang="python" title="copium/calibrate.py"
-    clean = [r for r in scored_sales_swipes(records) if all(drop_reason(r, b) is None for b in r["blocks"])]
+    clean = [r for r in scored_sales_swipes(records) if not r["flags"] and all(drop_reason(r, b) not in QUALITY_REASONS for b in r["blocks"])]
```

- The new test `test_the_calibration_set_keeps_a_short_headline_and_leaves_out_quality_drops_and_flags` replaces the old eligibility test. A swipe with a 5-word section is chosen. A swipe with a `pipe_for_i` section is not, and neither is a flagged swipe. On the previous rule the result is `[]`, not `[7]`, so the test fails there.
- Eligible sales swipes on 2026-12-11T035810Z: 73, as expected.
- `uv run pytest`: 91 passed.
