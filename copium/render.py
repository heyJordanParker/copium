import re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

PART_FIELDS = ("type", "text", "by", "number")
XML_ILLEGAL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff￾￿]")


def render_part(part):
    attrs = "".join(f" {name}={quoteattr(str(part[name]))}" for name in ("number", "by") if part.get(name) is not None)
    return f"<{part['type']}{attrs}>{escape(part['text'])}</{part['type']}>"


def render_page(blocks):
    return "\n\n".join(f"<section type={quoteattr(b['type'])}>\n" + "\n".join(render_part(p) for p in b["parts"]) + "\n</section>" for b in blocks)


def parse_page(text):
    root = ET.fromstring(f"<page>{text}</page>")
    return [{"type": s.get("type"), "parts": [{"type": e.tag, "text": e.text or "", "by": e.get("by"), "number": e.get("number")} for e in s]} for s in root]


def comparable(block):
    return {"type": block["type"], "parts": [{**{k: part.get(k) for k in PART_FIELDS}, "number": None if part.get("number") is None else str(part["number"])} for part in block["parts"]]}


def round_trip_problem(block):
    if any(XML_ILLEGAL.search(text) for part in block["parts"] for text in (part["text"], part.get("by") or "")):
        return "xml_illegal"
    try:
        return None if parse_page(render_page([block])) == [comparable(block)] else "round_trip"
    except ET.ParseError:
        return "round_trip"
