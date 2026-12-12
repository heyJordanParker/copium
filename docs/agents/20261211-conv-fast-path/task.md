Story:
Every round rents a GPU by the minute. Round 1 spent 37 minutes drafting 206 sections, and transformers ran Qwen3.5's short convolution on its slow PyTorch path the whole time. A prebuilt kernel exists, so the next round should draft faster for the same money.

Business:
Read docs/designs/20261211-causal-conv1d-fast-path.md. It is the brief, and its Solution is decided: load each model straight onto its device with `device_map`, so transformers swaps in the prebuilt `kernels-community/mamba-ssm` kernel. pyproject.toml, scripts/cloud_sft.sh and scripts/remote_sft.sh do not change. Nothing rents a GPU in this Task. The orchestrator proves the kernel on the GPU in the next smoke round.

Goal:
```text
scripts/run_sft.py   ~ from_pretrained(..., device_map="cuda")
scripts/run_dpo.py   ~ policy(): from_pretrained(..., device_map="cuda")
copium/drafts.py     ~ adapter_writer(): AutoPeftModelForCausalLM.from_pretrained(adapter, dtype="auto", device_map=<the device it already picks>).eval(), with no .to() after
.claude/skills/verify/features/cloud-round.md   ~ the smoke and full round logs contain no "falling back to its reference PyTorch implementation" line
```

Verification:
- `uv run pytest` passes.
- The Mac pre-flight from .claude/skills/verify/features/preflight.md still drafts 3 held-out sections with the tiny model on this Mac, through the new `device_map` path.
- A test pins that adapter_writer passes its device as `device_map` to `from_pretrained` and never calls `.to()` on the model.

Architecture:
* docs/designs/20261211-causal-conv1d-fast-path.md, the brief
* scripts/run_sft.py, scripts/run_dpo.py, copium/drafts.py, the three loaders
* tests/test_drafts.py, .claude/skills/verify/features/preflight.md, the tests and the pre-flight

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
