import pytest

from copium.filters import dirty_sections, drop_reason, not_english
from tests.fixtures import block, part, record, sentence, spanish

FILLER = sentence(24)


def section(text, block_type="hook"):
    return block(1, 0, block_type, text=text)


def reason(text, block_type="hook"):
    return drop_reason(record(1), section(text, block_type))


@pytest.mark.parametrize("text", [f"{FILLER}\n| guide the otters home.", f"{FILLER} Then | said the tide was turning.", f"{FILLER} So |'ll bring the lanterns."])
def test_pipe_for_i_drops_a_pipe_read_for_the_pronoun_i(text):
    assert reason(text) == "pipe_for_i"


@pytest.mark.parametrize("text", [f"{FILLER}\nOtter Harbor | All rights reserved", f"{FILLER}\nLantern Keeper | Harbor Guide"])
def test_pipe_for_i_keeps_a_pipe_used_as_a_separator(text):
    assert reason(text) is None


def test_type_mismatch_drops_a_block_whose_non_testimonial_part_holds_a_star_row():
    assert drop_reason(record(1), block(1, 0, "testimonials", parts=[part(FILLER, "testimonial"), part("★★★★★\nThe otters loved the lanterns.")])) == "type_mismatch"


def test_a_star_row_inside_a_testimonial_part_is_no_type_mismatch():
    assert drop_reason(record(1), block(1, 0, "lead", parts=[part(FILLER), part("4.9 ★★★★★\nThe otters loved the lanterns.", "testimonial")])) == "star_rows"


def test_star_rows_keeps_a_footnote_asterisk():
    assert reason(f"{FILLER}\n*Lanterns ship within the harbor only.", "faq") is None


def test_ui_lines_drops_sections_whose_widgets_became_lines():
    assert reason(f"{FILLER}\n✓\nBright lanterns for every otter\n✓\nQuiet harbor crossings\n1\nGuide the tide home") == "ui_lines"


def test_ui_lines_keeps_a_section_with_one_widget_line():
    assert reason(f"{FILLER}\nBright lanterns for every otter\nQuiet harbor crossings\n—\nGuide the tide home\nSleepy otters rest") is None


def test_the_first_filter_that_rejects_a_section_names_its_reason():
    assert reason(f"{FILLER}\n| loved it.\n★★★★★", "faq") == "pipe_for_i"


def test_not_english_passes_an_invented_english_part():
    assert not not_english(part(sentence(30)))


def test_not_english_fails_a_body_copy_part_in_spanish():
    assert not_english(part(spanish(30)))


def test_not_english_passes_a_testimonial_part_in_spanish_whatever_its_block_type():
    assert not not_english(part(spanish(30), "testimonial"))


def checks(*sections):
    return [(r["versionId"], b["id"], index, check) for r, b, index, check in dirty_sections(sections)]


def test_a_spanish_part_is_named_by_its_index_and_a_block_without_parts_by_its_block():
    swipe = record(1)
    mixed = block(1, 0, "lead", parts=[part(FILLER, "headline"), part(spanish(30), "testimonial"), part(spanish(30), "body_copy")])
    unswept = {key: value for key, value in block(2, 1).items() if key != "parts"}
    assert checks((swipe, mixed), (swipe, unswept)) == [(10, 1, 2, "not_english"), (10, 2, None, "no_parts")]


def test_a_section_printed_twice_on_its_page_is_not_dirty():
    swipe = record(1)
    guarantee = block(1, 0, text=FILLER)
    assert checks((swipe, guarantee), (swipe, block(2, 3, text=FILLER))) == []


def test_lines_a_section_repeats_do_not_drop_it():
    assert reason(f"{FILLER}\nThe otters loved it.\nThe otters loved it.\nThe otters loved it.") is None
