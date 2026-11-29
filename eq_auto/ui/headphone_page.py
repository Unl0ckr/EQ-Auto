import re
import threading
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget

from eq_auto.autoeq import load_correction
from eq_auto.engine import Engine
from eq_auto.store import Store

HINTS = {
    "online": "Aktuelle Korrektur von AutoEQ geladen.",
    "cache": "Offline: die zuletzt gespeicherte Kopie der Korrektur wird genutzt.",
    "none": "Keine Korrektur geladen. Der Klang bleibt ohne Kopfhörer-Anpassung. "
    "Mit Internet auf Neu laden klicken.",
}
CHIP_TEXT = {"online": "Online geladen", "cache": "Gespeicherte Kopie", "none": "Keine Korrektur"}


class HeadphonePage(QWidget):
    loaded = Signal(object, str)

    def __init__(self, engine: Engine, store: Store, cache_dir: Path):
        super().__init__()
        self.engine, self.store, self.cache_dir = engine, store, Path(cache_dir)
        self._busy = False
        title = QLabel("Kopfhörer")
        title.setObjectName("title")
        subtitle = QLabel("Die Korrektur gleicht deinen Kopfhörer an einen neutralen Klang an. Die Profile liegen darauf.")
        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)
        self.list = QListWidget()
        self.list.addItems([h["name"] for h in store.headphones])
        self.list.setCurrentRow(store.active_headphone)
        self.list.setMaximumHeight(120)
        self.list.currentRowChanged.connect(self._select)

        card_title = QLabel("Korrektur")
        card_title.setObjectName("cardTitle")
        self.chip = QLabel("")
        self.chip.setObjectName("chip")
        self.hint = QLabel("")
        self.hint.setWordWrap(True)
        self.hint.setObjectName("muted")
        self.reload_button = QPushButton("Neu laden")
        self.reload_button.clicked.connect(self.reload)
        card_head = QHBoxLayout()
        card_head.addWidget(card_title, 1)
        card_head.addWidget(self.chip)
        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.addLayout(card_head)
        card_layout.addWidget(self.hint)
        card_layout.addWidget(self.reload_button, 0, Qt.AlignLeft)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(14)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.list)
        layout.addWidget(card)
        layout.addStretch()
        self.loaded.connect(self._apply)
        self._show_source()

    def _select(self, row: int) -> None:
        if row >= 0:
            self.store.active_headphone = row
            self.store.save()
            self.reload()

    def _cache_file(self) -> Path:
        name = self.store.headphones[self.store.active_headphone]["name"]
        return self.cache_dir / (re.sub(r"[^\w.-]+", "_", name) + ".txt")

    def reload(self) -> None:
        if self._busy:
            return
        self._busy = True
        self.reload_button.setEnabled(False)
        url = self.store.headphones[self.store.active_headphone]["autoeq_url"]
        cache = self._cache_file()
        self.hint.setText("Lade Korrektur ...")

        def work():
            bands, source = load_correction(url, cache)
            self.loaded.emit(bands, source)

        threading.Thread(target=work, daemon=True).start()

    def _apply(self, bands, source: str) -> None:
        self._busy = False
        self.reload_button.setEnabled(True)
        self.engine.set_correction(bands, source)
        self._show_source()

    def _show_source(self) -> None:
        source = self.engine.correction_source
        self.chip.setText(CHIP_TEXT[source])
        self.chip.setProperty("state", source)
        self.chip.style().unpolish(self.chip)
        self.chip.style().polish(self.chip)
        self.hint.setText(HINTS[source])
