import re
import sys
from pathlib import Path

from datasets import Dataset, DatasetDict

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

import run_sft


def test_smoke_recipe_trains_a_lora_on_the_tiny_model_for_ten_steps():
    data_args, training_args, model_args = run_sft.parse(["--config", "recipes/smoke/sft.yaml"])
    assert model_args.model_name_or_path == "HuggingFaceTB/SmolLM2-135M-Instruct"
    assert model_args.use_peft
    assert training_args.max_steps == 10
    assert training_args.output_dir == "outputs/smoke-sft"
    assert data_args.dataset_dir == "data/datasets/smoke/sft"


import run_dpo


def test_qwen_recipes_train_a_bf16_lora_then_dpo_on_the_sft_adapter():
    _, sft_training, sft_model = run_sft.parse(["--config", "recipes/qwen3.5-9b/sft/config_lora.yaml"])
    _, adapter, dpo_training, dpo_model = run_dpo.parse(["--config", "recipes/qwen3.5-9b/dpo/config_lora.yaml"])
    assert sft_model.model_name_or_path == dpo_model.model_name_or_path == "Qwen/Qwen3.5-9B"
    assert sft_model.dtype == dpo_model.dtype == "bfloat16"
    assert not sft_model.load_in_4bit and not dpo_model.load_in_4bit
    assert sft_training.output_dir == "outputs/qwen3.5-9b-sft-lora"
    assert sft_training.num_train_epochs == 1
    assert adapter.sft_adapter == sft_training.output_dir
    assert dpo_training.output_dir == "outputs/qwen3.5-9b-dpo-lora"
    assert dpo_training.beta == 0.01


def test_qwen_sft_recipe_targets_the_text_models_linear_layers():
    _, _, model_args = run_sft.parse(["--config", "recipes/qwen3.5-9b/sft/config_lora.yaml"])
    target = re.compile(model_args.lora_target_modules)
    assert target.fullmatch("model.layers.3.self_attn.q_proj")
    assert target.fullmatch("model.layers.0.linear_attn.in_proj_qkv")
    assert target.fullmatch("model.layers.0.mlp.down_proj")
    assert not target.fullmatch("model.visual.blocks.0.attn.qkv")
    assert not target.fullmatch("lm_head")
    assert not target.fullmatch("model.layers.3.self_attn.q_norm")


class CharacterTokenizer:
    def apply_chat_template(self, messages, tokenize, return_dict):
        return {"input_ids": list("".join(m["content"] for m in messages))}


def test_sft_drops_examples_longer_than_max_length(capsys):
    def example(text):
        return {"prompt": [{"role": "user", "content": "plan"}], "completion": [{"role": "assistant", "content": text}]}

    splits = DatasetDict({
        "train": Dataset.from_list([example("short"), example("far too long for it")]),
        "held_out": Dataset.from_list([example("tiny")]),
    })
    kept = run_sft.within_max_length(splits, CharacterTokenizer(), 10)
    assert [row["completion"][0]["content"] for row in kept["train"]] == ["short"]
    assert kept["held_out"].num_rows == 1
    assert "dropped 1 train and 0 held_out examples longer than max_length" in capsys.readouterr().out


def test_the_27b_recipe_keeps_the_9b_lora_and_epoch_with_one_by_sixteen_and_gradient_checkpointing():
    _, small_training, small_model = run_sft.parse(["--config", "recipes/qwen3.5-9b/sft/config_lora.yaml"])
    _, training, model = run_sft.parse(["--config", "recipes/qwen3.8-27b/sft/config_lora.yaml"])
    assert model.model_name_or_path == "Qwen/Qwen3.8-27B"
    lora = ("dtype", "use_peft", "lora_r", "lora_alpha", "lora_dropout", "lora_target_modules", "load_in_4bit")
    assert [getattr(model, f) for f in lora] == [getattr(small_model, f) for f in lora]
    kept = ("num_train_epochs", "learning_rate", "max_length", "lr_scheduler_type", "bf16")
    assert [getattr(training, f) for f in kept] == [getattr(small_training, f) for f in kept]
    assert (training.per_device_train_batch_size, training.gradient_accumulation_steps) == (1, 16)
    assert training.per_device_train_batch_size * training.gradient_accumulation_steps == small_training.per_device_train_batch_size * small_training.gradient_accumulation_steps
    assert training.gradient_checkpointing
    assert training.output_dir == "outputs/qwen3.8-27b-sft-lora"
