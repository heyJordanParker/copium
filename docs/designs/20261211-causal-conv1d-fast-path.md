# Qwen3.5's causal convolution runs the prebuilt Hub kernel on the GPU

Outcome: brief

## Problem

Every round pays rented GPU minutes for the slow convolution path. On the GPU, transformers logs that `causal_conv1d_fn` and `causal_conv1d_update` fall back to "its reference PyTorch implementation ... This is correct but much slower". Round 1 trained 2,382 sections for 1 epoch in about 12 minutes and drafted 206 sections in 37 minutes with batches of 16.

Installing the `causal-conv1d` package is not the way out. Its source build failed on the instance (system Python has no headers) and costs minutes per boot. PyPI ships only `causal_conv1d-1.7.0.tar.gz`, a source archive. The GitHub release v1.7.0 has prebuilt wheels for torch 2.6 to 2.10 and NGC torch 26.02 to 26.07, and none for torch 2.15.

## Root cause

transformers already has a prebuilt path, and copium loads the model in a way that skips it.

`transformers/models/qwen3_5/modeling_qwen3_5.py` decorates `causal_conv1d_fn` and `causal_conv1d_update` with `use_kernel_func_from_hub_with_fallback(name, "causal_conv1d")`, and lists both in `use_kernelized_func` on `Qwen3_5GatedDeltaNet`. `use_kernel_func_from_hub_with_fallback` in `transformers/integrations/hub_kernels.py` picks, in order:

1. A Hub kernel, when `kernelize` has swapped one into the layer's `_kernel_funcs`.
2. The `causal_conv1d` package, when it imports and the inputs are on `cuda`.
3. The torch function, with the warning above.

The Hub kernel needs three things, and copium has all three today:

- The `kernels` package. transformers 5.27.0 depends on it, and uv.lock pins `kernels` 0.19.1, inside transformers' range 0.19.1 to 0.20.0.
- `use_kernels`. `PreTrainedModel.from_pretrained` sets it to `True` when the caller passes nothing and `USE_HUB_KERNELS` is unset.
- A mapping. `_build_kernel_mapping` maps `causal_conv1d_fn` and `causal_conv1d_update` to `LayerRepository("kernels-community/mamba-ssm", version=7)` for devices `cuda`, `rocm` and `xpu`, in `Mode.TRAINING` and `Mode.INFERENCE`. It has no `cpu` entry.

`from_pretrained` ends with `set_use_kernels`, which calls `kernelize` for the device the weights sit on. copium passes no `device_map`:

- `scripts/run_sft.py` `main` calls `AutoModelForCausalLM.from_pretrained` without `device_map`.
- `scripts/run_dpo.py` `policy` does the same.
- `copium/drafts.py` `adapter_writer` calls `AutoPeftModelForCausalLM.from_pretrained(adapter, dtype="auto")`, then `model.to("cuda").eval()`.

So the weights load on the CPU, `kernelize` runs for device `cpu`, finds no mapping, and keeps the torch function. `.to("cuda")` moves the weights and does not kernelize again. `PreTrainedModel.train` kernelizes again only when the mode changes, through the `kernels_mode` setter. `adapter_writer` stays in `Mode.INFERENCE`, so drafting runs the torch path for the whole run. The Trainer's switch to `Mode.TRAINING` should kernelize again on `cuda`. The acceptance check below confirms SFT and DPO as well as drafting.

## The Hub kernel is prebuilt for the instance

`kernels` resolves `version=7` to the branch `v7` of the Hub kernel repository `kernels-community/mamba-ssm`, which has repo type `kernel`. That branch's `build/` folder holds `torch215-cu132-x86_64-linux` and `torch215-cu134-x86_64-linux`. torch 2.15.0 from PyPI pins `nvidia-cuda-runtime` 13.2.86 in uv.lock, so `kernels` picks `torch215-cu132-x86_64-linux`. The RTX PRO 6000's CUDA 13.2 driver runs it.

That build's `metadata.json` lists CUDA archs `7.5, 8.0, 8.6, 8.7, 8.9, 9.0, 10.0, 10.3, 11.0, 12.0, 12.1+PTX`. Blackwell RTX PRO 6000 is compute capability 12.0, which the list names. The build carries `_causal_conv1d/` and one prebuilt `_mamba_ssm_cuda_d62bd91.abi3.so` of 750 MB. Nothing compiles on the instance. The first load downloads that file into the Hugging Face cache.

`kernelize` runs with `KernelizeFallback.ALL`, so a failed download or a variant mismatch falls back to the torch path without an error. The acceptance check reads the kernelized functions directly for that reason.

