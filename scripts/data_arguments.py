from dataclasses import dataclass, field
from pathlib import Path

from datasets import load_dataset


@dataclass
class DataArguments:
    dataset_dir: str = field(metadata={"help": "folder holding train.jsonl and held_out.jsonl, as copium build writes them"})


def load_splits(data_args):
    folder = Path(data_args.dataset_dir)
    return load_dataset("json", data_files={side: str(folder / f"{side}.jsonl") for side in ("train", "held_out")})
