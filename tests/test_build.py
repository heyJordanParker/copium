import json
from datetime import datetime, timezone

import pytest

from copium.cli import main
from copium.constructor import write_snapshot
from copium.split import split_of
from tests.fake_planner import written_plan
from tests.fixtures import block, record, sentence

NO_DROPS = dict.fromkeys(["flagged_swipe", "no_fit", "other_format", "under_20_words", "pipe_for_i", "type_mismatch", "star_rows", "ui_lines", "no_plan"], 0)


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
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first", "--format", "sales_page", "--planner-model", "invented-model"])
    sft = tmp_path / "datasets" / "first" / "sft"
    train, held_out = read(sft / "train.jsonl"), read(sft / "held_out.jsonl")
    assert (split_of(1), split_of(19)) == ("train", "held_out")
    assert [e["blockId"] for e in train] == [1001, 1002]
    assert [e["blockId"] for e in held_out] == [19001, 19002]
    example = train[0]
    assert [m["role"] for m in example["prompt"]] == ["system", "user"]
    assert example["prompt"][0]["content"].startswith("You are a direct-response copywriter.")
    text = swipes[0]["blocks"][0]["text"]
    assert example["completion"] == [{"role": "assistant", "content": text}]
    plan = json.loads(example["prompt"][1]["content"])
    assert plan["piece"] == rows[0]["plan"]["piece"]
    assert plan["section"] == {**rows[0]["plan"]["section"], "words": len(text.split())}
    assert plan["section"]["words"] == 30 != rows[0]["plan"]["section"]["words"]
    assert json.loads((tmp_path / "datasets" / "first" / "dataset.json").read_text()) == {"snapshot": str(snapshot), "plannerModel": "invented-model", "promptVersion": "v1", "formats": ["sales_page"], "sft": {"total": 8, "train": 2, "held_out": 2, "dropped": {**NO_DROPS, "flagged_swipe": 2, "no_fit": 1, "under_20_words": 1}}}
    assert capsys.readouterr().out.endswith(": 2 train, 2 held_out, 4 dropped, see dataset.json\n")


def test_build_uses_only_the_given_planner_models_plans_at_the_current_prompt_version(tmp_path, capsys, monkeypatch):
    swipe = record(1)
    old_version = {**plan_row(swipe, 1002, angle="old prompt"), "promptVersion": "v0"}
    rows = [plan_row(swipe, 1001, angle="mine"), plan_row(swipe, 1001, model="other", angle="other model"), old_version]
    snapshot = setup_data(tmp_path, [swipe], rows)
    monkeypatch.setenv("COPIUM_PLANNER_MODEL", "invented-model")
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first", "--format", "sales_page"])
    train = read(tmp_path / "datasets" / "first" / "sft" / "train.jsonl")
    assert [e["blockId"] for e in train] == [1001]
    assert json.loads(train[0]["prompt"][1]["content"])["piece"]["angle"] == "mine"
    assert capsys.readouterr().out.endswith(": 1 train, 0 held_out, 1 dropped, see dataset.json\n")


def test_a_dataset_is_never_rebuilt_in_place(tmp_path):
    snapshot = setup_data(tmp_path, [record(1)], [])
    args = ["--data", str(tmp_path), "build", str(snapshot), "--name", "first", "--format", "sales_page", "--planner-model", "invented-model"]
    main(args)
    with pytest.raises(FileExistsError):
        main(args)


def noisy(block_id, position, text, block_type="hook"):
    return {**block(block_id, position, block_type), "text": f"{sentence(24, block_id)}\n{text}"}


