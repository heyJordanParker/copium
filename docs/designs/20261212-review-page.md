# Review page: whole held-out pages, scored

Status: decided. Jordan's criteria come from jarvis (18066). jarvis sees the page before Jordan.

## What Jordan sees

One card per held-out page, in a fixed order:

```text
┌ swipe 1481 · 13 sections ─────────────────────────────── 2 of 5 scored ┐
│ PLAN   audience · offer · angle, then each section: type, parts, goal   │
├──────────────────────────────────┬──────────────────────────────────────┤
│ DRAFT                            │ ORIGINAL                             │
│ [section 1]  click to score      │ section 1                            │
│ [section 2]                      │ section 2                            │
│ ...                              │ ...                                  │
├──────────────────────────────────┴──────────────────────────────────────┤
│ PAGE  score 1 2 3 4 5 6 7   vs original  worse · about the same · better│
│       [ ] ignores the plan   [ ] makes things up   comment ___________  │
│       Submit page                                                       │
└─────────────────────────────────────────────────────────────────────────┘
```

- Page answers are required: the score from 1 (unusable) through 4 (usable only with heavy editing) to 7 (ready to ship as written), the comparison with the original, and the two flags, each ticked only when true. The comment is optional. Submit stays disabled until the score and the comparison are set.
- Clicking a draft section opens the same form for that section, all optional. The draft section sits beside the original section with the same index and the plan's section.
- A page shows a note when the draft's section count differs from the plan's, and the draft's sections are still scored by their own index.
- Reloading the page shows every saved answer. Submitting again for the same page or section replaces the earlier answer.

## Sections in the draft

The writer separates sections with a line holding only `---`, the Markdown thematic break, in its training completion and so in its drafts. The review splits a draft on those lines to pair each draft section with its plan section and original section. No section on the 2026-12-12T154116Z snapshot holds a `---` line, and the build refuses any page whose copy holds a line of only `---`, naming it, so the separator can never collide with copy (jarvis, 18084). The separator joins the page rendering in docs/designs/20261212-copy-parts.md.

## Storage

Decision: copium/review.py, `data/datasets/<dataset>/reviews.jsonl`, .claude/loop/tick.py
Precedent: Argilla's feedback datasets. A dataset declares its questions once (rating, single label, multi label, text), each answer row stores responses keyed by question name, and a new question is one more entry in the settings, with old rows still valid.
First principles: Jordan's criteria will grow, and every answer must stay trainable later. Keying answers by question name keeps old rows readable when a question is added, and storing the plan, draft and original with each answer makes a row a training example without a join.

- `copium/review.py` declares `QUESTIONS`, the one place criteria live:

```python
QUESTIONS = [
    {"name": "score", "kind": "rating", "values": [1, 2, 3, 4, 5, 6, 7], "page": "required"},
    {"name": "vs_original", "kind": "label", "values": ["worse", "about_the_same", "better"], "page": "required"},
    {"name": "flags", "kind": "multi_label", "values": ["ignores_the_plan", "makes_things_up"], "page": "optional"},
    {"name": "comment", "kind": "text", "page": "optional"},
]
```

  The form renders from `QUESTIONS`, and the server validates each answer against it. Sections take every question as optional.
- `reviews.jsonl` holds one row per submitted answer, the last row for a key winning:

```json
{"adapter": "...", "swipeId": 1481, "versionId": 30612, "section": null,
 "responses": {"score": 5, "vs_original": "about_the_same", "flags": ["makes_things_up"], "comment": "..."},
 "plan": {...}, "draft": "...", "original": "...", "submittedAt": "2026-12-13T09:12:00Z"}
```

  `section` is null for the page, or the section's index. `draft` and `original` hold that page's or that section's text.
- The section-level Good or Bad marks of round 1 (`marks.jsonl`) stay as they are for sales-v1; the new page writes only `reviews.jsonl`.

## Report per round

`copium review --report <dataset> --adapter <adapter>` prints, from the last page answer per page: the pages scored of the pages held out, the mean score, the share of pages about the same as or better than the original, and each flag's count. tick.py's REVIEW line prints the same report, and a round's Triage starts when every held-out page has a page answer.

## Proof before Jordan

The page is shown to jarvis first, as screenshots taken with agent-browser, on invented fixture pages for the committed Evidence. A preview on real held-out pages is written under `data/` only.
