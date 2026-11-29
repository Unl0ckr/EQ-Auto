from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from eq_auto.store import Store
from eq_auto.ui.widgets import Switch


def _card(title: str, text: str) -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("card")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 12, 16, 12)
    layout.setSpacing(8)
    heading = QLabel(title)
    heading.setObjectName("cardTitle")
    note = QLabel(text)
    note.setObjectName("muted")
    note.setWordWrap(True)
    layout.addWidget(heading)
    layout.addWidget(note)
    return card, layout


class SettingsPage(QWidget):
    def __init__(
        self,
        store: Store,
        apply_hotkey: Callable[[str], bool],
        apply_autostart: Callable[[bool], None],
        apply_boost_hotkey: Callable[[str], bool] = lambda text: True,
    ):
        super().__init__()
        self.store, self._apply_hotkey, self._apply_autostart = store, apply_hotkey, apply_autostart
        self._apply_boost_hotkey = apply_boost_hotkey
        s = store.settings
        title = QLabel("Einstellungen")
        title.setObjectName("title")

        hotkey_card, hotkey_layout = _card("Hotkey", "Schalten Auto-EQ und „Schritte lauter“ an und aus, auch während eines Spiels. „Schritte lauter“ hebt Schritte und Stimmen hervor.")
        self.hotkey = QLineEdit(s.hotkey)
        apply = QPushButton("Übernehmen")
        apply.clicked.connect(self._set_hotkey)
        self.hotkey_hint = QLabel("Zum Beispiel Strg+Alt+E")
        self.hotkey_hint.setObjectName("muted")
        row = QHBoxLayout()
        row.addWidget(self.hotkey, 1)
        row.addWidget(apply)
        hotkey_layout.addWidget(QLabel("Auto-EQ an/aus"))
        hotkey_layout.addLayout(row)
        self.boost_hotkey = QLineEdit(s.boost_hotkey)
        boost_apply = QPushButton("Übernehmen")
        boost_apply.clicked.connect(self._set_boost_hotkey)
        boost_row = QHBoxLayout()
        boost_row.addWidget(self.boost_hotkey, 1)
        boost_row.addWidget(boost_apply)
        hotkey_layout.addWidget(QLabel("Schritte lauter an/aus"))
        hotkey_layout.addLayout(boost_row)
        hotkey_layout.addWidget(self.hotkey_hint)

        switch_card, switch_layout = _card(
            "Wechsel", "Ein neues Profil gilt erst, wenn die App so lange stabil Ton ausgibt. So springt nichts hin und her."
        )
        self.default_profile = QComboBox()
        self.refresh_profiles()
        self.default_profile.currentTextChanged.connect(self._set_default)
        self.stable = QDoubleSpinBox()
        self.stable.setRange(1.0, 10.0)
        self.stable.setSingleStep(0.5)
        self.stable.setSuffix(" s")
        self.stable.setValue(s.stable_seconds)
        self.stable.valueChanged.connect(self._set_stable)
        for label, widget in (("Wartezeit", self.stable), ("Profil für unbekannte Apps", self.default_profile)):
            line = QHBoxLayout()
            line.addWidget(QLabel(label), 1)
            line.addWidget(widget)
            switch_layout.addLayout(line)
        self.match_levels = Switch("Alle Profile gleich laut")
        self.match_levels.setToolTip("Senkt lautere Profile auf den Pegel des leisesten. Hebt nie an.")
        self.match_levels.setChecked(s.match_levels)
        self.match_levels.toggled.connect(self._set_match_levels)
        switch_layout.addWidget(self.match_levels, 0, Qt.AlignLeft)

        start_card, start_layout = _card("Start", "EQ-Auto startet im Tray, sobald du dich bei Windows anmeldest.")
        self.autostart = Switch("Mit Windows starten")
        self.autostart.setChecked(s.autostart)
        self.autostart.toggled.connect(self._set_autostart)
        start_layout.addWidget(self.autostart, 0, Qt.AlignLeft)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 14)
        root.setSpacing(10)
        root.addWidget(title)
        for card in (hotkey_card, switch_card, start_card):
            root.addWidget(card)
        root.addStretch()

    def refresh_profiles(self) -> None:
        self.default_profile.blockSignals(True)
        self.default_profile.clear()
        self.default_profile.addItems(list(self.store.profiles))
        self.default_profile.setCurrentText(self.store.settings.default_profile)
        self.default_profile.blockSignals(False)

    def _set_hotkey(self) -> None:
        text = self.hotkey.text().strip()
        if self._apply_hotkey(text):
            self.store.settings.hotkey = text
            self.store.save()
            self.hotkey_hint.setText(f"Hotkey aktiv: {text}")
        else:
            self.hotkey_hint.setText("Diese Kombination ist ungültig oder schon belegt.")

    def _set_boost_hotkey(self) -> None:
        text = self.boost_hotkey.text().strip()
        if self._apply_boost_hotkey(text):
            self.store.settings.boost_hotkey = text
            self.store.save()
            self.hotkey_hint.setText(f"Hotkey für „Schritte lauter“ aktiv: {text}")
        else:
            self.hotkey_hint.setText("Diese Kombination ist ungültig oder schon belegt.")

    def _set_default(self, name: str) -> None:
        self.store.settings.default_profile = name
        self.store.save()

    def _set_stable(self, value: float) -> None:
        self.store.settings.stable_seconds = value
        self.store.save()

    def _set_match_levels(self, on: bool) -> None:
        self.store.settings.match_levels = on
        self.store.save()

    def _set_autostart(self, on: bool) -> None:
        self.store.settings.autostart = on
        self.store.save()
        self._apply_autostart(on)