def test_build_counts_every_section_once_under_train_held_out_or_one_reason(tmp_path):
    swipes = [
        record(1, blocks=[block(1001, 0), noisy(1002, 1, "| guide the otters home."), noisy(1003, 2, "★★★★★", "faq"), block(1004, 3, words=12)]),
        record(19, blocks=[block(19001, 0), noisy(19002, 1, "4.9 ★★★★★", "testimonials"), noisy(19003, 2, "✓\nOne\n✓\nTwo\n✓")]),
        record(2, blocks=[block(2001, 0), block(2002, 1), block(2003, 2, no_fit="menu")]),
        record(3, flags=["duplicate"]),
        record(4, fmt="homepage"),
    ]
    rows = [plan_row(s, b["id"]) for s in swipes for b in s["blocks"] if b["id"] != 2002]
    snapshot = setup_data(tmp_path, swipes, rows)
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first", "--format", "sales_page", "--planner-model", "invented-model"])
    dataset = tmp_path / "datasets" / "first"
    sft = json.loads((dataset / "dataset.json").read_text())["sft"]
    manifest = json.loads((snapshot / "manifest.json").read_text())
    assert sft["dropped"] == {"flagged_swipe": 2, "no_fit": 1, "other_format": 2, "under_20_words": 1, "pipe_for_i": 1, "type_mismatch": 1, "star_rows": 1, "ui_lines": 1, "no_plan": 1}
    assert sft["total"] == sft["train"] + sft["held_out"] + sum(sft["dropped"].values()) == manifest["blockCount"] == 14
    excluded = read(dataset / "excluded.jsonl")
    assert len(excluded) == sum(sft["dropped"].values())
    assert {tuple(row) for row in excluded} == {("swipeId", "versionId", "blockId", "format", "type", "reason")}
    assert {"swipeId": 1, "versionId": 10, "blockId": 1003, "format": "sales_page", "type": "faq", "reason": "type_mismatch"} in excluded
    assert (dataset / "constructor-report.md").read_text() == (
        f"# constructor report: first from {snapshot}\n\n"
        "- swipe 1: pipe_for_i 1 (block 1002); type_mismatch 1 (block 1003)\n"
        "- swipe 19: star_rows 1 (block 19002); ui_lines 1 (block 19003)\n"
    )


def test_build_without_a_format_is_a_usage_error_and_writes_nothing(tmp_path, capsys):
    snapshot = setup_data(tmp_path, [record(1)], [])
    with pytest.raises(SystemExit) as exit:
        main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first", "--planner-model", "invented-model"])
    assert exit.value.code == 2
    assert "--format" in capsys.readouterr().err
    assert not (tmp_path / "datasets" / "first").exists()


def strength(swipe, score):
    return {**swipe, "tags": {**swipe["tags"], "copy_strength": score}}


