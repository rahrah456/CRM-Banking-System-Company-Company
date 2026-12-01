"""StatisticsWindow — View layer (Team B). PDF Part 7: statistics dashboard.

Controller -> View
    set_transactions_per_city(dict)   {"London": 120, ...}
    set_balance_per_city(dict)        {"London": 15000.0, "Birmingham": -73.0, ...}
    set_transactions_by_type(dict)    {"Shopping": 80, "Transfer": 30, ...}
    show_error(msg)

View -> Controller (signals)
    refresh_requested()
"""
from PyQt6.QtCore import QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QKeySequence, QPainter, QPen, QShortcut
from PyQt6.QtWidgets import (
    QFrame, QGridLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from . import theme
from .widgets import TopBar, format_money, make_banner, page_title, set_banner


class BarList(QWidget):
    """Horizontal bars, one per label, sorted largest first. Negative values
    grow left from a zero line and are drawn in the error colour."""

    ROW = 36
    LABEL_W = 120
    VALUE_W = 110

    def __init__(self, fmt=lambda v: f"{v:,.0f}", parent=None):
        super().__init__(parent)
        self.fmt = fmt
        self.items = []
        self.setMinimumHeight(80)

    def set_data(self, data: dict):
        self.items = sorted(((str(k), float(v)) for k, v in (data or {}).items()),
                            key=lambda kv: kv[1], reverse=True)
        self.setMinimumHeight(max(80, len(self.items) * self.ROW + 8))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.items:
            p.setPen(QColor(theme.TEXT_MUTED))
            p.setFont(theme.ui_font(10))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No data yet")
            return
        w = self.width()
        bar_left = self.LABEL_W + 12
        bar_w = max(40, w - bar_left - self.VALUE_W - 12)
        pos = max([v for _, v in self.items if v > 0], default=0)
        neg = max([-v for _, v in self.items if v < 0], default=0)
        span = (pos + neg) or 1
        zero_x = bar_left + bar_w * (neg / span)
        label_font = theme.ui_font(10)
        value_font = theme.ui_font(10, QFont.Weight.DemiBold)

        if neg:
            p.setPen(QPen(QColor(theme.LINE), 1))
            p.drawLine(int(zero_x), 2, int(zero_x), len(self.items) * self.ROW)

        for i, (label, v) in enumerate(self.items):
            y = 4 + i * self.ROW
            mid = QRectF(0, y, self.LABEL_W, self.ROW - 8)
            p.setFont(label_font)
            p.setPen(QColor(theme.TEXT))
            p.drawText(mid, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       p.fontMetrics().elidedText(label, Qt.TextElideMode.ElideRight, self.LABEL_W))
            length = bar_w * abs(v) / span
            bar = QRectF(zero_x if v >= 0 else zero_x - length, y + 6, max(length, 2), self.ROW - 20)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.ERROR if v < 0 else theme.ACCENT))
            p.drawRoundedRect(bar, 3, 3)
            p.setFont(value_font)
            p.setPen(QColor(theme.ERROR if v < 0 else theme.TEXT))
            p.drawText(QRectF(w - self.VALUE_W, y, self.VALUE_W, self.ROW - 8),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, self.fmt(v))
        p.end()


class StatCard(QFrame):
    def __init__(self, title: str, fmt, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(4)
        t = QLabel(title)
        t.setObjectName("CardTitle")
        self.meta = QLabel("")
        self.meta.setObjectName("CardMeta")
        lay.addWidget(t)
        lay.addWidget(self.meta)
        lay.addSpacing(12)
        self.bars = BarList(fmt)
        lay.addWidget(self.bars)
        lay.addStretch(1)


class StatisticsWindow(QWidget):
    refresh_requested = pyqtSignal()

    def __init__(self, parent=None, show_top_bar: bool = True):
        super().__init__(parent)
        self.setObjectName("Page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("Company CRM — Statistics")
        self.resize(1180, 760)
        self.setMinimumSize(900, 560)
        self.setStyleSheet(theme.APP_STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.top_bar = TopBar("Statistics") if show_top_bar else None
        if self.top_bar:
            root.addWidget(self.top_bar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(scroll, 1)
        page = QWidget()
        page.setObjectName("Page")
        scroll.setWidget(page)
        body = QVBoxLayout(page)
        body.setContentsMargins(28, 24, 28, 24)
        body.setSpacing(0)

        head, _ = page_title("Statistics")
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setObjectName("Secondary")
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.refresh_requested.emit)
        head.addWidget(self.btn_refresh)
        body.addLayout(head)
        body.addSpacing(18)
        self.banner = make_banner()
        body.addWidget(self.banner)

        grid = QGridLayout()
        grid.setSpacing(20)
        self.card_tx_city = StatCard("Transactions per city", lambda v: f"{v:,.0f}")
        self.card_bal_city = StatCard("Balance per city", format_money)
        self.card_type = StatCard("Transactions by type", lambda v: f"{v:,.0f}")
        grid.addWidget(self.card_tx_city, 0, 0)
        grid.addWidget(self.card_bal_city, 0, 1)
        grid.addWidget(self.card_type, 1, 0, 1, 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        body.addLayout(grid)
        body.addStretch(1)
        QShortcut(QKeySequence("F5"), self, activated=self.refresh_requested.emit)

    # ------------------------------------------------- controller-facing
    def set_transactions_per_city(self, data: dict):
        self.card_tx_city.bars.set_data(data)
        total = sum(data.values()) if data else 0
        self.card_tx_city.meta.setText(f"{total:,} transactions across {len(data or {})} cities")

    def set_balance_per_city(self, data: dict):
        self.card_bal_city.bars.set_data(data)
        net = sum(data.values()) if data else 0
        negative = sum(1 for v in (data or {}).values() if v < 0)
        extra = f" · {negative} below zero" if negative else ""
        self.card_bal_city.meta.setText(f"Net {format_money(net)}{extra}")

    def set_transactions_by_type(self, data: dict):
        self.card_type.bars.set_data(data)
        total = sum(data.values()) if data else 0
        self.card_type.meta.setText(f"{total:,} transactions")

    def show_error(self, msg: str):
        set_banner(self.banner, "error", msg)

    def set_user(self, name: str, role: str):
        if self.top_bar:
            self.top_bar.user.setText(f"{name}  ·  {role}")
