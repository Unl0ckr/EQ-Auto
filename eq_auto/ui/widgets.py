from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QWidget

from eq_auto.ui import theme

TRACK_W, TRACK_H, KNOB, GAP = 40, 22, 16, 10

# 5x7-Punktraster fuer die grosse Zahlenanzeige
GLYPHS = {
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    "+": "00000 00100 00100 11111 00100 00100 00000",
    "-": "00000 00000 00000 11111 00000 00000 00000",
    "−": "00000 00000 00000 11111 00000 00000 00000",
    ".": "00000 00000 00000 00000 00000 01100 01100",
}


class DotDisplay(QWidget):
    """Zahl als Punktraster. Reine Anzeige, ohne Schriftart."""

    DOT, STEP = 4, 6

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._text, self._color = text, theme.TEXT
        self.setFixedHeight(7 * self.STEP)
        self.set_text(text)

    def set_text(self, text: str, color: str = theme.TEXT) -> None:
        self._text, self._color = text, color
        self.setFixedWidth(max(1, len(text)) * 6 * self.STEP)
        self.setAccessibleName(text)
        self.update()

    def text(self) -> str:
        return self._text

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        lit, dim = QColor(self._color), QColor(theme.SWITCH_OFF)
        dim.setAlpha(90)
        for index, char in enumerate(self._text):
            rows = GLYPHS.get(char, "00000 " * 6 + "00000").split()
            for y, row in enumerate(rows):
                for x, cell in enumerate(row):
                    p.setBrush(lit if cell == "1" else dim)
                    p.drawEllipse(QRectF((index * 6 + x) * self.STEP, y * self.STEP, self.DOT, self.DOT))


class Switch(QAbstractButton):
    """Schalter mit Knopf. Gleiche Schnittstelle wie eine Checkbox (toggled, setChecked)."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self.setText(text)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)

    def sizeHint(self) -> QSize:
        fm = self.fontMetrics()
        text = GAP + fm.horizontalAdvance(self.text()) if self.text() else 0
        return QSize(TRACK_W + text + 4, max(TRACK_H + 6, fm.height()))

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        top = (self.height() - TRACK_H) / 2
        track = QRectF(2, top, TRACK_W, TRACK_H)
        on = self.isChecked()
        color = QColor(theme.PAPER if on else theme.SWITCH_OFF)  # schwarz-weiss wie ein Nothing-Schalter
        if self.underMouse():
            color = color.lighter(112)
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawRoundedRect(track, TRACK_H / 2, TRACK_H / 2)
        knob_x = track.right() - 3 - KNOB if on else track.left() + 3
        p.setBrush(QColor(theme.INK if on else "#d6d6d2"))
        p.drawEllipse(QRectF(knob_x, top + (TRACK_H - KNOB) / 2, KNOB, KNOB))
        if self.hasFocus():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(theme.ACCENT_SOFT), 2))
            p.drawRoundedRect(track.adjusted(-2, -2, 2, 2), TRACK_H / 2 + 2, TRACK_H / 2 + 2)
        if self.text():
            p.setPen(QColor(theme.TEXT if self.isEnabled() else theme.MUTED))
            text_rect = QRectF(TRACK_W + 2 + GAP, 0, self.width(), self.height())
            p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, self.text())
