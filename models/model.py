import random
import pandas as pd

class Customer:
    def __init__(self, customer_id, name, surname, city, email, phone, password):
        # Private attributes
        self.__customer_id = customer_id

        # Editable attributes
        self.name = name
        self.surname = surname
        self.city = city
        self.email = email
        self.phone = phone
        self.password = password

    # getter for customer_id
    @property
    def customer_id(self):
        return self.__customer_id

    def check_password(self, input_password):
        return self.password == input_password

    def update_details(self, name=None, surname=None, city=None, email=None, phone=None, password=None):
        if name is not None:
            self.name = name
        if surname is not None:
            self.surname = surname
        if city is not None:
            self.city = city
        if email is not None:
            self.email = email
        if phone is not None:
            self.phone = phone
        if password is not None:
            self.password = password

    def to_dict(self):
        return {
            "customer_id": self.__customer_id,
            "name": self.name,
            "surname": self.surname,
            "city": self.city,
            "email": self.email,
            "phone": self.phone,
        }

    def __str__(self):
        return f"Customer {self.__customer_id}: {self.name} {self.surname} ({self.city})"


class Card:
    def __init__(self, card_id, customer_id, card_type="Debit"):
        # Make sure card_id is a 16-digit string
        card_id = str(card_id)
        if len(card_id) != 16 or not card_id.isdigit():
            raise ValueError("card_id must be a 16-digit number.")

        # just incase invalid card type is entered
        if card_type not in ("Debit", "Credit"):
            raise ValueError("card_type must be 'Debit' or 'Credit'.")

        self.__card_id = card_id
        self.__customer_id = customer_id
        self.card_type = card_type

    @property
    def card_id(self):
        return self.__card_id

    @property
    def customer_id(self):
        return self.__customer_id

    def to_dict(self):
        return {
            "card_id": self.__card_id,
            "customer_id": self.__customer_id,
            "card_type": self.card_type,
        }

    def __str__(self):
        return f"{self.card_type} Card {self.__card_id} (Customer: {self.__customer_id})"


class Invoice:
    VALID_TYPES = ("Shopping", "Transfer", "Withdrawal", "Deposit", "Interest")

    def __init__(self, transaction_id, card_id, amount, amount_paid, transaction_type, fraud_flag=False):
        if amount < 0 or amount_paid < 0:
            raise ValueError("amount and amount_paid cannot be negative.")
        if transaction_type not in self.VALID_TYPES:
            raise ValueError(f"transaction_type must be one of {self.VALID_TYPES}.")

        # Private so transaction_id cannot be changed
        self.__transaction_id = transaction_id
        self.__card_id = str(card_id)

        self.amount = float(amount)
        self.amount_paid = float(amount_paid)
        self.transaction_type = transaction_type
        self.fraud_flag = bool(fraud_flag)

    @property
    def transaction_id(self):
        return self.__transaction_id

    @property
    def card_id(self):
        return self.__card_id

    def get_net_amount(self):
        # Balance contribution: Amount Paid - Amount Owed
        return self.amount_paid - self.amount

    def to_dict(self):
        return {
            "transaction_id": self.__transaction_id,
            "card_id": self.__card_id,
            "amount": self.amount,
            "amount_paid": self.amount_paid,
            "transaction_type": self.transaction_type,
            "fraud_flag": self.fraud_flag,
        }

    def __str__(self): # RETURN EVERYTHING AS A READABLE STR
        return (
            f"Invoice {self.__transaction_id} | Card: {self.__card_id} | "
            f"{self.transaction_type} | Paid {self.amount_paid}/{self.amount}"
        )


class User:
    def __init__(self, username, password, role):
        self.__username = username
        self.password = password
        self._role = role

    @property
    def username(self):
        return self.__username

    @property
    def role(self):
        return self._role

    def check_password(self, input_password):
        return self.password == input_password

    def can_view_customer(self, customer):
        return False

    def can_edit_customer(self, customer):
        return False

    def get_permissions(self):
        return {
            "view_all": False,
            "view_regional": False,
            "view_own": False,
            "edit_all": False,
            "edit_regional": False,
            "edit_assigned": False,
            "edit_own": False,
        }

    def to_dict(self):
        return {
            "username": self.__username,
            "role": self._role,
        }

    def __str__(self):
        return f"{self._role}: {self.__username}"


