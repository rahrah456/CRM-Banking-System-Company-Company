"""TransactionWindow — View layer (Team B).

Shows invoices/transactions with search, filter and sorting (PDF Part 5).

MVC contract
------------
The view only displays what the controller gives it. Search / filter / sort
change what is *shown*, never the data itself.

Controller -> View
    set_transactions(rows)       rows: list of dicts OR objects with attributes
                                 card_id, transaction_id, amount, amount_paid,
                                 transaction_type, fraud_flag
    set_transaction_types(list)  e.g. ["Shopping", "Transfer", "Withdrawal", "Deposit"]
    set_user(name, role)         shown in the top bar
    set_loading(True/False)
    show_error(message) / clear_error()

View -> Controller (signals)
    refresh_requested()
    transaction_activated(transaction_id: str)   double-click / Enter on a row
"""
from PyQt6.QtCore import (
    QAbstractTableModel, QModelIndex, QRectF, QSortFilterProxyModel, Qt, pyqtSignal,
)
from PyQt6.QtGui import QColor, QFont, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QPushButton, QStackedWidget, QStyledItemDelegate, QStyle, QTableView,
    QVBoxLayout, QWidget,
)

from . import theme
from .widgets import TopBar

DEFAULT_TYPES = ["Shopping", "Transfer", "Withdrawal", "Deposit"]
FIELDS = ["card_id", "transaction_id", "transaction_type", "amount", "amount_paid", "fraud_flag"]
HEADERS = ["Card number", "Transaction ID", "Type", "Amount", "Amount paid", "Fraud flag"]
COL_CARD, COL_ID, COL_TYPE, COL_AMOUNT, COL_PAID, COL_FRAUD = range(6)
SORT_ROLE = Qt.ItemDataRole.UserRole + 1


def _get(row, key):
    return row.get(key) if isinstance(row, dict) else getattr(row, key, None)


def format_card(card_id) -> str:
    digits = "".join(ch for ch in str(card_id) if ch.isdigit())
    return " ".join(digits[i:i + 4] for i in range(0, len(digits), 4)) or str(card_id)


def format_money(value) -> str:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "—"
    return f"-£{abs(v):,.2f}" if v < 0 else f"£{v:,.2f}"


