import argparse
import math
import sys
import tempfile
from pathlib import Path

import torch
from peft import get_peft_model
from peft.tuners.lora import LoraLayer
from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
from trl import get_peft_config

sys.path.insert(0, str(Path(__file__).parent))

import run_sft
from data_arguments import DataArguments, load_splits

STEP_LAYERS = 4
SMOKE_DATASET = "data/datasets/smoke/sft"


def parameters(model):
    return sum(p.numel() for p in model.parameters()), sum(p.numel() for p in model.parameters() if p.requires_grad)


def lora_modules(model):
    return sum(isinstance(module, LoraLayer) for module in model.modules())


def cut(config, layers):
    text = getattr(config, "text_config", config)
    text.num_hidden_layers = layers
    if getattr(text, "layer_types", None):
        text.layer_types = text.layer_types[:layers]
    return config


def full_model(config, model_args):
    with torch.device("meta"):
        model = AutoModelForCausalLM.from_config(config, dtype=getattr(torch, model_args.dtype))
    model = get_peft_model(model, get_peft_config(model_args))
    total, trainable = parameters(model)
    print(f"full model on meta: {total:,} parameters, {trainable:,} trainable, {lora_modules(model)} LoRA-wrapped modules")
    return lora_modules(model)


def one_step(config_path, model_args):
    config = cut(AutoConfig.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision), STEP_LAYERS)
    model = AutoModelForCausalLM.from_config(config, dtype=getattr(torch, model_args.dtype), attn_implementation=model_args.attn_implementation)
    with tempfile.TemporaryDirectory() as output_dir:
        data_args, training_args, model_args = run_sft.parse(["--config", config_path, "--dataset_dir", SMOKE_DATASET, "--output_dir", output_dir, "--max_steps", "1", "--per_device_train_batch_size", "1", "--gradient_accumulation_steps", "1", "--eval_strategy", "no", "--save_strategy", "no", "--logging_steps", "1", "--use_liger_kernel", "false"])
        trainer = run_sft.train(model, data_args, training_args, model_args)
    loss = trainer.state.log_history[-1]["train_loss"]
    print(f"{STEP_LAYERS}-layer step with random weights: loss {loss:.4f}")
    return loss


def check_lengths(dataset_dir, model_args, max_length):
    tokenizer = AutoTokenizer.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision)
    run_sft.refuse_over_length(load_splits(DataArguments(dataset_dir=dataset_dir)), tokenizer, max_length)


def main():
    parser = argparse.ArgumentParser(description="prove a recipe's LoRA wiring on the full model and one training step on its first layers")
    parser.add_argument("--config", required=True)
    parser.add_argument("--dataset-dir", help="an sft folder copium build wrote: refuse the recipe if any example is over its max_length")
    args = parser.parse_args()
    config_path = args.config
    _, training_args, model_args = run_sft.parse(["--config", config_path])
    if args.dataset_dir:
        check_lengths(args.dataset_dir, model_args, training_args.max_length)
    wrapped = full_model(AutoConfig.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision), model_args)
    loss = one_step(config_path, model_args)
    if wrapped == 0 or not math.isfinite(loss):
        sys.exit(f"recipe {config_path} failed: {wrapped} LoRA-wrapped modules, loss {loss}")


if __name__ == "__main__":
    main()
