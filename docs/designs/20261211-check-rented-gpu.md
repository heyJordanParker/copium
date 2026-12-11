# cloud_sft.sh rejects an instance whose GPU is not one RTX PRO 6000 WS

Outcome: brief

## Problem

A full round must train on a 96 GB RTX PRO 6000 WS. `scripts/cloud_sft.sh` trusts that the offer it rents is that card, and never looks at the card the instance actually has.

Earlier today SkyPilot rented an RTX 5090 (32 GB) while it reported an RTX PRO 6000 (96 GB). The current `vastai search offers` query is exact. If the query or Vast's search ever drifts, a full round would load a 9B model onto a card that cannot hold it, and spend GPU money on setup, upload, and install before it fails out of memory.

## Root cause

`main()` in `scripts/cloud_sft.sh` takes offer ids from `vastai search offers "$offers"`, and the loop runs `rent && downloads_fast && break` on each. `rent()` creates the instance and waits until `actual_status` is `running` and ssh answers. `downloads_fast()` checks only download speed. Nothing between the search and `remote_sft.sh` reads the GPU of the rented instance, so the search filter is the only guard.

## Solution

Add one function, `right_gpu()`, next to `downloads_fast()`, and put it in the loop:

```diff lang="bash" title="scripts/cloud_sft.sh"
-  rent && downloads_fast && break
+  rent && right_gpu && downloads_fast && break
```

`right_gpu()` reads `vastai show instance "$instance" --raw` and passes when `gpu_name` is `RTX PRO 6000 WS`, `num_gpus` is 1, and `gpu_ram` is at least 90000 (megabytes). It prints `offer $offer has <num_gpus>x <gpu_name> with <gpu_ram> MB` to stdout on a pass, and to stderr with `, not 1x RTX PRO 6000 WS` on a fail, and returns 1.

A failed `right_gpu()` falls into the loop's existing rejection branch, the same path a slow download takes today. That branch calls `destroy()`, which runs `vastai destroy instance "$instance" -y` and confirms through `vastai show instances --raw` that the instance is gone. It then appends the offer to the rejected-offers file and moves on to the next offer. No new rejection code is needed.

It runs before `downloads_fast()`, because it costs one API call and the speed probe costs a 64 MB transfer.

The fields come from Vast's machine record. `vastai search offers 'gpu_name=RTX_PRO_6000_WS num_gpus=1 datacenter=true' --raw` returns `gpu_name: "RTX PRO 6000 WS"`, `gpu_ram: 97887`, `num_gpus: 1` on the first offer. `vastai show instance --help` lists no field selection, so the check parses the whole `--raw` record with `python3`, as `rent()` already does for `actual_status`. `vastai show instances --raw` printed `[]`, so the instance record was not observed live. The implementer confirms on the first real rental that `show instance --raw` carries `gpu_name`, `gpu_ram`, and `num_gpus`, and the fake follows those names.

## Files changed

- `scripts/cloud_sft.sh`: add `right_gpu()` and put it in the rent loop.
- `tests/test_cloud_sft.py`: the fake `vastai` reports a GPU per instance, and one new test.

## Acceptance check

The fake `vastai` in `tests/test_cloud_sft.py` answers `show instance <id>` with `actual_status`, `gpu_name`, `gpu_ram`, and `num_gpus`. A new `start_with_fakes` argument, `wrong_gpu_instances`, names instance ids that report `gpu_name: "RTX 5090"`, `gpu_ram: 32607`. Every other instance reports `RTX PRO 6000 WS` with `97887`.

```python title="tests/test_cloud_sft.py"
def test_cloud_sft_replaces_an_instance_with_another_gpu_and_remembers_its_offer(tmp_path):
    result, calls = run_with_fakes(tmp_path, wrong_gpu_instances="42", remote_exit=0)
    assert "not 1x RTX PRO 6000 WS" in result.stderr
    assert "destroy instance 42 -y" in calls
    assert (tmp_path / "rejected").read_text().split() == ["7"]
    assert any(call.startswith("create instance 8 ") for call in calls)
    assert not any(call.startswith("ssh root@host42 ") and "copium-probe" in call for call in calls)
    assert any(call.startswith("ssh root@host43 ") and "remote_sft.sh" in call for call in calls)
    assert result.returncode == 0
```

`uv run pytest -q tests/test_cloud_sft.py` passes every test. Before the script change, the new test fails on `"not 1x RTX PRO 6000 WS" in result.stderr`, because the round trains on instance 42.
