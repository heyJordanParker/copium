# Review page

Jordan opens one page of 20 held-out sections. Each card shows the plan the writer got, the real section, and the writer's draft. He marks the draft Good or Bad with a reason, and each save lands in `marks.jsonl` as data for the next round.

## Sub-features

- `review-cards` shows 20 cards, each with the plan's fields, the real section, and the draft, line breaks kept.
- `review-mark` saves a Good or Bad mark with its reason and counts it in the header.
- `review-remark` changes a saved mark, and the newest line wins.
- `review-reload` shows every saved mark after a reload.
- `review-unpicked` refuses Save until Good or Bad is picked.

## How to get to it (user POV)

- Run `uv run copium review sales-v1 --adapter outputs/<round>` and open `http://localhost:8000`.

## Driving it with agent-browser

Preconditions:

- The page runs from `$run/data` on port 8765, per SKILL.md's Launch.
- `.claude/skills/verify/doctor.sh 8765` prints `N of 20 marked`, where N counts the marks Jordan had already saved when the dataset was copied. The steps below assume 0. With marks present, each count below rises from N, and `marks.jsonl` gains 3 lines.

- **Open.** Run `agent-browser open http://127.0.0.1:8765` and `agent-browser snapshot -i`. The header reads `0 of 20 marked`, and the snapshot shows 20 `Good`, 20 `Bad`, and 20 `Save` buttons.
- **Unpicked.** Click the first card's `Save` without picking. The card says `Pick Good or Bad first`, and `marks.jsonl` does not exist.
- **Mark Good.** On the first card, click `Good`, fill `Why` with `Keeps the plan's tone`, and click `Save`. The card says `Saved Good at <time>`, and the header reads `1 of 20 marked`.
- **Mark Bad.** On the second card, click `Bad`, fill `Why` with `Stops mid-sentence`, and click `Save`. The header reads `2 of 20 marked`.
- **Remark.** On the first card, click `Bad` and `Save`. The header still reads `2 of 20 marked`, and the card shows Bad.
- **Reload.** Run `agent-browser reload` and `agent-browser screenshot "$run/review.png"`. Both cards show their marks and reasons.
- **Marks file.** Run `wc -l "$run/data/datasets/sales-v1/marks.jsonl"`. It shows 3 lines, each with `versionId`, `blockId`, `adapter`, `prompt`, `completion`, `label`, `reason`, and `markedAt`. The last line for the first card has `label` false.

## Gotchas

- The page reads `dpo/held_out.jsonl` once at start. Restart it after a new round writes drafts.
- With fewer than 20 drafts, the header counts the drafts it has, such as `0 of 3 marked` after a smoke round.
- The screenshot shows swipe text, so it stays under `$run`.
