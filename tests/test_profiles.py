from eq_auto.models import Band
from eq_auto.profiles import TEMPLATES, compose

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
