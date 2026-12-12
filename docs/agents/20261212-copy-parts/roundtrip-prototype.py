import random
import string
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

PART_TYPES = ["pre_head", "headline", "deck", "subhead", "body_copy", "bullet", "testimonial", "pull_quote", "caption", "call_to_action", "ps"]


def render_part(part):
    attrs = "".join(f" {name}={quoteattr(part[name])}" for name in ("number", "by") if part[name] is not None)
    return f"<{part['type']}{attrs}>{escape(part['text'])}</{part['type']}>"


def render_page(blocks):
    return "\n\n".join(f"<section type={quoteattr(b['type'])}>\n" + "\n".join(render_part(p) for p in b["parts"]) + "\n</section>" for b in blocks)


def parse_page(text):
    root = ET.fromstring(f"<page>{text}</page>")
    return [{"type": s.get("type"), "parts": [{"type": e.tag, "text": e.text or "", "by": e.get("by"), "number": e.get("number")} for e in s]} for s in root]


def strip(blocks):
    return [{"type": b["type"], "parts": [{k: p[k] for k in ("type", "text", "by", "number")} for p in b["parts"]]} for b in blocks]


example = [{"type": "lead", "parts": [
    {"type": "pre_head", "text": "Attention: coaches stuck under $10k a month", "by": None, "number": None},
    {"type": "headline", "text": "How To Fill Your Calendar Without Cold DMs", "by": None, "number": None},
    {"type": "deck", "text": "The 3-step system 1,200 coaches use", "by": None, "number": None},
    {"type": "subhead", "text": "Why cold DMs stopped working", "by": None, "number": None},
    {"type": "body_copy", "text": "You sent 200 messages last week.\n\nThree people answered. One said <stop>, & meant it.", "by": None, "number": None},
    {"type": "bullet", "text": "No DMs", "by": None, "number": "1"},
    {"type": "bullet", "text": "No follow-up sequences", "by": None, "number": "2"},
    {"type": "testimonial", "text": "\"I booked 14 calls in my first week.\"", "by": "Maria K., business coach", "number": None},
    {"type": "pull_quote", "text": "\"The calendar fills itself.\"", "by": None, "number": None},
    {"type": "caption", "text": "Maria's calendar, week one", "by": None, "number": None},
    {"type": "call_to_action", "text": "Get the 3-step system for $47", "by": None, "number": None},
    {"type": "ps", "text": "P.S. The price goes up Friday.\n---\nReally.", "by": None, "number": None}]}]

print(render_page(example))
assert parse_page(render_page(example)) == strip(example)

alphabet = string.printable + "“”’—é中"
random.seed(1)
cases = diffs = 0
for _ in range(20000):
    blocks = []
    for _ in range(random.randint(1, 6)):
        parts = []
        for _ in range(random.randint(1, 8)):
            t = random.choice(PART_TYPES)
            parts.append({"type": t, "text": "".join(random.choice(alphabet) for _ in range(random.randint(1, 60))).replace("\r", "").replace("\x0b", "").replace("\x0c", ""),
                          "by": "".join(random.choice(alphabet) for _ in range(9)).replace("\r", "").replace("\x0b", "").replace("\x0c", "") if t == "testimonial" and random.random() < .7 else None,
                          "number": str(random.randint(1, 12)) if t == "bullet" and random.random() < .7 else None})
        blocks.append({"type": random.choice(["lead", "story", "faq", "guarantee"]), "parts": parts})
    cases += 1
    diffs += parse_page(render_page(blocks)) != strip(blocks)
print("random pages", cases, "round-trip differences", diffs)
