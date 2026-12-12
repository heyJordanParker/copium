## Retro 2026-12-11T14:02Z to 2026-12-11T21:36Z

The first retro, so the window starts when the session started. Sessions read: copium d7522ce2, copium-builder 9d4da248, triage dcee4a17, triage b0807464. Vast spend in the window: $4.00, per `vastai show invoices`.

### Earlier action items

- None. This is the first retro.

### Findings, costliest first

1. **Four rented hosts were unusable, and a fifth stalled the adapter download.** Question: 2. Session: d7522ce2, 15:20Z to 16:15Z. Cost: $1.34 of rented time (instances 65303617 $0.26, 65305523 $0.01, 65306958 $0.15, 65307388 $0.10, and smoke host 65297036 $0.83 with its 22-minute stalled copy), about 1 hour of round 1 delay, 3 launches redone. Root cause: the first offer search trusted Vast's listed `inet_up` and accepted residential hosts, and scripts/cloud_sft.sh had no check of the real download rate or of ssh reachability before it trained. Action: landed during the window. The search requires `datacenter=true`, a 64 MB probe rejects a host below 5 MB/s, and an unreachable host is destroyed and recorded in `/tmp/copium-rejected-offers`, all covered by tests/test_cloud_sft.py. The datacenter host in round 1 downloaded at 9.3 MB/s.

2. **SkyPilot rented an RTX 5090 while reporting an RTX PRO 6000.** Question: 2. Session: d7522ce2, 14:41Z. Cost: $0.07, 2 launches redone, and a provisioning tool replaced. Root cause: the cloud path was chosen on `sky check` and a dry run, and nothing compared the GPU Vast actually rented with the GPU requested. The vastai CLI search fixed this case, and no check catches a wrong GPU if the search ever drifts. Action: queue item "A rented instance is never checked for the GPU the round asked for".

3. **The teardown prompt left an instance billing.** Question: 2. Session: d7522ce2, 14:54Z. Cost: $0.19, and one manual destroy. Root cause: `vastai destroy instance` asks `[y/N]`, the script ran it with no terminal, and no test ran the teardown. Action: landed during the window. Teardown passes `-y`, confirms the instance is gone, and prints `STILL BILLING` otherwise, with a test that fails on the old script.

4. **A builder edit landed in scripts/cloud_sft.sh while a round ran from it.** Question: 2. Session: d7522ce2, 16:15Z. Cost: one rental destroyed by hand ($0.10, counted in finding 1). Root cause: the orchestrator dispatched an edit to the running script, and bash reads a script as it runs. Action: landed during the window. The script wraps its body in `main()`, with a test, and loop.md forbids editing it while a round runs.

5. **A triage agent's commit swept in files another agent had staged, and it rewrote HEAD by hand to undo that.** Question: 3. Session: b0807464, 18:40Z. Cost: one hand-rewritten commit, checked after. Root cause: the triage dispatch said `git add <file>` then `git commit`, which commits everything already staged. `git commit -- <file>` commits that one path. Action: queue item "A triage commit can sweep in another agent's staged files".

### Priority

The Critical Path went first: the smoke round, then round 1, then the review page, then the loop. No work waited without an owner. The builder sat idle from 19:00Z on, because every open item waits on Jordan's marks or constructor's OCR fix.
