# Cloud round

Jordan runs one command. A Vast.ai RTX PRO 6000 trains the writer's LoRA on a dataset, drafts the held-out sections, and the adapter and drafts land on the Mac before the instance is destroyed.

## Sub-features

- `round-smoke` trains 5 steps and drafts 3 held-out sections, for under $1.
- `round-full` trains the whole recipe and drafts every held-out section.
- `round-teardown` destroys the instance on success and on failure.

## How to get to it (user POV)

- Run `scripts/cloud_sft.sh <dataset> --run <name> [--train "<run_sft.py overrides>"] [--draft "<copium drafts args>"] [--max-hours <h>]` in the repository.

## Driving it with cloud_sft.sh

Preconditions:

- `.claude/skills/verify/doctor.sh` prints the credit and `vast instances: 0`.
- `data/datasets/sales-v1/dpo/held_out.jsonl` is moved aside or absent, so the drafted lines are this run's.

- **Smoke.** Run `scripts/cloud_sft.sh sales-v1 --run smoke-<date> --train "--max_steps 5 --eval_strategy no --save_strategy no" --draft "--limit 3" > "$run/cloud.log" 2>&1` in the background. The log shows `uv sync --group gpu` finishing, `dropped N train and M held_out examples longer than max_length`, the trainable list with no `visual` module, 5 training steps, `drafted 3 held_out`, then `vastai destroy instance` and `vastai show instances` at the end. The script exits 0.
- **Full.** Run `scripts/cloud_sft.sh sales-v1 --run <round> > "$run/cloud.log" 2>&1` in the background. The log shows `drafted 206 held_out`, less any sections the drafts skipped, and the script exits 0.
- **Adapter on the Mac.** Run `ls outputs/<name>`. It lists `adapter_config.json` and `adapter_model.safetensors`.
- **Drafts on the Mac.** Run `wc -l data/datasets/sales-v1/dpo/held_out.jsonl`. It shows 3 for a smoke and the held-out count for a full round. No draft contains `think`.
- **Teardown.** Run `.claude/skills/verify/doctor.sh`. It prints `vast instances: 0` and the credit after the round. Record the spend as the credit before minus after.

## Gotchas

- The offer search asks `cuda_max_good>=13.2`, because the locked torch needs a host driver for CUDA 13.2. The image is `nvidia/cuda:13.2.1-cudnn-devel-ubuntu24.04` for the same reason.
- The script rents an offer only when the Vast credit minus the offer's `dph_total` times `--max-hours` (default 2) leaves $3.00, and prints `offer <offer> at $<dph>/h for <h> h leaves $<left>, under the $3.00 floor` for each offer it skips. During the round it reads the credit once a minute. At $3.00 or less it prints `credit $<credit> reached the $3.00 floor: stopping the round`. Past `--max-hours` it prints `round passed <h> h: stopping`. Either stop copies back whatever drafts exist and destroys the instance, and the adapter is not downloaded.
- After ssh answers, the script reads the rented instance's GPU from `vastai show instance <id> --raw` and prints `offer <offer> rented RTX PRO 6000 WS with <gpu_ram> MB`. An instance that is not one RTX PRO 6000 WS with at least 90000 MB prints `..., not an RTX PRO 6000 WS` and is rejected before the speed probe.
- The search asks `inet_up>=200`, and after the GPU check the script downloads a 64 MB probe and prints `offer <offer> downloads at <rate> MB/s`. Below 5 MB/s it destroys that instance and rents the next offer. An instance that does not answer ssh within 10 minutes is rejected the same way. Taken, silent and slow offers share the limit of 3. Every rejected offer id is appended to `/tmp/copium-rejected-offers`, and the search skips every id listed there. Delete that file to give those hosts another chance. Vast's upload figure did not predict a host's real upload to the Mac.
- `scripts/remote_sft.sh` sets `UV_PYTHON_PREFERENCE=only-managed`, because Ubuntu's system Python ships no headers and Triton compiles against them. The `gpu` group holds only flash-linear-attention. The short causal convolution runs on transformers' torch fallback.
- Qwen3.5-9B downloads about 19 GB from Hugging Face on every new instance.
- The script copies only the tracked and untracked, not ignored files (`git ls-files --cached --others --exclude-standard`) and `data/datasets/<dataset>`. `run.log` on the instance holds every step of `scripts/remote_sft.sh`, and the script streams it, reconnecting if ssh drops.
- If the Mac loses the script mid-run, nothing destroys the instance and it keeps billing. Check `vastai show instances` and run `vastai destroy instance <id>`.
- The adapter download skips `checkpoint-*`, so only the final adapter comes back.
- `run.log` reaches the Mac by polling every 5 s from a byte offset, so the Mac's log trails the instance by up to 5 s. Each ssh command prints the host's banner, so `quiet` in `cloud_sft.sh` drops everything before its `@@copium@@` marker.
- The script reads itself whole before it runs (`main "$@"; exit`), so editing it during a round changes only the next round.
- The smoke and full round logs contain no line saying `causal_conv1d_fn` or `causal_conv1d_update` is "falling back to its reference PyTorch implementation". Such a line means the `kernels-community/mamba-ssm` Hub kernel did not load, and the round ran the slow convolution path.
