import ast
import random
import string
from pathlib import Path

import pytest

from copium.render import PART_FIELDS, comparable, parse_page, render_page, render_part, round_trip_problem

PART_TYPES = ["pre_head", "headline", "deck", "subhead", "body_copy", "bullet", "testimonial", "pull_quote", "caption", "call_to_action", "ps"]
PROTOTYPE = Path(__file__).parent.parent / "docs" / "agents" / "20261212-copy-parts" / "roundtrip-prototype.py"


def part(part_type, text, by=None, number=None):
    return {"type": part_type, "text": text, "by": by, "number": number, "tags": {}}


def prototype():
    tree = ast.parse(PROTOTYPE.read_text())
    kept = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)) or isinstance(node, ast.Assign) and node.targets[0].id in ("PART_TYPES", "example")]
    namespace = {}
    exec(compile(ast.Module(body=kept, type_ignores=[]), str(PROTOTYPE), "exec"), namespace)
    return type("Prototype", (), namespace)


def test_the_eleven_part_example_renders_exactly_as_the_prototype():
    proto = prototype()
    assert {p["type"] for b in proto.example for p in b["parts"]} == set(PART_TYPES)
    assert render_page(proto.example) == proto.render_page(proto.example)
    assert parse_page(render_page(proto.example)) == proto.strip(proto.example)


@pytest.mark.parametrize("part_type", PART_TYPES)
def test_every_part_type_is_one_element_named_for_its_type(part_type):
    assert render_part(part(part_type, "Bright lanterns")) == f"<{part_type}>Bright lanterns</{part_type}>"


def test_text_and_attributes_are_escaped():
    rendered = render_part(part("testimonial", 'Otters <3 lanterns & "tides"', by='Mara "the keeper" & co <harbor>'))
    assert rendered == '<testimonial by=\'Mara "the keeper" &amp; co &lt;harbor&gt;\'>Otters &lt;3 lanterns &amp; "tides"</testimonial>'


def test_number_and_by_are_attributes_only_when_set():
    assert render_part(part("bullet", "Lanterns", number=3)) == '<bullet number="3">Lanterns</bullet>'
    assert render_part(part("bullet", "Lanterns")) == "<bullet>Lanterns</bullet>"
    assert render_part(part("testimonial", "Loved it", by="Mara")) == '<testimonial by="Mara">Loved it</testimonial>'
    assert render_part(part("testimonial", "Loved it")) == "<testimonial>Loved it</testimonial>"


def test_sections_are_separated_by_one_blank_line():
    blocks = [{"type": "lead", "parts": [part("headline", "One")]}, {"type": "offer", "parts": [part("body_copy", "Two")]}]
    assert render_page(blocks) == '<section type="lead">\n<headline>One</headline>\n</section>\n\n<section type="offer">\n<body_copy>Two</body_copy>\n</section>'


def test_two_thousand_random_pages_round_trip_with_no_difference():
    alphabet = string.printable.replace("\r", "").replace("\x0b", "").replace("\x0c", "") + "“”’—é中"
    rng = random.Random(7)

    def text(length):
        return "".join(rng.choice(alphabet) for _ in range(length))

    differences = 0
    for _ in range(2000):
        blocks = []
        for _ in range(rng.randint(1, 6)):
            parts = []
            for _ in range(rng.randint(1, 8)):
                kind = rng.choice(PART_TYPES)
                parts.append(part(kind, text(rng.randint(1, 60)), by=text(9) if kind == "testimonial" and rng.random() < 0.7 else None, number=rng.randint(1, 12) if kind == "bullet" and rng.random() < 0.7 else None))
            blocks.append({"type": rng.choice(["lead", "story", "faq", "guarantee"]), "parts": parts})
        differences += parse_page(render_page(blocks)) != [comparable(b) for b in blocks]
        differences += any(round_trip_problem(b) is not None for b in blocks)
    assert differences == 0


def test_an_xml_illegal_character_and_a_carriage_return_are_named():
    assert round_trip_problem({"type": "lead", "parts": [part("body_copy", "Bright\x01lanterns")]}) == "xml_illegal"
    assert round_trip_problem({"type": "lead", "parts": [part("body_copy", "Bright\rlanterns")]}) == "round_trip"
    assert set(PART_FIELDS) == {"type", "text", "by", "number"}
