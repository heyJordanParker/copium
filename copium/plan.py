import asyncio
import json
import os
import sys
from pathlib import Path

import yaml
from openai import AsyncOpenAI

from copium.filters import drop_reason

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "reverse_plan.md"
IN_FLIGHT = 2
PIECE_FIELDS = {"audience", "offer", "angle"}
SECTION_FIELDS = {"goal", "points", "tone", "words"}
ATTEMPTS = 2
PLAN_ERRORS = (ValueError, KeyError, TypeError, AttributeError)


def read_prompt():
    _, front, body = PROMPT_PATH.read_text().split("---\n", 2)
    return yaml.safe_load(front)["version"], body.lstrip()


PROMPT_VERSION, PROMPT_TEMPLATE = read_prompt()


def word_count(text):
    return len(text.split())


def usable_blocks(record):
    return [b for b in record["blocks"] if drop_reason(record, b) is None]


def read_swipes(path):
    return {int(swipe_id) for swipe_id in json.loads(Path(path).read_text())}


def plan_key(version_id, block_id, model, prompt_version=PROMPT_VERSION):
    return (version_id, block_id, model, prompt_version)


def held_keys(plans_path):
    if not plans_path.exists():
        return set()
    rows = [json.loads(line) for line in plans_path.read_text().splitlines()]
    return {plan_key(r["versionId"], r["blockId"], r["model"], r["promptVersion"]) for r in rows}


def render_prompt(template, record, block):
    swipe = "\n\n".join(f"[section {b['id']}, {b['type']}]\n{b['text']}" for b in sorted(record["blocks"], key=lambda b: b["position"]))
    values = {"format": record["format"], "swipe": swipe, "block_id": str(block["id"]), "block_type": block["type"], "section": block["text"]}
    for name, value in values.items():
        template = template.replace("{{" + name + "}}", value)
    return template


def is_text(value):
    return isinstance(value, str) and value.strip() != ""


def first_json_object(answer):
    start = answer.find("{")
    if start == -1:
        raise ValueError("the answer holds no JSON object")
    return json.JSONDecoder().raw_decode(answer, start)[0]


def parse_plan(answer, record, block):
    written = first_json_object(answer)
    piece, section = written["piece"], written["section"]
    if set(piece) != PIECE_FIELDS or set(section) != SECTION_FIELDS:
        raise ValueError(f"plan fields are {sorted(piece)} and {sorted(section)}")
    if not all(is_text(piece[f]) for f in PIECE_FIELDS) or not all(is_text(section[f]) for f in ("goal", "tone")):
        raise ValueError("plan text fields must be non-empty strings")
    if not isinstance(section["points"], list) or not section["points"] or not all(is_text(p) for p in section["points"]):
        raise ValueError("plan points must be a non-empty list of strings")
    if type(section["words"]) is not int or section["words"] <= 0:
        raise ValueError("plan words must be a positive whole number")
    return {
        "piece": {"format": record["format"], "audience": piece["audience"], "awareness": record["tags"]["awareness"], "offer": piece["offer"], "angle": piece["angle"]},
        "section": {"type": block["type"], "goal": section["goal"], "points": section["points"], "tone": section["tone"], "words": section["words"]},
    }


def pending_sections(records, held, model, limit=None, fmt=None, swipes=None):
    pending = []
    for record in records:
        if fmt is not None and record["format"] != fmt or swipes is not None and record["swipeId"] not in swipes:
            continue
        for block in usable_blocks(record):
            if plan_key(record["versionId"], block["id"], model) in held:
                continue
            pending.append((record, block))
            if limit is not None and len(pending) == limit:
                return pending
    return pending


async def plan_sections(sections, client, model, plans_path):
    template = PROMPT_TEMPLATE
    gate = asyncio.Semaphore(IN_FLIGHT)

    async def ask(messages):
        async with gate:
            reply = await client.chat.completions.create(model=model, messages=messages, response_format={"type": "json_object"})
        return reply.choices[0].message.content

    async def plan_one(record, block):
        messages = [{"role": "user", "content": render_prompt(template, record, block)}]
        for attempt in range(ATTEMPTS):
            answer = await ask(messages)
            try:
                plan = parse_plan(answer, record, block)
                break
            except PLAN_ERRORS as error:
                problem = str(error)
                messages += [
                    {"role": "assistant", "content": answer},
                    {"role": "user", "content": f"That answer is not a valid plan: {problem}. Answer again with the one JSON object in the shape asked for, and nothing else."},
                ]
        else:
            print(f"version {record['versionId']} block {block['id']}: {problem}", file=sys.stderr)
            return (record["versionId"], block["id"], problem)
        row = {"versionId": record["versionId"], "blockId": block["id"], "model": model, "promptVersion": PROMPT_VERSION, "swipeId": record["swipeId"], "plan": plan}
        with plans_path.open("a") as plans:
            plans.write(json.dumps(row, ensure_ascii=False) + "\n")

    results = await asyncio.gather(*(plan_one(r, b) for r, b in sections))
    return [failure for failure in results if failure is not None]


def plan(records, data_dir, limit=None, fmt=None, client=None, swipes=None):
    model = os.environ["COPIUM_PLANNER_MODEL"]
    client = client or AsyncOpenAI(base_url=os.environ["COPIUM_PLANNER_URL"], api_key=os.environ["COPIUM_PLANNER_KEY"])
    plans_path = Path(data_dir) / "plans.jsonl"
    plans_path.parent.mkdir(parents=True, exist_ok=True)
    sections = pending_sections(records, held_keys(plans_path), model, limit, fmt, swipes)
    failures = asyncio.run(plan_sections(sections, client, model, plans_path))
    return len(sections) - len(failures), failures
