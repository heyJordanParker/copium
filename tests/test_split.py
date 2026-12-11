import hashlib

import pytest

from copium.split import split_of

PINNED = {1: "train", 2: "train", 3: "train", 19: "held_out", 38: "held_out"}


@pytest.mark.parametrize("swipe_id,side", PINNED.items())
def test_split_of_matches_pinned_side(swipe_id, side):
    assert split_of(swipe_id) == side


@pytest.mark.parametrize("swipe_id", PINNED)
def test_split_of_matches_the_rule_computed_independently(swipe_id):
    value = int(hashlib.sha256(b"copium-split-v1:" + str(swipe_id).encode()).hexdigest()[:16], 16)
    assert split_of(swipe_id) == ("held_out" if value < 1844674407370955161 else "train")


def test_split_holds_out_about_a_tenth():
    held = sum(split_of(i) == "held_out" for i in range(10000))
    assert 900 < held < 1100