# --------------------------------------------------------------------------
class TransactionTableModel(QAbstractTableModel):
    """Read-only table model. Holds a display copy of the rows."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows = []

    def set_rows(self, rows):
        self.beginResetModel()
        self._rows = [{k: _get(r, k) for k in FIELDS} for r in rows]
        self.endResetModel()

    def row_dict(self, row: int) -> dict:
        return self._rows[row]

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent=QModelIndex()):
        return len(HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal:
            if role == Qt.ItemDataRole.DisplayRole:
                return HEADERS[section].upper()
            if role == Qt.ItemDataRole.TextAlignmentRole:
                right = section in (COL_AMOUNT, COL_PAID)
                return int((Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft)
                           | Qt.AlignmentFlag.AlignVCenter)
        return None

    def flags(self, index):
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable  # never editable

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        r = self._rows[index.row()]
        c = index.column()
        if role == Qt.ItemDataRole.DisplayRole:
            if c == COL_CARD:
                return format_card(r["card_id"])
            if c == COL_ID:
                return str(r["transaction_id"])
            if c == COL_TYPE:
                return str(r["transaction_type"] or "—")
            if c == COL_AMOUNT:
                return format_money(r["amount"])
            if c == COL_PAID:
                return format_money(r["amount_paid"])
            if c == COL_FRAUD:
                return "Flagged" if r["fraud_flag"] else "—"
        if role == SORT_ROLE:
            if c in (COL_AMOUNT, COL_PAID):
                return float(r[FIELDS[c]] or 0)
            if c == COL_FRAUD:
                return 1 if r["fraud_flag"] else 0
            return str(r[FIELDS[c]])
        if role == Qt.ItemDataRole.TextAlignmentRole:
            right = c in (COL_AMOUNT, COL_PAID)
            return int((Qt.AlignmentFlag.AlignRight if right else Qt.AlignmentFlag.AlignLeft)
                       | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.ForegroundRole and c == COL_ID:
            return QColor(theme.TEXT_MUTED)
        if role == Qt.ItemDataRole.ToolTipRole and c == COL_FRAUD and r["fraud_flag"]:
            return "Marked as possible fraud"
        return None


class TransactionFilter(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.search = ""
        self.tx_type = ""        # "" = all
        self.fraud = "all"       # all | flagged | clear
        self.setSortRole(SORT_ROLE)

    def update(self, search=None, tx_type=None, fraud=None):
        if search is not None:
            self.search = search.replace(" ", "").lower()
        if tx_type is not None:
            self.tx_type = tx_type
        if fraud is not None:
            self.fraud = fraud
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent):
        r = self.sourceModel().row_dict(source_row)
        if self.search:
            card = str(r["card_id"]).replace(" ", "").lower()
            tid = str(r["transaction_id"]).lower()
            if self.search not in card and self.search not in tid:
                return False
        if self.tx_type and str(r["transaction_type"]) != self.tx_type:
            return False
        if self.fraud == "flagged" and not r["fraud_flag"]:
            return False
        if self.fraud == "clear" and r["fraud_flag"]:
            return False
        return True


class FraudFlagDelegate(QStyledItemDelegate):
    """Draws flagged rows as a small red tag; unflagged as a muted dash."""

    def paint(self, painter, option, index):
        self.initStyleOption(option, index)
        option.text = ""
        option.widget.style().drawControl(QStyle.ControlElement.CE_ItemViewItem, option, painter, option.widget)
        flagged = index.data(SORT_ROLE) == 1
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        rect = option.rect.adjusted(12, 0, -12, 0)
        if flagged:
            f = QFont(theme.UI_FAMILY, 9)
            f.setWeight(QFont.Weight.DemiBold)
            painter.setFont(f)
            w = painter.fontMetrics().horizontalAdvance("Flagged") + 20
            pill = QRectF(rect.left(), rect.center().y() - 11, w, 22)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(theme.ERROR_BG))
            painter.drawRoundedRect(pill, 11, 11)
            painter.setPen(QColor(theme.ERROR))
            painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, "Flagged")
        else:
            painter.setPen(QColor(theme.TEXT_MUTED))
            painter.drawText(rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "—")
        painter.restore()


# --------------------------------------------------------------------------
class TransactionWindow(QWidget):
    refresh_requested = pyqtSignal()
    transaction_activated = pyqtSignal(str)

    def __init__(self, parent=None, show_top_bar: bool = True):
        super().__init__(parent)
        self.setObjectName("Page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("Company CRM — Transactions")
        self.resize(1180, 760)
        self.setMinimumSize(900, 560)
        self.setStyleSheet(theme.TABLE_STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.top_bar = TopBar("Transactions") if show_top_bar else None
        if self.top_bar:
            root.addWidget(self.top_bar)

        body = QVBoxLayout()
        body.setContentsMargins(28, 24, 28, 20)
        body.setSpacing(0)
        root.addLayout(body, 1)

        # title row
        head = QHBoxLayout()
        head.setSpacing(12)
        title = QLabel("Transactions")
        title.setObjectName("PageTitle")
        self.count_label = QLabel("")
        self.count_label.setObjectName("Count")
        head.addWidget(title, 0, Qt.AlignmentFlag.AlignBaseline)
        head.addWidget(self.count_label, 0, Qt.AlignmentFlag.AlignBaseline)
        head.addStretch(1)
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setObjectName("Secondary")
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.refresh_requested.emit)
        head.addWidget(self.btn_refresh)
        body.addLayout(head)
        body.addSpacing(18)

        # toolbar: search + filters
        bar = QHBoxLayout()
        bar.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search card number or transaction ID")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(42)
        self.type_filter = QComboBox()
        self.type_filter.setFixedHeight(42)
        self.type_filter.setMinimumWidth(170)
        self.fraud_filter = QComboBox()
        self.fraud_filter.setFixedHeight(42)
        self.fraud_filter.setMinimumWidth(170)
        self.fraud_filter.addItem("Any fraud status", "all")
        self.fraud_filter.addItem("Flagged only", "flagged")
        self.fraud_filter.addItem("Not flagged", "clear")
        self.btn_clear = QPushButton("Clear filters")
        self.btn_clear.setObjectName("Secondary")
        self.btn_clear.setCursor(Qt.CursorShape.PointingHandCursor)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.type_filter)
        bar.addWidget(self.fraud_filter)
        bar.addWidget(self.btn_clear)
        body.addLayout(bar)
        body.addSpacing(12)

        self.banner = QLabel()
        self.banner.setObjectName("Banner")
        self.banner.setProperty("kind", "error")
        self.banner.setWordWrap(True)
        self.banner.hide()
        body.addWidget(self.banner)

        # table / empty state
        self.model = TransactionTableModel(self)
        self.proxy = TransactionFilter(self)
        self.proxy.setSourceModel(self.model)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(COL_ID, Qt.SortOrder.AscendingOrder)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setStyleSheet("QTableView { outline: 0; }")
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setItemDelegateForColumn(COL_FRAUD, FraudFlagDelegate(self.table))
        hh = self.table.horizontalHeader()
        hh.setHighlightSections(False)
        hh.setSortIndicatorShown(True)
        hh.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(COL_TYPE, QHeaderView.ResizeMode.Stretch)
        hh.setMinimumSectionSize(120)
        self.table.doubleClicked.connect(self._activate)
        QShortcut(QKeySequence(Qt.Key.Key_Return), self.table,
                  activated=lambda: self._activate(self.table.currentIndex()))

        self.empty = QLabel("")
        self.empty.setObjectName("Empty")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setStyleSheet(
            f"background: {theme.SURFACE}; border: 1px solid {theme.LINE}; border-radius: 8px;")

        self.view_stack = QStackedWidget()
        self.view_stack.addWidget(self.table)
        self.view_stack.addWidget(self.empty)
        body.addWidget(self.view_stack, 1)
        body.addSpacing(12)

        self.summary = QLabel("")
        self.summary.setObjectName("Summary")
        body.addWidget(self.summary)

        # wiring
        self.search.textChanged.connect(lambda t: self._apply(search=t))
        self.type_filter.currentIndexChanged.connect(
            lambda _: self._apply(tx_type=self.type_filter.currentData()))
        self.fraud_filter.currentIndexChanged.connect(
            lambda _: self._apply(fraud=self.fraud_filter.currentData()))
        self.btn_clear.clicked.connect(self.clear_filters)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self.search.setFocus)
        QShortcut(QKeySequence("F5"), self, activated=self.refresh_requested.emit)

        self.set_transaction_types(DEFAULT_TYPES)
        self._update_footer()
        self.table.setFocus()

    # ------------------------------------------------------- internal
    def _apply(self, **kw):
        self.proxy.update(**kw)
        self._update_footer()

    def _activate(self, index):
        if index.isValid():
            src = self.proxy.mapToSource(index)
            self.transaction_activated.emit(str(self.model.row_dict(src.row())["transaction_id"]))

    def _filters_active(self) -> bool:
        return bool(self.search.text() or self.type_filter.currentData() or
                    self.fraud_filter.currentData() != "all")

    def _update_footer(self):
        total = self.model.rowCount()
        shown = self.proxy.rowCount()
        active = self._filters_active()
        self.btn_clear.setEnabled(active)
        self.count_label.setText(f"{shown:,} of {total:,}" if active else f"{total:,}")

        if total == 0:
            self.empty.setText("No transactions yet.\nThey will appear here once invoices are recorded.")
            self.view_stack.setCurrentWidget(self.empty)
        elif shown == 0:
            self.empty.setText("No transactions match these filters.\nTry a shorter search or clear the filters.")
            self.view_stack.setCurrentWidget(self.empty)
        else:
            self.view_stack.setCurrentWidget(self.table)

        amount = paid = 0.0
        flagged = 0
        for i in range(shown):
            r = self.model.row_dict(self.proxy.mapToSource(self.proxy.index(i, 0)).row())
            amount += float(r["amount"] or 0)
            paid += float(r["amount_paid"] or 0)
            flagged += 1 if r["fraud_flag"] else 0
        self.summary.setText(
            f"Showing {shown:,}   ·   Amount {format_money(amount)}   ·   "
            f"Paid {format_money(paid)}   ·   {flagged} flagged" if shown else "")

    # ------------------------------------------------- controller-facing
    def set_transactions(self, rows):
        self.model.set_rows(rows)
        self.clear_error()
        self._update_footer()

    def set_transaction_types(self, types):
        current = self.type_filter.currentData()
        self.type_filter.blockSignals(True)
        self.type_filter.clear()
        self.type_filter.addItem("All types", "")
        for t in types:
            self.type_filter.addItem(t, t)
        idx = self.type_filter.findData(current) if current else 0
        self.type_filter.setCurrentIndex(max(idx, 0))
        self.type_filter.blockSignals(False)

    def set_user(self, name: str, role: str):
        if self.top_bar:
            self.top_bar.user.setText(f"{name}  ·  {role}")

    def set_loading(self, loading: bool):
        self.btn_refresh.setEnabled(not loading)
        self.btn_refresh.setText("Loading…" if loading else "Refresh")
        self.table.setEnabled(not loading)

    def show_error(self, message: str):
        self.banner.setText(message)
        self.banner.setFixedHeight(self.banner.heightForWidth(max(self.width() - 56, 300)))
        self.banner.show()

    def clear_error(self):
        self.banner.hide()

    def clear_filters(self):
        for w in (self.search, self.type_filter, self.fraud_filter):
            w.blockSignals(True)
        self.search.clear()
        self.type_filter.setCurrentIndex(0)
        self.fraud_filter.setCurrentIndex(0)
        for w in (self.search, self.type_filter, self.fraud_filter):
            w.blockSignals(False)
        self.proxy.update(search="", tx_type="", fraud="all")
        self._update_footer()
