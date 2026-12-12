# Round 1: train the writer on a rented GPU, and let Jordan mark its drafts

The writer trains as a bf16 LoRA of `Qwen/Qwen3.5-9B` on one Vast.ai RTX PRO 6000, rented and destroyed through Vast's own `vastai` CLI. The same instance drafts every held-out section. A local page shows 20 of those drafts beside the real section, and each mark Jordan makes lands in `marks.jsonl` as data for round 2.

## Files once round 1 lands

```diff lang="text" title="copium/"
  pyproject.toml                       + dependency group `gpu`: flash-linear-attention, causal-conv1d (Linux only)
  copium/
    cli.py                             + `copium drafts --split held_out`, + `copium review <name> [--port]`
    drafts.py                          ~ adapter_writer writes a batch of prompts at once, left-padded
  + review.py                          + review_sample(), mark(), marks(), serve(): the page and marks.jsonl
  recipes/qwen3.5-9b/
-   sft/config_qlora.yaml
+   sft/config_lora.yaml               bf16 LoRA, output outputs/qwen3.5-9b-sft-lora
-   dpo/config_qlora.yaml
+   dpo/config_lora.yaml               bf16, sft_adapter outputs/qwen3.5-9b-sft-lora
  scripts/
    run_sft.py                         ~ drops every example longer than max_length before training
    run_dpo.py                         ~ no 4-bit path
+ scripts/cloud_sft.sh                 Mac side: rent an offer, rsync the repository and dataset up, run remote_sft.sh, rsync the adapter and drafts back, destroy on every exit
+ scripts/remote_sft.sh                GPU side: install uv, uv sync --group gpu, run_sft.py, copium drafts --split held_out
  README.md, ARCHITECTURE.md           ~ the cloud round, the review page, the recipes renamed
```

## Data on disk

```text
data/datasets/<name>/
├── sft/{train,held_out}.jsonl          copium build (unchanged)
├── dpo/held_out.jsonl                  copium drafts --split held_out: prompt, chosen = real section, rejected = model's draft
└── marks.jsonl                         copium review, append-only, the last line per (versionId, blockId) wins
outputs/qwen3.5-9b-sft-lora/            the adapter, copied back from the GPU before the instance is destroyed
```

A mark line is TRL's unpaired preference format (the KTO dataset shape), plus what round 2 needs to trace it:

```json
{"versionId": 10, "blockId": 3, "adapter": "outputs/qwen3.5-9b-sft-lora", "prompt": [system, user], "completion": [{"role": "assistant", "content": "<the model's draft>"}], "label": true, "reason": "<Jordan's words>", "markedAt": "2026-12-11T20:15:00Z"}
```

## One cloud round

```text
Mac: scripts/cloud_sft.sh <dataset> [--train "<run_sft.py overrides>"] [--draft "<copium drafts args>"]
  │  trap: vastai destroy instance <id> on every exit
  ├─ vastai search offers 'gpu_name=RTX_PRO_6000_WS num_gpus=1 cuda_max_good>=13.2 ...' -o dph+   ──► cheapest matching offer
  ├─ vastai create instance <offer> --image <CUDA 13 devel image> --disk 100 --ssh --direct --label copium --cancel-unavail
  ├─ wait for running, then vastai ssh-url <id>
  ├─ rsync the tracked files and data/datasets/<dataset>  ──► /root/copium
  ├─ ssh: nohup scripts/remote_sft.sh > run.log; stream run.log until the remote exit code lands, reconnecting if ssh drops
  │     remote_sft.sh: install uv, uv sync --group gpu, run_sft.py ..., copium drafts <dataset> --split held_out ...
  ├─ rsync /root/copium/outputs/qwen3.5-9b-sft-lora ──► outputs/qwen3.5-9b-sft-lora
  ├─ rsync /root/copium/data/datasets/<dataset>/dpo/held_out.jsonl ──► data/datasets/<dataset>/dpo/held_out.jsonl
  └─ vastai destroy instance <id>, then vastai show instances confirms it is gone
```

## Dependency directions

```text
copium/cli.py ──► copium/{build, drafts, review}.py ──► copium/{plan, split}.py
copium/review.py ──► copium/drafts.py (read_jsonl) only
scripts/run_*.py ──► scripts/data_arguments.py ──► datasets, trl, peft, transformers
scripts/cloud_sft.sh ──► vastai, ssh, rsync ──► scripts/remote_sft.sh ──► scripts/run_sft.py, the copium console script
```
