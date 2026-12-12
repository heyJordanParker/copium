# Review page reads both columns with parse_page

Done. `uv run pytest -q` → 149 passed.

## What changed in copium/review.py

- `sections(text)` returns `(sections, parsed)`. It runs `copium.render.parse_page` and accepts the result only when every top-level element is a `<section>` with a `type`.
- A page that fails to parse, or holds no sections, becomes one section of body-copy paragraphs, split on blank lines, with `parsed` false.
- Both columns render `parts_html(section["parts"])`: the draft from `rejected`, the original from `chosen`.
- `letters`, `block_letters` and `original_parts` are deleted. The record is still read, but only for `title`, `site`, `url` and `sourceUrl`.
- A draft that does not parse shows the note "This draft is not in the page format." It then counts as one section that can be scored. The section-count note shows only for drafts that parse.
- A section answer's stored `draft` and `original` are that section's part markup, made with `render_page([section])`. A page answer still stores the whole text.
- The `---` separator is gone from the review page.

## Tests (tests/test_review.py)

- The fixtures are now tagged pages built with `render_page`, with invented text.
- `test_both_columns_render_their_part_markup_with_plain_labels`: in both columns, the tagged pages render the headline, a numbered list and a testimonial with its speaker, and show no note.
- `test_a_draft_not_in_the_page_format_shows_as_paragraphs_with_a_note`: an unclosed tag shows the note and the escaped paragraphs. Section 0 can be scored, and section 1 is refused.
- These two new tests and 3 rewritten tests fail against the review page from before this change (5 failed, 17 passed).

## Evidence

The invented page has 3,540 words in 10 sections, each section holding every part type. Its original and its draft are both in part markup. It was served with `uv run copium --data /tmp/copium-verify/review3-long/data review long --adapter outputs/round-2 --port 8768` and captured with headless agent-browser. The page text does not contain "not in the page format".

Screenshots:

- [1-top.png](1-top.png): the header, the card heading, the plan and section 1, with both columns rendered.
- [2-middle.png](2-middle.png): section 6. Both columns show the pre-head, headline, deck, subhead, numbered list, testimonial with speaker, pull quote and caption.
- [3-page-form.png](3-page-form.png): the last section and the page form.
