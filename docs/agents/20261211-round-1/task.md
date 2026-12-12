Story:
Jordan steers copium's writer model from its outputs. Tonight he opens one page of 20 held-out sales-page sections. Each shows the plan the writer got, the real section, and what the trained writer wrote. He marks each draft good or bad with a reason, and every mark lands in copium as data for the next training round.

Business:
The first training run happens today on a rented Vast.ai GPU, with a fixed $25 credit. Every failure must show up on the Mac or in a 15-minute smoke run on the GPU, never in the hour-long run. The orchestrator runs every cloud command. You build and prove everything that runs on the Mac, and you never launch, reach, or destroy a cloud instance.

Read docs/agents/20261211-round-1/architecture.md first. It is the shape of the change.

Decision: recipes/qwen3.5-9b/sft/config_qlora.yaml becomes recipes/qwen3.5-9b/sft/config_lora.yaml, and recipes/qwen3.5-9b/dpo/config_qlora.yaml becomes recipes/qwen3.5-9b/dpo/config_lora.yaml
Precedent: alignment-handbook's per-model recipes, which keep one LoRA config per stage beside the full config.
First principles: the GPU is an RTX PRO 6000 with 96 GB, which holds the 9B model in bf16 with room for activations. bf16 LoRA trains better than QLoRA, and bitsandbytes is not even in uv.lock, so the QLoRA recipes cannot run today. Both stages move to bf16 together, so DPO trains the adapter on the same base SFT trained it on.

Decision: scripts/run_sft.py drops every example whose prompt and completion together exceed max_length, before training, and prints how many it dropped.
Precedent: TRL's own length filtering of over-length rows before training.
First principles: a section cut at max_length teaches the writer to stop mid-sentence. 3 of 2,386 sales-v1 train sections exceed 4,096 tokens.

Decision: copium drafts writes in batches, and takes `--split held_out` to draft one split only.
Precedent: Hugging Face batched generate with left padding.
First principles: round 1 drafts all 206 held-out sections on the rented GPU before it is destroyed. One at a time costs GPU minutes. The held-out drafts are the DPO held-out pairs, so the review reads the file DPO already uses.

Decision: copium review <name> serves one page at http://localhost:8000 (`--port` changes it), and each mark appends one line to data/datasets/<name>/marks.jsonl.
Precedent: Argilla's annotation page for the UI: one card per record, a label question and a text question, saved on submit. TRL's unpaired preference format (KTO) for the data: prompt, completion, label.
First principles: Jordan marks on the Mac with no setup. The marks file is the API, and the page is one client of it, so round 2 reads marks.jsonl directly.

Decision: sky/sft.yaml and scripts/cloud_sft.sh run one cloud round through SkyPilot.
Precedent: SkyPilot task YAML (setup, run, workdir, file_mounts) on its Vast.ai infra.
First principles: SkyPilot already provisions Vast.ai, syncs the repository, and tears down. `uvx --from 'skypilot[vast]' sky check vast` reports Vast enabled on this Mac, and `sky gpus list RTXPRO6000 --infra vast` lists RTXPRO6000WS. The instance bills until destroyed, so cloud_sft.sh destroys it on every exit, success or failure, and the cluster also autodowns after 30 idle minutes in case the Mac dies.

