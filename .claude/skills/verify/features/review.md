# Review page

Jordan opens one page with a card per held-out page. Each card shows the page plan, then the draft and the original side by side, section by section. He scores the page, and can click a draft section to score that section. Each submit lands in `reviews.jsonl` as data for the next round. The questions live in `QUESTIONS` in `copium/review.py`.

## Sub-features

- `review-cards` shows one card per held-out page, headed by the record's `title` (or the `sourceUrl` host) and `site`, with links `Original page` (`sourceUrl`) and `Swipe and screenshot` (`url`), each omitted while the record lacks it. Below come the plan in plain labels (`Audience`, `Awareness`, `Offer`, `Angle`, and `Section 3: Call to action. Goal: ... About 6 words.`), then the draft section beside the original section.
- `review-copy` renders a section from its parts by type: pre-head, headline as a heading, deck, subhead, body copy, bullets as a numbered list, testimonial as a quote with its speaker under it, pull quote, caption, call to action set apart, P.S. The original's parts come from the record's block whose letters match the section. The draft shows one paragraph per blank-line chunk until `copium.render.parse_page` lands.
- `review-plain` shows no dataset name, adapter path, swipe id, `sales_page` or underscored type name. The header names the round from the adapter folder, `outputs/round-2` as `Round 2`.
- `review-page` saves the page answer: score 1 to 7 and `vs original` are required, the two flags and the comment are optional. `Submit page` stays disabled until the score and the comparison are set.
- `review-section` opens the same form under a draft section when it is clicked, every question optional.
- `review-reload` shows every saved answer after a reload. A second submit for the same page or section replaces the first.
- `review-report` shows `N of M pages scored, mean X, Y% about the same or better, ignores the plan A, makes things up B` in the header, the same line `copium review <dataset> --adapter <adapter> --report` and tick.py's REVIEW line print.
- `review-note` warns on a card when the draft's section count differs from the plan's.

## How to get to it (user POV)

- Run `uv run copium review sales-v1 --adapter outputs/<round>` and open `http://localhost:8000`.

## Driving it with agent-browser

Preconditions:

- The page runs from `$run/data` on port 8765, per SKILL.md's Launch.
- `.claude/skills/verify/doctor.sh 8765` prints `N of M pages scored`. The steps below assume 0 and three held-out pages; with answers present, counts rise from N.

- **Long page.** A fixture page needs a `dataset.json` naming a snapshot under `$run/data/snapshots`, written with `copium.constructor.write_snapshot`, so the card finds its record and the original renders from block parts. Use at least 3,000 invented words with every part type. Screenshot the top, a middle section and the page form.
- **Open.** Run `agent-browser open http://127.0.0.1:8765` and `agent-browser snapshot -i`. Each card shows radios `1` to `7`, `worse`, `about the same`, `better`, checkboxes `ignores the plan` and `makes things up`, the textbox `Comment`, and a disabled `Submit page`.
- **Score the page.** On page 1, click `5`, `about the same`, and `makes things up`. `Submit page` turns enabled. Click it. The page reloads, and the header reads `1 of 3 pages scored, mean 5.0, 100% about the same or better, ignores the plan 0, makes things up 1`.
- **Score a section.** Click page 1's second draft section. A form with `Submit section 2` opens under it. Click `3` and `Submit section 2`. Page 1's top line reads `page scored · 1 of 3 sections scored`.
- **Reload.** Run `agent-browser reload` and `agent-browser screenshot --full "$run/review.png"`. Page 1's `5`, `about the same` and `makes things up` stay checked, and section 2's form holds `3` checked.
- **Reviews file.** Read `$run/data/datasets/<dataset>/reviews.jsonl`. It holds 2 rows: `section` null with `{"score": 5, "vs_original": "about_the_same", "flags": ["makes_things_up"]}`, and `section` 1 with `score` 3. Each has `adapter`, `swipeId`, `versionId`, `plan`, `draft`, `original` and `submittedAt`.

## Gotchas

- The page reads `dpo/held_out.jsonl` once at start. Restart it after a new round writes drafts.
- `section` in `reviews.jsonl` is the 0-based index; the page labels it from 1.
- Draft and original split into sections on lines holding only `---`.
- The screenshot shows swipe text, so it stays under `$run`. Committed Evidence uses an invented fixture dataset.
