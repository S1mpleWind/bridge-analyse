"""桥牌复盘 - PyQt6 GUI 应用。"""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QGridLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from bridge_review.engine import TrickState, evaluate_trick_winner, is_legal_play, player_turn
from bridge_review.models import Card, Deal, PLAYERS, SUITS
from bridge_review.text_parser import parse_hand_text


class HistoryDialog(QDialog):
    """显示历史轮次的对话框。"""

    def __init__(self, tricks_history: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle("历史轮次")
        self.setGeometry(100, 100, 400, 500)

        layout = QVBoxLayout()

        if not tricks_history:
            layout.addWidget(QLabel("还没有任何轮次"))
        else:
            text = QTextEdit()
            text.setReadOnly(True)

            history_text = ""
            for i, trick in enumerate(tricks_history, 1):
                winner = trick.get("winner", "?")
                plays = trick.get("plays", [])
                plays_str = " | ".join([f"{p}:{c}" for p, c in plays])
                history_text += f"第 {i} 墩 (赢家: {winner}): {plays_str}\n"

            text.setText(history_text)
            layout.addWidget(text)

        self.setLayout(layout)


class BridgeGUI(QMainWindow):
    """桥牌复盘 PyQt6 主窗口。"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("桥牌复盘 - GUI 版本")
        self.setGeometry(100, 100, 1200, 800)

        self.deal: Optional[Deal] = None
        self.deal_initial: Optional[Deal] = None  # 保存初始牌局副本
        self.trick: Optional[TrickState] = None
        self.won = {"N": 0, "E": 0, "S": 0, "W": 0}
        self.tricks_history = []  # 存储每一墩的信息

        self.init_ui()
        self.load_demo_deal()

    def init_ui(self) -> None:
        """初始化 UI 布局。"""
        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        # 主网格布局：3列 2行
        main_layout = QGridLayout()
        main_layout.setSpacing(10)

        # ========== 左上角：Trump 和得墩信息 ==========
        top_left_widget = QWidget()
        top_left_layout = QVBoxLayout()

        self.trump_label = QLabel("将牌: NT\n\nN-S: 0 墩\nE-W: 0 墩")
        self.trump_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        top_left_layout.addWidget(self.trump_label)
        top_left_layout.addStretch()

        top_left_widget.setLayout(top_left_layout)
        main_layout.addWidget(top_left_widget, 0, 0)

        # ========== 中间：当前这一墩的四家牌 ==========
        middle_widget = QWidget()
        middle_layout = QGridLayout()

        # 上面: N
        self.label_n = QLabel("")
        self.label_n.setStyleSheet(
            "background-color: #e8e8ff; padding: 20px; font-size: 14px;"
        )
        self.label_n.setAlignment(Qt.AlignmentFlag.AlignCenter)
        middle_layout.addWidget(self.label_n, 0, 1)

        # 左边: W
        self.label_w = QLabel("")
        self.label_w.setStyleSheet(
            "background-color: #ffe8e8; padding: 20px; font-size: 14px;"
        )
        self.label_w.setAlignment(Qt.AlignmentFlag.AlignCenter)
        middle_layout.addWidget(self.label_w, 1, 0)

        # 中间: 当前轮数或提示
        self.label_center = QLabel("就绪")
        self.label_center.setStyleSheet(
            "background-color: #f0f0f0; padding: 20px; font-size: 14px;"
        )
        self.label_center.setAlignment(Qt.AlignmentFlag.AlignCenter)
        middle_layout.addWidget(self.label_center, 1, 1)

        # 右边: E
        self.label_e = QLabel("")
        self.label_e.setStyleSheet(
            "background-color: #e8ffe8; padding: 20px; font-size: 14px;"
        )
        self.label_e.setAlignment(Qt.AlignmentFlag.AlignCenter)
        middle_layout.addWidget(self.label_e, 1, 2)

        # 下面: S
        self.label_s = QLabel("")
        self.label_s.setStyleSheet(
            "background-color: #ffffe8; padding: 20px; font-size: 14px;"
        )
        self.label_s.setAlignment(Qt.AlignmentFlag.AlignCenter)
        middle_layout.addWidget(self.label_s, 2, 1)

        middle_widget.setLayout(middle_layout)
        main_layout.addWidget(middle_widget, 0, 1, 2, 1)  # 跨越两行

        # ========== 右上角：History 按钮 ==========
        top_right_widget = QWidget()
        top_right_layout = QVBoxLayout()

        self.history_button = QPushButton("📋 历史轮次")
        self.history_button.setStyleSheet("font-size: 12px; padding: 10px;")
        self.history_button.clicked.connect(self.show_history)
        top_right_layout.addWidget(self.history_button)
        top_right_layout.addStretch()

        top_right_widget.setLayout(top_right_layout)
        main_layout.addWidget(top_right_widget, 0, 2)

        # ========== 左下角：导入新牌局 ==========
        bottom_left_widget = QWidget()
        bottom_left_layout = QVBoxLayout()

        self.load_button = QPushButton("📥 导入新牌局")
        self.load_button.setStyleSheet("font-size: 12px; padding: 10px;")
        self.load_button.clicked.connect(self.load_new_deal)
        bottom_left_layout.addWidget(self.load_button)
        bottom_left_layout.addStretch()

        bottom_left_widget.setLayout(bottom_left_layout)
        main_layout.addWidget(bottom_left_widget, 1, 0)

        # ========== 中下：牌张出牌按钮区 ==========
        self.cards_widget = QWidget()
        self.cards_layout = QGridLayout()
        self.cards_widget.setLayout(self.cards_layout)
        main_layout.addWidget(self.cards_widget, 1, 1)

        # ========== 右下角：后悔一墩 ==========
        bottom_right_widget = QWidget()
        bottom_right_layout = QVBoxLayout()

        self.undo_button = QPushButton("↶ 后悔一墩")
        self.undo_button.setStyleSheet("font-size: 12px; padding: 10px;")
        self.undo_button.clicked.connect(self.undo_trick)
        bottom_right_layout.addWidget(self.undo_button)
        bottom_right_layout.addStretch()

        bottom_right_widget.setLayout(bottom_right_layout)
        main_layout.addWidget(bottom_right_widget, 1, 2)

        main_widget.setLayout(main_layout)

    def load_demo_deal(self) -> None:
        """加载演示牌局。"""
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
        self.deal = Deal.from_dict(deal_dict)
        self.deal_initial = Deal.from_dict(deal_dict)  # 保存副本
        self.trick = TrickState(leader=self.deal.leader, plays=[])
        self.won = {"N": 0, "E": 0, "S": 0, "W": 0}
        self.tricks_history = []
        self.update_display()

    def update_display(self) -> None:
        """更新所有显示。"""
        if not self.deal:
            return

        # 更新左上角
        trump_text = self.deal.trump or "NT"
        self.trump_label.setText(
            f"将牌: {trump_text}\n\nN-S: {self.won['N'] + self.won['S']} 墩\nE-W: {self.won['E'] + self.won['W']} 墩"
        )

        # 更新中间的四家牌
        self.update_trick_display()

        # 更新牌张按钮
        self.update_card_buttons()

    def update_trick_display(self) -> None:
        """更新当前这一墩的四家牌显示。"""
        if not self.trick:
            return

        plays_dict = {p: "" for p in PLAYERS}
        for player, card in self.trick.plays:
            plays_dict[player] = f"{card.suit}{card.rank}"

        self.label_n.setText(plays_dict["N"] or "—")
        self.label_e.setText(plays_dict["E"] or "—")
        self.label_s.setText(plays_dict["S"] or "—")
        self.label_w.setText(plays_dict["W"] or "—")

        current_player = player_turn(self.trick.leader, len(self.trick.plays))
        self.label_center.setText(f"轮到: {current_player}")

    def update_card_buttons(self) -> None:
        """为当前轮次的玩家生成牌张按钮。"""
        # 清空旧按钮
        while self.cards_layout.count():
            child = self.cards_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        if not self.deal or len(self.trick.plays) >= 4:
            return

        current_player = player_turn(self.trick.leader, len(self.trick.plays))
        hand = self.deal.hands[current_player]
        pretty = hand.to_sorted_strings()

        row = 0
        col = 0
        for suit in SUITS:
            ranks = pretty[suit]
            if not ranks:
                continue

            suit_label = QLabel(f"{suit}:")
            suit_label.setStyleSheet("font-weight: bold;")
            self.cards_layout.addWidget(suit_label, row, col)
            col += 1

            for rank in ranks:
                btn = QPushButton(f"{suit}{rank}")
                btn.setStyleSheet("font-size: 11px; padding: 5px;")
                card = Card(suit=suit, rank=rank)
                btn.clicked.connect(lambda checked, c=card, p=current_player: self.play_card(p, c))
                self.cards_layout.addWidget(btn, row, col)
                col += 1

            row += 1
            col = 0

    def play_card(self, player: str, card: Card) -> None:
        """出牌。"""
        try:
            if not is_legal_play(self.deal, self.trick, player, card):
                self.label_center.setText("非法出牌: 必须跟花色")
                return

            hand = self.deal.hands[player]
            hand.remove_card(card)
            self.trick.plays.append((player, card))

            if len(self.trick.plays) == 4:
                # 一墩完成，判断赢家
                winner = evaluate_trick_winner(self.trick, self.deal.trump)
                self.won[winner] += 1

                # 记录到历史
                plays_display = [(p, f"{c.suit}{c.rank}") for p, c in self.trick.plays]
                self.tricks_history.append({"plays": plays_display, "winner": winner})

                # 开始下一墩
                self.trick = TrickState(leader=winner, plays=[])

            self.update_display()
        except ValueError as e:
            self.label_center.setText(f"错误: {e}")

    def show_history(self) -> None:
        """显示历史轮次。"""
        dialog = HistoryDialog(self.tricks_history, self)
        dialog.exec()

    def load_new_deal(self) -> None:
        """加载新牌局（目前重置为演示）。"""
        self.load_demo_deal()

    def undo_trick(self) -> None:
        """后悔上一墩。"""
        if not self.tricks_history:
            self.label_center.setText("没有可撤销的轮次")
            return

        last_trick = self.tricks_history.pop()
        winner = last_trick["winner"]
        self.won[winner] -= 1

        # 重新构建牌局到上一墩完成前的状态
        self.deal = Deal.from_dict(self.deal_initial.to_dict())  # 重置牌局
        
        # 重新应用已完成的轮次中的出牌
        temp_leader = self.deal.leader
        for trick_info in self.tricks_history:
            for player_str, card_str in trick_info["plays"]:
                suit, rank = card_str[0], card_str[1:]
                card = Card(suit=suit, rank=rank)
                self.deal.hands[player_str].remove_card(card)
            temp_leader = trick_info["winner"]

        # 当前墩
        self.trick = TrickState(leader=temp_leader, plays=[])
        self.update_display()


def main() -> None:
    """主程序。"""
    app = QApplication([])
    window = BridgeGUI()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()

