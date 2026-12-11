---
status: approved
date: 2026-12-11
---
# Swipe strength scores

## The problem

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

So no stored field separates a strong page from a weak one today. Until a market signal exists, the ranking has to come from reading the copy.

## Solution: copy FineWeb-Edu whole

FineWeb-Edu (Penedo et al., "The FineWeb Datasets", arXiv 2406.17557, and the `HuggingFaceFW/fineweb-edu` dataset card) works like this:

1. A strong model (Llama-3-70B-Instruct) reads each document with one fixed prompt and scores it on an additive 0-5 rubric. Each criterion adds 1 point, and each point demands more than the one below it. The model writes a short justification of up to 100 words, then the score.
2. The score is stored on the dataset itself, beside the document, as the `score` and `int_score` columns.
3. Training keeps documents at or above a threshold. FineWeb-Edu keeps `int_score >= 3`, the threshold its benchmark ablations picked. It also publishes `fineweb-edu-score-2` (threshold 2) for when volume matters more.

FineWeb-Edu then trains a small classifier on 450k model scores, because it scores billions of pages. The library holds 191 sales pages, so the model scores every swipe itself. That is the one deviation.

### Ownership: constructor owns the whole score

A strength score is a fact about a swipe. constructor owns swipes and their tags, the library Jordan browses, and Don's block picks. So constructor owns the whole copy-strength score: the rubric, the scorer, the list and the guideline. It stores the score as the swipe tag `copy_strength`, a whole number from 0 to 5, the same way FineWeb-Edu stores its score as a column beside the document. constructor starts from the rubric draft below and checks it with its own `/eval-tagger` before the tag reaches the library.

The split:

| Owner | Owns |
| --- | --- |
| constructor | The rubric, the scorer, the list, the guideline, and the `copy_strength` tag. Every rubric revision. |
| copium | Only consumes the tag: the `--min-score` threshold in `copium build`, the run-days threshold for a proven run, and the calibration of `copy_strength` against Jordan's ranking. copium never edits the rubric. |

copium reads the score through `dataset.records`, like every other tag. copium never calls a model to score and keeps no score file and no rubric prompt.

```text
constructor: swipe ──constructor's scorer and rubric──> tags.copy_strength = 0..5
        │
   copium pull   (dataset.records, unchanged)
        ▼
data/snapshots/<time>/records.jsonl   tags.copy_strength beside every other tag
        │
   copium calibrate   ──> data/calibration/<snapshot>.jsonl   Jordan ranks 20 swipes blind
        │
   copium build --min-score 3
        ▼
data/datasets/<name>/sft/train.jsonl      sections of swipes that pass the threshold
data/datasets/<name>/sft/held_out.jsonl   every swipe, unchanged
```

The unit scored is the swipe, not the section. Strength is a property of the whole argument: the promise, the proof, the offer and the close work together. A section scored alone loses that context, and FineWeb-Edu also scores the whole document.

### Sequence: score only clean swipes, once

Scanned swipes carry OCR errors, such as `|` where the copy means `I`. Web swipes carry menu text and read out of page order. A model reading them scores the scan, not the copy. constructor is re-extracting them, which gives them new versionIds, so a score taken now would attach to versions about to be replaced.

So scoring, the calibration set and Jordan's ranking run only on the first snapshot `copium pull` takes after constructor reports its library clean and in page order. They also cover only sections that pass build's quality filters, `drop_reason(record, block)` in [20261211-build-quality-filters.md](/Users/jordan/Developer/copium/docs/designs/20261211-build-quality-filters.md). The calibration set takes only swipes whose every section passes `drop_reason`. That way nothing is scored or ranked twice.

### How build uses the score

`copium build` will drop, not repeat. It keeps a sales-page swipe's sections in `train` only when the swipe passes the threshold, `--min-score` (default 3). This copies FineWeb-Edu's threshold exactly.

Repeating strong swipes' sections was rejected for three reasons. FineWeb-Edu does not do it. Repeating a 1-epoch run's examples overfits the writer to a few pages' wording, which is the opposite of learning a style. And dropping is easy to check: `dataset.json` says which swipes trained.

Four build rules make the threshold safe:

