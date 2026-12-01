"""Shared visual tokens for every View window (Team B).

Direction: a bank ledger book. Deep ink-green cover, warm paper pages,
a single brass accent borrowed from ledger margin rules.
Other windows (Customer, Transactions, Statistics, Users) should import
these tokens instead of hard-coding colours.
"""
from pathlib import Path

from PyQt6.QtGui import QFont, QFontDatabase

ASSETS = Path(__file__).resolve().parent / "assets"

# ---- colour tokens -------------------------------------------------------
INK = "#14231F"          # cover / left panel
INK_SOFT = "#1E332D"
PAPER = "#F6F3EC"        # page background
SURFACE = "#FFFFFF"      # inputs
TEXT = "#1B2421"
TEXT_MUTED = "#5E6B66"
LINE = "#D9D4C7"         # input outline
ACCENT = "#1F5C4A"       # primary action (bank green)
ACCENT_HOVER = "#184B3C"
ACCENT_PRESSED = "#123A2F"
BRASS = "#C4A46A"        # ledger margin rule, focus ring
ERROR = "#B3261E"
ERROR_BG = "#FBEDEA"
SUCCESS = "#1F6B45"
SUCCESS_BG = "#E7F2EA"

# ---- type ----------------------------------------------------------------
UI_FAMILY = "Segoe UI"
_display_family = None


def display_family() -> str:
    """Instrument Serif (OFL, bundled) for the brand mark; Georgia as fallback."""
    global _display_family
    if _display_family is None:
        font_id = QFontDatabase.addApplicationFont(
            str(ASSETS / "fonts" / "InstrumentSerif-Regular.ttf"))
        families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
        _display_family = families[0] if families else "Georgia"
    return _display_family


def ui_font(size: int = 10, weight: QFont.Weight = QFont.Weight.Normal) -> QFont:
    f = QFont(UI_FAMILY, size)
    f.setWeight(weight)
    return f


STYLESHEET = f"""
QWidget#FormSide {{ background: {PAPER}; }}
QLabel {{ color: {TEXT}; background: transparent; }}

QLabel#Heading {{ font-family: "{UI_FAMILY}"; font-size: 22px; font-weight: 600; }}
QLabel#Subheading {{ color: {TEXT_MUTED}; font-size: 14px; }}
QLabel#FieldLabel {{ font-size: 13px; font-weight: 600; }}
QLabel#FieldError {{ color: {ERROR}; font-size: 12px; }}
QLabel#Hint {{ color: {TEXT_MUTED}; font-size: 12px; }}

QLabel#Banner {{
    border-radius: 6px; padding: 10px 12px; font-size: 13px; margin-bottom: 16px;
}}
QLabel#Banner[kind="error"]   {{ background: {ERROR_BG};   color: {ERROR}; }}
QLabel#Banner[kind="success"] {{ background: {SUCCESS_BG}; color: {SUCCESS}; }}

QLineEdit, QComboBox {{
    background: {SURFACE}; color: {TEXT};
    border: 1px solid {LINE}; border-radius: 6px;
    padding: 0 12px; min-height: 40px; font-size: 14px;
    selection-background-color: {ACCENT};
}}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {ACCENT}; padding: 0 11px; }}
QLineEdit[invalid="true"], QComboBox[invalid="true"] {{ border: 2px solid {ERROR}; padding: 0 11px; }}
QLineEdit:disabled, QComboBox:disabled {{ background: #EFECE4; color: {TEXT_MUTED}; }}
QComboBox::drop-down {{ border: none; width: 28px; }}
QComboBox QAbstractItemView {{
    background: {SURFACE}; border: 1px solid {LINE};
    selection-background-color: {ACCENT}; selection-color: white; padding: 4px;
}}

QPushButton#Primary {{
    background: {ACCENT}; color: white; border: none; border-radius: 6px;
    min-height: 44px; font-size: 15px; font-weight: 600;
}}
QPushButton#Primary:hover    {{ background: {ACCENT_HOVER}; }}
QPushButton#Primary:pressed  {{ background: {ACCENT_PRESSED}; }}
QPushButton#Primary:focus    {{ outline: none; border: 2px solid {BRASS}; }}
QPushButton#Primary:disabled {{ background: #8FA79E; color: #EEF2EF; }}

QPushButton#Tab {{
    background: transparent; border: none; border-bottom: 2px solid transparent;
    color: {TEXT_MUTED}; font-size: 15px; font-weight: 600;
    padding: 6px 2px 10px 2px; margin-right: 24px;
}}
QPushButton#Tab:hover   {{ color: {TEXT}; }}
QPushButton#Tab:checked {{ color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}
QPushButton#Tab:focus   {{ outline: none; color: {ACCENT}; }}

QPushButton#Link {{
    background: transparent; border: none; color: {ACCENT};
    font-size: 13px; font-weight: 600; padding: 0;
}}
QPushButton#Link:hover {{ text-decoration: underline; }}

QCheckBox {{ color: {TEXT_MUTED}; font-size: 13px; spacing: 8px; }}

QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 4px; min-height: 32px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""

# ---- data windows (tables, toolbars) ---------------------------------------
TABLE_STYLESHEET = STYLESHEET + f"""
QWidget#Page {{ background: {PAPER}; }}
QWidget#TopBar {{ background: {INK}; }}
QLabel#TopBarTitle {{ color: {PAPER}; font-size: 14px; font-weight: 600; }}
QLabel#TopBarMeta {{ color: rgba(236, 232, 222, 150); font-size: 13px; }}
QLabel#PageTitle {{ font-size: 22px; font-weight: 600; }}
QLabel#Count {{ color: {TEXT_MUTED}; font-size: 14px; }}
QLabel#Summary {{ color: {TEXT_MUTED}; font-size: 13px; }}
QLabel#Empty {{ color: {TEXT_MUTED}; font-size: 14px; }}

