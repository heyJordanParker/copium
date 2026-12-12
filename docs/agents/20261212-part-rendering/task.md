Story:
The writer must learn which copy part it is writing, and Jordan's review must show each part as a reader sees it. Both need one lossless rendering of a page's parts.

Business:
Read the last amendment of docs/designs/20261212-copy-parts.md. jarvis approved it (18169). Decided:
- `copium/render.py` holds `render_page(blocks)` and `parse_page(text)`, copying docs/agents/20261212-copy-parts/roundtrip-prototype.py: one `<section type="...">` per kept block in position order, one element per part named for its type, `number` and `by` as attributes only when set, `xml.sax.saxutils.escape` and `quoteattr`, parsed with `xml.etree.ElementTree` inside a `<page>` root. Sections are separated by one blank line.
- The planner's input and the training completion both use `render_page`. The writer system prompt says the answer is the page in this markup, one element per part, inside one section element per section, in the plan's order.
- The build renders every page, parses it back and refuses any page whose parsed parts differ from the record's parts in type, text, `by` or `number`, or whose text holds a character XML 1.0 cannot hold, naming swipe, version and the first differing block. The `---` refusal and separator, if any landed, go.
- `copium/drafts.py` keeps the draft text as written; `parse_page` is the review's way to read it, and a draft that does not parse is shown as plain text with a note.
Never put swipe text in a test or a fixture. Nothing rents a GPU.

Goal:
copium/
├── render.py   <- added: render_page, parse_page
├── build.py    <- completion from render_page; the round-trip refusal
└── plan.py     <- planner input from render_page
prompts/reverse_plan.md, prompts/writer_system.md <- the markup
tests/test_render.py <- added: all 11 part types, escaping, attributes only when set, a property test of 2,000 random pages with 0 differences
tests/test_build.py  <- a page with an XML-illegal character exits 1 naming it; a valid page builds its tagged completion

Verification:
- `uv run pytest` passes; each new test fails on the code before your change.
- `uv run python -I docs/agents/20261212-copy-parts/roundtrip-prototype.py` still prints 0 differences, and tests/test_render.py renders its 11-part example identically to the prototype.

Architecture:
* docs/designs/20261212-copy-parts.md, the decision
* docs/agents/20261212-copy-parts/roundtrip-prototype.py, the measured prototype to copy
* copium/build.py, copium/plan.py, copium/drafts.py, the pipeline
* prompts/reverse_plan.md, prompts/writer_system.md, the prompts
* tests/test_build.py, tests/fixtures.py, the tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
- From the copy-parts report: `star_rows` still reads block text, so a rated quote inside a lead drops the block, against the design. Make `star_rows` read only non-testimonial parts, with a test that a lead holding a starred testimonial part builds.
- copium/review.py is the review lane's file. Leave it alone; it switches to `parse_page` in its own brief after this lands.
