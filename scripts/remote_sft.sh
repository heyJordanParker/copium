#!/usr/bin/env bash
set -euxo pipefail
export UV_PYTHON_PREFERENCE=only-managed

nvidia-smi
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"
uv sync --group gpu
uv run python scripts/run_sft.py --config "$RECIPE" --dataset_dir "data/datasets/$DATASET/sft" --output_dir "outputs/$RUN" $TRAIN_ARGS
uv run copium drafts "$DATASET" --split held_out --adapter "outputs/$RUN" $DRAFT_ARGS
