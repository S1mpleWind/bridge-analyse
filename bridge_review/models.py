from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


PLAYERS = ["N", "E", "S", "W"]
SUITS = ["S", "H", "D", "C"]
RANKS = "23456789TJQKA"


@dataclass(frozen=True)
class Card:
    suit: str
    rank: str

    def __post_init__(self) -> None:
        if self.suit not in SUITS:
            raise ValueError(f"Invalid suit: {self.suit}")
        if self.rank not in RANKS:
            raise ValueError(f"Invalid rank: {self.rank}")

    def short(self) -> str:
        return f"{self.suit}{self.rank}"


@dataclass
class Hand:
    cards_by_suit: Dict[str, List[str]] = field(default_factory=dict)

    @staticmethod
    def from_dict(data: Dict[str, str]) -> "Hand":
        cards_by_suit: Dict[str, List[str]] = {}
        for suit in SUITS:
            ranks = data.get(suit, "")
            if not isinstance(ranks, str):
                raise ValueError(f"Hand suit {suit} must be a string")
            for r in ranks:
                if r not in RANKS:
                    raise ValueError(f"Invalid rank {r} in suit {suit}")
            cards_by_suit[suit] = list(ranks)
        return Hand(cards_by_suit=cards_by_suit)

    def has_suit(self, suit: str) -> bool:
        return len(self.cards_by_suit.get(suit, [])) > 0

    def remove_card(self, card: Card) -> None:
        suit_cards = self.cards_by_suit.get(card.suit, [])
        if card.rank not in suit_cards:
            raise ValueError(f"Card not in hand: {card.short()}")
        suit_cards.remove(card.rank)

    def to_sorted_strings(self) -> Dict[str, str]:
        order = {r: i for i, r in enumerate(RANKS)}
        out: Dict[str, str] = {}
        for suit in SUITS:
            suit_cards = self.cards_by_suit.get(suit, [])
            out[suit] = "".join(sorted(suit_cards, key=lambda r: order[r], reverse=True))
        return out


@dataclass
class Deal:
    hands: Dict[str, Hand]
    trump: Optional[str] = None
    leader: str = "N"

    @staticmethod
    def from_dict(data: Dict) -> "Deal":
        hands_data = data.get("hands")
        if not isinstance(hands_data, dict):
            raise ValueError("Missing hands object")

        hands: Dict[str, Hand] = {}
        for p in PLAYERS:
            if p not in hands_data:
                raise ValueError(f"Missing player hand: {p}")
            hand_data = hands_data[p]
            if not isinstance(hand_data, dict):
                raise ValueError(f"Hand for {p} must be an object")
            hands[p] = Hand.from_dict(hand_data)

        trump = data.get("trump")
        if trump is not None and trump not in SUITS:
            raise ValueError("trump must be one of S/H/D/C or null")

        leader = data.get("leader", "N")
        if leader not in PLAYERS:
            raise ValueError("leader must be one of N/E/S/W")

        deal = Deal(hands=hands, trump=trump, leader=leader)
        deal.validate_deck_integrity()
        return deal

    def to_dict(self) -> Dict:
        """将 Deal 转换为字典格式。"""
        return {
            "hands": {
                p: self.hands[p].to_sorted_strings()
                for p in PLAYERS
            },
            "trump": self.trump,
            "leader": self.leader,
        }

    def validate_deck_integrity(self) -> None:
        seen = set()
        total = 0
        for p in PLAYERS:
            for suit in SUITS:
                for rank in self.hands[p].cards_by_suit.get(suit, []):
                    c = f"{suit}{rank}"
                    if c in seen:
                        raise ValueError(f"Duplicate card found: {c}")
                    seen.add(c)
                    total += 1

        if total != 52:
            raise ValueError(f"Deck must contain 52 cards, got {total}")
