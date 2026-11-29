from eq_auto.health import Device, device_warning, endpoint_guid, run_checks

G435 = Device("{153ba96f-2714-44e2-b4d0-b83e52334eef}", "Kopfhörer (G435 Bluetooth Gaming Headset)")


def make_apo(tmp_path, include=True):
    apo = tmp_path / "config"
    apo.mkdir()
    (apo / "config.txt").write_text("Include: eq-auto.txt\n" if include else "Preamp: 0 dB\n")
    return apo


def by_name(checks):
    return {c.name: c for c in checks}


def test_endpoint_guid_extracts_lowercase_guid():
    assert endpoint_guid("{0.0.0.00000000}.{153BA96F-2714-44E2-B4D0-B83E52334EEF}") == G435.guid


def test_device_warning_none_when_apo_is_enabled_for_the_device():
    assert device_warning(G435, {G435.guid}) is None


def test_device_warning_when_apo_is_not_enabled_for_the_device():
    text = device_warning(Device("{abc}", "Lautsprecher (Realtek)"), {G435.guid})
    assert "Lautsprecher (Realtek)" in text and "Equalizer APO" in text


def test_device_warning_for_hands_free_mode():
    hands_free = Device(G435.guid, "Headset (G435 Bluetooth Gaming Headset Hands-Free)")
    assert "Freisprechmodus" in device_warning(hands_free, {G435.guid})


def test_device_warning_stays_quiet_without_information():
    assert device_warning(None, {G435.guid}) is None
    assert device_warning(G435, None) is None  # Equalizer APO nicht installiert: eigene Meldung


def test_run_checks_all_ok(tmp_path):
    checks = run_checks(make_apo(tmp_path), G435, {G435.guid}, "online", True)
    assert all(c.ok for c in checks), [c for c in checks if not c.ok]


def test_run_checks_reports_missing_install(tmp_path):
    checks = by_name(run_checks(tmp_path / "gibt-es-nicht", G435, None, "online", True))
    assert not checks["Equalizer APO installiert"].ok
    assert not checks["Schreibrechte"].ok


def test_run_checks_flags_missing_include_and_correction(tmp_path):
    checks = by_name(run_checks(make_apo(tmp_path, include=False), G435, {G435.guid}, "none", False))
    assert not checks["Eingebunden"].ok
    assert not checks["Korrektur geladen"].ok
    assert not checks["Hotkeys"].ok


def test_run_checks_flags_device_without_apo(tmp_path):
    checks = by_name(run_checks(make_apo(tmp_path), Device("{abc}", "Lautsprecher"), {G435.guid}, "online", True))
    assert not checks["EQ wirkt auf dem Ausgabegerät"].ok
