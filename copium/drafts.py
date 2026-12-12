import json
from pathlib import Path

from copium.build import SPLITS

MAX_NEW_TOKENS = 22528
BATCH_SIZE = 16


def render(tokenizer, prompts):
    return tokenizer.apply_chat_template(prompts, add_generation_prompt=True, enable_thinking=False, padding=True, return_tensors="pt", return_dict=True)


def eos_ids(eos):
    return eos if isinstance(eos, list) else [eos]


def adapter_writer(adapter, max_new_tokens=MAX_NEW_TOKENS, batch_size=BATCH_SIZE):
    import torch
    from peft import AutoPeftModelForCausalLM
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(adapter, padding_side="left")
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    model = AutoPeftModelForCausalLM.from_pretrained(adapter, dtype="auto", device_map=device).eval()

    def write(prompts):
        inputs = render(tokenizer, prompts).to(model.device)
        with torch.no_grad():
            output = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=True, temperature=0.7, top_p=0.9, pad_token_id=tokenizer.pad_token_id)
        written = output[:, inputs["input_ids"].shape[1]:]
        ends = set(eos_ids(model.generation_config.eos_token_id))
        return [{"text": tokenizer.decode(ids, skip_special_tokens=True).strip(), "finished": bool(ends & set(ids.tolist()))} for ids in written]

    write.batch_size = batch_size
    return write


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def preference_pair(example, draft, adapter):
    return {
        "adapter": adapter,
        "swipeId": example["swipeId"],
        "versionId": example["versionId"],
        "prompt": example["prompt"],
        "chosen": example["completion"],
        "rejected": [{"role": "assistant", "content": draft["text"]}],
        "finished": draft["finished"],
    }


def draft_split(sft_path, dpo_path, write, adapter, limit=None):
    held = {p["versionId"] for p in read_jsonl(dpo_path) if p["adapter"] == adapter}
    pending = [e for e in read_jsonl(sft_path) if e["versionId"] not in held][:limit]
    for start in range(0, len(pending), write.batch_size):
        batch = pending[start:start + write.batch_size]
        written = write([example["prompt"] for example in batch])
        with dpo_path.open("a") as pairs:
            pairs.writelines(json.dumps(preference_pair(example, draft, adapter), ensure_ascii=False) + "\n" for example, draft in zip(batch, written, strict=True))
    return len(pending)


def drafts(data_dir, name, write, adapter, limit=None, splits=SPLITS):
    dataset = Path(data_dir) / "datasets" / name
    (dataset / "dpo").mkdir(exist_ok=True)
    return {side: draft_split(dataset / "sft" / f"{side}.jsonl", dataset / "dpo" / f"{side}.jsonl", write, adapter, limit) for side in splits}
