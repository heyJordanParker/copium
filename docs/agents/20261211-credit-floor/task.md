Story:
Jordan set a $22 cap on Vast spend from a $25 credit, and reviews each round's page after it opens. Rounds run while he is away, so the cap must hold without anyone watching.

Business:
Decision: scripts/cloud_sft.sh holds the cap before and during a round. Before renting, it refuses unless the Vast credit minus the round's estimated cost stays at or above $3.00. While the round runs, it stops the round itself once the credit falls to $3.00.
Precedent: a cloud budget's hard stop: a check before any resource is created, plus an action that shuts resources down when spend reaches the limit.
First principles: a round costs $4 to $6, so a check of the credit alone lets a round start at $3.50 and end below zero. The estimate is the offer's hourly price times the round's maximum hours. Round 1 took 1 h 25 min from rental to destroy, so the default maximum is 2 hours, and `--max-hours` sets another.
No round runs now, so editing scripts/cloud_sft.sh is safe. Nothing rents a GPU in this Task.

Goal:
```text
scripts/cloud_sft.sh     + --max-hours <h>, default 2
                         ~ before each rent: estimate = offer dph_total x max hours; when credit - estimate < 3.00, skip that offer with "offer <offer> at $<dph>/h for <h> h leaves $<left>, under the $3.00 floor"; when no offer fits, exit 1 renting nothing
                         ~ while streaming the log, read the credit at most once a minute; at or under 3.00, print "credit $<credit> reached the $3.00 floor: stopping the round", copy back whatever drafts exist, and exit 1, so the trap destroys the instance
                         ~ when the round passes its max hours, print "round passed <h> h: stopping" and stop the same way
tests/test_cloud_sft.py  + the fake vastai reports a credit and a dph; tests: an offer whose estimate breaks the floor is skipped and the next one fits; no offer fits, so exit 1 and no create call; the credit falls to the floor mid-round, so the round stops, the instance is destroyed, and existing drafts come back
```

Verification:
- `uv run pytest` passes, and each new test fails on today's script.
- `bash -n scripts/cloud_sft.sh` passes.

Architecture:
* scripts/cloud_sft.sh, tests/test_cloud_sft.py, the script and its fake-host tests

Process:
1. Read every file marked * in the Architecture block
2. Implement against the Goal, one file at a time
3. Use /prove before you report done, writing report.md beside task.md
4. Reply only once, when you finish or are blocked: `DONE <report.md path>` or `BLOCKED <the one thing you need>`. Send it with `cmod sessions send d7522ce2 "<reply>"`.

Queue:
GOAL INVALIDATED: jarvis showed a credit check before renting still lets a round end below zero. The Goal above replaces the one you started.
