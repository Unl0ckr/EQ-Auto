import math

import numpy as np
from PySide6.QtCore import QLineF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from eq_auto.apo import compute_preamp, response_db
from eq_auto.engine import Engine, Status
from eq_auto.detector import exe_path
from eq_auto.games import classify, is_game_path
from eq_auto.models import AppRule
from eq_auto.profiles import compose, read_tone, tone_bands
from eq_auto.store import Store
from eq_auto.ui import theme
from eq_auto.ui.widgets import DotDisplay, Switch

# Kategorie -> (Profil, Prioritaet). Spiel 3 vor Sprache 2 vor Musik 1.
CATEGORY_DEFAULTS = {
    "Shooter": ("Shooter", 3),
    "Strategie": ("Neutral", 3),
    "Film": ("Film", 2),
    "Sprache": ("Sprache", 2),
    "Musik": ("Musik", 1),
}
IGNORED_APPS = {"eq-auto.exe"}  # das eigene Programm taucht nie in der Liste auf
SOURCE_TEXT = {"online": "online", "cache": "gespeicherte Kopie", "none": "keine geladen"}
VOLUME_STEPS_PER_DB = 2  # Regler in Schritten von 0,5 dB
VOLUME_LIMIT_DB = 12


def suggest_rule(exe: str, default_profile: str = "Neutral", path: str | None = None) -> AppRule:
    exe = exe.strip().lower()
    category = classify(exe)
    if category in CATEGORY_DEFAULTS:
        profile, priority = CATEGORY_DEFAULTS[category]
        return AppRule(exe, profile, priority, category)
    if is_game_path(path):  # unbekanntes Spiel im Launcher-Ordner: Prioritaet wie ein Spiel, Profil waehlt der Nutzer
        return AppRule(exe, default_profile, 3, "Spiel")
    return AppRule(exe, default_profile, 1, "Sonstiges")


def display_name(exe: str) -> str:
    return exe.removesuffix(".exe").capitalize()


class CurveWidget(QWidget):
    FREQS = np.geomspace(20, 20000, 240)
    RANGE_DB = 12
    LABEL_H = 20

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(104)
        self._db = np.zeros(len(self.FREQS))

    def set_bands(self, bands) -> None:
        self._db = response_db(bands, self.FREQS)
        self.update()

    @staticmethod
    def _x(freq: float, width: float) -> float:
        return math.log10(freq / 20) / 3 * width

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height() - self.LABEL_H
        mid, scale = h / 2, h / 2 / self.RANGE_DB
        font = p.font()
        font.setPixelSize(12)
        p.setFont(font)
        for freq, label in ((100, "100 Hz"), (1000, "1 kHz"), (10000, "10 kHz")):
            x = self._x(freq, w)
            p.setPen(QPen(QColor(theme.PAPER_GRID), 1))
            p.drawLine(QLineF(x, 0, x, h))
            p.setPen(QColor(theme.INK_MUTED))
            p.drawText(QRectF(x - 32, h + 2, 64, self.LABEL_H - 2), Qt.AlignCenter, label)
        p.setPen(QPen(QColor(theme.INK_MUTED), 1, Qt.DotLine))
        p.drawLine(QLineF(0, mid, w, mid))
        p.setPen(QColor(theme.INK_MUTED))
        p.drawText(QRectF(w - 70, 0, 66, 16), Qt.AlignRight | Qt.AlignVCenter, "+12 dB")
        p.drawText(QRectF(w - 70, h - 16, 66, 16), Qt.AlignRight | Qt.AlignVCenter, "−12 dB")
        path = QPainterPath()
        for i, db in enumerate(self._db):
            x = i / (len(self._db) - 1) * w
            y = mid - max(-self.RANGE_DB, min(self.RANGE_DB, float(db))) * scale
            path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
        area = QPainterPath(path)
        area.lineTo(w, mid)
        area.lineTo(0, mid)
        area.closeSubpath()
        fill = QColor(theme.PAPER_LINE)
        fill.setAlpha(40)
        p.fillPath(area, fill)
        p.setPen(QPen(QColor(theme.PAPER_LINE), 2.5))
        p.drawPath(path)


