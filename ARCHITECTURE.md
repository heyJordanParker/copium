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
│   ├── plan.py                     <- plan: reverse-plans each page in one call, append-only, resumable
│   ├── build.py                    <- build: SFT and DPO datasets with the split
│   ├── render.py                   <- render_page, parse_page: the one part markup for planner input, completion and review
│   ├── split.py                    <- split_of(swipe_id) -> "train" | "held_out"
│   ├── calibrate.py                <- calibrate: 20 swipes Jordan ranks blind against copy_strength
│   ├── drafts.py                   <- drafts: the SFT model's whole-page drafts, DPO's rejected side
│   └── review.py                   <- review: score whole held-out pages into reviews.jsonl, and report()
├── prompts/
│   ├── reverse_plan.md             <- v2: page in, page plan JSON out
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
                                  data/plans.jsonl   (key: versionId, model, promptVersion)
                                         │
                                       build
                                         ▼
               data/datasets/<name>/sft/{train,held_out}.jsonl   prompt: [system, user = Plan], completion: [assistant = the page in part markup]
                                         │
                       run_sft.py ──> SFT adapter ──drafts──> DPO pairs: chosen = real page, rejected = the model's whole-page draft
                                         ▼
               data/datasets/<name>/dpo/{train,held_out}.jsonl ──run_dpo.py──> final adapter
                                         │
                                      review
                                         ▼
               data/datasets/<name>/reviews.jsonl   append-only, Argilla-style responses keyed by QUESTIONS, the last row per page or section wins
```

## Decisions

- A snapshot is immutable. `manifest.json` holds the file's sha256, the swipe and block counts, the list versions the records name, the constructor URL, and the pull time. A dataset names the snapshot it was built from.
- The split hashes the swipe id: the first 8 bytes of SHA-256 of `copium-split-v1:<swipeId>`, as a big-endian integer, below floor(2^64 / 10) is `held_out`. A new swipe never moves an old one, and every section of a swipe stays on its side.
- A Plan is the JSON the production planner writes for one whole page, so training and production feed the writer the same shape: `{"piece": {"format", "audience", "awareness", "offer", "angle"}, "sections": [{"type", "goal", "points": [..], "tone", "words"}, ...]}`, one section per kept section in page order. `format`, `awareness` and each section's `type` copy constructor's tag values; the planner model writes the rest. plans.jsonl also stores each section's block id, which build checks against the page and leaves out of the prompt.
- An example is one whole page, as LongWriter trains (docs/designs/20261212-whole-page-examples.md): the completion is every kept section in page order, rendered by `copium/render.py`, so every section trains on every earlier one and the writer learns a page's order, pacing and repeats.
- `plans.jsonl` is append-only. `copium plan` skips every page key it already holds, so a stopped run resumes and never pays twice.
- `build` copies datatrove's filter pipeline. `copium/filters.py` runs named filters in order, `flagged_swipe`, `no_fit`, `under_20_words`, `pipe_for_i`, `type_mismatch`, `star_rows`, `ui_lines`, and the first that rejects a section names its reason. `build` then drops `other_format` and `no_plan`, counts every reason in `dataset.json`, and writes `excluded.jsonl` (ids and reasons, never text) and `constructor-report.md` (quality drops per swipe). `plan.usable_blocks` uses the same filters, so `plan` never pays for a section `build` drops. It writes TRL's conversational prompt-completion format: the prompt is the writer system prompt and the Plan as JSON, the completion is the page rendered from constructor's copy parts, so the loss falls on the copy alone with any chat template.
- `build` sets each section's `words` to its real word count, so the writer learns the length it is asked for.
- `build` uses only the plans written by the planner model and prompt version it is given (`--planner-model`, default `$COPIUM_PLANNER_MODEL`; the version in prompts/reverse_plan.md). Older plans stay in plans.jsonl for comparison.
- A record's awareness is `tags.awareness`, constructor's swipe tag.
- copium reads one block shape, constructor's copy parts (docs/designs/20261212-copy-parts.md). Each plan section copies its block's part types. The English check and `type_mismatch` run per part, exempting testimonial parts. A kept block without `parts` refuses the build. The other capture filters read block `text`, which constructor keeps equal to the parts joined by line. `copium/render.py` is the one rendering, for the planner input, the completion and the review: one `<section type>` element per block and one element per part named for its type, `number` and `by` as attributes, escaped with `xml.sax.saxutils` and parsed with `xml.etree.ElementTree`, because Markdown has no element for a pre-head, deck, pull quote, caption or P.S. `build` renders each kept block, parses it back, and refuses any block that does not round-trip or holds an XML-illegal character.
- Training loads `Qwen/Qwen3.5-9B` as `AutoModelForCausalLM`, the text model alone, so the vision tower is never loaded and training, drafting and DPO load the same module names.
- `run_sft.py` refuses to train when any example is longer than `max_length`, naming each one, and never drops or cuts one, so no page is lost and the writer never learns to stop mid-page. The recipe's `max_length` is the longest passing page rounded up to 1,024 tokens, and `scripts/check_recipe.py --dataset-dir` runs the same check on the Mac. The 27B recipe uses Liger Kernel's fused cross-entropy so the full logits of a 22,528-token page are never held at once.
- constructor owns the `copy_strength` score, its rubric and its scorer. copium only consumes it. `build --min-score` copies FineWeb-Edu's threshold: it drops weak sales swipes from train only, so held_out and the review sample stay the same across rounds, and it runs only after `copium calibrate` shows Jordan's blind ranking agrees with the score at Spearman rho >= 0.6.
- The review page shows every held-out page, and its questions are declared once in `QUESTIONS`, as Argilla's feedback datasets do (docs/designs/20261212-review-page.md).
