# Build quality filters

## Problem

Round 1 trained the writer on capture defects, and nothing told Jordan.

Nothing in `copium build` rejects a noisy or scrambled section. OCR text from PDF swipes writes `|` where the copy means `I`. Web captures read out of page order, with checkmark and step-number lines, rows of stars, and repeated labels inside the copy. Swipe 8's `faq` section holds testimonials. The writer learns every one of those as copy.

constructor is fixing capture at the source. copium still needs its own gate, so the next capture bug is caught and reported before training.

`dataset.json` for sales-v1 says `"unplanned": 2288` beside 2,386 trained, and nothing says why.

## Root cause

`copium/plan.py` `usable_blocks(record)` is the only gate. It drops flagged swipes, `noFitReason` blocks and blocks under `MIN_WORDS` (20). It never reads what the text says.

`copium/build.py` `sft_examples(records, plans, unplanned)` walks every format in the snapshot. It counts every section without a plan in one `unplanned` list. sales-v1 was built when only `sales_page` swipes had plans, so every usable section of every other format landed in `unplanned`.

`copium/build.py` `build()` writes one count for that list and nothing else. No drop has a reason, and no dropped section can be inspected.

The confirmed `unplanned` breakdown on snapshot `2026-12-11T035810Z`, re-run over `records.jsonl`, `usable_blocks` and the sales-v1 split files:

| format | unplanned |
|---|---|
| opt_in_page | 1033 |
| homepage | 687 |
| book_a_call_page | 219 |
| thank_you_page | 117 |
| application_page | 80 |
| ad | 61 |
| order_form | 47 |
| webinar_registration | 23 |
| upsell | 16 |
| sales_page | 3 |
| video | 2 |
| total | 2288 |

Only 3 of the 2,288 were sales_page sections without a plan. The other 2,285 were sections of formats sales-v1 never meant to train.

## Precedent: datatrove's filter pipeline

copium copies Hugging Face datatrove's filters (`src/datatrove/pipeline/filters/`) as FineWeb runs them:

- `BaseFilter.filter(doc)` returns `True` to keep, or `(False, reason)` to drop.
- `BaseFilter.run` counts `total`, `forwarded` and `dropped`, and `dropped_<reason>` for each drop.
- An optional `exclusion_writer` writes every dropped document with its reason, for inspection.
- Filters run in a fixed order, and a document is dropped by the first filter that rejects it.

copium's unit is a section, not a web page. Each filter below is a named step with a reason, run in order inside `build` and `plan`.

## Filters, measured on sales-v1

Every count is over the 2,592 sections in sales-v1 (2,386 train, 206 held out). A section counts under the first filter that drops it, as in datatrove. "any" counts every section the filter would drop alone.

| order | reason | rule | dropped (first match) | train | held out | swipes | any |
|---|---|---|---|---|---|---|---|
| 1 | `pipe_for_i` | a `\|` at a line start followed by a space or apostrophe, or a `\|` after whitespace followed by an apostrophe or by a space and a lowercase letter | 427 | 389 | 38 | 39 | 427 |
| 2 | `type_mismatch` | a section whose type is not `testimonials` holds a star row | 17 | 17 | 0 | 9 | 17 |
| 3 | `star_rows` | a line made only of star characters, or starting with 3 or more stars | 23 | 22 | 1 | 16 | 40 |
| 4 | `ui_lines` | 5 or more lines, and over 20% of them hold no letter or digit, or are a lone 1 or 2 digit number | 62 | 57 | 5 | 37 | 81 |
| 5 | `dup_lines` | over 30% of non-empty lines repeat an earlier line (Gopher `dup_line_frac` 0.30) | 15 | 15 | 0 | 14 | 36 |
| | total | | 544 | 500 | 44 | | |

What each filter drops, judged by reading samples of dropped and kept sections:

