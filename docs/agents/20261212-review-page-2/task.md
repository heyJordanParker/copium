Story:
Jordan scores each held-out page by reading it as a reader would. The first review page works, but it shows machine text and flat lines, so Jordan would read data instead of copy.

Business:
jarvis reviewed the first page (18150): the forms, saving and the header report stay as they are. Four fixes, decided:
1. Plain words only. The header names the round from the adapter's folder name, as words ("round-2" shows as "Round 2"). Each card is headed by the page's title and brand. Plan fields are labeled in plain English: "Audience", "Offer", "Angle", and per section "Section 3: Call to action. Goal: ask once. Tone: plain. About 6 words." Block and part type names print as words ("call_to_action" as "Call to action"). No "fixture", no adapter path, no swipe id, no "sales_page" anywhere a reader sees.
2. Copy renders as copy. Drafts and originals are CommonMark Markdown (docs/designs/20261212-copy-parts.md, amendment): render both columns with markdown-it-py with raw HTML off, so headlines are headings, bullets are numbered lists, testimonials are quotes with the speaker under them, and the call to action is bold and set apart. Style headings, lists, quotes and the call to action so they read like a page, in the existing look.
3. Each card links to the original page (the record's `sourceUrl`) and to the swipe's page with its screenshot on swipes.parkerlabs.co. Title, brand and the screenshot link come from dataset.records fields constructor is adding; read their names from the record, and while a record lacks one, the card shows the swipe's `sourceUrl` host as its title and omits what is missing.
4. Prove it at real length. Render one real page with its original in both columns, and take screenshots of the top, a middle section and the page form at the bottom. The real page comes from a swept record the orchestrator names in the Queue; until it lands, prove on an invented fixture page of at least 3,000 words in Markdown with every part type. Screenshots of real swipe text stay under data/, never in docs/; the invented ones go beside report.md.
Never put swipe text in a test or a fixture. No paid spend.

Goal:
copium/review.py       <- plain labels, Markdown rendering, links, round name, card title and brand
tests/test_review.py   <- labels, rendered headings, lists and quotes, links, no machine text in the served page
.claude/skills/verify/features/review.md <- how to drive and check it

Verification:
- `uv run pytest tests/test_review.py` passes; each new test fails on the code before your change.
- A test fetches the served page for a fixture and finds none of: the fixture's dataset name, the adapter path, a swipe id, `sales_page`, an underscore in any type name.
- Screenshots with headless agent-browser of the top, a middle section and the page form of a page of at least 3,000 words, saved beside report.md (invented) or under data/ (real).

Architecture:
* docs/designs/20261212-review-page.md, docs/designs/20261212-copy-parts.md, the decisions
* copium/review.py, tests/test_review.py, the page and its tests
* .claude/skills/verify/features/review.md, how the page is driven

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
