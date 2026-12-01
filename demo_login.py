"""Run the LoginWindow on its own, wired to a throw-away stub controller.

    python demo_login.py

The stub only exists so Team B can click through the screen before Team C's
LoginController is ready. Replace DemoLoginController with the real one:
it just needs to connect to the two signals and call the view's methods.

Demo accounts: admin / admin123, director / city123, manager / manage123
"""
import re
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication, QMessageBox

from view import LoginWindow


class DemoLoginController:
    def __init__(self, view: LoginWindow):
        self.view = view
        self.users = {  # username -> (password, role)
            "admin": ("admin123", "Admin"),
            "director": ("city123", "CityDirector"),
            "manager": ("manage123", "Manager"),
        }
        view.login_requested.connect(self.login)
        view.register_requested.connect(self.register)

    def login(self, username, password):
        if not username:
            return self.view.show_field_error("username", "Enter your username or email.")
        if not password:
            return self.view.show_field_error("login_password", "Enter your password.")
        self.view.set_busy(True)

        def finish():
            self.view.set_busy(False)
            user = self.users.get(username)
            if not user or user[0] != password:
                self.view.show_login_error("That username and password don't match. Check both and try again.")
                return
            QMessageBox.information(self.view, "Signed in", f"Signed in as {username} ({user[1]}).")

        QTimer.singleShot(500, finish)  # pretend to wait for the model

    def register(self, d):
        checks = [
            ("name", not d["name"], "Enter your first name."),
            ("surname", not d["surname"], "Enter your surname."),
            ("city", not d["city"], "Choose a city."),
            ("email", not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", d["email"]), "Enter an email like name@example.com."),
            ("phone", len(re.sub(r"\D", "", d["phone"])) < 10, "Enter a phone number with at least 10 digits."),
            ("password", len(d["password"]) < 8, "Use at least 8 characters."),
            ("confirm_password", d["password"] != d["confirm_password"], "Passwords don't match."),
        ]
        bad = [c for c in checks if c[1]]
        for field, _, msg in reversed(bad):  # reversed so focus ends on the first bad field
            self.view.show_field_error(field, msg)
        if bad:
            return
        if d["email"] in self.users:
            return self.view.show_register_error("An account with this email already exists. Sign in instead.")
        self.users[d["email"]] = (d["password"], "Customer")
        self.view.show_register_success(
            f"Account created for {d['name']} {d['surname']}. Sign in with your email.", d["email"])


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = LoginWindow()
    controller = DemoLoginController(window)
    window.show()
    sys.exit(app.exec())
