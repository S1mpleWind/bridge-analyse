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
    QHBoxLayout,
    QMessageBox,
    QWidget,
    QScrollArea,
    QButtonGroup,
)

from bridge_review.engine import TrickState, evaluate_trick_winner, is_legal_play, player_turn
from bridge_review.models import Card, Deal, Hand, PLAYERS, SUITS
from bridge_review.text_parser import parse_hand_text

SUIT_SYMBOLS = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}

class LoadDealDialog(QDialog):
    """加载新牌局的对话框。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("导入新牌局")
        self.setGeometry(100, 100, 600, 400)
        self.deal = None

        layout = QVBoxLayout()

        # 说明标签
        help_label = QTextEdit()
        help_label.setReadOnly(True)
        help_label.setText(
            "请输入4家的手牌数据（顺序必须为 北(N), 东(E), 南(S), 西(W)）。支持两种格式：\n\n"
            "1. 单行模式：每行代表一家的牌，共4行，花色之间用空格/不分隔。\n"
            "   例如:\n"
            "   S: AKQJ765  H: 543  D: 543  C: 543\n"
            "   S: T98  H: AKQJ  D: AKQ  C: AKQ\n"
            "   S: 765  H: T98  D: T98  C: T987\n"
            "   S: 432  H: 762  D: J762  C: 62J\n\n"
            "2. 多行模式：每家各占4行（按S H D C换行），共16行。"
        )
        help_label.setStyleSheet("font-size: 13px; color: #444; font-weight: bold; background: transparent; border: none;")
        help_label.setMaximumHeight(200)
        layout.addWidget(help_label)

        # 文本编辑框 - 自动填充示例
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText(
            "粘贴或输入牌局信息...\n\n"
            "【单行模式示例】(第一行为北, 第二行为东...以此类推):\n"
            "S: AKQJ765  H: 543  D: 543  C: 543\n"
            "S: T98  H: AKQJ  D: AKQ  C: AKQ\n"
            "S: 765  H: T98  D: T98  C: T987\n"
            "S: 432  H: 762  D: J762  C: 62J\n\n"
            "【多行模式示例】(前四行为北, 接下来的四行为东...以此类推):\n"
            "S: AKQJ765\nH: 543\nD: 543\nC: 543\n..."
        )
        self.text_edit.setMinimumHeight(150)
        
        layout.addWidget(QLabel("牌局数据:"))
        layout.addWidget(self.text_edit)

        # 将牌选择
        trump_layout = QHBoxLayout()
        trump_layout.addWidget(QLabel("将牌:"))
        self.trump_group = QButtonGroup(self)
        for suit in SUITS:
            symbol = SUIT_SYMBOLS.get(suit, suit)
            btn = QPushButton(symbol)
            btn.setMaximumWidth(50)
            btn.setCheckable(True)
            color_prop = "color: #C62828;" if suit in ["H", "D"] else "color: black;"
            btn.setStyleSheet(f"QPushButton {{ {color_prop} }} QPushButton:checked {{ background-color: #B3E5FC; font-weight: bold; border: 2px solid #0288D1; {color_prop} }}")
            btn.clicked.connect(lambda checked, s=suit: self.set_trump(s))
            self.trump_group.addButton(btn)
            trump_layout.addWidget(btn)
            
        btn_nt = QPushButton("NT")
        btn_nt.setMaximumWidth(50)
        btn_nt.setCheckable(True)
        btn_nt.setStyleSheet("QPushButton { color: black; } QPushButton:checked { background-color: #B3E5FC; font-weight: bold; border: 2px solid #0288D1; color: black; }")
        btn_nt.clicked.connect(lambda: self.set_trump("NT"))
        self.trump_group.addButton(btn_nt)
        trump_layout.addWidget(btn_nt)
        
        trump_layout.addStretch()
        self.trump_label = QLabel("(未选择)")
        trump_layout.addWidget(self.trump_label)
        layout.addLayout(trump_layout)
        self.selected_trump = None

        # 首家选择
        leader_layout = QHBoxLayout()
        leader_layout.addWidget(QLabel("首家:"))
        self.leader_group = QButtonGroup(self)
        for player in PLAYERS:
            btn = QPushButton(player)
            btn.setMaximumWidth(50)
            btn.setCheckable(True)
            btn.setStyleSheet("QPushButton { color: black; } QPushButton:checked { background-color: #B3E5FC; font-weight: bold; border: 2px solid #0288D1; color: black; }")
            btn.clicked.connect(lambda checked, p=player: self.set_leader(p))
            self.leader_group.addButton(btn)
            leader_layout.addWidget(btn)
            
        leader_layout.addStretch()
        self.leader_label = QLabel("(未选择)")
        leader_layout.addWidget(self.leader_label)
        layout.addLayout(leader_layout)
        self.selected_leader = None

        # 按钮
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        cancel_btn = QPushButton("取消")
        ok_btn.clicked.connect(self.load_deal)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addStretch()
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def set_trump(self, suit: str) -> None:
        """设置将牌。"""
        self.selected_trump = suit
        display_suit = SUIT_SYMBOLS.get(suit, suit) if suit != "NT" else "NT"
        self.trump_label.setText(display_suit)

    def set_leader(self, player: str) -> None:
        """设置首家。"""
        self.selected_leader = player
        self.leader_label.setText(player)

    def load_deal(self) -> None:
        """解析并加载牌局。"""
        if not self.selected_trump:
            QMessageBox.warning(self, "错误", "请选择将牌")
            return
        if not self.selected_leader:
            QMessageBox.warning(self, "错误", "请选择首家")
            return

        text = self.text_edit.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "错误", "请输入牌局数据")
            return

        try:
            # 尝试解析
            lines = text.split('\n')
            hands = {"N": {}, "E": {}, "S": {}, "W": {}}

            # 简单的解析：每行代表一家的所有牌
            players_order = ["N", "E", "S", "W"]
            hand_idx = 0

            for line in lines:
                line = line.strip()
                if not line:
                    continue
                if hand_idx >= 4:
                    break

                # 使用 parse_hand_text 解析
                parsed = parse_hand_text(line)
                hands[players_order[hand_idx]] = parsed
                hand_idx += 1

            if hand_idx < 4:
                QMessageBox.warning(self, "错误", f"只输入了 {hand_idx} 家的牌，需要 4 家")
                return

            # 创建 Deal
            self.deal = Deal(
                hands=hands,
                trump=self.selected_trump,
                leader=self.selected_leader,
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "解析错误", f"无法解析牌局数据:\n{e}")



class BridgeGUI(QMainWindow):
    """桥牌复盘 PyQt6 主窗口。"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("桥牌复盘 - PyQt6 GUI")
        self.setGeometry(100, 100, 1400, 900)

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

        outer_layout = QHBoxLayout()
        outer_layout.setContentsMargins(10, 10, 10, 10)

        # 左侧：主布局
        left_layout = QVBoxLayout()
        left_layout.setSpacing(10)

        # ========== 上面：牌局信息区 ==========
        top_layout = QHBoxLayout()
        top_layout.setSpacing(20)

        # 左上：将牌和得墩
        top_left_widget = QWidget()
        top_left_layout = QVBoxLayout()
        self.trump_label = QLabel("将牌: NT\n\nN-S: 0 墩\nE-W: 0 墩")
        self.trump_label.setStyleSheet(
            "font-size: 20px; font-weight: bold; color: black; "
            "background-color: #f5f5f5; padding: 15px; border-radius: 5px;"
        )
        self.trump_label.setMinimumWidth(150)
        top_left_layout.addWidget(self.trump_label)
        top_left_layout.addStretch()
        top_left_widget.setLayout(top_left_layout)
        top_layout.addWidget(top_left_widget)

        # 中上：当前轮次提示
        status_widget = QWidget()
        status_layout = QVBoxLayout()
        self.status_label = QLabel("就绪，等待开始")
        self.status_label.setStyleSheet(
            "font-size: 20px; background-color: #e8f4f8; padding: 15px; color: black; border-radius: 5px;"
        )
        self.status_label.setMinimumHeight(60)
        status_layout.addWidget(self.status_label)
        status_widget.setLayout(status_layout)
        top_layout.addWidget(status_widget, 1)

        # 右上：按钮组
        top_right_widget = QWidget()
        top_right_layout = QVBoxLayout()
        top_right_layout.setSpacing(8)

        self.load_button = QPushButton("📥 导入新牌局")
        self.load_button.setStyleSheet("font-size: 12px; padding: 10px; background-color: #C8E6C9; color: black; border: 1px solid #4CAF50; border-radius: 5px; font-weight: bold;")
        self.load_button.clicked.connect(self.load_new_deal)
        top_right_layout.addWidget(self.load_button)

        self.undo_button = QPushButton("↶ 后悔一墩")
        self.undo_button.setStyleSheet("font-size: 12px; padding: 10px; background-color: #FFE082; color: black; border: 1px solid #FF9800; border-radius: 5px; font-weight: bold;")
        self.undo_button.clicked.connect(self.undo_trick)
        top_right_layout.addWidget(self.undo_button)

        top_right_layout.addStretch()
        top_right_widget.setLayout(top_right_layout)
        top_layout.addWidget(top_right_widget)

        left_layout.addLayout(top_layout)

        # ========== 中间：当前这一墩的四家牌（棋盘式） ==========
        middle_layout = QGridLayout()
        middle_layout.setSpacing(10)

        # 上面: N
        self.frame_n = QWidget()
        self.layout_n = QVBoxLayout(self.frame_n)
        self.layout_n.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.frame_n.setStyleSheet("background-color: #A5D6A7; border: 2px solid #2E7D32; border-radius: 5px;")
        middle_layout.addWidget(self.frame_n, 0, 1)

        # 左边: W
        self.frame_w = QWidget()
        self.layout_w = QVBoxLayout(self.frame_w)
        self.layout_w.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.frame_w.setStyleSheet("background-color: #F48FB1; border: 2px solid #C2185B; border-radius: 5px;")
        middle_layout.addWidget(self.frame_w, 1, 0)

        # 中间: 当前轮数或提示
        self.label_center = QLabel("(等待开始)")
        self.label_center.setStyleSheet(
            "background-color: #E0E0E0; padding: 20px; font-size: 14px; font-weight: bold; "
            "border: 2px solid #757575; border-radius: 5px; color: #000;"
        )
        self.label_center.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_center.setMinimumHeight(150)
        middle_layout.addWidget(self.label_center, 1, 1)

        # 右边: E
        self.frame_e = QWidget()
        self.layout_e = QVBoxLayout(self.frame_e)
        self.layout_e.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.frame_e.setStyleSheet("background-color: #90CAF9; border: 2px solid #1565C0; border-radius: 5px;")
        middle_layout.addWidget(self.frame_e, 1, 2)

        # 下面: S
        self.frame_s = QWidget()
        self.layout_s = QVBoxLayout(self.frame_s)
        self.layout_s.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.frame_s.setStyleSheet("background-color: #FFE082; border: 2px solid #FF8F00; border-radius: 5px;")
        middle_layout.addWidget(self.frame_s, 2, 1)

        middle_layout.setRowStretch(0, 1)
        middle_layout.setRowStretch(1, 1)
        middle_layout.setRowStretch(2, 1)
        middle_layout.setColumnStretch(0, 1)
        middle_layout.setColumnStretch(1, 1)
        middle_layout.setColumnStretch(2, 1)

        left_layout.addLayout(middle_layout, 2)
        outer_layout.addLayout(left_layout, stretch=3)

        # ========== 右侧：历史轮次记录 ==========
        right_layout = QVBoxLayout()
        history_title = QLabel("📋 历史轮次")
        history_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.history_text = QTextEdit()
        self.history_text.setReadOnly(True)
        self.history_text.setMinimumWidth(250)
        self.history_text.setMaximumWidth(350)
        self.history_text.setStyleSheet("background-color: #f7f9fa; border: 1px solid #ccc; font-size: 14px; border-radius: 5px;")
        
        right_layout.addWidget(history_title)
        right_layout.addWidget(self.history_text)
        outer_layout.addLayout(right_layout, stretch=1)

        main_widget.setLayout(outer_layout)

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
        trump_symbol = SUIT_SYMBOLS.get(self.deal.trump, self.deal.trump) if self.deal.trump else "NT"
        self.trump_label.setText(
            f"将牌: {trump_symbol}\n\nN-S: {self.won['N'] + self.won['S']} 墩\nE-W: {self.won['E'] + self.won['W']} 墩"
        )

        # 更新中间的四家牌并渲染按钮
        self.update_trick_display()
        
        # 更新右侧历史记录
        self.update_history_display()

    def update_trick_display(self) -> None:
        """更新四周四家牌显示以及中间的当前墩显示。"""
        if not self.trick or not self.deal:
            return

        # 获取当前应出牌玩家
        current_player = None
        if len(self.trick.plays) < 4:
            current_player = player_turn(self.trick.leader, len(self.trick.plays))

        # 更新四家手牌区域的布局
        self._render_player_hand("N", self.frame_n, current_player)
        self._render_player_hand("E", self.frame_e, current_player)
        self._render_player_hand("S", self.frame_s, current_player)
        self._render_player_hand("W", self.frame_w, current_player)

        # 更新中间的当前墩
        plays_html = []
        for player, card in self.trick.plays:
            color = "#C62828" if card.suit in ["H", "D"] else "#000000"
            plays_html.append(f'{player}: <span style="color:{color}; font-size:18px;">{SUIT_SYMBOLS[card.suit]}{card.rank}</span>')

        if len(self.trick.plays) >= 4:
            center_text = "<b>本墩完成</b><br><br>" + "<br>".join(plays_html)
        else:
            center_text = f"<b>轮到: {current_player} ({len(self.trick.plays)}/4)</b><br><br>" + "<br>".join(plays_html)
            
        self.label_center.setText(center_text)

    def _render_player_hand(self, player: str, frame: QWidget, current_player: Optional[str]) -> None:
        """渲染玩家的手牌区域为花色按钮或文本。"""
        layout = frame.layout()
        # 清空布局
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                # 删除内部布局的部件
                while item.layout().count():
                    sub_item = item.layout().takeAt(0)
                    if sub_item.widget():
                        sub_item.widget().deleteLater()
                item.layout().deleteLater()

        is_my_turn = (player == current_player)

        # 浅色背景配置
        base_colors = {
            "N": {"bg": "#E8F5E9", "border": "#2E7D32"},
            "E": {"bg": "#E3F2FD", "border": "#1565C0"},
            "S": {"bg": "#FFFDE7", "border": "#F57F17"},
            "W": {"bg": "#FCE4EC", "border": "#C2185B"},
        }

        # 更新边框和颜色
        bg_col = base_colors[player]["bg"]
        bord_col = base_colors[player]["border"]
        border_width = "4px" if is_my_turn else "1px"
        frame.setStyleSheet(f"background-color: {bg_col}; border: {border_width} solid {bord_col}; border-radius: 5px;")

        # 玩家标题
        title = QLabel(f"<b>{player}</b>")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 16px; margin-bottom: 5px; color: #000; border: none; background: transparent;")
        layout.addWidget(title)

        hand = self.deal.hands[player]
        pretty = hand.to_sorted_strings()
        
        has_cards = False
        for suit in ["S", "H", "D", "C"]:
            ranks = pretty[suit]
            if not ranks:
                continue
            has_cards = True
            
            suit_layout = QHBoxLayout()
            symbol_color = "#C62828" if suit in ["H", "D"] else "#000000"
            suit_label = QLabel(f"<span style='color:{symbol_color}'>{SUIT_SYMBOLS[suit]}</span> ")
            suit_label.setStyleSheet("font-size: 16px; font-weight: bold; border: none; background: transparent;")
            suit_layout.addWidget(suit_label)

            for rank in ranks:
                btn = QPushButton(rank)
                text_color = "#C62828" if suit in ["H", "D"] else "#000000"
                # 一直以按钮形式显示
                btn.setStyleSheet(
                    f"font-size: 19px; font-weight: bold; padding: 4px; "
                    f"background-color: #FAFAFA; border: 1px solid #9E9E9E; border-radius: 3px; "
                    f"color: {text_color}; min-width: 25px; "
                )
                
                if is_my_turn:
                    # 轮到的人按钮可点
                    card = Card(suit=suit, rank=rank)
                    btn.clicked.connect(lambda checked, c=card, p=player: self.play_card(p, c))
                    btn.setCursor(Qt.CursorShape.PointingHandCursor)
                else:
                    # 不轮到的人按钮保留外观，但是disabled
                    btn.setEnabled(False)
                    # QPushButton 设置 enabled(False) 时可能有默认淡化效果
                    # 用样式覆盖：
                    btn.setStyleSheet(
                        f"font-size: 17px; font-weight: bold; padding: 4px; "
                        f"background-color: #FAFAFA; border: 1px solid #CCCCCC; border-radius: 3px; "
                        f"color: {text_color}; min-width: 25px; "
                    )
                
                suit_layout.addWidget(btn)
            
            suit_layout.addStretch()
            layout.addLayout(suit_layout)

        if not has_cards:
            empty_lbl = QLabel("(无牌)")
            empty_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_lbl.setStyleSheet("color: #000; border: none; background: transparent;")
            layout.addWidget(empty_lbl)
            
        layout.addStretch()

    def play_card(self, player: str, card: Card) -> None:
        """出牌。"""
        try:
            if not is_legal_play(self.deal, self.trick, player, card):
                self.status_label.setText("❌ 非法出牌: 必须跟花色")
                self.status_label.setStyleSheet(
                    "font-size: 14px; background-color: #ffebee; padding: 15px; border-radius: 5px; color: #c62828;"
                )
                return

            hand = self.deal.hands[player]
            hand.remove_card(card)
            self.trick.plays.append((player, card))

            if len(self.trick.plays) == 4:
                # 一墩完成，判断赢家
                winner = evaluate_trick_winner(self.trick, self.deal.trump)
                self.won[winner] += 1

                # 记录到历史
                plays_record = [(p, c.suit, c.rank) for p, c in self.trick.plays]
                self.tricks_history.append({"plays": plays_record, "winner": winner})

                # 更新状态
                self.status_label.setText(f"✓ 第 {len(self.tricks_history)} 墩完成，赢家: {winner}")
                self.status_label.setStyleSheet(
                    "font-size: 14px; color:black ;background-color: #e8f5e9; padding: 15px; border-radius: 5px; color: #2e7d32;"
                )

                # 开始下一墩
                self.trick = TrickState(leader=winner, plays=[])
            else:
                # 继续当前墩
                next_player = player_turn(self.trick.leader, len(self.trick.plays))
                card_symbol = SUIT_SYMBOLS.get(card.suit, card.suit)
                self.status_label.setText(f"✓ {player} 出了 {card_symbol}{card.rank}，轮到 {next_player}")
                self.status_label.setStyleSheet(
                    "font-size: 14px; background-color: #e3f2fd; padding: 15px; border-radius: 5px;"
                )

            self.update_display()
        except ValueError as e:
            self.status_label.setText(f"❌ 错误: {e}")
            self.status_label.setStyleSheet(
                "font-size: 14px; background-color: #ffebee; padding: 15px; border-radius: 5px; color: #c62828;"
            )

    def update_history_display(self) -> None:
        """更新右侧历史记录面板。"""
        if not self.tricks_history:
            self.history_text.setHtml("<span style='color: #666;'>还没有任何轮次</span>")
            return

        history_html = []
        for i, trick in enumerate(self.tricks_history, 1):
            winner = trick.get("winner", "?")
            plays = trick.get("plays", [])
            
            displays = []
            for p, suit, rank in plays:
                sym = SUIT_SYMBOLS.get(suit, suit)
                color = "#C62828" if suit in ["H", "D"] else "#000000"
                displays.append(f'{p}: <span style="color:{color}">{sym}{rank}</span>')
                
            plays_str = " | ".join(displays)
            history_html.append(f"<div style='margin-bottom: 8px; color: black;'><b>第 {i} 墩</b> (赢家: <b>{winner}</b>)<br>{plays_str}</div>")

        self.history_text.setHtml("".join(history_html))
        # 滚动到底部
        self.history_text.verticalScrollBar().setValue(self.history_text.verticalScrollBar().maximum())

    def load_new_deal(self) -> None:
        """加载新牌局。"""
        dialog = LoadDealDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.deal:
            self.deal = dialog.deal
            self.deal_initial = Deal.from_dict(dialog.deal.to_dict())  # 保存副本
            self.trick = TrickState(leader=self.deal.leader, plays=[])
            self.won = {"N": 0, "E": 0, "S": 0, "W": 0}
            self.tricks_history = []
            self.status_label.setText(f"✓ 加载新牌局成功")
            self.status_label.setStyleSheet(
                "font-size: 14px; background-color: #e8f5e9; padding: 15px; border-radius: 5px; color: #2e7d32;"
            )
            self.update_display()

    def undo_trick(self) -> None:
        """后悔上一墩。"""
        if not self.tricks_history:
            self.status_label.setText("❌ 没有可撤销的轮次")
            self.status_label.setStyleSheet(
                "font-size: 14px; background-color: #ffebee; padding: 15px; border-radius: 5px; color: #c62828;"
            )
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
        self.status_label.setText(f"✓ 已撤销第 {len(self.tricks_history) + 1} 墩")
        self.status_label.setStyleSheet(
            "font-size: 14px; background-color: #e3f2fd; padding: 15px; border-radius: 5px;"
        )
        self.update_display()


def main() -> None:
    """主程序。"""
    app = QApplication([])
    window = BridgeGUI()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()

