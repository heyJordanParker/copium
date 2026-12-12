# Round 1 report

Every Goal line is built and runs on the Mac. Nothing was launched in the cloud.

## Deviation from the Goal

Training now loads `Qwen/Qwen3.5-9B` through `AutoModelForCausalLM`, the text model alone, in `scripts/run_sft.py`.

The Mac run found the reason. `SFTTrainer` given the model name loads `Qwen3_5ForConditionalGeneration`, whose modules are named `model.language_model.layers.*`. `copium drafts` (`AutoPeftModelForCausalLM`) and `run_dpo.py` (`AutoModelForCausalLM`) load `Qwen3_5ForCausalLM`, whose modules are `model.layers.*`. The adapter therefore failed to load with `NoMatchingPeftModuleError`. Without this fix, the drafting step would have failed on the GPU after the hour of training.

The vision tower is now never loaded. `lora_target_modules` is the regex `.*\.layers\.\d+\..*_proj\w*`, which covers every linear layer of the text model: attention, linear attention, and MLP.

## Problems found, not fixed

- TRL warns that the tokenized prompt is not a prefix of prompt plus completion, because Qwen3.5's chat template renders the prompt differently on its own. One `\n` at the end of the prompt is left out of training. Proposal: check the template's generation prompt for the thinking block against the training render before the long run.
- With `max_length 512`, the tiny run dropped 1,589 train sections. The real recipe uses 4,096, where the task counts 3 dropped.
- Every `uv` command prints a warning that `extra-build-dependencies` is experimental. That option lets `causal-conv1d` build against the installed torch on Linux. Without it, `uv sync --group gpu` fails to build it.

## Changes

```text
pyproject.toml             + starlette, uvicorn (review page); + group gpu: flash-linear-attention, causal-conv1d (Linux only)
copium/drafts.py           + render(): enable_thinking=False; ~ adapter_writer(adapter, max_new_tokens, batch_size): left-padded batch generate; drafts(..., splits)
copium/review.py           + review_sample, mark, marks, app, serve
copium/cli.py              + drafts --split, --batch-size; + review <name> [--port] [--adapter]
recipes/qwen3.5-9b/sft/config_qlora.yaml -> config_lora.yaml   bf16 LoRA, lr 1e-4, eval/save every 50, outputs/qwen3.5-9b-sft-lora
recipes/qwen3.5-9b/dpo/config_qlora.yaml -> config_lora.yaml   no 4-bit keys, *-lora paths
scripts/run_sft.py         ~ text-only model, drops over-length examples, prints the trainable modules
scripts/run_dpo.py         ~ 4-bit path removed
scripts/cloud_sft.sh       + vastai: search, rent (3 tries), wait for ssh, rsync up, nohup remote_sft.sh, stream run.log, rsync back; trap destroys
scripts/remote_sft.sh      + on the instance: nvidia-smi, uv, uv sync --group gpu, run_sft.py, copium drafts --split held_out
README.md, ARCHITECTURE.md ~ cloud round, review, marks.jsonl, recipe names, DPO deviation reason
tests/                     + test_review.py; test_drafts, test_recipes extended
```

## Evidence

