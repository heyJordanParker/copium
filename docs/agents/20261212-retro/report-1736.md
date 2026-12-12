## Retro 2026-12-12T13:36Z to 2026-12-12T17:36Z

### Earlier action items
- 2026-12-12 13:36Z finding 1 (bounced reports go to a status file): recurred, then replaced. jarvis's mail works again since 15:30Z, and jarvis ruled every report goes by mail, never a status file (loop.md Reports).
- 2026-12-12 13:36Z finding 2 (immutable census lists): held. constructor publishes /tmp/census-passing-<HHMM>.json.
- 2026-12-12 earlier findings (measure a brief's rule first, verify in mktemp, constructor owns swipe facts): held.

### Findings, costliest first
1. **I offered Jordan a way to relax a quality gate.** Question: 1. Session: d7522ce2, 15:15Z. Cost: one correction from Jordan ("refuse until the quality is HIGH, not until we can compromise everything"). Root cause: no line in loop.md forbade trading a gate for progress. Action: landed at 15:25Z, loop.md Decisions opens with "A quality gate is never relaxed, worked around, or traded to unblock a round", and a memory holds it for every session.
2. **Jordan had to ask for the code to be synced to GitHub.** Question: 1. Session: d7522ce2, 15:30Z. Cost: one correction; 70 files sat uncommitted. Root cause: loop.md Standing approval said "Never push", so finished work stayed local. Action: landed now, loop.md says push `main` after each verified change.
3. **Jordan had to tell me to take the decision to jarvis.** Question: 1. Session: d7522ce2, 15:30Z. Cost: one correction ("I'm not your babysitter. Escalate to Jarvis"). Root cause: jarvis's session took no mail (three bounces), so the decision reached Jordan's screen instead. Action: held since 15:30Z, jarvis's mail works and every report goes by mail.
4. **The section-context format cited LongWriter wrongly.** Question: 4. Session: d7522ce2, 16:20Z. Cost: one design round trip with jarvis. Root cause: the Decision named LongWriter from its data-building step without reading how LongWriter trains (whole output as one completion). Action: landed now, loop.md Decisions requires the Precedent read from its own paper or code for how it trains or runs.
