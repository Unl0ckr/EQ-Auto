from eq_auto.models import Band
from eq_auto.profiles import TEMPLATES, compose, read_tone, tone_bands

CORRECTION = [Band("PK", 60, -8.8, 0.53)]
PROFILE = [Band("LSC", 100, 4.0, 0.7)]
ADJUST = [Band("PK", 1000, 1.0, 1.0)]


def test_shooter_has_bass_boost():
    assert Band("LSC", 100, 4.0, 0.7) in TEMPLATES["Shooter"]


def test_compose_order():
    assert compose(CORRECTION, PROFILE, ADJUST) == CORRECTION + PROFILE + ADJUST


def test_compose_bypass_is_empty():
    assert compose(CORRECTION, PROFILE, ADJUST, bypass=True) == []


def test_neutral_is_empty():
    assert TEMPLATES["Neutral"] == []


def test_tone_bands_skips_zero_gains():
    assert tone_bands(0, 0, 0) == []
    assert tone_bands(3, 0, -2) == [Band("LSC", 100, 3, 0.7), Band("HSC", 8000, -2, 0.7)]


def test_read_tone_roundtrip_and_ignores_other_bands():
    assert read_tone(tone_bands(2.5, -1, 4)) == (2.5, -1, 4)
    assert read_tone([Band("PK", 3000, 5.0, 1.0)]) == (0, 0, 0)
    assert read_tone([]) == (0, 0, 0)
