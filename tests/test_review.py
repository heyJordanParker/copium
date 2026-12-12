import json
import re
from datetime import UTC, datetime

import pytest
from starlette.testclient import TestClient

from copium import review
from copium.build import writer_prompt
from copium.cli import main
from copium.constructor import write_snapshot
from copium.render import render_page

PAGE_PLAN = {
    "piece": {"audience": "tired otter keepers", "offer": "a lantern subscription", "angle": "light brings otters home"},
    "sections": [
        {"goal": "make the reader picture a calm harbor", "points": ["otters wander", "lanterns guide them"], "tone": "warm", "words": 6},
        {"type": "call_to_action", "parts": ["call_to_action"], "goal": "ask for the subscription", "points": ["one lantern a month"], "tone": "plain", "words": 5},
    ],
}
PAGE_ANSWER = {"score": 5, "vs_original": "about_the_same", "flags": ["makes_things_up"], "comment": "close"}


def tagged_page(first, second):
    return render_page([
        {"type": "lead", "parts": [{"type": "body_copy", "text": first}]},
        {"type": "close", "parts": [{"type": "call_to_action", "text": second}]},
    ])


def pair(version_id, adapter="outputs/adapter"):
    return {
        "adapter": adapter,
        "swipeId": version_id + 1000,
        "versionId": version_id,
        "prompt": writer_prompt(PAGE_PLAN),
        "chosen": [{"role": "assistant", "content": tagged_page(f"Real harbor {version_id}.", f"Real ask {version_id}.")}],
        "rejected": [{"role": "assistant", "content": tagged_page(f"Draft harbor {version_id} by {adapter}.", f"Draft ask {version_id}.")}],
    }


def dataset(tmp_path, version_ids, adapters=("outputs/adapter",), records=()):
    folder = tmp_path / "datasets" / "first"
    (folder / "dpo").mkdir(parents=True)
    snapshot = write_snapshot(tmp_path, list(records), "https://example.test/mcp", datetime(2026, 12, 12, tzinfo=UTC))
    (folder / "dataset.json").write_text(json.dumps({"snapshot": f"data/snapshots/{snapshot.name}"}))
    (folder / "dpo" / "held_out.jsonl").write_text("".join(json.dumps(pair(v, adapter)) + "\n" for adapter in adapters for v in version_ids))
    return folder


def rows(folder):
    return [json.loads(line) for line in (folder / "reviews.jsonl").read_text().splitlines()]


def test_page_shows_one_card_per_held_out_page_with_plan_draft_and_original_sections(tmp_path):
    page = TestClient(review.app(dataset(tmp_path, [1, 2, 3]), "outputs/adapter")).get("/").text
    assert page.count('<section class="card') == 3
    assert "tired otter keepers" in page and "ask for the subscription" in page
    assert "<p>Draft harbor 1 by outputs/adapter.</p>" in page and '<p class="cta"><strong>Real ask 1.</strong></p>' in page
    assert "0 of 3 pages scored, mean -, - about the same or better, ignores the plan 0, makes things up 0" in page


@pytest.mark.parametrize("responses", [
    {"vs_original": "better"},
    {"score": 5},
    {"score": 8, "vs_original": "better"},
    {"score": True, "vs_original": "better"},
    {"score": 5, "vs_original": "same"},
    {"score": 5, "vs_original": "better", "flags": ["boring"]},
    {"score": 5, "vs_original": "better", "flags": "makes_things_up"},
    {"score": 5, "vs_original": "better", "comment": 3},
    {"score": 5, "vs_original": "better", "tone": "flat"},
])
def test_page_refuses_a_page_answer_that_breaks_questions(tmp_path, responses):
    folder = dataset(tmp_path, [1])
    client = TestClient(review.app(folder, "outputs/adapter"))
    assert client.post("/reviews", json={"versionId": 1, "section": None, "responses": responses}).status_code == 400
    assert not (folder / "reviews.jsonl").exists()


def test_page_refuses_an_answer_for_a_page_or_section_it_does_not_show(tmp_path):
    folder = dataset(tmp_path, [1])
    client = TestClient(review.app(folder, "outputs/adapter"))
    assert client.post("/reviews", json={"versionId": 99, "section": None, "responses": PAGE_ANSWER}).status_code == 400
    assert client.post("/reviews", json={"versionId": 1, "section": 2, "responses": {}}).status_code == 400
    assert not (folder / "reviews.jsonl").exists()


