import numpy as np

from eq_auto import engine as engine_module
from eq_auto.apo import compute_preamp, level_db, response_db
from eq_auto.autoeq import parse_parametric
from eq_auto.engine import Engine
from eq_auto.models import AppRule, Band
from eq_auto.store import Store

SOUNDING = {"valorant.exe": 0.5}


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


def make(tmp_path, sounding=SOUNDING, with_apo=True):
    apo = tmp_path / "apo"
    if with_apo:
        apo.mkdir()
        (apo / "config.txt").write_text("Preamp: 0 dB\n")
    store = Store(tmp_path / "config.json")
    store.load()
    store.rules["valorant.exe"] = AppRule("valorant.exe", "Shooter", 3, "Shooter")
    return Engine(store, apo, detect=lambda: sounding, clock=Clock()), apo


def test_tick_writes_profile_when_app_sounds(tmp_path):
    eng, apo = make(tmp_path)
    status = eng.tick()
    assert "Filter 1: ON LSC Fc 100 Hz Gain 4.0 dB Q 0.70" in (apo / "eq-auto.txt").read_text()
    assert (status.active_app, status.profile, status.error) == ("valorant.exe", "Shooter", None)
    assert "Include: eq-auto.txt" in (apo / "config.txt").read_text()


def test_tick_no_rewrite_when_unchanged(tmp_path, monkeypatch):
    eng, _ = make(tmp_path)
    writes = []
    real = engine_module.write_atomic
    monkeypatch.setattr(engine_module, "write_atomic", lambda p, t: (writes.append(p), real(p, t)))
    eng.tick()
    eng.tick()
    assert len(writes) == 1


def test_disabled_writes_flat_config(tmp_path):
    eng, apo = make(tmp_path)
    eng.enabled = False
    eng.tick()
    assert (apo / "eq-auto.txt").read_text() == "Preamp: 0.0 dB\n"


def test_bypass_removes_correction_and_profile(tmp_path):
    eng, apo = make(tmp_path)
    eng.set_correction([Band("PK", 60, -8.8, 0.53)], "online")
    eng.bypass = True
    eng.tick()
    assert "Filter" not in (apo / "eq-auto.txt").read_text()


def test_missing_apo_dir_sets_error_not_exception(tmp_path):
    eng, _ = make(tmp_path, with_apo=False)
    status = eng.tick()
    assert status.error and "Equalizer APO" in status.error


def test_preamp_in_written_config_prevents_clipping(tmp_path):
    eng, apo = make(tmp_path)
    eng.set_correction([Band("LSC", 105, 10.1, 0.70)], "online")
    eng.tick()
    text = (apo / "eq-auto.txt").read_text()
    bands = parse_parametric(text)
    preamp = float(text.splitlines()[0].split()[1])
    assert preamp == round(compute_preamp(bands), 1)
    assert (response_db(bands, np.geomspace(20, 20000, 2048)) + preamp).max() <= 0.05


def test_volume_offset_is_added_to_preamp(tmp_path):
    eng, apo = make(tmp_path)
    eng.set_correction([Band("LSC", 105, 10.1, 0.70)], "online")
    eng.store.settings.volume_db = 3.0
    eng.store.settings.match_levels = False
    eng.tick()
    text = (apo / "eq-auto.txt").read_text()
    assert float(text.splitlines()[0].split()[1]) == round(compute_preamp(parse_parametric(text)) + 3.0, 1)


def test_volume_offset_ignored_when_eq_is_off(tmp_path):
    eng, apo = make(tmp_path)
    eng.store.settings.volume_db = 6.0
    eng.enabled = False
    eng.tick()
    assert (apo / "eq-auto.txt").read_text() == "Preamp: 0.0 dB\n"


def test_shutdown_writes_flat_config(tmp_path):
    eng, apo = make(tmp_path)
    eng.tick()
    assert "Filter" in (apo / "eq-auto.txt").read_text()
    eng.shutdown()
    assert (apo / "eq-auto.txt").read_text() == "Preamp: 0.0 dB\n"


def test_shutdown_without_apo_dir_does_not_raise(tmp_path):
    eng, _ = make(tmp_path, with_apo=False)
    eng.shutdown()


def test_tick_exposes_sounding_apps(tmp_path):
    eng, _ = make(tmp_path)
    eng.tick()
    assert eng.sounding == SOUNDING


def _net_level(bands, preamp=None):
    return level_db(bands) + (compute_preamp(bands) if preamp is None else preamp)


def test_profiles_are_matched_in_level(tmp_path):
    eng, apo = make(tmp_path)
    correction = [Band("PK", 1000, 2.0, 1.0)]
    eng.set_correction(correction, "online")
    eng.tick()
    text = (apo / "eq-auto.txt").read_text()
    written = float(text.splitlines()[0].split()[1])
    target = min(_net_level(correction + bands) for bands in eng.store.profiles.values())
    assert abs(_net_level(parse_parametric(text), written) - target) <= 0.2


def test_level_matching_only_lowers_never_adds_gain(tmp_path):
    eng, apo = make(tmp_path)
    eng.set_correction([Band("PK", 1000, 2.0, 1.0)], "online")
    eng.tick()
    text = (apo / "eq-auto.txt").read_text()
    written = float(text.splitlines()[0].split()[1])
    assert written <= compute_preamp(parse_parametric(text)) + 0.05


def test_level_matching_can_be_switched_off(tmp_path):
    eng, apo = make(tmp_path)
    eng.set_correction([Band("PK", 1000, 2.0, 1.0)], "online")
    eng.store.settings.match_levels = False
    eng.tick()
    text = (apo / "eq-auto.txt").read_text()
    assert float(text.splitlines()[0].split()[1]) == round(compute_preamp(parse_parametric(text)), 1)


def test_footstep_mode_adds_mid_bands(tmp_path):
    eng, apo = make(tmp_path)
    eng.boost = True
    eng.tick()
    text = (apo / "eq-auto.txt").read_text()
    assert "Fc 2000 Hz Gain 3.0" in text and "Fc 3500 Hz Gain 3.0" in text


def test_footstep_mode_is_off_with_bypass(tmp_path):
    eng, apo = make(tmp_path)
    eng.boost, eng.bypass = True, True
    eng.tick()
    assert "Filter" not in (apo / "eq-auto.txt").read_text()


def test_pinned_profile_overrides_detection(tmp_path):
    eng, apo = make(tmp_path)  # Valorant tönt, Regel: Shooter
    eng.pinned_profile = "Musik"
    status = eng.tick()
    text = (apo / "eq-auto.txt").read_text()
    assert status.profile == "Musik"
    assert "Fc 8000 Hz Gain 1.5" in text and "Fc 3000 Hz Gain 2.0" not in text


def test_status_carries_device_warning(tmp_path):
    eng, _ = make(tmp_path)
    assert eng.tick().warning is None
    eng.device_check = lambda: "Der EQ wirkt auf diesem Gerät nicht."
    assert eng.tick().warning == "Der EQ wirkt auf diesem Gerät nicht."
