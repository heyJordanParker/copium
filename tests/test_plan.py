import json

import pytest

from copium import plan
from copium.render import render_page
from tests.fake_planner import FakePlanner, asked_blocks, page_answer, written_plan
from tests.fixtures import block, part, record


@pytest.fixture
def planner(monkeypatch):
    with FakePlanner() as fake:
        monkeypatch.setenv("COPIUM_PLANNER_URL", fake.url)
        monkeypatch.setenv("COPIUM_PLANNER_MODEL", "invented-model")
        monkeypatch.setenv("COPIUM_PLANNER_KEY", "invented-key")
        yield fake


def plans_in(data_dir):
    return [json.loads(line) for line in (data_dir / "plans.jsonl").read_text().splitlines()]


def test_plan_writes_one_validated_page_plan_per_page_with_usable_sections(planner, tmp_path):
    records = [record(1), record(2, flags=["duplicate"]), record(3, blocks=[block(3003, 2, "close"), block(3001, 0, words=19), block(3002, 1, no_fit="menu"), block(3004, 3, "offer")])]
    planned, failures = plan.plan(records, tmp_path)
    rows = plans_in(tmp_path)
    assert (planned, failures) == (2, [])
    assert sorted(r["versionId"] for r in rows) == [10, 30]
    assert len(planner.requests) == 2
    page = next(r for r in rows if r["versionId"] == 30)
    assert (page["model"], page["promptVersion"], page["swipeId"]) == ("invented-model", "v3", 3)
    assert "blockId" not in page
    assert page["plan"] == {
        "piece": {"format": "sales_page", "audience": "tired otter keepers", "awareness": "problem_aware", "offer": "a lantern subscription", "angle": "light brings otters home"},
        "sections": [
            {"block": 3003, "type": "close", "parts": ["body_copy"], "goal": "make the reader picture a calm harbor", "points": ["otters wander", "lanterns guide them"], "tone": "warm", "words": 42},
            {"block": 3004, "type": "offer", "parts": ["body_copy"], "goal": "make the reader picture a calm harbor", "points": ["otters wander", "lanterns guide them"], "tone": "warm", "words": 42},
        ],
    }


def test_the_prompt_carries_the_whole_page_and_lists_the_sections_to_plan_in_order(planner, tmp_path):
    swipe = record(1, blocks=[block(1002, 1, "offer"), block(1001, 0), block(1003, 2, words=12)])
    plan.plan([swipe], tmp_path)
    messages = planner.requests[0]["messages"]
    prompt = messages[0]["content"]
    assert render_page([swipe["blocks"][1], swipe["blocks"][0]]) in prompt
    assert swipe["blocks"][2]["text"] not in prompt
    assert asked_blocks(messages) == [1001, 1002]
    assert "{{" not in prompt
    assert not prompt.startswith("---")
    assert planner.requests[0]["model"] == "invented-model"


def test_plan_keeps_at_most_two_calls_in_flight(planner, tmp_path):
    plan.plan([record(i) for i in range(1, 6)], tmp_path)
    assert len(planner.requests) == 5
    assert planner.most_in_flight == 2


def test_a_second_run_skips_held_pages_and_resumes(planner, tmp_path):
    records = [record(i) for i in range(1, 4)]
    plan.plan(records, tmp_path, limit=2)
    plan.plan(records, tmp_path)
    plan.plan(records, tmp_path)
    assert len(planner.requests) == 3
    assert sorted(r["versionId"] for r in plans_in(tmp_path)) == [10, 20, 30]


def test_another_model_plans_the_same_page_again(planner, tmp_path, monkeypatch):
    plan.plan([record(1)], tmp_path)
    monkeypatch.setenv("COPIUM_PLANNER_MODEL", "other-model")
    plan.plan([record(1)], tmp_path)
    assert [r["model"] for r in plans_in(tmp_path)] == ["invented-model", "other-model"]


def test_format_filter_plans_only_that_format(planner, tmp_path):
    plan.plan([record(1), record(2, fmt="email")], tmp_path, fmt="email")
    assert {r["swipeId"] for r in plans_in(tmp_path)} == {2}


def use_planner(monkeypatch, fake):
    monkeypatch.setenv("COPIUM_PLANNER_URL", fake.url)
    monkeypatch.setenv("COPIUM_PLANNER_MODEL", "invented-model")
    monkeypatch.setenv("COPIUM_PLANNER_KEY", "invented-key")


VALID = json.dumps(written_plan())
SWAPPED = json.dumps({"piece": written_plan()["sections"][0], "sections": [written_plan()["piece"]]})
MISSING = json.dumps(written_plan([1001]))
REORDERED = json.dumps(written_plan([1002, 1001]))
TWICE = json.dumps(written_plan([1001, 1001, 1002]))


