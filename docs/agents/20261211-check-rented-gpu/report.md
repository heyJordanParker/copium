# check-rented-gpu report

## Result

`scripts/cloud_sft.sh` has a new function, `right_gpu()`. It runs after `rent` and before `downloads_fast`:

```diff lang="bash" title="scripts/cloud_sft.sh"
-  rent && downloads_fast && break
+  rent && right_gpu && downloads_fast && break
```

`right_gpu()` reads `vastai show instance "$instance" --raw`. It passes when all of these hold:

- `gpu_name` is `RTX PRO 6000 WS`
- `num_gpus` is 1
- `gpu_ram` is at least 90000

On a pass it prints `offer <offer> rented <gpu_name> with <gpu_ram> MB` to stdout. On a fail it prints `offer <offer> rented <gpu_name> with <gpu_ram> MB, not an RTX PRO 6000 WS` to stderr and returns 1. The loop's existing branch then destroys the instance, appends the offer to the rejected-offers file, and rents the next offer.

The message wording follows task.md's Goal. The brief's wording `not 1x RTX PRO 6000 WS` is not used, so the test asserts the full task.md line.

## Changes

- `tests/test_cloud_sft.py`: the fake `vastai` answers `show instance <id>` with `gpu_name`, `gpu_ram` and `num_gpus`. A new `wrong_gpu_instances` argument makes the named instances report `RTX 5090` with 32607 MB. New test `test_cloud_sft_replaces_an_instance_with_another_gpu_and_remembers_its_offer`, with the brief's assertions.
- `.claude/skills/verify/features/cloud-round.md`: a Gotchas line names the GPU check and its two printed lines.

## Evidence

- New test before the script change: `uv run pytest -q tests/test_cloud_sft.py` gave 1 failed, 7 passed. The failure was the new test at its stderr assertion.
- After the change: `uv run pytest` gave 62 passed.
- `bash -n scripts/cloud_sft.sh` exited 0.
- Nothing rented a GPU.