Goal:
```text
pyproject.toml              + dependency group `gpu`: flash-linear-attention and causal-conv1d, Linux only, so Qwen3.5's linear-attention layers run their fast kernels
copium/drafts.py            ~ adapter_writer(adapter, max_new_tokens, batch_size) returns write(list of prompts) -> list of drafts, left-padded, sampled at temperature 0.7, top_p 0.9
                            ~ drafts(data_dir, name, write, limit=None, splits=SPLITS); each batch appends as it finishes, so a stopped run resumes
copium/review.py            + review_sample(dpo_held_out, size=20): the 20 pairs with the lowest sha256 of "copium-review-v1:<versionId>:<blockId>"
                            + mark(dataset, pair, label, reason, adapter) appends one marks.jsonl line in the shape architecture.md shows
                            + marks(dataset): the last line per (versionId, blockId)
                            + serve(dataset, adapter, port): GET / is the page, POST /marks saves a mark and answers the saved line
copium/cli.py               + drafts --split {train,held_out}, + drafts --batch-size (default 16), + review <name> [--port 8000] [--adapter outputs/qwen3.5-9b-sft-lora]
recipes/qwen3.5-9b/sft/config_lora.yaml   bf16, lora_r 64, lora_alpha 128, dropout 0.05, LoRA only on the language model's linear layers (no vision tower), learning_rate 1.0e-4, 2 epochs, per_device_train_batch_size 4, gradient_accumulation_steps 4, gradient checkpointing, max_length 4096, eval and save every 50 steps, output_dir outputs/qwen3.5-9b-sft-lora
recipes/qwen3.5-9b/dpo/config_lora.yaml   the DPO recipe without 4-bit keys, sft_adapter outputs/qwen3.5-9b-sft-lora, output_dir outputs/qwen3.5-9b-dpo-lora
scripts/run_sft.py          ~ drops over-length examples and prints "dropped N train and M held_out examples longer than max_length"
scripts/run_dpo.py          ~ the 4-bit path removed
sky/sft.yaml                SkyPilot task: resources RTXPRO6000WS:1 on vast; workdir the repository; data/datasets/$DATASET mounted from the Mac (git ignores data/, so the workdir sync skips it); setup `uv sync --group gpu`; run trains with $TRAIN_ARGS then drafts the held_out split with $DRAFT_ARGS
scripts/cloud_sft.sh        cloud_sft.sh <dataset> [--train "<run_sft overrides>"] [--draft "<drafts args>"]: sky launch -c copium with --down and 30 idle minutes, rsync the adapter folder and dpo/held_out.jsonl back, sky down -y copium; a trap runs sky down on every exit. SkyPilot runs pinned through `uvx --from 'skypilot[vast]==<the version uvx resolves today>'`.
README.md, ARCHITECTURE.md  the cloud round, copium review, marks.jsonl, the recipe names; ARCHITECTURE's DPO deviation now says DPO keeps the adapter so the result stays one small adapter, with no 4-bit reason
tests/                      tests for each Capability below
```

The review page, top to bottom:
1. The dataset name, the adapter, and "7 of 20 marked".
2. One card per pair. The plan, readable: format, audience, awareness, offer, angle, then the section's type, goal, points as a list, tone, and words. The real section. The model's draft. Both texts keep their line breaks.
3. On each card: Good and Bad buttons, a reason box, and Save. A saved card shows its mark and reason, and changing either and saving again appends a new line.
4. Reloading the page shows every saved mark.

Verification:
- `uv run pytest` passes.
- `uv run python scripts/run_sft.py --config recipes/qwen3.5-9b/sft/config_lora.yaml --model_name_or_path <tiny model> --dataset_dir data/datasets/sales-v1/sft --max_steps 2 --eval_strategy no --save_strategy no --output_dir /tmp/copium-tiny-sft --max_length 512` trains on this Mac. The tiny model is a random-weight Qwen3_5ForConditionalGeneration you save from the Qwen/Qwen3.5-9B config with every size shrunk, with the real tokenizer, so the Mac exercises the same loading path, chat template, and LoRA targets as the 9B. The output prints the dropped count and a trainable-parameter list with no vision-tower module.
- `uv run copium --data <a copy of data> drafts sales-v1 --split held_out --adapter /tmp/copium-tiny-sft --limit 3 --batch-size 2 --max-new-tokens 16` writes 3 lines to dpo/held_out.jsonl in the copy, and no train file.
- `uv run copium --data <that copy> review sales-v1 --adapter /tmp/copium-tiny-sft` serves the page. Open it with headless agent-browser, mark one card Good and one Bad with reasons, reload, and screenshot it. marks.jsonl holds the two lines in the shape architecture.md shows.
- `bash -n scripts/cloud_sft.sh` passes, and `uvx --from 'skypilot[vast]==<pinned>' sky launch --dryrun -c copium sky/sft.yaml --env DATASET=sales-v1` prints the plan without launching.
- Never write swipe text into a test or fixture. Fixtures are invented text.

