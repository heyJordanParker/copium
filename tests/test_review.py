import hashlib
import json

from starlette.testclient import TestClient

from copium import review
from copium.build import writer_prompt
from tests.fake_planner import written_plan


def pair(block_id, adapter="outputs/adapter"):
    return {
        "adapter": adapter,
        "swipeId": 1,
        "versionId": 10,
        "blockId": block_id,
        "prompt": writer_prompt(written_plan()),
        "chosen": [{"role": "assistant", "content": f"Real section {block_id}.\nSecond line."}],
        "rejected": [{"role": "assistant", "content": f"Draft {block_id} by {adapter}."}],
    }


def dataset(tmp_path, block_ids, adapters=("outputs/adapter",)):
    folder = tmp_path / "datasets" / "first"
    (folder / "dpo").mkdir(parents=True)
    (folder / "dpo" / "held_out.jsonl").write_text("".join(json.dumps(pair(i, adapter)) + "\n" for adapter in adapters for i in block_ids))
    return folder


def test_review_sample_is_the_twenty_pairs_with_the_lowest_hash():
    pairs = [pair(i) for i in range(50)]
    expected = sorted(range(50), key=lambda i: hashlib.sha256(f"copium-review-v1:10:{i}".encode()).hexdigest())[:20]
    assert [p["blockId"] for p in review.review_sample(pairs)] == expected
    assert review.review_sample(list(reversed(pairs))) == review.review_sample(pairs)


def test_mark_appends_an_unpaired_preference_line_and_the_last_one_wins(tmp_path):
    folder = dataset(tmp_path, [1])
    review.mark(folder, pair(1), False, "too long", "outputs/adapter")
    line = review.mark(folder, pair(1), True, "fine after all", "outputs/adapter")
    assert set(line) == {"versionId", "blockId", "adapter", "prompt", "completion", "label", "reason", "markedAt"}
    assert line["prompt"] == pair(1)["prompt"]
    assert line["completion"] == [{"role": "assistant", "content": "Draft 1 by outputs/adapter."}]
    assert len((folder / "marks.jsonl").read_text().splitlines()) == 2
    assert review.marks(folder, "outputs/adapter") == {(10, 1): line}


def test_page_shows_each_card_and_saved_marks_survive_a_reload(tmp_path):
    folder = dataset(tmp_path, range(25))
    client = TestClient(review.app(folder, "outputs/adapter"))
    page = client.get("/").text
    assert page.count('<section class="card') == 20
    assert "0</span> of 20 marked" in page
    assert "tired otter keepers" in page and "<li>lanterns guide them</li>" in page
    first = review.review_sample([pair(i) for i in range(25)])[0]
    saved = client.post("/marks", json={"versionId": 10, "blockId": first["blockId"], "label": False, "reason": "flat opening"}).json()
    assert (saved["label"], saved["reason"], saved["adapter"]) == (False, "flat opening", "outputs/adapter")
    page = client.get("/").text
    assert "1</span> of 20 marked" in page
    assert "flat opening" in page and '<section class="card bad">' in page


def test_page_refuses_a_mark_for_a_pair_it_does_not_show(tmp_path):
    folder = dataset(tmp_path, [1])
    client = TestClient(review.app(folder, "outputs/adapter"))
    assert client.post("/marks", json={"versionId": 10, "blockId": 99, "label": True}).status_code == 400
    assert client.post("/marks", json={"versionId": 10, "blockId": 1, "label": "yes"}).status_code == 400
    assert not (folder / "marks.jsonl").exists()


def test_page_shows_only_the_marks_of_the_adapter_it_serves(tmp_path):
    folder = dataset(tmp_path, range(25), adapters=("outputs/round-1", "outputs/round-2"))
    first = review.review_sample([pair(i) for i in range(25)])[0]
    round_1 = TestClient(review.app(folder, "outputs/round-1"))
    line = round_1.post("/marks", json={"versionId": 10, "blockId": first["blockId"], "label": True, "reason": "round one"}).json()
    round_2 = TestClient(review.app(folder, "outputs/round-2"))
    page = round_2.get("/").text
    assert "0</span> of 20 marked" in page
    assert "card good" not in page and "card bad" not in page
    assert "by outputs/round-2." in page and "by outputs/round-1." not in page
    round_2.post("/marks", json={"versionId": 10, "blockId": first["blockId"], "label": False, "reason": "round two"})
    assert "1</span> of 20 marked" in round_2.get("/").text
    page = round_1.get("/").text
    assert "1</span> of 20 marked" in page and "round one" in page and "round two" not in page
    assert review.marks(folder, "outputs/round-1") == {(10, first["blockId"]): line}
