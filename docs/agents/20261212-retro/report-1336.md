## Retro 2026-12-12T09:36Z to 2026-12-12T13:36Z

### Earlier action items
- 2026-12-12 05:36Z finding 1 (rehearse while waiting on constructor): held. Snapshots 2026-12-12T094332Z and 2026-12-12T124255Z were pulled in mktemp folders, and the counts went to constructor.
- 2026-12-12 01:36Z finding 1 (measure a brief's rule first): held. The swipe-list brief carried the 87-page counts, and the 27B brief carried the measured parameter count and the Mac's memory.
- 2026-12-12 01:36Z finding 2 (constructor owns swipe facts): held. The census list stays constructor's; copium reads it with --swipes.
- 2026-12-12 01:36Z finding 5 (verify in mktemp): held.
- 2026-12-11 findings 1 to 5: held. No instance was rented.

### Findings, costliest first
1. **Three reports to jarvis bounced, so jarvis waited for a census that had already landed.** Question: 2. Session: d7522ce2, 13:06Z to 13:40Z. Cost: messages 17690, 17698 and 17702 dropped after 10 minutes each; jarvis's 17686 still expected the census at 14:00 UTC. Root cause: jarvis's session has no cmod plugin reaching cmod serve, so it sends but takes no mail, and loop.md's Reports section names `cmod sessions send` as the only channel. Action: loop.md Reports now writes each report jarvis cannot take to docs/agents/<YYYYMMDD>-round-<n>/status.md and resends it at the next tick; round 2's file is docs/agents/20261212-round-2/status.md.
2. **The swipe-list brief said 87 ids while the file held 80.** Question: 3. Session: d7522ce2, 12:43Z. Cost: one mismatch the builder reported; no rework. Root cause: constructor rewrote /tmp/census-passing.json at 12:43:50Z, one second before copium copied it, and the brief's count was read earlier from the same mutable path. Action: asked constructor to publish each census list under a name that never changes; copium copies a list once and states its count from the copy.