- `uv run pytest`: 51 passed.
- Thinking block: before the change, Qwen3.5's generation prompt ends `assistant\n<think>\n`. `test_drafts_prompt_skips_qwens_thinking_block_as_training_does` asserts that `drafts.render` now ends each padded prompt with `<|im_start|>assistant\n<think>\n\n</think>\n\n`. The tiny-model drafts command rerun on a fresh copy wrote 3 drafts, and 0 of them contain `think`.
- Tiny model: a random-weight `Qwen3_5ForConditionalGeneration` built from the 9B config with every size shrunk, saved with the real tokenizer at `/tmp/copium-tiny/model`.
- `run_sft.py --config recipes/qwen3.5-9b/sft/config_lora.yaml --model_name_or_path /tmp/copium-tiny/model ... --max_length 512`: printed `dropped 1589 train and 154 held_out examples longer than max_length`. The trainable list holds only `model.layers.N.{self_attn,linear_attn,mlp}.*_proj*` LoRA weights, with no `visual` module. The run trained 2 steps and saved the adapter to `/tmp/copium-tiny-sft`.
- `copium --data /tmp/copium-data drafts sales-v1 --split held_out --adapter /tmp/copium-tiny-sft --limit 3 --batch-size 2 --max-new-tokens 16`: printed `drafted 3 held_out`. `dpo/` holds only `held_out.jsonl`, with 3 lines.
- `copium --data /tmp/copium-data review sales-v1 --adapter /tmp/copium-tiny-sft --port 8765` with headless agent-browser: one card was marked Good ("Keeps the plan's tone") and one Bad ("Stops mid-sentence"), then the page was reloaded. The header read `2 of 3 marked`, because the copy held 3 drafts. Both cards showed their marks and reasons. The screenshot is `/tmp/copium-review.png`, kept outside the repository because it shows swipe text.
- `marks.jsonl` holds 2 lines with the keys `versionId, blockId, adapter, prompt, completion, label, reason, markedAt`, with `label` true and false.
- `bash -n scripts/cloud_sft.sh` passes.
- `uv sync --group gpu` was not run, because the gpu packages are Linux only. Its first real run is the GPU smoke run's setup step.

## Cloud round on the vastai CLI

SkyPilot is gone: `sky/sft.yaml`, `scripts/check_cuda.sh`, `tests/test_check_cuda.py`, and every SkyPilot line in README.md and `.claude/skills/verify/`. The offer query's `cuda_max_good>=13.2` replaces the driver check.

Deviation: the image is `nvidia/cuda:13.2.1-cudnn-devel-ubuntu24.04`, not the newest 13.x tag (`13.5.1`). An `nvidia/cuda` image refuses to start on a driver older than its CUDA version, and the query admits drivers from 13.2. 7 of the 19 offers report exactly 13.2, so a 13.5 image would fail to start on them.

The `nvidia/cuda` image ships without rsync and curl, so `cloud_sft.sh` installs both over ssh before the first rsync.

