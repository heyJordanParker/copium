# Conv fast path report

The three model loaders now load the model straight onto its device with `device_map`, so transformers kernelizes for that device. On the GPU, that device is `cuda`, where `kernels-community/mamba-ssm` applies. The GPU proof is the orchestrator's next smoke round. Nothing rented a GPU here.

## Deviation: run_sft.py and run_dpo.py pass "cuda" only when CUDA is present

The brief fixes `device_map="cuda"`. The Mac pre-flight runs `scripts/run_sft.py` on this Mac, where `device_map="cuda"` fails, because the Mac has no CUDA. So `run_sft.py` has `gpu_device_map()`, which returns `"cuda"` when `torch.cuda.is_available()` and `None` otherwise. `run_dpo.py` imports it. On the GPU instance, both pass `device_map="cuda"` exactly as the brief says. On the Mac, they load as before.

## Changes

```text
scripts/run_sft.py   + gpu_device_map(); from_pretrained(..., device_map=gpu_device_map())
scripts/run_dpo.py   ~ policy(): from_pretrained(..., device_map=gpu_device_map())
copium/drafts.py     ~ adapter_writer(): AutoPeftModelForCausalLM.from_pretrained(adapter, dtype="auto", device_map=device).eval(), no .to()
.claude/skills/verify/features/cloud-round.md   + round logs hold no "falling back to its reference PyTorch implementation" line
tests/test_drafts.py + test_adapter_writer_loads_the_model_straight_onto_its_device
```

## Evidence

- `uv run pytest`: 61 passed.
- `test_adapter_writer_loads_the_model_straight_onto_its_device` makes CUDA absent and MPS present, and replaces `from_pretrained` with a recorder. It asserts the one load was `{"dtype": "auto", "device_map": "mps"}`. The fake model raises if `.to()` is called.
- The Mac pre-flight from `.claude/skills/verify/features/preflight.md` ran in `/tmp/copium-verify/conv-fast-path`:
  - Train: exit 0. It printed `dropped 1589 train and 154 held_out examples longer than max_length` and finished 2 steps.
  - Draft through the new `device_map="mps"` load: exit 0. It printed `drafted 3 held_out`. `dpo/` holds only `held_out.jsonl`, with 3 lines, 0 containing `think`, each carrying its adapter.
