import pytest

from copium.filters import dirty_sections, drop_reason, not_english
from tests.fixtures import block, record, sentence, spanish

FILLER = sentence(24)


def section(text, block_type="hook"):
    return {**block(1, 0, block_type), "text": text}


def reason(text, block_type="hook"):
    return drop_reason(record(1), section(text, block_type))


@pytest.mark.parametrize("text", [f"{FILLER}\n| guide the otters home.", f"{FILLER} Then | said the tide was turning.", f"{FILLER} So |'ll bring the lanterns."])
def test_pipe_for_i_drops_a_pipe_read_for_the_pronoun_i(text):
    assert reason(text) == "pipe_for_i"


@pytest.mark.parametrize("text", [f"{FILLER}\nOtter Harbor | All rights reserved", f"{FILLER}\nLantern Keeper | Harbor Guide"])
def test_pipe_for_i_keeps_a_pipe_used_as_a_separator(text):
    assert reason(text) is None


def test_type_mismatch_drops_a_star_row_outside_testimonials():
    assert reason(f"{FILLER}\n★★★★★\nThe otters loved the lanterns.", "faq") == "type_mismatch"


def test_star_rows_drops_star_rows_in_testimonials():
    assert reason(f"{FILLER}\n4.9 ★★★★★\nThe otters loved the lanterns.", "testimonials") == "star_rows"


def test_star_rows_keeps_a_footnote_asterisk():
    assert reason(f"{FILLER}\n*Lanterns ship within the harbor only.", "faq") is None


def test_ui_lines_drops_sections_whose_widgets_became_lines():
    assert reason(f"{FILLER}\n✓\nBright lanterns for every otter\n✓\nQuiet harbor crossings\n1\nGuide the tide home") == "ui_lines"


def test_ui_lines_keeps_a_section_with_one_widget_line():
    assert reason(f"{FILLER}\nBright lanterns for every otter\nQuiet harbor crossings\n—\nGuide the tide home\nSleepy otters rest") is None


def test_dup_lines_drops_sections_that_repeat_their_lines():
    assert reason(f"{FILLER}\nThe otters loved it.\nThe otters loved it.\nThe otters loved it.") == "dup_lines"


def test_dup_lines_keeps_one_repeated_line_among_many():
    assert reason(f"{FILLER}\nThe otters loved it.\nThe tide turned.\nThe otters loved it.\nThe harbor slept.") is None


def test_the_first_filter_that_rejects_a_section_names_its_reason():
    assert reason(f"{FILLER}\n| loved it.\n★★★★★", "faq") == "pipe_for_i"


def test_not_english_passes_invented_english():
    assert not not_english(record(1), section(sentence(30), "body"))


def test_not_english_fails_a_body_section_in_spanish():
    assert not_english(record(1), section(spanish(30), "body"))


def test_not_english_passes_a_testimonials_section_in_spanish():
    assert not not_english(record(1), section(spanish(30), "testimonials"))


def checks(*sections):
    return [(r["versionId"], b["id"], check) for r, b, check in dirty_sections(sections)]


def test_a_section_equal_to_an_earlier_one_of_its_version_after_case_and_spacing_is_a_repeat():
    swipe = record(1)
    first = {**block(1, 0), "text": f"Bright lanterns.\n{FILLER}"}
    again = {**block(2, 1), "text": f"  bright   LANTERNS. {FILLER.upper()} "}
    assert checks((swipe, first), (swipe, again)) == [(10, 2, "repeat")]


def test_near_miss_repeats_and_copies_in_other_versions_are_not_repeats():
    swipe, other = record(1), record(2)
    first = {**block(1, 0), "text": FILLER}
    assert checks(
        (swipe, first),
        (swipe, {**block(2, 1), "text": FILLER.rstrip(".") + "!"}),
        (swipe, {**block(3, 2), "text": FILLER + " Tonight."}),
        (other, {**block(4, 0), "text": FILLER}),
    ) == []
