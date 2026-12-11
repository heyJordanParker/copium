# copium plan reports failures in completion order, so one test flakes

Outcome: root cause proven, fix proposed

## What fails

`tests/test_plan.py::test_an_answer_still_invalid_after_one_retry_is_reported_and_left_unheld[not json]` failed once in 7 full `uv run pytest` runs on 2026-12-12 (run 7, `1 failed, 80 passed`, log in `/tmp/copium-flake-7.log`):

```
>       assert [(v, b) for v, b, _ in failures] == [(10, 1001), (10, 1002)]
E       assert [(10, 1002), (10, 1001)] == [(10, 1001), (10, 1002)]
tests/test_plan.py:129: AssertionError
```

Runs 1 to 6 passed (66 tests in runs 1 to 3, 81 in runs 4 to 6, because another agent added tests meanwhile). Run 6 ran under 4 `yes > /dev/null` processes. Run 7 ran unloaded. The loop stopped at the first failure.

The earlier failures with no name, including the one closed as wontfix in `docs/designs/20261211-flaky-test-after-uv-lock.md`, left no log, so no run ties them to this test. This test's 4 parametrized cases each make the same race, and none of them depends on load.

## Root cause

`copium/plan.py`'s `plan_sections` starts one `plan_one` coroutine per section through `asyncio.gather`, and up to `IN_FLIGHT = 2` of them call the planner at once. Each `plan_one` that gives up appends `(versionId, blockId, problem)` to the shared list `failures` when its last answer arrives. So `failures` holds sections in the order their planner answers came back, not in the order of the sections given. Answers from `tests/fake_planner.py`'s `FakePlanner` both take about 20 ms (`asyncio.sleep(0.02)`), so with the 2 sections of `record(1)` the second section's answer sometimes lands first. The test asserts the section order.

The `--format` CLI path (`copium/cli.py`'s `run_plan`) prints the same list, so a User sees failures in a different order on each run too.

## Failing on demand

`/tmp/copium-flake-repro/repro.py` subclasses `FakePlanner` so a request for section 1001 (its prompt holds `section 1001, a hook section`) waits 200 ms more before the normal answer, then runs `plan.plan([record(1)], ...)` with the answer `"not json"` 5 times:

```
uv run python -I /tmp/copium-flake-repro/repro.py  ->  [(10, 1002), (10, 1001)] in 5 of 5 runs
```

That is the exact list from the failed run. The fake's 20 ms wait is the window the race uses. Any delay that makes block 1001's last answer arrive after block 1002's reproduces it.

## Solution

`plan_sections` will return failures in the order of the sections given, whatever the order the answers arrive in. `asyncio.gather` already returns results in its arguments' order, so `plan_one` will return its failure tuple, or `None` once its plan is written, and `plan_sections` will keep the tuples that are not `None`:

```diff lang="py" title="copium/plan.py"
 async def plan_sections(sections, client, model, plans_path):
     template = PROMPT_TEMPLATE
     gate = asyncio.Semaphore(IN_FLIGHT)
-    failures = []
 ...
         else:
-            failures.append((record["versionId"], block["id"], problem))
             print(f"version {record['versionId']} block {block['id']}: {problem}", file=sys.stderr)
-            return
+            return (record["versionId"], block["id"], problem)
 ...
-    await asyncio.gather(*(plan_one(r, b) for r, b in sections))
-    return failures
+    results = await asyncio.gather(*(plan_one(r, b) for r, b in sections))
+    return [failure for failure in results if failure is not None]
```

The fix adds no sleep and no retry to the test, and the test stays as it is. A new test in `tests/test_plan.py` will pin the order the way the repro does: a `FakePlanner` that answers section 1001 after section 1002, without a sleep, by holding 1001's response until 1002's request has been answered (an `asyncio.Event` the fake sets when it answers 1002). It asserts `failures` lists `(10, 1001)` before `(10, 1002)`. On the current code it fails every run.

## Files changed

- `copium/plan.py`: `plan_sections` and `plan_one` as above.
- `tests/fake_planner.py`: a way to hold one section's answer until another's has gone out.
- `tests/test_plan.py`: the new order test.

## Acceptance check

- The new order test fails on the current `copium/plan.py` and passes after the fix.
- `/tmp/copium-flake-repro/repro.py` prints `[(10, 1001), (10, 1002)]` 5 of 5 times after the fix.
- `uv run pytest` passes 15 runs in a row, 5 of them under 4 `yes > /dev/null` processes.