QPushButton#Secondary {{
    background: transparent; color: {TEXT}; border: 1px solid {LINE};
    border-radius: 6px; min-height: 40px; padding: 0 14px; font-size: 14px;
}}
QPushButton#Secondary:hover {{ border-color: {TEXT_MUTED}; }}
QPushButton#Secondary:focus {{ outline: none; border: 2px solid {ACCENT}; padding: 0 13px; }}
QPushButton#Secondary:disabled {{ color: #A7A9A3; }}

QTableView {{
    background: {SURFACE}; alternate-background-color: #FAF8F3;
    border: 1px solid {LINE}; border-radius: 8px;
    gridline-color: transparent; font-size: 14px; color: {TEXT};
    selection-background-color: #DCE8E2; selection-color: {TEXT};
}}
QTableView::item {{ padding: 0 12px; border: none; }}
QTableView::item:selected {{ background: #DCE8E2; color: {TEXT}; border: none; }}
QTableView::item:focus {{ border: none; outline: none; }}
QTableView:focus {{ outline: none; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{
    background: {SURFACE}; color: {TEXT_MUTED};
    font-size: 12px; font-weight: 600;
    border: none; border-bottom: 1px solid {LINE};
    padding: 10px 12px;
}}
QHeaderView::section:hover {{ color: {TEXT}; }}
QTableCornerButton::section {{ background: {SURFACE}; border: none; }}
"""

# ---- main window, cards, chat ----------------------------------------------
APP_STYLESHEET = TABLE_STYLESHEET + f"""
QWidget#Sidebar {{ background: {INK}; }}
QWidget#Sidebar QLabel {{ color: {PAPER}; }}
QWidget#Sidebar QLabel#SideSection {{ color: rgba(236, 232, 222, 120); font-size: 11px; font-weight: 600; }}
QWidget#Sidebar QLabel#SideUser {{ color: {PAPER}; font-size: 14px; font-weight: 600; }}
QWidget#Sidebar QLabel#SideRole {{ color: rgba(236, 232, 222, 150); font-size: 13px; }}
QPushButton#Nav {{
    background: transparent; color: rgba(236, 232, 222, 190);
    border: none; border-left: 3px solid transparent; border-radius: 0;
    text-align: left; padding: 0 20px; min-height: 42px; font-size: 14px; font-weight: 600;
}}
QPushButton#Nav:hover   {{ color: {PAPER}; background: {INK_SOFT}; }}
QPushButton#Nav:checked {{ color: {PAPER}; background: {INK_SOFT}; border-left: 3px solid {BRASS}; }}
QPushButton#Nav:focus   {{ outline: none; color: {PAPER}; }}
QPushButton#SideAction {{
    background: transparent; color: {PAPER}; text-align: left;
    border: 1px solid rgba(236, 232, 222, 60); border-radius: 6px;
    padding: 0 12px; min-height: 36px; font-size: 13px;
}}
QPushButton#SideAction:hover {{ border-color: {BRASS}; }}
QPushButton#SideLink {{
    background: transparent; border: none; color: {BRASS};
    font-size: 13px; font-weight: 600; text-align: left; padding: 0;
}}
QPushButton#SideLink:hover {{ text-decoration: underline; }}

QFrame#Card {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 8px; }}
QFrame#Card QLabel {{ background: transparent; }}
QLabel#CardTitle {{ font-size: 15px; font-weight: 600; }}
QLabel#CardMeta {{ color: {TEXT_MUTED}; font-size: 13px; }}
QLabel#BigValue {{ font-size: 24px; font-weight: 600; }}
QLabel#ReadOnlyValue {{ font-size: 15px; font-weight: 600; }}

QLabel#BubbleUser {{
    background: {ACCENT}; color: white; border-radius: 12px; padding: 10px 14px; font-size: 14px;
}}
QLabel#BubbleBot {{
    background: {SURFACE}; color: {TEXT}; border: 1px solid {LINE};
    border-radius: 12px; padding: 10px 14px; font-size: 14px;
}}
QSpinBox {{
    background: {SURFACE}; color: {TEXT}; border: 1px solid {LINE}; border-radius: 6px;
    padding: 0 8px; min-height: 38px; font-size: 14px;
}}
QSpinBox:focus {{ border: 2px solid {ACCENT}; padding: 0 7px; }}
QDialog {{ background: {PAPER}; }}
"""
