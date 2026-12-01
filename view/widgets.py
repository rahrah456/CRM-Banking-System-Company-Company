"""Small building blocks shared by the View windows (Team B).

Nothing in here touches data: the table model only keeps a display copy
of the rows a controller passes in.
"""
from PyQt6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QStackedWidget, QTableView, QWidget,
)

from . import theme

SORT_ROLE = Qt.ItemDataRole.UserRole + 1


def get_value(row, key):
    """Read a field from a dict or from an object attribute (Team A's classes)."""
    return row.get(key) if isinstance(row, dict) else getattr(row, key, None)


def format_money(value) -> str:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "—"
    return f"-£{abs(v):,.2f}" if v < 0 else f"£{v:,.2f}"


# ---------------------------------------------------------------- top bar
class TopBar(QWidget):
    """Slim brand bar used when a window is opened on its own."""

    def __init__(self, section: str, parent=None):
        super().__init__(parent)
        self.setObjectName("TopBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(56)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(28, 0, 28, 0)
        lay.setSpacing(14)
        brand = QLabel("Company")
        brand.setStyleSheet(
            f"color: {theme.PAPER}; font-family: '{theme.display_family()}'; font-size: 26px;")
        rule = QLabel()
        rule.setFixedSize(1, 20)
        rule.setStyleSheet(f"background: {theme.BRASS};")
        title = QLabel(section)
        title.setObjectName("TopBarTitle")
        self.user = QLabel("")
        self.user.setObjectName("TopBarMeta")
        lay.addWidget(brand)
        lay.addWidget(rule)
        lay.addWidget(title)
        lay.addStretch(1)
        lay.addWidget(self.user)


# ---------------------------------------------------------------- banner
def make_banner() -> QLabel:
    b = QLabel()
    b.setObjectName("Banner")
    b.setWordWrap(True)
    b.hide()
    return b


def set_banner(banner: QLabel, kind: str, message: str, width: int = 0):
    """kind: 'error' or 'success'. Empty message hides the banner."""
    banner.setProperty("kind", kind)
    banner.setText(message)
    if message:
        w = width or (banner.parentWidget().width() - 56 if banner.parentWidget() else 600)
        banner.setFixedHeight(banner.heightForWidth(max(w, 300)))
    banner.setVisible(bool(message))
    banner.style().unpolish(banner)
    banner.style().polish(banner)


def page_title(text: str) -> tuple:
    """Returns (layout, count_label) for a 'Title  123' header row."""
    row = QHBoxLayout()
    row.setSpacing(12)
    title = QLabel(text)
    title.setObjectName("PageTitle")
    count = QLabel("")
    count.setObjectName("Count")
    row.addWidget(title, 0, Qt.AlignmentFlag.AlignBaseline)
    row.addWidget(count, 0, Qt.AlignmentFlag.AlignBaseline)
    row.addStretch(1)
    return row, count


# ---------------------------------------------------------------- tables
class Column:
    def __init__(self, key, header, fmt=None, right=False, muted=False, color=None):
        self.key = key
        self.header = header
        self.fmt = fmt or (lambda v: "—" if v in (None, "") else str(v))
        self.right = right
        self.muted = muted
        self.color = color  # callable(value) -> colour string or None


class RecordTableModel(QAbstractTableModel):
    """Read-only table model driven by a list of Column specs."""

    def __init__(self, columns, parent=None):
        super().__init__(parent)
        self.columns = columns
        self._rows = []

    def set_rows(self, rows, extra_keys=()):
        keys = {c.key for c in self.columns} | set(extra_keys)
        self.beginResetModel()
        self._rows = [{k: get_value(r, k) for k in keys} for r in rows]
        self.endResetModel()

    def row_dict(self, row: int) -> dict:
        return self._rows[row]

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.columns)

    def _align(self, col):
        h = Qt.AlignmentFlag.AlignRight if col.right else Qt.AlignmentFlag.AlignLeft
        return int(h | Qt.AlignmentFlag.AlignVCenter)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation != Qt.Orientation.Horizontal:
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            return self.columns[section].header.upper()
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return self._align(self.columns[section])
        return None

    def flags(self, index):
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        col = self.columns[index.column()]
        value = self._rows[index.row()].get(col.key)
        if role == Qt.ItemDataRole.DisplayRole:
            return col.fmt(value)
        if role == SORT_ROLE:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
            return "" if value is None else str(value).lower()
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return self._align(col)
        if role == Qt.ItemDataRole.ForegroundRole:
            if col.color:
                c = col.color(value)
                if c:
                    return QColor(c)
            if col.muted:
                return QColor(theme.TEXT_MUTED)
        return None


class SearchProxy(QSortFilterProxyModel):
    """Free-text search over some keys plus exact-match filters on others."""

    def __init__(self, search_keys, parent=None):
        super().__init__(parent)
        self.search_keys = search_keys
        self.search = ""
        self.exact = {}  # key -> required value ("" or None = any)
        self.setSortRole(SORT_ROLE)

    def set_search(self, text: str):
        self.search = text.strip().lower()
        self.invalidateFilter()

    def set_exact(self, key, value):
        self.exact[key] = value
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row, source_parent):
        r = self.sourceModel().row_dict(source_row)
        for key, want in self.exact.items():
            if want and str(r.get(key)) != str(want):
                return False
        if self.search:
            hay = " ".join(str(r.get(k) or "") for k in self.search_keys).lower()
            return all(part in hay for part in self.search.split())
        return True


def make_table(proxy) -> QTableView:
    t = QTableView()
    t.setModel(proxy)
    t.setSortingEnabled(True)
    t.setAlternatingRowColors(True)
    t.setShowGrid(False)
    t.setWordWrap(False)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.setStyleSheet("QTableView { outline: 0; }")
    t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(44)
    hh = t.horizontalHeader()
    hh.setHighlightSections(False)
    hh.setSortIndicatorShown(True)
    hh.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    hh.setStretchLastSection(True)
    hh.setMinimumSectionSize(90)
    return t


class TableOrEmpty(QStackedWidget):
    """Shows the table, or a centred message when there is nothing to show."""

    def __init__(self, table: QTableView, parent=None):
        super().__init__(parent)
        self.table = table
        self.empty = QLabel("")
        self.empty.setObjectName("Empty")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        self.empty.setStyleSheet(
            f"background: {theme.SURFACE}; border: 1px solid {theme.LINE}; border-radius: 8px;")
        self.addWidget(table)
        self.addWidget(self.empty)

    def update_state(self, shown: int, total: int, none_msg: str, filtered_msg: str):
        if total == 0:
            self.empty.setText(none_msg)
            self.setCurrentWidget(self.empty)
        elif shown == 0:
            self.empty.setText(filtered_msg)
            self.setCurrentWidget(self.empty)
        else:
            self.setCurrentWidget(self.table)
