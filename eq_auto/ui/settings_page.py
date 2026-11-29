from typing import Callable

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from eq_auto.store import Store


class SettingsPage(QWidget):
    def __init__(
        self,
        store: Store,
        apply_hotkey: Callable[[str], bool],
        apply_autostart: Callable[[bool], None],
    ):
        super().__init__()
        self.store, self._apply_hotkey, self._apply_autostart = store, apply_hotkey, apply_autostart
        s = store.settings
        title = QLabel("Einstellungen")
        title.setObjectName("title")
        self.hotkey = QLineEdit(s.hotkey)
        apply = QPushButton("Übernehmen")
        apply.clicked.connect(self._set_hotkey)
        self.hotkey_hint = QLabel("Auto-EQ an/aus, z. B. Strg+Alt+E")
        self.hotkey_hint.setObjectName("muted")
        self.default_profile = QComboBox()
        self.refresh_profiles()
        self.default_profile.currentTextChanged.connect(self._set_default)
        self.stable = QDoubleSpinBox()
        self.stable.setRange(1.0, 10.0)
        self.stable.setSingleStep(0.5)
        self.stable.setSuffix(" s")
        self.stable.setValue(s.stable_seconds)
        self.stable.valueChanged.connect(self._set_stable)
        self.autostart = QCheckBox("Mit Windows starten")
        self.autostart.setChecked(s.autostart)
        self.autostart.toggled.connect(self._set_autostart)
        form = QFormLayout()
        form.addRow("Hotkey", self.hotkey)
        form.addRow("", apply)
        form.addRow("", self.hotkey_hint)
        form.addRow("Standardprofil", self.default_profile)
        form.addRow("Wartezeit beim Wechsel", self.stable)
        form.addRow("", self.autostart)
        root = QVBoxLayout(self)
        root.addWidget(title)
        root.addLayout(form)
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

    def _set_default(self, name: str) -> None:
        self.store.settings.default_profile = name
        self.store.save()

    def _set_stable(self, value: float) -> None:
        self.store.settings.stable_seconds = value
        self.store.save()

    def _set_autostart(self, on: bool) -> None:
        self.store.settings.autostart = on
        self.store.save()
        self._apply_autostart(on)
