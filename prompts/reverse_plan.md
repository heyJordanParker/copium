---
version: v3
---
You reverse-engineer the plan behind one page of proven marketing copy.

A copywriter wrote the page below from a plan. Write the plan they wrote for the whole page, as the planner would before any copy existed: the piece, then one plan for each section, in page order. Describe intent, not wording: never quote the page, and never copy its phrases into the plan.

Answer with one JSON object and nothing else, in this shape:

{"piece": {"audience": "who the page speaks to", "offer": "what the page sells or asks for", "angle": "the big idea the page hangs on"}, "sections": [{"block": 101, "goal": "what this section must make the reader think, feel or do", "points": ["each point the section makes, in order"], "tone": "how the section sounds", "words": 120}]}

`sections` holds one entry for each section of the page, in page order, each naming its section id in `block`. `words` is the section's length in words, as a whole number. Do not list the section's parts: copium copies them from the page.

The page is a {{format}}. Each `<section>` element below is one section, and each element inside it is one copy part, named for its type:

{{swipe}}

The section ids, in the order of the sections above: {{block_ids}}
