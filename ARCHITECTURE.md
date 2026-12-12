# Architecture

copium copies Hugging Face's alignment-handbook (https://github.com/huggingface/alignment-handbook): recipes as YAML per model and stage, `scripts/run_sft.py` and `scripts/run_dpo.py` on TRL and PEFT LoRA, and datasets as Hugging Face `datasets` JSONL. The handbook trains Zephyr the way Cadence-9B was trained: supervised fine-tuning, then DPO.

- Deviation: DPO keeps training the SFT adapter against a frozen copy of it (TRL's PEFT reference), so the result stays one small adapter instead of a merged 9B model.
- Deviation: the handbook starts from a published dataset. copium builds its own from constructor first, in four commands, because the writer must learn "plan in, copy out" and constructor holds only the copy.

```text
copium/
├── pyproject.toml                  <- uv, Python 3.12, one package, `copium` console script
├── copium/
│   ├── cli.py                      <- copium pull | plan | calibrate | build | drafts | review
│   ├── constructor.py              <- pull: pages dataset.records into a snapshot
│   ├── plan.py                     <- plan: reverse-plans each section, append-only, resumable
│   ├── build.py                    <- build: SFT and DPO datasets with the split
│   ├── split.py                    <- split_of(swipe_id) -> "train" | "held_out"
│   ├── calibrate.py                <- calibrate: 20 swipes Jordan ranks blind against copy_strength
│   ├── drafts.py                   <- drafts: the SFT model's own drafts, DPO's rejected side
│   └── review.py                   <- review: a page to mark 20 held-out drafts into marks.jsonl
├── prompts/
│   ├── reverse_plan.md             <- v1: swipe + section in, Plan JSON out
│   └── writer_system.md            <- the writer's system prompt, used in training and in production
├── recipes/
│   ├── smoke/sft.yaml              <- a tiny model, a few steps, runs on the Mac
│   └── qwen3.5-9b/
│       ├── sft/config_lora.yaml    <- bf16 LoRA on the text model's linear layers
│       └── dpo/config_lora.yaml
├── scripts/
│   ├── run_sft.py                  <- TRL SFTTrainer, reads a recipe
│   ├── run_dpo.py                  <- TRL DPOTrainer, reads a recipe
│   ├── cloud_sft.sh                <- one cloud round: rent a Vast.ai GPU with vastai, run remote_sft.sh, copy results back, destroy
│   └── remote_sft.sh               <- on the instance: uv sync, train, draft held_out
├── tests/
└── data/                           <- git-ignored: snapshots/, plans.jsonl, datasets/, outputs
```

## Data flow

```text
constructor dataset.records ──pull──> data/snapshots/<UTC time>/records.jsonl + manifest.json
                                         │
                       plan (planner model, prompts/reverse_plan.md)
                                         ▼
                                  data/plans.jsonl   (key: versionId, blockId, model, promptVersion)
                                         │
                                       build
                                         ▼
               data/datasets/<name>/sft/{train,held_out}.jsonl   prompt: [system, user = Plan], completion: [assistant = section text]
                                         │
                       run_sft.py ──> SFT adapter ──drafts──> DPO pairs: chosen = real section, rejected = the model's draft
                                         ▼
               data/datasets/<name>/dpo/{train,held_out}.jsonl ──run_dpo.py──> final adapter
                                         │
                                      review
                                         ▼
               data/datasets/<name>/marks.jsonl   append-only, TRL's unpaired preference format, the last line per section wins
```

## Decisions

- A snapshot is immutable. `manifest.json` holds the file's sha256, the swipe and block counts, the list versions the records name, the constructor URL, and the pull time. A dataset names the snapshot it was built from.
- The split hashes the swipe id: the first 8 bytes of SHA-256 of `copium-split-v1:<swipeId>`, as a big-endian integer, below floor(2^64 / 10) is `held_out`. A new swipe never moves an old one, and every section of a swipe stays on its side.
- A Plan is the JSON the production planner writes for one section, so training and production feed the writer the same shape: `{"piece": {"format", "audience", "awareness", "offer", "angle"}, "section": {"type", "goal", "points": [..], "tone", "words"}}`. `format`, `awareness` and section `type` copy constructor's tag values; the planner model writes the rest.
- `plans.jsonl` is append-only. `copium plan` skips every key it already holds, so a stopped run resumes and never pays twice.
- `build` copies datatrove's filter pipeline. `copium/filters.py` runs named filters in order, `flagged_swipe`, `no_fit`, `under_20_words`, `pipe_for_i`, `type_mismatch`, `star_rows`, `ui_lines`, `dup_lines`, and the first that rejects a section names its reason. `build` then drops `other_format` and `no_plan`, counts every reason in `dataset.json`, and writes `excluded.jsonl` (ids and reasons, never text) and `constructor-report.md` (quality drops per swipe). `plan.usable_blocks` uses the same filters, so `plan` never pays for a section `build` drops. It writes TRL's conversational prompt-completion format: the prompt is the writer system prompt and the Plan as JSON, the completion is the section's text exactly as constructor stores it, so the loss falls on the copy alone with any chat template.
- `build` sets the Plan's `section.words` to the section's real word count, so the writer learns the length it is asked for.
- `build` uses only the plans written by the planner model and prompt version it is given (`--planner-model`, default `$COPIUM_PLANNER_MODEL`; the version in prompts/reverse_plan.md). Older plans stay in plans.jsonl for comparison.
- A record's awareness is `tags.awareness`, constructor's swipe tag.
- Training loads `Qwen/Qwen3.5-9B` as `AutoModelForCausalLM`, the text model alone, so the vision tower is never loaded and training, drafting and DPO load the same module names.
- `run_sft.py` drops every example longer than `max_length` instead of cutting it, so the writer never learns to stop mid-sentence.
- constructor owns the `copy_strength` score, its rubric and its scorer. copium only consumes it. `build --min-score` copies FineWeb-Edu's threshold: it drops weak sales swipes from train only, so held_out and the review sample stay the same across rounds, and it runs only after `copium calibrate` shows Jordan's blind ranking agrees with the score at Spearman rho >= 0.6.
- The review sample is the 20 held-out pairs with the lowest SHA-256 of `copium-review-v1:<versionId>:<blockId>`, so every round reviews the same sections.