def test_page_answer_is_stored_with_plan_draft_and_original_and_the_last_one_wins(tmp_path):
    folder = dataset(tmp_path, [1, 2, 3])
    client = TestClient(review.app(folder, "outputs/adapter"))
    client.post("/reviews", json={"versionId": 1, "section": None, "responses": {"score": 2, "vs_original": "worse", "flags": ["ignores_the_plan"]}})
    assert client.post("/reviews", json={"versionId": 1, "section": None, "responses": PAGE_ANSWER}).status_code == 200
    first, last = rows(folder)
    assert set(last) == {"adapter", "swipeId", "versionId", "section", "responses", "plan", "draft", "original", "submittedAt"}
    assert (last["section"], last["responses"], last["plan"]) == (None, PAGE_ANSWER, PAGE_PLAN)
    assert last["draft"] == tagged_page("Draft harbor 1 by outputs/adapter.", "Draft ask 1.")
    assert review.report(folder, "outputs/adapter") == {"pages": 3, "scored": 1, "meanScore": 5.0, "aboutTheSameOrBetter": 1.0, "flags": {"ignores_the_plan": 0, "makes_things_up": 1}}
    page = client.get("/").text
    assert "1 of 3 pages scored, mean 5.0, 100% about the same or better, ignores the plan 0, makes things up 1" in page
    assert 'value="5" checked' in page and 'value="makes_things_up" checked' in page


def test_section_answer_takes_every_question_as_optional_and_stores_that_section(tmp_path):
    folder = dataset(tmp_path, [1])
    client = TestClient(review.app(folder, "outputs/adapter"))
    assert client.post("/reviews", json={"versionId": 1, "section": 1, "responses": {"score": 3}}).status_code == 200
    [row] = rows(folder)
    assert (row["section"], row["responses"], row["draft"], row["original"]) == (1, {"score": 3}, '<section type="close">\n<call_to_action>Draft ask 1.</call_to_action>\n</section>', '<section type="close">\n<call_to_action>Real ask 1.</call_to_action>\n</section>')
    assert row["plan"] == PAGE_PLAN["sections"][1]
    assert review.report(folder, "outputs/adapter")["scored"] == 0
    assert "1 of 2 sections scored" in client.get("/").text


def test_report_counts_the_last_page_answer_per_page_of_the_adapter_it_names(tmp_path):
    folder = dataset(tmp_path, [1, 2, 3, 4], adapters=("outputs/round-1", "outputs/round-2"))
    round_1 = TestClient(review.app(folder, "outputs/round-1"))
    round_1.post("/reviews", json={"versionId": 1, "section": None, "responses": {"score": 7, "vs_original": "better", "flags": []}})
    round_1.post("/reviews", json={"versionId": 1, "section": None, "responses": {"score": 6, "vs_original": "about_the_same", "flags": []}})
    round_1.post("/reviews", json={"versionId": 2, "section": None, "responses": {"score": 1, "vs_original": "worse", "flags": ["ignores_the_plan", "makes_things_up"]}})
    TestClient(review.app(folder, "outputs/round-2")).post("/reviews", json={"versionId": 3, "section": None, "responses": PAGE_ANSWER})
    assert review.report(folder, "outputs/round-1") == {"pages": 4, "scored": 2, "meanScore": 3.5, "aboutTheSameOrBetter": 0.5, "flags": {"ignores_the_plan": 1, "makes_things_up": 1}}
    assert review.report(folder, "outputs/round-2")["scored"] == 1


def test_review_report_prints_the_report_line(tmp_path, capsys):
    folder = dataset(tmp_path, [1, 2])
    TestClient(review.app(folder, "outputs/adapter")).post("/reviews", json={"versionId": 2, "section": None, "responses": PAGE_ANSWER})
    main(["--data", str(tmp_path), "review", "first", "--adapter", "outputs/adapter", "--report"])
    assert capsys.readouterr().out == "1 of 2 pages scored, mean 5.0, 100% about the same or better, ignores the plan 0, makes things up 1\n"


