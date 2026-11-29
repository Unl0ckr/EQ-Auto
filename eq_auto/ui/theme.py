"""Farben und Stylesheet: graphitschwarze Fläche, helle "Papier"-Kacheln, sonst nur Grau.

Mischung aus drei Vorbildern, ohne eines zu kopieren: die Kachel-Aufteilung und das Punktraster
sowie das Schwarz-Weiß erinnern an Nothing, die ruhige dunkle Fläche an NordPass, die großen runden Ecken und tonalen Pillen an Pixel.
Schriftstufen: 12 (Hilfstext, Kürzel) / 14 (Text) / 16 (Kartentitel) / 22 (Hauptanzeige).
Der weiße Akzent steht für Hauptaktion und Auswahl. Alles bleibt schwarz, weiß und grau; Farbe gibt es nur für Warnungen.
"""

import tempfile
from pathlib import Path

ARROW_PATH = Path(tempfile.gettempdir()) / "eq-auto-arrow.png"  # Pfeil der Auswahlfelder, siehe ensure_arrow()

BG = "#0a0a0b"
SIDEBAR = "#060607"
CARD = "#151516"
CARD_HOVER = "#1e1e20"
BORDER = "#2a2a2d"
PAPER = "#ecece8"  # helle Kachel, warmes Weiß
INK = "#0a0a0b"  # Text auf der hellen Kachel
INK_MUTED = "#55555a"
PAPER_GRID = "#cfcfca"
PAPER_LINE = "#0a0a0b"
ACCENT = "#ecece8"  # Weiß: Auswahl, Hauptaktion, Slider
ACCENT_HOVER = "#ffffff"
ACCENT_SOFT = "#c9c9cc"  # Fokusring
PILL = "#2a2a2d"  # tonale Pille für zweite Aktionen
PILL_HOVER = "#38383c"
TEXT = "#f1f1ee"
MUTED = "#a0a0a6"
LIVE = "#ecece8"
OK = "#5fd68c"
WARN = "#ffcf70"
ERR = "#ffb4b4"
GRID = "#2a2a2d"
SWITCH_OFF = "#3a3a3e"

