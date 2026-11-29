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
