import pytest

from eq_auto.autoeq import load_correction, parse_parametric
from eq_auto.models import Band

SAMPLE = """Preamp: -7.1 dB
Filter 1: ON LSC Fc 105 Hz Gain 10.1 dB Q 0.70
Filter 2: ON PK Fc 60 Hz Gain -8.8 dB Q 0.53
"""


def offline(url):
    raise OSError("kein Netz")


def test_parse_real_g435_file():
    assert parse_parametric(SAMPLE) == [Band("LSC", 105, 10.1, 0.70), Band("PK", 60, -8.8, 0.53)]


def test_parse_skips_off_filters():
    text = SAMPLE + "Filter 3: OFF PK Fc 1000 Hz Gain 3.0 dB Q 1.00\n"
    assert len(parse_parametric(text)) == 2


def test_parse_rejects_garbled_filter_line():
    with pytest.raises(ValueError):
        parse_parametric("Filter 1: ON PK Fc kaputt\n")


def test_load_correction_offline_uses_cache(tmp_path):
    cache = tmp_path / "g435.txt"
    cache.write_text(SAMPLE)
    bands, source = load_correction("http://x", cache, fetch=offline)
    assert source == "cache"
    assert bands[0] == Band("LSC", 105, 10.1, 0.70)


def test_load_correction_offline_without_cache_is_flat(tmp_path):
    assert load_correction("http://x", tmp_path / "g435.txt", fetch=offline) == ([], "none")


def test_load_correction_online_writes_cache(tmp_path):
    cache = tmp_path / "sub" / "g435.txt"
    bands, source = load_correction("http://x", cache, fetch=lambda url: SAMPLE)
    assert source == "online"
    assert len(bands) == 2
    assert cache.read_text() == SAMPLE