def record(version_id, **fields):
    return {"swipeId": version_id + 1000, "versionId": version_id, "sourceUrl": f"https://otters.example.test/lanterns/{version_id}", "blocks": [], "listVersions": {}, **fields}


PARTS = [
    {"type": "pre_head", "text": "For otter keepers"},
    {"type": "headline", "text": "Bring them home"},
    {"type": "deck", "text": "A lantern a month"},
    {"type": "subhead", "text": "Why lanterns"},
    {"type": "body_copy", "text": "Otters wander.\nLanterns guide them."},
    {"type": "bullet", "text": "Warm light", "number": 1},
    {"type": "bullet", "text": "No wires", "number": 2},
    {"type": "testimonial", "text": "They came home.", "by": "Ada Otterly"},
    {"type": "pull_quote", "text": "Light is a leash."},
    {"type": "caption", "text": "A lantern at dusk"},
    {"type": "call_to_action", "text": "Start my lanterns"},
    {"type": "ps", "text": "P.S. Cancel any time."},
]


def test_parts_render_as_a_page_by_type():
    assert review.parts_html(PARTS) == (
        '<p class="pre-head">For otter keepers</p><h1>Bring them home</h1><p class="deck">A lantern a month</p><h2>Why lanterns</h2>'
        "<p>Otters wander.<br>Lanterns guide them.</p>"
        '<ol><li value="1">Warm light</li><li value="2">No wires</li></ol>'
        '<blockquote class="testimonial"><p>They came home.</p><footer>Ada Otterly</footer></blockquote>'
        '<blockquote class="pull-quote"><p>Light is a leash.</p></blockquote>'
        '<p class="caption">A lantern at dusk</p><p class="cta"><strong>Start my lanterns</strong></p><p class="ps">P.S. Cancel any time.</p>'
    )
    assert review.parts_html([{"type": "bullet", "text": "<b>x</b>"}]) == "<ul><li>&lt;b&gt;x&lt;/b&gt;</li></ul>"


def test_both_columns_render_their_part_markup_with_plain_labels(tmp_path):
    folder = dataset(tmp_path, [1], adapters=("outputs/round-2",))
    held = json.loads((folder / "dpo" / "held_out.jsonl").read_text())
    tagged = render_page([{"type": "lead", "parts": PARTS}, {"type": "close", "parts": [{"type": "call_to_action", "text": "Ask"}]}])
    held["chosen"][0]["content"] = tagged
    held["rejected"][0]["content"] = tagged.replace("Bring them home", "Bring every otter home")
    (folder / "dpo" / "held_out.jsonl").write_text(json.dumps(held) + "\n")
    served = TestClient(review.app(folder, "outputs/round-2")).get("/").text
    assert "<h1>Round 2</h1>" in served
    assert '<p class="pre-head">For otter keepers</p><h1>Bring every otter home</h1>' in served
    assert '<div class="copy"><p class="pre-head">For otter keepers</p><h1>Bring them home</h1>' in served
    assert served.count('<ol><li value="1">Warm light</li>') == 2
    assert served.count('<blockquote class="testimonial"><p>They came home.</p><footer>Ada Otterly</footer></blockquote>') == 2
    assert "not in the page format" not in served
    assert "<dt>Audience</dt><dd>tired otter keepers</dd>" in served
    assert '<dl class="planned"><dt>Section</dt><dd>2: Call to action</dd><dt>Goal</dt><dd>ask for the subscription</dd><dt>Points</dt><dd>one lantern a month</dd><dt>Parts</dt><dd>Call to action</dd><dt>Tone</dt><dd>plain</dd><dt>Length</dt><dd>About 5 words</dd></dl>' in served


def test_a_draft_not_in_the_page_format_shows_as_paragraphs_with_a_note(tmp_path):
    folder = dataset(tmp_path, [1])
    held = json.loads((folder / "dpo" / "held_out.jsonl").read_text())
    held["rejected"][0]["content"] = "<section type=\"lead\"><headline>Open tag never closes\n\nSecond paragraph."
    (folder / "dpo" / "held_out.jsonl").write_text(json.dumps(held) + "\n")
    client = TestClient(review.app(folder, "outputs/adapter"))
    served = client.get("/").text
    assert '<div class="note">This draft is not in the page format.</div>' in served
    assert "<p>&lt;section type=&quot;lead&quot;&gt;&lt;headline&gt;Open tag never closes</p><p>Second paragraph.</p>" in served
    assert client.post("/reviews", json={"versionId": 1, "section": 0, "responses": {"score": 2}}).status_code == 200
    assert client.post("/reviews", json={"versionId": 1, "section": 1, "responses": {"score": 2}}).status_code == 400


