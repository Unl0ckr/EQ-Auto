import math

import numpy as np
from PySide6.QtCore import QLineF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from eq_auto.apo import response_db
from eq_auto.engine import Engine, Status
from eq_auto.games import classify
from eq_auto.models import AppRule
from eq_auto.profiles import compose
from eq_auto.store import Store
from eq_auto.ui import theme

# Kategorie -> (Profil, Prioritaet). Spiel 3 vor Sprache 2 vor Musik 1.
CATEGORY_DEFAULTS = {"Shooter": ("Shooter", 3), "Strategie": ("Neutral", 3), "Film": ("Film", 2)}


def suggest_rule(exe: str, default_profile: str = "Neutral") -> AppRule:
    exe = exe.strip().lower()
    category = classify(exe)
    if category in CATEGORY_DEFAULTS:
        profile, priority = CATEGORY_DEFAULTS[category]
        return AppRule(exe, profile, priority, category)
    return AppRule(exe, default_profile, 1, "Sonstiges")


def display_name(exe: str) -> str:
    return exe.removesuffix(".exe").capitalize()


class CurveWidget(QWidget):
    FREQS = np.geomspace(20, 20000, 240)
    RANGE_DB = 12

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(110)
        self._db = np.zeros(len(self.FREQS))

    def set_bands(self, bands) -> None:
        self._db = response_db(bands, self.FREQS)
        self.update()

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height() - 18
        mid, scale = h / 2, h / 2 / self.RANGE_DB
        p.setPen(QPen(QColor(theme.GRID), 1, Qt.DashLine))
        p.drawLine(QLineF(0, mid, w, mid))
        path = QPainterPath()
        for i, db in enumerate(self._db):
            x = i / (len(self._db) - 1) * w
            y = mid - max(-self.RANGE_DB, min(self.RANGE_DB, float(db))) * scale
            path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
        p.setPen(QPen(QColor(theme.ACCENT), 2.5))
        p.drawPath(path)
        font = p.font()
        font.setPixelSize(12)
        p.setFont(font)
        p.setPen(QColor(theme.MUTED))
        base = self.height() - 4
        p.drawText(4, base, "20 Hz")
        p.drawText(int(w * math.log10(1000 / 20) / 3) - 16, base, "1 kHz")
        p.drawText(int(w) - 48, base, "20 kHz")


class AppRow(QFrame):
    clicked = Signal(str)
    profile_changed = Signal(str, str)
    priority_changed = Signal(str, int)
    removed = Signal(str)

    def __init__(self, rule: AppRule, profiles: list[str]):
        super().__init__()
        self.setObjectName("row")
        self.setProperty("selected", False)
        self.exe = rule.exe
        icon = QLabel(display_name(rule.exe)[:1].upper())
        icon.setObjectName("icon")
        icon.setFixedSize(34, 34)
        icon.setAlignment(Qt.AlignCenter)
        name = QLabel(display_name(rule.exe))
        sub = QLabel(rule.category)
        sub.setObjectName("muted")
        self.live_label = QLabel("")
        self.live_label.setObjectName("live")
        text = QVBoxLayout()
        text.setSpacing(0)
        text.addWidget(name)
        line = QHBoxLayout()
        line.setSpacing(10)
        line.addWidget(sub)
        line.addWidget(self.live_label)
        line.addStretch()
        text.addLayout(line)
        self.combo = QComboBox()
        self.combo.addItems(profiles if rule.profile in profiles else [*profiles, rule.profile])
        self.combo.setCurrentText(rule.profile)
        self.prio = QSpinBox()
        self.prio.setRange(1, 9)
        self.prio.setValue(rule.priority)
        self.prio.setPrefix("Prio ")
        remove = QPushButton("Entfernen")
        layout = QHBoxLayout(self)
        layout.addWidget(icon)
        layout.addLayout(text, 1)
        layout.addWidget(self.prio)
        layout.addWidget(self.combo)
        layout.addWidget(remove)
        self.combo.currentTextChanged.connect(lambda t: self.profile_changed.emit(self.exe, t))
        self.prio.valueChanged.connect(lambda v: self.priority_changed.emit(self.exe, v))
        remove.clicked.connect(lambda: self.removed.emit(self.exe))

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit(self.exe)
        super().mousePressEvent(event)


