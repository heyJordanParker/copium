Story:
A round spends real money. If Vast ever rents a smaller GPU than the round asked for, the round trains a 9B model on a card that cannot hold it and pays for the failure. Earlier today a provisioning tool rented an RTX 5090 while reporting an RTX PRO 6000.

Business:
Read docs/designs/20261211-check-rented-gpu.md. It is the brief, and its Solution is decided: `right_gpu()` reads the rented instance's record and rejects it through the loop's existing rejection path, before the speed probe. `gpu_name` is confirmed on a live instance: `vastai show instances --raw` printed `gpu_name: RTX PRO 6000 WS` for instance 65295349 today. Nothing rents a GPU in this Task, and no round runs now, so editing scripts/cloud_sft.sh is safe.

Goal:
```text
scripts/cloud_sft.sh     + right_gpu(): gpu_name "RTX PRO 6000 WS", num_gpus 1, gpu_ram >= 90000, else prints "offer <offer> rented <gpu_name> with <gpu_ram> MB, not an RTX PRO 6000 WS" and returns 1
                         ~ the offer loop runs rent && right_gpu && downloads_fast && break
tests/test_cloud_sft.py  + the test the brief names
.claude/skills/verify/features/cloud-round.md   ~ names the GPU check
```

Verification:
- `uv run pytest` passes, including the new test, which fails on today's script.
- `bash -n scripts/cloud_sft.sh` passes.

Architecture:
* docs/designs/20261211-check-rented-gpu.md, the brief
* scripts/cloud_sft.sh, tests/test_cloud_sft.py, the script and its fake-host tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
