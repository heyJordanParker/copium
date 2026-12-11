import json
import os
from pathlib import Path

from copium.plan import PROMPT_VERSION, usable_blocks, word_count
from copium.split import split_of

SYSTEM_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "writer_system.md"
SPLITS = ("train", "held_out")


def writer_system_prompt():
    return SYSTEM_PROMPT_PATH.read_text().strip()


def writer_prompt(plan):
    return [
        {"role": "system", "content": writer_system_prompt()},
        {"role": "user", "content": json.dumps(plan, ensure_ascii=False)},
    ]


def planner_plans(plans_path, planner_model):
    plans = {}
    for line in Path(plans_path).read_text().splitlines():
        row = json.loads(line)
        if row["model"] == planner_model and row["promptVersion"] == PROMPT_VERSION:
            plans[(row["versionId"], row["blockId"])] = row["plan"]
    return plans


def with_real_length(plan, text):
    return {**plan, "section": {**plan["section"], "words": word_count(text)}}


def sft_examples(records, plans, unplanned):
    for record in records:
        for block in usable_blocks(record):
            plan = plans.get((record["versionId"], block["id"]))
            if plan is None:
                unplanned.append((record["versionId"], block["id"]))
                continue
            yield split_of(record["swipeId"]), {
                "swipeId": record["swipeId"],
                "versionId": record["versionId"],
                "blockId": block["id"],
                "prompt": writer_prompt(with_real_length(plan, block["text"])),
                "completion": [{"role": "assistant", "content": block["text"]}],
            }


def write_split_files(folder, examples):
    folder.mkdir(parents=True)
    files = {side: (folder / f"{side}.jsonl").open("w") for side in SPLITS}
    counts = dict.fromkeys(SPLITS, 0)
    for side, example in examples:
        files[side].write(json.dumps(example, ensure_ascii=False) + "\n")
        counts[side] += 1
    for file in files.values():
        file.close()
    return counts


def build(snapshot, records, data_dir, name, planner_model=None):
    planner_model = planner_model or os.environ["COPIUM_PLANNER_MODEL"]
    dataset = Path(data_dir) / "datasets" / name
    if dataset.exists():
        raise FileExistsError(f"{dataset} already exists; a dataset is never rebuilt in place")
    plans = planner_plans(Path(data_dir) / "plans.jsonl", planner_model)
    unplanned = []
    counts = write_split_files(dataset / "sft", sft_examples(records, plans, unplanned))
    counts["unplanned"] = len(unplanned)
    manifest = {"snapshot": str(snapshot), "plannerModel": planner_model, "promptVersion": PROMPT_VERSION, "sft": counts}
    (dataset / "dataset.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return dataset, counts
