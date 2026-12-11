# The SFT recipe trains 1 epoch

Outcome: brief

## Problem

Epoch 2 buys nothing on held-out loss. Round 1 trained `recipes/qwen3.5-9b/sft/config_lora.yaml` for 2 epochs. Held-out eval loss went 1.704 (epoch 0.34), 1.654 (0.67), 1.627 (1.0), 1.631 (1.34), 1.629 (1.68), 1.624 (2.0). Train loss fell from 2.09 to 1.40 over the same run.

The second epoch costs half the GPU time of a round, and moves held-out loss by 0.003. The widening gap between train and held-out loss says the second epoch memorizes the swipes instead of learning the style.

## Root cause

`recipes/qwen3.5-9b/sft/config_lora.yaml` sets `num_train_epochs: 2`. `scripts/run_sft.py`'s `parse()` reads it into TRL's `SFTConfig`, and nothing else bounds training length. No test pins the epoch count, so the value was never checked against a held-out curve.

## Solution

Set `num_train_epochs: 1` in `recipes/qwen3.5-9b/sft/config_lora.yaml`. Every other key stays. The cosine schedule then decays to zero at the end of epoch 1, which is where held-out loss already sat at 1.627.

```diff lang="yaml" title="recipes/qwen3.5-9b/sft/config_lora.yaml"
-num_train_epochs: 2
+num_train_epochs: 1
```

Add one assertion to `test_qwen_recipes_train_a_bf16_lora_then_dpo_on_the_sft_adapter` in `tests/test_recipes.py`:

```diff lang="python" title="tests/test_recipes.py"
     assert sft_training.output_dir == "outputs/qwen3.5-9b-sft-lora"
+    assert sft_training.num_train_epochs == 1
```

## Files changed

- `recipes/qwen3.5-9b/sft/config_lora.yaml`
- `tests/test_recipes.py`

## Acceptance check

`uv run pytest -q tests/test_recipes.py` prints `4 passed`. Before the recipe change, the same command fails `test_qwen_recipes_train_a_bf16_lora_then_dpo_on_the_sft_adapter` with `assert 2.0 == 1`.
