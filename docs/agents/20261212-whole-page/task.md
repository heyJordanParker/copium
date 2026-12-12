Story:
The writer learns copy one section at a time and never sees a page whole, so it cannot learn a page's order, its pacing, or where copy repeats. A sales page sells through its sequence, so the writer must learn whole pages.

Business:
Read docs/designs/20261212-whole-page-examples.md. jarvis approved it (18010): one example per page, max_length set from the longest passing page, over-length pages refused and never dropped or cut, Liger fused cross-entropy, and a memory-proof smoke round first. Build nothing for the review page: copium/review.py stays as it is until Jordan answers.

Decisions you implement, decided:
- Plans are per page. One planner call reads the whole page and returns `{"piece": {"audience", "offer", "angle"}, "sections": [{"block": <section id>, "goal", "points", "tone", "words"}, ...]}`, one entry for each section `usable_blocks` keeps, in page order, every id exactly once. A plans.jsonl row is keyed by (versionId, model, promptVersion) and holds the page plan with `piece` filled as today (format, audience, awareness, offer, angle) and each section's `type` from its block. `prompts/reverse_plan.md` becomes the page prompt at `version: v2`; there is one planner prompt. A wrong section list is a plan error and gets the one retry, as today.
- An example is one swipe version: prompt is the writer system prompt and the page plan as JSON, with each section's `words` set to its real count; completion is every kept section's text in `position` order, joined by one blank line. `prompts/writer_system.md` says the user gives a plan for a whole piece and the answer is the whole piece, sections in order, text only.
- `scripts/run_sft.py` refuses an over-length example: it exits naming each one's swipeId and versionId and its token count, and otherwise prints the longest example's token count. It never drops one. `scripts/check_recipe.py --config <recipe> --dataset-dir <sft folder>` runs that same check with the recipe's tokenizer on the Mac, and its one-step check turns `use_liger_kernel` off, since Liger needs CUDA.
- recipes/qwen3.8-27b/sft/config_lora.yaml: `max_length: 22528`, `use_liger_kernel: true`, `gradient_accumulation_steps: 4` (52 train pages give 13 updates instead of 3), `eval_strategy: epoch`, `save_strategy: "no"`. liger-kernel joins the `gpu` dependency group.
- `scripts/run_sft.py` prints `peak GPU memory <GB>` from `torch.cuda.max_memory_allocated` after training when CUDA is present, so the smoke round proves the fit.
- copium/drafts.py drafts each held-out page whole, and each draft row records `finished`, true when generation ended on the end-of-turn token.

Measured on snapshot data/snapshots/2026-12-12T154116Z with --swipes data/census-passing-1535.json and the Qwen/Qwen3.8-27B tokenizer: 57 pages keep sections, 52 train and 5 held-out; the longest page with a per-section plan is 21,061 tokens (swipe 1460). Planner calls go to the endpoint in `cmod secrets get copium planner-url` and `planner-key`, model claude-opus-5-5, at most 2 at once. Never put swipe text in a test or a fixture. Nothing rents a GPU.

Goal:
copium/
├── plan.py      <- one call per page, page plan rows, section list validated
├── build.py     <- one example per swipe version, whole page as the completion
└── drafts.py    <- whole-page drafts with `finished`
prompts/
├── reverse_plan.md   <- v2, plans a whole page
└── writer_system.md  <- writes a whole piece from a page plan
scripts/
├── run_sft.py        <- refuses over-length examples, prints longest tokens and peak GPU memory
└── check_recipe.py   <- --dataset-dir runs the length check; one-step check without Liger
recipes/qwen3.8-27b/sft/config_lora.yaml <- max_length 22528, Liger, accumulation 4, eval per epoch
pyproject.toml, uv.lock   <- liger-kernel in the gpu group
tests/                    <- page plans, page examples, over-length refusal, drafts `finished`
README.md, ARCHITECTURE.md <- the whole-page example

Verification:
- `uv run pytest` passes; each new test fails on the code before your change.
- `uv run copium plan data/snapshots/2026-12-12T154116Z --format sales_page --swipes data/census-passing-1535.json` with the planner env set plans 57 pages and reports its failures; rerun it until 0 pages are pending.
- In a `mktemp -d` copy of data/, `uv run copium build data/snapshots/2026-12-12T154116Z --name sales-v3 --format sales_page --planner-model claude-opus-5-5 --swipes data/census-passing-1535.json` writes 52 train and 5 held_out examples, each completion the page's kept sections in order.
- `uv run python scripts/check_recipe.py --config recipes/qwen3.8-27b/sft/config_lora.yaml --dataset-dir <that copy>/data/datasets/sales-v3/sft` passes and prints the longest page's tokens; with a copy of the recipe at `max_length: 4096` it exits naming the pages over it.
- `bash -n scripts/cloud_sft.sh scripts/remote_sft.sh` passes.

Architecture:
* docs/designs/20261212-whole-page-examples.md, the approved design
* copium/plan.py, copium/build.py, copium/drafts.py, the pipeline
* prompts/reverse_plan.md, prompts/writer_system.md, the prompts
* scripts/run_sft.py, scripts/check_recipe.py, training and its Mac check
* recipes/qwen3.8-27b/sft/config_lora.yaml, pyproject.toml, the recipe and dependencies
* tests/test_plan.py, tests/test_build.py, tests/test_drafts.py, tests/test_recipes.py, tests/fake_planner.py, tests/fixtures.py, the tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