class AppRow(QFrame):
    clicked = Signal(str)
    profile_changed = Signal(str, str)
    priority_changed = Signal(str, int)
    removed = Signal(str)

    def __init__(self, rule: AppRule, profiles: list[str], default_profile: str = "Neutral"):
        super().__init__()
        self.setObjectName("row")
        self.setProperty("selected", False)
        self.exe = rule.exe
        self._category, self._default_profile = rule.category, default_profile
        icon = QLabel(display_name(rule.exe)[:1].upper())
        icon.setObjectName("icon")
        icon.setFixedSize(38, 38)
        icon.setAlignment(Qt.AlignCenter)
        name = QLabel(display_name(rule.exe))
        name.setObjectName("rowName")
        self.sub_label = QLabel("")
        self.sub_label.setObjectName("muted")
        self.live_label = QLabel("")
        self.live_label.setObjectName("live")
        self.live_label.hide()
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(name)
        line = QHBoxLayout()
        line.setSpacing(10)
        line.addWidget(self.sub_label)
        line.addWidget(self.live_label)
        line.addStretch()
        text.addLayout(line)
        self.combo = QComboBox()
        self.combo.addItems(profiles if rule.profile in profiles else [*profiles, rule.profile])
        self.combo.setCurrentText(rule.profile)
        self.combo.setToolTip("Profil für diese App")
        self.prio = QSpinBox()
        self.prio.setRange(1, 9)
        self.prio.setValue(rule.priority)
        self.prio.setPrefix("Prio ")
        self.prio.setToolTip("Bei mehreren tönenden Apps gewinnt die höhere Zahl")
        remove = QPushButton("Entfernen")
        remove.setObjectName("ghost")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 10, 8)
        layout.setSpacing(12)
        layout.addWidget(icon)
        layout.addLayout(text, 1)
        layout.addWidget(self.prio)
        layout.addWidget(self.combo)
        layout.addWidget(remove)
        self._show_sub(rule.profile)
        self.combo.currentTextChanged.connect(self._show_sub)
        self.combo.currentTextChanged.connect(lambda t: self.profile_changed.emit(self.exe, t))
        self.prio.valueChanged.connect(lambda v: self.priority_changed.emit(self.exe, v))
        remove.clicked.connect(lambda: self.removed.emit(self.exe))

    def _show_sub(self, profile: str) -> None:
        needs_choice = self._category == "Spiel" and profile == self._default_profile
        self.sub_label.setText("Spiel · Profil wählen" if needs_choice else self._category)

    def set_live(self, live: bool) -> None:
        self.live_label.setText("läuft gerade" if live else "")
        self.live_label.setVisible(live)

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
        self._manual = False  # True, sobald der Nutzer selbst eine Zeile angeklickt hat
        self._status: Status | None = None

        title = QLabel("Meine Apps")
        title.setObjectName("title")
        subtitle = QLabel("Jede App bekommt ihr eigenes Profil. EQ-Auto wechselt automatisch.")
        subtitle.setObjectName("muted")
        head = QVBoxLayout()
        head.setSpacing(2)
        head.addWidget(title)
        head.addWidget(subtitle)
        add = QPushButton("+ App")
        add.setObjectName("primary")
        add.clicked.connect(self._add_app)
        top = QHBoxLayout()
        top.addLayout(head, 1)
        top.addWidget(add, 0, Qt.AlignTop)

        # Hauptkarte: Ist-Zustand, Schalter und Live-Kurve
        self.status_label = QLabel("")
        self.status_label.setObjectName("heroTitle")
        self.curve_title = QLabel("")
        self.curve_title.setObjectName("muted")
        self.enable_toggle = Switch("Auto-EQ aktiv")
        self.enable_toggle.setChecked(engine.enabled)
        self.enable_toggle.toggled.connect(lambda on: setattr(self.engine, "enabled", on))
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(self.status_label)
        titles.addWidget(self.curve_title)
        self.curve = CurveWidget()
        self.tone_title = QLabel("")
        self.tone_title.setObjectName("cardTitle")
        self.tone_sliders: dict[str, QSlider] = {}
        self.tone_values: dict[str, QLabel] = {}
        tone_row = QHBoxLayout()
        tone_row.setSpacing(24)
        for key, label in (("bass", "Bass"), ("mid", "Mitten"), ("treble", "Höhen")):
            name = QLabel(label)
            name.setObjectName("muted")
            slider = QSlider(Qt.Horizontal)
            slider.setRange(-12, 12)  # Schritte von 0,5 dB, also ±6 dB
            slider.setPageStep(2)
            slider.setToolTip(f"{label} für die gewählte App, ±6 dB")
            value = QLabel("0")
            value.setObjectName("muted")
            slider.valueChanged.connect(self._tone_changed)
            self.tone_sliders[key], self.tone_values[key] = slider, value
            head = QHBoxLayout()
            head.addWidget(name)
            head.addStretch()
            head.addWidget(value)
            column = QVBoxLayout()
            column.setSpacing(2)
            column.addLayout(head)
            column.addWidget(slider)
            tone_row.addLayout(column)
        self.correction_toggle = Switch("Korrektur an")
        self.correction_toggle.setToolTip("Vorher/Nachher-Vergleich: Korrektur und Profil ein- und ausschalten")
        self.correction_toggle.setChecked(not engine.bypass)
        self.correction_toggle.toggled.connect(lambda on: setattr(self.engine, "bypass", not on))
        self.boost_toggle = Switch("Schritte lauter")
        self.boost_toggle.setToolTip("Hebt Schritte und Stimmen hervor (2 bis 3,5 kHz). Hilft in Shootern, Gegner früher zu hören.")
        self.boost_toggle.setChecked(engine.boost)
        self.boost_toggle.toggled.connect(lambda on: setattr(self.engine, "boost", on))
        pin_label = QLabel("Profil")
        pin_label.setObjectName("muted")
        self.pin_combo = QComboBox()
        self.pin_combo.setToolTip("Automatisch wechseln oder ein Profil festhalten")
        tone_head = QHBoxLayout()
        tone_head.setSpacing(16)
        tone_head.addWidget(self.tone_title, 1)
        tone_head.addWidget(self.correction_toggle)
        tone_head.addWidget(self.boost_toggle)
        tone_head.addWidget(pin_label)
        tone_head.addWidget(self.pin_combo)
        tone = QFrame()
        tone.setObjectName("card")
        tone_layout = QVBoxLayout(tone)
        tone_layout.setContentsMargins(16, 12, 16, 12)
        tone_layout.setSpacing(8)
        tone_layout.addLayout(tone_head)
        tone_layout.addLayout(tone_row)

        hero = QFrame()  # helle Kachel mit der Kurve
        hero.setObjectName("hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(20, 16, 20, 12)
        hero_layout.setSpacing(6)
        hero_layout.addLayout(titles)
        hero_layout.addWidget(self.curve, 1)

        power = QFrame()
        power.setObjectName("card")
        power_layout = QHBoxLayout(power)
        power_layout.setContentsMargins(16, 12, 16, 12)
        power_layout.addWidget(self.enable_toggle)

        # Liste und leerer Zustand
        self.empty_state = QFrame()
        self.empty_state.setObjectName("empty")
        empty_title = QLabel("Noch keine Apps")
        empty_title.setObjectName("cardTitle")
        empty_text = QLabel(
            "Spiele etwas ab. EQ-Auto erkennt jede App, die Ton ausgibt, trägt sie hier ein "
            "und wählt ein passendes Profil. Danach änderst du es pro App."
        )
        empty_text.setObjectName("muted")
        empty_text.setWordWrap(True)
        empty_add = QPushButton("+ App von Hand")
        empty_add.clicked.connect(self._add_app)
        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setContentsMargins(16, 12, 16, 12)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(empty_text)
        empty_layout.addWidget(empty_add, 0, Qt.AlignLeft)
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(6)
        self.rows_box.setContentsMargins(0, 0, 6, 0)
        self.rows_box.addWidget(self.empty_state)
        self.rows_box.addStretch()
        holder = QWidget()
        holder.setLayout(self.rows_box)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(holder)

        # Lautstaerke
        volume_title = QLabel("LAUTSTÄRKE")
        volume_title.setObjectName("tag")
        self.volume_dots = DotDisplay("0")
        self.volume_label = QLabel("dB")
        self.volume_label.setObjectName("value")
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(-VOLUME_LIMIT_DB * VOLUME_STEPS_PER_DB, VOLUME_LIMIT_DB * VOLUME_STEPS_PER_DB)
        self.volume_slider.setPageStep(VOLUME_STEPS_PER_DB)
        self.volume_slider.setValue(round(store.settings.volume_db * VOLUME_STEPS_PER_DB))
        self.volume_slider.setToolTip("Hebt oder senkt den Gesamtpegel des EQs")
        self.match_button = QPushButton("Wie ohne EQ")
        self.match_button.setToolTip("Stellt so laut, wie es ohne EQ klingen würde")
        self.match_button.clicked.connect(self._match_loudness)
        hint = QLabel("0 dB ist der sichere Pegel. Nach rechts wird es lauter.")
        hint.setObjectName("muted")
        self.volume_warning = QLabel("Über dem sicheren Pegel: sehr laute Stellen können verzerren.")
        self.volume_warning.setObjectName("warn")
        hint.setWordWrap(True)
        self.volume_warning.setWordWrap(True)
        volume_head = QHBoxLayout()
        volume_head.setSpacing(8)
        volume_head.addWidget(self.volume_dots)
        volume_head.addWidget(self.volume_label, 0, Qt.AlignBottom)
        volume_head.addStretch()
        volume_top = QHBoxLayout()  # Kürzel und Knopf in einer Zeile, damit die Zahl Platz hat
        volume_top.addWidget(volume_title, 1)
        volume_top.addWidget(self.match_button)
        volume_notes = QVBoxLayout()
        volume_notes.setSpacing(0)
        volume_notes.addWidget(hint)
        volume_notes.addWidget(self.volume_warning)
        volume = QFrame()
        volume.setObjectName("card")
        volume_layout = QVBoxLayout(volume)
        volume_layout.setContentsMargins(16, 12, 16, 12)
        volume_layout.setSpacing(6)
        volume_layout.addLayout(volume_top)
        volume_layout.addLayout(volume_head)
        volume_layout.addWidget(self.volume_slider)
        volume_layout.addLayout(volume_notes)
        self._show_volume()
        self.volume_slider.valueChanged.connect(self._volume_changed)

        self._fill_pin()
        self.pin_combo.currentTextChanged.connect(self._pin_changed)
        side = QVBoxLayout()
        side.setSpacing(10)
        side.addWidget(power)
        side.addWidget(volume, 1)
        tiles = QHBoxLayout()
        tiles.setSpacing(10)
        tiles.addWidget(hero, 3)
        tiles.addLayout(side, 2)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 14)
        root.setSpacing(10)
        root.addLayout(top)
        root.addLayout(tiles)
        root.addWidget(tone)
        root.addWidget(scroll, 1)
        self.rebuild()

    # --- Liste -----------------------------------------------------------
    def _fill_pin(self) -> None:
        self.pin_combo.blockSignals(True)
        self.pin_combo.clear()
        self.pin_combo.addItems(["Automatisch", *self.store.profiles])
        self.pin_combo.setCurrentText(self.engine.pinned_profile or "Automatisch")
        self.pin_combo.blockSignals(False)

    def _pin_changed(self, text: str) -> None:
        self.engine.pinned_profile = None if text == "Automatisch" else text
        if self._status:
            self.apply_status(self._status)

    def rebuild(self) -> None:
        self._fill_pin()
        for row in self.rows.values():
            row.setParent(None)
            row.deleteLater()
        self.rows.clear()
        profiles = list(self.store.profiles)
        rules = sorted(self.store.rules.values(), key=lambda r: (-r.priority, r.exe))
        for index, rule in enumerate(rules):
            row = AppRow(rule, profiles, self.store.settings.default_profile)
            row.clicked.connect(lambda exe: self._select(exe, manual=True))
            row.profile_changed.connect(self._profile_changed)
            row.priority_changed.connect(self._priority_changed)
            row.removed.connect(self._remove)
            self.rows[rule.exe] = row
            self.rows_box.insertWidget(index + 1, row)
        self.empty_state.setVisible(not self.rows)
        if self.selected not in self.rows:
            self.selected = next(iter(self.rows), None)
        self._select(self.selected, manual=self._manual)
        if self._status:
            self.apply_status(self._status)

    def _select(self, exe: str | None, manual: bool = False) -> None:
        self.selected = exe
        self._manual = manual
        for key, row in self.rows.items():
            row.set_selected(key == exe)
        self._load_tone()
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
            self._select(rule.exe, manual=True)
            self.rebuild()

    def _add_new_apps(self) -> bool:
        """Tönende Apps ohne Regel eintragen. True, wenn die Liste neu aufgebaut wurde."""
        new = [e for e in self.engine.sounding if e not in self.store.rules and e not in IGNORED_APPS]
        for exe in new:
            path = exe_path(exe) if classify(exe) is None else None  # Pfad nur fuer unbekannte Apps suchen
            self.store.rules[exe] = suggest_rule(exe, self.store.settings.default_profile, path)
        if new:
            self.store.save()
            self.rebuild()
        return bool(new)

    # --- Klangregler (Anpassung pro App) -------------------------------------
    def _load_tone(self) -> None:
        rule = self.store.rules.get(self.selected or "")
        gains = read_tone(self.store.adjust.get(rule.exe, [])) if rule else (0, 0, 0)
        self.tone_title.setText(f"Feinabstimmung: {display_name(rule.exe)}" if rule else "Feinabstimmung")
        for slider, gain in zip(self.tone_sliders.values(), gains):
            slider.blockSignals(True)
            slider.setValue(round(gain * 2))
            slider.setEnabled(rule is not None)
            slider.blockSignals(False)
        self._show_tone()

    def _show_tone(self) -> None:
        for key, slider in self.tone_sliders.items():
            db = slider.value() / 2
            self.tone_values[key].setText("0" if db == 0 else f"{db:+.1f}")

    def _tone_changed(self) -> None:
        rule = self.store.rules.get(self.selected or "")
        if rule is None:
            return
        bands = tone_bands(*(s.value() / 2 for s in self.tone_sliders.values()))
        if bands:
            self.store.adjust[rule.exe] = bands
        else:
            self.store.adjust.pop(rule.exe, None)
        self.store.save()
        self._show_tone()
        self._update_curve()

    # --- Status und Kurve --------------------------------------------------
    def apply_status(self, status: Status) -> None:
        self._status = status
        if self._add_new_apps():  # rebuild ruft apply_status erneut auf
            return
        if not self._manual and status.active_app in self.rows and self.selected != status.active_app:
            self._select(status.active_app)
        for exe, row in self.rows.items():
            row.set_live(exe == status.active_app)
        if not self.engine.enabled:
            text = "Pausiert"
        elif self.engine.pinned_profile:
            text = f"Festgehalten: {status.profile}"
        elif status.active_app:
            text = f"{display_name(status.active_app)} → {status.profile}"
        else:
            text = "Wartet auf Ton"
        self.status_label.setText(text)
        self._update_curve()

    def _composed(self, bypass: bool):
        rule = self.store.rules.get(self.selected or "")
        profile = rule.profile if rule else self.store.settings.default_profile
        bands = compose(
            self.engine.correction,
            self.store.profiles.get(profile, []),
            self.store.adjust.get(rule.exe if rule else "*", []),
            bypass,
        )
        return rule, profile, bands

    def _update_curve(self) -> None:
        rule, profile, bands = self._composed(self.engine.bypass)
        active = self._status.active_app if self._status else None
        if rule is None:
            what = f"Kurve des Standardprofils ({profile})"
        elif rule.exe == active:
            what = f"Kurve von {display_name(rule.exe)} ({profile})"
        else:
            what = f"Vorschau: {display_name(rule.exe)} ({profile})"
        headphone = self.store.headphones[self.store.active_headphone]["name"]
        self.curve_title.setText(f"{what} · Korrektur {SOURCE_TEXT[self.engine.correction_source]}")
        self.curve_title.setToolTip(f"Korrektur für {headphone}")
        s = self.store.settings
        self.enable_toggle.setToolTip(f"Hotkey {s.hotkey}")
        self.boost_toggle.setToolTip(f"Hebt Schritte und Stimmen hervor (2 bis 3,5 kHz). Hilft in Shootern, Gegner früher zu hören. Hotkey {s.boost_hotkey}")
        self.curve.set_bands(bands if self.engine.enabled else [])

    # --- Lautstaerke -------------------------------------------------------
    def _show_volume(self) -> None:
        db = self.volume_slider.value() / VOLUME_STEPS_PER_DB
        self.volume_dots.set_text("0" if db == 0 else f"{db:+.1f}")
        self.volume_warning.setVisible(db > 0)

    def _volume_changed(self, value: int) -> None:
        self.store.settings.volume_db = value / VOLUME_STEPS_PER_DB
        self.store.save()
        self._show_volume()

    def _match_loudness(self) -> None:
        *_, bands = self._composed(False)
        db = max(-VOLUME_LIMIT_DB, min(VOLUME_LIMIT_DB, -(compute_preamp(bands) + self.engine.level_offset(bands))))
        self.volume_slider.setValue(round(db * VOLUME_STEPS_PER_DB))
