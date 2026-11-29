from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from eq_auto.models import Band
from eq_auto.store import Store, export_profile, import_profile

KINDS = ("PK", "LSC", "HSC")


class ProfilesPage(QWidget):
    changed = Signal()

    def __init__(self, store: Store):
        super().__init__()
        self.store = store
        title = QLabel("Profile")
        title.setObjectName("title")
        subtitle = QLabel("Ein Profil ist eine Reihe von Reglern, die auf die Korrektur des Kopfhörers draufkommt.")
        subtitle.setObjectName("muted")
        self.list = QListWidget()
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Typ", "Frequenz (Hz)", "Gain (dB)", "Q"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.hint = QLabel("Typ: PK (Glocke), LSC (Bass-Regler), HSC (Höhen-Regler)")
        self.hint.setObjectName("muted")

        def button(text, slot):
            b = QPushButton(text)
            b.clicked.connect(slot)
            return b

        left = QVBoxLayout()
        left.addWidget(self.list)
        for text, slot in (("Neues Profil", self._new), ("Löschen", self._delete),
                           ("Exportieren", self._export), ("Importieren", self._import)):
            left.addWidget(button(text, slot))
        right = QVBoxLayout()
        right.addWidget(self.table, 1)
        bar = QHBoxLayout()
        bar.addWidget(button("+ Band", self._add_band))
        bar.addWidget(button("− Band", self._remove_band))
        bar.addStretch()
        right.addLayout(bar)
        right.addWidget(self.hint)
        body = QHBoxLayout()
        body.addLayout(left, 1)
        body.addLayout(right, 3)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 14)
        root.setSpacing(12)
        root.addWidget(title)
        root.addWidget(subtitle)
        root.addLayout(body)
        self._reload_list()
        self.list.currentRowChanged.connect(lambda _: self._show_bands())
        self.table.cellChanged.connect(self._cell_changed)

    def current(self) -> str | None:
        item = self.list.currentItem()
        return item.text() if item else None

    def _reload_list(self, select: str | None = None) -> None:
        self.list.blockSignals(True)
        self.list.clear()
        self.list.addItems(list(self.store.profiles))
        names = list(self.store.profiles)
        self.list.setCurrentRow(names.index(select) if select in names else 0)
        self.list.blockSignals(False)
        self._show_bands()

    def _show_bands(self) -> None:
        name = self.current()
        bands = self.store.profiles.get(name, []) if name else []
        self.table.blockSignals(True)
        self.table.setRowCount(len(bands))
        for r, b in enumerate(bands):
            for c, text in enumerate((b.kind, f"{b.fc:g}", f"{b.gain:g}", f"{b.q:g}")):
                self.table.setItem(r, c, QTableWidgetItem(text))
        self.table.blockSignals(False)

    def _save_table(self) -> None:
        name = self.current()
        try:
            bands = []
            for r in range(self.table.rowCount()):
                cells = [self.table.item(r, c).text().strip() for c in range(4)]
                band = Band(cells[0].upper(), float(cells[1].replace(",", ".")),
                            float(cells[2].replace(",", ".")), float(cells[3].replace(",", ".")))
                if band.kind not in KINDS or band.fc <= 0 or band.q <= 0:
                    raise ValueError
                bands.append(band)
        except (ValueError, AttributeError):
            self.hint.setText("Ungültiger Wert. Typ PK/LSC/HSC, Frequenz und Q größer 0.")
            self._show_bands()
            return
        self.hint.setText("Typ: PK (Glocke), LSC (Bass-Regler), HSC (Höhen-Regler)")
        self.store.profiles[name] = bands
        self.store.save()
        self.changed.emit()

    def _cell_changed(self, _row: int, _col: int) -> None:
        if self.current():
            self._save_table()

    def _add_band(self) -> None:
        if self.current():
            self.store.profiles[self.current()].append(Band("PK", 1000, 0.0, 1.0))
            self._show_bands()
            self._save_table()

    def _remove_band(self) -> None:
        row = self.table.currentRow()
        if self.current() and row >= 0:
            self.table.removeRow(row)
            self._save_table()

    def _new(self) -> None:
        name, ok = QInputDialog.getText(self, "Neues Profil", "Name:")
        name = name.strip()
        if ok and name and name not in self.store.profiles:
            self.store.profiles[name] = []
            self.store.save()
            self._reload_list(name)
            self.changed.emit()

    def _delete(self) -> None:
        name = self.current()
        if not name:
            return
        used = [r.exe for r in self.store.rules.values() if r.profile == name]
        if used or name == self.store.settings.default_profile:
            QMessageBox.information(self, "Profil in Benutzung",
                                    "Das Profil wird noch von einer App oder als Standard genutzt.")
            return
        del self.store.profiles[name]
        self.store.save()
        self._reload_list()
        self.changed.emit()

    def _export(self) -> None:
        name = self.current()
        if not name:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Profil exportieren", f"{name}.json", "JSON (*.json)")
        if path:
            export_profile(self.store, name, Path(path))

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Profil importieren", "", "JSON (*.json)")
        if not path:
            return
        try:
            name = import_profile(self.store, Path(path))
        except (OSError, ValueError, KeyError, TypeError):
            QMessageBox.warning(self, "Import fehlgeschlagen", "Die Datei ist kein gültiges Profil.")
            return
        self.store.save()
        self._reload_list(name)
        self.changed.emit()
