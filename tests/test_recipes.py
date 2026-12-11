import sys
from pathlib import Path

import pytest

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


def test_qwen_recipes_train_qlora_sft_then_dpo_on_the_sft_adapter():
    _, sft_training, sft_model = run_sft.parse(["--config", "recipes/qwen3.5-9b/sft/config_qlora.yaml"])
    _, adapter, dpo_training, dpo_model = run_dpo.parse(["--config", "recipes/qwen3.5-9b/dpo/config_qlora.yaml"])
    assert sft_model.model_name_or_path == dpo_model.model_name_or_path == "Qwen/Qwen3.5-9B"
    assert sft_model.load_in_4bit and dpo_model.load_in_4bit
    assert adapter.sft_adapter == sft_training.output_dir
    assert dpo_training.beta == 0.01
