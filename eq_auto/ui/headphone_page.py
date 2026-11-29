import re
import tempfile
import threading
import winsound
from pathlib import Path
from typing import Callable

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget

from eq_auto.autoeq import load_correction
from eq_auto.engine import Engine
from eq_auto.listen_test import build_wav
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

    def __init__(self, engine: Engine, store: Store, cache_dir: Path,
                 set_correction_on: Callable[[bool], None] | None = None, listen_plan=build_wav):
        super().__init__()
        self.engine, self.store, self.cache_dir = engine, store, Path(cache_dir)
        self._busy = False
        self._listening = False
        self._restore = True
        self._plan = listen_plan
        self._correction_on = set_correction_on or (lambda on: setattr(engine, "bypass", not on))
        title = QLabel("Kopfhörer")
        title.setObjectName("title")
        subtitle = QLabel("Die Korrektur gleicht deinen Kopfhörer an einen neutralen Klang an. Die Profile liegen darauf.")
        subtitle.setObjectName("muted")
        subtitle.setWordWrap(True)
        self.list = QListWidget()
        self.list.addItems([h["name"] for h in store.headphones])
        self.list.setCurrentRow(store.active_headphone)
        self.list.setFixedHeight(len(store.headphones) * 40 + 12)  # genau so hoch wie die Einträge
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
        card_layout.setContentsMargins(16, 12, 16, 12)
        card_layout.addLayout(card_head)
        card_layout.addWidget(self.hint)
        card_layout.addWidget(self.reload_button, 0, Qt.AlignLeft)

        self.listen_button = QPushButton("Hörprobe")
        self.listen_button.clicked.connect(self.start_listen_test)
        listen_title = QLabel("Hörprobe")
        listen_title.setObjectName("cardTitle")
        listen_text = QLabel(
            "Spielt leises Rauschen im Wechsel ohne und mit Korrektur: ein Piepton davor heißt ohne, "
            "zwei Pieptöne heißen mit. Dauert etwa 45 Sekunden."
        )
        listen_text.setObjectName("muted")
        listen_text.setWordWrap(True)
        listen = QFrame()
        listen.setObjectName("card")
        listen_layout = QVBoxLayout(listen)
        listen_layout.setContentsMargins(16, 12, 16, 12)
        listen_layout.addWidget(listen_title)
        listen_layout.addWidget(listen_text)
        listen_layout.addWidget(self.listen_button, 0, Qt.AlignLeft)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 14)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.list)
        layout.addWidget(card)
        layout.addWidget(listen)
        layout.addStretch()
        self.loaded.connect(self._apply)
        self._show_source()

    def start_listen_test(self) -> None:
        if self._listening:
            return
        data, schedule, duration = self._plan()
        path = Path(tempfile.gettempdir()) / "eq-auto-listen.wav"
        path.write_bytes(data)
        self._listening, self._restore = True, not self.engine.bypass
        self.listen_button.setEnabled(False)
        winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        for offset, with_eq in schedule:
            QTimer.singleShot(int(offset * 1000), lambda on=with_eq: self._correction_on(on))
        QTimer.singleShot(int((duration + 0.3) * 1000), self._finish_listen_test)

    def _finish_listen_test(self) -> None:
        winsound.PlaySound(None, winsound.SND_PURGE)
        self._correction_on(self._restore)
        self._listening = False
        self.listen_button.setEnabled(True)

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
