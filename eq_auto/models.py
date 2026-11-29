from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Band:
    kind: Literal["PK", "LSC", "HSC"]
    fc: float
    gain: float
    q: float


@dataclass
class AppRule:
    exe: str
    profile: str
    priority: int
    category: str


@dataclass
class Settings:
    hotkey: str = "Ctrl+Alt+E"
    boost_hotkey: str = "Ctrl+Alt+F"  # Schritte-Modus an/aus
    default_profile: str = "Neutral"
    stable_seconds: float = 3.0
    autostart: bool = False
    volume_db: float = 0.0  # Lautstaerke-Anpassung auf den sicheren Pegel, -12..+12 dB
    match_levels: bool = True  # alle Profile gleich laut (nur absenken, nie anheben)
