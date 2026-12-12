import json
import os
import sys
from pathlib import Path

from copium.calibrate import calibration_path, copy_strength, passing_rho
from copium.filters import QUALITY_REASONS, REASONS, dirty_sections, drop_reason
from copium.render import render_page
from copium.plan import PROMPT_VERSION, read_swipes, word_count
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
            plans[row["versionId"]] = row["plan"]
    return plans


def writer_plan(plan, blocks):
    return {"piece": plan["piece"], "sections": [{**{k: v for k, v in section.items() if k != "block"}, "parts": [part["type"] for part in block["parts"]], "words": word_count(block["text"])} for section, block in zip(plan["sections"], blocks)]}


def build_drop_reason(record, block, formats, min_score, swipes):
    if swipes is not None and record["format"] in formats and record["swipeId"] not in swipes:
        return "not_in_swipes"
    reason = drop_reason(record, block)
    if reason is None and record["format"] not in formats:
        return "other_format"
    if reason is None and min_score is not None and record["format"] == "sales_page" and split_of(record["swipeId"]) == "train":
        score = copy_strength(record)
        if score is None:
            return "unscored"
        if score < min_score:
            return "below_min_score"
    return reason


def sft_examples(records, plans, formats, excluded, min_score=None, swipes=None):
    for record in records:
        blocks = sorted(record["blocks"], key=lambda b: b["position"])
        reasons = {b["id"]: build_drop_reason(record, b, formats, min_score, swipes) for b in blocks}
        kept = [b for b in blocks if reasons[b["id"]] is None]
        plan = plans.get(record["versionId"])
        if kept and (plan is None or [s["block"] for s in plan["sections"]] != [b["id"] for b in kept]):
            reasons.update(dict.fromkeys((b["id"] for b in kept), "no_plan"))
            kept = []
        for block in blocks:
            if reasons[block["id"]] is not None:
                excluded.append({"swipeId": record["swipeId"], "versionId": record["versionId"], "blockId": block["id"], "format": record["format"], "type": block["type"], "reason": reasons[block["id"]]})
        if kept:
            yield split_of(record["swipeId"]), len(kept), {
                "swipeId": record["swipeId"],
                "versionId": record["versionId"],
                "prompt": writer_prompt(writer_plan(plan, kept)),
                "completion": [{"role": "assistant", "content": render_page(kept)}],
            }


def kept_sections(records, formats, swipes):
    for record in records:
        if record["format"] in formats and (swipes is None or record["swipeId"] in swipes):
            for block in sorted(record["blocks"], key=lambda b: b["position"]):
                if drop_reason(record, block) is None:
                    yield record, block


def refuse_dirty(records, formats, swipes):
    dirty = dirty_sections(kept_sections(records, formats, swipes))
    for record, block, index, check in dirty:
        part = "" if index is None else f" part {index}"
        print(f"swipe {record['swipeId']} version {record['versionId']} block {block['id']}{part}: {check}", file=sys.stderr)
    if dirty:
        sys.exit(1)


def write_split_files(folder, examples):
    folder.mkdir(parents=True)
    files = {side: (folder / f"{side}.jsonl").open("w") for side in SPLITS}
    counts = {**dict.fromkeys(SPLITS, 0), "sections": 0}
    for side, sections, example in examples:
        files[side].write(json.dumps(example, ensure_ascii=False) + "\n")
        counts[side] += 1
        counts["sections"] += sections
    for file in files.values():
        file.close()
    return counts


def constructor_report(name, snapshot, excluded):
    swipes = {}
    for row in excluded:
        if row["reason"] in QUALITY_REASONS:
            swipes.setdefault(row["swipeId"], {}).setdefault(row["reason"], []).append(row["blockId"])
    lines = [f"# constructor report: {name} from {snapshot}", ""]
    for swipe_id, reasons in sorted(swipes.items()):
        parts = [f"{reason} {len(ids)} ({'block' if len(ids) == 1 else 'blocks'} {', '.join(map(str, sorted(ids)))})" for reason, ids in sorted(reasons.items(), key=lambda item: QUALITY_REASONS.index(item[0]))]
        lines.append(f"- swipe {swipe_id}: {'; '.join(parts)}")
    return "\n".join(lines) + "\n"


def build(snapshot, records, data_dir, name, formats, planner_model=None, min_score=None, swipes_file=None):
    planner_model = planner_model or os.environ["COPIUM_PLANNER_MODEL"]
    dataset = Path(data_dir) / "datasets" / name
    if dataset.exists():
        raise FileExistsError(f"{dataset} already exists; a dataset is never rebuilt in place")
    rho = None if min_score is None else passing_rho(calibration_path(data_dir, snapshot), records)
    swipes = None if swipes_file is None else read_swipes(swipes_file)
    refuse_dirty(records, formats, swipes)
    plans = planner_plans(Path(data_dir) / "plans.jsonl", planner_model)
    excluded = []
    counts = write_split_files(dataset / "sft", sft_examples(records, plans, formats, excluded, min_score, swipes))
    dropped = dict.fromkeys((*REASONS[:2], "other_format", *(() if swipes is None else ("not_in_swipes",)), *REASONS[2:], *(() if min_score is None else ("unscored", "below_min_score")), "no_plan"), 0)
    for row in excluded:
        dropped[row["reason"]] += 1
    counts = {"total": counts["sections"] + len(excluded), **counts, "dropped": dropped}
    manifest = {"snapshot": str(snapshot), "plannerModel": planner_model, "promptVersion": PROMPT_VERSION, "formats": list(formats), **({} if min_score is None else {"minScore": min_score, "rho": rho}), **({} if swipes is None else {"swipesFile": Path(swipes_file).name, "swipesCount": len(swipes)}), "sft": counts}
    (dataset / "dataset.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (dataset / "excluded.jsonl").write_text("".join(json.dumps(row) + "\n" for row in excluded))
    (dataset / "constructor-report.md").write_text(constructor_report(name, snapshot, excluded))
    return dataset, counts
