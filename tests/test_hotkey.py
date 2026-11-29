import pytest

from eq_auto.hotkey import parse_hotkey


def test_parse_hotkey_ctrl_alt_e():
    # MOD_ALT=1, MOD_CONTROL=2; virtueller Tastencode von E = 0x45
    assert parse_hotkey("Ctrl+Alt+E") == (3, 0x45)


def test_parse_hotkey_function_key_and_shift():
    assert parse_hotkey("Ctrl+Shift+F5") == (2 | 4, 0x74)


def test_parse_hotkey_rejects_unknown_key():
    with pytest.raises(ValueError):
        parse_hotkey("Ctrl+Alt+Banane")


def test_parse_hotkey_requires_modifier_and_key():
    for bad in ("E", "Ctrl+Alt", ""):
        with pytest.raises(ValueError):
            parse_hotkey(bad)