- The threshold applies to `train` only. `held_out` keeps every swipe, so the 20-draft review sample (lowest SHA-256 of `copium-review-v1:<versionId>:<blockId>`) stays the same across rounds, and rounds stay comparable.
- The threshold applies to `sales_page` only. Other formats have no scores yet and pass through unchanged.
- A sales swipe with no `tags.copy_strength` drops as `unscored`, a reason in the drop counts that [20261211-build-quality-filters.md](/Users/jordan/Developer/copium/docs/designs/20261211-build-quality-filters.md) adds to `dataset.json`. A swipe below the threshold drops as `below_min_score`.
- `dataset.json` will record `minScore` and the calibration's Spearman ρ.

If fewer than half the usable sales swipes score 3 or more, the first clean snapshot shows it, and the threshold falls back to FineWeb-Edu's own second threshold, `--min-score 2`.

## Market signal beats the model score

Run length is how direct response proves a control: a page that keeps running keeps making money. constructor already fills run length for ads in `tags.ad_run_days`: in today's snapshot it holds a value on 4946 of 4947 ads and `unknown` on 1. On all 191 sales pages it is `unknown`.

constructor will fill `tags.ad_run_days` for the 127 sales pages that have a web address (`sourceUrl`), from the Internet Archive's CDX index: the days between the first and the last snapshot that returned HTTP 200. The 64 sales pages imported as PDFs and screenshots have no web address and stay `unknown`.

Where a real market signal exists, it outranks the model score:

- A swipe with a proven run passes `--min-score` whatever `copy_strength` says. The model reads the copy. The market measured whether it sold.
- `copy_strength` ranks only swipes with no proven run.
- `copium calibrate` reports a second agreement: Spearman's ρ between `ad_run_days` and `copy_strength`, on every swipe that has both.

What counts as proven is a run-days threshold copium sets after it sees the distribution constructor fills. copium owns that number, because it decides what trains. It goes into `build` as a constant and into `dataset.json` as `provenRunDays`.

## Rubric draft handed to constructor

constructor owns this rubric from here on. It starts from this draft, checks it with `/eval-tagger`, and may change any line. This draft copies FineWeb-Edu's prompt structure line for line: the framing sentence, "Points are accumulated based on the satisfaction of each criterion", five cumulative "Add 1 point if" criteria, the document, the 100-word justification, and the score. Each criterion names its source in direct-response practice. The sources stay out of the prompt itself.

| Point | Criterion | Source |
| --- | --- | --- |
| 1 | A complete sales argument: a reader, a problem, a product, and a request for the order | E. St. Elmo Lewis's AIDA model; Claude Hopkins, *Scientific Advertising* (1923), "salesmanship in print" |
| 2 | Specific, concrete claims instead of generalities | Hopkins, *Scientific Advertising*, chapter "Being Specific" |
| 3 | One big idea, promised in the headline, carried through, and matched to the reader's awareness and the market's sophistication | Eugene Schwartz, *Breakthrough Advertising* (1966); David Ogilvy, *Ogilvy on Advertising* (1983), "the big idea" |
| 4 | Proof and risk reversal: testimonials, demonstration, credentials, a guarantee, and the reader's objections answered | Joseph Sugarman, *The Adweek Copywriting Handbook* (2007), raising and resolving objections; Robert Collier, *The Robert Collier Letter Book* (1937) |
| 5 | Control quality: every section pulls the reader into the next, the offer gives a reason to act now, and nothing could be cut | Sugarman's "slippery slide"; Hopkins's "reason why"; Gary Halbert, *The Boron Letters* (1984) |

The draft prompt:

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

`{{format}}` and `{{swipe}}` match the placeholders in `prompts/reverse_plan.md`. The answer is JSON, not FineWeb-Edu's closing `Educational score: <n>` line, because JSON is easier to parse without error.

## Calibration: the scores must agree with Jordan

A 0-5 score from a model means nothing until it agrees with what Jordan calls strong copy. FineWeb-Edu checked its classifier against its model scores (F1 at threshold 3), never against people. copium adds a human check before `build` uses any score, because the set is small enough for Jordan to read.

`copium calibrate <snapshot>` will pick 20 sales swipes across the score range from `tags.copy_strength`: 4 from each score 1 to 5. Score 0 and the shortfall of a thin bucket fill from the nearest bucket. Within a bucket it chooses by the lowest SHA-256 of `copium-calibrate-v1:<versionId>`, so a snapshot always yields the same set. It picks only swipes whose every section passes `drop_reason`.

It writes `data/calibration/<snapshot>.jsonl`, one row per swipe: `versionId`, `swipeId`, the constructor URL, and an empty `rank`. Rows are ordered by that hash, not by score, and the file holds no score, so Jordan ranks blind. He fills `rank` from 1 (strongest) to 20, with no ties.

