# The review page counts and shows only the served adapter's marks

Outcome: brief

## Problem

A new round on the same dataset would show the old round's marks. Jordan opens the review page for round 2 and sees every card already marked Good or Bad, with round 1's reasons, and a header reading `20 of 20 marked`. Round 2's gate ("Jordan marked the previous round's 20 drafts") then passes without a single new mark.

## Root cause

`copium/review.py`:

- `marks(dataset)` builds `{(versionId, blockId): line}` from every line of `marks.jsonl`. It drops the `adapter` key that `mark()` writes on each line.
- `app(dataset, adapter)`'s `page()` passes `saved.get(key)` to `card_html()` and counts `sum(key in saved for key in by_key)`.
- `review_sample()` picks the same 20 held-out sections every round, by design (ARCHITECTURE.md, Decisions). So every key round 2 shows already has a round 1 line.

Two more facts make round 2 worse than stale marks. Both come from reading the code, not from a run:

- `copium/drafts.py`'s `draft_split()` skips every `(versionId, blockId)` already in `dpo/held_out.jsonl`. A second `copium drafts --split held_out` on the same dataset writes 0 drafts, so round 2's page shows round 1's drafts too.
- `copium/cli.py` gives `review --adapter` the default `outputs/qwen3.5-9b-sft-lora`, the same path every round, because `recipes/qwen3.5-9b/sft/config_lora.yaml`'s `output_dir` never changes. A filter on `adapter` matches nothing new while both rounds carry that same string.

## Solution

The decided change, in `copium/review.py`:

- `marks(dataset, adapter)` keeps only lines whose `adapter` equals `adapter`, last line per key winning as now.
- `app()`'s `page()` calls `marks(dataset, adapter)`, so cards and the `marked` count both use the served adapter's marks alone.

```diff lang="python" title="copium/review.py"
-def marks(dataset):
-    return {(line["versionId"], line["blockId"]): line for line in read_jsonl(dataset / "marks.jsonl")}
+def marks(dataset, adapter):
+    return {(line["versionId"], line["blockId"]): line for line in read_jsonl(dataset / "marks.jsonl") if line["adapter"] == adapter}
```

```diff lang="python" title="copium/review.py"
     async def page(request):
-        saved = marks(dataset)
+        saved = marks(dataset, adapter)
```

The filter works only when each round names its adapter by a path no earlier round used, and only when the page shows that adapter's drafts. Two follow-up Problems, each with its proposed Solution, for the Orchestrator to approve:

- Adapter name per round. Proposal: each round writes its SFT adapter to `outputs/<round>/qwen3.5-9b-sft-lora` (the round's `--output_dir`), and `copium review --adapter` becomes required, as `copium drafts --adapter` already is.
- Drafts per adapter. Proposal: `preference_pair()` writes `adapter` on each DPO pair, `draft_split()` treats a pair as held only for the same adapter, and `app()` samples only the served adapter's pairs.

## Files changed

- `copium/review.py`: `marks()`, `app()`'s `page()`
- `tests/test_review.py`: the new test below, and `test_mark_appends_an_unpaired_preference_line_and_the_last_one_wins` calls `review.marks(folder, "outputs/adapter")`

## Test

`test_page_shows_only_the_marks_of_the_adapter_it_serves` in `tests/test_review.py`:

1. Build the 25-pair dataset with the existing `dataset(tmp_path, range(25))` helper.
2. Post one mark through `TestClient(review.app(folder, "outputs/round-1"))`.
3. Open `TestClient(review.app(folder, "outputs/round-2"))` and GET `/`.
4. Assert the header holds `0</span> of 20 marked`, and no card holds the class `card good` or `card bad`.
5. Post one mark through the round 2 client, GET `/` again, and assert `1</span> of 20 marked`.
6. Assert `review.marks(folder, "outputs/round-1")` still holds exactly the round 1 line.

## Acceptance check

`uv run pytest -q tests/test_review.py` prints `5 passed`. Before the change, `test_page_shows_only_the_marks_of_the_adapter_it_serves` fails at step 4, because the round 2 page reads `1</span> of 20 marked`.
