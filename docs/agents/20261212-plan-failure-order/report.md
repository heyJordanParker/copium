# plan-failure-order report

## Result

`copium plan` now lists failed sections in the order of the sections given, whatever order the planner's answers arrive in. The flaky test `test_an_answer_still_invalid_after_one_retry_is_reported_and_left_unheld` loses its race.

```diff lang="py" title="copium/plan.py"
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

`tests/fake_planner.py`: `FakePlanner` takes `hold=(held, release, times)`. A request whose first message contains `held` waits on an `asyncio.Event`. The fake sets that event once it has answered `release` `times` times. Nothing sleeps.

`tests/test_plan.py` gains `test_failures_keep_the_order_of_the_sections_given_when_answers_arrive_out_of_order`. It holds section 1001 until both attempts for section 1002 are answered, then asserts `(10, 1001)` before `(10, 1002)`.

The markers are `section 1001, a hook section` and `section 1002, a offer section`, the prompt's "The section to plan is" line. A bare `section 1001,` also matches the whole-swipe listing `[section 1001, hook]` in every prompt, which holds both sections and deadlocks.

## Evidence

- The new test on today's `plan.py`, 3 runs: 3 failed, each with `assert [(10, 1002), (10, 1001)] == [(10, 1001), (10, 1002)]`.
- After the fix, `uv run pytest tests/test_plan.py` 10 runs in a row: 18 passed each time.
- `/tmp/copium-flake-repro/repro.py` prints `[(10, 1001), (10, 1002)]` while stderr shows block 1002 failing first.
- `uv run pytest`: 92 passed.
