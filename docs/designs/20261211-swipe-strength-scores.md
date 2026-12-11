---
status: proposal
date: 2026-12-11
---
# Swipe strength scores

## The problem as Jordan sees it

constructor keeps only swipes it counts as proven and leaves ranking them for training to copium. Today `copium build` gives every sales page the same weight. A cheap ebook funnel teaches the writer as much as a long-form letter. Nothing lets the writer learn more from the strongest copy.

## The measured signals cannot rank

Measured with `uv run python` on `data/snapshots/2026-12-11T035810Z/records.jsonl`. The snapshot holds 5814 records, and 191 of them are `sales_page`. 164 of the 191 have no flags, so `build` uses only those 164.

The signals that would show real-world strength are empty:

| Field | Value on the 191 sales pages |
| --- | --- |
| `tags.known_control` | `unknown` on 191 |
| `tags.views` | `unknown` on 191 |
| `tags.ad_run_days` | `unknown` on 191 |
| `tags.stated_sales` | `unknown` on 146. The 45 others hold 30 distinct numbers the page claims about itself, from 500 to 1000000, with no unit |
| `ratings` | null on 191 |
| `tags.traffic` | `cold` 182, `warm` 6, `hot` 3 |

Every other field that could hint at strength, with its distribution:

| Field | Distribution | Why it cannot rank |
| --- | --- | --- |
| `tags.unit_amount` (price, cents) | `unknown` 43, `0` 19, 63 other distinct prices, most common `750000` 15 | Price measures the offer, not the copy. A $27 page can outsell a $7500 page. |
| `tags.billing` | `one_time` 128, `unknown` 43, `recurring` 18, `payment_plan` 2 | Offer shape, not copy quality. |
| `tags.sophistication` | `stage_3` 113, `stage_5` 33, `stage_4` 25, `stage_2` 18, `stage_1` 2 | Describes the market, not the page's skill. |
| `tags.awareness` | `solution_aware` 128, `problem_aware` 26, `product_aware` 23, `most_aware` 8, `unaware` 6 | Describes the reader, not the page's skill. |
| `tags.core_desire` | `superiority` 151, `comfortable_living` 20, `freedom_from_fear` 8, `survival` 5, `social_approval` 4, `none` 2, `care_for_loved_ones` 1 | A theme, not a strength. |
| `tags.audience_segment` | `b2c` 129, `b2b` 62 | A theme, not a strength. |
| Tone tags (`formal_vs_casual`, `funny_vs_serious`, `enthusiastic_vs_matter_of_fact`, `respectful_vs_irreverent`) | 2 to 3 values each | Style, not strength. |
| Page length (words across all blocks) | min 59, median 1913, max 20665 | Long-form is a format choice. Length rewards padding. |
| `channel` | `mcp` 160, `raindrop` 20, `import` 10, `web` 1 | How it was saved. |
| `saver` | 4 values, all Jordan | Who saved it. |

So no stored field separates a strong page from a weak one. The ranking has to come from reading the copy.

## Solution: copy FineWeb-Edu whole

FineWeb-Edu (Penedo et al., "The FineWeb Datasets", arXiv 2406.17557, and the `HuggingFaceFW/fineweb-edu` dataset card) works like this:

1. A strong model (Llama-3-70B-Instruct) reads each document with one fixed prompt and scores it on an additive 0-5 rubric. Each criterion adds 1 point, and each point demands more than the one below it. The model writes a short justification of up to 100 words, then the score.
2. The score is stored beside the document, as the `score` and `int_score` columns.
3. Training keeps documents at or above a threshold. FineWeb-Edu keeps `int_score >= 3`, the threshold its benchmark ablations picked. It also publishes `fineweb-edu-score-2` (threshold 2) for when volume matters more.

FineWeb-Edu then trains a small classifier on 450k model scores, because it scores billions of pages. copium scores 191 pages, so the planner model scores every swipe itself. That is the one deviation.

copium will do this:

```text
data/snapshots/<time>/records.jsonl
        │
   copium score   (planner endpoint, prompts/swipe_score.md, 2 calls at once)
        ▼
data/scores.jsonl   key: versionId, model, promptVersion   append-only, resumable
        │
   copium build --min-score 3
        ▼
data/datasets/<name>/sft/train.jsonl   only sections of swipes scoring >= 3
data/datasets/<name>/sft/held_out.jsonl   every swipe, unchanged
```

The unit scored is the swipe, not the section. Strength is a property of the whole argument: the promise, the proof, the offer, and the close work together. A section scored alone loses that context, and FineWeb-Edu also scores the whole document.

The scorer is the same `COPIUM_PLANNER_URL`, `COPIUM_PLANNER_MODEL` and `COPIUM_PLANNER_KEY` endpoint `copium plan` uses. `copium score` will reuse `plan.py`'s semaphore of 2 in-flight calls, its one retry with the parse error, and its skip of every key `data/scores.jsonl` already holds. A stopped run resumes and never pays twice.

