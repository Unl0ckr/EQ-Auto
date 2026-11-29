import threading
import time

from eq_auto.models import AppRule


def merge_sessions(rows: list[tuple[str, float]]) -> dict[str, float]:
    merged: dict[str, float] = {}
    for exe, level in rows:
        key = exe.lower()
        merged[key] = max(level, merged.get(key, 0.0))
    return merged


def sounding_apps(threshold: float = 0.02) -> dict[str, float]:
    """Apps mit Ton auf dem Standard-Ausgabegeraet (Pegel ueber der Schwelle)."""
    from pycaw.pycaw import AudioUtilities, IAudioMeterInformation

    rows = []
    for session in AudioUtilities.GetAllSessions():
        try:
            if session.Process is None:
                continue
            meter = session._ctl.QueryInterface(IAudioMeterInformation)
            rows.append((session.Process.name(), meter.GetPeakValue()))
        except Exception:  # eine kaputte Sitzung darf die anderen nicht stoppen
            continue
    return {exe: level for exe, level in merge_sessions(rows).items() if level > threshold}


def exe_path(name: str) -> str | None:
    """Pfad der laufenden Programmdatei mit diesem Namen (None, wenn nicht auffindbar)."""
    import psutil

    for proc in psutil.process_iter(["name", "exe"]):
        if (proc.info["name"] or "").lower() == name.lower():
            return proc.info["exe"]
    return None


class BackgroundDetector:
    """Fragt die Audio-Sitzungen in einem eigenen Thread ab; die Oberflaeche liest nur das letzte Ergebnis."""

    def __init__(self, detect=sounding_apps, interval: float = 0.5, check=None, check_interval: float = 5.0):
        self._detect, self._interval = detect, interval
        self._check, self._check_interval = check, check_interval  # seltene Zusatzpruefung, z. B. Ausgabegeraet
        self._warning: str | None = None
        self._latest: dict[str, float] = {}
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def __call__(self) -> dict[str, float]:
        return dict(self._latest)

    def warning(self) -> str | None:
        return self._warning

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(2)

    def _run(self) -> None:
        try:
            import comtypes

            comtypes.CoInitialize()  # COM gilt pro Thread
        except Exception:
            pass
        last_check = float("-inf")
        while not self._stop.is_set():
            try:
                self._latest = self._detect()
            except Exception:  # shortcut: bei einem Fehler bleibt das letzte Ergebnis, der naechste Versuch folgt
                pass
            if self._check and time.monotonic() - last_check >= self._check_interval:
                last_check = time.monotonic()
                try:
                    self._warning = self._check()
                except Exception:
                    pass
            self._stop.wait(self._interval)


def pick_rule(
    sounding: dict[str, float], rules: dict[str, AppRule], default_profile: str
) -> tuple[str, str] | None:
    if not sounding:
        return None
    by_exe = {k.lower(): v for k, v in rules.items()}
    known = [(by_exe[exe].priority, level, exe) for exe, level in sounding.items() if exe in by_exe]
    if not known:
        return "*", default_profile
    _, _, exe = max(known)
    return exe, by_exe[exe].profile


class Switcher:
    def __init__(self, stable_seconds: float = 3.0, clock=time.monotonic):
        self.stable_seconds = stable_seconds
        self.clock = clock
        self.current: tuple[str, str] | None = None
        self._pending: tuple[tuple[str, str], float] | None = None

    def update(self, candidate: tuple[str, str] | None) -> tuple[str, str] | None:
        if candidate is None:
            self._pending = None
        elif self.current is None:
            self.current = candidate
        elif candidate == self.current:
            self._pending = None
        elif self._pending is None or self._pending[0] != candidate:
            self._pending = (candidate, self.clock())
        elif self.clock() - self._pending[1] >= self.stable_seconds:
            self.current, self._pending = candidate, None
        return self.current
