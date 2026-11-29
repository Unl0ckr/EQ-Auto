import json
from dataclasses import asdict, fields
from pathlib import Path

from eq_auto.apo import write_atomic
from eq_auto.models import AppRule, Band, Settings
from eq_auto.profiles import TEMPLATES

G435_URL = (
    "https://raw.githubusercontent.com/jaakkopasanen/AutoEq/master/results/Rtings/"
    "HMS%20II.3%20over-ear/Logitech%20G435%20LIGHTSPEED/"
    "Logitech%20G435%20LIGHTSPEED%20ParametricEQ.txt"
)


def _make(cls, data: dict):
    """Baut ein Objekt und ignoriert unbekannte Schluessel (Datei aus einer anderen Version)."""
    known = {f.name for f in fields(cls)}
    return cls(**{k: v for k, v in data.items() if k in known})


def _bands(rows) -> list[Band]:
    return [_make(Band, row) for row in rows]


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._reset()

    def _reset(self) -> None:
        self.rules: dict[str, AppRule] = {}
        self.profiles: dict[str, list[Band]] = {n: list(b) for n, b in TEMPLATES.items()}
        self.adjust: dict[str, list[Band]] = {}
        self.settings = Settings()
        self.headphones: list[dict] = [{"name": "Logitech G435 LIGHTSPEED", "autoeq_url": G435_URL}]
        self.active_headphone = 0

    def load(self) -> None:
        self._reset()
        try:
            raw = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return
        try:
            data = json.loads(raw)
            rules = {k: _make(AppRule, v) for k, v in data["rules"].items()}
            profiles = {k: _bands(v) for k, v in data["profiles"].items()}
            adjust = {k: _bands(v) for k, v in data["adjust"].items()}
            settings = _make(Settings, data["settings"])
            headphones = [dict(h, name=h["name"], autoeq_url=h["autoeq_url"]) for h in data["headphones"]]
            active = int(data["active_headphone"])
        except (ValueError, KeyError, TypeError, AttributeError):
            self.path.with_name(self.path.name + ".bak").write_text(raw, encoding="utf-8")
            self._reset()
            return
        self.rules, self.profiles, self.adjust = rules, profiles, adjust
        self.settings, self.headphones = settings, headphones
        self.active_headphone = active if 0 <= active < len(headphones) else 0

    def save(self) -> None:
        data = {
            "rules": {k: asdict(v) for k, v in self.rules.items()},
            "profiles": {k: [asdict(b) for b in v] for k, v in self.profiles.items()},
            "adjust": {k: [asdict(b) for b in v] for k, v in self.adjust.items()},
            "settings": asdict(self.settings),
            "headphones": self.headphones,
            "active_headphone": self.active_headphone,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(self.path, json.dumps(data, indent=2, ensure_ascii=False))


def export_profile(store: Store, name: str, path: Path) -> None:
    data = {"name": name, "bands": [asdict(b) for b in store.profiles[name]]}
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def import_profile(store: Store, path: Path) -> str:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    name, bands = str(data["name"]), _bands(data["bands"])
    final, n = name, 1
    while final in store.profiles:
        n += 1
        final = f"{name} ({n})"
    store.profiles[final] = bands
    return final
