## Retro 2026-12-12T05:36Z to 2026-12-12T09:36Z

### Earlier action items
- 2026-12-12 05:36Z finding 1 (rehearse while waiting on constructor): held. The 09:36Z retro pulled snapshot 2026-12-12T094332Z in a mktemp folder and counted its filter drops.
- 2026-12-12 01:36Z findings 1, 2 and 5: held, not exercised. No brief or design was written; the rehearsal ran in a mktemp folder.
- 2026-12-11 findings 1 to 5: held. No instance was rented and no round ran.

### Findings, costliest first
1. **The rehearsal's snapshot path came from `ls`, which prints decorated output in this shell, so the first count failed.** Question: 2. Session: d7522ce2, 09:44Z. Cost: one rerun of a 2-second count. Root cause: the command parsed `ls` output instead of using the snapshot name `copium pull` writes. Action: none filed; the cost is one rerun, and the next rehearsal reads the path from `data/snapshots/*/` with a glob.

Round 2 waited the whole window on jarvis's spot check of constructor's 20-page sample and the re-cut after it. The 09:43Z snapshot matches the 05:43Z one: sales pages carry pipe_for_i 254, ui_lines 48, star_rows 22, type_mismatch 19, dup_lines 13, and no copy_strength, so the re-cut has not started.
