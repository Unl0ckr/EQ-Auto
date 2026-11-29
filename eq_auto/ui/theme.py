"""Farben und Stylesheet im Stil "Tresor": dunkles Marineblau, ein blauer Akzent."""

BG = "#0c1424"
SIDEBAR = "#09101d"
CARD = "#121e36"
BORDER = "#1d2b47"
ACCENT = "#4687ff"
PILL = "#16305f"
PILL_TEXT = "#8fbaff"
TEXT = "#e6ecf7"
MUTED = "#9aa8c6"
OK = "#3ddc84"
GRID = "#243455"

STYLESHEET = f"""
QWidget {{ background: {BG}; color: {TEXT}; font-family: "Segoe UI"; font-size: 14px; }}
QLabel, QCheckBox {{ background: transparent; }}
QLabel#muted {{ color: {MUTED}; font-size: 12px; }}
QLabel#title {{ font-size: 20px; font-weight: 600; }}
QLabel#logo {{ color: {ACCENT}; font-size: 16px; font-weight: 700; }}
QLabel#live {{ color: {OK}; font-size: 12px; }}
QLabel#icon {{ background: #1d2f57; color: {PILL_TEXT}; border-radius: 8px; font-weight: 600; }}
QLabel#banner {{ background: #3a1620; color: #ffc9c9; border: 1px solid #7a2a3a;
  border-radius: 8px; padding: 8px 12px; font-size: 13px; }}
QFrame#sidebar {{ background: {SIDEBAR}; }}
QFrame#sidebar QWidget {{ background: {SIDEBAR}; }}
QPushButton#nav {{ background: transparent; color: {MUTED}; text-align: left;
  padding: 9px 12px; border: none; border-radius: 8px; }}
QPushButton#nav:checked {{ background: #16233f; color: #ffffff; }}
QPushButton#nav:hover {{ color: #ffffff; }}
QFrame#row, QFrame#card, QFrame#status {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px; }}
QFrame#row QWidget, QFrame#card QWidget, QFrame#status QWidget {{ background: transparent; }}
QFrame#row[selected="true"] {{ border: 1px solid {ACCENT}; }}
QFrame#status {{ background: #112243; border-color: #1d3a6e; }}
QPushButton {{ background: {PILL}; color: {PILL_TEXT}; border: none; border-radius: 14px; padding: 6px 14px; }}
QPushButton:hover {{ background: #1d3d78; }}
QComboBox {{ background: {PILL}; color: {PILL_TEXT}; border: none; border-radius: 14px; padding: 5px 12px; min-width: 96px; }}
QComboBox QAbstractItemView {{ background: {CARD}; color: {TEXT}; selection-background-color: {PILL}; border: 1px solid {BORDER}; }}
QSpinBox, QDoubleSpinBox, QLineEdit {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px; padding: 4px 8px; }}
QCheckBox::indicator {{ width: 40px; height: 22px; border-radius: 11px; background: {GRID}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; }}
QListWidget, QTableWidget {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px; }}
QHeaderView::section {{ background: {SIDEBAR}; color: {MUTED}; border: none; padding: 4px; font-size: 12px; }}
QScrollArea {{ border: none; }}
"""