Architecture:
* docs/agents/20261211-round-1/architecture.md, the shape of the change
* CLAUDE.md, ARCHITECTURE.md, README.md, the project's Facts and its current docs
* copium/drafts.py, copium/cli.py, copium/build.py, the drafting path you change and the prompt it reads
* scripts/run_sft.py, scripts/run_dpo.py, scripts/data_arguments.py, the training entry points
* recipes/qwen3.5-9b/sft/config_qlora.yaml, recipes/qwen3.5-9b/dpo/config_qlora.yaml, the recipes you replace
* tests/test_drafts.py, tests/test_recipes.py, tests/fake_planner.py, the tests and fixtures you extend

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
1. Drafts render the prompt with `enable_thinking=False`. Qwen3.5's generation prompt today ends `<|im_start|>assistant\n<think>\n`, while training renders `<|im_start|>assistant\n<think>\n\n</think>\n\n<copy><|im_end|>`. With `enable_thinking=False` the generation prompt ends `<think>\n\n</think>\n\n`, which tokenizes exactly as the training sequence does up to the copy, so the writer starts on the copy and no `</think>` lands in a draft. Verification: a test that the prompt adapter_writer renders for a Qwen3.5 tokenizer ends with `</think>\n\n`, and the tiny-model drafts command from your report writes drafts that contain no `think` tag.
2. sky/sft.yaml's setup stops in its first seconds with "host driver supports CUDA X, torch needs 13.2" when `nvidia-smi` reports a CUDA version below 13.2, the CUDA runtime `uv.lock` pins for torch. Verification: the check, run against a sample `nvidia-smi` header for 12.8 and for 13.2, fails and passes.
3. Reply `DONE <report.md path>` with both items added to report.md's Evidence.
4. The smoke launch failed before renting anything: `run_instances error: VastAI has no attribute client` in British Columbia and Switzerland. Root cause: `skypilot[vast]==0.14.3` asks only `vastai-sdk>=0.1.12`, and uvx resolved vastai-sdk 0.2.5, which has no `client`. With `--with vastai-sdk==1.14.0`, `VastAI().client.api_key` is set and `search_offers` returns 19 RTX PRO 6000 offers. Pin vastai-sdk 1.14.0 beside SkyPilot everywhere SkyPilot runs: scripts/cloud_sft.sh, README.md, and every `uvx --from 'skypilot[vast]==0.14.3'` line under .claude/skills/verify/. SkyPilot's local API server keeps the environment it started with, so cloud_sft.sh runs `sky api stop` before `sky launch`, and the launch starts a fresh server from the pinned environment. Verification: `uvx --from 'skypilot[vast]==0.14.3' --with vastai-sdk==1.14.0 python -c "import importlib.metadata as m; print(m.version('vastai-sdk'))"` prints 1.14.0, and the sky dry-run still prints "Dryrun finished." Reply `DONE <report.md path>`.

5. GOAL CHANGED for the cloud round. The second smoke launch showed SkyPilot rents the wrong GPU. SkyPilot printed `RTXPRO6000WS` in British Columbia, and Vast rented an RTX 5090 in California. SkyPilot's offer query `chunked=true georegion=true geolocation="CA" disk_space>=100 num_gpus=1 gpu_name="RTX PRO 6000 WS" cpu_ram>="64.0"` returns 39 offers of every GPU through vastai-sdk 1.14.0, while `num_gpus=1 gpu_name=RTX_PRO_6000_WS` returns only the 19 RTX PRO 6000 offers. Setup then failed with no setup log streamed, and SkyPilot destroyed the instance ($0.02 spent).

Decision: scripts/cloud_sft.sh drives Vast's own `vastai` CLI. sky/sft.yaml, scripts/check_cuda.sh, tests/test_check_cuda.py, and every SkyPilot line go.
Precedent: Vast.ai's documented CLI workflow: `vastai search offers`, `vastai create instance --ssh`, ssh and rsync to the instance, `vastai destroy instance`.
First principles: the `vastai` CLI is installed, holds the account key, and returns exactly the GPU its query names. Jordan's SSH key is registered on the account, and `ssh -o BatchMode=yes -T git@github.com` authenticates through the 1Password agent with no prompt, so ssh and rsync run unattended. The offer query's `cuda_max_good>=13.2` replaces the driver check on the instance.