class AddAppDialog(QDialog):
    def __init__(self, running: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("App hinzufügen")
        self.exe = QComboBox()
        self.exe.setEditable(True)
        self.exe.addItems(running)
        self.exe.setCurrentText("")
        hint = QLabel("Name der .exe (z. B. valorant.exe) oder eine App, die gerade Ton ausgibt.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(hint)
        layout.addWidget(self.exe)
        layout.addWidget(buttons)

    def value(self) -> str:
        return self.exe.currentText().strip().lower()


class AppsPage(QWidget):
    def __init__(self, engine: Engine, store: Store):
        super().__init__()
        self.engine, self.store = engine, store
        self.rows: dict[str, AppRow] = {}
        self.selected: str | None = None
        self._status: Status | None = None

        title = QLabel("Meine Apps")
        title.setObjectName("title")
        subtitle = QLabel("Profil pro Anwendung festlegen")
        subtitle.setObjectName("muted")
        head = QVBoxLayout()
        head.setSpacing(0)
        head.addWidget(title)
        head.addWidget(subtitle)
        add = QPushButton("+ App")
        add.clicked.connect(self._add_app)
        top = QHBoxLayout()
        top.addLayout(head, 1)
        top.addWidget(add)

        self.enable_toggle = QCheckBox("Auto-EQ aktiv")
        self.enable_toggle.setChecked(engine.enabled)
        self.enable_toggle.toggled.connect(lambda on: setattr(self.engine, "enabled", on))
        self.status_label = QLabel("")
        self.status_label.setObjectName("muted")
        status = QFrame()
        status.setObjectName("status")
        status_row = QHBoxLayout(status)
        status_row.addWidget(self.enable_toggle)
        status_row.addWidget(self.status_label, 1)

        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(8)
        self.rows_box.addStretch()
        holder = QWidget()
        holder.setLayout(self.rows_box)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(holder)

        self.curve_title = QLabel("")
        self.curve_source = QLabel("")
        self.curve_source.setObjectName("muted")
        self.curve = CurveWidget()
        self.correction_toggle = QCheckBox("Korrektur an (Vorher/Nachher)")
        self.correction_toggle.setChecked(not engine.bypass)
        self.correction_toggle.toggled.connect(lambda on: setattr(self.engine, "bypass", not on))
        self.hotkey_label = QLabel("")
        self.hotkey_label.setObjectName("muted")
        card = QFrame()
        card.setObjectName("card")
        curve_head = QHBoxLayout()
        curve_head.addWidget(self.curve_title, 1)
        curve_head.addWidget(self.curve_source)
        curve_foot = QHBoxLayout()
        curve_foot.addWidget(self.correction_toggle, 1)
        curve_foot.addWidget(self.hotkey_label)
        card_layout = QVBoxLayout(card)
        card_layout.addLayout(curve_head)
        card_layout.addWidget(self.curve)
        card_layout.addLayout(curve_foot)

        root = QVBoxLayout(self)
        root.addLayout(top)
        root.addWidget(status)
        root.addWidget(scroll, 1)
        root.addWidget(card)
        self.rebuild()

    def rebuild(self) -> None:
        for row in self.rows.values():
            row.setParent(None)
            row.deleteLater()
        self.rows.clear()
        profiles = list(self.store.profiles)
        rules = sorted(self.store.rules.values(), key=lambda r: (-r.priority, r.exe))
        for rule in rules:
            row = AppRow(rule, profiles)
            row.clicked.connect(self._select)
            row.profile_changed.connect(self._profile_changed)
            row.priority_changed.connect(self._priority_changed)
            row.removed.connect(self._remove)
            self.rows[rule.exe] = row
            self.rows_box.insertWidget(self.rows_box.count() - 1, row)
        if self.selected not in self.rows:
            self.selected = next(iter(self.rows), None)
        self._select(self.selected)
        if self._status:
            self.apply_status(self._status)

    def _select(self, exe: str | None) -> None:
        self.selected = exe
        for key, row in self.rows.items():
            row.set_selected(key == exe)
        self._update_curve()

    def _profile_changed(self, exe: str, profile: str) -> None:
        self.store.rules[exe].profile = profile
        self.store.save()
        self._update_curve()

    def _priority_changed(self, exe: str, value: int) -> None:
        self.store.rules[exe].priority = value
        self.store.save()

    def _remove(self, exe: str) -> None:
        self.store.rules.pop(exe, None)
        self.store.save()
        self.rebuild()

    def _add_app(self) -> None:
        try:
            running = sorted(self.engine.detect())
        except Exception:
            running = []
        dialog = AddAppDialog(running, self)
        if dialog.exec() and dialog.value() and dialog.value() not in self.store.rules:
            rule = suggest_rule(dialog.value(), self.store.settings.default_profile)
            self.store.rules[rule.exe] = rule
            self.store.save()
            self.selected = rule.exe
            self.rebuild()

    def apply_status(self, status: Status) -> None:
        self._status = status
        for exe, row in self.rows.items():
            row.live_label.setText("läuft gerade" if exe == status.active_app else "")
        if not self.engine.enabled:
            text = "Pausiert, es wird kein EQ angewendet"
        elif status.active_app:
            text = f"{display_name(status.active_app)} → {status.profile}"
        else:
            text = f"Kein Ton erkannt · Profil: {status.profile}"
        self.status_label.setText(text)
        self._update_curve()

    def _update_curve(self) -> None:
        rule = self.store.rules.get(self.selected or "")
        source = {"online": "online", "cache": "gespeicherte Kopie", "none": "keine"}
        self.curve_source.setText(f"Korrektur: G435 · {source[self.engine.correction_source]}")
        self.hotkey_label.setText(f"Hotkey: {self.store.settings.hotkey}")
        if rule is None:
            self.curve_title.setText("Keine App ausgewählt")
            self.curve.set_bands([])
            return
        self.curve_title.setText(f"Kurve: {display_name(rule.exe)} ({rule.profile})")
        bands = compose(
            self.engine.correction,
            self.store.profiles.get(rule.profile, []),
            self.store.adjust.get(rule.exe, []),
            self.engine.bypass,
        )
        self.curve.set_bands(bands if self.engine.enabled else [])
