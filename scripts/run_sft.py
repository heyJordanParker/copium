import re
import sys

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import ModelConfig, SFTConfig, SFTTrainer, TrlParser, get_peft_config

from data_arguments import DataArguments, load_splits


def gpu_device_map():
    return "cuda" if torch.cuda.is_available() else None


def parse(argv=None):
    return TrlParser((DataArguments, SFTConfig, ModelConfig)).parse_args_and_config(args=argv)


def example_tokens(tokenizer, example):
    return len(tokenizer.apply_chat_template(example["prompt"] + example["completion"], tokenize=True, return_dict=True)["input_ids"])


def refuse_over_length(splits, tokenizer, max_length):
    lengths = [(example_tokens(tokenizer, example), example["swipeId"], example["versionId"]) for side in splits.values() for example in side]
    over = sorted(length for length in lengths if length[0] > max_length)
    for tokens, swipe_id, version_id in over:
        print(f"swipe {swipe_id} version {version_id}: {tokens} tokens, over max_length {max_length}", file=sys.stderr)
    if over:
        sys.exit(f"{len(over)} examples are over max_length {max_length}: raise max_length to fit them, never drop them")
    print(f"longest example: {max(lengths)[0]} tokens, max_length {max_length}")


def trainable_modules(model):
    return sorted({re.sub(r"\.\d+\.", ".N.", name) for name, parameter in model.named_parameters() if parameter.requires_grad})


def main(data_args, training_args, model_args):
    model = AutoModelForCausalLM.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision, dtype=model_args.dtype, attn_implementation=model_args.attn_implementation, device_map=gpu_device_map())
    return train(model, data_args, training_args, model_args)


def train(model, data_args, training_args, model_args):
    tokenizer = AutoTokenizer.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision)
    splits = load_splits(data_args)
    refuse_over_length(splits, tokenizer, training_args.max_length)
    splits = splits.select_columns(["prompt", "completion"])
    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=splits["train"],
        eval_dataset=splits["held_out"] if training_args.eval_strategy != "no" else None,
        processing_class=tokenizer,
        peft_config=get_peft_config(model_args),
    )
    print("trainable:", *trainable_modules(trainer.model), sep="\n  ")
    trainer.train(resume_from_checkpoint=training_args.resume_from_checkpoint)
    if torch.cuda.is_available():
        print(f"peak GPU memory {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")
    trainer.save_model(training_args.output_dir)
    return trainer


if __name__ == "__main__":
    main(*parse())
