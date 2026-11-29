"""Pruefungen rund um Equalizer APO und das Ausgabegeraet (fuer den Hinweis und die Seite "Pruefung")."""
import tempfile
from dataclasses import dataclass
from pathlib import Path

HANDS_FREE_WORDS = ("hands-free", "handsfree", "freisprech")


@dataclass(frozen=True)
class Device:
    guid: str  # kleingeschrieben, mit Klammern, so wie Equalizer APO sie in der Registry fuehrt
    name: str


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def endpoint_guid(endpoint_id: str) -> str:
    return endpoint_id.rsplit(".", 1)[-1].lower()


def default_output() -> Device | None:
    """Standard-Ausgabegeraet von Windows (None, wenn es sich nicht lesen laesst)."""
    try:
        from pycaw.pycaw import AudioUtilities

        endpoint_id = AudioUtilities.GetDeviceEnumerator().GetDefaultAudioEndpoint(0, 1).GetId()
        name = next((d.FriendlyName for d in AudioUtilities.GetAllDevices() if d.id == endpoint_id), endpoint_id)
        return Device(endpoint_guid(endpoint_id), name)
    except Exception:
        return None


def apo_device_guids() -> set[str] | None:
    """Geraete, fuer die Equalizer APO eingerichtet ist (None, wenn es nicht installiert ist)."""
    import winreg

    try:
        flags = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EqualizerAPO\Child APOs", 0, flags) as key:
            guids, index = set(), 0
            while True:
                try:
                    guids.add(winreg.EnumKey(key, index).lower())
                    index += 1
                except OSError:
                    return guids
    except OSError:
        return None


def _is_hands_free(device: Device) -> bool:
    return any(word in device.name.lower() for word in HANDS_FREE_WORDS)


def device_warning(device: Device | None, enabled: set[str] | None) -> str | None:
    if device is None or enabled is None:
        return None
    if device.guid not in enabled:
        return (f"Der Ton läuft über „{device.name}“. Equalizer APO ist dafür nicht aktiviert, "
                "der EQ wirkt dort nicht.")
    if _is_hands_free(device):
        return ("Windows nutzt den Freisprechmodus des Kopfhörers. Der Klang ist dadurch schlechter. "
                "Schalte ihn in den Windows-Soundeinstellungen aus.")
    return None


def can_write(folder: Path) -> bool:
    try:
        with tempfile.NamedTemporaryFile(dir=folder, prefix="eq-auto-check-"):
            return True
    except OSError:
        return False


def run_checks(apo_dir: Path, device: Device | None, enabled: set[str] | None,
               correction_source: str, hotkeys_ok: bool) -> list[Check]:
    installed = apo_dir.is_dir()
    config = apo_dir / "config.txt"
    included = installed and config.is_file() and "Include: eq-auto.txt" in config.read_text(encoding="utf-8", errors="ignore")
    if device is None:
        on_device = Check("EQ wirkt auf dem Ausgabegerät", False, "Das Standard-Ausgabegerät konnte nicht gelesen werden.")
    elif enabled is None:
        on_device = Check("EQ wirkt auf dem Ausgabegerät", False,
                          "Equalizer APO ist für kein Gerät eingerichtet. Starte den Configurator und hake dein Gerät an.")
    elif device.guid in enabled:
        on_device = Check("EQ wirkt auf dem Ausgabegerät", True, f"Eingerichtet für „{device.name}“.")
    else:
        on_device = Check("EQ wirkt auf dem Ausgabegerät", False,
                          f"Der Ton läuft über „{device.name}“. Hake es im Configurator von Equalizer APO an.")
    hands_free = device is not None and _is_hands_free(device)
    return [
        Check("Equalizer APO installiert", installed,
              f"Gefunden: {apo_dir}" if installed else "Nicht gefunden. Installiere Equalizer APO und starte EQ-Auto neu."),
        Check("Schreibrechte", installed and can_write(apo_dir),
              "EQ-Auto darf in den Config-Ordner schreiben."
              if installed and can_write(apo_dir) else "Keine Schreibrechte auf den Config-Ordner von Equalizer APO."),
        Check("Eingebunden", bool(included),
              "config.txt bindet eq-auto.txt ein." if included else "config.txt enthält die Zeile „Include: eq-auto.txt“ noch nicht. EQ-Auto trägt sie beim Start ein."),
        on_device,
        Check("Kein Freisprechmodus", not hands_free,
              "Der Kopfhörer läuft im normalen Musikmodus." if not hands_free else "Der Freisprechmodus ist aktiv. Schalte ihn in den Windows-Soundeinstellungen aus."),
        Check("Korrektur geladen", correction_source != "none",
              {"online": "Aktuelle Korrektur von AutoEQ.", "cache": "Gespeicherte Kopie (offline).",
               "none": "Keine Korrektur geladen. Prüfe die Internetverbindung und lade auf der Seite Kopfhörer neu."}[correction_source]),
        Check("Hotkeys", hotkeys_ok,
              "Beide Hotkeys sind registriert." if hotkeys_ok else "Ein Hotkey ist belegt oder ungültig. Wähle in den Einstellungen eine andere Kombination."),
    ]