Build the shape architecture.md's "One cloud round" now shows:
- scripts/cloud_sft.sh keeps its arguments. It searches `gpu_name=RTX_PRO_6000_WS num_gpus=1 cuda_max_good>=13.2 reliability>0.98 inet_down>500 disk_space>=100 rentable=true` ordered by `dph+`, and rents the first offer with `vastai create instance <offer> --image <image> --disk 100 --ssh --direct --label copium --cancel-unavail --raw`. If the create fails because the offer was taken, it tries the next offer, at most 3. The image is the newest `nvidia/cuda` 13.x `cudnn-devel-ubuntu24.04` tag that exists on Docker Hub, so nvcc can build causal-conv1d. The trap destroys the instance on every exit and prints `vastai show instances` after. It waits at most 10 minutes for `actual_status` running and an answering ssh, reads the address from `vastai ssh-url <id>`, and rsyncs `git ls-files` plus `data/datasets/<dataset>` to `/root/copium`. It starts `scripts/remote_sft.sh` under nohup with output to `/root/copium/run.log`, streams that log to the Mac's stdout, reconnects if ssh drops, and exits with the remote script's exit code. Then it rsyncs the adapter folder and `dpo/held_out.jsonl` back. ssh runs with `StrictHostKeyChecking=accept-new`, `UserKnownHostsFile` under `/tmp`, and `ServerAliveInterval=30`.
- scripts/remote_sft.sh runs on the instance with `set -euxo pipefail`, so every step and its failure land in run.log. It prints `nvidia-smi`, installs uv, runs `uv sync --group gpu`, then the same run_sft.py and copium drafts commands sky/sft.yaml ran, with the train and draft arguments passed through.
- README.md and every file under .claude/skills/verify/ describe this round and name no SkyPilot command. doctor.sh stays.

Verification:
- `uv run pytest` passes.
- `bash -n` passes for both scripts.
- The offer search command the script runs, run alone, prints only RTX PRO 6000 WS offers with `cuda_max_good` 13.2 or above.
- The image tag the script names exists: `curl -s https://hub.docker.com/v2/repositories/nvidia/cuda/tags/<tag>` answers its name.
- Never rent, ssh to, or destroy an instance. The orchestrator runs the smoke round.

Reply `DONE <report.md path>`.

6. scripts/cloud_sft.sh uploads `git ls-files`, which lists tracked files only. copium/review.py, scripts/remote_sft.sh, and the other files of this change are untracked, so the instance would run without them. Upload the tracked and the untracked, not ignored files: `git ls-files -z --cached --others --exclude-standard`. Verification: that command lists scripts/remote_sft.sh, copium/review.py, and recipes/qwen3.5-9b/sft/config_lora.yaml, and lists nothing under data/ or outputs/. Reply `DONE <report.md path>`.

7. The third smoke round rented the right GPU (RTX PRO 6000 WS, Nevada, $1.41/h), and failed in `uv sync --group gpu`. Two bugs, fix both:
   - The trap's `vastai destroy instance <id>` asks `Are you sure ... [y/N]`, reads no answer, and aborts, so the instance kept billing until the orchestrator destroyed it by hand. The trap runs `vastai destroy instance <id> -y`, then reads `vastai show instances --raw`, and if the instance is still listed it prints `INSTANCE <id> STILL BILLING: run vastai destroy instance <id> -y` and exits nonzero. Regression test: tests/test_cloud_sft.py runs scripts/cloud_sft.sh with a fake `vastai`, `ssh`, and `rsync` first on PATH, makes the remote step fail, and asserts the fake recorded `destroy instance <id> -y`. The test fails on today's script.
   - causal-conv1d failed to build: `fatal error: Python.h: No such file or directory`. uv picked Ubuntu 24.04's system Python 3.12, which ships no headers. Decision: remote_sft.sh exports `UV_PYTHON_PREFERENCE=only-managed`, so uv installs its own Python, which carries the headers Triton also needs to compile its launchers. Decision: the `gpu` group drops causal-conv1d and keeps flash-linear-attention, and pyproject.toml drops `extra-build-dependencies`. transformers 5.27's Qwen3.5 code resolves `causal_conv1d_fn` through `use_kernel_func_from_hub_with_fallback`, which falls back to its torch path when the package is missing. That path is one depthwise convolution of width 4 per linear-attention layer, so a torch convolution costs little in training, while the CUDA build costs minutes of rented time on every boot and fails on headers. The gated delta rule, the costly part, stays on flash-linear-attention's Triton kernels.
   Verification: `uv run pytest` passes with the new test, `uv lock` succeeds, and `uv run python -c "import tomllib; print(tomllib.load(open('pyproject.toml','rb'))['dependency-groups']['gpu'])"` prints only flash-linear-attention. Reply `DONE <report.md path>`.

