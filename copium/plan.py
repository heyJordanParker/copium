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
SECTION_FIELDS = {"block", "goal", "points", "tone", "words"}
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


def plan_key(version_id, model, prompt_version=PROMPT_VERSION):
    return (version_id, model, prompt_version)


def held_keys(plans_path):
    if not plans_path.exists():
        return set()
    rows = [json.loads(line) for line in plans_path.read_text().splitlines()]
    return {plan_key(r["versionId"], r["model"], r["promptVersion"]) for r in rows}


def page_blocks(record):
    return sorted(usable_blocks(record), key=lambda b: b["position"])


def render_prompt(template, record):
    swipe = "\n\n".join(f"[section {b['id']}, {b['type']}]\n{b['text']}" for b in sorted(record["blocks"], key=lambda b: b["position"]))
    values = {"format": record["format"], "swipe": swipe, "block_ids": json.dumps([b["id"] for b in page_blocks(record)])}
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


def parse_section(section):
    if set(section) != SECTION_FIELDS:
        raise ValueError(f"section fields are {sorted(section)}")
    if not all(is_text(section[f]) for f in ("goal", "tone")):
        raise ValueError("plan text fields must be non-empty strings")
    if not isinstance(section["points"], list) or not section["points"] or not all(is_text(p) for p in section["points"]):
        raise ValueError("plan points must be a non-empty list of strings")
    if type(section["words"]) is not int or section["words"] <= 0:
        raise ValueError("plan words must be a positive whole number")


def parse_plan(answer, record):
    written = first_json_object(answer)
    piece, sections = written["piece"], written["sections"]
    if set(written) != {"piece", "sections"} or set(piece) != PIECE_FIELDS:
        raise ValueError(f"plan fields are {sorted(written)} and piece fields are {sorted(piece)}")
    if not all(is_text(piece[f]) for f in PIECE_FIELDS):
        raise ValueError("plan text fields must be non-empty strings")
    blocks = page_blocks(record)
    if not isinstance(sections, list) or [s.get("block") if isinstance(s, dict) else None for s in sections] != [b["id"] for b in blocks]:
        raise ValueError(f"sections must list the blocks {[b['id'] for b in blocks]}, each once, in that order")
    for section in sections:
        parse_section(section)
    return {
        "piece": {"format": record["format"], "audience": piece["audience"], "awareness": record["tags"]["awareness"], "offer": piece["offer"], "angle": piece["angle"]},
        "sections": [{"block": b["id"], "type": b["type"], "parts": [part["type"] for part in b["parts"]], "goal": s["goal"], "points": s["points"], "tone": s["tone"], "words": s["words"]} for b, s in zip(blocks, sections)],
    }


def pending_pages(records, held, model, limit=None, fmt=None, swipes=None):
    pending = [
        record for record in records
        if (fmt is None or record["format"] == fmt) and (swipes is None or record["swipeId"] in swipes)
        and page_blocks(record) and plan_key(record["versionId"], model) not in held
    ]
    return pending[:limit]


async def plan_pages(pages, client, model, plans_path):
    template = PROMPT_TEMPLATE
    gate = asyncio.Semaphore(IN_FLIGHT)

    async def ask(messages):
        async with gate:
            reply = await client.chat.completions.create(model=model, messages=messages, response_format={"type": "json_object"})
        return reply.choices[0].message.content

    async def plan_one(record):
        messages = [{"role": "user", "content": render_prompt(template, record)}]
        for attempt in range(ATTEMPTS):
            answer = await ask(messages)
            try:
                plan = parse_plan(answer, record)
                break
            except PLAN_ERRORS as error:
                problem = str(error)
                messages += [
                    {"role": "assistant", "content": answer},
                    {"role": "user", "content": f"That answer is not a valid plan: {problem}. Answer again with the one JSON object in the shape asked for, and nothing else."},
                ]
        else:
            print(f"swipe {record['swipeId']} version {record['versionId']}: {problem}", file=sys.stderr)
            return (record["versionId"], problem)
        row = {"versionId": record["versionId"], "model": model, "promptVersion": PROMPT_VERSION, "swipeId": record["swipeId"], "plan": plan}
        with plans_path.open("a") as plans:
            plans.write(json.dumps(row, ensure_ascii=False) + "\n")

    results = await asyncio.gather(*(plan_one(r) for r in pages))
    return [failure for failure in results if failure is not None]


def plan(records, data_dir, limit=None, fmt=None, client=None, swipes=None):
    model = os.environ["COPIUM_PLANNER_MODEL"]
    client = client or AsyncOpenAI(base_url=os.environ["COPIUM_PLANNER_URL"], api_key=os.environ["COPIUM_PLANNER_KEY"])
    plans_path = Path(data_dir) / "plans.jsonl"
    plans_path.parent.mkdir(parents=True, exist_ok=True)
    pages = pending_pages(records, held_keys(plans_path), model, limit, fmt, swipes)
    failures = asyncio.run(plan_pages(pages, client, model, plans_path))
    return len(pages) - len(failures), failures
