#!/usr/bin/env python3
"""桥牌复盘自动演示（无需交互输入）。"""

from __future__ import annotations

from bridge_review.engine import TrickState, evaluate_trick_winner, player_turn
from bridge_review.models import Card, Deal, PLAYERS, SUITS


def print_separator(char: str = "-", width: int = 60) -> None:
    """打印分割线。"""
    print(char * width)


def show_current_state(deal: Deal, trick: TrickState, won: dict) -> None:
    """显示当前牌局状态。"""
    print_separator()
    trump_text = deal.trump or "NT"
    print(f"将牌: {trump_text} | 当前领出方: {trick.leader}")
    
    if trick.plays:
        plays_text = " | ".join([f"{p}:{c.short()}" for p, c in trick.plays])
        print(f"当前墩: {plays_text}")
    else:
        print("当前墩: (未开始)")
    
    print(f"已赢墩数: N={won['N']} E={won['E']} S={won['S']} W={won['W']}")
    print_separator()


def show_player_hand(deal: Deal, player: str) -> None:
    """显示某家的手牌（按花色排序）。"""
    hand = deal.hands[player]
    pretty = hand.to_sorted_strings()
    print(f"{player} 的手牌:")
    for suit in SUITS:
        ranks = pretty[suit]
        if ranks:
            print(f"  {suit}: {ranks}")
        else:
            print(f"  {suit}: (无)")


def demo_auto_play() -> None:
    """自动演示完整流程。"""
    print_separator("=", 60)
    print("桥牌复盘 - 命令行自动演示版本")
    print_separator("=", 60)
    print()
    
    # 预设一个简单牌局
    deal_dict = {
        "hands": {
            "N": {"S": "AKQJ", "H": "543", "D": "543", "C": "543"},
            "E": {"S": "T98", "H": "AKQJ", "D": "AKQ", "C": "AKQ"},
            "S": {"S": "765", "H": "T98", "D": "T98", "C": "T987"},
            "W": {"S": "432", "H": "762", "D": "J762", "C": "62J"},
        },
        "trump": "S",
        "leader": "N",
    }
    
    deal = Deal.from_dict(deal_dict)
    print(f"牌局已加载: 将牌 {deal.trump}，首攻方 {deal.leader}")
    print()
    
    # 预设的出牌顺序 (完整 1 墩)
    plays_sequence = [
        ("N", "S", "A"),
        ("E", "S", "T"),
        ("S", "S", "7"),
        ("W", "S", "4"),
    ]
    
    won = {"N": 0, "E": 0, "S": 0, "W": 0}
    leader = deal.leader
    
    print()
    print("=" * 60)
    print("第 1 墩")
    print("=" * 60)
    
    trick = TrickState(leader=leader, plays=[])
    
    for i in range(4):
        current_player = player_turn(trick.leader, i)
        show_current_state(deal, trick, won)
        show_player_hand(deal, current_player)
        
        # 从预设序列中取下一张牌
        if i < len(plays_sequence):
            exp_player, suit, rank = plays_sequence[i]
            assert current_player == exp_player, f"Expected {exp_player}, got {current_player}"
            card = Card(suit=suit, rank=rank)
            deal.hands[current_player].remove_card(card)
            trick.plays.append((current_player, card))
            print(f"✓ {current_player} 出了 {card.short()}")
            print()
    
    show_current_state(deal, trick, won)
    winner = evaluate_trick_winner(trick, deal.trump)
    print(f"✓✓ 这一墩由 {winner} 赢得！✓✓")
    won[winner] += 1
    
    print("\n" + "=" * 60)
    print("演示完成！")
    print("=" * 60)
    print(f"最终计分:")
    print(f"  N-S 侧 (N + S): {won['N'] + won['S']} 墩")
    print(f"  E-W 侧 (E + W): {won['E'] + won['W']} 墩")
    print("=" * 60)
    print("\n说明: 这是一个自动化演示。在实际使用中，请运行:")
    print("  uv run python cli.py  # 交互式命令行输入")


if __name__ == "__main__":
    demo_auto_play()
