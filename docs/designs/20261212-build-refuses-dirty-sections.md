# Build refuses dirty sections

## Problem

Round 1 trained the writer on sections that are not English sales copy. jarvis counted 74 such completions among the 2,386 in `data/datasets/sales-v1/sft/train.jsonl`. Examples are swipe 81's rental listing grid, swipe 18's checkout banner and contact details, and the newsletter navigation in swipes 44 and 87.

constructor owns cleaning the library. copium's job is to refuse dirty input loudly, so a dirty snapshot never becomes a dataset without anyone noticing.

## Precedent

- **English rule**: datatrove's `LanguageFilter` (fastText `lid.176`, keep English with a score over 0.65), read from the datatrove 0.11.0 wheel. It replaces newlines with spaces before predicting.
- **How build applies it**: as a dbt test. A failing test fails the run. Nothing is dropped or quietly passed.

## The checks

`copium build` will run two checks on every section it would otherwise train on, meaning every section where `copium.filters.drop_reason` returns `None`:

| check | fails when |
|---|---|
| `not_english` | fastText `lid.176` gives English a probability under 0.18, on any section whose type is not `testimonials` (jarvis, message 17706: a customer quote may be in any language) |
| `repeat` | the section's text, with whitespace collapsed and case folded, equals an earlier such section of the same swipe version |

If any section fails, build exits non-zero and writes nothing under `data/datasets/<name>/`. It prints one line per offender to stderr, sorted by swipe id, then version id, then block id:

```text
swipe 1878 version 0 block 0: not_english
swipe 2084 version 0 block 0: repeat
```

The ids in the example are invented. A line names ids and the check only, never section text.

The English probability is taken from all 176 labels with `k=176`, not just the top one. A section that fastText labels as another language with low confidence can still have a meaningful English score.

## Why 0.18 and not datatrove's 0.65

datatrove's 0.65 drops web pages from a crawl. Applied to one section that fails the whole build, it refuses clean copy.

### The 80 census swipes

Measured on snapshot `2026-12-12T124255Z`, limited to the 80 `sales_page` swipe ids in `data/census-passing-2026-12-12T1300.json`. 1,947 sections from 76 swipes pass `drop_reason`. The other 4 swipes have no usable section.

| English probability at or below | sections failing | swipes |
|---|---|---|
| 0.65 (datatrove) | 92 | 25 |
| 0.50 | 16 | 12 |
| 0.40 | 5 | 4 |
| 0.30 | 2 | 2 |
| 0.20 | 1 | 1 |
| 0.15 | 0 | 0 |

At 0.65, these 92 sections fail, by swipe id:

| swipe | sections | swipe | sections |
|---|---|---|---|
| 1794 | 25 | 1857 | 3 |
| 2084 | 10 | 22 | 2 |
| 1795 | 8 | 1878 | 2 |
| 1799 | 8 | 2438 | 2 |
| 1843 | 6 | 7 | 1 |
| 1841 | 5 | 16 | 1 |
| 1851 | 5 | 19 | 1 |
| 46 | 3 | 32 | 1 |
| | | 42, 99, 1805, 1844, 1848, 1864, 2452, 2514, 2721 | 1 each |

Reading all 92 found that every one is written in English:

