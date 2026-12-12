# Mac pre-flight

Before money is spent, the Qwen3.5 training and drafting path runs on the Mac with a random-weight model built from the Qwen/Qwen3.5-9B config. It proves model loading, the chat template, the LoRA targets, the length filter, and adapter loading.

## Sub-features

- `preflight-train` trains 2 steps with the real 9B recipe and prints the dropped count and the trainable modules.
- `preflight-draft` drafts held-out sections with the saved adapter.

## How to get to it (user POV)

- Run `scripts/run_sft.py` with the 9B recipe and a tiny model, then `copium drafts`, as below.

## Driving it with uv

Preconditions:

- A random-weight `Qwen3_5ForConditionalGeneration` built from the Qwen/Qwen3.5-9B config with every size shrunk, saved with the real tokenizer at `$run/tiny`. Build it with `transformers.AutoConfig.from_pretrained("Qwen/Qwen3.5-9B")`, shrink its sizes, and save the model and `AutoTokenizer.from_pretrained("Qwen/Qwen3.5-9B")` to that folder.
- `$run/data` holds a copy of `data/datasets/sales-v1` with no `dpo/` folder.

- **Train.** Run `uv run python scripts/run_sft.py --config recipes/qwen3.5-9b/sft/config_lora.yaml --model_name_or_path "$run/tiny" --dataset_dir "$run/data/datasets/sales-v1/sft" --max_steps 2 --eval_strategy no --save_strategy no --output_dir "$run/tiny-sft" --max_length 512`. It prints `dropped N train and M held_out examples longer than max_length`, a trainable list of `model.layers.N.*_proj*` LoRA weights with no `visual` module, and exits 0.
- **Draft.** Run `uv run copium --data "$run/data" drafts sales-v1 --split held_out --adapter "$run/tiny-sft" --limit 3 --batch-size 2 --max-new-tokens 16`. It prints `drafted 3 held_out`, and `$run/data/datasets/sales-v1/dpo/` holds only `held_out.jsonl` with 3 lines, none containing `think`.

## Gotchas

- The tiny model's drafts are noise. This proves the path, not the quality.
- At `--max_length 512` most sections are dropped. The real recipe uses 4096.
