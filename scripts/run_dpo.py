from dataclasses import dataclass, field

from peft import PeftModel, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import DPOConfig, DPOTrainer, ModelConfig, TrlParser, get_quantization_config

from data_arguments import DataArguments, load_splits


@dataclass
class AdapterArguments:
    sft_adapter: str = field(metadata={"help": "the SFT adapter folder run_sft.py saved; DPO trains it further against a frozen copy"})


def parse(argv=None):
    return TrlParser((DataArguments, AdapterArguments, DPOConfig, ModelConfig)).parse_args_and_config(args=argv)


def policy(adapter_args, model_args):
    quantization = get_quantization_config(model_args)
    base = AutoModelForCausalLM.from_pretrained(
        model_args.model_name_or_path,
        revision=model_args.model_revision,
        dtype=model_args.dtype,
        attn_implementation=model_args.attn_implementation,
        quantization_config=quantization,
    )
    if quantization is not None:
        base = prepare_model_for_kbit_training(base)
    return PeftModel.from_pretrained(base, adapter_args.sft_adapter, is_trainable=True)


def main(data_args, adapter_args, training_args, model_args):
    splits = load_splits(data_args).select_columns(["prompt", "chosen", "rejected"])
    trainer = DPOTrainer(
        model=policy(adapter_args, model_args),
        args=training_args,
        train_dataset=splits["train"],
        eval_dataset=splits["held_out"] if training_args.eval_strategy != "no" else None,
        processing_class=AutoTokenizer.from_pretrained(adapter_args.sft_adapter),
    )
    trainer.train(resume_from_checkpoint=training_args.resume_from_checkpoint)
    trainer.save_model(training_args.output_dir)
    return trainer


if __name__ == "__main__":
    main(*parse())
