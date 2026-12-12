# Tick marks a lane stalled only while it holds a running brief

Done. In .claude/loop/tick.py, `lanes()` now also returns whether the lane's queue line holds `(running)` after its first `next:`.

A lane prints `stalled <minutes> min` only when all three hold:

- the brief after `next:` is marked `(running)`
- cmod reports the lane's process as `running`
- the lane has had no message for 30 minutes

Every other lane prints `idle <minutes> min`, whatever its process status.

`tick.py` also takes an optional queue path as its first argument (`python3 .claude/loop/tick.py [queue.md]`). That is what lets the second run below read a copy of the queue.

## Evidence

Current queue, where neither lane's `next:` holds a `(running)` brief:

```text
$ python3 .claude/loop/tick.py
LANES:
  review  271ac569-6828-48f2-8e57-e565eefcb2ae  idle 0 min
  builder  9d4da248-827d-4657-8e5b-62239aa78977  idle 1 min
ACT FIRST: nothing
```

A copy of the queue at `/tmp/copium-tick/queue.md`, whose builder line ends `next: docs/agents/x/task.md (running)`. A fake `cmod` on `PATH` reports both lanes' processes `running` with `lastAt` 45 minutes ago:

```text
$ PATH=/tmp/copium-tick/bin:$PATH python3 .claude/loop/tick.py /tmp/copium-tick/queue.md
LANES:
  review  271ac569-6828-48f2-8e57-e565eefcb2ae  idle 45 min
  builder  9d4da248-827d-4657-8e5b-62239aa78977  stalled 45 min
ACT FIRST: lane builder stalled
```

In that run, the review lane's process is also `running` with no message for 45 minutes. It prints idle because its line holds no `(running)` brief.