class Admin(User):
    def __init__(self, username, password):
        super().__init__(username, password, role="Admin")

    def can_view_customer(self, customer):
        return True

    def can_edit_customer(self, customer):
        return True

    def get_permissions(self):
        return {
            "view_all": True,
            "view_regional": True,
            "view_own": True,
            "edit_all": True,
            "edit_regional": True,
            "edit_assigned": True,
            "edit_own": True,
        }


class CityDirector(User):
    def __init__(self, username, password, city):
        super().__init__(username, password, role="CityDirector")
        self.city = city

    def can_view_customer(self, customer):
        return customer.city == self.city

    def can_edit_customer(self, customer):
        return customer.city == self.city

    def get_permissions(self):
        return {
            "view_all": False,
            "view_regional": True,
            "view_own": True,
            "edit_all": False,
            "edit_regional": True,
            "edit_assigned": False,
            "edit_own": False,
        }


class Manager(User):
    def __init__(self, username, password, assigned_customer_ids=None):
        super().__init__(username, password, role="Manager")
        self.assigned_customer_ids = set(assigned_customer_ids or [])

    def assign_customer(self, customer_id):
        self.assigned_customer_ids.add(customer_id)

    def unassign_customer(self, customer_id):
        self.assigned_customer_ids.discard(customer_id)

    def can_view_customer(self, customer):
        return True

    def can_edit_customer(self, customer):
        return customer.customer_id in self.assigned_customer_ids

    def get_permissions(self):
        return {
            "view_all": True,
            "view_regional": False,
            "view_own": True,
            "edit_all": False,
            "edit_regional": False,
            "edit_assigned": True,
            "edit_own": False,
        }


class CustomerUser(User):
    def __init__(self, username, password, customer_id):
        super().__init__(username, password, role="Customer")
        self.__customer_id = customer_id

    @property
    def customer_id(self):
        return self.__customer_id

    def can_view_customer(self, customer):
        return customer.customer_id == self.__customer_id

    def can_edit_customer(self, customer):
        return False

    def get_permissions(self):
        return {
            "view_all": False,
            "view_regional": False,
            "view_own": True,
            "edit_all": False,
            "edit_regional": False,
            "edit_assigned": False,
            "edit_own": False,
        }


