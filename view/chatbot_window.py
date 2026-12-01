"""ChatbotWindow — View layer (Team B). Optional chatbot UI.

Controller -> View
    show_reply(text)     add the assistant's answer to the conversation
    set_busy(bool)       disable input while the controller waits for an answer

View -> Controller (signals)
    message_sent(text)
"""
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from . import theme
from .widgets import TopBar, page_title


class ChatbotWindow(QWidget):
    message_sent = pyqtSignal(str)

    def __init__(self, parent=None, show_top_bar: bool = True):
        super().__init__(parent)
        self.setObjectName("Page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("Company CRM — Assistant")
        self.resize(820, 680)
        self.setMinimumSize(560, 480)
        self.setStyleSheet(theme.APP_STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.top_bar = TopBar("Assistant") if show_top_bar else None
        if self.top_bar:
            root.addWidget(self.top_bar)

        body = QVBoxLayout()
        body.setContentsMargins(28, 24, 28, 20)
        body.setSpacing(0)
        root.addLayout(body, 1)
        head, _ = page_title("Assistant")
        body.addLayout(head)
        body.addSpacing(16)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(
            f"QScrollArea {{ background: {theme.PAPER}; }} QScrollArea > QWidget > QWidget {{ background: {theme.PAPER}; }}")
        holder = QWidget()
        self.history = QVBoxLayout(holder)
        self.history.setContentsMargins(0, 4, 8, 4)
        self.history.setSpacing(10)
        self.empty = QLabel("Ask about a customer's balance, recent transactions\nor which cities have negative balances.")
        self.empty.setObjectName("Empty")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.history.addStretch(1)
        self.history.addWidget(self.empty)
        self.history.addStretch(1)
        self.scroll.setWidget(holder)
        body.addWidget(self.scroll, 1)
        body.addSpacing(14)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.input = QLineEdit()
        self.input.setPlaceholderText("Type a question and press Enter")
        self.input.setFixedHeight(44)
        self.btn_send = QPushButton("Send")
        self.btn_send.setObjectName("Primary")
        self.btn_send.setFixedWidth(110)
        self.btn_send.setCursor(Qt.CursorShape.PointingHandCursor)
        row.addWidget(self.input, 1)
        row.addWidget(self.btn_send)
        body.addLayout(row)

        self.thinking = None
        self.btn_send.clicked.connect(self._send)
        self.input.returnPressed.connect(self._send)

    def _bubble(self, text: str, mine: bool):
        if self.empty is not None:
            self.empty.deleteLater()
            self.empty = None
            # drop the centring stretches, keep messages pinned to the bottom
            for _ in range(2):
                item = self.history.takeAt(self.history.count() - 1)
                del item
        label = QLabel(text)
        label.setObjectName("BubbleUser" if mine else "BubbleBot")
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._fit(label, text)
        row = QHBoxLayout()
        if mine:
            row.addStretch(1)
        row.addWidget(label)
        if not mine:
            row.addStretch(1)
        self.history.addLayout(row)
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(
            self.scroll.verticalScrollBar().maximum()))
        return label

    @staticmethod
    def _fit(label: QLabel, text: str):
        label.setText(text)
        label.ensurePolished()
        width = label.fontMetrics().horizontalAdvance(text) + 32  # + bubble padding
        label.setMaximumWidth(520)
        label.setMinimumWidth(min(520, width))

    def _send(self):
        text = self.input.text().strip()
        if not text or not self.btn_send.isEnabled():
            return
        self.input.clear()
        self._bubble(text, mine=True)
        self.message_sent.emit(text)

    # ------------------------------------------------- controller-facing
    def show_reply(self, text: str):
        if self.thinking is not None:
            self._fit(self.thinking, text)
            self.thinking = None
        else:
            self._bubble(text, mine=False)

    def set_busy(self, busy: bool):
        self.input.setEnabled(not busy)
        self.btn_send.setEnabled(not busy)
        if busy and self.thinking is None:
            self.thinking = self._bubble("Thinking…", mine=False)
        if not busy:
            self.input.setFocus()

    def set_user(self, name: str, role: str):
        if self.top_bar:
            self.top_bar.user.setText(f"{name}  ·  {role}")
