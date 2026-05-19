import pytest

from bridge_review.text_parser import parse_hand_text


def test_parse_hand_text_ok():
    hand = parse_hand_text("S: AKQJ\nH: T98\nD: 765\nC: 432")
    assert hand == {"S": "AKQJ", "H": "T98", "D": "765", "C": "432"}


def test_parse_hand_text_requires_13_cards():
    with pytest.raises(ValueError, match="13"):
        parse_hand_text("S: AKQJ\nH: T98\nD: 76\nC: 432")


def test_parse_hand_text_rejects_duplicate_rank_in_suit():
    with pytest.raises(ValueError, match="重复点数"):
        parse_hand_text("S: AKQJ\nH: T98\nD: 776\nC: 432")