8. Smoke round 4 ran setup, 5 training steps, and 3 held-out drafts on the GPU. Then the adapter download stalled: the 661 MB adapter_model.safetensors reached 110 MB in 22 minutes, and a 20 MB scp took 5 minutes. The Mac measures 704 Mbps down, and Vast reported this host's upload as 113 Mbps, so the host's real upload to the Mac was the limit, and Vast's figure did not predict it. The orchestrator destroyed the instance.
   - After ssh answers and before the upload of the repository, cloud_sft.sh makes a 64 MB random file on the instance and downloads it through the same ssh options to the Mac's temp folder, timing it. Below 5 MB/s, it prints `offer <offer> downloads at <rate> MB/s, below 5 MB/s`, destroys that instance with `-y`, confirms it is gone, and rents the next offer, at most 3 offers in total. It prints the measured rate either way.
   - The offer search adds `inet_up>=200`.
   - Both downloads run without `-z`: safetensors does not compress, and compressing it costs host CPU. The drafts file downloads before the adapter.
   Verification: tests/test_cloud_sft.py gains a case where the fake host's first probe is slow and the second is fast, and asserts the first instance was destroyed with `-y` and training ran on the second. `uv run pytest` passes. Reply `DONE <report.md path>`.

9. The full recipe saves a checkpoint every 50 steps into `outputs/qwen3.5-9b-sft-lora/checkpoint-N/`, each holding optimizer state several times the adapter's size. The adapter download excludes `checkpoint-*`, so only the final adapter files come back. Verification: the fake-host test asserts the adapter rsync carries `--exclude=checkpoint-*`. Reply `DONE <report.md path>`.

10. Round 1's first launch rented offer 48361193 (instance 65303617), whose ssh port timed out for 10 minutes (`ssh: connect to host 73.64.234.177 port 30642: Operation timed out`). The script destroyed it correctly, then exited instead of trying another offer. An instance that does not answer ssh within 10 minutes is rejected like a slow one: destroy with `-y`, confirm gone, rent the next offer, within the same limit of 3. The script also skips every offer id listed in `/tmp/copium-rejected-offers`, and appends each offer it rejects there, so a relaunch never rents a known-bad host again. Verification: a fake-host test where the first instance never answers ssh and the second does, asserting the first was destroyed with `-y`, training ran on the second, and the first offer id landed in the rejected file; a second test asserting an offer id already in the file is never rented. `uv run pytest` passes. Do items 9 and 10 together. Reply `DONE <report.md path>`.

11. Round 1's relaunch rejected 3 offers in a row: one never reached running in 10 minutes, one never answered ssh, and one downloaded at 0.8 MB/s. Smoke round 4's host downloaded at 0.1 MB/s. Every one sat on a residential address, and their listed `inet_up` did not predict the real rate. Decision: the offer search adds `datacenter=true`. Vast lists 5 datacenter RTX PRO 6000 WS offers with CUDA 13.2 or above today, from $1.725/h, with listed upload above 5,000 Mbps. The speed probe and the rejected-offers file stay. Verification: the search command, run alone, prints only datacenter offers; the fake-host tests still pass. Reply `DONE <report.md path>`.
   Status: the orchestrator stopped your turn after you set `datacenter=true`, because a round was running from that file. It ran the search and `uv run pytest` (55 passed) itself, so item 11 is done; add its Evidence to report.md.

12. Bash reads a script from disk as it runs it, so the item 11 edit, made while a round ran, shifted the bytes under the running script. scripts/cloud_sft.sh wraps its whole body in `main() { ... }` and ends with `main "$@"; exit`, so bash reads the entire file before running any of it, and an edit during a round cannot change the round. Verification: a test starts the script against the fake host with a slow fake step, rewrites the script file while it runs, and asserts the run finishes on the original steps. `uv run pytest` passes. Reply `DONE <report.md path>`.

13. Round 1 finished (no round runs now, so edit freely). Its local log, /tmp/copium-verify/round-1c/cloud.log, holds only ssh banners: none of run.log's 74,705 bytes reached the Mac, while the remote job trained and drafted. The streaming loop must deliver run.log to the Mac's stdout as it grows, and end once exit_code exists. Verification: a fake-host test whose remote step writes 3 lines to run.log over time asserts all 3 appear on the script's stdout in order, each once. `uv run pytest` passes.

Do items 12 and 13 together, then reply `DONE <report.md path>`.
