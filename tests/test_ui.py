import re

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from eq_auto.apo import compute_preamp
from eq_auto.engine import Engine, Status
from eq_auto.models import AppRule, Band
from eq_auto.profiles import TEMPLATES, compose
from eq_auto.store import Store
from eq_auto.ui.apps_page import suggest_rule
from eq_auto.ui.app import MainWindow
from eq_auto.ui.theme import STYLESHEET
from eq_auto.ui.widgets import Switch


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


def test_volume_slider_updates_settings_and_saves(setup):
    win, _, store, _, tmp_path = setup
    win.apps_page.volume_slider.setValue(7)  # Schritte von 0,5 dB
    assert store.settings.volume_db == 3.5
    again = Store(tmp_path / "config.json")
    again.load()
    assert again.settings.volume_db == 3.5


def test_volume_warning_only_above_safe_level(setup):
    page = setup[0].apps_page
    page.volume_slider.setValue(4)
    assert not page.volume_warning.isHidden()
    page.volume_slider.setValue(-4)
    assert page.volume_warning.isHidden()


def test_match_button_cancels_the_preamp_cut(setup):
    win, engine, store, _, _ = setup
    correction = [Band("PK", 1000, 3.0, 1.0)]
    engine.set_correction(correction, "online")
    win.apps_page.match_button.click()
    expected = compute_preamp(compose(correction, TEMPLATES["Shooter"], []))
    assert abs(store.settings.volume_db + expected) <= 0.25


def test_unknown_sounding_app_is_added_with_suggested_profile(setup):
    win, engine, store, sounding, _ = setup
    sounding.update({"discord.exe": 0.3, "eq-auto.exe": 0.3})
    win.apply_status(engine.tick())
    assert store.rules["discord.exe"].profile == "Sprache"
    assert store.rules["discord.exe"].priority == 2
    assert "discord.exe" in win.apps_page.rows
    assert "eq-auto.exe" not in store.rules  # das eigene Programm zählt nicht


def test_empty_state_shows_only_without_apps(setup):
    win, _, store, _, _ = setup
    assert win.apps_page.empty_state.isHidden()
    store.rules.clear()
    win.apps_page.rebuild()
    assert not win.apps_page.empty_state.isHidden()


def test_switch_toggles_on_space_key(qapp):
    switch = Switch("Test")
    QTest.keyClick(switch, Qt.Key_Space)
    assert switch.isChecked()
    QTest.keyClick(switch, Qt.Key_Space)
    assert not switch.isChecked()


def test_suggest_rule_uses_game_category():
    assert suggest_rule("Valorant.exe") == AppRule("valorant.exe", "Shooter", 3, "Shooter")
    assert suggest_rule("notepad.exe") == AppRule("notepad.exe", "Neutral", 1, "Sonstiges")


def test_min_font_size_is_12px():
    sizes = [int(n) for n in re.findall(r"font-size:\s*(\d+)px", STYLESHEET)]
    assert sizes and min(sizes) >= 12
