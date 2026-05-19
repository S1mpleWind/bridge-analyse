from __future__ import annotations

import re
from typing import Dict

from bridge_review.models import RANKS, SUITS


def parse_hand_text(text: str) -> Dict[str, str]:
    """Parse one player's hand text into {'S','H','D','C'} rank strings.

    Supported examples:
    - S: AKQJ\nH: T98\nD: 765\nC: 432
    - S AKQJ H T98 D 765 C 432
    """

    if not isinstance(text, str) or not text.strip():
        raise ValueError("手牌文本不能为空")

    normalized = text.upper().replace("：", ":")
    token_pattern = re.compile(r"([SHDC])\s*:?-?\s*([2-9TJQKA]*)")
    pairs = token_pattern.findall(normalized)
    if not pairs:
        raise ValueError("无法解析手牌文本，请使用 S/H/D/C 标注花色")

    out = {s: "" for s in SUITS}
    seen_suits = set()
    for suit, ranks in pairs:
        if suit in seen_suits:
            raise ValueError(f"同一手牌中花色 {suit} 重复")
        seen_suits.add(suit)

        for r in ranks:
            if r not in RANKS:
                raise ValueError(f"花色 {suit} 中存在非法点数: {r}")

        if len(set(ranks)) != len(ranks):
            raise ValueError(f"花色 {suit} 中有重复点数")

        out[suit] = ranks

    if seen_suits != set(SUITS):
        missing = "".join([s for s in SUITS if s not in seen_suits])
        raise ValueError(f"缺少花色定义: {missing}")

    count = sum(len(out[s]) for s in SUITS)
    if count != 13:
        raise ValueError(f"每家必须恰好 13 张牌，当前为 {count}")

    return out
