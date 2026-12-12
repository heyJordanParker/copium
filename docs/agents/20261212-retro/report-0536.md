## Retro 2026-12-12T01:36Z to 2026-12-12T05:36Z

### Earlier action items
- 2026-12-12 01:36Z finding 1 (measure a brief's rule before dispatch): held, not exercised. No brief was written in the window.
- 2026-12-12 01:36Z finding 2 (constructor owns facts about swipes): held, not exercised. No design was written.
- 2026-12-12 01:36Z finding 5 (verify in a fresh mktemp folder): held. The 05:36Z pull rehearsal ran in a mktemp folder and stopped on a failed cd.
- 2026-12-11 findings 1 to 4: held. No instance was rented and no round ran.

### Findings, costliest first
1. **The Critical Path waited 4 hours on constructor, and nothing proved round 2's own steps in the meantime.** Question: 5. Session: d7522ce2, 01:36Z to 05:36Z. Cost: 8 ticks with no item moving, and round 2's pull path unproven until 05:43Z. The rehearsal then ran: `copium pull` took 422s and wrote snapshot 2026-12-12T054342Z, and on it the sales pages still carry 254 pipe_for_i sections (428 on 2026-12-11), 48 ui_lines (62), 23 star_rows (23), 19 type_mismatch (17) and 17 dup_lines (15), with 38 sales versions changed and no copy_strength yet. Root cause: loop.md has no step for a Critical Path that waits on another owner: rehearse every step that needs no GPU and no owner answer, and ask the owner for its progress against the copium-side counts. Action: queue item "A round that waits on constructor rehearses its own steps and reports progress".
