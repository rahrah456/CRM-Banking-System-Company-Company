"""View layer (Team B). Each window only displays data and emits signals;
controllers (Team C) connect to the signals and call the windows' methods."""
from .chatbot_window import ChatbotWindow
from .customer_window import CustomerWindow
from .login_window import LoginWindow
from .main_window import MainWindow
from .statistics_window import StatisticsWindow
from .transaction_window import TransactionWindow
from .users_window import UsersWindow

__all__ = ["LoginWindow", "MainWindow", "CustomerWindow", "TransactionWindow",
           "StatisticsWindow", "UsersWindow", "ChatbotWindow"]
