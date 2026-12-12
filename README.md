# copium

Trains a copywriting model that turns a plan into finished copy, from the swipes in constructor.

A frontier model plans a whole piece: the piece, then each section in order. copium's writer model turns that page plan into the whole piece as copy that sounds like the proven swipes in constructor: sales pages, landing pages, emails, ads and YouTube scripts. copium copies Hugging Face's alignment-handbook: supervised fine-tuning, then DPO, with a bf16 LoRA on `Qwen/Qwen3.8-27B` (recipes/qwen3.8-27b, from round 2) or `Qwen/Qwen3.5-9B` (recipes/qwen3.5-9b, round 1).

Every swipe, plan, dataset and model output lives under `data/` and `outputs/`, which git ignores.

## Setup

```sh
uv sync
```

## Commands

Each command takes `--data <folder>` before the command name, default `./data`.

`copium pull` pages constructor's `dataset.records` MCP tool into `data/snapshots/<UTC time>/records.jsonl` and `manifest.json`. A snapshot is never changed.

- `COPIUM_CONSTRUCTOR_URL`: constructor's MCP endpoint, default `https://swipes.parkerlabs.co/mcp`.
- `COPIUM_CONSTRUCTOR_TOKEN`: a bearer token from constructor's `bin/users token`.

`copium plan <snapshot> [--limit N] [--format F] [--swipes FILE]` asks the planner model to reverse-plan each page in one call, the piece and one plan per usable section in page order, and appends each page plan to `data/plans.jsonl`. An answer whose section list is not the page's usable sections, each once and in order, is a plan error and is asked once more. It runs at most 2 calls at once and skips every page it already planned with the same model and prompt version, so a stopped run resumes.

- `COPIUM_PLANNER_URL`: an OpenAI-compatible base URL.
- `COPIUM_PLANNER_MODEL`: the model name to send.
- `COPIUM_PLANNER_KEY`: the endpoint's API key.

`copium build <snapshot> --name N --format F [--format G ...] [--planner-model M] [--min-score S] [--swipes FILE]` writes `data/datasets/N/sft/{train,held_out}.jsonl` in TRL's conversational prompt-completion format: one example per swipe version: the prompt is the writer's system prompt and the page plan as JSON, and the completion is the page in copium's part markup (`copium/render.py`), so training learns only the copy, a whole page at a time. It uses only plans from planner model M, default `$COPIUM_PLANNER_MODEL`, at the prompt version in `prompts/reverse_plan.md`, It sets each section's `words` to its real word count. A page whose plan does not list exactly its kept sections drops them as `no_plan`. It drops each section under the first reason that applies: `flagged_swipe`, `no_fit`, `under_20_words`, the quality filters in `copium/filters.py` (`pipe_for_i`, `type_mismatch`, `star_rows`, `ui_lines`), `other_format` for a format not named by `--format`, and `no_plan`. `dataset.json` counts `train` and `held_out` pages, the `sections` they hold, and every other section once under one `dropped` reason. `excluded.jsonl` lists each dropped section's ids and reason, and `constructor-report.md` lists each swipe's quality drops by block id for constructor. About a tenth of swipes are held out, fixed by the swipe id.

Every block is read in constructor's copy-parts shape: `parts` is an ordered list of `{type, text, by, number, tags}`, with part types pre_head, headline, deck, subhead, body_copy, bullet, testimonial, pull_quote, caption, call_to_action and ps. `copium/render.py` renders a page one way for the planner's input and the training completion: one `<section type="...">` per kept block in position order, one blank line apart, and inside it one element per part named for its type, with `number` and `by` as attributes only when set, text escaped with `xml.sax.saxutils`. `parse_page` reads it back. `build` refuses a block whose rendering does not parse back to the same parts (`round_trip`) or that holds a character XML 1.0 cannot hold (`xml_illegal`). Each page plan section carries `parts`, the part types copied from the data. `build` refuses, naming swipe, version, block and part index, when a part that is not a testimonial scores under 0.18 English on fastText `lid.176`. It also refuses a kept block without `parts` (`no_parts`). `type_mismatch` and `star_rows` read only parts that are not testimonials, so a rated quote inside a lead keeps its block.

`copium calibrate <snapshot>` writes `data/calibration/<snapshot>.jsonl`: 20 sales swipes picked across constructor's `tags.copy_strength` score, 4 per score 1 to 5, each with its constructor URL, an empty `rank`, and no score. Jordan fills `rank` from 1 (strongest) to 20. Run again, it prints Spearman's rho between his ranks and `copy_strength`, which must reach 0.6, and rho between `ad_run_days` and `copy_strength` on swipes that have both. With `--min-score S`, `build` keeps a sales swipe's sections in train only when its `copy_strength` is at least S, dropping the rest as `unscored` or `below_min_score`. `--swipes FILE` on `plan` and `build` takes a JSON list of swipe ids, such as constructor's census list of passing pages: `plan` plans only those swipes, and `build` drops every section of an unlisted swipe of a built format as `not_in_swipes` and records `swipesFile` and `swipesCount` in dataset.json. held_out keeps every swipe. It refuses to run until the snapshot's calibration file is fully ranked with rho >= 0.6, and records `minScore` and `rho` in `dataset.json`.

