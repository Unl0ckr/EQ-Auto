import json

from eq_auto.models import AppRule, Band
from eq_auto.profiles import TEMPLATES
from eq_auto.store import Store, export_profile, import_profile


def make(tmp_path):
    s = Store(tmp_path / "config.json")
    s.load()
    return s


def test_store_roundtrip(tmp_path):
    s = make(tmp_path)
    s.rules["valorant.exe"] = AppRule("valorant.exe", "Shooter", 3, "Shooter")
    s.profiles["Eigen"] = [Band("PK", 1000, 2.0, 1.0)]
    s.settings.hotkey = "Ctrl+Alt+F"
    s.settings.volume_db = 4.5
    s.save()
    t = make(tmp_path)
    assert t.settings.volume_db == 4.5
    assert t.rules == s.rules
    assert t.profiles["Eigen"] == [Band("PK", 1000, 2.0, 1.0)]
    assert t.settings.hotkey == "Ctrl+Alt+F"


def test_first_load_has_templates_and_g435(tmp_path):
    s = make(tmp_path)
    assert set(TEMPLATES) <= set(s.profiles)
    assert "G435" in s.headphones[0]["name"]
    assert "G435" in s.headphones[0]["autoeq_url"]
    assert s.active_headphone == 0
    assert s.settings.hotkey == "Ctrl+Alt+E"


def test_export_import_roundtrip(tmp_path):
    s = make(tmp_path)
    export_profile(s, "Shooter", tmp_path / "shooter.json")
    s.profiles.pop("Shooter")
    assert import_profile(s, tmp_path / "shooter.json") == "Shooter"
    assert s.profiles["Shooter"] == TEMPLATES["Shooter"]


def test_import_name_clash_adds_suffix(tmp_path):
    s = make(tmp_path)
    export_profile(s, "Shooter", tmp_path / "shooter.json")
    assert import_profile(s, tmp_path / "shooter.json") == "Shooter (2)"
    assert import_profile(s, tmp_path / "shooter.json") == "Shooter (3)"
    assert s.profiles["Shooter"] == TEMPLATES["Shooter"]


def test_corrupt_json_falls_back_to_defaults_and_keeps_backup(tmp_path):
    (tmp_path / "config.json").write_text("{kaputt")
    s = make(tmp_path)
    assert set(TEMPLATES) <= set(s.profiles)
    assert (tmp_path / "config.json.bak").read_text() == "{kaputt"


def test_unknown_keys_do_not_reset_config(tmp_path):
    s = make(tmp_path)
    s.rules["valorant.exe"] = AppRule("valorant.exe", "Shooter", 3, "Shooter")
    s.save()
    path = tmp_path / "config.json"
    data = json.loads(path.read_text())
    data["settings"]["zukunft"] = 1
    data["rules"]["valorant.exe"]["neu"] = 2
    path.write_text(json.dumps(data))
    t = make(tmp_path)
    assert t.rules["valorant.exe"].profile == "Shooter"
    assert not (tmp_path / "config.json.bak").exists()
