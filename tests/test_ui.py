import re
import uuid

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from eq_auto.apo import compute_preamp
from eq_auto.engine import Engine, Status
from eq_auto.health import Check
from eq_auto.models import AppRule, Band
from eq_auto.profiles import TEMPLATES, compose
from eq_auto.store import Store
from eq_auto.ui import apps_page as apps_page_module
from eq_auto.ui.apps_page import suggest_rule
from eq_auto.ui.check_page import CheckPage
from eq_auto.ui import headphone_page as headphone_module
from eq_auto.ui.headphone_page import HeadphonePage
from eq_auto.ui.instance import InstanceGuard
from eq_auto.ui.profiles_page import ProfilesPage
from eq_auto.ui.app import MainWindow, autostart_command
from eq_auto.ui.theme import STYLESHEET
from eq_auto.ui.widgets import GLYPHS, Switch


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


def test_dot_display_glyphs_are_5x7_and_volume_shows_its_value(setup):
    assert all(len(g.split()) == 7 and all(len(r) == 5 for r in g.split()) for g in GLYPHS.values())
    page = setup[0].apps_page
    page.volume_slider.setValue(7)
    assert page.volume_dots.text() == "+3.5"
    page.volume_slider.setValue(0)
    assert page.volume_dots.text() == "0"


def test_volume_number_fits_beside_the_label_at_minimum_width(setup):
    win = setup[0]
    win.resize(win.minimumWidth(), 700)
    win.show()
    page = win.apps_page
    page.volume_slider.setValue(-24)
    QApplication.processEvents()
    assert page.volume_dots.geometry().right() < page.volume_label.geometry().left()
    win.hide()


def test_match_button_cancels_the_preamp_cut(setup):
    win, engine, store, _, _ = setup
    correction = [Band("PK", 1000, 3.0, 1.0)]
    engine.set_correction(correction, "online")
    win.apps_page.match_button.click()
    bands = compose(correction, TEMPLATES["Shooter"], [])
    expected = compute_preamp(bands) + engine.level_offset(bands)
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


def test_suggest_rule_game_in_launcher_folder_gets_priority_3():
    path = r"C:\Games\Steam\steamapps\common\Foo\foo.exe"
    assert suggest_rule("foo.exe", path=path) == AppRule("foo.exe", "Neutral", 3, "Spiel")
    assert suggest_rule("valorant.exe", path=path).category == "Shooter"  # die Liste hat Vorrang


def test_new_game_in_launcher_folder_is_added_with_hint(setup, monkeypatch):
    win, engine, store, sounding, _ = setup
    monkeypatch.setattr(apps_page_module, "exe_path", lambda exe: r"C:\Games\Steam\steamapps\common\Foo\foo.exe")
    sounding["foo.exe"] = 0.4
    win.apply_status(engine.tick())
    assert store.rules["foo.exe"] == AppRule("foo.exe", "Neutral", 3, "Spiel")
    assert "Profil wählen" in win.apps_page.rows["foo.exe"].sub_label.text()
    win.apps_page.rows["foo.exe"].combo.setCurrentText("Shooter")
    assert "Profil wählen" not in win.apps_page.rows["foo.exe"].sub_label.text()


class FakeTray:
    def __init__(self):
        self.messages = []

    def showMessage(self, title, text, *args):
        self.messages.append(text)

    def isVisible(self):
        return True

    def hide(self):
        pass


def test_hotkey_press_toggles_and_announces(setup):
    win, engine, *_ = setup
    win.tray = FakeTray()
    win._on_hotkey()
    assert engine.enabled is False and "aus" in win.tray.messages[-1]
    win._on_hotkey()
    assert engine.enabled is True and "an" in win.tray.messages[-1]


def test_quit_writes_flat_config(setup):
    win, engine, _, sounding, tmp_path = setup
    sounding["valorant.exe"] = 0.5
    engine.tick()
    assert "Filter" in (tmp_path / "apo" / "eq-auto.txt").read_text()
    win.quit()
    assert (tmp_path / "apo" / "eq-auto.txt").read_text() == "Preamp: 0.0 dB\n"


def test_second_instance_activates_the_first(qapp):
    name = f"eq-auto-test-{uuid.uuid4().hex}"
    first = InstanceGuard(name)
    assert first.is_primary
    seen = []
    first.activated.connect(lambda: seen.append(1))
    second = InstanceGuard(name)
    assert not second.is_primary
    QTest.qWait(300)
    assert seen == [1]


