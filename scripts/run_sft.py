from trl import ModelConfig, SFTConfig, SFTTrainer, TrlParser, get_peft_config, get_quantization_config

from data_arguments import DataArguments, load_splits


def parse(argv=None):
    return TrlParser((DataArguments, SFTConfig, ModelConfig)).parse_args_and_config(args=argv)


def main(data_args, training_args, model_args):
    training_args.model_init_kwargs = {**(training_args.model_init_kwargs or {}), "revision": model_args.model_revision, "dtype": model_args.dtype, "attn_implementation": model_args.attn_implementation}
    splits = load_splits(data_args).select_columns(["prompt", "completion"])
    trainer = SFTTrainer(
        model=model_args.model_name_or_path,
        args=training_args,
        train_dataset=splits["train"],
        eval_dataset=splits["held_out"] if training_args.eval_strategy != "no" else None,
        peft_config=get_peft_config(model_args),
        quantization_config=get_quantization_config(model_args),
    )
    trainer.train(resume_from_checkpoint=training_args.resume_from_checkpoint)
    trainer.save_model(training_args.output_dir)
    return trainer


if __name__ == "__main__":
    main(*parse())
