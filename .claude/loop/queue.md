# copium queue

## Lanes

- review: session 271ac569-6828-48f2-8e57-e565eefcb2ae | files: copium/review.py, tests/test_review.py, .claude/loop/tick.py, .claude/skills/verify/features/review.md | next: none; next: screenshots on constructor's first real swept page (about 2026-12-14)

- builder: session 9d4da248-827d-4657-8e5b-62239aa78977 | files: copium/**, scripts/**, recipes/**, prompts/**, tests/**, pyproject.toml, uv.lock, README.md, ARCHITECTURE.md | next: none; next work arrives with constructor's sweep (replan at v3, build, round-trip count to jarvis)

## Round 2 on a fresh, clean snapshot
- source: jarvis 2026-12-11 message 17144: Jordan does not mark the round 1 page; round 2 waits until constructor reports its library clean and in page order, then rebuilds from a fresh snapshot, trains, and opens a new 20-section page. No GPU before the rebuild; the $22 cap stands.
- lane: builder
- stage: intake
- evidence: round 1 page on port 8000 stopped 2026-12-11; round 2 needs constructor's report, the build quality filters, the drop report, and Jordan's answer on strength weighting
- decision: jarvis 17193: round 2 starts when constructor's clean-library report lands and build's filters pass; it trains without --min-score, 1 epoch, inside the $22 cap
- steps: 1. pull with `COPIUM_CONSTRUCTOR_TOKEN="$(cmod secrets get copium constructor-token)" uv run copium pull` (token stored by constructor 2026-12-12, user copium@swipes.local; one dataset.records call returned 1 record); 2. plan new versions with COPIUM_PLANNER_URL="$(cmod secrets get copium planner-url)", COPIUM_PLANNER_KEY="$(cmod secrets get copium planner-key)", COPIUM_PLANNER_MODEL=claude-opus-5-5; 3. build --format sales_page with the filters; 4. forward constructor-report.md; 5. smoke (run_sft.py, drafts.py and cloud_sft.sh changed); 6. /round; 7. page on port 8000
- blocked: constructor 17443 (05:50Z): the clean-library report follows the full re-cut of 179 sales pages (about 2 hours), which waits on Jordan's spot check of a 20-page sample; the sample goes to him once it passes constructor's owner gate. pipe_for_i should fall near 0, since the re-cut re-reads PDF pages with the vision transcriber. copy_strength follows the census. Raised to jarvis as BLOCKED 2026-12-12. jarvis 17446: jarvis takes Jordan's spot check of the sample in his place; on jarvis's GO constructor re-cuts and sends copium the clean-library report; round 2 starts on that report, no GPU before it
- progress: constructor's re-cut started 10:16Z; its census found 10 sales pages (2122, 1814, 1808, 2352, 7, 2422, 2719, 1820, 2478, 2104) lost 25-60% of their words, and it is diffing them against copium's 09:43Z sections (/tmp/copium-sections-0943.json)
- clean report: constructor 17646 at 12:30Z: census done, 87 of 179 baseline sales pages pass (data/census-passing-2026-12-12T1300.json); constructor will not flag the rest (17649), so plan and build take --swipes, brief docs/agents/20261212-swipe-list/task.md
- snapshot: data/snapshots/2026-12-12T124255Z (pulled 12:42Z); the 87 pages hold 1962 usable sections, none planned; 4 planner calls took 19s, so planning them takes about 2.6h at 2 calls at once
- next census: constructor 17739: census lists are now immutable, /tmp/census-passing-<HHMM>.json (12:33 UTC list is census-passing-1233.json, the 80 copium holds). constructor builds a fix for carousel and marquee clones, re-cuts the 19 swipes with repeats after its next layout release, and sends a new list where every id has 0 repeats. Round 2 builds from that list; the 19 swipes' sections get replanned after their re-cut
- planned: 2026-12-12 ~15:00Z, copium plan --swipes on the 80 census pages: 1942 sections planned, 1 failed (version 30423 block 68044, answer fields split across two objects after one retry); a rerun plans only that one
- decided: Jordan 2026-12-12 15:25Z: the build keeps refusing repeats and non-English sections until the quality is high; no compromise. Round 2 builds only from a passing list whose every page has 0 repeats
- list: constructor 17863 published /tmp/census-passing-1535.json (61 pages, 0 repeats, 0 non-English outside testimonials), copied to data/census-passing-1535.json. Next: pull, plan --swipes, build sales-v2, smoke, round 2 on the 27B. The other 19 wait for the library
- hold: jarvis 17876: no smoke and no round 2 on census-passing-1535; those pages predate constructor's fold fixes (06e1686, vips-dom-18) and miss folded text such as FAQ answers (swipe 87 block 72403). Spend nothing until jarvis confirms constructor's list after its full recapture. Free work (pull, plan, build counts) continues
- rehearsed: snapshot 2026-12-12T154116Z, plan --swipes census-passing-1535 (15 new sections, 0 failed), counting build in mktemp passed the refusing checks: 909 train, 52 held_out, 61 swipes. Swipe 87 block 72403 confirmed as 3 FAQ questions with no answers (16 words). Waits for jarvis to confirm constructor's post-recapture list

## The writer copies OCR errors from the swipes ('| know', 'Counteri.ntuitive')
- source: round 1 drafts; jarvis, 2026-12-11: take it to constructor
- lane: constructor
- stage: triage
- outcome: needs-info
- evidence: 251 of 2,592 sales-v1 sections across 38 swipes put '|' for 'I'; 35 of 206 drafts copy it. Sent to constructor (ad4e3aaa) as message 16833. constructor answered (16836): dataset.records will return each block's text as the page reads, and it replies with the commit and the re-extracted swipe ids when that lands. Round 2 then pulls a fresh snapshot, plans the changed sections, and builds the next dataset.

## A script edit mid-round can change the round
- source: round 1, a cloud_sft.sh edit landed while a round ran from it
- lane: builder
- stage: closed
- design: docs/agents/20261211-round-1/task.md, Queue item 12
- evidence: tests/test_cloud_sft.py, uv run pytest 57 passed on 2026-12-11; first live proof is the next round's log

## A cloud round's log never reaches the Mac
- source: round 1, /tmp/copium-verify/round-1c/cloud.log holds only ssh banners
- lane: builder
- stage: closed
- design: docs/agents/20261211-round-1/task.md, Queue item 13
- evidence: tests/test_cloud_sft.py, uv run pytest 57 passed on 2026-12-11; first live proof is the next round's log

## Epoch 2 buys nothing on held-out loss
- source: round 1 eval loss 1.627 at epoch 1, 1.624 at epoch 2
- lane: builder
- stage: closed
- evidence: /tmp/copium-verify/round-1c run log on the destroyed instance; numbers in jarvis message 16765
- outcome: brief
- design: docs/designs/20261211-sft-one-epoch.md (ddbaf41), built under docs/agents/20261211-round-2-prep/task.md
- evidence: docs/agents/20261211-round-2-prep/report.md; orchestrator ran uv run pytest (60 passed) and the migration check (206 pairs, one adapter)

## Drafting runs Qwen3.5's short convolution on transformers' slow PyTorch path
- source: round 1 run.log, "causal_conv1d_fn is falling back to its reference PyTorch implementation"
- lane: builder
- stage: verify
- evidence: 206 drafts took 37 minutes on one RTX PRO 6000
- outcome: brief
- design: docs/designs/20261211-causal-conv1d-fast-path.md (c7e54f5), built under docs/agents/20261211-conv-fast-path/task.md; GPU proof in the next smoke round
- evidence: docs/agents/20261211-conv-fast-path/report.md; orchestrator ran uv run pytest (61 passed). Remaining proof: the next smoke round's log has no 'falling back to its reference PyTorch implementation' line

## A new round on the same dataset would show the old round's marks
- source: copium/review.py keys marks by (versionId, blockId) alone
- lane: builder
- stage: closed
- evidence: marks.jsonl lines carry `adapter`, and `marks()` ignores it, so round 2 on sales-v1 would open with round 1's marks counted
- outcome: brief
- design: docs/designs/20261211-review-marks-per-adapter.md (064d1b8), built under docs/agents/20261211-round-2-prep/task.md, with each round named by cloud_sft.sh --run
- evidence: docs/agents/20261211-round-2-prep/report.md; orchestrator ran uv run pytest (60 passed) and the migration check (206 pairs, one adapter)

## One test failed once after uv lock and never again
- source: builder report, docs/agents/20261211-round-1/report.md
- lane: builder
- stage: closed
- outcome: brief
- design: docs/designs/20261212-flaky-test.md (feab59d, 3026ec3): plan_sections lists failures in answer order; tests/test_plan.py::test_an_answer_still_invalid_after_one_retry_is_reported_and_left_unheld expects section order; brief docs/agents/20261212-plan-failure-order/task.md
- evidence: 1 failed, 51 passed, test unnamed; 5 later runs passed
- outcome: wontfix
- design: docs/designs/20261211-flaky-test-after-uv-lock.md (c1fb2b7); pytest gains -rf so a repeat names the test
- evidence: docs/agents/20261212-plan-failure-order/report.md; the new test failed 3 of 3 on the old plan.py; orchestrator ran tests/test_plan.py 10 of 10 passing and uv run pytest 92 passed

## A rented instance is never checked for the GPU the round asked for
- source: retro 2026-12-11, finding 2 (docs/agents/20261211-retro/report.md)
- lane: builder
- stage: verify
- outcome: brief
- design: docs/designs/20261211-check-rented-gpu.md (093369a), built under docs/agents/20261211-check-rented-gpu/task.md
- evidence: SkyPilot rented an RTX 5090 while reporting an RTX PRO 6000; scripts/cloud_sft.sh trusts the offer search alone
- evidence: docs/agents/20261211-check-rented-gpu/report.md; orchestrator ran uv run pytest (62 passed) and bash -n. Remaining proof: the next smoke round prints the rented GPU check passing

## A triage commit can sweep in another agent's staged files
- source: retro 2026-12-11, finding 5 (docs/agents/20261211-retro/report.md)
- lane: orchestrator
- stage: closed
- outcome: brief
- design: loop.md Triage now commits the design by path, `git commit -m ... -- <file>`
- evidence: triage b0807464 committed two staged recipe renames with its design, then rewrote HEAD by hand

## Build passes noisy and scrambled sections to training, and never says why it drops a section
- source: jarvis 17144: 274 train and 30 held-out sections carry '|' for 'I'; 643 sections from 39 web swipes are out of page order with nav labels and star rows; dataset.json lists 2,288 unplanned with no reason
- lane: builder
- stage: closed
- outcome: brief
- design: docs/designs/20261211-build-quality-filters.md (378ac6f): 5 filters drop 544 of 2,592 sales-v1 sections; brief docs/agents/20261212-build-quality-filters/task.md running in the builder lane
- evidence: the orchestrator traced the 2,288: sales-v1 was built when only sales_page had plans and build has no format filter, so every other format counted as unplanned (opt_in_page 1033, homepage 687, book_a_call_page 219, thank_you_page 117, application_page 80, ad 61, order_form 47, webinar_registration 23, upsell 16, video 2, sales_page 3). Triage writing docs/designs/20261211-build-quality-filters.md
- evidence: docs/agents/20261212-build-quality-filters/report.md; orchestrator ran uv run pytest (81 passed). On sales-v1: pipe_for_i 427, type_mismatch 17, star_rows 23, ui_lines 62, dup_lines 15, leaving 1886 train and 162 held_out; every section lands once. Accepted deviation: a star row also counts a lone star character and a run of 3 or more rating stars anywhere in the line, which reproduces the measured counts

## Every swipe weighs the same, so weak copy teaches the writer as much as strong copy
- source: jarvis 17146
- lane: builder
- stage: triage
- outcome: proposal
- design: docs/designs/20261211-swipe-strength-scores.md (be361e4): constructor owns tags.copy_strength and its rubric, and fills tags.ad_run_days for 127 web sales pages; copium consumes with --min-score and the blind calibration; approved by Jordan through jarvis 17207 on 2026-12-12; calibrate and --min-score built under docs/agents/20261212-calibrate/task.md
- evidence: of 191 sales_page records, known_control, views and ad_run_days are 'unknown' on all, stated_sales on 146, ratings null on all. Triage writing a FineWeb-Edu-style proposal, docs/designs/20261211-swipe-strength-scores.md, for Jordan's call through jarvis

## A round inside Jordan's cap waited for him at a prompt nobody answers
- source: jarvis 17151: Jordan set the $22 cap and reviews after, so the cap is the spend check
- lane: builder
- stage: closed
- outcome: brief
- design: rule copium/limit-rounds-to-marked-pages removed; loop.md and /round name the cap as the gate; scripts/cloud_sft.sh refuses to rent under $3 credit, built under docs/agents/20261211-credit-floor/task.md
- evidence: docs/agents/20261211-credit-floor/report.md; orchestrator ran uv run pytest (66 passed, 3 full runs) and bash -n; per-offer estimate, in-round stop at $3.00 and --max-hours each have a test that fails on the old script

## Jordan has no blind ranking to check the copy_strength score against
- source: jarvis 17193: after round 2, write the blind calibration file from constructor's copy_strength tags so Jordan ranks 20 swipes when he is back; --min-score 3 (fallback 2) applies from round 3, only after rho >= 0.6
- lane: builder
- stage: closed
- outcome: brief
- brief: docs/agents/20261212-calibrate/task.md (calibrate and --min-score; the proven-run rule waits for constructor's ad_run_days)
- design: docs/designs/20261211-swipe-strength-scores.md (be361e4), the calibrate part only; needs constructor's copy_strength tags in a snapshot
- evidence: docs/agents/20261212-calibrate/report.md; orchestrator ran uv run pytest (91 passed); on a /tmp copy, build without --min-score gives 1886 train and 162 held_out, --min-score 3 exits 1 naming the missing calibration file with no folder, calibrate exits 1 with no copy_strength; with integer scores faked in memory on the 2026-12-11T035810Z snapshot, calibration_set returns 20 of 73 eligible swipes. constructor 17221: copy_strength is a JSON integer 0-5, null when unscored, which copy_strength() reads as unscored

## A brief's rule is first measured on the data or cost it governs
- source: retro 2026-12-12 finding 1
- lane: orchestrator
- stage: closed
- outcome: brief, landed in .claude/loop/loop.md 2026-12-12
- evidence: docs/agents/20261212-retro/report.md

## A design that stores a fact about a swipe names constructor as its owner
- source: retro 2026-12-12 finding 2
- lane: orchestrator
- stage: closed
- outcome: brief, landed in .claude/loop/loop.md 2026-12-12
- evidence: docs/agents/20261212-retro/report.md

## Verify runs build in a fresh folder and stop when the cd fails
- source: retro 2026-12-12 finding 5
- lane: orchestrator
- stage: closed
- outcome: brief, landed in .claude/loop/loop.md 2026-12-12
- evidence: docs/agents/20261212-retro/report.md

## A round that waits on constructor rehearses its own steps and reports progress
- source: retro 2026-12-12 05:36Z finding 1
- lane: orchestrator
- stage: closed
- outcome: brief, landed in .claude/loop/loop.md Rounds step 3 on 2026-12-12
- evidence: docs/agents/20261212-retro/report-0536.md

## Round 2 could not plan or build from constructor's list of passing pages
- source: constructor 17649: no flags on failing pages; each census writes a list of passing swipe ids
- lane: builder
- stage: closed
- outcome: brief
- evidence: docs/agents/20261212-swipe-list/report.md; orchestrator ran uv run pytest (95 passed) and a mktemp build with --swipes: swipesCount 80, total equals blockCount, no not_in_swipes in constructor-report.md

## Round 2 trains the 9B, which sits on no writing benchmark
- source: jarvis 17686: round 2 trains Qwen/Qwen3.8-27B (EQ-Bench Creative Writing #45; the Hemmingway-1 fine-tune moved it to #20) on one RTX PRO 6000 under the $22 cap; prove on the Mac first and report hours and dollars
- lane: builder
- stage: closed
- outcome: brief
- brief: docs/agents/20261212-qwen27b-recipe/task.md: 27B recipe (batch 1 x accumulation 16, gradient checkpointing), cloud_sft.sh --recipe, disk 150, scripts/check_recipe.py (full model on meta for LoRA wiring, first 4 layers with random weights for one step; real weights need 55.6 GB and the Mac has 64 GB)
- evidence: docs/agents/20261212-qwen27b-recipe/report.md; orchestrator ran uv run pytest (97 passed), bash -n, and scripts/check_recipe.py on the 27B recipe: full model on meta 27,362,909,696 parameters, 466,911,232 trainable, 496 LoRA-wrapped modules; 4-layer step loss 13.4574

## The writer learns non-English and repeated sections as copy
- source: jarvis 17686, changed by jarvis 17696: build refuses to produce a dataset when any section is not English or repeats another section on the same page, and names each one; constructor owns cleaning, build never quietly filters it
- lane: builder
- stage: closed
- outcome: brief
- design: docs/designs/20261212-build-refuses-dirty-sections.md (0bca8e4): build refuses on not_english (lid.176 English under 0.18; 0.65 fails ~80 clean census sections) and on repeats (178 on the census pages, ids sent to constructor in /tmp/copium-repeats-124255Z.json); brief waits for the builder lane after the 27B recipe
- open: jarvis's 74 are English chrome the English rule cannot catch; asked jarvis for their ids
- evidence: exact repeats among sections build would train on, on the 80 census swipes of 2026-12-12T124255Z: 178 across 19 swipes (2084: 52, 2349: 34, 2354: 34, 1799: 13, 1851: 7, 22: 6, 46: 5, 1794: 5, 1841: 5, 2503: 5, 1795: 3, 1843: 2, and 1 each on 16, 18, 42, 1805, 1808, 1864, 2427). Triage agent writing docs/designs/20261212-build-refuses-dirty-sections.md with the English count
- evidence: docs/agents/20261212-build-refuses-dirty/report.md; orchestrator ran uv run pytest (103 passed) and the census build in a mktemp copy: 178 repeat lines, 0 not_english, exit 1, no sales-v2 folder, no model file in the repository

## Round 3 trains on copy parts instead of whole blocks
- source: jarvis 17719: constructor will split each block into copy parts (pre-head, headline, deck, subhead, body copy, bullets, testimonial, pull quote, caption, call to action, P.S.); round 2 trains on today's blocks
- lane: builder
- stage: closed
- evidence: waits for constructor's design; then report to jarvis what build and the planner change, with cost
- superseded: jarvis 18036 moved copy parts into round 2, built and verified

## The writer never sees a page whole
- source: jarvis 17965, 18001, 18010
- stage: ship
- outcome: brief
- design: docs/designs/20261212-whole-page-examples.md (approved by jarvis 18010; the review page change waits for Jordan through jarvis)
- brief: docs/agents/20261212-whole-page/task.md
- verified 2026-12-12 and pushed; ships in round 2 once constructor's sweep lands

## The planner and build read blocks that constructor's sweep splits into copy parts
- source: jarvis 18036
- stage: ship
- outcome: brief
- design: docs/designs/20261212-copy-parts.md (approved by jarvis 18070; shape from constructor 18056)
- brief: docs/agents/20261212-copy-parts/task.md, builder lane, after the whole-page brief
- scope: planner and build adapt to ordered copy parts (pre_head, headline, deck, subhead, body_copy, bullet, testimonial, pull_quote, caption, call_to_action, ps); five block types leave block_types (pre_headline, headline, subheadline, call_to_action, ps); the English check runs per part with testimonial parts exempt. Report changes and cost to jarvis once the shape lands. Brief goes in the builder's next task.md after the whole-page brief
- verified 2026-12-12 and pushed; ships in round 2 once constructor's sweep lands

## Jordan's review page scores whole held-out pages
- source: jarvis 18066 (Jordan's criteria)
- stage: ship
- outcome: brief
- design: docs/designs/20261212-review-page.md
- brief: docs/agents/20261212-review-page/task.md, a review lane (copium/review.py, tests/test_review.py, .claude/loop/tick.py, .claude/skills/verify/features/review.md) started once the whole-page brief lands, since that brief touches tests/test_review.py
- verified: first page built, 15 tests, screenshots sent to jarvis (18147)
- fixed: jarvis 18150's four fixes landed in docs/agents/20261212-review-page-2 (3bfe85f); jarvis accepted the original column (18212); section plans as rows landed (18226). Open: draft column via parse_page (review-parse, running), real swept page screenshots (about 2026-12-14)
- constructor 18177: records gain title, site and url (the swipe page with its screenshot), live soon; the first real swept long page arrives about 2026-12-14 morning UTC, with copy parts (sweep step 5 of 6). Until then the proof is an invented 3,000-word page in the parts shape
- next: jarvis sees the fixed screenshots before Jordan
- verified 2026-12-12 and pushed; ships in round 2 once constructor's sweep lands

## test_pull's oversized-page test failed once
- source: review lane report, docs/agents/20261212-review-page/report.md (tests/test_pull.py::test_an_oversized_page_is_asked_again_with_half_the_limit failed with "Server-sent event exceeded the 7000 byte limit" during a full run at about 17:50Z)
- stage: closed
- evidence: the orchestrator reran tests/test_pull.py 5 times at about 18:00Z: 6 passed each time. A flaky test; triage reproduces it under load, as the earlier test_plan flake was (completion order)
- root cause: not a flake. The copy-parts brief made fixture records carry parts, doubling the oversized record past the test's 7000-byte limit while the review lane ran the suite; the builder shrank it to 450 words (docs/agents/20261212-copy-parts/report.md). 149 pass since

## The writer cannot tell which copy part it writes
- source: jarvis 18161, 18169
- stage: ship
- outcome: brief
- design: docs/designs/20261212-copy-parts.md, last amendment (approved by jarvis 18169)
- brief: docs/agents/20261212-part-rendering/task.md, builder lane, after the copy-parts brief returns DONE
- next: send jarvis the whole-list round-trip count when the sweep lands
- planner v3: every swept page is replanned at prompt v3 once the sweep lands (plans are keyed by prompt version)
- verified 2026-12-12 and pushed; ships in round 2 once constructor's sweep lands