def test_headphone_page_shows_correction_source(setup):
    win, engine, store, _, tmp_path = setup
    page = HeadphonePage(engine, store, tmp_path / "cache")
    page._apply([], "none")
    assert page.chip.text() == "Keine Korrektur"
    assert page.chip.property("state") == "none"
    page._apply([Band("PK", 1000, 1.0, 1.0)], "cache")
    assert engine.correction_source == "cache"
    assert page.chip.property("state") == "cache"


def test_profile_table_edit_saves_and_rejects_garbage(setup):
    win, _, store, _, _ = setup
    page = ProfilesPage(store)
    page.list.setCurrentRow(list(store.profiles).index("Shooter"))
    page.table.item(0, 2).setText("5")
    assert store.profiles["Shooter"][0].gain == 5.0
    page.table.item(0, 2).setText("abc")
    assert store.profiles["Shooter"][0].gain == 5.0  # Müll wird zurückgesetzt
    assert "Ungültig" in page.hint.text()


def test_autostart_command_starts_minimized():
    assert "--minimized" in autostart_command()


def test_match_levels_switch_updates_settings(setup):
    win, _, store, *_ = setup
    assert win.settings_page.match_levels.isChecked()
    win.settings_page.match_levels.setChecked(False)
    assert store.settings.match_levels is False


def test_tone_slider_writes_adjust_for_selected_app_and_saves(setup):
    win, _, store, _, tmp_path = setup
    page = win.apps_page
    page.tone_sliders["bass"].setValue(6)  # Schritte von 0,5 dB
    assert store.adjust["valorant.exe"] == [Band("LSC", 100, 3.0, 0.7)]
    again = Store(tmp_path / "config.json")
    again.load()
    assert again.adjust["valorant.exe"] == [Band("LSC", 100, 3.0, 0.7)]
    page.tone_sliders["bass"].setValue(0)
    assert "valorant.exe" not in store.adjust


def test_tone_sliders_follow_the_selected_app(setup):
    page = setup[0].apps_page
    page.tone_sliders["treble"].setValue(-4)
    page._select("spotify.exe", manual=True)
    assert page.tone_sliders["treble"].value() == 0
    assert "Spotify" in page.tone_title.text()
    page._select("valorant.exe", manual=True)
    assert page.tone_sliders["treble"].value() == -4


def test_footstep_switch_sets_engine_flag(setup):
    win, engine, *_ = setup
    win.apps_page.boost_toggle.setChecked(True)
    assert engine.boost is True


def test_pin_combo_sets_and_clears_pinned_profile(setup):
    win, engine, *_ = setup
    win.apps_page.pin_combo.setCurrentText("Film")
    assert engine.pinned_profile == "Film"
    win.apps_page.apply_status(engine.tick())
    assert "Festgehalten" in win.apps_page.status_label.text()
    win.apps_page.pin_combo.setCurrentText("Automatisch")
    assert engine.pinned_profile is None


def test_boost_hotkey_toggles_and_announces(setup):
    win, engine, *_ = setup
    win.tray = FakeTray()
    win._on_boost_hotkey()
    assert engine.boost is True and "Schritte lauter: an" in win.tray.messages[-1]
    win._on_boost_hotkey()
    assert engine.boost is False and "Schritte lauter: aus" in win.tray.messages[-1]


def test_warning_shows_in_banner_with_warn_style(setup):
    win = setup[0]
    win.apply_status(Status(None, None, "none", None, None, "Der Ton läuft über Lautsprecher."))
    assert not win.banner.isHidden() and "Lautsprecher" in win.banner.text()
    assert win.banner.property("kind") == "warn"
    win.apply_status(Status(None, None, "none", "Fehler", None, "Warnung"))
    assert win.banner.text() == "Fehler" and win.banner.property("kind") == "error"


def test_check_page_lists_every_check(qapp):
    page = CheckPage(lambda: [Check("A", True, "in Ordnung"), Check("B", False, "kaputt")])
    page.refresh()
    assert len(page.rows) == 2
    assert [r.chip.property("state") for r in page.rows] == ["ok", "fail"]
    assert "kaputt" in page.rows[1].detail.text()


def test_listen_test_toggles_correction_and_restores(setup, monkeypatch):
    win, engine, store, _, tmp_path = setup
    calls = []
    monkeypatch.setattr(headphone_module.winsound, "PlaySound", lambda *args, **kwargs: None)
    page = HeadphonePage(
        engine, store, tmp_path / "cache", set_correction_on=calls.append,
        listen_plan=lambda: (b"", [(0.0, False), (0.05, True)], 0.1),
    )
    page.start_listen_test()
    assert not page.listen_button.isEnabled()
    QTest.qWait(500)
    assert calls == [False, True, True]  # aus, an, danach der ursprüngliche Zustand
    assert page.listen_button.isEnabled()
