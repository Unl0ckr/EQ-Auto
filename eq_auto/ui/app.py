import os
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QSystemTrayIcon,
    QMenu,
    QVBoxLayout,
    QWidget,
)

from eq_auto.apo import apo_config_dir
from eq_auto.autostart import set_autostart
from eq_auto.detector import BackgroundDetector
from eq_auto.engine import Engine, Status
from eq_auto.health import apo_device_guids, default_output, device_warning, run_checks
from eq_auto.hotkey import HotkeyListener
from eq_auto.store import Store
from eq_auto.ui import theme
from eq_auto.ui.apps_page import AppsPage
from eq_auto.ui.check_page import CheckPage
from eq_auto.ui.headphone_page import HeadphonePage
from eq_auto.ui.instance import InstanceGuard
from eq_auto.ui.profiles_page import ProfilesPage
from eq_auto.ui.settings_page import SettingsPage

def apo_dir() -> Path:
    override = os.environ.get("EQ_AUTO_APO_DIR")  # fuer Tests und Sonderfaelle
    return Path(override) if override else apo_config_dir()


def make_icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(QColor(0, 0, 0, 0))
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(theme.PAPER))  # weisse Scheibe mit schwarzen Streifen
    p.setPen(QColor(0, 0, 0, 0))
    p.drawEllipse(2, 2, 60, 60)
    p.setBrush(QColor(theme.INK))
    for x, h in ((17, 18), (28, 32), (39, 24)):
        p.drawRoundedRect(x, 32 - h // 2, 8, h, 4, 4)
    p.end()
    return QIcon(pix)


def autostart_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    root = Path(__file__).resolve().parents[2]
    exe = Path(sys.executable).with_name("pythonw.exe")
    exe = exe if exe.exists() else Path(sys.executable)
    code = f"import sys; sys.path.insert(0, r'{root}'); from eq_auto.ui.app import main; sys.exit(main())"
    return f'"{exe}" -c "{code}" --minimized'


class MainWindow(QMainWindow):
    hotkey_pressed = Signal()
    boost_pressed = Signal()

    def __init__(self, engine: Engine, store: Store, *, live: bool = True, cache_dir: Path | None = None):
        super().__init__()
        self.engine, self.store = engine, store
        self.setWindowTitle("EQ-Auto")
        self.setWindowIcon(make_icon())
        self.resize(1040, 800)
        self.setMinimumSize(980, 600)  # schmaler passen Lautstärke-Zahl und Feinabstimmung nicht mehr
        self._quitting = False
        self.tray: QSystemTrayIcon | None = None
        self.listener: HotkeyListener | None = None
        self.boost_listener: HotkeyListener | None = None
        self._hotkeys_ok = True

        self.banner = QLabel("")
        self.banner.setObjectName("banner")
        self.banner.setWordWrap(True)
        self.banner.hide()

        self.apps_page = AppsPage(engine, store)
        self.headphone_page = HeadphonePage(
            engine, store, cache_dir or Path(os.environ.get("APPDATA", ".")) / "EQ-Auto" / "cache",
            set_correction_on=self.apps_page.correction_toggle.setChecked,
        )
        self.profiles_page = ProfilesPage(store)
        self.settings_page = SettingsPage(
            store, self._apply_hotkey, self._apply_autostart, self._apply_boost_hotkey
        )
        self.check_page = CheckPage(self._run_checks)
        self.profiles_page.changed.connect(self._profiles_changed)
        self.headphone_page.loaded.connect(lambda *_: self.apps_page._update_curve())

        stack = QStackedWidget()
        side = QVBoxLayout()
        logo_icon = QLabel()
        logo_icon.setPixmap(make_icon().pixmap(26, 26))
        logo = QLabel("EQ-Auto")
        logo.setObjectName("logo")
        brand = QHBoxLayout()
        brand.setContentsMargins(6, 4, 0, 16)
        brand.addWidget(logo_icon)
        brand.addWidget(logo, 1)
        side.addLayout(brand)
        group = QButtonGroup(self)
        for index, (label, page) in enumerate(
            (("Apps", self.apps_page), ("Kopfhörer", self.headphone_page),
             ("Profile", self.profiles_page), ("Einstellungen", self.settings_page),
             ("Prüfung", self.check_page))
        ):
            stack.addWidget(page)
            button = QPushButton(label)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setFocusPolicy(Qt.TabFocus)  # Fokusrahmen nur per Tastatur
            button.setChecked(index == 0)
            group.addButton(button, index)
            side.addWidget(button)
        group.idClicked.connect(stack.setCurrentIndex)
        stack.currentChanged.connect(lambda i: self.check_page.refresh() if stack.widget(i) is self.check_page else None)
        side.addStretch()
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(176)
        side.setContentsMargins(12, 16, 12, 16)
        sidebar.setLayout(side)

        content = QVBoxLayout()
        content.addWidget(self.banner)
        content.addWidget(stack, 1)
        root = QHBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(sidebar)
        root.addLayout(content, 1)
        central = QWidget()
        central.setLayout(root)
        self.setCentralWidget(central)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        if live:
            self._start_live()

    def _start_live(self) -> None:
        self.listener = HotkeyListener(self.hotkey_pressed.emit)
        self.hotkey_pressed.connect(self._on_hotkey)
        main_ok = self._apply_hotkey(self.store.settings.hotkey)
        if not main_ok:
            self.settings_page.hotkey_hint.setText("Der gespeicherte Hotkey ist belegt. Bitte einen anderen wählen.")
        self.boost_listener = HotkeyListener(self.boost_pressed.emit)
        self.boost_pressed.connect(self._on_boost_hotkey)
        boost_ok = self._apply_boost_hotkey(self.store.settings.boost_hotkey)
        self._hotkeys_ok = main_ok and boost_ok
        self._setup_tray()
        self.headphone_page.reload()
        self.timer.start(500)

    def _setup_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(make_icon(), self)
        menu = QMenu()
        toggle = QAction("Auto-EQ aktiv", menu, checkable=True)
        toggle.setChecked(self.engine.enabled)
        toggle.triggered.connect(self.apps_page.enable_toggle.setChecked)
        self.apps_page.enable_toggle.toggled.connect(toggle.setChecked)
        boost = QAction("Schritte lauter", menu, checkable=True)
        boost.setChecked(self.engine.boost)
        boost.triggered.connect(self.apps_page.boost_toggle.setChecked)
        self.apps_page.boost_toggle.toggled.connect(boost.setChecked)
        self.pin_menu = QMenu("Profil festhalten", menu)
        self.pin_menu.aboutToShow.connect(self._fill_pin_menu)
        show = QAction("Fenster öffnen", menu)
        show.triggered.connect(self.show_window)
        quit_action = QAction("Beenden", menu)
        quit_action.triggered.connect(self.quit)
        menu.addAction(toggle)
        menu.addAction(boost)
        menu.addMenu(self.pin_menu)
        menu.addSeparator()
        menu.addAction(show)
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.show_window() if reason == QSystemTrayIcon.DoubleClick else None)
        self.tray.show()

    def _on_hotkey(self) -> None:
        self.apps_page.enable_toggle.toggle()
        self._announce("Auto-EQ an" if self.engine.enabled else "Auto-EQ aus")

    def _on_boost_hotkey(self) -> None:
        self.apps_page.boost_toggle.toggle()
        self._announce("Schritte lauter: an" if self.engine.boost else "Schritte lauter: aus")

    def _fill_pin_menu(self) -> None:
        self.pin_menu.clear()
        current = self.engine.pinned_profile or "Automatisch"
        for name in ("Automatisch", *self.store.profiles):
            action = self.pin_menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(name == current)
            action.triggered.connect(lambda _checked, n=name: self.apps_page.pin_combo.setCurrentText(n))

    def _announce(self, text: str) -> None:
        if self.tray:  # ohne Ton: ein Ton ginge selbst durch den EQ
            self.tray.showMessage("EQ-Auto", text, QSystemTrayIcon.Information, 1500)

    def _apply_hotkey(self, text: str) -> bool:
        if self.listener is None:
            return True
        try:
            return self.listener.start(text)
        except ValueError:
            return False

    def _apply_boost_hotkey(self, text: str) -> bool:
        if self.boost_listener is None:
            return True
        try:
            return self.boost_listener.start(text)
        except ValueError:
            return False

    def _apply_autostart(self, on: bool) -> None:
        set_autostart(on, autostart_command())

    def _run_checks(self):
        return run_checks(self.engine.apo_dir, default_output(), apo_device_guids(),
                          self.engine.correction_source, self._hotkeys_ok)

    def _profiles_changed(self) -> None:
        self.apps_page.rebuild()
        self.settings_page.refresh_profiles()

    def _tick(self) -> None:
        try:
            status = self.engine.tick()
        except Exception as err:  # die Oberflaeche darf nie wegen eines Tick-Fehlers sterben
            status = Status(None, None, self.engine.correction_source, f"Interner Fehler: {err}", None)
        self.apply_status(status)

    def apply_status(self, status: Status) -> None:
        self.banner.setText(status.error or status.warning or "")
        self.banner.setVisible(bool(status.error or status.warning))
        self.banner.setProperty("kind", "error" if status.error else "warn")
        self.banner.style().unpolish(self.banner)
        self.banner.style().polish(self.banner)
        self.apps_page.apply_status(status)
        if self.tray:
            self.tray.setToolTip(f"EQ-Auto · {self.apps_page.status_label.text()}")

    def show_window(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit(self) -> None:
        self._quitting = True
        self.engine.shutdown()
        getattr(self.engine.detect, "stop", lambda: None)()
        for listener in (self.listener, self.boost_listener):
            if listener:
                listener.stop()
        if self.tray:
            self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event) -> None:
        if self.tray and self.tray.isVisible() and not self._quitting:
            self.hide()
            event.ignore()
        else:
            event.accept()


def main() -> int:
    if sys.platform == "win32":  # eigene Kennung, sonst zeigt die Taskleiste das Python-Icon
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EQ-Auto.App")
    app = QApplication(sys.argv)
    app.setWindowIcon(make_icon())
    guard = InstanceGuard("EQ-Auto-single-instance")
    if not guard.is_primary:  # laeuft schon: das erste Fenster wurde benachrichtigt
        return 0
    theme.ensure_arrow()
    app.setStyleSheet(theme.STYLESHEET)
    app.setQuitOnLastWindowClosed(False)
    appdata = Path(os.environ.get("APPDATA", str(Path.home()))) / "EQ-Auto"
    store = Store(appdata / "config.json")
    store.load()
    detector = BackgroundDetector(check=lambda: device_warning(default_output(), apo_device_guids()))
    detector.start()
    engine = Engine(store, apo_dir(), detect=detector, device_check=detector.warning)
    window = MainWindow(engine, store, cache_dir=appdata / "cache")
    guard.activated.connect(window.show_window)
    if "--minimized" not in sys.argv:
        window.show()
    return app.exec()
