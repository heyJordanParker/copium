import json
from pathlib import Path

from copium.build import SPLITS

MAX_NEW_TOKENS = 1024


def adapter_writer(adapter, max_new_tokens=MAX_NEW_TOKENS):
    import torch
    from peft import AutoPeftModelForCausalLM
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(adapter)
    model = AutoPeftModelForCausalLM.from_pretrained(adapter, dtype="auto")
    model.to("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu").eval()

    def write(messages):
        inputs = tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(model.device)
        with torch.no_grad():
            output = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=True, temperature=0.7, top_p=0.9)
        return tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()

    return write


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def preference_pair(example, draft):
    prompt = [m for m in example["messages"] if m["role"] != "assistant"]
    chosen = [m for m in example["messages"] if m["role"] == "assistant"]
    return {
        "swipeId": example["swipeId"],
        "versionId": example["versionId"],
        "blockId": example["blockId"],
        "prompt": prompt,
        "chosen": chosen,
        "rejected": [{"role": "assistant", "content": draft}],
    }


def draft_split(sft_path, dpo_path, write, limit=None):
    held = {(p["versionId"], p["blockId"]) for p in read_jsonl(dpo_path)}
    pending = [e for e in read_jsonl(sft_path) if (e["versionId"], e["blockId"]) not in held][:limit]
    for example in pending:
        draft = write([m for m in example["messages"] if m["role"] != "assistant"])
        with dpo_path.open("a") as pairs:
            pairs.write(json.dumps(preference_pair(example, draft), ensure_ascii=False) + "\n")
    return len(pending)


def drafts(data_dir, name, write, limit=None):
    dataset = Path(data_dir) / "datasets" / name
    (dataset / "dpo").mkdir(exist_ok=True)
    return {side: draft_split(dataset / "sft" / f"{side}.jsonl", dataset / "dpo" / f"{side}.jsonl", write, limit) for side in SPLITS}
