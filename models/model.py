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