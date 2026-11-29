from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from eq_auto.health import Check


class CheckRow(QFrame):
    def __init__(self, check: Check):
        super().__init__()
        self.setObjectName("row")
        self.chip = QLabel("OK" if check.ok else "Prüfen")
        self.chip.setObjectName("chip")
        self.chip.setProperty("state", "ok" if check.ok else "fail")
        self.chip.setFixedWidth(64)
        self.chip.setAlignment(Qt.AlignCenter)
        name = QLabel(check.name)
        name.setObjectName("rowName")
        self.detail = QLabel(check.detail)
        self.detail.setObjectName("muted")
        self.detail.setWordWrap(True)
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(name)
        text.addWidget(self.detail)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(14)
        layout.addWidget(self.chip, 0, Qt.AlignTop)
        layout.addLayout(text, 1)


class CheckPage(QWidget):
    """Zeigt, ob alles bereit ist: Equalizer APO, Rechte, Ausgabegeraet, Korrektur, Hotkeys."""

    def __init__(self, provider: Callable[[], list[Check]]):
        super().__init__()
        self.provider = provider
        self.rows: list[CheckRow] = []
        title = QLabel("Prüfung")
        title.setObjectName("title")
        self.summary = QLabel("")
        self.summary.setObjectName("muted")
        button = QPushButton("Erneut prüfen")
        button.clicked.connect(self.refresh)
        head = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(2)
        heading.addWidget(title)
        heading.addWidget(self.summary)
        head.addLayout(heading, 1)
        head.addWidget(button, 0, Qt.AlignTop)
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(8)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(14)
        root.addLayout(head)
        root.addLayout(self.rows_box)
        root.addStretch()

    def refresh(self) -> None:
        for row in self.rows:
            row.setParent(None)
            row.deleteLater()
        checks = self.provider()
        self.rows = [CheckRow(c) for c in checks]
        for row in self.rows:
            self.rows_box.addWidget(row)
        ok = sum(c.ok for c in checks)
        self.summary.setText("Alles bereit." if ok == len(checks) else f"{ok} von {len(checks)} Punkten in Ordnung.")
