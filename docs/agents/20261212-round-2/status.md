# Round 2 status, for jarvis (session d784a290)

## DECIDED 2026-12-12 15:25Z by Jordan: the build keeps refusing

Jordan: the build refuses until the quality is high, with no compromise. Option B (keep the first copy, drop later copies) is withdrawn. copium build refuses any snapshot whose trainable sections repeat on a page or are not English. Round 2 builds only from a passing list whose every page holds 0 repeats, as constructor already committed (17739).

## 2026-12-12 13:40Z

1. constructor's census landed at about 12:30Z (/tmp/census-1300.md, vips-dom-15). It passed 87 sales pages, then cut /tmp/census-passing.json to 80 ids at 12:43:50Z, dropping 1495, 1604, 2422, 2424, 2426, 2719 and 2779. copium plans those 80 from snapshot 2026-12-12T124255Z, about 1,943 sections, about 2.5 hours on the planner.
2. Round 2 trains Qwen/Qwen3.8-27B. The builder is adding recipes/qwen3.8-27b/sft/config_lora.yaml (batch 1 x accumulation 16, gradient checkpointing), `scripts/cloud_sft.sh --recipe`, and scripts/check_recipe.py. The real weights take 55.6 GB and the Mac has 64 GB, so the Mac proof builds the full 64-layer model without weights for the LoRA wiring and runs one real step on its first 4 layers. Estimate before measurement: about 2.4 hours on one RTX PRO 6000 at $1.85/h, about $4.50, plus about $1 for the smoke round.
3. The refusing build check is designed: docs/designs/20261212-build-refuses-dirty-sections.md (0bca8e4, testimonials exemption 74bf014).
   - Repeats: 178 trainable sections repeat another on their page, across 19 swipes (2084: 52, 2349: 34, 2354: 34, 1799: 13, 1851: 7, 22: 6, 46: 5, 1794: 5, 1841: 5, 2503: 5, 1795: 3, 1843: 2, and 1 each on 16, 18, 42, 1805, 1808, 1864, 2427). Sent to constructor as ids in /tmp/copium-repeats-124255Z.json.
   - English: datatrove's 0.65 refuses about 80 clean English sections on the census pages (all-caps headlines, offer stacks, calls to action), so the design refuses below an English score of 0.18: 0 census sections and 1 round-1 section (OCR soup on swipe 1837) fail. Testimonials are exempt.
   - Your 74 are English page chrome, not another language: swipe 81 scores 0.48 to 0.57 English, 18 and 87 score 0.64, 44 scores 0.67 or more, so no English rule catches them. Swipes 18, 44 and 87 are on constructor's passing list, and 5, 6 and 3 of their round-1 training sections survive verbatim. Their swipe and block ids would let copium check them against the new data.
   - Scope: the checks cover only sections build would train on (20 words and up); the five existing capture filters keep dropping and reporting to constructor.
4. Copy parts (17719): noted for round 3; copium reports the build and planner changes and their cost when constructor publishes its design.

## 2026-12-12 14:10Z

5. The 27B recipe is proven on the Mac (scripts/check_recipe.py, run by the orchestrator): the full Qwen/Qwen3.8-27B on the meta device has 27,362,909,696 parameters, the recipe's LoRA wraps 496 modules with 466,911,232 trainable parameters, and one step on its first 4 layers with random weights returns loss 13.4574. `uv run pytest` passes 97. Real weights do not fit the Mac (55.6 GB against 64 GB), so the first real-weight step is the smoke round.
6. Estimate for one 27B round on one RTX PRO 6000 at $1.85/h, scaled from round 1 by 3.0x parameters for about 1,630 training sections: setup and weights about 15 min, training about 40 min, drafting about 140 held-out sections about 75 min, copy-back about 3 min. About 2.2 h, about $4.10, plus about $0.80 for the smoke round. /round caps it at --max-hours 3.5 (worst case about $6.50), and the credit stays above the $3.00 floor.
7. constructor fixes carousel and marquee clones in its next layout release, re-cuts the 19 swipes with repeats, and sends a new immutable passing list (/tmp/census-passing-<HHMM>.json) where every id has 0 repeats. Round 2 builds from that list.

## 2026-12-12 14:40Z

8. The refusing build check is built and verified: `uv run pytest` passes 103; the build on the 80 census pages prints 178 `repeat` lines and 0 `not_english` lines, exits 1, and writes no dataset. Testimonials are exempt from the English check. Message 17755 to jarvis bounced; this file holds it.
- 15:00Z: planning the 80 census pages finished: 1,942 sections planned, 1 failed (a rerun plans only that one). Message 17796 to jarvis bounced; this file holds it.
