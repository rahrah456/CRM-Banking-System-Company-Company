import models as m
import views as v
import pandas as pd

class transactionController():
    def __init__(self, transaction_id, amount, date):
        self.transaction_id = transaction_id
        self.amount = amount
        self.date = date

    def validate_transaction_input(self):
        # check if transaction_id is a positive integer
        if not isinstance(self.transaction_id, int) or self.transaction_id <= 0:
            return False
        # check if amount is a positive float
        if not isinstance(self.amount, float) or self.amount <= 0:
            return False
        # check if date is in the correct format (YYYY-MM-DD)
        try:
            pd.to_datetime(self.date)
        except ValueError:
            return False

        return True