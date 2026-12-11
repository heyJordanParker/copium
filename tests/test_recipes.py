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
