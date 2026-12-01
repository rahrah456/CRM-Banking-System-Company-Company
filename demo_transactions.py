"""Run the TransactionWindow on its own with generated sample data.

    python demo_transactions.py

DemoTransactionController is a stand-in for Team C's TransactionController:
it creates 15 customers' debit cards x 10 invoices each (Milestone 1 sizes)
and hands them to the view. Replace it with the real controller later.
"""
import random
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from view import TransactionWindow

TYPES = ["Shopping", "Transfer", "Withdrawal", "Deposit"]


def fake_invoices(seed=7):
    rng = random.Random(seed)
    rows, tid = [], 100231
    for _ in range(15):
        card = "4" + "".join(str(rng.randint(0, 9)) for _ in range(15))
        for _ in range(10):
            ttype = rng.choices(TYPES, weights=[5, 2, 2, 2])[0]
            amount = round(rng.uniform(4, 900 if ttype != "Shopping" else 240), 2)
            paid = amount if rng.random() < 0.6 else round(amount * rng.uniform(0, 0.9), 2)
            rows.append({
                "card_id": card,
                "transaction_id": f"TX-{tid}",
                "amount": amount,
                "amount_paid": paid,
                "transaction_type": ttype,
                "fraud_flag": rng.random() < 0.06,
            })
            tid += rng.randint(1, 7)
    return rows


class DemoTransactionController:
    def __init__(self, view: TransactionWindow):
        self.view = view
        self.seed = 7
        view.set_user("admin", "Admin")
        view.set_transaction_types(TYPES)
        view.refresh_requested.connect(self.load)
        view.transaction_activated.connect(self.open)
        self.load()

    def load(self):
        self.view.set_transactions(fake_invoices(self.seed))
        self.seed += 1  # so Refresh visibly changes the data in the demo

    def open(self, transaction_id):
        QMessageBox.information(self.view, "Transaction", f"Details for {transaction_id} would open here.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TransactionWindow()
    controller = DemoTransactionController(window)
    window.show()
    sys.exit(app.exec())
