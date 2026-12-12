# Review page 2: plain words, copy as copy, links, real length

Done. `uv run pytest` → 128 passed.

## What changed in copium/review.py

- **Plain words.** The header names the round from the adapter folder, so `outputs/round-2` shows as `Round 2`. The tab title is `Round 2 review`. The dataset name, adapter path and swipe id no longer show. The plan shows `Audience`, `Awareness` (as words), `Offer` and `Angle`, and leaves out `format`. Each section reads like `Section 2: Call to action. Goal: ... Points: ... Parts: Call to action. Tone: plain. About 5 words.`
- **Copy as copy, from parts (queue change 18167).** `parts_html(parts)` renders a list of `{type, text, by, number}` parts by type:
  - pre-head
  - headline as `h1`
  - deck
  - subhead as `h2`
  - body copy
  - bullets grouped into a numbered `ol` (or `ul` without numbers)
  - testimonial as a quote with the speaker in a footer under it
  - pull quote
  - caption
  - call to action, bold in a set-apart box
  - P.S.

  All text is HTML-escaped. markdown-it-py is not used and is not a dependency.
- **Where the original's parts come from.** The original column takes its parts from the record block whose letters and digits match the section text (`block_letters`). That match does not depend on how the build renders a block. Records come from the snapshot named in `dataset.json`, looked up under `<data>/snapshots/`.
- **What shows without parts.** A section with no matching block shows as body-copy paragraphs. The draft column does the same until `copium.render.parse_page` lands. Then the `text_parts(draft[i])` call in `card_html` becomes `parse_page`.
- **Links (queue change 18179).** The card title is the record's `title`, or else the host of its `sourceUrl`. The brand shown under it is the record's `site`. `Original page` links to `sourceUrl`, and `Swipe and screenshot` links to `url`. Each one is left out while the record lacks it.

The forms, saving, `reviews.jsonl` and the header report did not change.

## Evidence

- `uv run pytest tests/test_review.py` → 20 passed. The same tests run against the review.py from before this change → 4 failed, all four new tests:
  - `test_parts_render_as_a_page_by_type`: all 11 part types, plus escaping.
  - `test_original_renders_from_the_record_block_parts_with_plain_labels`
  - `test_card_shows_title_brand_and_links_from_the_record`: also covers the host fallback.
  - `test_served_page_shows_no_machine_text`: strips the tags and the script from the page, then finds none of `first`, `outputs/round-2`, `round-2`, `1001`, `sales_page`, `call_to_action`, `problem_aware`.
- Long page: an invented 3,569-word page of 10 sections, each holding every part type, served with `uv run copium --data /tmp/copium-verify/review2-long/data review long --adapter outputs/round-2 --port 8766`. Its visible text holds none of `sales_page`, `round-2`, `9100` (`agent-browser eval` → false).
  - [1-top.png](1-top.png): the header `Round 2`, the title `The Harbor Lantern`, the site `Harbor Light Co`, both links, the plain-label plan, and section 1.
  - [2-middle.png](2-middle.png): section 6, where the original shows the headline, deck, subhead, numbered list, testimonial with its speaker, pull quote, caption, call-to-action box and P.S.
  - [3-page-form.png](3-page-form.png): the last section and the page form.

## Open

- The draft column shows Markdown marks (`#`, `>`, `**`) as plain text until the builder's `copium.render.parse_page` lands. The screenshots show this.
- `copium/render.py` was in the tree while I worked, then it was gone. review.py does not import it.
- The real swept page (about 2026-12-14) still needs the same three screenshots, saved under `data/`.
