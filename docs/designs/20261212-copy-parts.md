# Planner and build read constructor's copy parts

Status: decided by the orchestrator under jarvis's direction (18036). It builds after docs/designs/20261212-whole-page-examples.md lands.

## What constructor's sweep changes (constructor, 18056)

- Every swept swipe gets a new versionId. Records keep their fields; `listVersions` gains `copyParts`.
- Each block keeps `id, position, type, text, noFitReason, tags` and gains `parts`: an ordered list of `{type, text, by, number, tags}`. Part types are pre_head, headline, deck, subhead, body_copy, bullet, testimonial, pull_quote, caption, call_to_action, ps.
- A block's `text` always equals its parts' texts joined with "\n". A bullet's printed number sits in `number`, not in `text`. A testimonial's printed speaker sits in `by`, not in `text`.
- Block types pre_headline, headline, subheadline, call_to_action and ps are gone; their lines are parts of the block they serve. Chrome blocks (header, navigation, footer, sidebar, ad_block) are left out of dataset.records.
- A non-English part of any type but testimonial removes its block in constructor's ledger.

## Decisions

Decision: copium/filters.py, copium/build.py, copium/plan.py, prompts/reverse_plan.md, prompts/writer_system.md
Precedent: constructor's own `text` rule, the page as printed: parts joined by line in array order. copium renders the same lines and restores the two printed details the parts split out: a bullet's number and a testimonial's speaker.
First principles: the writer learns copy as the reader sees it. A numbered list without its numbers and a quote without its speaker are not the page the copywriter shipped, and the part structure is what a planner hands a copywriter ("a headline, a deck, three bullets, a quote").

1. **One rendering for a block.** Each part on its own line, in array order. A bullet with a `number` prints as `<number>. <text>`. A testimonial with a `by` prints its text, then `by` on the next line. A page is its kept blocks in `position` order, joined by one blank line. The planner's input and the training completion both use this rendering.
2. **The page plan carries each section's parts.** Each section plan gains `parts`, the ordered part types, copied from the data and never written by the planner. The writer system prompt says each section is written in its listed parts, in order.
3. **The English check runs per part.** lid.176 English probability under 0.18 on any part whose type is not `testimonial` refuses the build, as today, naming swipe, version, block and part index. The `testimonials` block-type exemption is replaced by the testimonial part exemption.
4. **The star-row check runs per part.** `type_mismatch` drops a block when a part that is not a testimonial holds a star row, so a rated quote inside a lead keeps its block.
5. **A block without `parts` refuses the build**, naming it. copium reads one shape; unswept snapshots no longer build.
6. The other capture filters keep reading block `text`, which constructor guarantees equal to the parts.

## Cost

- One builder brief, about half a day, after the whole-page brief.
- Replanning every swept page, because each gets a new versionId: one planner call per page, about 60 to 80 calls, about 20 minutes on the subscription, no Vast spend.
- Round cost unchanged, about $2.20 plus $0.80 for the smoke round: bullet numbers, bylines and the parts lists add a few tokens per page.

## Amendment 2026-12-12: the rendering is Markdown (jarvis, 18150)

The one rendering is CommonMark Markdown: headlines as `#`, decks and subheads as `##`, bullets as numbered or dashed list items, testimonials and pull quotes as `>` quotes with the speaker after, captions in italics, calls to action in bold, part text escaped to render literally. Precedent: CommonMark, the Markdown standard that chat models already write and that markdown-it-py renders. First principles: Jordan judges copy as a reader sees it, and a writer that emits the page's structure (which line is the headline, which lines are bullets, who said the quote) hands the frontier model a page it can lay out, where flat lines lose that structure.

## Amendment 2026-12-12: the rendering is one XML element per part (jarvis, 18161, 18169)

The Markdown amendment above is withdrawn: Markdown has no element for pre-head, deck, pull quote, caption or P.S., and its bold collides with bold in body copy, so it loses the part types. The one rendering is one XML element per part, named for its type, inside one `<section type="...">` element per section, sections separated by a blank line. A bullet's number and a testimonial's speaker are attributes; text is escaped with the standard library and parsed with it. The section element replaces the `---` separator. The build renders every page, parses it back, and refuses any page whose parts do not come back equal in type, text, speaker and number, or whose text holds a character XML 1.0 cannot hold, naming it. Precedent: XML elements named for each part, as HTML names its semantic elements. First principles: the writer emits which part it is writing in the same tokens as the text, so it learns each part's job, and readers of its output get the structure without guessing. Measured: 0 round-trip differences on 20,000 random pages (docs/agents/20261212-copy-parts/roundtrip-prototype.py), about 8.7 extra tokens per part.
