# Architecture

copium copies Hugging Face's alignment-handbook (https://github.com/huggingface/alignment-handbook): recipes as YAML per model and stage, `scripts/run_sft.py` and `scripts/run_dpo.py` on TRL, PEFT and QLoRA, and datasets as Hugging Face `datasets` JSONL. The handbook trains Zephyr the way Cadence-9B was trained: supervised fine-tuning, then DPO.

- Deviation: DPO keeps training the SFT adapter against a frozen copy of it (TRL's PEFT reference), because the handbook's merge into the base does not work on a 4-bit base.
- Deviation: the handbook starts from a published dataset. copium builds its own from constructor first, in four commands, because the writer must learn "plan in, copy out" and constructor holds only the copy.

```text
copium/
├── pyproject.toml                  <- uv, Python 3.12, one package, `copium` console script
├── copium/
│   ├── cli.py                      <- copium pull | plan | build | drafts
│   ├── constructor.py              <- pull: pages dataset.records into a snapshot
│   ├── plan.py                     <- plan: reverse-plans each section, append-only, resumable
│   ├── build.py                    <- build: SFT and DPO datasets with the split
│   ├── split.py                    <- split_of(swipe_id) -> "train" | "held_out"
│   └── drafts.py                   <- drafts: the SFT model's own drafts, DPO's rejected side
├── prompts/
│   ├── reverse_plan.md             <- v1: swipe + section in, Plan JSON out
│   └── writer_system.md            <- the writer's system prompt, used in training and in production
├── recipes/
│   ├── smoke/sft.yaml              <- a tiny model, a few steps, runs on the Mac
│   └── qwen3.5-9b/
│       ├── sft/config_qlora.yaml
│       └── dpo/config_qlora.yaml
├── scripts/
│   ├── run_sft.py                  <- TRL SFTTrainer, reads a recipe
│   └── run_dpo.py                  <- TRL DPOTrainer, reads a recipe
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
```

## Decisions

- A snapshot is immutable. `manifest.json` holds the file's sha256, the swipe and block counts, the list versions the records name, the constructor URL, and the pull time. A dataset names the snapshot it was built from.
- The split hashes the swipe id: the first 8 bytes of SHA-256 of `copium-split-v1:<swipeId>`, as a big-endian integer, below floor(2^64 / 10) is `held_out`. A new swipe never moves an old one, and every section of a swipe stays on its side.
- A Plan is the JSON the production planner writes for one section, so training and production feed the writer the same shape: `{"piece": {"format", "audience", "awareness", "offer", "angle"}, "section": {"type", "goal", "points": [..], "tone", "words"}}`. `format`, `awareness` and section `type` copy constructor's tag values; the planner model writes the rest.
- `plans.jsonl` is append-only. `copium plan` skips every key it already holds, so a stopped run resumes and never pays twice.
- `build` drops `no_fit` blocks, blocks under 20 words, and swipes with flags. It writes TRL's conversational prompt-completion format: the prompt is the writer system prompt and the Plan as JSON, the completion is the section's text exactly as constructor stores it, so the loss falls on the copy alone with any chat template.
- `build` sets the Plan's `section.words` to the section's real word count, so the writer learns the length it is asked for.
- `build` uses only the plans written by the planner model and prompt version it is given (`--planner-model`, default `$COPIUM_PLANNER_MODEL`; the version in prompts/reverse_plan.md). Older plans stay in plans.jsonl for comparison.
- A record's awareness is `tags.awareness`, constructor's swipe tag.