`copium drafts N --adapter <sft adapter> [--split train|held_out] [--limit N] [--batch-size 16]` has the SFT model write each page whole from its page plan, a batch at a time, and writes `data/datasets/N/dpo/{train,held_out}.jsonl`: the real page is chosen, the model's draft is rejected, and `finished` is true when the draft ended on the end-of-turn token. `--split` drafts one split only. Each pair records the adapter that drafted it, and a page counts as drafted only for that adapter. Each batch is saved as it finishes, so a stopped run resumes.

`copium review N --adapter <adapter> [--port 8000]` serves a page at http://localhost:8000 with one card per held-out page that adapter drafted in `dpo/held_out.jsonl`: the page plan on top, then the draft and the original side by side, section by section. Score each page from 1 to 7, compare it with the original (worse, about the same, better), tick `ignores the plan` or `makes things up` only when true, and add an optional comment. Click a draft section to answer the same questions for that section, all optional. The questions live in `QUESTIONS` in `copium/review.py`. Each submit appends one row to `data/datasets/N/reviews.jsonl` with `adapter`, `swipeId`, `versionId`, `section` (null for the page), `responses` keyed by question name, `plan`, `draft`, `original` and `submittedAt`. The last row per page or section wins. `copium review N --adapter <adapter> --report` prints the pages scored, the mean score, the share about the same or better, and each flag's count; the page header shows the same line.

## Training

1. Smoke-test on a Mac: `uv run python scripts/run_sft.py --config recipes/smoke/sft.yaml` trains a LoRA on `HuggingFaceTB/SmolLM2-135M-Instruct` for 10 steps from `data/datasets/smoke/sft`.
2. Pull, plan and build: `copium pull`, then `copium plan data/snapshots/<time>`, then `copium build data/snapshots/<time> --name <name> --format sales_page`. `build` reads `COPIUM_PLANNER_MODEL` unless `--planner-model` is given.
3. Train in the cloud: `scripts/cloud_sft.sh <name> --run <round> --recipe <path> [--train "<run_sft.py overrides>"] [--draft "<copium drafts args>"] [--max-hours <h>]` rents the cheapest reliable Vast.ai RTX PRO 6000 WS whose driver supports CUDA 13.2, with Vast's `vastai` CLI. It copies the tracked files and `data/datasets/<name>` to the instance and runs `scripts/remote_sft.sh` there, which runs `uv sync --group gpu`, trains the `--recipe` on `data/datasets/<name>/sft`, and drafts the held-out split. The instance's log streams to the Mac. Training writes the adapter to `outputs/<round>`. The script copies `outputs/<round>`, without its `checkpoint-*` folders, and `data/datasets/<name>/dpo/held_out.jsonl` back, then destroys the instance on every exit and prints `vastai show instances`. `run_sft.py` refuses an example longer than `max_length` and prints the longest example's tokens. Before a round on a new recipe, run `uv run python scripts/check_recipe.py --config <recipe> [--dataset-dir data/datasets/<name>/sft]` on the Mac. With `--dataset-dir` it first counts each example's tokens with the recipe's tokenizer and exits naming every example over the recipe's `max_length`, the same check `run_sft.py` runs before training, which also prints `peak GPU memory` after training on CUDA. It builds the full model on the meta device, applies the recipe's LoRA and prints the LoRA-wrapped module count, then runs one SFT step on the smoke dataset with the model cut to its first 4 layers and random weights, and prints the loss. `--recipe` names the recipe the rented GPU trains, such as `recipes/qwen3.8-27b/sft/config_lora.yaml`.
4. Review: `copium review <name> --adapter outputs/<round>`, and score every held-out page.
5. Draft the train split with `copium drafts <name> --adapter outputs/<round>`, then set `dataset_dir` in `recipes/qwen3.5-9b/dpo/config_lora.yaml` to `data/datasets/<name>/dpo` and run `uv run python scripts/run_dpo.py --config recipes/qwen3.5-9b/dpo/config_lora.yaml` on a CUDA machine. DPO trains the SFT adapter further against a frozen copy of it, and saves the final adapter to `outputs/qwen3.5-9b-dpo-lora`.

Any recipe value can be overridden on the command line, as in `--dataset_dir data/datasets/<name>/sft`.

## Tests

```sh
uv run pytest
```
