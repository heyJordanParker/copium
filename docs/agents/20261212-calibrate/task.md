Story:
constructor will store a 0-5 copy-strength score on each sales swipe as `tags.copy_strength`. Before any score decides what trains, Jordan ranks 20 swipes blind, and the scores must agree with his ranking. After round 2, copium writes that blind ranking file so he can rank when he is back. From round 3, `copium build --min-score` keeps only strong swipes in train, and only once the check passes.

Business:
Read docs/designs/20261211-swipe-strength-scores.md, the brief, at commit be361e4. Build only these parts of it: "How build uses the score", "Calibration: the scores must agree with Jordan", and the `calibrate.py`, `cli.py`, `build.py` and test lines of "Files it changes".
Leave out the proven-run rule from "Market signal beats the model score". Its run-days threshold is set after constructor fills `tags.ad_run_days` on sales pages, and a later brief adds it. `copium calibrate` still reports the second agreement, Spearman's rho between `ad_run_days` and `copy_strength`, on swipes that have both, and prints "no swipe has both" when none do.
constructor owns the score and its rubric. copium never writes a rubric prompt or a score.
Round 2 trains without `--min-score`, so a build without it must behave exactly as it does today.
Fixtures are invented text and invented scores. Never put swipe text in a test. Nothing rents a GPU in this Task.

Goal:
```text
copium/calibrate.py   + calibration_set(records) -> 20 sales swipes, 4 per score 1-5 from tags.copy_strength, score 0 and thin buckets filled from the nearest bucket, chosen by the lowest sha256 of "copium-calibrate-v1:<versionId>", only swipes whose every section passes filters.drop_reason
                      + spearman(xs, ys) -> rho, average ranks for ties
                      + agreement(snapshot) -> Jordan's rho and the market rho, read from data/calibration/<snapshot>.jsonl
copium/cli.py         + copium calibrate <snapshot>: writes data/calibration/<snapshot>.jsonl (versionId, swipeId, constructor URL, empty rank; ordered by the hash; no score); once ranked, prints both rho values
                      ~ copium build --min-score N
copium/build.py       ~ with --min-score: a sales swipe without tags.copy_strength drops as unscored, one below N drops as below_min_score, train only; held_out unchanged; refuses unless the snapshot's calibration file is fully ranked with rho >= 0.6; dataset.json records minScore and rho
tests/test_calibrate.py  + the set is stable, spans the scores, hides them; spearman equals a hand-computed value with ties
tests/test_build.py   ~ below-threshold swipe leaves train and stays in held_out; unscored swipe counted; refuses without a passing calibration; no --min-score matches today's output
README.md, ARCHITECTURE.md  ~ copium calibrate and --min-score
```

Verification:
- `uv run pytest` passes, with each new test failing before its code exists.
- On a copy of data/ in /tmp, `copium build <snapshot> --name check --format sales_page` gives the same train and held_out counts as before this change: 1886 train, 162 held_out on the 2026-12-11T035810Z snapshot.
- On that copy, `copium build ... --min-score 3` exits non-zero with a message naming the missing calibration file, and creates no dataset folder.
- `copium calibrate 2026-12-11T035810Z` on that copy, where no swipe has `copy_strength`, exits non-zero with a message that no sales swipe carries `tags.copy_strength`.

Architecture:
* docs/designs/20261211-swipe-strength-scores.md, the brief
* copium/build.py, copium/filters.py, copium/cli.py, the build path and its filters
* tests/test_build.py, tests/fixtures.py, the tests and fixtures you extend

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
Verification failed: on the 2026-12-11T035810Z snapshot, 0 of 191 sales swipes pass `all(drop_reason(r, b) is None for b in r["blocks"])`, because every sales page has a section under 20 words or without a fit, so calibration_set can never fill. The orchestrator measured 73 unflagged sales swipes with no section dropped under a QUALITY_REASONS filter.
Decision: copium/calibrate.py calibration_set takes unflagged sales swipes with no section dropped under a QUALITY_REASONS filter. under_20_words, no_fit, other_format and no_plan never exclude a swipe.
Precedent: FineWeb-Edu scores and samples documents that already passed FineWeb's quality filters (its Gopher and C4 text-quality filters); length and planning gates are not quality.
First principles: a short headline is copy Jordan judges as part of the page, so excluding the page for it hides strong swipes from his ranking. A section with OCR errors or menu text makes him rank the scan, not the copy, so those swipes stay out.
Add a test where a swipe with one 5-word headline section is eligible and a swipe with one pipe_for_i section is not. Report the count of eligible sales swipes on the 2026-12-11T035810Z snapshot (73 expected).
