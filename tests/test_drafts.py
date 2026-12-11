import json

from copium import drafts
from copium.build import writer_prompt
from tests.fake_planner import written_plan


def sft_example(block_id):
    return {"swipeId": 1, "versionId": 10, "blockId": block_id, "prompt": writer_prompt(written_plan()), "completion": [{"role": "assistant", "content": f"Real section {block_id}."}]}


def dataset(tmp_path, train_ids, held_out_ids):
    sft = tmp_path / "datasets" / "first" / "sft"
    sft.mkdir(parents=True)
    for side, ids in (("train", train_ids), ("held_out", held_out_ids)):
        (sft / f"{side}.jsonl").write_text("".join(json.dumps(sft_example(i)) + "\n" for i in ids))
    return tmp_path / "datasets" / "first" / "dpo"


class FakeWriter:
    def __init__(self):
        self.prompts = []

    def __call__(self, messages):
        self.prompts.append(messages)
        return f"Draft {len(self.prompts)}."


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_drafts_pair_the_real_section_with_the_models_draft(tmp_path):
    dpo = dataset(tmp_path, [1, 2], [3])
    writer = FakeWriter()
    assert drafts.drafts(tmp_path, "first", writer) == {"train": 2, "held_out": 1}
    pair = read(dpo / "train.jsonl")[0]
    assert [m["role"] for m in pair["prompt"]] == ["system", "user"]
    assert pair["prompt"] == writer.prompts[0]
    assert pair["chosen"] == [{"role": "assistant", "content": "Real section 1."}]
    assert pair["rejected"] == [{"role": "assistant", "content": "Draft 1."}]
    assert (pair["versionId"], pair["blockId"]) == (10, 1)
    assert [p["blockId"] for p in read(dpo / "held_out.jsonl")] == [3]


def test_drafts_resume_without_drafting_a_pair_twice(tmp_path):
    dpo = dataset(tmp_path, [1, 2, 3], [])
    writer = FakeWriter()
    assert drafts.drafts(tmp_path, "first", writer, limit=2) == {"train": 2, "held_out": 0}
    assert drafts.drafts(tmp_path, "first", writer) == {"train": 1, "held_out": 0}
    assert drafts.drafts(tmp_path, "first", writer) == {"train": 0, "held_out": 0}
    assert [p["blockId"] for p in read(dpo / "train.jsonl")] == [1, 2, 3]
    assert len(writer.prompts) == 3
