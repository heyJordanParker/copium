# Report: whole-page examples

copium now plans, builds, trains on and drafts one whole page at a time. On the census list, all 57 pages are planned with 0 failures, and build writes 52 train and 5 held_out page examples. Each completion is the page's kept sections in order.

## Changes

- prompts/reverse_plan.md (`version: v2`): plans a whole page. It shows every section and ends with `The sections to plan, in order: [ids]`. The answer is `{"piece": {...}, "sections": [{"block", "goal", "points", "tone", "words"}, ...]}`.
- prompts/writer_system.md: the user gives a plan for a whole piece, and the answer is the whole piece, sections in order, one blank line apart, text only.
- copium/plan.py:
  - Pages:
    - `page_blocks` returns the `usable_blocks` in position order.
    - `pending_pages` and `plan_pages` make one call per page.
    - `plan_key(versionId, model, promptVersion)`.
  - `parse_plan` checks that the sections list the page's blocks, each once and in order. A wrong list is a plan error with the one retry.
  - A row is `{versionId, model, promptVersion, swipeId, plan}`. Its `piece` holds format, audience, awareness, offer and angle. Each section holds its `block` and the block's `type`.
  - A failure is `(versionId, problem)`, printed as `swipe S version V: problem`.
  - The CLI prints `planned N pages, M failed`.
- copium/build.py:
  - One example per swipe version: `{swipeId, versionId, prompt, completion}`.
  - The prompt's plan drops `block`, and each section's `words` is its real count.
  - The completion is the kept sections joined by `\n\n`.
  - Kept sections whose page has no plan, or whose plan lists other blocks, drop as `no_plan`.
  - dataset.json `sft` holds `train` and `held_out` page counts, `sections` (the kept sections), and the section-level `dropped`. `total` = `sections` + dropped = the block count.
- copium/drafts.py:
  - Pages are keyed by versionId. `MAX_NEW_TOKENS` is 22528.
  - `write` returns `{"text", "finished"}`. `finished` is true when the generated tokens include one of `generation_config.eos_token_id`.
  - Each DPO row records `finished` and has no `blockId`.
- scripts/run_sft.py:
  - `refuse_over_length` exits naming each over-length example as `swipe S version V: N tokens, over max_length M`, and never drops one. Otherwise it prints `longest example: N tokens`.
  - After training on CUDA, it prints `peak GPU memory X GB`.
- scripts/check_recipe.py:
  - `--dataset-dir` runs `refuse_over_length` with the recipe's tokenizer.
  - The one-step check passes `--use_liger_kernel false`.
- recipes/qwen3.8-27b/sft/config_lora.yaml: `max_length: 22528`, `use_liger_kernel: true`, `gradient_accumulation_steps: 4`, `eval_strategy: epoch`, `save_strategy: "no"`. The eval_steps, save_steps and save_total_limit lines are removed.
- pyproject.toml and uv.lock: `liger-kernel>=0.8.6; sys_platform == 'linux'` in the `gpu` group.
- Tests:
  - fake_planner answers a page plan for the ids the prompt lists.
  - test_plan covers page rows, the prompt's id list, missing, reordered and twice-listed sections, retries, resume, and failure order.
  - test_build covers page examples, a plan mismatch giving `no_plan`, and a repeated section kept twice in the page.
  - test_drafts covers page pairs and `finished` through a faked model.
  - test_recipes covers the over-length refusal, the longest print, and the recipe values.
  - test_review keeps its own section-shape plan, because copium/review.py is unchanged.
- README.md and ARCHITECTURE.md: the page plan, the whole-page example, the refusal, Liger, and drafts' `finished`.

## Evidence

- `uv run pytest`: 109 passed.
- The new tests on /tmp/copium-verify/whole-page-before, the tree before the change: 38 failed and 13 passed. The 13 that pass are older tests outside this change.
- `copium plan data/snapshots/2026-12-12T154116Z --format sales_page --swipes data/census-passing-1535.json` with the planner from cmod secrets, model claude-opus-5-5: `planned 57 pages, 0 failed`. A rerun gives `planned 0 pages, 0 failed`.
- The build in a `mktemp -d` copy of data/:
  - `52 train and 5 held_out pages from 961 sections`, total 32037, equal to the block count.
  - A script compared every example with the snapshot. All 57 completions equal the kept sections in position order, and all 57 plans have one section per kept section.
- `check_recipe.py --config recipes/qwen3.8-27b/sft/config_lora.yaml --dataset-dir <copy>/data/datasets/sales-v3/sft`, exit 0:
  - `longest example: 14903 tokens, max_length 22528`
  - `full model on meta: ... 496 LoRA-wrapped modules`
  - `4-layer step with random weights: loss 13.2152`, with Liger off
- The same with the recipe at `max_length: 4096`: exit 1, with 25 lines such as `swipe 1460 version 30562: 14903 tokens, over max_length 4096`, and `25 examples are over max_length 4096: raise max_length to fit them, never drop them`.
- `bash -n scripts/cloud_sft.sh scripts/remote_sft.sh`: passed.

## Findings

- The longest real page example is 14,903 tokens, not 21,061. The design measured prompts that carried a plan for every section. One page plan is shorter. The design's rule, the longest page rounded up to 1,024, gives 15,360. The recipe carries the decided 22,528, which fits every page with room for the fold recapture.
- copium/review.py is unchanged, as the task says. It reads `blockId` and the section-shape plan, so it cannot show the new whole-page draft rows until Jordan's review-page answer is built.
- dataset.json does not record `longestTokens`, which the design mentions. The task's decisions put the token count in run_sft.py and check_recipe.py, which have the recipe's tokenizer. Build has no tokenizer.