def ranked_calibration(tmp_path, snapshot, ranks):
    path = tmp_path / "calibration" / f"{snapshot.name}.jsonl"
    path.parent.mkdir()
    path.write_text("".join(json.dumps({"versionId": version_id, "swipeId": version_id // 10, "url": "https://example.test", "rank": rank}) + "\n" for version_id, rank in ranks))
    return path


def min_score_build(tmp_path, swipes, ranks=None, name="scored"):
    snapshot = setup_data(tmp_path, swipes, [plan_row(s, b["id"]) for s in swipes for b in s["blocks"]])
    if ranks is not None:
        ranked_calibration(tmp_path, snapshot, ranks)
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", name, "--format", "sales_page", "--planner-model", "invented-model", "--min-score", "3"])
    return tmp_path / "datasets" / name


def test_min_score_drops_weak_and_unscored_swipes_from_train_and_keeps_held_out(tmp_path):
    assert [split_of(i) for i in (1, 2, 4, 19)] == ["train", "train", "train", "held_out"]
    swipes = [strength(record(1), 4), strength(record(2), 2), record(4), strength(record(19), 1)]
    dataset = min_score_build(tmp_path, swipes, ranks=[(10, 1), (20, 2), (190, 3)])
    assert [e["swipeId"] for e in read(dataset / "sft" / "train.jsonl")] == [1, 1]
    assert [e["swipeId"] for e in read(dataset / "sft" / "held_out.jsonl")] == [19, 19]
    manifest = json.loads((dataset / "dataset.json").read_text())
    assert manifest["minScore"] == 3
    assert manifest["rho"] == pytest.approx(1.0)
    assert manifest["sft"]["dropped"] == {**NO_DROPS, "unscored": 2, "below_min_score": 2}
    assert list(manifest["sft"]["dropped"])[-3:] == ["unscored", "below_min_score", "no_plan"]


def test_min_score_refuses_without_a_calibration_file(tmp_path):
    with pytest.raises(SystemExit) as exit:
        min_score_build(tmp_path, [strength(record(1), 4)])
    assert "calibration" in str(exit.value.code) and ".jsonl" in str(exit.value.code)
    assert not (tmp_path / "datasets" / "scored").exists()


@pytest.mark.parametrize(("ranks", "message"), [([(10, 1), (20, None)], "needs every rank filled"), ([(10, 2), (20, 1)], "gives -1.00")])
def test_min_score_refuses_an_unranked_or_failing_calibration(tmp_path, ranks, message):
    with pytest.raises(SystemExit) as exit:
        min_score_build(tmp_path, [strength(record(1), 4), strength(record(2), 2)], ranks=ranks)
    assert message in str(exit.value.code)
    assert not (tmp_path / "datasets" / "scored").exists()


def test_build_with_a_swipe_list_keeps_listed_swipes_and_drops_the_rest_as_not_in_swipes(tmp_path):
    swipes = [record(1), record(19), record(2, blocks=[block(2001, 0), block(2002, 1)]), record(3, flags=["duplicate"]), record(4, fmt="homepage")]
    snapshot = setup_data(tmp_path, swipes, [plan_row(s, b["id"]) for s in swipes for b in s["blocks"]])
    listed = tmp_path / "census-passing.json"
    listed.write_text(json.dumps([1, "19", 4]))
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "listed", "--format", "sales_page", "--planner-model", "invented-model", "--swipes", str(listed)])
    dataset = tmp_path / "datasets" / "listed"
    manifest = json.loads((dataset / "dataset.json").read_text())
    assert (manifest["swipesFile"], manifest["swipesCount"]) == ("census-passing.json", 3)
    sft = manifest["sft"]
    assert (sft["train"], sft["held_out"]) == (2, 2)
    assert sft["dropped"] == {**NO_DROPS, "other_format": 2, "not_in_swipes": 4}
    assert list(sft["dropped"])[:4] == ["flagged_swipe", "no_fit", "other_format", "not_in_swipes"]
    assert sft["total"] == sft["train"] + sft["held_out"] + sum(sft["dropped"].values()) == json.loads((snapshot / "manifest.json").read_text())["blockCount"] == 10
    assert len(read(dataset / "excluded.jsonl")) == 6
    assert "not_in_swipes" not in (dataset / "constructor-report.md").read_text()


def test_build_without_a_swipe_list_records_no_list(tmp_path):
    snapshot = setup_data(tmp_path, [record(1)], [])
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "first", "--format", "sales_page", "--planner-model", "invented-model"])
    manifest = json.loads((tmp_path / "datasets" / "first" / "dataset.json").read_text())
    assert "swipesFile" not in manifest and "not_in_swipes" not in manifest["sft"]["dropped"]


def test_a_section_printed_twice_on_its_page_builds_as_two_examples(tmp_path):
    swipe = record(1, blocks=[block(1001, 0), block(1002, 1, "offer"), {**block(1003, 2, "offer"), "text": block(1002, 1, "offer")["text"]}])
    snapshot = setup_data(tmp_path, [swipe], [plan_row(swipe, b["id"]) for b in swipe["blocks"]])
    main(["--data", str(tmp_path), "build", str(snapshot), "--name", "twice", "--format", "sales_page", "--planner-model", "invented-model"])
    train = read(tmp_path / "datasets" / "twice" / "sft" / "train.jsonl")
    assert [e["blockId"] for e in train] == [1001, 1002, 1003]
    assert train[1]["completion"] == train[2]["completion"]


def test_a_build_with_a_non_english_body_section_exits_1_names_it_and_writes_nothing(tmp_path, capsys):
    from tests.fixtures import spanish
    swipes = [
        record(1, blocks=[block(1001, 0), {**block(1003, 2, "body"), "text": spanish(30)}, {**block(1004, 3, "testimonials"), "text": spanish(31)}]),
        record(2),
    ]
    snapshot = setup_data(tmp_path, swipes, [plan_row(s, b["id"]) for s in swipes for b in s["blocks"]])
    with pytest.raises(SystemExit) as exit:
        main(["--data", str(tmp_path), "build", str(snapshot), "--name", "dirty", "--format", "sales_page", "--planner-model", "invented-model"])
    assert exit.value.code == 1
    assert capsys.readouterr().err == "swipe 1 version 10 block 1003: not_english\n"
    assert not (tmp_path / "datasets").exists()
