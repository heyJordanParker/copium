# Report: one lossless rendering of a page's parts

`copium/render.py` now holds `render_page` and `parse_page`, copied from the round-trip prototype. The planner's input and the training completion both use `render_page`. The build refuses any block that does not round-trip, and `star_rows` now reads only parts that are not testimonials.

## Changes

- copium/render.py (new):
  - `render_part` and `render_page` copy the prototype: one `<section type=...>` per block, one blank line apart, and one element per part named for its type. `number` and `by` become attributes only when set, using `escape` and `quoteattr`. `number` is passed through `str()`, because constructor's number may be an int.
  - `parse_page` parses inside `<page>` with ElementTree.
  - `comparable` gives a block's type and its parts' type, text, by and number, with number as a string.
  - `round_trip_problem(block)` returns `xml_illegal` for a character XML 1.0 cannot hold (C0 controls other than tab and newline, surrogates, U+FFFE and U+FFFF). It returns `round_trip` when the parsed block differs or does not parse, and `None` otherwise.
- copium/filters.py:
  - `block_problems` adds the round-trip check after `no_parts`.
  - `star_rows` reads only parts that are not testimonials (Queue item 1).
- copium/build.py:
  - The completion is `render_page(kept)`.
  - A refusal reads `swipe S version V block B: xml_illegal` or `...: round_trip`.
  - No `---` refusal or separator remained from the earlier brief, so none had to be removed.
- copium/plan.py: the planner input is `render_page` of the page's kept blocks.
- prompts/reverse_plan.md (v3):
  - It explains the markup.
  - It ends with `The section ids, in the order of the sections above: [ids]`, because section elements carry no id.
  - The planner does not list parts.
- prompts/writer_system.md: the answer is the page in this markup, with one section element per section in the plan's order and one element per part, named for its type. Numbered bullets get a `number` attribute and quoted speakers a `by` attribute, and `&`, `<` and `>` are escaped.
- copium/drafts.py: unchanged. It already keeps the draft text as written. copium/review.py is unchanged (Queue item 2).
- tests:
  - test_render.py (new):
    - The prototype's 11-part example, loaded from the prototype file without running its loop, renders identically and parses back to the prototype's own `strip`.
    - Each of the 11 types is one element.
    - Text and attributes are escaped.
    - `number` and `by` appear only when set.
    - Sections are one blank line apart.
    - 2,000 random pages give 0 differences, both by parse and by `round_trip_problem`.
    - `\x01` is named `xml_illegal` and `\r` is named `round_trip`.
  - test_build:
    - A page with `\x01` exits 1 with `swipe 1 version 10 block 1002: xml_illegal`.
    - A lead holding a starred testimonial part builds its tagged completion.
    - The existing page tests now expect `render_page` completions.
  - The every-section count test now keeps block 19002, a testimonials block whose star row sits in a testimonial part, so `star_rows` is 0 there.
  - test_filters: a starred testimonial part keeps its block.
  - test_plan:
    - The prompt holds `render_page` of the kept blocks and not a dropped block's text.
    - The plan version is v3.
- README.md and ARCHITECTURE.md: the markup, the round-trip refusal, and star rows read per part.

## Evidence

- `uv run pytest`: 148 passed.
- On /tmp/copium-verify/part-rendering-before, the tree before the change:
  - test_render.py and test_build.py fail to import `copium.render`.
  - test_filters.py fails `test_a_star_row_inside_a_testimonial_part_keeps_its_block`.
- `uv run python -I docs/agents/20261212-copy-parts/roundtrip-prototype.py`: `random pages 20000 round-trip differences 0`.

## Findings

- `star_rows` now reads exactly the parts `type_mismatch` reads, a non-testimonial part holding a star row. `type_mismatch` runs first, so `star_rows` can no longer fire, and it counts 0 in every build. It can be deleted with its `dropped` key.
- The build names every block that fails the round trip, not only the first block per page.
- Each swept page's plans must be redone at v3. The planner prompt changed, and plans are keyed by prompt version.
