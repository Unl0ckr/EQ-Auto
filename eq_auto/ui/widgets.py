from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton

from eq_auto.ui import theme

TRACK_W, TRACK_H, KNOB, GAP = 40, 22, 16, 10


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
        color = QColor(theme.ACCENT if on else theme.SWITCH_OFF)
        if self.underMouse():
            color = color.lighter(112)
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawRoundedRect(track, TRACK_H / 2, TRACK_H / 2)
        knob_x = track.right() - 3 - KNOB if on else track.left() + 3
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(knob_x, top + (TRACK_H - KNOB) / 2, KNOB, KNOB))
        if self.hasFocus():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(theme.ACCENT_SOFT), 2))
            p.drawRoundedRect(track.adjusted(-2, -2, 2, 2), TRACK_H / 2 + 2, TRACK_H / 2 + 2)
        if self.text():
            p.setPen(QColor(theme.TEXT if self.isEnabled() else theme.MUTED))
            text_rect = QRectF(TRACK_W + 2 + GAP, 0, self.width(), self.height())
            p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, self.text())
