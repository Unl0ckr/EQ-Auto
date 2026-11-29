import re

import pytest
from PySide6.QtWidgets import QApplication

from eq_auto.engine import Engine, Status
from eq_auto.models import AppRule
from eq_auto.store import Store
from eq_auto.ui.apps_page import suggest_rule
from eq_auto.ui.app import MainWindow
from eq_auto.ui.theme import STYLESHEET


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def setup(qapp, tmp_path):
    apo = tmp_path / "apo"
    apo.mkdir()
    (apo / "config.txt").write_text("")
    store = Store(tmp_path / "config.json")
    store.load()
    store.rules["valorant.exe"] = AppRule("valorant.exe", "Shooter", 3, "Shooter")
    store.rules["spotify.exe"] = AppRule("spotify.exe", "Musik", 1, "Musik")
    sounding: dict[str, float] = {}
    engine = Engine(store, apo, detect=lambda: sounding)
    win = MainWindow(engine, store, live=False)  # ohne Tray, Hotkey, Timer und Netzwerk
    return win, engine, store, sounding, tmp_path


def test_apps_page_lists_one_row_per_rule(setup):
    win = setup[0]
    assert set(win.apps_page.rows) == {"valorant.exe", "spotify.exe"}


def test_changing_profile_combobox_updates_store_and_saves(setup):
    win, _, store, _, tmp_path = setup
    win.apps_page.rows["spotify.exe"].combo.setCurrentText("Film")
    assert store.rules["spotify.exe"].profile == "Film"
    again = Store(tmp_path / "config.json")
    again.load()
    assert again.rules["spotify.exe"].profile == "Film"


def test_running_app_row_is_marked(setup):
    win, engine, _, sounding, _ = setup
    sounding["valorant.exe"] = 0.5
    win.apply_status(engine.tick())
    rows = win.apps_page.rows
    assert rows["valorant.exe"].live_label.text() == "läuft gerade"
    assert rows["spotify.exe"].live_label.text() == ""


def test_toggle_enabled_sets_engine_flag(setup):
    win, engine, *_ = setup
    win.apps_page.enable_toggle.setChecked(False)
    assert engine.enabled is False
    win.apps_page.enable_toggle.setChecked(True)
    assert engine.enabled is True


def test_correction_toggle_sets_engine_bypass(setup):
    win, engine, *_ = setup
    win.apps_page.correction_toggle.setChecked(False)
    assert engine.bypass is True


def test_error_status_shows_banner(setup):
    win = setup[0]
    win.apply_status(Status(None, None, "none", "Equalizer APO wurde nicht gefunden.", None))
    assert not win.banner.isHidden()
    assert "Equalizer APO" in win.banner.text()
    win.apply_status(Status(None, None, "none", None, None))
    assert win.banner.isHidden()


def test_suggest_rule_uses_game_category():
    assert suggest_rule("Valorant.exe") == AppRule("valorant.exe", "Shooter", 3, "Shooter")
    assert suggest_rule("notepad.exe") == AppRule("notepad.exe", "Neutral", 1, "Sonstiges")


def test_min_font_size_is_12px():
    sizes = [int(n) for n in re.findall(r"font-size:\s*(\d+)px", STYLESHEET)]
    assert sizes and min(sizes) >= 12