- About 80 are clean English copy. They include all-caps or title-case headlines (swipes 16, 46, 99, 1795), call-to-action blocks repeated down a page (2084's ten copies of one block, 1794, 22), offer stacks and bonus lists (1794, 1795, 1799, 1841, 1848, 1851), short leads (32, 1841, 1843), a client results list (7) and an urgency bar (2721).
- About 12 are English page chrome. They include order forms (swipes 19, 1843, 1851), logo walls (1844, 1864) and checkout badges (46), and analytics dashboard captures (2438).

Short and list-like sections score low because fastText learned English from sentences. A minimum length does not separate them either. Of the 20 failing sections with 50 or more words, 17 are clean offer stacks, comparisons and bonus lists.

The lowest-scoring section in this set is swipe 1878's guarantee and offer list. It is clean English in all caps, and fastText's top label for it is Japanese, with English at 0.20. Any threshold at 0.20 or above fails that section. So no non-English section exists in the census swipes.

### Round 1 train completions

| English probability at or below | completions failing |
|---|---|
| 0.65 (datatrove) | 145 |
| 0.50 | 49 |
| 0.30 | 9 |
| 0.20 | 1 |
| 0.15 | 0 |

The one completion at 0.20 or below is swipe 1837 block 34698, at 0.16. It is OCR letter soup from a PDF capture, top label Spanish.

### The threshold

0.18 sits between the lowest-scoring clean section (1878, 0.20) and the highest-scoring noise section found under it (1837, 0.16). On the census swipes it fails 0 sections. On round 1's train set it fails 1.

The English rule does not catch jarvis's 74. Those sections are English chrome, not another language. Swipe 81's two listing blocks score 0.48 and 0.57. Swipe 18's banner scores 0.64, swipe 87's navigation 0.64, and swipe 44's sections 0.67 or higher. datatrove's 0.65 catches three of the four owners' swipes, but on the census swipes it also refuses about 80 clean sections. The repeat check and constructor's own cleaning are what stop chrome. The English rule stops a genuinely non-English section.

## Repeats on the census swipes

The orchestrator measured 178 exact repeats among usable sections, across 19 swipes. Re-measuring with the same normalization, grouped by swipe version, gives the same counts:

| swipe | repeats | swipe | repeats |
|---|---|---|---|
| 2084 | 52 | 1841 | 5 |
| 2349 | 34 | 2503 | 5 |
| 2354 | 34 | 1795 | 3 |
| 1799 | 13 | 1843 | 2 |
| 1851 | 7 | 16, 18, 42, 1805, 1808, 1864, 2427 | 1 each |
| 22 | 6 | | |
| 46 | 5 | | |
| 1794 | 5 | | |

A repeat counts every copy after the first. So build on this snapshot will refuse with 178 `repeat` lines and 0 `not_english` lines, until constructor removes the repeats.

## How build gets the model

The model file is 131 MB, pinned by URL and sha256:

```text
https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin
sha256 7e69ec5451bc261cc7844e49e4792a85d7f09c06789ec800fc4a44aec362764e
```

`copium/filters.py` will download it once to `~/.cache/copium/lid.176.bin` and check the sha256 before loading it. The model never lands in the repository. Tests inject a fake predictor.

The dependency is `fasttext-numpy2-wheel`, the package datatrove names for `LanguageFilter`. It builds from source in about two minutes on the Mac.

## Files it changes

```text
copium/
├── filters.py         <- not_english(text) with the pinned lid.176 download; repeats(sections)
└── build.py           <- runs both checks on sections drop_reason keeps; prints offenders, exits 1, writes nothing
tests/
├── test_filters.py    <- invented English, invented Spanish, near-miss repeats that differ by more than case and spacing
└── test_build.py      <- a snapshot with one invented repeat exits 1, prints its ids, and leaves no dataset folder
pyproject.toml         <- fasttext-numpy2-wheel
```

## Acceptance checks

```text
uv run pytest tests/test_filters.py tests/test_build.py
```

Expected: every test passes, all with invented text.

```text
uv run copium build data/snapshots/2026-12-12T124255Z --name sales-v2 --format sales_page --planner-model claude-opus-5-5; echo $?
```

Expected, when the build reads only the census swipes:

- 178 lines ending in `: repeat`.
- 0 lines ending in `: not_english`.
- Exit status 1.
- No `data/datasets/sales-v2` folder.

Each check runs before any write. A build on a snapshot that passes both checks writes its dataset exactly as it does today.

## Amendment 2026-12-12: repeats are copy (jarvis, 17965)

When a page prints the same text more than once, that repetition is the copywriter's choice and part of the copy, and the writer can learn when to repeat only from copy as written. Text a page does not show, such as a capture clone, is a library defect that constructor's passing list guarantees absent, so build does not guess at it.

So build drops the `repeat` refusal and the `dup_lines` filter, which dropped sections whose lines repeat. `not_english` still refuses, testimonials still exempt. A swipe outside constructor's passing list still drops as `not_in_swipes`.

Precedent: LongWriter's AgentWrite (THUDM, 2024), which trains a writer to produce each section from the whole plan and the text already written, so the model learns the structure of the full piece, repetition included. First principles: a repeated guarantee or buy box placed down a long page is a conversion device; removing it teaches the writer a page shape no copywriter ships.
