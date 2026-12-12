---
name: verify
description: Prove copium works the way Jordan uses it, from the Mac pre-flight through a rented Vast.ai training round to the review page where he scores the writer's drafts. Use before calling any copium change done, and to prove a training round before reporting it.
---

# Verify copium

copium's User is Jordan. He runs a training round on a rented GPU, then opens the review page and scores the writer's drafts. Read [features/README.md](features/README.md), then follow the feature file for the Capability your change reaches.

## Facts

- Swipe text is other people's copy. Every Evidence file that shows a section goes under `/tmp/copium-verify/<run id>/`, never in the repository.
- A cloud round spends real money from a fixed Vast.ai credit. Run it only when the change reaches the cloud path, and smoke it first.
- A stopped Vast instance still bills for storage. A round is finished only when `vastai show instances` lists none.
- Two review pages run side by side on separate `--data` copies and ports. Never drive Jordan's own page on port 8000, and never answer in his `data/` folder.

## Launch

Copy the dataset into a disposable data folder, then serve the review page from it:

```sh
run=/tmp/copium-verify/$(date +%Y%m%d-%H%M%S)
mkdir -p "$run/data/datasets"
cp -R data/datasets/sales-v1 "$run/data/datasets/"
uv run copium --data "$run/data" review sales-v1 --adapter outputs/qwen3.5-9b-sft-lora --port 8765 > "$run/review.log" 2>&1 &
echo $! > "$run/review.pid"
```

The page is ready when `$run/review.log` prints `reviewing sales-v1 at http://localhost:8765`. It needs `data/datasets/sales-v1/dpo/held_out.jsonl`, which a cloud round writes.

## Doctor

Run `.claude/skills/verify/doctor.sh [port]`. It prints the Vast credit, the count of Vast instances, and the review page's `N of M pages scored` header. Drive only when the header answers and the instance count is what your run expects.

## Drive

- Review page: headless agent-browser, by the radios `1` to `7`, `worse`, `about the same`, `better`, the checkboxes `ignores the plan` and `makes things up`, and the buttons `Submit page` and `Submit section N`. [features/review.md](features/review.md) has the steps.
- Cloud round: `scripts/cloud_sft.sh <dataset> --run <name>`, in the background, with its output in `$run/cloud.log`. [features/cloud-round.md](features/cloud-round.md) has the steps.
- Mac pre-flight: a random-weight Qwen3.5 model. [features/preflight.md](features/preflight.md) has the steps.

## Evidence

Capture each action and the state it leaves. An answer is proven by the page after a reload and by its row in `reviews.jsonl`. A cloud round is proven by its log, the adapter folder on the Mac, the drafted lines, `vastai show instances` listing none, and the credit before and after.

## Cleanup

```sh
kill "$(cat "$run/review.pid")"
```

After any cloud run, success or failure, confirm `vastai show instances` lists none. Destroy any left with `vastai destroy instance <id>`. Leave `$run` in place as the Evidence.