def test_page_escapes_raw_html_in_copy(tmp_path):
    folder = dataset(tmp_path, [1])
    held = json.loads((folder / "dpo" / "held_out.jsonl").read_text())
    held["rejected"][0]["content"] = "<script>alert(1)</script> Lanterns."
    (folder / "dpo" / "held_out.jsonl").write_text(json.dumps(held) + "\n")
    page = TestClient(review.app(folder, "outputs/adapter")).get("/").text
    assert "<script>alert(1)</script>" not in page and "&lt;script&gt;alert(1)&lt;/script&gt; Lanterns." in page


def test_card_shows_title_brand_and_links_from_the_record(tmp_path):
    named = record(1, title="Lanterns for Otters", url="https://swipes.parkerlabs.co/swipes/1001", site={"domain": "lanterns.example.test", "organization": {"name": "Harbor Light Co", "url": "https://lanterns.example.test", "sameAs": []}, "advertisers": {"google": None, "meta": None, "tiktok": None}})
    unresearched = record(3, title=None, url="https://swipes.parkerlabs.co/swipes/1003", site={"domain": "otters.example.test", "researched": False})
    page = TestClient(review.app(dataset(tmp_path, [1, 2, 3], records=[named, record(2), unresearched]), "outputs/adapter")).get("/").text
    first, second, third = page.split('<section class="card')[1:]
    assert '<h3 class="title">otters.example.test</h3><div class="brand">otters.example.test</div>' in third
    assert '<h3 class="title">Lanterns for Otters</h3><div class="brand">Harbor Light Co</div>' in first
    assert '<a href="https://otters.example.test/lanterns/1">Original page</a>' in first
    assert '<a href="https://swipes.parkerlabs.co/swipes/1001">Swipe and screenshot</a>' in first
    assert '<h3 class="title">otters.example.test</h3><div class="links"><a href="https://otters.example.test/lanterns/2">Original page</a></div>' in second


def test_served_page_shows_no_machine_text(tmp_path):
    plan = {**PAGE_PLAN, "piece": {**PAGE_PLAN["piece"], "format": "sales_page", "awareness": "problem_aware"}}
    folder = dataset(tmp_path, [1], adapters=("outputs/round-2",), records=[record(1)])
    held = json.loads((folder / "dpo" / "held_out.jsonl").read_text())
    held["prompt"] = writer_prompt(plan)
    held["rejected"][0]["content"] = tagged_page("Draft harbor.", "Draft ask.")
    (folder / "dpo" / "held_out.jsonl").write_text(json.dumps(held) + "\n")
    page = TestClient(review.app(folder, "outputs/round-2")).get("/").text
    seen = re.sub(r"<script>.*</script>|<[^>]*>", " ", page, flags=re.S)
    for machine in ("first", "outputs/round-2", "round-2", "1001", "sales_page", "call_to_action", "problem_aware"):
        assert machine not in seen, machine
    assert "<dt>Awareness</dt><dd>Problem aware</dd>" in page


def test_section_plan_shows_one_labeled_row_per_field_with_points_per_line_and_parts_collapsed():
    planned = {"type": "lead", "goal": "hook the keeper", "points": ["otters wander", "lanterns guide them"], "parts": ["headline", "bullet", "bullet", "bullet", "body_copy", "bullet"], "tone": "warm", "words": 400}
    assert review.section_html(1, planned) == (
        '<dl class="planned"><dt>Section</dt><dd>1: Lead</dd><dt>Goal</dt><dd>hook the keeper</dd>'
        "<dt>Points</dt><dd>otters wander<br>lanterns guide them</dd>"
        "<dt>Parts</dt><dd>Headline, Bullet \u00d73, Body copy, Bullet</dd><dt>Tone</dt><dd>warm</dd><dt>Length</dt><dd>About 400 words</dd></dl>"
    )
