Story:
constructor's sweep splits every block into ordered copy parts and moves bullet numbers and testimonial speakers out of the text. The planner and the build must read that shape so round 2 trains on the swept library without waiting on copium.

Business:
Read docs/designs/20261212-copy-parts.md. jarvis approved it (18070). It is decided:
- One rendering of a block, used by the planner's input, the training completion and the review page: CommonMark Markdown, so the copy carries the structure a reader sees (jarvis 18150). Parts in array order, separated by a blank line, except consecutive bullets, which sit on consecutive lines. By part type:
  - headline: `# <text>`; deck and subhead: `## <text>`
  - pre_head, body_copy, ps: the text as paragraphs
  - bullet: `<number>. <text>` when `number` is set, else `- <text>`
  - testimonial: every line prefixed `> `, then `> — <by>` when `by` is set; pull_quote: every line prefixed `> `
  - caption: `*<text>*`; call_to_action: `**<text>**`
  Part text is backslash-escaped so it renders literally: every `\`, `` ` ``, `*`, `_`, `[`, `]`, `#`, `>`, `!`, `<`, and a line-leading `-`, `+`, `=` or `<digits>.`/`<digits>)`. A test renders each part type with markdown-it-py (already in uv.lock) and checks the visible text equals the part text.
- A page is its kept blocks in `position` order, separated by a line holding only `---` (docs/designs/20261212-review-page.md, Sections in the draft). The writer system prompt says sections are separated by a `---` line. No section on snapshot 2026-12-12T154116Z holds a `---` line.
- Each section in the page plan gains `parts`, the ordered part types copied from the data; the planner never writes it. The planner prompt shows each part's type beside its line. The prompt version rises.
- not_english runs per part: lid.176 English under 0.18 on any part whose type is not `testimonial` refuses the build, naming swipe, version, block and part index. The `testimonials` block-type exemption goes.
- type_mismatch drops a block when a non-testimonial part holds a star row.
- A kept block without `parts` refuses the build, naming it.
- A kept block whose rendering holds a line of only `---` refuses the build, naming swipe, version and block, so the separator never collides with copy (jarvis 18084).
- The other capture filters keep reading block `text`.
The shape is constructor's (18056): block `parts` is a list of `{type, text, by, number, tags}`; part types pre_head, headline, deck, subhead, body_copy, bullet, testimonial, pull_quote, caption, call_to_action, ps; block `text` equals the parts' texts joined with "\n". No swept snapshot exists yet, so tests use invented fixture records in that shape. Never put swipe text in a test or a fixture. Nothing rents a GPU.

Goal:
copium/
├── filters.py   <- not_english and type_mismatch per part; refuses blocks without parts
├── build.py     <- page completion from the one rendering, sections separated by `---`
├── plan.py      <- planner input from the one rendering with part types; plan sections carry `parts` from the data
└── render.py    <- added only if the rendering needs one home both build and plan import
prompts/
├── reverse_plan.md   <- next version: part-labelled page, plan without `parts`
└── writer_system.md  <- write each section in its parts, sections separated by `---`
tests/                <- fixtures in the swept shape; rendering, per-part checks, refusal of a block without parts
README.md, ARCHITECTURE.md <- the parts shape and the rendering

Verification:
- `uv run pytest` passes; each new test fails on the code before your change.
- A test builds an invented swept page holding a numbered bullet, a testimonial with a speaker, and a Spanish testimonial part inside a lead block: the completion prints `1. <bullet>`, prints the quote as `> ` lines with `> — <speaker>` after it, prints the headline as `# `, separates sections with `---`, and the build does not refuse.
- A test with a Spanish body_copy part exits 1 naming swipe, version, block and part index.
- A test with a block lacking `parts` exits 1 naming it.
- A test with a body_copy part holding a line of only `---` exits 1 naming its block.

Architecture:
* docs/designs/20261212-copy-parts.md, docs/designs/20261212-review-page.md, the decisions
* copium/filters.py, copium/build.py, copium/plan.py, the pipeline
* prompts/reverse_plan.md, prompts/writer_system.md, the prompts
* tests/fixtures.py, tests/test_filters.py, tests/test_build.py, tests/test_plan.py, tests/fake_planner.py, the tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
GOAL INVALIDATED: the page rendering is now CommonMark Markdown, as the Business section says (jarvis 18150: Jordan judges copy as a reader sees it). Everything else in the brief stands.
