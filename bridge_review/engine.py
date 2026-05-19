from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

from bridge_review.models import Card, Deal, PLAYERS, RANKS


PLAYER_NEXT = {"N": "E", "E": "S", "S": "W", "W": "N"}
RANK_POWER = {r: i for i, r in enumerate(RANKS)}


@dataclass
class TrickState:
    leader: str
    plays: List[Tuple[str, Card]]

    @property
    def lead_suit(self) -> Optional[str]:
        if not self.plays:
            return None
        return self.plays[0][1].suit


def player_turn(leader: str, plays_count: int) -> str:
    p = leader
    for _ in range(plays_count):
        p = PLAYER_NEXT[p]
    return p


def is_legal_play(deal: Deal, trick: TrickState, player: str, card: Card) -> bool:
    hand = deal.hands[player]
    if card.rank not in hand.cards_by_suit.get(card.suit, []):
        return False

    lead_suit = trick.lead_suit
    if lead_suit is None:
        return True

    if card.suit == lead_suit:
        return True

    return not hand.has_suit(lead_suit)


def play_card(deal: Deal, trick: TrickState, player: str, card: Card) -> None:
    if player != player_turn(trick.leader, len(trick.plays)):
        raise ValueError(f"Not {player}'s turn")
    if not is_legal_play(deal, trick, player, card):
        raise ValueError("Illegal play: must follow suit when possible")

    deal.hands[player].remove_card(card)
    trick.plays.append((player, card))


def evaluate_trick_winner(trick: TrickState, trump: Optional[str]) -> str:
    if len(trick.plays) != 4:
        raise ValueError("Trick must contain 4 cards")

    lead_suit = trick.plays[0][1].suit
    winner, winning_card = trick.plays[0]

    for player, card in trick.plays[1:]:
        if trump is not None:
            if card.suit == trump and winning_card.suit != trump:
                winner, winning_card = player, card
                continue
            if card.suit != trump and winning_card.suit == trump:
                continue

        if card.suit == winning_card.suit and RANK_POWER[card.rank] > RANK_POWER[winning_card.rank]:
            winner, winning_card = player, card
            continue

        if trump is None and winning_card.suit != lead_suit and card.suit == lead_suit:
            winner, winning_card = player, card

    return winner


def next_leader_from_winner(winner: str) -> str:
    if winner not in PLAYERS:
        raise ValueError("Invalid winner")
    return winner