The statistic is Spearman's rank correlation between his ranks and the model's scores. Model ties take their average rank, the standard tie rule. The bar is ρ ≥ 0.6. With 20 items, ρ ≥ 0.45 is already significant at p < 0.05, and 0.6 is the conventional lower edge of a strong correlation. Passing means the rubric orders copy the way Jordan does, not by chance.

`copium calibrate` also reports ρ between the model score and the market signal on every swipe that has both, once constructor stores one.

`copium build --min-score` will refuse to run unless the calibration file for the snapshot exists, is fully ranked, and clears 0.6.

When ρ misses, copium sends constructor a needs-info item with the swipe ids where Jordan's rank and `copy_strength` disagree most. constructor revises its rubric and rescores. copium then draws a new calibration set from the rescored tags, and Jordan ranks it. copium never edits the rubric.

Jordan's ranking takes about 40 to 60 minutes: 20 pages at a median of 1913 words, skimmed for 2 to 3 minutes each to judge strength, plus a few minutes to order them. This is an estimate, and the first calibration measures it.

## Files it changes

In copium:

```text
copium/
├── copium/
│   ├── calibrate.py          + calibration_set(records) and spearman(): writes the blind 20-swipe file from tags.copy_strength, checks ρ >= 0.6
│   ├── build.py              ~ reads tags.copy_strength, drops unscored and below_min_score sales swipes from train, passes a proven market run, writes minScore and ρ
│   └── cli.py                ~ copium calibrate <snapshot>; copium build --min-score N
├── tests/
│   ├── test_calibrate.py     + the set is stable per snapshot, spans the scores and hides them; spearman matches a hand-computed value
│   └── test_build.py         ~ below-threshold swipe leaves train and stays in held_out; unscored swipe counted; proven run passes at any score; refuses without a passing calibration
├── ARCHITECTURE.md           ~ data flow gains calibrate; a Decision for the threshold, the train-only rule and constructor owning the score
└── README.md                 ~ copium calibrate in the command list
```

copium gets no `copium score` command, no `data/scores.jsonl` and no rubric prompt. `copium pull` and `plan.py` do not change.

In constructor, constructor's own design decides the files: the rubric, the scorer, the `copy_strength` tag, and `ad_run_days` for sales pages from the Internet Archive.

## Cost

Scoring is one model call per swipe, run by constructor:

- The 164 unflagged sales swipes in today's snapshot: 164 calls. The clean snapshot's count replaces this.
- All 191 sales swipes: 191 calls.

Input size: the 164 swipes hold 419488 words, about 560k input tokens, median 1913 words per page, longest 13487 words. Every page fits one call without cutting. Output is about 150 tokens per call.

Time: `plans.jsonl` has no timestamps, so per-call latency is an estimate, not a measurement. At 20 to 30 seconds per call and 2 calls at once, the limit on the shared subscription endpoint, 191 calls take 96 rounds of 2, about 32 to 48 minutes. 164 calls take about 27 to 41 minutes. A subscription endpoint has no per-token charge.

A rubric version change costs the same again. A new snapshot costs one call per new swipe version only.

Jordan's calibration costs about 40 to 60 minutes per rubric version.

## Acceptance check

1. constructor reports its library clean and in page order, and `copium pull` takes the first snapshot after it.
2. Every unflagged `sales_page` record in that snapshot carries `tags.copy_strength`, an integer from 0 to 5. The 127 sales pages with a `sourceUrl` carry `tags.ad_run_days` or `unknown` where the Internet Archive has no snapshot.
3. `copium calibrate <snapshot>` writes 20 rows to `data/calibration/<snapshot>.jsonl` with no scores in them, all from swipes whose every section passes `drop_reason`. Jordan ranks them, and Spearman's ρ between his ranks and `copy_strength` is 0.6 or higher. Below 0.6, copium sends constructor the most-disagreeing swipe ids as a needs-info item, constructor revises and rescores, and steps 2 and 3 repeat.
4. `copium build --format sales_page --min-score 3` refuses to run before step 3 passes. After it passes, `dataset.json` counts `unscored` and `below_min_score` drops and records `minScore` and ρ. No `train.jsonl` row comes from a sales swipe below 3 unless it has a proven market run. The `held_out.jsonl` row count equals a build without `--min-score`.
5. `uv run pytest` passes, including `tests/test_calibrate.py` and the new `tests/test_build.py` cases.
