"""Click through the whole View layer: sign in -> main window -> every page.

    python demo_app.py

Everything below the imports is a STAND-IN for Team A (DemoBank = model) and
Team C (DemoController = controllers), only so the screens can be tried
before the real code exists. The view package does not depend on this file.

Demo accounts
    admin    / admin123    Admin          (everything + admin tools)
    director / city123     City Director  (London only)
    manager  / manage123   Manager        (sees all, edits customers 1-5)
    any customer's email / password123    Customer (own record only)
"""
import random
import re
import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from view import LoginWindow, MainWindow

FIRST = ["Amelia", "Oliver", "Priya", "Jack", "Sofia", "Mohammed", "Grace", "Leo", "Hannah",
         "Kwame", "Isla", "Tomasz", "Chloe", "Arjun", "Freya", "Daniel", "Mei", "Ruth"]
LAST = ["Okafor", "Smith", "Patel", "Nowak", "Evans", "Khan", "Murphy", "Hughes", "Chen",
        "Walker", "Ahmed", "Taylor", "O'Brien", "Fernandes-Clarke", "Li", "Wright"]
CITIES = ["London", "Manchester", "Birmingham", "Leeds", "Glasgow", "Bristol", "Liverpool"]
TYPES = ["Shopping", "Transfer", "Withdrawal", "Deposit"]
INTEREST = 0.36  # PDF example: -100 at 36% -> -136


class DemoBank:
    """Stand-in for Team A's model layer."""

    def __init__(self, seed=11):
        self.rng = random.Random(seed)
        self.customers, self.cards, self.invoices = {}, {}, []
        self.adjust = {}  # customer_id -> interest added
        self.next_tx = 100231
        self.users = {
            "admin": {"username": "admin", "password": "admin123", "role": "Admin"},
            "director": {"username": "director", "password": "city123", "role": "CityDirector", "city": "London"},
            "manager": {"username": "manager", "password": "manage123", "role": "Manager",
                        "assigned_customers": [1, 2, 3, 4, 5]},
            "director2": {"username": "director.north", "password": "x", "role": "CityDirector", "city": "Manchester"},
            "manager2": {"username": "manager.ops", "password": "x", "role": "Manager",
                         "assigned_customers": [6, 7, 8]},
        }
        self.generate(15, 10)

    def add_customer(self, name, surname, city, email, phone, password):
        cid = max(self.customers, default=0) + 1
        self.customers[cid] = dict(customer_id=cid, name=name, surname=surname, city=city,
                                   email=email, phone=phone, password=password)
        card = "4" + "".join(str(self.rng.randint(0, 9)) for _ in range(15))
        self.cards[card] = dict(card_id=card, customer_id=cid, card_type="Debit")
        return cid, card

    def generate(self, n_customers, n_tx):
        for _ in range(n_customers):
            first, last = self.rng.choice(FIRST), self.rng.choice(LAST)
            email = f"{first}.{last}{self.rng.randint(1, 99)}@example.com".lower().replace("'", "")
            phone = f"07{self.rng.randint(100, 999)} {self.rng.randint(100000, 999999)}"
            _, card = self.add_customer(first, last, self.rng.choice(CITIES), email, phone, "password123")
            for _ in range(n_tx):
                t = self.rng.choices(TYPES, weights=[5, 2, 2, 2])[0]
                amount = round(self.rng.uniform(4, 240 if t == "Shopping" else 900), 2)
                paid = amount if self.rng.random() < 0.55 else round(amount * self.rng.uniform(0, 0.9), 2)
                self.invoices.append(dict(card_id=card, transaction_id=f"TX-{self.next_tx}", amount=amount,
                                          amount_paid=paid, transaction_type=t,
                                          fraud_flag=self.rng.random() < 0.06))
                self.next_tx += self.rng.randint(1, 7)

    def customer_of_card(self, card_id):
        return self.cards[card_id]["customer_id"]

    def balance(self, cid):
        inv = [i for i in self.invoices if self.customer_of_card(i["card_id"]) == cid]
        # demo rule only (Team A decides the real one): deposits add money, everything else
        # is owed until paid
        total = sum(i["amount"] if i["transaction_type"] == "Deposit" else i["amount_paid"] - i["amount"]
                    for i in inv)
        return round(total - self.adjust.get(cid, 0), 2)

    def customer_row(self, cid):
        return dict(self.customers[cid], balance=self.balance(cid))

    def apply_interest(self):
        hit = 0
        for cid in self.customers:
            b = self.balance(cid)
            if b < 0:
                self.adjust[cid] = self.adjust.get(cid, 0) + round(-b * INTEREST, 2)
                hit += 1
        return hit


