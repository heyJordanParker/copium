import json
from pathlib import Path

from copium.plan import usable_blocks
from copium.split import split_of

SYSTEM_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "writer_system.md"
SPLITS = ("train", "held_out")


def writer_system_prompt():
    return SYSTEM_PROMPT_PATH.read_text().strip()


def writer_messages(plan, text=None):
    messages = [
        {"role": "system", "content": writer_system_prompt()},
        {"role": "user", "content": json.dumps(plan, ensure_ascii=False)},
    ]
    if text is not None:
        messages.append({"role": "assistant", "content": text})
    return messages


def latest_plans(plans_path):
    plans = {}
    for line in Path(plans_path).read_text().splitlines():
        row = json.loads(line)
        plans[(row["versionId"], row["blockId"])] = row["plan"]
    return plans


def sft_examples(records, plans):
    for record in records:
        for block in usable_blocks(record):
            plan = plans.get((record["versionId"], block["id"]))
            if plan is not None:
                yield split_of(record["swipeId"]), {
                    "swipeId": record["swipeId"],
                    "versionId": record["versionId"],
                    "blockId": block["id"],
                    "messages": writer_messages(plan, block["text"]),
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


def build(snapshot, records, data_dir, name):
    dataset = Path(data_dir) / "datasets" / name
    if dataset.exists():
        raise FileExistsError(f"{dataset} already exists; a dataset is never rebuilt in place")
    plans = latest_plans(Path(data_dir) / "plans.jsonl")
    counts = write_split_files(dataset / "sft", sft_examples(records, plans))
    (dataset / "dataset.json").write_text(json.dumps({"snapshot": str(snapshot), "sft": counts}, indent=2) + "\n")
    return dataset, counts
