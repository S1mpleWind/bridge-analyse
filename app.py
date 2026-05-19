from __future__ import annotations

import json
from typing import List, Tuple

import streamlit as st

from bridge_review.engine import TrickState, evaluate_trick_winner, play_card, player_turn
from bridge_review.models import Card, Deal, PLAYERS, SUITS
from bridge_review.text_parser import parse_hand_text


def init_state() -> None:
    if "deal" not in st.session_state:
        st.session_state.deal = None
    if "trick" not in st.session_state:
        st.session_state.trick = None
    if "leader" not in st.session_state:
        st.session_state.leader = "N"
    if "won" not in st.session_state:
        st.session_state.won = {"N": 0, "E": 0, "S": 0, "W": 0}
    if "last_winner" not in st.session_state:
        st.session_state.last_winner = None


def hand_to_string_lines(hand) -> List[str]:
    pretty = hand.to_sorted_strings()
    return [f"{s}: {pretty[s]}" for s in SUITS]


def reset_for_new_deal(deal: Deal) -> None:
    st.session_state.deal = deal
    st.session_state.leader = deal.leader
    st.session_state.trick = TrickState(leader=deal.leader, plays=[])
    st.session_state.won = {"N": 0, "E": 0, "S": 0, "W": 0}
    st.session_state.last_winner = None


def render_hand(player: str) -> None:
    deal: Deal = st.session_state.deal
    hand = deal.hands[player]
    lines = hand_to_string_lines(hand)
    st.markdown(f"### {player}")
    for ln in lines:
        st.text(ln)

    trick: TrickState = st.session_state.trick
    turn = player_turn(trick.leader, len(trick.plays))

    for suit in SUITS:
        ranks = hand.to_sorted_strings()[suit]
        if not ranks:
            continue
        cols = st.columns(min(len(ranks), 13))
        for i, rank in enumerate(ranks):
            c = Card(suit=suit, rank=rank)
            disabled = turn != player
            if cols[i].button(
                f"{suit}{rank}",
                key=f"play_{player}_{suit}{rank}_{len(trick.plays)}",
                disabled=disabled,
                use_container_width=True,
            ):
                try:
                    play_card(deal, trick, player, c)
                    if len(trick.plays) == 4:
                        winner = evaluate_trick_winner(trick, deal.trump)
                        st.session_state.won[winner] += 1
                        st.session_state.last_winner = winner
                        st.session_state.leader = winner
                        st.session_state.trick = TrickState(leader=winner, plays=[])
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))


def trick_as_text(plays: List[Tuple[str, Card]]) -> str:
    if not plays:
        return "当前墩还未开始"
    return " | ".join([f"{p}:{c.short()}" for p, c in plays])


def main() -> None:
    st.set_page_config(page_title="Bridge Review", layout="wide")
    st.title("桥牌复盘 - 文本录入版")
    st.caption("输入四家手牌文本，点击出牌并自动判定每一墩胜者")

    init_state()

    with st.expander("1) 文本录入四家手牌", expanded=True):
        default_hands = {
            "N": "S: AKQJ\nH: 543\nD: 543\nC: 543",
            "E": "S: T98\nH: AKQJ\nD: AKQ\nC: AKQ",
            "S": "S: 765\nH: T98\nD: T98\nC: T987",
            "W": "S: 432\nH: 762\nD: 762J\nC: 62J",
        }

        col1, col2 = st.columns(2)
        with col1:
            n_text = st.text_area("N 手牌", value=default_hands["N"], height=120)
            s_text = st.text_area("S 手牌", value=default_hands["S"], height=120)
        with col2:
            e_text = st.text_area("E 手牌", value=default_hands["E"], height=120)
            w_text = st.text_area("W 手牌", value=default_hands["W"], height=120)

        trump_choice = st.selectbox("将牌", options=["NT", "S", "H", "D", "C"], index=0)
        leader = st.selectbox("首攻方", options=PLAYERS, index=0)

        if st.button("加载文本牌局", use_container_width=True):
            try:
                deal_dict = {
                    "hands": {
                        "N": parse_hand_text(n_text),
                        "E": parse_hand_text(e_text),
                        "S": parse_hand_text(s_text),
                        "W": parse_hand_text(w_text),
                    },
                    "trump": None if trump_choice == "NT" else trump_choice,
                    "leader": leader,
                }
                deal = Deal.from_dict(deal_dict)
                reset_for_new_deal(deal)
                st.success("文本牌局加载成功")
            except Exception as e:
                st.error(f"文本解析失败: {e}")

    with st.expander("2) 直接粘贴 JSON 牌面", expanded=False):
        sample = {
            "hands": {
                "N": {"S": "AKJ", "H": "QJT", "D": "987", "C": "65432"},
                "E": {"S": "T98", "H": "A98", "D": "AKQ", "C": "JT98"},
                "S": {"S": "765", "H": "765", "D": "654", "C": "AKQJ"},
                "W": {"S": "Q432", "H": "432", "D": "JT32", "C": "7"},
            },
            "trump": "S",
            "leader": "N",
        }
        raw = st.text_area("粘贴识别结果 JSON", value=json.dumps(sample, ensure_ascii=False, indent=2), height=260)
        if st.button("加载 JSON", use_container_width=True):
            try:
                deal = Deal.from_dict(json.loads(raw))
                reset_for_new_deal(deal)
                st.success("JSON 加载成功")
            except Exception as e:
                st.error(f"JSON 无效: {e}")

    if st.session_state.deal is None:
        st.info("请先加载文本牌局或 JSON")
        return

    deal: Deal = st.session_state.deal
    trick: TrickState = st.session_state.trick

    st.subheader("当前牌局")
    trump_text = deal.trump if deal.trump else "NT"
    st.write(f"将牌: {trump_text} | 当前领出: {trick.leader} | 当前轮到: {player_turn(trick.leader, len(trick.plays))}")
    st.write(f"当前墩: {trick_as_text(trick.plays)}")
    if st.session_state.last_winner:
        st.success(f"上一墩胜者: {st.session_state.last_winner}")

    st.write(
        "已赢墩数: "
        f"N={st.session_state.won['N']} E={st.session_state.won['E']} "
        f"S={st.session_state.won['S']} W={st.session_state.won['W']}"
    )

    top = st.columns([1, 2, 1])
    with top[1]:
        render_hand("N")

    middle = st.columns([1, 1, 1])
    with middle[0]:
        render_hand("W")
    with middle[2]:
        render_hand("E")

    bottom = st.columns([1, 2, 1])
    with bottom[1]:
        render_hand("S")


if __name__ == "__main__":
    main()
