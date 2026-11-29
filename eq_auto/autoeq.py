import re
import urllib.request
from pathlib import Path

from eq_auto.apo import write_atomic
from eq_auto.models import Band

_FILTER = re.compile(
    r"^Filter\s+\d+:\s+(ON|OFF)\s+(PK|LSC|HSC)\s+Fc\s+([\d.]+)\s+Hz\s+Gain\s+(-?[\d.]+)\s+dB\s+Q\s+([\d.]+)\s*$"
)


def parse_parametric(text: str) -> list[Band]:
    bands = []
    for line in text.splitlines():
        if not line.startswith("Filter"):
            continue
        m = _FILTER.match(line)
        if not m:
            raise ValueError(f"Unbekannte Filterzeile: {line!r}")
        if m.group(1) == "ON":
            bands.append(Band(m.group(2), float(m.group(3)), float(m.group(4)), float(m.group(5))))
    return bands


def urllib_get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=5) as resp:
        return resp.read().decode("utf-8")


def load_correction(url: str, cache: Path, fetch=urllib_get) -> tuple[list[Band], str]:
    try:
        text = fetch(url)
        bands = parse_parametric(text)
    except (OSError, ValueError):
        pass
    else:
        cache.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(cache, text)
        return bands, "online"
    try:
        return parse_parametric(cache.read_text(encoding="utf-8")), "cache"
    except (OSError, ValueError):
        return [], "none"
