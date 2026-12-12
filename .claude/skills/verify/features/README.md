# copium verification map

This folder is the source for verifying what Jordan does with copium. Read this index, then use the matching feature file as the recipe.

## Baseline preconditions

- `uv sync` has run in the repository.
- `data/datasets/sales-v1/sft/{train,held_out}.jsonl` exist.
- `vastai show user` answers, and `.claude/skills/verify/doctor.sh` prints the credit.
- Every run works in its own `/tmp/copium-verify/<run id>/` folder and its own port.

## Driving conventions

- Start each recipe from the baseline unless its preconditions say otherwise.
- Drive the page by the accessible names of its buttons and textarea.
- Treat every command as literal.
- Never mark in the repository's `data/` folder.

## Proof and skip reporting

- Capture the action and the state it leaves, not only the final screen.
- Page proof is a screenshot after a reload and the matching `reviews.jsonl` rows.
- Command proof is the command, its output, and its exit code.
- Cloud proof includes the Vast credit before and after, and `vastai show instances` listing none at the end.
- Report a path you could not reach with the command tried and the unmet precondition.

## Feature entry contract

Each feature file has an H1 title, one paragraph on what Jordan sees, then the H2s `Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`, and `Gotchas`.

## Features

- [Cloud round](./cloud-round.md) trains the writer on a rented RTX PRO 6000, copies the adapter and the held-out drafts back, and destroys the instance. This is the Critical Path.
- [Review page](./review.md) shows each held-out page's draft beside the original, section by section, and saves page and section answers to `reviews.jsonl`.
- [Mac pre-flight](./preflight.md) trains and drafts with a random-weight Qwen3.5 on the Mac, so loading, chat template, and adapter bugs fail before money is spent.
