from __future__ import annotations

from typing import Tuple

from bridge_review.engine import TrickState, evaluate_trick_winner, is_legal_play, player_turn
from bridge_review.models import Card, Deal, PLAYERS, SUITS
from bridge_review.text_parser import parse_hand_text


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


def get_card_from_input(player: str, hand_str: str) -> Card | None:
    """从用户输入解析单张牌。"""
    inp = input(f"{player} 出牌 (格式: S2, HK, DQ 等): ").strip().upper()
    if not inp or len(inp) != 2:
        print("格式错误，请重新输入")
        return None
    
    suit, rank = inp[0], inp[1]
    try:
        card = Card(suit=suit, rank=rank)
        if rank not in hand_str:
            print(f"你手中没有 {inp}")
            return None
        return card
    except ValueError as e:
        print(f"无效的牌: {e}")
        return None


def play_single_trick(deal: Deal, trick: TrickState, won: dict) -> Tuple[bool, str]:
    """进行一墩的四张牌出牌，返回 (是否继续下一墩, 赢家)。"""
    print()
    print("=" * 60)
    print(f"第 {sum(won.values()) + 1} 墩")
    print("=" * 60)
    
    for i in range(4):
        current_player = player_turn(trick.leader, i)
        show_current_state(deal, trick, won)
        show_player_hand(deal, current_player)
        
        while True:
            hand = deal.hands[current_player]
            hand_ranks = "".join(
                "".join(hand.cards_by_suit.get(s, []))
                for s in SUITS
            )
            
            card = get_card_from_input(current_player, hand_ranks)
            if card is None:
                continue
            
            if not is_legal_play(deal, trick, current_player, card):
                print("非法出牌: 必须跟花色（无花色时可垫或将）")
                continue
            
            break
        
        hand = deal.hands[current_player]
        hand.remove_card(card)
        trick.plays.append((current_player, card))
        print(f"{current_player} 出了 {card.short()}")
    
    show_current_state(deal, trick, won)
    winner = evaluate_trick_winner(trick, deal.trump)
    print(f"✓ 这一墩由 {winner} 赢得！")
    won[winner] += 1
    
    choice = input("\n继续下一墩? (y/n): ").strip().lower()
    return choice in ("y", "yes", ""), winner


def input_deal() -> Deal:
    """交互式输入四家手牌。"""
    print_separator("=", 60)
    print("桥牌复盘 - 命令行版本")
    print_separator("=", 60)
    print()
    print("请输入四家手牌（每家必须 13 张）")
    print("格式示例: S: AKQJ")
    print("         H: T98")
    print("         D: 765")
    print("         C: 432")
    print()
    
    hands = {}
    for player in PLAYERS:
        print(f"输入 {player} 的手牌:")
        lines = []
        for _ in range(4):
            line = input("  ").strip()
            lines.append(line)
        
        hand_text = "\n".join(lines)
        try:
            hands[player] = parse_hand_text(hand_text)
        except ValueError as e:
            print(f"错误: {e}")
            return input_deal()  # 重新输入
    
    print("\n选择将牌:")
    for i, suit in enumerate(["NT", "S", "H", "D", "C"]):
        print(f"  {i+1}. {suit}")
    
    while True:
        choice = input("请选择 (1-5): ").strip()
        if choice in ("1", "2", "3", "4", "5"):
            trump_list = [None, "S", "H", "D", "C"]
            trump = trump_list[int(choice) - 1] if int(choice) > 1 else None
            break
        print("请输入 1-5 之间的数字")
    
    print("\n选择首攻方:")
    for i, player in enumerate(PLAYERS):
        print(f"  {i+1}. {player}")
    
    while True:
        choice = input("请选择 (1-4): ").strip()
        if choice in ("1", "2", "3", "4"):
            leader = PLAYERS[int(choice) - 1]
            break
        print("请输入 1-4 之间的数字")
    
    deal_dict = {
        "hands": hands,
        "trump": trump,
        "leader": leader,
    }
    
    return Deal.from_dict(deal_dict)


def main() -> None:
    """主程序。"""
    deal = input_deal()
    
    won = {"N": 0, "E": 0, "S": 0, "W": 0}
    leader = deal.leader
    
    print("\n" + "=" * 60)
    print("牌局已加载，开始复盘！")
    print("=" * 60)
    
    while True:
        trick = TrickState(leader=leader, plays=[])
        continue_flag, winner = play_single_trick(deal, trick, won)
        leader = winner
        
        if not continue_flag:
            break
    
    print("\n" + "=" * 60)
    print("复盘结束！")
    print("=" * 60)
    print(f"最终计分:")
    print(f"  N-S: {won['N'] + won['S']} 墩")
    print(f"  E-W: {won['E'] + won['W']} 墩")
    print("=" * 60)


if __name__ == "__main__":
    main()
