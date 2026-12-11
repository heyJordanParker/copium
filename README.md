# copium

Trains a copywriting model that turns a plan into finished copy, from the swipes in constructor.

A frontier model plans a piece section by section. copium's writer model turns each section's plan into copy that sounds like the proven swipes in constructor: sales pages, landing pages, emails, ads and YouTube scripts. copium copies Hugging Face's alignment-handbook: supervised fine-tuning, then DPO, with QLoRA on `Qwen/Qwen3.5-9B`.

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

`copium plan <snapshot> [--limit N] [--format F]` asks the planner model to reverse-plan each usable section and appends each plan to `data/plans.jsonl`. It runs at most 2 calls at once and skips every section it already planned with the same model and prompt version, so a stopped run resumes.

- `COPIUM_PLANNER_URL`: an OpenAI-compatible base URL.
- `COPIUM_PLANNER_MODEL`: the model name to send.
- `COPIUM_PLANNER_KEY`: the endpoint's API key.

`copium build <snapshot> --name N [--planner-model M]` writes `data/datasets/N/sft/{train,held_out}.jsonl` in TRL's conversational prompt-completion format: the prompt is the writer's system prompt and the plan as JSON, and the completion is the section's text, so training learns only the copy. It uses only plans from planner model M, default `$COPIUM_PLANNER_MODEL`, at the prompt version in `prompts/reverse_plan.md`, and counts the sections it skips for lack of one. It sets each plan's `section.words` to the section's real word count. It drops `no_fit` blocks, blocks under 20 words, and flagged swipes. About a tenth of swipes are held out, fixed by the swipe id.

`copium drafts N --adapter <sft adapter> [--limit N]` has the SFT model write each section from its plan and writes `data/datasets/N/dpo/{train,held_out}.jsonl`: the real section is chosen and the model's draft is rejected. It resumes where it stopped.

## Training

1. Smoke-test on a Mac: `uv run python scripts/run_sft.py --config recipes/smoke/sft.yaml` trains a LoRA on `HuggingFaceTB/SmolLM2-135M-Instruct` for 10 steps from `data/datasets/smoke/sft`.
2. Pull, plan and build: `copium pull`, then `copium plan data/snapshots/<time>`, then `copium build data/snapshots/<time> --name <name>`. `build` reads `COPIUM_PLANNER_MODEL` unless `--planner-model` is given.
3. On a CUDA machine, set `dataset_dir` in `recipes/qwen3.5-9b/sft/config_qlora.yaml` to `data/datasets/<name>/sft` and run `uv run python scripts/run_sft.py --config recipes/qwen3.5-9b/sft/config_qlora.yaml`.
4. Draft: `copium drafts <name> --adapter outputs/qwen3.5-9b-sft-qlora`.
5. Set `dataset_dir` in `recipes/qwen3.5-9b/dpo/config_qlora.yaml` to `data/datasets/<name>/dpo` and run `uv run python scripts/run_dpo.py --config recipes/qwen3.5-9b/dpo/config_qlora.yaml`. DPO trains the SFT adapter further against a frozen copy of it, and saves the final adapter to `outputs/qwen3.5-9b-dpo-qlora`.

Any recipe value can be overridden on the command line, as in `--dataset_dir data/datasets/<name>/sft`.

## Tests

```sh
uv run pytest
```
