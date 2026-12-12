# copium

Trains a copywriting model that turns a plan into finished copy, from the swipes in constructor.

A frontier model plans a piece section by section. copium's writer model turns each section's plan into copy that sounds like the proven swipes in constructor: sales pages, landing pages, emails, ads and YouTube scripts. copium copies Hugging Face's alignment-handbook: supervised fine-tuning, then DPO, with a bf16 LoRA on `Qwen/Qwen3.8-27B` (recipes/qwen3.8-27b, from round 2) or `Qwen/Qwen3.5-9B` (recipes/qwen3.5-9b, round 1).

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

`copium plan <snapshot> [--limit N] [--format F] [--swipes FILE]` asks the planner model to reverse-plan each usable section and appends each plan to `data/plans.jsonl`. It runs at most 2 calls at once and skips every section it already planned with the same model and prompt version, so a stopped run resumes.

- `COPIUM_PLANNER_URL`: an OpenAI-compatible base URL.
- `COPIUM_PLANNER_MODEL`: the model name to send.
- `COPIUM_PLANNER_KEY`: the endpoint's API key.

`copium build <snapshot> --name N --format F [--format G ...] [--planner-model M] [--min-score S] [--swipes FILE]` writes `data/datasets/N/sft/{train,held_out}.jsonl` in TRL's conversational prompt-completion format: the prompt is the writer's system prompt and the plan as JSON, and the completion is the section's text, so training learns only the copy. It uses only plans from planner model M, default `$COPIUM_PLANNER_MODEL`, at the prompt version in `prompts/reverse_plan.md`, It sets each plan's `section.words` to the section's real word count. It drops each section under the first reason that applies: `flagged_swipe`, `no_fit`, `under_20_words`, the quality filters in `copium/filters.py` (`pipe_for_i`, `type_mismatch`, `star_rows`, `ui_lines`, `dup_lines`), `other_format` for a format not named by `--format`, and `no_plan`. `dataset.json` counts every section once, as `train`, `held_out` or one `dropped` reason. `excluded.jsonl` lists each dropped section's ids and reason, and `constructor-report.md` lists each swipe's quality drops by block id for constructor. About a tenth of swipes are held out, fixed by the swipe id.

`copium calibrate <snapshot>` writes `data/calibration/<snapshot>.jsonl`: 20 sales swipes picked across constructor's `tags.copy_strength` score, 4 per score 1 to 5, each with its constructor URL, an empty `rank`, and no score. Jordan fills `rank` from 1 (strongest) to 20. Run again, it prints Spearman's rho between his ranks and `copy_strength`, which must reach 0.6, and rho between `ad_run_days` and `copy_strength` on swipes that have both. With `--min-score S`, `build` keeps a sales swipe's sections in train only when its `copy_strength` is at least S, dropping the rest as `unscored` or `below_min_score`. `--swipes FILE` on `plan` and `build` takes a JSON list of swipe ids, such as constructor's census list of passing pages: `plan` plans only those swipes, and `build` drops every section of an unlisted swipe of a built format as `not_in_swipes` and records `swipesFile` and `swipesCount` in dataset.json. held_out keeps every swipe. It refuses to run until the snapshot's calibration file is fully ranked with rho >= 0.6, and records `minScore` and `rho` in `dataset.json`.

`copium drafts N --adapter <sft adapter> [--split train|held_out] [--limit N] [--batch-size 16]` has the SFT model write each section from its plan, a batch at a time, and writes `data/datasets/N/dpo/{train,held_out}.jsonl`: the real section is chosen and the model's draft is rejected. `--split` drafts one split only. Each pair records the adapter that drafted it, and a section counts as drafted only for that adapter. Each batch is saved as it finishes, so a stopped run resumes.

`copium review N --adapter <adapter> [--port 8000]` serves a page at http://localhost:8000 with 20 held-out pairs that adapter drafted in `dpo/held_out.jsonl`, and shows only that adapter's marks, each showing the plan, the real section and the model's draft. Mark each draft Good or Bad with a reason. Each save appends one line to `data/datasets/N/marks.jsonl` in TRL's unpaired preference format (`prompt`, `completion`, `label`) plus `versionId`, `blockId`, `adapter`, `reason` and `markedAt`. The last line per section wins.

## Training

1. Smoke-test on a Mac: `uv run python scripts/run_sft.py --config recipes/smoke/sft.yaml` trains a LoRA on `HuggingFaceTB/SmolLM2-135M-Instruct` for 10 steps from `data/datasets/smoke/sft`.
2. Pull, plan and build: `copium pull`, then `copium plan data/snapshots/<time>`, then `copium build data/snapshots/<time> --name <name> --format sales_page`. `build` reads `COPIUM_PLANNER_MODEL` unless `--planner-model` is given.
3. Train in the cloud: `scripts/cloud_sft.sh <name> --run <round> --recipe <path> [--train "<run_sft.py overrides>"] [--draft "<copium drafts args>"] [--max-hours <h>]` rents the cheapest reliable Vast.ai RTX PRO 6000 WS whose driver supports CUDA 13.2, with Vast's `vastai` CLI. It copies the tracked files and `data/datasets/<name>` to the instance and runs `scripts/remote_sft.sh` there, which runs `uv sync --group gpu`, trains the `--recipe` on `data/datasets/<name>/sft`, and drafts the held-out split. The instance's log streams to the Mac. Training writes the adapter to `outputs/<round>`. The script copies `outputs/<round>`, without its `checkpoint-*` folders, and `data/datasets/<name>/dpo/held_out.jsonl` back, then destroys the instance on every exit and prints `vastai show instances`. `run_sft.py` drops every example longer than `max_length` and prints how many. Before a round on a new recipe, run `uv run python scripts/check_recipe.py --config <recipe>` on the Mac. It builds the full model on the meta device, applies the recipe's LoRA and prints the LoRA-wrapped module count, then runs one SFT step on the smoke dataset with the model cut to its first 4 layers and random weights, and prints the loss. `--recipe` names the recipe the rented GPU trains, such as `recipes/qwen3.8-27b/sft/config_lora.yaml`.
4. Review: `copium review <name> --adapter outputs/<round>`, and mark the 20 drafts.
5. Draft the train split with `copium drafts <name> --adapter outputs/<round>`, then set `dataset_dir` in `recipes/qwen3.5-9b/dpo/config_lora.yaml` to `data/datasets/<name>/dpo` and run `uv run python scripts/run_dpo.py --config recipes/qwen3.5-9b/dpo/config_lora.yaml` on a CUDA machine. DPO trains the SFT adapter further against a frozen copy of it, and saves the final adapter to `outputs/qwen3.5-9b-dpo-lora`.

Any recipe value can be overridden on the command line, as in `--dataset_dir data/datasets/<name>/sft`.

## Tests

```sh
uv run pytest
```
