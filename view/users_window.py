"""UsersWindow — View layer (Team B). Lists system users and their roles.

Controller -> View
    set_users(rows)   rows: dicts or User objects with username, role,
                      city (City Director), assigned_customers (Manager: list of IDs)
    show_error(msg)

View -> Controller (signals)
    refresh_requested()
"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from . import theme
from .widgets import (
    Column, RecordTableModel, SearchProxy, TableOrEmpty, TopBar, make_banner, make_table,
    page_title, set_banner,
)

ROLE_LABELS = {"Admin": "Admin", "CityDirector": "City Director",
               "Manager": "Manager", "Customer": "Customer"}


def _role(v):
    return ROLE_LABELS.get(str(v), str(v) if v else "—")


def _assigned(v):
    if not v:
        return "—"
    if isinstance(v, (list, tuple, set)):
        ids = [str(x) for x in v]
        return ", ".join(ids[:6]) + (f"  +{len(ids) - 6} more" if len(ids) > 6 else "")
    return str(v)


class UsersWindow(QWidget):
    refresh_requested = pyqtSignal()

    def __init__(self, parent=None, show_top_bar: bool = True):
        super().__init__(parent)
        self.setObjectName("Page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("Company CRM — Users")
        self.resize(1080, 680)
        self.setMinimumSize(820, 520)
        self.setStyleSheet(theme.APP_STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.top_bar = TopBar("Users") if show_top_bar else None
        if self.top_bar:
            root.addWidget(self.top_bar)

        body = QVBoxLayout()
        body.setContentsMargins(28, 24, 28, 20)
        body.setSpacing(0)
        root.addLayout(body, 1)

        head, self.count_label = page_title("Users")
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.setObjectName("Secondary")
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.refresh_requested.emit)
        head.addWidget(self.btn_refresh)
        body.addLayout(head)
        body.addSpacing(18)

        bar = QHBoxLayout()
        bar.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search username or city")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(42)
        self.role_filter = QComboBox()
        self.role_filter.setFixedHeight(42)
        self.role_filter.setMinimumWidth(180)
        self.role_filter.addItem("All roles", "")
        for key, label in ROLE_LABELS.items():
            self.role_filter.addItem(label, key)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.role_filter)
        body.addLayout(bar)
        body.addSpacing(12)
        self.banner = make_banner()
        body.addWidget(self.banner)

        self.model = RecordTableModel([
            Column("username", "Username"),
            Column("role", "Role", fmt=_role),
            Column("city", "Assigned city"),
            Column("assigned_customers", "Assigned customers", fmt=_assigned, muted=True),
        ], self)
        self.proxy = SearchProxy(["username", "city"], self)
        self.proxy.setSourceModel(self.model)
        self.table = make_table(self.proxy)
        self.table.sortByColumn(1, Qt.SortOrder.AscendingOrder)
        self.stack = TableOrEmpty(self.table)
        body.addWidget(self.stack, 1)

        self.search.textChanged.connect(lambda t: (self.proxy.set_search(t), self._update()))
        self.role_filter.currentIndexChanged.connect(
            lambda _: (self.proxy.set_exact("role", self.role_filter.currentData()), self._update()))
        self._update()

    def _update(self):
        total, shown = self.model.rowCount(), self.proxy.rowCount()
        filtered = bool(self.search.text() or self.role_filter.currentData())
        self.count_label.setText(f"{shown:,} of {total:,}" if filtered else f"{total:,}")
        self.stack.update_state(shown, total, "No users yet.", "No users match these filters.")

    # ------------------------------------------------- controller-facing
    def set_users(self, rows):
        self.model.set_rows(rows)
        set_banner(self.banner, "error", "")
        self._update()

    def show_error(self, msg: str):
        set_banner(self.banner, "error", msg)

    def set_user(self, name: str, role: str):
        if self.top_bar:
            self.top_bar.user.setText(f"{name}  ·  {role}")
