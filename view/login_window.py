"""LoginWindow — View layer (Team B).

MVC contract
------------
The view never reads or writes data. It only:
  * emits signals when the user asks for something, and
  * exposes small methods the controller calls to show the result.

Signals (connect these in the LoginController):
    login_requested(username: str, password: str)
    register_requested(data: dict)
        data keys: name, surname, city, email, phone, password, confirm_password

Methods the controller can call:
    show_login_error(message)                 -> red banner on the Sign-in form
    show_register_error(message)              -> red banner on the Register form
    show_field_error(field, message)          -> highlight one field (see FIELDS)
    show_register_success(message, username)  -> switch to Sign-in, prefill username
    set_busy(True/False)                      -> disable forms while the controller works
    clear_errors() / reset()
    show_mode("login" | "register")
"""
from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

from . import theme

CITIES = ["London", "Manchester", "Birmingham", "Leeds", "Glasgow", "Bristol", "Liverpool"]
ROLES = ["Admin", "City Director", "Manager", "Customer"]


# --------------------------------------------------------------------------
# Left panel: brand cover (ledger-book look). Pure decoration + brand, painted by hand.
# --------------------------------------------------------------------------
class BrandCover(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(360)
        self.setMaximumWidth(420)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(theme.INK))

        # ruled ledger lines
        rule = QColor(255, 255, 255, 14)
        p.setPen(QPen(rule, 1))
        y = 36
        while y < h:
            p.drawLine(0, y, w, y)
            y += 32
        # brass margin rule (double line, like a ledger book)
        brass = QColor(theme.BRASS)
        brass.setAlpha(150)
        p.setPen(QPen(brass, 1))
        p.drawLine(44, 0, 44, h)
        p.drawLine(48, 0, 48, h)

        left = 76
        # brand mark
        p.setPen(QColor(theme.PAPER))
        p.setFont(QFont(theme.display_family(), 54))
        p.drawText(QRectF(left, 64, w - left - 24, 80),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "Company")
        p.setFont(theme.ui_font(10, QFont.Weight.DemiBold))
        p.setPen(QColor(theme.BRASS))
        p.drawText(QRectF(left + 2, 140, 300, 20), Qt.AlignmentFlag.AlignLeft, "BANKING CRM")

        # tagline
        p.setPen(QColor(236, 232, 222, 215))
        p.setFont(theme.ui_font(11))
        p.drawText(QRectF(left, 186, w - left - 32, 80),
                   Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap,
                   "Customers, cards and transactions\nfor every branch, in one place.")

        # who signs in here
        base = h - 64 - 28 * len(ROLES)
        p.setFont(theme.ui_font(9, QFont.Weight.DemiBold))
        p.setPen(QColor(236, 232, 222, 120))
        p.drawText(QRectF(left, base - 30, 260, 20), Qt.AlignmentFlag.AlignLeft, "ONE SIGN-IN FOR")
        p.setFont(theme.ui_font(11))
        for i, role in enumerate(ROLES):
            ry = base + i * 28
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(theme.BRASS))
            p.drawEllipse(QRectF(left, ry + 7, 6, 6))
            p.setPen(QColor(236, 232, 222, 215))
            p.drawText(QRectF(left + 18, ry, 260, 22),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, role)
        p.end()


# --------------------------------------------------------------------------
# Small building block: label + input + inline error
# --------------------------------------------------------------------------
class Field(QWidget):
    def __init__(self, label: str, editor: QWidget, hint: str = "", parent=None):
        super().__init__(parent)
        self.editor = editor
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        title = QLabel(label)
        title.setObjectName("FieldLabel")
        title.setBuddy(editor)
        lay.addWidget(title)
        editor.setFixedHeight(42)
        lay.addWidget(editor)
        self.error = QLabel()
        self.error.setObjectName("FieldError")
        self.error.setWordWrap(True)
        self.error.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.error.hide()
        lay.addWidget(self.error)
        self.hint = None
        if hint:
            self.hint = QLabel(hint)
            self.hint.setObjectName("Hint")
            self.hint.setWordWrap(True)
            lay.addWidget(self.hint)
        if isinstance(editor, QLineEdit):
            editor.textEdited.connect(lambda _: self.set_error(""))
        elif isinstance(editor, QComboBox):
            editor.currentTextChanged.connect(lambda _: self.set_error(""))

    def set_error(self, message: str):
        self.error.setText(message)
        if message:  # wrapped labels don't report height reliably inside scroll/stack layouts
            width = max(self.width(), 180)
            self.error.setFixedHeight(self.error.heightForWidth(width))
        self.error.setVisible(bool(message))
        if self.hint is not None:
            self.hint.setVisible(not message)
        self.editor.setProperty("invalid", bool(message))
        self.editor.style().unpolish(self.editor)
        self.editor.style().polish(self.editor)


