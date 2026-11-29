from pathlib import Path

import numpy as np

from eq_auto.apo import (
    apo_config_dir,
    compute_preamp,
    ensure_include,
    render_config,
    response_db,
    write_atomic,
)
from eq_auto.models import Band

FREQS = np.geomspace(20, 20000, 2048)


def test_render_config_matches_apo_syntax():
    text = render_config([Band("PK", 1000, 3.0, 1.0)], -3.0)
    assert "Filter 1: ON PK Fc 1000 Hz Gain 3.0 dB Q 1.00" in text
    assert "Preamp: -3.0 dB" in text


def test_shelf_response_limits():
    # Low shelf +10 dB bei 105 Hz: tief ca. +10, hoch ca. 0.
    r = response_db([Band("LSC", 105, 10.0, 0.7)], np.array([20.0, 10000.0]))
    assert abs(r[0] - 10.0) < 0.5
    assert abs(r[1]) < 0.2


def test_preamp_single_band():
    assert abs(compute_preamp([Band("PK", 1000, 6.0, 1.0)]) - -6.0) < 0.1


def test_preamp_stacked_bands_never_clip():
    bands = [Band("PK", 100, 6.0, 1.0)] * 6
    pre = compute_preamp(bands)
    assert (response_db(bands, FREQS) + pre).max() <= 0.05


def test_preamp_flat_is_zero():
    assert compute_preamp([Band("PK", 500, -4.0, 1.0), Band("HSC", 8000, -3.0, 0.7)]) == 0.0


def test_write_atomic_replaces_whole_file(tmp_path):
    target = tmp_path / "eq-auto.txt"
    target.write_text("alt " * 1000)
    write_atomic(target, "neu\n")
    assert target.read_text() == "neu\n"
    assert [p.name for p in tmp_path.iterdir()] == ["eq-auto.txt"]


def test_ensure_include_is_idempotent(tmp_path):
    cfg = tmp_path / "config.txt"
    cfg.write_text("Preamp: 0 dB\n")
    assert ensure_include(cfg) is True
    assert ensure_include(cfg) is False
    assert cfg.read_text().count("Include: eq-auto.txt") == 1


def test_apo_config_dir_from_registry_value():
    assert apo_config_dir(lambda: r"D:\APO") == Path(r"D:\APO\config")


def test_apo_config_dir_falls_back_to_default():
    assert apo_config_dir(lambda: None) == Path(r"C:\Program Files\EqualizerAPO\config")
