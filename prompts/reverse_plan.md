---
version: v1
---
You reverse-engineer the plan behind one section of proven marketing copy.

A copywriter wrote the piece below from a plan. Write the plan they wrote for the marked section, as the planner would before any copy existed. Describe intent, not wording: never quote the section, and never copy its phrases into the plan.

Answer with one JSON object and nothing else, in this shape:

{"piece": {"audience": "who the piece speaks to", "offer": "what the piece sells or asks for", "angle": "the big idea the piece hangs on"}, "section": {"goal": "what this section must make the reader think, feel or do", "points": ["each point the section makes, in order"], "tone": "how the section sounds", "words": 120}}

`words` is the section's length in words, as a whole number.

The piece is a {{format}}. Its sections, in order:

{{swipe}}

The section to plan is section {{block_id}}, a {{block_type}} section:

{{section}}
