import json
from datetime import datetime, timezone

import pytest

from copium.cli import main
from copium.constructor import write_snapshot
from copium.split import split_of
from tests.fake_planner import written_plan
from tests.fixtures import block, record


def plan_row(swipe, block_id, model="invented-model", angle="light brings otters home"):
    plan = written_plan()
    plan = {"piece": {**plan["piece"], "format": swipe["format"], "awareness": "problem_aware", "angle": angle}, "section": {**plan["section"], "type": "hook"}}
    return {"versionId": swipe["versionId"], "blockId": block_id, "model": model, "promptVersion": "v1", "swipeId": swipe["swipeId"], "plan": plan}


def setup_data(tmp_path, records, rows):
    snapshot = write_snapshot(tmp_path, records, "http://invented", datetime(2026, 12, 11, tzinfo=timezone.utc))
    (tmp_path / "plans.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return snapshot


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_build_writes_plan_in_section_out_examples_by_split(tmp_path, capsys):
    swipes = [record(1), record(19), record(2, flags=["duplicate"]), record(3, blocks=[block(3001, 0, words=19), block(3002, 1, no_fit="menu")])]
    rows = [plan_row(s, b["id"]) for s in swipes for b in s["blocks"]]
    snapshot = setup_data(tmp_path, swipes, rows)
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first"])
    sft = tmp_path / "datasets" / "first" / "sft"
    train, held_out = read(sft / "train.jsonl"), read(sft / "held_out.jsonl")
    assert (split_of(1), split_of(19)) == ("train", "held_out")
    assert [e["blockId"] for e in train] == [1001, 1002]
    assert [e["blockId"] for e in held_out] == [19001, 19002]
    example = train[0]
    assert [m["role"] for m in example["messages"]] == ["system", "user", "assistant"]
    assert example["messages"][0]["content"].startswith("You are a direct-response copywriter.")
    assert json.loads(example["messages"][1]["content"]) == rows[0]["plan"]
    assert example["messages"][2]["content"] == swipes[0]["blocks"][0]["text"]
    assert json.loads((tmp_path / "datasets" / "first" / "dataset.json").read_text()) == {"snapshot": str(snapshot), "sft": {"train": 2, "held_out": 2}}
    assert capsys.readouterr().out.endswith(": 2 train, 2 held_out\n")


def test_sections_without_a_plan_are_left_out_and_the_latest_plan_wins(tmp_path):
    swipe = record(1)
    snapshot = setup_data(tmp_path, [swipe], [plan_row(swipe, 1001, angle="old"), plan_row(swipe, 1001, model="other", angle="new")])
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first"])
    train = read(tmp_path / "datasets" / "first" / "sft" / "train.jsonl")
    assert len(train) == 1
    assert json.loads(train[0]["messages"][1]["content"])["piece"]["angle"] == "new"


def test_a_dataset_is_never_rebuilt_in_place(tmp_path):
    snapshot = setup_data(tmp_path, [record(1)], [])
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first"])
    with pytest.raises(FileExistsError):
        main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first"])
