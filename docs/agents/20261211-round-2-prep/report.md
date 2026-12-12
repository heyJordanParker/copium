# Round 2 prep report

A second round on a dataset now drafts every held-out section again, writes its own adapter, and opens a page with no marks. Round 1's page still serves the same 20 cards with the same marked count. Nothing rented a GPU. `data/datasets/sales-v1/marks.jsonl` does not exist yet, so nothing touched it.

## Changes

```text
recipes/qwen3.5-9b/sft/config_lora.yaml  ~ num_train_epochs: 1
copium/drafts.py      ~ preference_pair(example, draft, adapter) writes "adapter"; draft_split() holds only that adapter's (versionId, blockId); drafts(data_dir, name, write, adapter, limit, splits)
copium/review.py      ~ marks(dataset, adapter) keeps only that adapter's lines; app() samples only that adapter's pairs
copium/cli.py         ~ drafts passes --adapter into the pairs; review --adapter is required
scripts/cloud_sft.sh  ~ --run <name> is required (exit 2 without it); adapter=outputs/<name>; passes RUN to the instance
scripts/remote_sft.sh ~ run_sft.py --output_dir "outputs/$RUN"; copium drafts --adapter "outputs/$RUN"
pyproject.toml        ~ pytest addopts "-rf"
README.md, .claude/skills/verify/{SKILL.md, features/cloud-round.md, features/review.md}, .claude/skills/round/SKILL.md   ~ --run <name>, outputs/<round>, review --adapter
tests/                + per-adapter review, second-adapter drafts, epoch pin, --run r2, --run required
```

## Migration, run once

`data/datasets/sales-v1/dpo/held_out.jsonl` was copied to `/tmp/copium-held_out-before-migration.jsonl`. Then every line gained `"adapter": "outputs/qwen3.5-9b-sft-lora"`. Before the change, no line had an `adapter` key. The migration was a one-off Python command, with no file left in the repository.

## Evidence

- `uv run pytest`: 60 passed. The new and changed tests:
  - `test_page_shows_only_the_marks_of_the_adapter_it_serves` puts both `outputs/round-1` and `outputs/round-2` pairs in one dataset. A round 1 mark leaves the round 2 page at `0 of 20 marked`, with no marked card and no round 1 draft. A round 2 mark makes it `1 of 20`. The round 1 page still shows only its own mark and reason.
  - `test_drafts_with_a_second_adapter_draft_every_section_again`: `outputs/r1` drafts 2 sections, then `outputs/r2` drafts the same 2 again, then `outputs/r2` drafts 0. The file holds r1's 2 pairs and r2's 2 pairs.
  - `test_qwen_recipes_train_a_bf16_lora_then_dpo_on_the_sft_adapter` asserts `num_train_epochs == 1`.
  - The fake-host round now runs the real `scripts/remote_sft.sh`, with fake `uv`, `nvidia-smi` and `curl`. With `--run r2`, the fake `uv` recorded `run_sft.py ... --output_dir outputs/r2` and `copium drafts invented-dataset ... --adapter outputs/r2`. The adapter download rsync copies `/root/copium/outputs/r2/` to `outputs/r2/` with `--exclude=checkpoint-*`.
  - `test_cloud_sft_requires_a_run_name`: without `--run`, the script exits 2 and prints the usage line.
- After the migration, the task's check printed `206 {'outputs/qwen3.5-9b-sft-lora'}`. Every migrated row minus `adapter` equals its row in the backup, and both files have the same line count.
- I served `uv run copium review sales-v1 --adapter outputs/qwen3.5-9b-sft-lora --port 8766` and read both pages. Both pages printed the same line: `0 of 20 marked`, 20 cards, and the same 20 `versionId:blockId` keys in the same order. I stopped port 8766 by its process id, 93602. Port 8000 kept serving.
- `copium review x` with no `--adapter` exits with `the following arguments are required: --adapter`.
- `bash -n` passes for both scripts. `vastai show instances` lists 0.