class DemoController:
    """Stand-in for Team C's controllers."""

    def __init__(self):
        self.bank = DemoBank()
        self.user = None
        self.login = LoginWindow()
        self.main = MainWindow()
        p = self.main.pages

        self.login.login_requested.connect(self.on_login)
        self.login.register_requested.connect(self.on_register)
        self.main.page_requested.connect(self.open_page)
        self.main.logout_requested.connect(self.on_logout)
        self.main.apply_interest_requested.connect(self.on_interest)
        self.main.generate_data_requested.connect(self.on_generate)
        p["customers"].customer_selected.connect(self.on_customer_selected)
        p["customers"].save_requested.connect(self.on_save_customer)
        p["transactions"].refresh_requested.connect(lambda: self.open_page("transactions"))
        p["statistics"].refresh_requested.connect(lambda: self.open_page("statistics"))
        p["users"].refresh_requested.connect(lambda: self.open_page("users"))
        p["chatbot"].message_sent.connect(self.on_chat)
        self.login.show()

    # ---------------------------------------------------------- login
    def on_login(self, username, password):
        if not username:
            return self.login.show_field_error("username", "Enter your username or email.")
        if not password:
            return self.login.show_field_error("login_password", "Enter your password.")
        user = self.bank.users.get(username)
        if user and user["password"] == password:
            self.user = user
        else:
            c = next((c for c in self.bank.customers.values() if c["email"] == username.lower()), None)
            if not c or c["password"] != password:
                return self.login.show_login_error("That username and password don't match. Check both and try again.")
            self.user = {"username": f"{c['name']} {c['surname']}", "role": "Customer", "customer_id": c["customer_id"]}
        self.start_session()

    def on_register(self, d):
        checks = [
            ("name", not d["name"], "Enter your first name."),
            ("surname", not d["surname"], "Enter your surname."),
            ("city", not d["city"], "Choose a city."),
            ("email", not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", d["email"]), "Enter an email like name@example.com."),
            ("phone", len(re.sub(r"\D", "", d["phone"])) < 10, "Use at least 10 digits."),
            ("password", len(d["password"]) < 8, "Use at least 8 characters."),
            ("confirm_password", d["password"] != d["confirm_password"], "Passwords don't match."),
        ]
        bad = [c for c in checks if c[1]]
        for field, _, msg in reversed(bad):
            self.login.show_field_error(field, msg)
        if bad:
            return
        if any(c["email"] == d["email"].lower() for c in self.bank.customers.values()):
            return self.login.show_register_error("An account with this email already exists. Sign in instead.")
        self.bank.add_customer(d["name"], d["surname"], d["city"], d["email"].lower(), d["phone"], d["password"])
        self.login.show_register_success(
            f"Account created for {d['name']} {d['surname']}. Sign in with your email.", d["email"].lower())

    def start_session(self):
        role = self.user["role"]
        menus = {
            "Admin": ["customers", "transactions", "statistics", "users", "chatbot", "admin_tools"],
            "CityDirector": ["customers", "transactions", "statistics", "chatbot"],
            "Manager": ["customers", "transactions", "statistics", "chatbot"],
            "Customer": ["customers", "transactions", "chatbot"],
        }
        self.main.set_user(self.user["username"], role)
        self.main.set_menu(menus[role])
        self.login.hide()
        self.login.reset()
        self.main.show()
        self.open_page("customers")

    def on_logout(self):
        self.user = None
        self.main.hide()
        self.login.show()

    # ------------------------------------------------- permissions
    def visible_customer_ids(self):
        role = self.user["role"]
        ids = list(self.bank.customers)
        if role == "CityDirector":
            return [i for i in ids if self.bank.customers[i]["city"] == self.user["city"]]
        if role == "Customer":
            return [self.user["customer_id"]]
        return ids

    def editable_fields(self, cid):
        role = self.user["role"]
        allfields = ["name", "surname", "city", "email", "phone", "password"]
        if role == "Admin":
            return allfields
        if role == "CityDirector" and self.bank.customers[cid]["city"] == self.user["city"]:
            return allfields
        if role == "Manager" and cid in self.user.get("assigned_customers", []):
            return allfields
        return []

    # ------------------------------------------------------- pages
    def open_page(self, page):
        p = self.main.pages
        ids = set(self.visible_customer_ids())
        if page == "customers":
            p["customers"].set_customers([self.bank.customer_row(i) for i in sorted(ids)])
            if self.user["role"] == "Customer":
                self.on_customer_selected(self.user["customer_id"])
        elif page == "transactions":
            p["transactions"].set_transaction_types(TYPES)
            p["transactions"].set_transactions(
                [i for i in self.bank.invoices if self.bank.customer_of_card(i["card_id"]) in ids])
        elif page == "statistics":
            tx_city, bal_city, by_type = {}, {}, {}
            for inv in self.bank.invoices:
                cid = self.bank.customer_of_card(inv["card_id"])
                if cid not in ids:
                    continue
                city = self.bank.customers[cid]["city"]
                tx_city[city] = tx_city.get(city, 0) + 1
                by_type[inv["transaction_type"]] = by_type.get(inv["transaction_type"], 0) + 1
            for cid in ids:
                city = self.bank.customers[cid]["city"]
                bal_city[city] = round(bal_city.get(city, 0) + self.bank.balance(cid), 2)
            p["statistics"].set_transactions_per_city(tx_city)
            p["statistics"].set_balance_per_city(bal_city)
            p["statistics"].set_transactions_by_type(by_type)
        elif page == "users":
            p["users"].set_users(list(self.bank.users.values()))
        self.main.show_page(page)

    def on_customer_selected(self, cid):
        view = self.main.pages["customers"]
        view.show_customer(self.bank.customer_row(cid))
        view.set_editable_fields(self.editable_fields(cid))

    def on_save_customer(self, cid, data):
        view = self.main.pages["customers"]
        allowed = self.editable_fields(cid)
        if any(k not in allowed for k in data):
            return view.show_error("You don't have permission to edit this customer.")
        if "email" in data and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"]):
            return view.show_field_error("email", "Enter an email like name@example.com.")
        if "password" in data and len(data["password"]) < 8:
            return view.show_field_error("password", "Use at least 8 characters.")
        for k in ("name", "surname", "city"):
            if k in data and not data[k]:
                return view.show_field_error(k, "This can't be empty.")
        self.bank.customers[cid].update(data)
        view.set_customers([self.bank.customer_row(i) for i in sorted(self.visible_customer_ids())])
        view.show_save_success(f"Saved changes to customer {cid}.")

    # ------------------------------------------------- admin tools
    def on_interest(self):
        n = self.bank.apply_interest()
        self.main.show_message(f"Interest of {INTEREST:.0%} applied to {n} customers with a negative balance.")
        self.open_page(self._current_page())

    def on_generate(self, n_customers, n_tx):
        self.bank.generate(n_customers, n_tx)
        self.main.show_message(f"Added {n_customers} customers and {n_customers * n_tx} transactions.")
        self.open_page(self._current_page())

    def _current_page(self):
        w = self.main.stack.currentWidget()
        return next(k for k, v in self.main.pages.items() if v is w)

    # ------------------------------------------------------ chatbot
    def on_chat(self, text):
        chat = self.main.pages["chatbot"]
        chat.set_busy(True)

        def answer():
            chat.show_reply("The assistant isn't connected yet. This is where Team C's chatbot "
                            "answer will appear.")
            chat.set_busy(False)
        QTimer.singleShot(600, answer)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    ctrl = DemoController()
    sys.exit(app.exec())
