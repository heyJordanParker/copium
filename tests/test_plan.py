import json

import pytest

from copium import plan
from tests.fake_planner import FakePlanner, written_plan
from tests.fixtures import block, record


@pytest.fixture
def planner(monkeypatch):
    with FakePlanner() as fake:
        monkeypatch.setenv("COPIUM_PLANNER_URL", fake.url)
        monkeypatch.setenv("COPIUM_PLANNER_MODEL", "invented-model")
        monkeypatch.setenv("COPIUM_PLANNER_KEY", "invented-key")
        yield fake


def plans_in(data_dir):
    return [json.loads(line) for line in (data_dir / "plans.jsonl").read_text().splitlines()]


def test_plan_writes_one_validated_plan_per_eligible_section(planner, tmp_path):
    records = [record(1), record(2, flags=["duplicate"]), record(3, blocks=[block(3001, 0, words=19), block(3002, 1, no_fit="menu"), block(3003, 2, "close")])]
    planned, failures = plan.plan(records, tmp_path)
    rows = plans_in(tmp_path)
    assert (planned, failures) == (3, [])
    assert sorted((r["versionId"], r["blockId"]) for r in rows) == [(10, 1001), (10, 1002), (30, 3003)]
    close = next(r for r in rows if r["blockId"] == 3003)
    assert close["model"] == "invented-model"
    assert close["promptVersion"] == "v1"
    assert close["swipeId"] == 3
    assert close["plan"] == {
        "piece": {"format": "sales_page", "audience": "tired otter keepers", "awareness": "problem_aware", "offer": "a lantern subscription", "angle": "light brings otters home"},
        "section": {"type": "close", "goal": "make the reader picture a calm harbor", "points": ["otters wander", "lanterns guide them"], "tone": "warm", "words": 42},
    }


def test_the_prompt_carries_the_whole_swipe_and_names_the_section(planner, tmp_path):
    swipe = record(1)
    plan.plan([swipe], tmp_path, limit=1)
    prompt = planner.requests[0]["messages"][0]["content"]
    assert swipe["blocks"][0]["text"] in prompt
    assert swipe["blocks"][1]["text"] in prompt
    assert "section 1001, a hook section" in prompt
    assert "{{" not in prompt
    assert not prompt.startswith("---")
    assert planner.requests[0]["model"] == "invented-model"


def test_plan_keeps_at_most_two_calls_in_flight(planner, tmp_path):
    plan.plan([record(i) for i in range(1, 6)], tmp_path)
    assert len(planner.requests) == 10
    assert planner.most_in_flight == 2


def test_a_second_run_skips_held_keys_and_resumes(planner, tmp_path):
    records = [record(i) for i in range(1, 4)]
    plan.plan(records, tmp_path, limit=2)
    plan.plan(records, tmp_path)
    plan.plan(records, tmp_path)
    keys = [(r["versionId"], r["blockId"]) for r in plans_in(tmp_path)]
    assert len(planner.requests) == 6
    assert sorted(keys) == [(10, 1001), (10, 1002), (20, 2001), (20, 2002), (30, 3001), (30, 3002)]


def test_another_model_plans_the_same_sections_again(planner, tmp_path, monkeypatch):
    plan.plan([record(1)], tmp_path)
    monkeypatch.setenv("COPIUM_PLANNER_MODEL", "other-model")
    plan.plan([record(1)], tmp_path)
    assert [r["model"] for r in plans_in(tmp_path)].count("other-model") == 2


def test_format_filter_plans_only_that_format(planner, tmp_path):
    plan.plan([record(1), record(2, fmt="email")], tmp_path, fmt="email")
    assert {r["swipeId"] for r in plans_in(tmp_path)} == {2}


@pytest.mark.parametrize("answer", [
    "not json",
    json.dumps({"piece": {}, "section": {}}),
    json.dumps(written_plan(words="many")),
    json.dumps({**written_plan(), "section": {**written_plan()["section"], "points": []}}),
])
def test_an_invalid_answer_is_reported_and_left_unheld(tmp_path, monkeypatch, answer):
    with FakePlanner(answer=lambda prompt: answer) as fake:
        monkeypatch.setenv("COPIUM_PLANNER_URL", fake.url)
        monkeypatch.setenv("COPIUM_PLANNER_MODEL", "invented-model")
        monkeypatch.setenv("COPIUM_PLANNER_KEY", "invented-key")
        planned, failures = plan.plan([record(1)], tmp_path)
    assert planned == 0
    assert [(v, b) for v, b, _ in failures] == [(10, 1001), (10, 1002)]
    assert not (tmp_path / "plans.jsonl").exists() or plans_in(tmp_path) == []


def test_copium_plan_reads_a_snapshot(planner, tmp_path, capsys):
    from copium.cli import main
    from copium.constructor import write_snapshot
    from datetime import datetime, timezone
    snapshot = write_snapshot(tmp_path, [record(1), record(2)], "http://invented", datetime(2026, 12, 11, tzinfo=timezone.utc))
    main(["--data", str(tmp_path), "plan", str(snapshot), "--limit", "3"])
    assert capsys.readouterr().out == "planned 3 sections, 0 failed\n"
    assert len(plans_in(tmp_path)) == 3
