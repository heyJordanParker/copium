---
name: round
description: Run one copium training round on a rented Vast.ai GPU, from smoke to the review page Jordan scores. Use when the loop's Ship stage ships a round, and never before Jordan has scored every page of the previous round's review.
---

# Run a round

A round is copium's sweep. It trains on a whole dataset and drafts every held-out section, and Jordan scores every held-out page on the review page. So a round starts only after he has judged the last one.

## 1. Check the gate

Run `python3 .claude/loop/tick.py`. Stop when any of these holds:

- VAST shows credit under $3, or any instance.
- The round's design in `docs/designs/` is missing, or a brief it names is not verified.

## 2. Smoke when the cloud path changed

Run `git log -1 --format=%cI -- scripts/cloud_sft.sh scripts/remote_sft.sh scripts/run_sft.py copium/drafts.py pyproject.toml uv.lock` and compare it with the last passing smoke in `docs/agents/`. When the files are newer, run the verify Skill's `round-smoke` from [cloud-round.md](../verify/features/cloud-round.md) first, and keep its log as Evidence.

## 3. Train and draft

Run in the background, with the dataset, a round name no earlier round used, and the overrides the round's design names. The adapter lands in `outputs/<round>`, and every draft and mark of the round carries that path:

```sh
scripts/cloud_sft.sh <dataset> --run <round> --recipe recipes/qwen3.8-27b/sft/config_lora.yaml --max-hours 3.5 --train "--save_strategy no <design overrides>" --draft "--max-new-tokens 6144" > /tmp/copium-verify/<round>/cloud.log 2>&1
```

The script refuses to rent when the Vast credit is under $3, the floor that keeps total spend within Jordan's $22 cap.

Watch the log with Monitor for `rented instance`, `downloads at`, `eval_loss`, `train_runtime`, `drafted`, `destroyed instance`, `STILL BILLING`, and every error. Never edit `scripts/cloud_sft.sh` while it runs.

## 4. Prove the round

- `vastai show instances` lists 0.
- `outputs/<round>/adapter_model.safetensors` exists.
- `data/datasets/<dataset>/dpo/held_out.jsonl` holds one line per held-out section with `"adapter": "outputs/<round>"`, and no draft contains `<think>` or `</think>`.
- Record the held-out eval loss per epoch and the Vast spend.

## 5. Open the page

Stop the page on port 8000 by the process id in `/tmp/copium-review-8000.pid`, then start it again from the new drafts:

```sh
nohup uv run copium review <dataset> --adapter outputs/<round> > /tmp/copium-review-8000.log 2>&1 &
echo $! > /tmp/copium-review-8000.pid
```

Run the verify Skill's review feature on a copy, never on port 8000. Then tell jarvis the round's result, the page's address, and the spend, and add `Round <n+1> on <dataset>` to the queue at Intake.