- `bash -n` passes for `scripts/cloud_sft.sh` and `scripts/remote_sft.sh`.
- The script's search, `vastai search offers 'gpu_name=RTX_PRO_6000_WS num_gpus=1 cuda_max_good>=13.2 reliability>0.98 inet_down>500 disk_space>=100 rentable=true' -o 'dph+' --raw`, returned 19 offers. All of them are `RTX PRO 6000 WS`, with `cuda_max_good` from 13.2 to 13.5, at $1.314 to $2.401 per hour, cheapest first.
- `curl -s https://hub.docker.com/v2/repositories/nvidia/cuda/tags/13.2.1-cudnn-devel-ubuntu24.04` answers `13.2.1-cudnn-devel-ubuntu24.04`.
- No instance was rented, reached over ssh, or destroyed. The ssh, rsync, log streaming, and teardown paths run for the first time in the orchestrator's smoke round.
- Upload list: `cloud_sft.sh` now uploads `git ls-files -z --cached --others --exclude-standard`. Run alone, that command lists `scripts/remote_sft.sh`, `copium/review.py` and `recipes/qwen3.5-9b/sft/config_lora.yaml`, and 0 paths under `data/` or `outputs/`. `bash -n scripts/cloud_sft.sh` passes.
- Teardown: the trap runs `vastai destroy instance <id> -y`, then reads `vastai show instances --raw`. If the instance is still listed, it prints `INSTANCE <id> STILL BILLING: run vastai destroy instance <id> -y` and exits nonzero. `tests/test_cloud_sft.py` runs the script with fake `vastai`, `ssh` and `rsync` first on PATH and a remote exit code of 1. On the old script it failed: the fake recorded `destroy instance 42` with no `-y`. On the new script it passes.
- Build: `scripts/remote_sft.sh` exports `UV_PYTHON_PREFERENCE=only-managed`. The `gpu` group dropped causal-conv1d, and pyproject.toml dropped `extra-build-dependencies`. `uv lock` removed causal-conv1d 1.7.0 and ninja 1.13.2. The tomllib command prints `["flash-linear-attention; sys_platform == 'linux'"]`. transformers 5.27's `modeling_qwen3_5.py` wraps `causal_conv1d_fn` in `use_kernel_func_from_hub_with_fallback("causal_conv1d_fn", "causal_conv1d")`.
- `uv run pytest`: 52 passed, in 5 of 6 runs. The first run after `uv lock` reported 1 failed, without naming the test. The next 5 runs passed 52 of 52, with no failure to name.
- Download probe: after ssh answers, `cloud_sft.sh` writes 64 MB of random bytes on the instance and downloads them through the same ssh options to a Mac temp file. It prints `offer <offer> downloads at <rate> MB/s`. Below 5 MB/s it adds `, below 5 MB/s`, destroys the instance with `-y`, confirms the instance is gone, and rents the next offer. Taken and slow offers share the limit of 3. The search adds `inet_up>=200`. Both downloads run without `-z`, and `held_out.jsonl` downloads before the adapter. `tests/test_cloud_sft.py::test_cloud_sft_replaces_an_instance_that_downloads_slowly` makes host 42's probe slow and host 43's fast. It asserts that instance 42 was destroyed with `-y`, that `remote_sft.sh` ran on host 43 and never on host 42, and that both rates printed. It passes. `uv run pytest`: 53 passed.
- Checkpoints: the adapter rsync runs `--exclude='checkpoint-*'`. The fake-host test asserts that the recorded adapter rsync starts with `rsync -a --exclude=checkpoint-*`.
- Silent hosts: an instance that does not answer ssh within 10 minutes is rejected like a slow one. The script destroys it with `-y`, confirms it is gone, and rents the next offer, within the limit of 3. Every rejected offer id is appended to `/tmp/copium-rejected-offers`, and the search skips every id in that file. `test_cloud_sft_replaces_an_instance_that_never_answers_ssh_and_remembers_its_offer` asserts that instance 42 was destroyed with `-y`, that training ran on host 43 and never on host 42, and that the rejected file holds `7`. `test_cloud_sft_never_rents_a_rejected_offer` asserts that offer 7, listed in the file, is never created, and that offer 8 is. The tests run the script from a copy in a temporary git repository, so a passing run writes nothing to this repository's `data/` or `outputs/`. They point `COPIUM_REJECTED_OFFERS` and `COPIUM_SSH_WAIT_SECONDS` at test values. `uv run pytest`: 55 passed.
- Datacenter hosts (item 11): the offer search adds `datacenter=true`. Run alone, it returned 3 offers, all `RTX PRO 6000 WS` with `hosting_type` 1 (datacenter), `cuda_max_good` 13.2 to 13.4, and listed upload 5,838 to 6,628 Mbps, from $1.849/h. The fake-host tests passed, 4 of 4.
- Edits during a round (item 12): `scripts/cloud_sft.sh` wraps its whole body in `main() { ... }` and ends with `main "$@"; exit`. `test_cloud_sft_runs_its_original_steps_when_the_file_changes_mid_round` overwrites the script file 1.5 s into a fake round. The round still exits 0 on its original steps, and `rewritten` never prints.
- Log streaming (item 13): the old loop ran `cd /root/copium && tail -f run.log &` on the instance, and then killed `$!`. `$!` is the background subshell, not `tail`, so `tail -f` outlived the kill and the ssh session never closed. Every ssh command also prints the host's login banner on stdout, so the script cannot trust a command's first bytes. The new loop polls every 5 s. It checks for `exit_code`, then reads `run.log` from its byte offset through `quiet`, which prints a marker first and drops everything up to that marker. It prints the new bytes, and it stops after the read that follows `exit_code` appearing. `cat exit_code` also runs through `quiet`. The fake ssh now runs each command against a temporary remote folder and prints a banner first. Its remote step writes `step one`, `step two` and `step three` 3 s apart. `test_cloud_sft_streams_each_line_of_the_remote_log_once_in_order` asserts that stdout holds those 3 lines, in order, once each.
- On the old script, both new tests failed: each round never finished within the test's 60 s timeout. On the new script, `uv run pytest` passed 57 of 57.