- `pipe_for_i` drops OCR text from PDF captures, where every pronoun `I` reads as `|`, and two-column pages interleave line by line. It keeps 97 sections with a `|` used as a separator, such as a footer like "Brand | All rights reserved" or a role line like "Writer | Coach". It also catches more than the orchestrator's 304 (274 train, 30 held out), because it counts `|` before an apostrophe and at a line start, which the earlier count missed.
- `type_mismatch` drops a non-testimonial section that holds star rows. Those are review cards the web capture read into the wrong section. Swipe 8's `faq` section (block 192) is one of them.
- `star_rows` drops testimonial sections with star rows. The writer would learn to print star rows as copy.
- `ui_lines` drops sections where icons and widgets became lines: a lone checkmark before each bullet, accordion `+` markers, countdown digits, numbered step badges read out of order.
- `dup_lines` drops sections that repeat the same lines: a testimonial wall captured twice, or table headers repeated per row. Swipe 8's `credentials` block, 782 lines and 74% of them repeats, also fails `dup_lines`, but `type_mismatch` drops it first.

Rejected filters, because they drop clean copy:

- FineWeb `line_punct_ratio` (under 12% of lines end in punctuation) drops 295 sections. Sales copy stacks headlines and bullets without end punctuation. Among the 246 it would drop beyond the filters above sit clean offer stacks and urgency sections.
- FineWeb `short_line_ratio` (over 67% of lines under 30 characters) drops 347 sections. Its drops include clean comparison tables and price blocks.
- C4's terminal-punctuation line filter and `min_num_sentences` drop headline and bullet sections for the same reason.
- A `faq` section with no question mark drops 3 sections. One of them is a clean refund-policy answer, and swipe 8's `faq` holds 9 question marks, so the rule misses the case it was meant for.

Out-of-order web reading has no direct test in a single section's text. `ui_lines` and `dup_lines` catch its residue. The rest stays for constructor's capture fix, and `constructor-report.md` below tells constructor where each drop came from.

## How build picks formats

`copium build` takes `--format`, required and repeatable, as `copium plan` already takes `--format`:

```text
copium build data/snapshots/2026-12-11T035810Z --name sales-v2 --format sales_page
```

A section of any other format drops as `other_format`. A section of a picked format with no plan from the planner model and prompt version drops as `no_plan`. A build with no `--format` exits with an argparse usage error, so no build silently counts other formats as unplanned.

## Where the filters run

`copium/filters.py` will hold the filters as an ordered list of `(reason, function)` and one function, `drop_reason(record, block)`, that returns the first reason or `None`. It covers `flagged_swipe`, `no_fit`, `under_20_words` and every quality filter.

`plan.usable_blocks(record)` will keep every block whose `drop_reason` is `None`. So `copium plan` never pays the planner for a section `build` would drop.

`build.sft_examples` will call `drop_reason` on every block, then check `other_format`, then `no_plan`, and count each drop under its reason.

## dataset.json

`dataset.json` will report every section in the snapshot exactly once, as datatrove's stats do:

```json
{
  "snapshot": "data/snapshots/2026-12-11T035810Z",
  "plannerModel": "claude-opus-5-5",
  "promptVersion": "v1",
  "formats": ["sales_page"],
  "sft": {
    "total": 0,
    "train": 0,
    "held_out": 0,
    "dropped": {
      "flagged_swipe": 0,
      "no_fit": 0,
      "other_format": 0,
      "under_20_words": 0,
      "pipe_for_i": 0,
      "type_mismatch": 0,
      "star_rows": 0,
      "ui_lines": 0,
      "dup_lines": 0,
      "no_plan": 0
    }
  }
}
```

`total` equals `train + held_out + sum(dropped)`, and equals the snapshot manifest's `blockCount`. Every reason appears, with 0 when nothing dropped under it. The old `unplanned` key goes. Its sections now count under `other_format` or `no_plan`.

## Exclusions file

`build` will write `data/datasets/<name>/excluded.jsonl`, datatrove's exclusion writer for copium. Each line names one dropped section:

```json
{"swipeId": 0, "versionId": 0, "blockId": 0, "format": "sales_page", "type": "faq", "reason": "type_mismatch"}
```

