import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QUEUE = ROOT / ".claude" / "loop" / "queue.md"
DATASETS = ROOT / "data" / "datasets"
STAGES = ("intake", "triage", "build", "verify", "ship")
SPEND_FLOOR = 3.0
STALL_MINUTES = 30


def run(command):
    try:
        return json.loads(subprocess.run(command, capture_output=True, text=True, timeout=40, check=True).stdout)
    except (subprocess.SubprocessError, json.JSONDecodeError) as error:
        return error


def minutes_since(stamp):
    return int((datetime.now(UTC) - datetime.fromisoformat(stamp.replace("Z", "+00:00"))).total_seconds() // 60)


def lanes(text):
    return [(m["lane"], m["session"], "(running)" in m["next"].partition("next:")[2]) for m in re.finditer(r"^- (?P<lane>[\w-]+): session (?P<session>[0-9a-f-]+)(?P<next>.*)$", text, re.M)]


def stage_counts(text):
    counts = dict.fromkeys(STAGES, 0)
    for stage in re.findall(r"^- stage: (\w+)", text, re.M):
        if stage in counts:
            counts[stage] += 1
    return counts


def adapters(dataset):
    return sorted({json.loads(line)["adapter"] for line in (dataset / "dpo" / "held_out.jsonl").read_text().splitlines()})


def review_report(dataset, adapter):
    command = ["uv", "run", "--project", str(ROOT), "copium", "--data", str(dataset.parents[1]), "review", dataset.name, "--adapter", adapter, "--report"]
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=40, check=True).stdout.strip()
    except subprocess.SubprocessError as error:
        return f"unreadable: {error}"


def main():
    text = Path(sys.argv[1] if len(sys.argv) > 1 else QUEUE).read_text()
    with ThreadPoolExecutor() as pool:
        instances = pool.submit(run, ["vastai", "show", "instances", "--raw"])
        user = pool.submit(run, ["vastai", "show", "user", "--raw"])
        sessions = pool.submit(run, ["cmod", "sessions", "list", "--running", "--json"])
    instances, user, sessions = instances.result(), user.result(), sessions.result()
    act = []

    print("LANES:")
    running = {s["id"]: s for s in sessions} if isinstance(sessions, list) else {}
    for lane, session, busy in lanes(text):
        entry = next((s for key, s in running.items() if key.startswith(session)), None)
        status = (entry or {}).get("process", {}).get("status")
        if entry is None or status != "running" or not busy:
            line = f"idle {minutes_since(entry['lastAt']) if entry else '?'} min"
            if re.search(rf"^- lane: {re.escape(lane)}\n- stage: build", text, re.M):
                act.append(f"lane {lane} is idle with a brief in build: hand it the batch")
        elif minutes_since(entry["lastAt"]) >= STALL_MINUTES:
            line = f"stalled {minutes_since(entry['lastAt'])} min"
            act.append(f"lane {lane} stalled")
        else:
            line = "running"
        print(f"  {lane}  {session}  {line}")

    counts = stage_counts(text)
    print("STAGES: " + "  ".join(f"{stage} {counts[stage]}" for stage in STAGES))

    print("REVIEW:")
    for dataset in sorted(p for p in DATASETS.iterdir() if (p / "dpo" / "held_out.jsonl").exists()):
        for adapter in adapters(dataset):
            line = review_report(dataset, adapter)
            print(f"  {dataset.name}  {adapter}  {line}")
            scored = re.match(r"(\d+) of (\d+) pages scored", line)
            if scored and scored[1] == scored[2] != "0" and re.search(rf"^## Round \d+ .*{re.escape(dataset.name)}.*\n(?:- .*\n)*- stage: intake", text, re.M):
                act.append(f"{dataset.name} {adapter} has every page scored: triage its round")

    print("VAST:")
    if isinstance(instances, Exception) or isinstance(user, Exception):
        print(f"  unreadable: {instances if isinstance(instances, Exception) else user}")
        act.append("vastai unreadable")
    else:
        print(f"  credit ${user['credit']:.2f}, instances {len(instances)}")
        for instance in instances:
            print(f"  instance {instance['id']} {instance.get('actual_status')} ${instance.get('dph_total', 0):.2f}/h")
        if instances and not re.search(r"^- stage: ship", text, re.M):
            act.append("an instance bills with no round shipping: destroy it with vastai destroy instance <id> -y")
        if user["credit"] < SPEND_FLOOR:
            act.append(f"credit below ${SPEND_FLOOR:.0f}: no cloud round")

    print("RED: " + ("; ".join(re.findall(r"^- red: (.+)", text, re.M)) or "none"))
    print("ACT FIRST: " + ("; ".join(act) or "nothing"))


if __name__ == "__main__":
    main()
