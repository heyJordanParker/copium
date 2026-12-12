# Whole-page training examples

Status: proposal for jarvis (17995, 18001). Nothing is built.

## Problem

Each training example today is one section: the prompt holds the page's piece plan and that section's plan, and the completion is that section's text. The writer never sees a page whole, so it cannot learn a page's order, its pacing, or where copy repeats.

## Decision

Decision: copium/build.py, copium/plan.py, copium/drafts.py, copium/review.py, recipes/qwen3.8-27b/sft/config_lora.yaml
Precedent: LongWriter (THUDM, 2024). AgentWrite only builds the data; LongWriter then trains each example as the instruction followed by the whole long output as one completion (LongWriter-6k, outputs of 2k to 32k words).
First principles: a sales page sells through its sequence: the lead earns the story, the story earns the offer, and a guarantee or buy box returns where the reader hesitates. One example per page with loss on the whole page trains every section on every earlier section, at no extra tokens, so the writer learns the page as the copywriter built it.

## The example

One example per page, in page order, every section `drop_reason` keeps:

```text
prompt      system: prompts/writer_system.md
            user:   {"piece": {...}, "sections": [{"type", "goal", "points", "tone", "words"}, ...]}
completion  assistant: section 1 text, a blank line, section 2 text, ... to the last section
```

The plan is one page plan, written in one planner call that reads the whole page, because the writer will receive exactly that from the frontier model at use time. Today's per-section plans each carry their own `piece`, so they are replaced, under a new `PROMPT_VERSION`. Replanning the 57 pages is 57 subscription calls, about 15 minutes at 2 at once, and no Vast spend.

## Measured on the 61-page list

Snapshot 2026-12-12T154116Z with --swipes data/census-passing-1535.json, counted with the Qwen/Qwen3.8-27B tokenizer: 57 pages hold usable sections, 52 train and 5 held-out.

| | tokens |
|---|---|
| all pages, prompt and completion | 322,994 |
| train pages | 297,403 |
| longest page (swipe 1460) | 21,061 |
| next longest (1490, 1865, 1475) | 15,602, 12,563, 11,825 |

## max_length

The recipe's `max_length` is the longest passing page rounded up to 1,024 tokens: 22,528 on this list. The fold recapture adds folded text such as FAQ answers, so the value is set from the confirmed list's build. `dataset.json` records `longestTokens`, and `scripts/run_sft.py` exits with the example's ids when any example exceeds `max_length`, instead of dropping it.

## Memory on one RTX PRO 6000 (96 GB) at 22,528 tokens

| | GB |
|---|---|
| base weights, bf16 text model, 27.36B parameters | 54.7 |
| LoRA r64 in fp32: weights, gradients, AdamW states (466,911,232 parameters) | 7.5 |
| checkpointed hidden states, 64 layers x 22,528 x 5,120 x 2 bytes | 14.8 |
| one layer recomputed in backward, MLP 22,528 x 17,408 | about 2.4 |
| full logits, 22,528 x 248,320, bf16 plus the fp32 copy the loss takes, and their gradient | about 34 to 45 |

Without a fused loss the total is about 111 GB, which does not fit. With Liger Kernel's fused linear cross-entropy, which computes the loss in chunks and never holds the full logits, the total is about 80 GB plus allocator overhead. Liger 0.8.6 lists `qwen3_5` among its supported model types, and TRL turns it on with `use_liger_kernel: true`. Liger runs on CUDA only, so the Mac cannot prove the fit. The proof is a smoke round that trains 5 steps on the 5 longest pages at the recipe's max_length and logs `torch.cuda.max_memory_allocated`, about 30 minutes and $0.80.

## Round cost on the 61 pages

| step | time |
|---|---|
| setup and weights | about 15 min |
| training, 297,403 tokens, 1 epoch | about 30 min |
| drafting 5 held-out pages, about 24,000 new tokens | about 20 min |
| copy-back | about 3 min |
| total | about 1.2 h, about $2.20 at $1.85/h, plus $0.80 for the smoke round |

## What Jordan's review page shows

Each draft is one held-out page: the page plan at the top, the draft page whole, and the original page whole beside it, with one Good or Bad mark and one reason per page. The 61-page list has 5 held-out pages, so the page holds 5 drafts instead of 20 sections. The held-out set stays the fixed 10% hash split, so Jordan never reviews a page the writer trained on. This changes what Jordan reviews, so it waits for his approval through jarvis.

## Files it changes

```text
copium/
├── plan.py       <- one planner call per page: piece and the ordered section plans
├── build.py      <- one example per page; dataset.json records longestTokens
├── drafts.py     <- drafts each held-out page whole
└── review.py     <- one card per held-out page: plan, draft page, original page, one mark
prompts/          <- the page planner prompt and the writer system prompt for a whole page
recipes/qwen3.8-27b/sft/config_lora.yaml   <- max_length from the build, use_liger_kernel: true
scripts/run_sft.py <- exits on an over-length example instead of dropping it
pyproject.toml    <- liger-kernel in the gpu group
```
