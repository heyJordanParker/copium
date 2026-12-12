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
    def __init__(self, batch_size=16):
        self.batch_size = batch_size
        self.prompts = []
        self.batches = []

    def __call__(self, prompts):
        self.batches.append(len(prompts))
        start = len(self.prompts)
        self.prompts.extend(prompts)
        return [f"Draft {start + i + 1}." for i in range(len(prompts))]


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_drafts_pair_the_real_section_with_the_models_draft(tmp_path):
    dpo = dataset(tmp_path, [1, 2], [3])
    writer = FakeWriter()
    assert drafts.drafts(tmp_path, "first", writer, "outputs/r1") == {"train": 2, "held_out": 1}
    pair = read(dpo / "train.jsonl")[0]
    assert [m["role"] for m in pair["prompt"]] == ["system", "user"]
    assert pair["prompt"] == writer.prompts[0]
    assert pair["chosen"] == [{"role": "assistant", "content": "Real section 1."}]
    assert pair["rejected"] == [{"role": "assistant", "content": "Draft 1."}]
    assert (pair["versionId"], pair["blockId"]) == (10, 1)
    assert pair["adapter"] == "outputs/r1"
    assert [p["blockId"] for p in read(dpo / "held_out.jsonl")] == [3]


def test_drafts_resume_without_drafting_a_pair_twice(tmp_path):
    dpo = dataset(tmp_path, [1, 2, 3], [])
    writer = FakeWriter()
    assert drafts.drafts(tmp_path, "first", writer, "outputs/r1", limit=2) == {"train": 2, "held_out": 0}
    assert drafts.drafts(tmp_path, "first", writer, "outputs/r1") == {"train": 1, "held_out": 0}
    assert drafts.drafts(tmp_path, "first", writer, "outputs/r1") == {"train": 0, "held_out": 0}
    assert [p["blockId"] for p in read(dpo / "train.jsonl")] == [1, 2, 3]
    assert len(writer.prompts) == 3


def test_drafts_write_in_batches_and_append_each_batch(tmp_path):
    dpo = dataset(tmp_path, [1, 2, 3, 4, 5], [])
    writer = FakeWriter(batch_size=2)
    assert drafts.drafts(tmp_path, "first", writer, "outputs/r1") == {"train": 5, "held_out": 0}
    assert writer.batches == [2, 2, 1]
    assert [p["rejected"][0]["content"] for p in read(dpo / "train.jsonl")] == ["Draft 1.", "Draft 2.", "Draft 3.", "Draft 4.", "Draft 5."]


def test_drafts_of_one_split_leave_the_other_alone(tmp_path):
    dpo = dataset(tmp_path, [1, 2], [3, 4])
    assert drafts.drafts(tmp_path, "first", FakeWriter(), "outputs/r1", splits=("held_out",)) == {"held_out": 2}
    assert [p["blockId"] for p in read(dpo / "held_out.jsonl")] == [3, 4]
    assert not (dpo / "train.jsonl").exists()


def test_drafts_prompt_skips_qwens_thinking_block_as_training_does():
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-9B", padding_side="left")
    inputs = drafts.render(tokenizer, [sft_example(1)["prompt"], sft_example(2)["prompt"]])
    assert all(tokenizer.decode(ids).endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n") for ids in inputs["input_ids"])


def test_drafts_with_a_second_adapter_draft_every_section_again(tmp_path):
    dpo = dataset(tmp_path, [], [1, 2])
    assert drafts.drafts(tmp_path, "first", FakeWriter(), "outputs/r1", splits=("held_out",)) == {"held_out": 2}
    assert drafts.drafts(tmp_path, "first", FakeWriter(), "outputs/r2", splits=("held_out",)) == {"held_out": 2}
    assert drafts.drafts(tmp_path, "first", FakeWriter(), "outputs/r2", splits=("held_out",)) == {"held_out": 0}
    assert [(p["adapter"], p["blockId"]) for p in read(dpo / "held_out.jsonl")] == [("outputs/r1", 1), ("outputs/r1", 2), ("outputs/r2", 1), ("outputs/r2", 2)]


def test_adapter_writer_loads_the_model_straight_onto_its_device(monkeypatch):
    import peft
    import torch
    import transformers

    loads = []

    class Model:
        def eval(self):
            return self

        def to(self, *args, **kwargs):
            raise AssertionError("adapter_writer moved the model after loading it")

    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    monkeypatch.setattr(torch.backends.mps, "is_available", lambda: True)
    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained", lambda *args, **kwargs: object())
    monkeypatch.setattr(peft.AutoPeftModelForCausalLM, "from_pretrained", lambda adapter, **kwargs: loads.append(kwargs) or Model())
    drafts.adapter_writer("outputs/invented-adapter")
    assert loads == [{"dtype": "auto", "device_map": "mps"}]
