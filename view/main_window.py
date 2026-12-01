"""MainWindow — View layer (Team B). The window shown after sign-in.

Left sidebar with the menu for the signed-in role (Milestone 3), right side
shows one page at a time. The pages are the other windows, embedded:

    main.pages["customers"]     CustomerWindow
    main.pages["transactions"]  TransactionWindow
    main.pages["statistics"]    StatisticsWindow
    main.pages["users"]         UsersWindow
    main.pages["chatbot"]       ChatbotWindow

Controller -> View
    set_user(name, role)
    set_menu(allowed_pages)   any of the page keys above, plus "admin_tools"
                              to show Apply monthly interest / Generate fake data
    show_page(page_name)
    show_message(msg)         short confirmation at the top, hides after a few seconds

View -> Controller (signals)
    page_requested(page_name)       a menu item was clicked; the controller loads
                                    the data, then calls show_page(page_name)
    logout_requested()
    apply_interest_requested()      already confirmed by the user
    generate_data_requested(n_customers, n_transactions_per_customer)
"""
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup, QDialog, QFormLayout, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QSpinBox, QStackedWidget, QVBoxLayout, QWidget,
)

from . import theme
from .chatbot_window import ChatbotWindow
from .customer_window import CustomerWindow
from .statistics_window import StatisticsWindow
from .transaction_window import TransactionWindow
from .users_window import ROLE_LABELS, UsersWindow
from .widgets import make_banner, set_banner

PAGES = [
    ("customers", "Customers"),
    ("transactions", "Transactions"),
    ("statistics", "Statistics"),
    ("users", "Users"),
    ("chatbot", "Assistant"),
]


class GenerateDataDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Generate fake data")
        self.setStyleSheet(theme.APP_STYLESHEET)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(14)
        intro = QLabel("Adds random customers, each with one debit card\nand random transactions. Existing records are kept.")
        intro.setObjectName("Subheading")
        lay.addWidget(intro)
        form = QFormLayout()
        form.setSpacing(10)
        self.customers = QSpinBox()
        self.customers.setRange(1, 500)
        self.customers.setValue(15)
        self.transactions = QSpinBox()
        self.transactions.setRange(1, 100)
        self.transactions.setValue(10)
        form.addRow("Customers", self.customers)
        form.addRow("Transactions per customer", self.transactions)
        lay.addLayout(form)
        btns = QHBoxLayout()
        btns.addStretch(1)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("Secondary")
        ok = QPushButton("Generate")
        ok.setObjectName("Primary")
        ok.setFixedWidth(130)
        ok.setDefault(True)
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self.accept)
        btns.addWidget(cancel)
        btns.addWidget(ok)
        lay.addLayout(btns)