class DataManager:
    def __init__(self, seed=True):
        self._customers = {}  # customer_id -> Customer
        self._cards = {}      # card_id -> Card
        self._invoices = {}   # transaction_id -> Invoice
        self._users = {}      # username -> User

        if seed:
            self._seed_initial_data()

    # ---------- CUSTOMERS ----------
    def add_customer(self, customer):
        if customer.customer_id in self._customers:
            raise ValueError(f"Customer {customer.customer_id} already exists.")
        self._customers[customer.customer_id] = customer

    def get_customer(self, customer_id):
        return self._customers.get(customer_id)

    def get_all_customers(self, requesting_user=None):
        customers = list(self._customers.values())
        if requesting_user is None:
            return customers
        return [c for c in customers if requesting_user.can_view_customer(c)]

    def update_customer(self, customer_id, requesting_user, **fields):
        customer = self.get_customer(customer_id)
        if customer is None:
            raise KeyError(f"Customer {customer_id} not found.")
        if not requesting_user.can_edit_customer(customer):
            raise PermissionError("You do not have permission to edit this customer.")
        customer.update_details(**fields)
        return customer

    # ---------- CARDS ----------
    def add_card(self, card):
        if card.customer_id not in self._customers:
            raise KeyError(f"Customer {card.customer_id} does not exist.")
        if card.card_id in self._cards:
            raise ValueError(f"Card {card.card_id} already exists.")
        self._cards[card.card_id] = card

    def get_card(self, card_id):
        return self._cards.get(str(card_id))

    def get_cards_by_customer(self, customer_id):
        return [c for c in self._cards.values() if c.customer_id == customer_id]

    # ---------- INVOICES ----------
    def add_invoice(self, invoice):
        if invoice.card_id not in self._cards:
            raise KeyError(f"Card {invoice.card_id} does not exist.")
        if invoice.transaction_id in self._invoices:
            raise ValueError(f"Invoice {invoice.transaction_id} already exists.")
        self._invoices[invoice.transaction_id] = invoice

    def get_invoice(self, transaction_id):
        return self._invoices.get(transaction_id)

    def get_invoices_by_card(self, card_id):
        card_id = str(card_id)
        return [inv for inv in self._invoices.values() if inv.card_id == card_id]

    def get_invoices_by_customer(self, customer_id):
        card_ids = {c.card_id for c in self.get_cards_by_customer(customer_id)}
        return [inv for inv in self._invoices.values() if inv.card_id in card_ids]

    def get_all_invoices(self, requesting_user=None):
        if requesting_user is None:
            return list(self._invoices.values())
        allowed_customer_ids = {c.customer_id for c in self.get_all_customers(requesting_user)}
        allowed_card_ids = {c.card_id for c in self._cards.values() if c.customer_id in allowed_customer_ids}
        return [inv for inv in self._invoices.values() if inv.card_id in allowed_card_ids]

    # ---------- USERS & LOGIN ----------
    def add_user(self, user):
        if user.username in self._users:
            raise ValueError(f"User {user.username} already exists.")
        self._users[user.username] = user

    def get_user(self, username):
        return self._users.get(username)

    def get_all_users(self):
        return list(self._users.values())

    def authenticate(self, username, password):
        user = self.get_user(username)
        if user is not None and user.check_password(password):
            return user
        return None

    # ---------- PANDAS DATAFRAMES ----------
    def get_customers_df(self, requesting_user=None):
        rows = [c.to_dict() for c in self.get_all_customers(requesting_user)]
        return pd.DataFrame(rows)

    def get_cards_df(self):
        rows = [c.to_dict() for c in self._cards.values()]
        return pd.DataFrame(rows)

    def get_invoices_df(self, requesting_user=None):
        rows = [inv.to_dict() for inv in self.get_all_invoices(requesting_user)]
        return pd.DataFrame(rows)

    def get_users_df(self):
        rows = [u.to_dict() for u in self._users.values()]
        return pd.DataFrame(rows)

    # ---------- MILESTONE 1 STARTER DATA ----------
    def _seed_initial_data(self):
        random.seed(42)
        cities = ["London", "Manchester", "Birmingham"]
        tx_types = ["Shopping", "Transfer", "Withdrawal", "Deposit"]
        first_names = [
            "Alice", "Bob", "Charlie", "Diana", "Ethan",
            "Fiona", "George", "Hannah", "Ian", "Julia",
            "Kevin", "Laura", "Mason", "Nora", "Oliver",
        ]
        last_names = [
            "Smith", "Jones", "Taylor", "Brown", "Wilson",
            "Davies", "Evans", "Thomas", "Roberts", "Walker",
            "Wright", "Green", "Hall", "Wood", "Clarke",
        ]

        # 15 customers, 15 Debit cards, 150 invoices (10 each), + customer logins
        tx_counter = 1
        for i in range(1, 16):
            cid = f"C{i:03d}"
            name = first_names[i - 1]
            surname = last_names[i - 1]
            city = cities[(i - 1) % len(cities)]
            email = f"{name.lower()}.{surname.lower()}@bank.com"
            phone = f"07700{i:06d}"
            password = f"pass{i:03d}"

            customer = Customer(cid, name, surname, city, email, phone, password)
            self.add_customer(customer)
            self.add_user(CustomerUser(cid, password, cid))

            card_id = f"400000000000{i:04d}"
            card = Card(card_id, cid, card_type="Debit")
            self.add_card(card)

            for _ in range(10):
                tx_id = f"T{tx_counter:04d}"
                tx_counter += 1
                amount = round(random.uniform(20, 500), 2)
                amount_paid = round(random.uniform(0, amount * 1.2), 2)
                tx_type = random.choice(tx_types)
                fraud_flag = random.random() < 0.1
                self.add_invoice(Invoice(tx_id, card_id, amount, amount_paid, tx_type, fraud_flag))

        # 5 staff users (non-customers)
        self.add_user(Admin("admin", "admin123"))
        self.add_user(CityDirector("director_london", "dir123", "London"))
        self.add_user(CityDirector("director_manchester", "dir123", "Manchester"))
        self.add_user(Manager("manager1", "mgr123", {"C001", "C002", "C003", "C004", "C005"}))
        self.add_user(Manager("manager2", "mgr123", {"C006", "C007", "C008", "C009", "C010"}))
    