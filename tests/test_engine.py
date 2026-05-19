from bridge_review.engine import TrickState, evaluate_trick_winner, is_legal_play
from bridge_review.models import Card, Deal


def make_deal(trump=None):
    return Deal.from_dict(
        {
            "hands": {
                "N": {"S": "AKQJ", "H": "543", "D": "543", "C": "543"},
                "E": {"S": "T98", "H": "AKQJ", "D": "AKQ", "C": "AKQ"},
                "S": {"S": "765", "H": "T98", "D": "T98", "C": "T987"},
                "W": {"S": "432", "H": "762", "D": "762J", "C": "62J"},
            },
            "trump": trump,
            "leader": "N",
        }
    )


def test_winner_without_trump():
    trick = TrickState(
        leader="N",
        plays=[
            ("N", Card("H", "5")),
            ("E", Card("H", "A")),
            ("S", Card("H", "T")),
            ("W", Card("H", "7")),
        ],
    )
    assert evaluate_trick_winner(trick, trump=None) == "E"


def test_winner_with_trump():
    trick = TrickState(
        leader="N",
        plays=[
            ("N", Card("H", "K")),
            ("E", Card("H", "A")),
            ("S", Card("S", "2")),
            ("W", Card("H", "Q")),
        ],
    )
    assert evaluate_trick_winner(trick, trump="S") == "S"


def test_must_follow_suit_if_possible():
    deal = make_deal(trump=None)
    trick = TrickState(leader="N", plays=[("N", Card("S", "A"))])
    assert not is_legal_play(deal, trick, "E", Card("H", "A"))
    assert is_legal_play(deal, trick, "E", Card("S", "T"))