Each `data/scores.jsonl` row will hold `versionId`, `swipeId`, `model`, `promptVersion`, `score` (0 to 5) and `justification`. The prompt asks for one JSON object, `{"justification": "...", "score": 3}`, so the existing `response_format={"type": "json_object"}` call works unchanged. FineWeb-Edu ends with a `Educational score: <n>` line instead. JSON is the copium convention for every planner answer.

`copium build` will drop, not repeat. It keeps a sales-page swipe's sections in `train` only when its score is at or above `--min-score` (default 3). This copies FineWeb-Edu's threshold exactly. Repeating strong swipes' sections was rejected for three reasons. FineWeb-Edu does not do it. Repeating a 1-epoch run's examples overfits the writer to a few pages' wording, which is the opposite of learning a style. And dropping is easy to check: the manifest says which swipes trained.

Four build rules make the threshold safe:

- The threshold applies to `train` only. `held_out` keeps every swipe, so the 20-draft review sample (lowest SHA-256 of `copium-review-v1:<versionId>:<blockId>`) stays the same across rounds and rounds stay comparable.
- The threshold applies to `sales_page` only. Other formats have no scores yet and pass through unchanged.
- A sales swipe with no score for the planner model and prompt version is dropped and counted as `unscored` in `dataset.json`, the same way `unplanned` sections are counted today.
- `dataset.json` will record `minScore`, the scorer model and prompt version, and the count of kept, dropped and unscored swipes.

If fewer than half the 164 usable sales swipes score 3 or more, the first scoring run shows it, and the design falls back to FineWeb-Edu's own second threshold, `--min-score 2`.

## Rubric draft: prompts/swipe_score.md

This copies FineWeb-Edu's prompt structure line for line: the framing sentence, "Points are accumulated based on the satisfaction of each criterion", five cumulative "Add 1 point if" criteria, the document, the 100-word justification, and the score. Each criterion names its source in direct-response practice. The sources stay out of the prompt itself.

| Point | Criterion | Source |
| --- | --- | --- |
| 1 | A complete sales argument: a reader, a problem, a product, and a request for the order | E. St. Elmo Lewis's AIDA model; Claude Hopkins, *Scientific Advertising* (1923), "salesmanship in print" |
| 2 | Specific, concrete claims instead of generalities | Hopkins, *Scientific Advertising*, chapter "Being Specific" |
| 3 | One big idea, promised in the headline, carried through, and matched to the reader's awareness and the market's sophistication | Eugene Schwartz, *Breakthrough Advertising* (1966); David Ogilvy, *Ogilvy on Advertising* (1983), "the big idea" |
| 4 | Proof and risk reversal: testimonials, demonstration, credentials, a guarantee, and the reader's objections answered | Joseph Sugarman, *The Adweek Copywriting Handbook* (2007), raising and resolving objections; Robert Collier, *The Robert Collier Letter Book* (1937) |
| 5 | Control quality: every section pulls the reader into the next, the offer gives a reason to act now, and nothing could be cut | Sugarman's "slippery slide"; Hopkins's "reason why"; Gary Halbert, *The Boron Letters* (1984) |

The draft prompt file:

```markdown
---
version: v1
---
Below is a piece of direct-response marketing copy. Evaluate how strong it is as copy that sells, using the additive 5-point scoring system described below. Points are accumulated based on the satisfaction of each criterion:

- Add 1 point if the piece makes a complete sales argument: it speaks to a reader, names a problem or desire they have, presents a product as the answer, and asks for the order, even if the argument is generic, thin or badly written.
- Add another point if the piece makes specific, concrete claims instead of generalities: numbers, names, mechanisms, results and details a reader could check, even if its structure or proof is weak.
- Award a third point if the piece hangs on one clear big idea that the headline promises and the body keeps, and it speaks to the reader at the right level: what they already know about their problem and the solutions, and how many similar claims they have already heard.
- Grant a fourth point if the piece proves its promise and removes the reader's risk: testimonials, demonstrations, credentials or case results, a guarantee, and answers to the objections a skeptical reader would raise.
- Bestow a fifth point if the piece reads like a proven control: every section pulls the reader into the next, the offer gives a strong reason to act now, and no section could be cut without losing sales.

The piece is a {{format}}. Its sections, in order:

{{swipe}}

After examining the piece, answer with one JSON object and nothing else, in this shape:

{"justification": "why the piece earns its total, in up to 100 words, never quoting the piece", "score": 3}

`score` is the total points, a whole number from 0 to 5.
```

`{{format}}` and `{{swipe}}` are the same placeholders `prompts/reverse_plan.md` fills, so `render_prompt` fills them unchanged. The justification never quotes the piece, because `data/scores.jsonl` stays git-ignored but the rule keeps swipe text out of every derived file.

## Calibration: the scores must agree with Jordan

A 0-5 score from the planner model means nothing until it agrees with what Jordan calls strong copy. FineWeb-Edu checked its classifier against its model scores (F1 at threshold 3), never against people. copium adds a human check before `build` uses any score, because the set is small enough for Jordan to read.

