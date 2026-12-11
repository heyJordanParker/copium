# One test failed once after uv lock

Outcome: wontfix

## Problem

One test failed once after `uv lock` and never again. `docs/agents/20261211-round-1/report.md` records `1 failed, 51 passed` on the first `uv run pytest` after `uv lock`, without the test's name, then 5 passing runs.

## What was run

- `uv run pytest -q`, 5 times in a row on 2026-12-11: `57 passed` each time, in 49.8 to 55.6 seconds. The suite holds 57 tests now, 52 at the time of the report.
- `pytest-randomly` is not installed (`uv pip list` shows only `pytest 9.2.0`, and `pyproject.toml`'s `dev` group is `["pytest"]`), so test order is fixed and an order dependency cannot explain one failure.
- Cold Hugging Face cache, online: `HF_HOME=$(mktemp -d) uv run pytest -q tests/test_drafts.py` printed `5 passed` in 14.6 seconds. `test_drafts_prompt_skips_qwens_thinking_block_as_training_does` downloaded the `Qwen/Qwen3.5-9B` tokenizer and passed.
- Cold Hugging Face cache, offline: the same command with `HF_HUB_OFFLINE=1` fails that test with `OSError` from `transformers`, because the tokenizer is not on disk.

## Shared state read in tests/

- `tests/serve.py`'s `serve()` binds port 0, reads the port, closes the socket, then starts uvicorn on that port. Another process can take the port in between. `tests/fake_constructor.py` and `tests/fake_planner.py` use it.
- `tests/test_drafts.py`'s `test_drafts_prompt_skips_qwens_thinking_block_as_training_does` downloads the `Qwen/Qwen3.5-9B` tokenizer on a cold cache. It fails if the network or the Hugging Face Hub fails during that first download.
- `tests/test_cloud_sft.py` measures time. `test_cloud_sft_replaces_an_instance_that_downloads_slowly` needs the fake fast host to deliver 64 MB at 5 MB/s or more, through `scripts/cloud_sft.sh`'s `downloads_fast()`, and `test_cloud_sft_runs_its_original_steps_when_the_file_changes_mid_round` sleeps 1.5 seconds before it rewrites the script. A heavily loaded machine can miss either window.
- Every other test writes under pytest's `tmp_path`. No test writes a fixed path under `/tmp`.

## Why wontfix

The failure left no test name, no traceback, and no log, and 6 runs since (5 here, 5 in the report) pass, a cold download included. Each of the three candidates above can fail only under an outside condition: a port taken in a sub-millisecond window, a network failure on the first tokenizer download, or a stalled machine. None of them was reproduced, so no root cause is proven, and a fix to any one of them would be a guess.

The first run after `uv lock` is also the run that resyncs the virtual environment and compiles every module cold. That makes the timing tests in `tests/test_cloud_sft.py` the most likely candidate, but it stays unproven.

## Solution

None now. If it recurs, rerun with `uv run pytest -q -rf` so the summary names the failed test, and reopen this design with that name.

## Files changed

None.

## Acceptance check

`uv run pytest -q` prints `57 passed`.
