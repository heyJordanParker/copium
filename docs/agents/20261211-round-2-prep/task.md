Story:
Jordan marks 20 drafts per round. Round 2 must show him round 2's drafts with no marks on them. Today a second round on the same dataset would draft nothing new, write its adapter over round 1's, and open a page that reads 20 of 20 marked with round 1's labels.

Business:
Every round is named, and everything a round writes carries that name: its adapter folder, its drafts, and the marks on them. Round 1 keeps its existing adapter path, `outputs/qwen3.5-9b-sft-lora`, as its name, because Jordan may be marking its page right now and his marks carry that path. Nothing rents a GPU in this Task, and nothing changes `data/datasets/sales-v1/marks.jsonl`.

Decision: scripts/cloud_sft.sh takes a required `--run <name>`, and the adapter lives at `outputs/<name>`.
Precedent: Hugging Face Trainer and the alignment-handbook, where each training run names its own `output_dir`.
First principles: one adapter folder per round keeps every round's adapter and lets each draft and mark point at the adapter that made it.

Decision: each DPO pair records its `adapter`, a section counts as drafted only for that adapter, and the review page serves only the pairs and marks of the adapter it is given.
Precedent: TRL's preference datasets, extended with the provenance the marks already carry.
First principles: the page's sample and count must belong to one round, or Jordan re-reads old work.

Read these designs first. They are the briefs:
* docs/designs/20261211-sft-one-epoch.md
* docs/designs/20261211-review-marks-per-adapter.md, including both problems in its warning

Goal:
```text
recipes/qwen3.5-9b/sft/config_lora.yaml   ~ num_train_epochs: 1
copium/drafts.py      ~ preference_pair() records "adapter"; draft_split() holds (adapter, versionId, blockId); drafts() takes the adapter path
copium/review.py      ~ marks(dataset, adapter) keeps only that adapter's lines; app() samples only that adapter's pairs
copium/cli.py         ~ review --adapter is required, as drafts --adapter is
scripts/cloud_sft.sh  ~ --run <name> required; trains with --output_dir outputs/<name>; copies outputs/<name> back
scripts/remote_sft.sh ~ drafts with --adapter outputs/$RUN
pyproject.toml        ~ pytest addopts "-rf", so a failed run names its tests
README.md, .claude/skills/verify/**, .claude/skills/round/SKILL.md   name --run and the required --adapter
```

One-time migration, run once and then deleted: every line of `data/datasets/sales-v1/dpo/held_out.jsonl` gains `"adapter": "outputs/qwen3.5-9b-sft-lora"`. Copy the file to `/tmp/copium-held_out-before-migration.jsonl` first. Leave marks.jsonl alone: its lines already carry that adapter.

Verification:
- `uv run pytest` passes, including:
  - `test_page_shows_only_the_marks_of_the_adapter_it_serves`: two adapters' pairs and marks in one dataset, and the page for each shows only its own.
  - a drafts test: drafting the same split with a second adapter drafts every section again and leaves the first adapter's pairs in place.
  - the recipe test pins `num_train_epochs == 1`.
  - the fake-host test asserts `--run r2` trains into `outputs/r2` and copies `outputs/r2` back.
- After the migration, `python3 -c "import json; rows=[json.loads(l) for l in open('data/datasets/sales-v1/dpo/held_out.jsonl')]; print(len(rows), {r['adapter'] for r in rows})"` prints `206 {'outputs/qwen3.5-9b-sft-lora'}`.
- `uv run copium review sales-v1 --adapter outputs/qwen3.5-9b-sft-lora --port 8766` serves the same 20 cards as the page on port 8000, with the same marked count. Check it with curl, then stop it by its process id. Never stop or restart the page on port 8000.
- Never edit scripts/cloud_sft.sh while a round runs. `vastai show instances` lists 0 now, and no round starts during this Task.

Architecture:
* docs/designs/20261211-sft-one-epoch.md, docs/designs/20261211-review-marks-per-adapter.md, the briefs
* copium/drafts.py, copium/review.py, copium/cli.py, the drafting and review path
* scripts/cloud_sft.sh, scripts/remote_sft.sh, the cloud round
* tests/test_drafts.py, tests/test_review.py, tests/test_recipes.py, tests/test_cloud_sft.py, the tests you extend

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