STYLESHEET = f"""
QWidget {{ background: {BG}; color: {TEXT}; font-family: "Segoe UI"; font-size: 14px; }}
QLabel, QCheckBox, QSlider {{ background: transparent; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 4px 8px; font-size: 12px; }}

QLabel#muted {{ color: {MUTED}; font-size: 12px; }}
QLabel#tag {{ color: {MUTED}; font-family: Consolas; font-size: 12px; }}
QLabel#title {{ font-size: 22px; font-weight: 600; }}
QLabel#heroTitle {{ font-size: 22px; font-weight: 600; }}
QLabel#cardTitle {{ font-size: 16px; font-weight: 600; }}
QLabel#rowName {{ font-weight: 600; }}
QLabel#value {{ font-size: 16px; font-weight: 600; }}
QLabel#logo {{ color: {TEXT}; font-size: 16px; font-weight: 700; }}
QLabel#live {{ background: rgba(255, 255, 255, 0.14); color: {TEXT}; font-size: 12px;
  border-radius: 9px; padding: 2px 9px; }}
QLabel#chip {{ background: {PILL}; color: {MUTED}; font-size: 12px; border-radius: 11px; padding: 3px 10px; }}
QLabel#chip[state="online"], QLabel#chip[state="ok"] {{ background: rgba(255, 255, 255, 0.14); color: {TEXT}; }}
QLabel#chip[state="cache"] {{ background: rgba(255, 207, 112, 0.14); color: {WARN}; }}
QLabel#chip[state="none"], QLabel#chip[state="fail"] {{ background: rgba(255, 180, 180, 0.14); color: {ERR}; }}
QLabel#warn {{ color: {WARN}; font-size: 12px; }}
QLabel#icon {{ background: {PAPER}; color: {INK}; border-radius: 19px; font-weight: 700; font-size: 16px; }}
QLabel#banner {{ background: #3a1620; color: #ffc9c9; border: 1px solid #7a2a3a;
  border-radius: 14px; padding: 10px 14px; font-size: 14px; }}

QLabel#banner[kind="warn"] {{ background: #3a2d12; color: {WARN}; border: 1px solid #7a5f1f; }}

QFrame#sidebar, QFrame#sidebar QWidget {{ background: {SIDEBAR}; }}
QPushButton#nav {{ background: transparent; color: {MUTED}; text-align: left; padding: 10px 16px;
  border: 1px solid transparent; border-radius: 19px; }}
QPushButton#nav:hover {{ color: {TEXT}; }}
QPushButton#nav:checked {{ background: {PAPER}; color: {INK}; font-weight: 600; }}
QPushButton#nav:focus {{ border-color: {ACCENT}; }}
QPushButton#nav:checked:focus {{ border-color: {ACCENT}; }}

QFrame#hero {{ background: {PAPER}; border: none; border-radius: 24px; }}
QFrame#hero QLabel {{ color: {INK}; }}
QFrame#hero QLabel#muted {{ color: {INK_MUTED}; }}
QFrame#card, QFrame#row, QFrame#empty {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 20px; }}
QFrame#row {{ border-radius: 18px; }}
QFrame#row:hover {{ background: {CARD_HOVER}; }}
QFrame#row[selected="true"] {{ border: 1px solid {ACCENT}; }}

QPushButton {{ background: {PILL}; color: {TEXT}; border: 1px solid transparent; border-radius: 17px; padding: 7px 16px; }}
QPushButton:hover {{ background: {PILL_HOVER}; }}
QPushButton:focus {{ border-color: {ACCENT_SOFT}; }}
QPushButton:disabled {{ color: {MUTED}; background: {CARD}; }}
QPushButton#primary {{ background: {ACCENT}; color: {INK}; font-weight: 600; }}
QPushButton#primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#ghost {{ background: transparent; color: {MUTED}; padding: 6px 8px; }}
QPushButton#ghost:hover {{ color: {TEXT}; background: transparent; text-decoration: underline; }}

QComboBox {{ background: {PILL}; color: {TEXT}; border: 1px solid transparent; border-radius: 17px;
  padding: 6px 14px; min-width: 100px; }}
QComboBox:focus {{ border-color: {ACCENT_SOFT}; }}
QComboBox::drop-down {{ border: none; background: transparent; width: 24px; }}
QComboBox::down-arrow {{ image: url({ARROW_PATH.as_posix()}); width: 14px; height: 14px; }}
QComboBox QAbstractItemView {{ background: {CARD}; color: {TEXT}; selection-background-color: {PILL};
  selection-color: #ffffff; border: 1px solid {BORDER}; outline: 0; }}
QSpinBox, QDoubleSpinBox, QLineEdit {{ background: {BG}; border: 1px solid {BORDER}; border-radius: 12px; padding: 5px 10px;
  selection-background-color: {ACCENT}; selection-color: {INK}; }}
QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus {{ border-color: {ACCENT}; }}

QSlider::groove:horizontal {{ height: 4px; background: {SWITCH_OFF}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 18px; height: 18px; margin: -7px 0; border-radius: 9px; background: #ffffff;
  border: 2px solid #6a6a70; }}
QSlider::handle:horizontal:focus {{ border-color: {ACCENT_SOFT}; }}

QListWidget, QTableWidget {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 16px; outline: 0; }}
QListWidget::item {{ padding: 8px 10px; border-radius: 10px; }}
QListWidget::item:selected, QTableWidget::item:selected {{ background: {PILL}; color: #ffffff; }}
QHeaderView::section {{ background: {SIDEBAR}; color: {MUTED}; border: none; padding: 6px; font-size: 12px; }}

QScrollArea {{ border: none; }}
QScrollBar:vertical {{ width: 10px; background: transparent; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {GRID}; border-radius: 4px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: {SWITCH_OFF}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
"""


def ensure_arrow() -> None:
    """Zeichnet den Pfeil der Auswahlfelder einmal als PNG (Qt-Stylesheets brauchen dafuer eine Datei)."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QImage, QPainter, QPen

    image = QImage(14, 14, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(TEXT), 2)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    painter.setPen(pen)
    painter.drawPolyline([QPointF(3, 5), QPointF(7, 9), QPointF(11, 5)])
    painter.end()
    image.save(str(ARROW_PATH))
