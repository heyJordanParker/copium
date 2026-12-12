Story:
The loop's tick told the orchestrator to act on a stalled builder that had no work: the builder had replied DONE at 18:42Z and its session was compacting while idle, which cmod reports as process status `running`.

Business:
.claude/loop/tick.py marks a lane stalled when cmod reports its process `running` with no new message for 30 minutes. Decided: a lane can only be stalled while its queue line's `next:` names a brief marked `(running)`; a lane whose `next:` holds no `(running)` brief prints `idle <minutes> min` whatever its process status. No paid spend.

Goal:
.claude/loop/tick.py <- stalled only with a (running) brief on the lane's queue line

Verification:
- With the current queue (both lanes' `next:` hold no `(running)` brief), `python3 .claude/loop/tick.py` prints both lanes idle and `ACT FIRST: nothing`.
- With a copy of the queue whose builder line ends `next: docs/agents/x/task.md (running)` and the builder's process reported running with no message for 30 minutes, the lane prints stalled. Show both runs in report.md.

Architecture:
* .claude/loop/tick.py, .claude/loop/queue.md, the tick and the lanes it reads

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