The calibration set is 20 sales swipes picked across the score range. `copium score --calibrate` will take 4 swipes from each score 1 to 5 (scores 0 and the shortfall of a thin bucket fill from the nearest bucket), choosing within a bucket by the lowest SHA-256 of `copium-calibrate-v1:<versionId>`, so the same prompt version always picks the same set.

It writes `data/calibration/<model>-<promptVersion>.jsonl`, one row per swipe: `versionId`, `swipeId`, the constructor URL, and an empty `rank`. Rows are ordered by that hash, not by score, and the file holds no score, so Jordan ranks blind. He fills `rank` from 1 (strongest) to 20, with no ties.

The statistic is Spearman's rank correlation between his ranks and the model's scores. Model ties take their average rank, the standard tie rule. The bar is ρ ≥ 0.6. With 20 items, ρ ≥ 0.45 is already significant at p < 0.05, and 0.6 is the conventional lower edge of a strong correlation, so passing means the rubric orders copy the way Jordan does, not by chance.

`copium build --min-score` will refuse to run unless the calibration file for the scorer's model and prompt version exists, is fully ranked, and clears 0.6. `dataset.json` will record ρ.

When ρ misses, the rubric is revised: a Proposal names the swipes where Jordan and the model disagree most (by id), the criterion that misjudged them, and the changed wording. The prompt version moves to `v2`, `copium score` scores all swipes again under the new key, and a new calibration file is drawn and ranked. Old rows stay in `data/scores.jsonl` for comparison, as old plans do.

Jordan's ranking takes about 40 to 60 minutes: 20 pages at a median of 1913 words, skimmed for 2 to 3 minutes each to judge strength, plus a few minutes to order them. This is an estimate, and the first calibration measures it.

## Files it changes

```text
copium/
├── prompts/
│   └── swipe_score.md        + the rubric above, version v1
├── copium/
│   ├── score.py              + score(records, data_dir, fmt="sales_page"): reuses plan.py's ask, retry, IN_FLIGHT and held-key skip
│   │                           + calibration_set() and spearman(): writes the 20-swipe file, checks ρ >= 0.6
│   ├── plan.py               ~ the request loop moves to a shared helper both commands call, so there is one way to call the planner
│   ├── build.py              ~ reads data/scores.jsonl, filters train by --min-score, writes minScore and swipe counts to dataset.json
│   └── cli.py                ~ copium score [--limit N] [--format F] [--calibrate]; copium build --min-score N
├── tests/
│   ├── test_score.py         + fake planner: append-only rows, resume skips held keys, a bad answer retried once;
│   │                           calibration set is stable per version and hides scores; spearman matches a hand-computed value
│   └── test_build.py         ~ below-threshold swipe leaves train, stays in held_out; unscored swipe counted; refuses without a passing calibration
├── ARCHITECTURE.md           ~ data flow gains score and data/scores.jsonl; a Decision for the threshold and train-only rule
└── README.md                 ~ copium score in the command list
```

## Cost

Scoring is one call per swipe:

- The 164 unflagged sales swipes `build` can use: 164 calls.
- All 191 sales swipes, if Jordan wants flagged ones scored too: 191 calls.

Input size: the 164 swipes hold 419488 words, about 560k input tokens, median 1913 words per page, longest 13487 words, so every page fits one call without cutting. Output is about 150 tokens per call.

Time at 2 calls at once: `plans.jsonl` has no timestamps, so per-call latency is an estimate, not a measurement. At 20 to 30 seconds per call (a 2.5k-token median input and a short answer from a frontier model), 191 calls take 96 rounds of 2, about 32 to 48 minutes. 164 calls take about 27 to 41 minutes. The calls go through Jordan's cli-proxy-api subscription, so there is no per-token charge.

A repeat run after a prompt version change costs the same again. A new snapshot costs one call per new swipe version only.

## Acceptance check

1. `copium score --limit 4` on the real snapshot appends 4 rows to `data/scores.jsonl`, each with an integer `score` from 0 to 5 and a justification of 100 words or fewer.
2. Running it again with no limit skips those 4 and scores the rest. `data/scores.jsonl` then holds exactly one row per unflagged sales swipe for the model and `v1`.
3. `copium score --calibrate` writes 20 rows to `data/calibration/<model>-v1.jsonl` with no scores in them. Jordan ranks them, and Spearman's ρ between his ranks and the scores is 0.6 or higher. Below 0.6, the rubric goes to `v2` and steps 1 to 3 repeat.
4. `copium build --min-score 3` refuses to run before step 3 passes. After it passes, it writes a dataset whose `dataset.json` shows kept, dropped and unscored sales swipes. No `train.jsonl` row comes from a sales swipe scoring below 3. `held_out.jsonl` row count equals a build without `--min-score`.
5. `uv run pytest` passes, including `tests/test_score.py` and the new `tests/test_build.py` cases.