def _line_edit(placeholder="", password=False) -> QLineEdit:
    e = QLineEdit()
    e.setPlaceholderText(placeholder)
    if password:
        e.setEchoMode(QLineEdit.EchoMode.Password)
    return e


def _banner() -> QLabel:
    b = QLabel()
    b.setObjectName("Banner")
    b.setWordWrap(True)
    b.hide()
    return b


def _set_banner(banner: QLabel, kind: str, message: str):
    banner.setProperty("kind", kind)
    banner.setText(message)
    if message:
        banner.setFixedHeight(banner.heightForWidth(400))
    banner.setVisible(bool(message))
    banner.style().unpolish(banner)
    banner.style().polish(banner)


# --------------------------------------------------------------------------
# The window
# --------------------------------------------------------------------------
class LoginWindow(QWidget):
    login_requested = pyqtSignal(str, str)
    register_requested = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Company CRM — Sign in")
        self.resize(1000, 680)
        self.setMinimumSize(860, 600)
        self.setStyleSheet(theme.STYLESHEET)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(BrandCover())

        side = QWidget()
        side.setObjectName("FormSide")
        side_lay = QVBoxLayout(side)
        side_lay.setContentsMargins(0, 0, 0, 0)
        root.addWidget(side, 1)

        # centred column, fixed comfortable width
        column = QWidget()
        column.setFixedWidth(400)
        col = QVBoxLayout(column)
        col.setContentsMargins(0, 48, 0, 40)
        col.setSpacing(0)

        # tabs
        tabs = QHBoxLayout()
        tabs.setSpacing(0)
        self.tab_login = QPushButton("Sign in")
        self.tab_register = QPushButton("Register")
        self._tab_group = QButtonGroup(self)
        for b in (self.tab_login, self.tab_register):
            b.setObjectName("Tab")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            self._tab_group.addButton(b)
            tabs.addWidget(b)
        tabs.addStretch(1)
        col.addLayout(tabs)
        col.addSpacing(28)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_login())
        self.stack.addWidget(self._build_register())
        col.addWidget(self.stack)
        col.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QWidget()
        holder.setObjectName("FormSide")
        h = QHBoxLayout(holder)
        h.setContentsMargins(32, 0, 32, 0)
        h.addStretch(1)
        h.addWidget(column)
        h.addStretch(1)
        scroll.setWidget(holder)
        side_lay.addWidget(scroll)

        self.tab_login.clicked.connect(lambda: self.show_mode("login"))
        self.tab_register.clicked.connect(lambda: self.show_mode("register"))
        QShortcut(QKeySequence("Ctrl+1"), self, activated=lambda: self.show_mode("login"))
        QShortcut(QKeySequence("Ctrl+2"), self, activated=lambda: self.show_mode("register"))
        self.show_mode("login")

    # ---------------------------------------------------------------- forms
    def _build_login(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        heading = QLabel("Welcome back")
        heading.setObjectName("Heading")
        sub = QLabel("Sign in with the username your branch gave you,\nor the email on your customer account.")
        sub.setObjectName("Subheading")
        lay.addWidget(heading)
        lay.addSpacing(6)
        lay.addWidget(sub)
        lay.addSpacing(24)

        self.login_banner = _banner()
        lay.addWidget(self.login_banner)

        self.login_username = _line_edit("e.g. m.patel or name@example.com")
        self.login_password = _line_edit("Your password", password=True)
        self.f_login_username = Field("Username or email", self.login_username)
        self.f_login_password = Field("Password", self.login_password)
        lay.addWidget(self.f_login_username)
        lay.addSpacing(16)
        lay.addWidget(self.f_login_password)
        lay.addSpacing(10)

        self.login_show_pw = QCheckBox("Show password")
        self.login_show_pw.toggled.connect(
            lambda on: self.login_password.setEchoMode(
                QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        lay.addWidget(self.login_show_pw)
        lay.addSpacing(24)

        self.btn_login = QPushButton("Sign in")
        self.btn_login.setObjectName("Primary")
        self.btn_login.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_login.setDefault(True)
        self.btn_login.clicked.connect(self._emit_login)
        lay.addWidget(self.btn_login)
        lay.addSpacing(20)

        lay.addLayout(self._switch_row("New customer?", "Open an account", "register"))
        lay.addStretch(1)

        self.login_username.returnPressed.connect(self.login_password.setFocus)
        self.login_password.returnPressed.connect(self._emit_login)
        return page

    def _build_register(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        heading = QLabel("Open a customer account")
        heading.setObjectName("Heading")
        sub = QLabel("Staff accounts are issued by an administrator.")
        sub.setObjectName("Subheading")
        lay.addWidget(heading)
        lay.addSpacing(6)
        lay.addWidget(sub)
        lay.addSpacing(24)

        self.register_banner = _banner()
        lay.addWidget(self.register_banner)

        self.reg_name = _line_edit("Amelia")
        self.reg_surname = _line_edit("Okafor")
        self.reg_city = QComboBox()
        self.reg_city.addItems(CITIES)
        self.reg_city.setEditable(True)
        self.reg_city.setCurrentIndex(-1)
        self.reg_city.lineEdit().setPlaceholderText("Choose your branch city")
        self.reg_email = _line_edit("name@example.com")
        self.reg_phone = _line_edit("07700 900123")
        self.reg_password = _line_edit("At least 8 characters", password=True)
        self.reg_confirm = _line_edit("Type it again", password=True)

        self.reg_fields = {
            "name": Field("First name", self.reg_name),
            "surname": Field("Surname", self.reg_surname),
            "city": Field("City", self.reg_city, "Your account is handled by this region's branch."),
            "email": Field("Email", self.reg_email),
            "phone": Field("Phone", self.reg_phone),
            "password": Field("Password", self.reg_password),
            "confirm_password": Field("Confirm password", self.reg_confirm),
        }
        f = self.reg_fields

        def row(a, b):
            r = QHBoxLayout()
            r.setSpacing(12)
            r.addWidget(a, 1, Qt.AlignmentFlag.AlignTop)
            r.addWidget(b, 1, Qt.AlignmentFlag.AlignTop)
            return r

        lay.addLayout(row(f["name"], f["surname"]))
        lay.addSpacing(14)
        lay.addWidget(f["city"])
        lay.addSpacing(14)
        lay.addLayout(row(f["email"], f["phone"]))
        lay.addSpacing(14)
        lay.addLayout(row(f["password"], f["confirm_password"]))
        lay.addSpacing(10)

        self.reg_show_pw = QCheckBox("Show passwords")
        self.reg_show_pw.toggled.connect(self._toggle_reg_pw)
        lay.addWidget(self.reg_show_pw)
        lay.addSpacing(24)

        self.btn_register = QPushButton("Create account")
        self.btn_register.setObjectName("Primary")
        self.btn_register.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_register.clicked.connect(self._emit_register)
        lay.addWidget(self.btn_register)
        lay.addSpacing(20)

        lay.addLayout(self._switch_row("Already registered?", "Sign in", "login"))
        lay.addStretch(1)

        order = [self.reg_name, self.reg_surname, self.reg_city.lineEdit(), self.reg_email,
                 self.reg_phone, self.reg_password]
        for cur, nxt in zip(order, order[1:] + [self.reg_confirm]):
            target = self.reg_city if nxt is self.reg_city.lineEdit() else nxt
            cur.returnPressed.connect(target.setFocus)
        self.reg_confirm.returnPressed.connect(self._emit_register)
        return page

    def _switch_row(self, text, link_text, mode):
        r = QHBoxLayout()
        r.setSpacing(6)
        lbl = QLabel(text)
        lbl.setObjectName("Hint")
        lbl.setStyleSheet("font-size: 13px;")
        link = QPushButton(link_text)
        link.setObjectName("Link")
        link.setCursor(Qt.CursorShape.PointingHandCursor)
        link.clicked.connect(lambda: self.show_mode(mode))
        r.addWidget(lbl)
        r.addWidget(link)
        r.addStretch(1)
        return r

    def _toggle_reg_pw(self, on):
        mode = QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password
        self.reg_password.setEchoMode(mode)
        self.reg_confirm.setEchoMode(mode)

    # ------------------------------------------------------------- emitting
    def _emit_login(self):
        if not self.btn_login.isEnabled():
            return
        self.clear_errors()
        self.login_requested.emit(self.login_username.text().strip(), self.login_password.text())

    def _emit_register(self):
        if not self.btn_register.isEnabled():
            return
        self.clear_errors()
        self.register_requested.emit({
            "name": self.reg_name.text().strip(),
            "surname": self.reg_surname.text().strip(),
            "city": self.reg_city.currentText().strip(),
            "email": self.reg_email.text().strip(),
            "phone": self.reg_phone.text().strip(),
            "password": self.reg_password.text(),
            "confirm_password": self.reg_confirm.text(),
        })

    # ---------------------------------------------------- controller-facing
    def show_mode(self, mode: str):
        is_login = mode == "login"
        self.stack.setCurrentIndex(0 if is_login else 1)
        for i in range(self.stack.count()):
            pol = QSizePolicy.Policy.Preferred if i == self.stack.currentIndex() else QSizePolicy.Policy.Ignored
            self.stack.widget(i).setSizePolicy(QSizePolicy.Policy.Preferred, pol)
        self.stack.adjustSize()
        self.tab_login.setChecked(is_login)
        self.tab_register.setChecked(not is_login)
        self.setWindowTitle("Company CRM — " + ("Sign in" if is_login else "Register"))
        (self.login_username if is_login else self.reg_name).setFocus()

    def show_login_error(self, message: str):
        _set_banner(self.login_banner, "error", message)
        self.login_password.clear()
        self.login_password.setFocus()

    def show_register_error(self, message: str):
        _set_banner(self.register_banner, "error", message)

    def show_field_error(self, field: str, message: str):
        """field: 'username' / 'login_password' on Sign in, or any key of the register dict."""
        if field == "username":
            self.f_login_username.set_error(message)
        elif field == "login_password":
            self.f_login_password.set_error(message)
        elif field in self.reg_fields:
            self.reg_fields[field].set_error(message)
            self.reg_fields[field].editor.setFocus()

    def show_register_success(self, message: str, username: str = ""):
        self._clear_register_inputs()
        self.show_mode("login")
        _set_banner(self.login_banner, "success", message)
        if username:
            self.login_username.setText(username)
            self.login_password.setFocus()

    def set_busy(self, busy: bool):
        for w in (self.stack, self.tab_login, self.tab_register):
            w.setEnabled(not busy)
        self.btn_login.setText("Signing in…" if busy else "Sign in")
        self.btn_register.setText("Creating account…" if busy else "Create account")

    def clear_errors(self):
        _set_banner(self.login_banner, "error", "")
        _set_banner(self.register_banner, "error", "")
        self.f_login_username.set_error("")
        self.f_login_password.set_error("")
        for fld in self.reg_fields.values():
            fld.set_error("")

    def _clear_register_inputs(self):
        for e in (self.reg_name, self.reg_surname, self.reg_email, self.reg_phone,
                  self.reg_password, self.reg_confirm):
            e.clear()
        self.reg_city.setCurrentIndex(-1)
        self.reg_show_pw.setChecked(False)

    def reset(self):
        self.clear_errors()
        self._clear_register_inputs()
        self.login_username.clear()
        self.login_password.clear()
        self.login_show_pw.setChecked(False)
        self.show_mode("login")
