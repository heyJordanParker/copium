Story:
Round 2 trains Jordan's writer on Qwen/Qwen3.8-27B instead of Qwen/Qwen3.5-9B. A public writing fine-tune of the 27B moved it from #45 to #20 on EQ-Bench Creative Writing, and the 9B is on no writing board. Before any GPU is rented, the 27B recipe must be proven on the Mac, and the cloud round must be able to run it on one RTX PRO 6000 (96 GB) inside the $22 cap.

Business:
Decision: recipes/qwen3.8-27b/sft/config_lora.yaml is round 2's recipe, and scripts/cloud_sft.sh takes the recipe as a required `--recipe <path>`, passed through to scripts/remote_sft.sh, so every round names the model it trains.
Precedent: Hugging Face alignment-handbook, one recipe folder per base model (recipes/<model>/sft/config_*.yaml) run by one training script.
First principles: the writer's copy quality is capped by the base model, and the 27B is the one with public evidence that writing fine-tunes lift it. The recipe copies the 9B recipe's LoRA (bf16, r 64, alpha 128, dropout 0.05, the same target regex, 1 epoch, lr 1e-4, max_length 4096) so only the base model changes between rounds.
Measured facts: Qwen/Qwen3.8-27B is `Qwen3_5ForConditionalGeneration`, model_type qwen3_5 (the 9B's family), hidden_size 5120, 64 layers with full attention every 4th, 27,781,427,952 parameters, so its bf16 weights take about 55.6 GB. The Mac has 64 GB of memory and 81 GB of free disk, and Metal's working set is about 48 GB, so a step with the real weights does not fit on the Mac. The Mac proof therefore runs the real config: the full 64-layer model on the meta device for the LoRA wiring, and the same architecture cut to its first 4 layers with random weights for one real training step.
Memory on the 96 GB card: weights 55.6 GB, so the recipe uses per_device_train_batch_size 1, gradient_accumulation_steps 16 (the same 16 sequences per step as the 9B's 4 x 4) and gradient_checkpointing true.
The rented disk holds the weights, the uv cache and the adapter, so the offer search asks disk_space>=150 instead of 100.
Never put swipe text in a test or a fixture. Nothing rents a GPU in this Task.

Goal:
```text
recipes/qwen3.8-27b/sft/config_lora.yaml  + the 9B recipe with model_name_or_path Qwen/Qwen3.8-27B, batch 1, accumulation 16, gradient_checkpointing true, output_dir outputs/qwen3.8-27b-sft-lora
scripts/check_recipe.py   + --config <recipe>: loads the model config from the hub; builds the full model on the meta device, applies the recipe's LoRA, prints total and trainable parameters and the count of LoRA-wrapped modules; then builds the same config with its first 4 layers, random weights, on the CPU, and runs one SFT step through scripts/run_sft.py's training path on data/datasets/smoke, printing the loss
scripts/cloud_sft.sh      ~ --recipe <path> required; disk_space>=150
scripts/remote_sft.sh     ~ runs run_sft.py with the recipe it is given
tests/test_recipes.py     + the 27B recipe keeps the 9B recipe's LoRA and 1 epoch, with batch 1 x accumulation 16 and gradient checkpointing
tests/test_cloud_sft.py   ~ --recipe reaches the remote command; a round without --recipe exits with the usage line
README.md                 ~ the 27B recipe, --recipe, and scripts/check_recipe.py
```

Verification:
- `uv run pytest` passes, and each new test fails before its code exists.
- `uv run python scripts/check_recipe.py --config recipes/qwen3.8-27b/sft/config_lora.yaml` on the Mac prints a LoRA-wrapped module count above 0 for the full 64-layer model, and a finite loss for the 4-layer step.
- The same command with recipes/qwen3.5-9b/sft/config_lora.yaml also passes.
- `bash -n scripts/cloud_sft.sh` passes.

Architecture:
* recipes/qwen3.5-9b/sft/config_lora.yaml, the recipe to copy
* scripts/run_sft.py, scripts/cloud_sft.sh, scripts/remote_sft.sh, the training and cloud path
* tests/test_recipes.py, tests/test_cloud_sft.py, the tests you extend

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