@pytest.mark.parametrize("answer", [
    "Here is the plan:\n" + VALID,
    VALID + "\n\nThis plan keeps the otters in focus.",
    "```json\n" + VALID + "\n```",
])
def test_the_first_json_object_in_the_answer_is_the_plan(tmp_path, monkeypatch, answer):
    with FakePlanner(answer=lambda messages: answer) as fake:
        use_planner(monkeypatch, fake)
        assert plan.plan([record(1)], tmp_path) == (1, [])
    assert len(fake.requests) == 1
    assert plans_in(tmp_path)[0]["plan"]["sections"][0]["goal"] == written_plan()["sections"][0]["goal"]


@pytest.mark.parametrize("bad, reason", [
    ('{"piece": {"audience": "a" "offer": "b"}}', "Expecting ',' delimiter"),
    (SWAPPED, "piece fields are"),
    (MISSING, "sections must list the blocks [1001, 1002]"),
    (REORDERED, "sections must list the blocks [1001, 1002]"),
    (TWICE, "sections must list the blocks [1001, 1002]"),
    (json.dumps(written_plan(words="many")), "plan words must be a positive whole number"),
])
def test_a_bad_answer_is_asked_once_more_with_the_error(tmp_path, monkeypatch, bad, reason):
    with FakePlanner(answer=lambda messages: bad if len(messages) == 1 else VALID) as fake:
        use_planner(monkeypatch, fake)
        assert plan.plan([record(1)], tmp_path) == (1, [])
    first, retry = fake.requests
    assert retry["messages"][:2] == [first["messages"][0], {"role": "assistant", "content": bad}]
    assert retry["messages"][2]["role"] == "user"
    assert reason in retry["messages"][2]["content"]
    assert len(plans_in(tmp_path)) == 1


@pytest.mark.parametrize("answer", [
    "not json",
    json.dumps({"piece": {}, "sections": []}),
    SWAPPED,
    MISSING,
    json.dumps({**written_plan(), "sections": [{**s, "points": []} for s in written_plan()["sections"]]}),
])
def test_an_answer_still_invalid_after_one_retry_is_reported_and_left_unheld(tmp_path, monkeypatch, answer):
    with FakePlanner(answer=lambda messages: answer) as fake:
        use_planner(monkeypatch, fake)
        planned, failures = plan.plan([record(1), record(2)], tmp_path)
    assert planned == 0
    assert [v for v, _ in failures] == [10, 20]
    assert len(fake.requests) == 4
    assert not (tmp_path / "plans.jsonl").exists() or plans_in(tmp_path) == []


def test_failures_keep_the_order_of_the_pages_given_when_answers_arrive_out_of_order(tmp_path, monkeypatch):
    with FakePlanner(answer=lambda messages: "not json", hold=("sections above: [1001, 1002]", "sections above: [2001, 2002]", plan.ATTEMPTS)) as fake:
        use_planner(monkeypatch, fake)
        planned, failures = plan.plan([record(1), record(2)], tmp_path)
    assert planned == 0
    assert [v for v, _ in failures] == [10, 20]


def test_copium_plan_reads_a_snapshot(planner, tmp_path, capsys):
    from copium.cli import main
    from copium.constructor import write_snapshot
    from datetime import datetime, timezone
    snapshot = write_snapshot(tmp_path, [record(1), record(2)], "http://invented", datetime(2026, 12, 11, tzinfo=timezone.utc))
    main(["--data", str(tmp_path), "plan", str(snapshot), "--limit", "1"])
    assert capsys.readouterr().out == "planned 1 pages, 0 failed\n"
    assert len(plans_in(tmp_path)) == 1


def test_plan_with_a_swipe_list_plans_only_listed_swipes(planner, tmp_path, capsys):
    from copium.cli import main
    from copium.constructor import write_snapshot
    from datetime import datetime, timezone
    snapshot = write_snapshot(tmp_path, [record(1), record(2), record(3)], "http://invented", datetime(2026, 12, 11, tzinfo=timezone.utc))
    listed = tmp_path / "passing.json"
    listed.write_text(json.dumps(["1", 3]))
    main(["--data", str(tmp_path), "plan", str(snapshot), "--swipes", str(listed)])
    assert capsys.readouterr().out == "planned 2 pages, 0 failed\n"
    assert sorted(r["swipeId"] for r in plans_in(tmp_path)) == [1, 3]
    assert len(planner.requests) == 2


def test_each_plan_section_copies_its_blocks_part_types_from_the_data(planner, tmp_path):
    swipe = record(1, blocks=[block(1001, 0, "lead", parts=[part("Bright lanterns for otters", "headline"), part("Lanterns that never go dark and guide every sleepy otter home across the quiet harbor tonight", "bullet", number=1), part("The otters came home before the tide turned", "testimonial", by="Mara")])])
    plan.plan([swipe], tmp_path)
    assert plans_in(tmp_path)[0]["plan"]["sections"][0]["parts"] == ["headline", "bullet", "testimonial"]