## What the reference path costs

Qwen3.5-9B has 32 layers. 24 of them are `linear_attention` layers, each a `Qwen3_5GatedDeltaNet` with a depthwise convolution of kernel size 4 (`linear_conv_kernel_dim`). `Qwen3_5GatedDeltaNet.forward` calls `causal_conv1d_forward` once per layer:

- Training and prompt prefill call `causal_conv1d_fn` once per layer, 24 calls per forward pass. The torch path runs `F.conv1d` with padding 3, a slice, and `ACT2FN["silu"]` as separate kernels, and autograd stores each output for the backward pass. The fused kernel does it in one launch each way.
- Each generated token calls `causal_conv1d_update` once per layer, 24 calls per token. The torch path runs `torch.cat`, `conv_state.copy_`, `F.conv1d`, a slice, SiLU and a dtype cast, about 6 kernels per layer, about 144 small launches per token step. The fused kernel updates the state in place in one launch per layer.

Decoding small batches is bound by kernel launches, so drafting gains more than training. The size of the gain is not measured. The acceptance check measures it on the next round.

## Solution

Load the model straight onto the GPU, so `from_pretrained` kernelizes for `cuda`. Pass `device_map="cuda"` in the three loaders:

```diff lang="python" title="scripts/run_sft.py"
-    model = AutoModelForCausalLM.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision, dtype=model_args.dtype, attn_implementation=model_args.attn_implementation)
+    model = AutoModelForCausalLM.from_pretrained(model_args.model_name_or_path, revision=model_args.model_revision, dtype=model_args.dtype, attn_implementation=model_args.attn_implementation, device_map="cuda")
```

`scripts/run_dpo.py` `policy` gets the same `device_map="cuda"` argument on `AutoModelForCausalLM.from_pretrained`.

```diff lang="python" title="copium/drafts.py"
-    model = AutoPeftModelForCausalLM.from_pretrained(adapter, dtype="auto")
-    model.to("cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu").eval()
+    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
+    model = AutoPeftModelForCausalLM.from_pretrained(adapter, dtype="auto", device_map=device).eval()
```

`run_sft.py` and `run_dpo.py` run only on the GPU, so `"cuda"` is fixed there. The Mac runs only the smoke recipe, through `adapter_writer`, which keeps its device choice.

pyproject.toml's `gpu` group does not change. `causal-conv1d` stays out, and `kernels` already arrives with transformers. `scripts/cloud_sft.sh` and `scripts/remote_sft.sh` do not change.

## Files changed

- `scripts/run_sft.py`
- `scripts/run_dpo.py`
- `copium/drafts.py`

## Acceptance check

On the GPU instance, after `uv sync --group gpu`, load the model the way `run_sft.py` will and list the kernelized convolution functions:

```sh
uv run python -c "import torch; from transformers import AutoModelForCausalLM; from kernels import get_kernelized_layers; m = AutoModelForCausalLM.from_pretrained('Qwen/Qwen3.5-9B', dtype=torch.bfloat16, device_map='cuda'); f = get_kernelized_layers(m).funcs; print(sorted({(n, str(k.repo)) for (_, n), k in f.items() if n.startswith('causal_conv1d')}), len(f))"
```

The expected output names both functions from `kernels-community/mamba-ssm`, then a count of at least 48, one per function on each of the 24 linear attention layers:

```
[('causal_conv1d_fn', '`kernels-community/mamba-ssm` (revision: version 7), layer `causal_conv1d_fn`'), ('causal_conv1d_update', '`kernels-community/mamba-ssm` (revision: version 7), layer `causal_conv1d_update`')] 48
```

An empty list means the Hub kernel failed to load and the torch path is still in use.

The next round's SFT, DPO and `copium drafts` logs on the GPU must not contain this line:

```
`causal_conv1d_fn` is falling back to its reference PyTorch implementation because `causal_conv1d` is either not installed or doesn't support the device or the arguments of the inputs. This is correct but much slower.
```

nor the same line for `causal_conv1d_update`. Compare the round's SFT time and drafting time against round 1's 12 minutes and 37 minutes.

## Sources

- https://huggingface.co/kernels-community/mamba-ssm, branch `v7`, `build/` and `build/torch215-cu132-x86_64-linux/metadata.json`
- https://pypi.org/project/causal-conv1d/
- https://github.com/Dao-AILab/causal-conv1d/releases/tag/v1.7.0
- https://huggingface.co/Qwen/Qwen3.5-9B/blob/main/config.json
