# Report: Qwen3.8-27B recipe, --recipe, and the Mac recipe check

Round 2's recipe is recipes/qwen3.8-27b/sft/config_lora.yaml, and scripts/cloud_sft.sh now requires `--recipe <path>`, which reaches scripts/remote_sft.sh as `RECIPE`.

## Changes

- recipes/qwen3.8-27b/sft/config_lora.yaml: the 9B recipe with these changes:
  - `model_name_or_path: Qwen/Qwen3.8-27B`
  - `output_dir: outputs/qwen3.8-27b-sft-lora`
  - batch 1 x accumulation 16, the same 16 sequences per step as the 9B's 4 x 4
  - `gradient_checkpointing: true` in place of the 9B's `activation_checkpointing: true`
  - `per_device_eval_batch_size: 1`
  - Every LoRA field is the same, as are the epoch, the learning rate and max_length.
- scripts/check_recipe.py (new), run as `--config <recipe>`. It reads the model config from the hub. It builds the full model on the meta device, applies the recipe's LoRA, and prints the total parameters, the trainable parameters and the LoRA-wrapped module count. It then cuts the config to its first 4 layers (`layer_types` too) and builds that model with random weights on the CPU. Through `run_sft.train`, it runs one SFT step on data/datasets/smoke/sft and prints the loss. It exits 1 if the count is 0 or the loss is not finite.
- scripts/run_sft.py: `main` loads the model and calls the new `train(model, data_args, training_args, model_args)`. The training path is unchanged, and check_recipe.py now shares it.
- scripts/cloud_sft.sh:
  - `--recipe <path>` is required and is in the usage line.
  - The script passes it to the remote as `RECIPE`.
  - The offer search asks `disk_space>=150`, and `create instance` asks `--disk 150`.
- scripts/remote_sft.sh: runs `run_sft.py --config "$RECIPE"`.
- Tests:
  - `test_the_27b_recipe_keeps_the_9b_lora_and_epoch_with_one_by_sixteen_and_gradient_checkpointing`
  - `test_cloud_sft_requires_a_recipe`, which checks for the exact usage line and exit code 2
  - The never-answers-ssh test now checks that `run_sft.py --config recipes/invented/sft.yaml` reaches the remote.
- README.md: the 27B recipe, `--recipe`, and check_recipe.py.

## Evidence

- `uv run pytest`: 97 passed.
- The 3 new or changed tests, run on /tmp/copium-verify/recipe-red, a copy without the 27B recipe and without `--recipe`: 3 failed.
- `bash -n scripts/cloud_sft.sh`: passed.
- `uv run python scripts/check_recipe.py --config recipes/qwen3.8-27b/sft/config_lora.yaml`, exit 0:
  - `full model on meta: 27,362,909,696 parameters, 466,911,232 trainable, 496 LoRA-wrapped modules`
  - `4-layer step with random weights: loss 12.8314`
- The same with recipes/qwen3.5-9b/sft/config_lora.yaml, exit 0:
  - `full model on meta: 9,126,916,608 parameters, 173,113,344 trainable, 248 LoRA-wrapped modules`
  - `4-layer step with random weights: loss 13.4552`

## Notes

The meta model has 27.36B parameters, against the task's 27.78B. Of those, 0.47B are LoRA, so the base model is about 26.9B. `AutoModelForCausalLM` builds `Qwen3_5ForCausalLM`, the text model only, which is the same class run_sft.py trains. The rest of the 27.78B is the vision tower, which training never loads, so the bf16 weights on the GPU come to about 53.8 GB, not 55.6 GB.

On the Mac, the 4-layer step uses the reference PyTorch kernels for causal conv1d and the gated delta rule, so it takes about 30 s.
