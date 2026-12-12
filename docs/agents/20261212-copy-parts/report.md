# Report: planner and build read constructor's copy parts

This report covers the brief as narrowed by the orchestrator (18166): no page rendering and no separator.

copium now reads blocks in constructor's copy-parts shape. `parts` is a list of `{type, text, by, number, tags}`. The English and star-row checks run per part. A kept block without `parts` refuses the build. Each plan section carries its block's part types, copied from the data.

## Changes

- copium/filters.py:
  - `type_mismatch` drops a block when a part that is not a `testimonial` holds a star row.
  - `not_english(part)` exempts `testimonial` parts. The `testimonials` block-type exemption is gone.
  - `block_problems` returns `no_parts` for a block without `parts`, or `not_english` with each failing part's index.
  - `dirty_sections` returns `(record, block, part index or None, check)`.
- copium/build.py:
  - Refusal lines read `swipe S version V block B part I: not_english`, or `swipe S version V block B: no_parts`.
  - Each prompt section gets `parts` copied from its block.
  - The completion is unchanged: kept block texts joined by one blank line.
- copium/plan.py: each stored plan section carries `parts` from the data. The planner input and prompts/reverse_plan.md (v2) are unchanged, so no replan is forced.
- prompts/writer_system.md: says each section lists its parts in order, and is written in those parts.
- Tests:
  - fixtures: `part()`, and `block(..., text=, parts=)` always carries `parts`, with `text` joined from them. Every `{**block(), "text": ...}` override became `block(..., text=...)`, so parts and text stay equal.
  - test_build:
    - A swept page with a numbered bullet, a testimonial with a speaker, and a Spanish testimonial part inside a `lead` block builds, and its plan lists the part types.
    - A Spanish body_copy part exits 1 with `swipe 1 version 10 block 1003 part 1: not_english`.
    - A block without parts exits 1 with `swipe 1 version 10 block 1002: no_parts`.
  - test_filters: the per-part star-row and English checks, and naming by part index.
  - test_plan: `parts` copied into each plan section.
  - test_pull: the oversized record is 450 words, down from 900, because parts now repeat each block's text and the record crossed the test's 7000-byte limit on its own.
- README.md and ARCHITECTURE.md: the parts shape and the per-part checks. ARCHITECTURE notes that rendering waits for its own design.
- The Markdown rendering built after the first invalidation (copium/render.py, tests/test_render.py, markdown-it-py in the dev group) is removed whole.

## Evidence

- `uv run pytest`: 128 passed.
- The changed tests on /tmp/copium-verify/copy-parts-before, the tree before the change: 11 failed. They include the swept-page, Spanish-part and no-parts build tests, and every per-part filter test.

## Findings

- `star_rows` still reads block `text`, as decided. So a rated quote inside a lead block passes `type_mismatch` but still drops as `star_rows`. `test_a_star_row_inside_a_testimonial_part_is_no_type_mismatch` pins this behavior. Keeping the block, as the design intends, needs `star_rows` to read non-testimonial parts too.
- Every snapshot that exists today is unswept. `copium build` on them exits 1 with a `no_parts` line for every kept block. `copium plan` on them stops with `KeyError: 'parts'`.
- For a while, copium/review.py, which another builder is changing, imported `copium.render`. That module came from this brief's Markdown attempt. When I removed it, test_cli and test_review failed to import. The current review.py no longer imports it, and the full suite passes.
