import re

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import ModelConfig, SFTConfig, SFTTrainer, TrlParser, get_peft_config

from data_arguments import DataArguments, load_splits


def gpu_device_map():
    return "cuda" if torch.cuda.is_available() else None


def parse(argv=None):
    return TrlParser((DataArguments, SFTConfig, ModelConfig)).parse_args_and_config(args=argv)


def within_max_length(splits, tokenizer, max_length):
    kept = splits.filter(lambda example: len(tokenizer.apply_chat_template(example["prompt"] + example["completion"], tokenize=True, return_dict=True)["input_ids"]) <= max_length)
    print(f"dropped {splits['train'].num_rows - kept['train'].num_rows} train and {splits['held_out'].num_rows - kept['held_out'].num_rows} held_out examples longer than max_length")
    return kept


def trainable_modules(model):
    return sorted({re.sub(r"\.\d+\.", ".N.", name) for name, parameter in model.named_parameters() if parameter.requires_grad})


def main(data_args, training_args, model_args):
    model = AutoModelForCausalLM.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision, dtype=model_args.dtype, attn_implementation=model_args.attn_implementation, device_map=gpu_device_map())
    return train(model, data_args, training_args, model_args)


def train(model, data_args, training_args, model_args):
    tokenizer = AutoTokenizer.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision)
    splits = within_max_length(load_splits(data_args).select_columns(["prompt", "completion"]), tokenizer, training_args.max_length)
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
    trainer.save_model(training_args.output_dir)
    return trainer


if __name__ == "__main__":
    main(*parse())
