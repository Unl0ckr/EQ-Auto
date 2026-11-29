import re
import threading
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget

from eq_auto.autoeq import load_correction
from eq_auto.engine import Engine
from eq_auto.store import Store

HINTS = {
    "online": "Aktuelle Korrektur von AutoEQ geladen.",
    "cache": "Offline: die zuletzt gespeicherte Kopie der Korrektur wird genutzt.",
    "none": "Keine Korrektur geladen. Der Klang bleibt ohne Kopfhörer-Anpassung. "
    "Mit Internet auf Neu laden klicken.",
}


class HeadphonePage(QWidget):
    loaded = Signal(object, str)

    def __init__(self, engine: Engine, store: Store, cache_dir: Path):
        super().__init__()
        self.engine, self.store, self.cache_dir = engine, store, Path(cache_dir)
        self._busy = False
        title = QLabel("Kopfhörer")
        title.setObjectName("title")
        self.list = QListWidget()
        self.list.addItems([h["name"] for h in store.headphones])
        self.list.setCurrentRow(store.active_headphone)
        self.list.currentRowChanged.connect(self._select)
        self.hint = QLabel("")
        self.hint.setWordWrap(True)
        self.hint.setObjectName("muted")
        button = QPushButton("Neu laden")
        button.clicked.connect(self.reload)
        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(self.list)
        layout.addWidget(self.hint)
        layout.addWidget(button)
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
        url = self.store.headphones[self.store.active_headphone]["autoeq_url"]
        cache = self._cache_file()
        self.hint.setText("Lade Korrektur ...")

        def work():
            bands, source = load_correction(url, cache)
            self.loaded.emit(bands, source)

        threading.Thread(target=work, daemon=True).start()

    def _apply(self, bands, source: str) -> None:
        self._busy = False
        self.engine.set_correction(bands, source)
        self._show_source()

    def _show_source(self) -> None:
        self.hint.setText(HINTS[self.engine.correction_source])