It holds ids and reasons only, never section text. The text stays in the snapshot, which `swipeId`, `versionId` and `blockId` find. It lists every reason, `other_format` included, so its line count equals `sum(dropped)`.

## Constructor report

Most quality drops are constructor capture defects, and constructor owns their fix. `build` will also write `data/datasets/<name>/constructor-report.md`, which the loop forwards to constructor after each build.

It lists each swipe with a quality drop, one line per swipe id, sorted by swipe id. Each line names every quality filter that dropped its sections, with the count and the block ids. It holds no swipe text. It covers only the quality filters (`pipe_for_i`, `type_mismatch`, `star_rows`, `ui_lines`, `dup_lines`), because the other reasons are copium's choices, not capture defects. An example with invented ids:

```text
# constructor report: sales-v2 from data/snapshots/2026-12-11T035810Z

- swipe 101: pipe_for_i 4 (blocks 11, 12, 15, 19)
- swipe 202: type_mismatch 1 (block 31); star_rows 2 (blocks 33, 37); dup_lines 1 (block 34)
```

## Files it changes

```text
copium/
├── filters.py         <- new: the ordered filters and drop_reason(record, block)
├── plan.py            <- usable_blocks keeps blocks whose drop_reason is None
├── build.py           <- formats, per-reason counts, excluded.jsonl, constructor-report.md
└── cli.py             <- build --format, required and repeatable
tests/
├── test_filters.py    <- new: one test per filter, invented text that each drops and keeps
└── test_build.py      <- dataset.json reasons add up, excluded.jsonl, constructor-report.md, --format
ARCHITECTURE.md        <- the build Decision lists the filters and the two new files
README.md              <- build --format
```

## Acceptance checks

Each test uses invented fixture text, never swipe text.

```text
uv run pytest tests/test_filters.py tests/test_build.py
```

Expected: every test passes. `test_filters.py` holds, for each filter, an invented section it drops and a near miss it keeps, such as a footer with a `|` separator for `pipe_for_i`.

```text
uv run copium build data/snapshots/2026-12-11T035810Z --name sales-v1-filtered --format sales_page --planner-model claude-opus-5-5
```

Expected `dataset.json` counts for the sales-v1 sections: `pipe_for_i` 427, `type_mismatch` 17, `star_rows` 23, `ui_lines` 62, `dup_lines` 15. Of the sections sales-v1 trained on, 2,048 stay (1,886 train, 162 held out). `other_format` is 2,285 sections minus any of them the quality filters drop first. `no_plan` is 3 minus any quality drops among them.

```text
uv run python -c "import json; d=json.load(open('data/datasets/sales-v1-filtered/dataset.json'))['sft']; m=json.load(open('data/snapshots/2026-12-11T035810Z/manifest.json')); assert d['total']==d['train']+d['held_out']+sum(d['dropped'].values())==m['blockCount']; print('ok')"
```

Expected: `ok`.

```text
uv run python -c "import json; d=json.load(open('data/datasets/sales-v1-filtered/dataset.json'))['sft']; n=sum(1 for _ in open('data/datasets/sales-v1-filtered/excluded.jsonl')); assert n==sum(d['dropped'].values()); print(n)"
```

Expected: the sum of `dropped`, and every line of `excluded.jsonl` carries only `swipeId`, `versionId`, `blockId`, `format`, `type` and `reason`.

```text
grep -c '^- swipe ' data/datasets/sales-v1-filtered/constructor-report.md
grep -n 'swipe 8:' data/datasets/sales-v1-filtered/constructor-report.md
```

Expected: one line per swipe with a quality drop, at least the 39 `pipe_for_i` swipes, and swipe 8's line reads `type_mismatch 7 (blocks 186, 189, 192, 193, 9644, 31666, 31667); star_rows 5 (blocks 185, 188, 191, 194, 9656); ui_lines 5 (blocks 183, 9645, 9647, 31660, 39268)`.

```text
uv run copium build data/snapshots/2026-12-11T035810Z --name no-format
```

Expected: an argparse usage error naming `--format`, and no `data/datasets/no-format` folder.
