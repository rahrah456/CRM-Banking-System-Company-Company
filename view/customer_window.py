"""CustomerWindow — View layer (Team B). PDF Part 4: view and edit customers.

Controller -> View
    set_customers(rows)          rows: dicts or Customer objects with
                                 customer_id, name, surname, city, email, phone, balance
    show_customer(customer)      fill the detail panel for one customer
    set_editable_fields(fields)  which of name/surname/city/email/phone/password
                                 this user may edit (controller decides by role)
    show_save_success(msg) / show_field_error(field, msg) / show_error(msg)

View -> Controller (signals)
    customer_selected(customer_id)
    save_requested(customer_id, data)   data holds only the editable fields;
                                        "password" is included only if typed
"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from . import theme
from .login_window import CITIES, Field
from .widgets import (
    Column, RecordTableModel, SearchProxy, TableOrEmpty, TopBar, format_money,
    get_value, make_banner, make_table, page_title, set_banner,
)

EDITABLE = ["name", "surname", "city", "email", "phone", "password"]


def _balance_colour(v):
    try:
        return theme.ERROR if float(v) < 0 else None
    except (TypeError, ValueError):
        return None


class CustomerWindow(QWidget):
    customer_selected = pyqtSignal(object)
    save_requested = pyqtSignal(object, dict)

    def __init__(self, parent=None, show_top_bar: bool = True):
        super().__init__(parent)
        self.setObjectName("Page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("Company CRM — Customers")
        self.resize(1240, 760)
        self.setMinimumSize(980, 600)
        self.setStyleSheet(theme.APP_STYLESHEET)
        self._current_id = None
        self._original = {}
        self._editable = list(EDITABLE)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.top_bar = TopBar("Customers") if show_top_bar else None
        if self.top_bar:
            root.addWidget(self.top_bar)

        body = QVBoxLayout()
        body.setContentsMargins(28, 24, 28, 20)
        body.setSpacing(0)
        root.addLayout(body, 1)

        head, self.count_label = page_title("Customers")
        body.addLayout(head)
        body.addSpacing(18)
        self.banner = make_banner()
        body.addWidget(self.banner)

        content = QHBoxLayout()
        content.setSpacing(20)
        body.addLayout(content, 1)

        # ---- list
        left = QVBoxLayout()
        left.setSpacing(12)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search by name, ID, city or email")
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(42)
        left.addWidget(self.search)
        self.model = RecordTableModel([
            Column("customer_id", "ID", muted=True),
            Column("name", "Name"),
            Column("surname", "Surname"),
            Column("city", "City"),
            Column("balance", "Balance", fmt=format_money, right=True, color=_balance_colour),
        ], self)
        self.proxy = SearchProxy(["customer_id", "name", "surname", "city", "email"], self)
        self.proxy.setSourceModel(self.model)
        self.table = make_table(self.proxy)
        self.table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.list_stack = TableOrEmpty(self.table)
        left.addWidget(self.list_stack, 1)
        content.addLayout(left, 1)

        # ---- detail card
        self.card = QFrame()
        self.card.setObjectName("Card")
        self.card.setFixedWidth(400)
        card_lay = QVBoxLayout(self.card)
        card_lay.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        card_lay.addWidget(scroll)
        inner = QWidget()
        scroll.setWidget(inner)
        d = QVBoxLayout(inner)
        d.setContentsMargins(24, 22, 24, 22)
        d.setSpacing(0)

        self.detail_empty = QLabel("Select a customer to see their details.")
        self.detail_empty.setObjectName("Empty")
        self.detail_empty.setWordWrap(True)
        self.detail_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        d.addWidget(self.detail_empty, 1)

        self.detail = QWidget()
        dl = QVBoxLayout(self.detail)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(0)

        top = QHBoxLayout()
        id_box = QVBoxLayout()
        id_box.setSpacing(2)
        cap = QLabel("Customer ID")
        cap.setObjectName("CardMeta")
        self.id_value = QLabel("")
        self.id_value.setObjectName("ReadOnlyValue")
        id_box.addWidget(cap)
        id_box.addWidget(self.id_value)
        bal_box = QVBoxLayout()
        bal_box.setSpacing(2)
        cap2 = QLabel("Balance")
        cap2.setObjectName("CardMeta")
        cap2.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.balance_value = QLabel("")
        self.balance_value.setObjectName("BigValue")
        self.balance_value.setAlignment(Qt.AlignmentFlag.AlignRight)
        bal_box.addWidget(cap2)
        bal_box.addWidget(self.balance_value)
        top.addLayout(id_box)
        top.addStretch(1)
        top.addLayout(bal_box)
        dl.addLayout(top)
        dl.addSpacing(20)

        self.inputs = {
            "name": QLineEdit(), "surname": QLineEdit(), "city": QComboBox(),
            "email": QLineEdit(), "phone": QLineEdit(), "password": QLineEdit(),
        }
        self.inputs["city"].setEditable(True)
        self.inputs["city"].addItems(CITIES)
        self.inputs["password"].setEchoMode(QLineEdit.EchoMode.Password)
        self.inputs["password"].setPlaceholderText("Leave blank to keep current")
        labels = {"name": "First name", "surname": "Surname", "city": "City",
                  "email": "Email", "phone": "Phone", "password": "New password"}
        self.fields = {k: Field(labels[k], self.inputs[k]) for k in EDITABLE}

        def pair(a, b):
            r = QHBoxLayout()
            r.setSpacing(12)
            r.addWidget(self.fields[a], 1, Qt.AlignmentFlag.AlignTop)
            r.addWidget(self.fields[b], 1, Qt.AlignmentFlag.AlignTop)
            return r

        dl.addLayout(pair("name", "surname"))
        for key in ("city", "email", "phone", "password"):
            dl.addSpacing(14)
            dl.addWidget(self.fields[key])
        dl.addSpacing(18)

        self.readonly_note = QLabel("View only. Your role can't edit this customer.")
        self.readonly_note.setObjectName("Hint")
        self.readonly_note.setWordWrap(True)
        dl.addWidget(self.readonly_note)

        btns = QHBoxLayout()
        btns.setSpacing(10)
        self.btn_save = QPushButton("Save changes")
        self.btn_save.setObjectName("Primary")
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_discard = QPushButton("Discard")
        self.btn_discard.setObjectName("Secondary")
        self.btn_discard.setCursor(Qt.CursorShape.PointingHandCursor)
        btns.addWidget(self.btn_save, 1)
        btns.addWidget(self.btn_discard)
        dl.addLayout(btns)
        dl.addStretch(1)
        d.addWidget(self.detail)
        self.detail.hide()
        content.addWidget(self.card)

        # ---- wiring
        self.search.textChanged.connect(self._on_search)
        self.table.selectionModel().currentRowChanged.connect(self._on_row)
        self.btn_save.clicked.connect(self._emit_save)
        self.btn_discard.clicked.connect(self._discard)
        for key, w in self.inputs.items():
            sig = w.currentTextChanged if isinstance(w, QComboBox) else w.textChanged
            sig.connect(self._update_dirty)
        self._update_counts()

    # ------------------------------------------------------- internal
    def _on_search(self, text):
        self.proxy.set_search(text)
        self._update_counts()

    def _update_counts(self):
        total, shown = self.model.rowCount(), self.proxy.rowCount()
        self.count_label.setText(f"{shown:,} of {total:,}" if self.search.text() else f"{total:,}")
        self.list_stack.update_state(
            shown, total, "No customers to show.",
            "No customers match this search.\nTry part of a name or the customer ID.")

    def _on_row(self, current, _previous):
        if not current.isValid():
            return
        row = self.model.row_dict(self.proxy.mapToSource(current).row())
        if row["customer_id"] != self._current_id:
            self.customer_selected.emit(row["customer_id"])

    def _values(self) -> dict:
        out = {}
        for k, w in self.inputs.items():
            out[k] = (w.currentText() if isinstance(w, QComboBox) else w.text()).strip()
        return out

    def _update_dirty(self, *_):
        if self._current_id is None:
            return
        vals = self._values()
        dirty = any(vals[k] != self._original.get(k, "") for k in self._editable if k != "password")
        dirty = dirty or ("password" in self._editable and bool(vals["password"]))
        self.btn_save.setEnabled(dirty)
        self.btn_discard.setEnabled(dirty)

    def _emit_save(self):
        if self._current_id is None:
            return
        self.clear_errors()
        vals = self._values()
        data = {k: vals[k] for k in self._editable if k != "password"}
        if "password" in self._editable and vals["password"]:
            data["password"] = self.inputs["password"].text()
        self.save_requested.emit(self._current_id, data)

    def _discard(self):
        self.clear_errors()
        self._fill(self._original)

    def _fill(self, values: dict):
        for k, w in self.inputs.items():
            v = "" if k == "password" else str(values.get(k) or "")
            w.blockSignals(True)
            if isinstance(w, QComboBox):
                w.setCurrentText(v)
            else:
                w.setText(v)
            w.blockSignals(False)
        self._update_dirty()

    # ------------------------------------------------- controller-facing
    def set_customers(self, rows):
        keep = self._current_id
        self.model.set_rows(rows, extra_keys=("email",))
        self._update_counts()
        if keep is not None:
            for i in range(self.proxy.rowCount()):
                src = self.proxy.mapToSource(self.proxy.index(i, 0)).row()
                if self.model.row_dict(src)["customer_id"] == keep:
                    self.table.selectionModel().blockSignals(True)
                    self.table.selectRow(i)
                    self.table.selectionModel().blockSignals(False)
                    break

    def show_customer(self, customer):
        self.clear_errors()
        self._current_id = get_value(customer, "customer_id")
        self._original = {k: str(get_value(customer, k) or "") for k in EDITABLE if k != "password"}
        self.id_value.setText(str(self._current_id))
        bal = get_value(customer, "balance")
        self.balance_value.setText(format_money(bal))
        neg = bal is not None and float(bal) < 0
        self.balance_value.setStyleSheet(f"color: {theme.ERROR if neg else theme.TEXT};")
        self._fill(self._original)
        self.detail_empty.hide()
        self.detail.show()

    def set_editable_fields(self, fields):
        self._editable = [f for f in EDITABLE if f in fields]
        for k, w in self.inputs.items():
            w.setEnabled(k in self._editable)
        can_edit = bool(self._editable)
        self.fields["password"].setVisible("password" in self._editable)
        self.readonly_note.setVisible(not can_edit)
        self.btn_save.setVisible(can_edit)
        self.btn_discard.setVisible(can_edit)
        self._update_dirty()

    def show_save_success(self, msg: str):
        set_banner(self.banner, "success", msg)
        self._original.update({k: v for k, v in self._values().items() if k != "password"})
        self.inputs["password"].clear()
        self._update_dirty()

    def show_field_error(self, field: str, msg: str):
        if field in self.fields:
            self.fields[field].set_error(msg)
            self.inputs[field].setFocus()

    def show_error(self, msg: str):
        set_banner(self.banner, "error", msg)

    def clear_errors(self):
        set_banner(self.banner, "error", "")
        for f in self.fields.values():
            f.set_error("")

    def set_user(self, name: str, role: str):
        if self.top_bar:
            self.top_bar.user.setText(f"{name}  ·  {role}")