class MainWindow(QWidget):
    page_requested = pyqtSignal(str)
    logout_requested = pyqtSignal()
    apply_interest_requested = pyqtSignal()
    generate_data_requested = pyqtSignal(int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setWindowTitle("Company CRM")
        self.resize(1320, 800)
        self.setMinimumSize(1080, 620)
        self.setStyleSheet(theme.APP_STYLESHEET)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- sidebar
        side = QWidget()
        side.setObjectName("Sidebar")
        side.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        side.setFixedWidth(232)
        s = QVBoxLayout(side)
        s.setContentsMargins(0, 26, 0, 22)
        s.setSpacing(0)

        brand = QLabel("Company")
        brand.setStyleSheet(f"font-family: '{theme.display_family()}'; font-size: 34px; padding-left: 22px;")
        tag = QLabel("BANKING CRM")
        tag.setStyleSheet(f"color: {theme.BRASS}; font-size: 11px; font-weight: 600; padding-left: 24px;")
        s.addWidget(brand)
        s.addWidget(tag)
        s.addSpacing(30)

        self.nav = {}
        self._nav_group = QButtonGroup(self)
        for key, label in PAGES:
            b = QPushButton(label)
            b.setObjectName("Nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.page_requested.emit(k))
            self._nav_group.addButton(b)
            self.nav[key] = b
            s.addWidget(b)
        s.addSpacing(26)

        self.admin_box = QWidget()
        a = QVBoxLayout(self.admin_box)
        a.setContentsMargins(20, 0, 20, 0)
        a.setSpacing(8)
        sec = QLabel("ADMIN TOOLS")
        sec.setObjectName("SideSection")
        a.addWidget(sec)
        self.btn_interest = QPushButton("Apply monthly interest")
        self.btn_generate = QPushButton("Generate fake data")
        for b in (self.btn_interest, self.btn_generate):
            b.setObjectName("SideAction")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            a.addWidget(b)
        s.addWidget(self.admin_box)
        s.addStretch(1)

        who = QVBoxLayout()
        who.setContentsMargins(22, 0, 22, 0)
        who.setSpacing(2)
        self.user_label = QLabel("")
        self.user_label.setObjectName("SideUser")
        self.role_label = QLabel("")
        self.role_label.setObjectName("SideRole")
        self.btn_logout = QPushButton("Sign out")
        self.btn_logout.setObjectName("SideLink")
        self.btn_logout.setCursor(Qt.CursorShape.PointingHandCursor)
        who.addWidget(self.user_label)
        who.addWidget(self.role_label)
        who.addSpacing(10)
        who.addWidget(self.btn_logout, 0, Qt.AlignmentFlag.AlignLeft)
        s.addLayout(who)
        root.addWidget(side)

        # ---- content
        content = QVBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)
        self.message = make_banner()
        self.message.setContentsMargins(0, 0, 0, 0)
        msg_wrap = QHBoxLayout()
        msg_wrap.setContentsMargins(28, 18, 28, 0)
        msg_wrap.addWidget(self.message)
        content.addLayout(msg_wrap)
        self._msg_timer = QTimer(self, singleShot=True, interval=6000)
        self._msg_timer.timeout.connect(lambda: set_banner(self.message, "success", ""))

        self.pages = {
            "customers": CustomerWindow(show_top_bar=False),
            "transactions": TransactionWindow(show_top_bar=False),
            "statistics": StatisticsWindow(show_top_bar=False),
            "users": UsersWindow(show_top_bar=False),
            "chatbot": ChatbotWindow(show_top_bar=False),
        }
        self.stack = QStackedWidget()
        for key, _ in PAGES:
            self.stack.addWidget(self.pages[key])
        content.addWidget(self.stack, 1)
        root.addLayout(content, 1)

        self.btn_interest.clicked.connect(self._confirm_interest)
        self.btn_generate.clicked.connect(self._ask_generate)
        self.btn_logout.clicked.connect(self.logout_requested.emit)

    # ------------------------------------------------------- internal
    def hideEvent(self, event):
        set_banner(self.message, "success", "")  # don't carry messages into the next session
        super().hideEvent(event)

    def _confirm_interest(self):
        answer = QMessageBox.question(
            self, "Apply monthly interest",
            "Apply this month's interest to every customer with a negative balance?\n\n"
            "Their balances will change. Customers at zero or above are not affected.",
            QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Yes,
            QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Yes:
            self.apply_interest_requested.emit()

    def _ask_generate(self):
        dlg = GenerateDataDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.generate_data_requested.emit(dlg.customers.value(), dlg.transactions.value())

    # ------------------------------------------------- controller-facing
    def set_user(self, name: str, role: str):
        self.user_label.setText(name)
        self.role_label.setText(ROLE_LABELS.get(role, role))

    def set_menu(self, allowed_pages):
        allowed = set(allowed_pages)
        for key, btn in self.nav.items():
            btn.setVisible(key in allowed)
        self.admin_box.setVisible("admin_tools" in allowed)

    def show_page(self, page_name: str):
        if page_name not in self.pages:
            return
        self.stack.setCurrentWidget(self.pages[page_name])
        self.nav[page_name].setChecked(True)
        self.setWindowTitle("Company CRM — " + dict(PAGES)[page_name])

    def show_message(self, msg: str):
        set_banner(self.message, "success", msg, width=self.stack.width() - 56)
        self._msg_timer.start()
