import winreg

from eq_auto.autostart import RUN_KEY, set_autostart

NAME = "EQ-Auto-Test"


def read_value():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, NAME)[0]
    except FileNotFoundError:
        return None


def test_autostart_set_and_clear():
    try:
        set_autostart(True, r"C:\Test\EQ-Auto.exe", name=NAME)
        assert read_value() == r"C:\Test\EQ-Auto.exe"
        set_autostart(False, r"C:\Test\EQ-Auto.exe", name=NAME)
        assert read_value() is None
        set_autostart(False, r"C:\Test\EQ-Auto.exe", name=NAME)  # zweimal ausschalten ist ok
    finally:
        set_autostart(False, "", name=NAME)
