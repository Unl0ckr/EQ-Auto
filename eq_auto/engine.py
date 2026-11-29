import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from eq_auto.apo import compute_preamp, ensure_include, level_db, render_config, write_atomic

MATCH_FLOOR_DB = -6.0
from eq_auto.detector import Switcher, pick_rule, sounding_apps
from eq_auto.models import Band
from eq_auto.profiles import FOOTSTEPS, compose
from eq_auto.store import Store


@dataclass
class Status:
    active_app: str | None
    profile: str | None
    correction: Literal["online", "cache", "none"]
    error: str | None
    last_change: float | None
    warning: str | None = None  # Hinweis, z. B. der EQ wirkt auf dem aktuellen Ausgabegeraet nicht


def _describe(err: OSError, apo_dir: Path) -> str:
    if isinstance(err, FileNotFoundError):
        return f"Equalizer APO wurde nicht gefunden ({apo_dir}). Bitte zuerst installieren."
    if isinstance(err, PermissionError):
        return f"Keine Schreibrechte auf den Equalizer-APO-Ordner ({apo_dir})."
    return f"Equalizer APO konnte nicht geschrieben werden: {err}"


class Engine:
    def __init__(self, store: Store, apo_dir: Path, detect=sounding_apps, clock=time.monotonic,
                 device_check=lambda: None):
        self.store = store
        self.apo_dir = Path(apo_dir)
        self.detect = detect
        self.device_check = device_check
        self.clock = clock
        self.enabled = True
        self.bypass = False
        self.boost = False  # "Schritte lauter"
        self.pinned_profile: str | None = None  # festgehaltenes Profil, None = automatisch
        self.sounding: dict[str, float] = {}
        self._correction: list[Band] = []
        self._levels: dict[tuple, float] = {}
        self._source = "none"
        self._switcher = Switcher(store.settings.stable_seconds, clock)
        self._last_text: str | None = None
        self._last_change: float | None = None
        self._include_ok = False
        self._error: str | None = None
        self._try_include()

    def _try_include(self) -> None:
        try:
            ensure_include(self.apo_dir / "config.txt")
        except OSError as err:
            self._error = _describe(err, self.apo_dir)
        else:
            self._include_ok, self._error = True, None

    @property
    def correction(self) -> list[Band]:
        return list(self._correction)

    @property
    def correction_source(self) -> str:
        return self._source

    def _net_level(self, bands: list[Band]) -> float:
        """Lautheit nach dem Schutz-Preamp. Ergebnisse werden gemerkt, weil jeder Tick sie braucht."""
        key = tuple(bands)
        if key not in self._levels:
            if len(self._levels) > 256:
                self._levels.clear()
            self._levels[key] = level_db(bands) + compute_preamp(bands)
        return self._levels[key]

    def level_offset(self, bands: list[Band]) -> float:
        """Senkt lautere Profile auf den Pegel des leisesten Profils (0 bis -6 dB, nie eine Anhebung)."""
        if not self.store.settings.match_levels or not bands:
            return 0.0
        profiles = list(self.store.profiles.values()) or [[]]
        target = min(self._net_level(compose(self._correction, p, [])) for p in profiles)
        return max(MATCH_FLOOR_DB, min(0.0, target - self._net_level(bands)))

    def shutdown(self) -> None:
        """Beim Beenden: flachen EQ schreiben, damit nichts haengen bleibt."""
        try:
            write_atomic(self.apo_dir / "eq-auto.txt", render_config([], 0.0))
        except OSError:
            pass  # APO fehlt oder ist nicht beschreibbar: nichts zu raeumen

    def set_correction(self, bands: list[Band], source: str) -> None:
        self._correction, self._source = list(bands), source

    def tick(self) -> Status:
        settings = self.store.settings
        self._switcher.stable_seconds = settings.stable_seconds
        self.sounding = self.detect()
        current = self._switcher.update(pick_rule(self.sounding, self.store.rules, settings.default_profile))
        exe, profile = current if current else ("*", settings.default_profile)
        if self.pinned_profile:
            profile = self.pinned_profile
        bands = []
        if self.enabled:
            bands = compose(
                self._correction,
                self.store.profiles.get(profile, []),
                self.store.adjust.get(exe, []) + (FOOTSTEPS if self.boost else []),
                self.bypass,
            )
        # Die Lautstaerke-Anpassung gilt nur, solange der EQ wirkt (aus/Vergleich = flach, 0 dB).
        preamp = compute_preamp(bands) + self.level_offset(bands) + settings.volume_db if bands else 0.0
        text = render_config(bands, preamp)
        if not self._include_ok:
            self._try_include()
        if self._include_ok and text != self._last_text:
            try:
                write_atomic(self.apo_dir / "eq-auto.txt", text)
            except OSError as err:
                self._error = _describe(err, self.apo_dir)
            else:
                self._last_text, self._last_change, self._error = text, self.clock(), None
        return Status(
            exe if exe != "*" else None, profile, self._source, self._error, self._last_change,
            self.device_check(),
        )
