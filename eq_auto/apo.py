import math
import os
import tempfile
from pathlib import Path

import numpy as np

from eq_auto.models import Band

INCLUDE_LINE = "Include: {}"
DEFAULT_APO_DIR = Path(r"C:\Program Files\EqualizerAPO\config")


def _registry_install_path() -> str | None:
    import winreg

    try:
        flags = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EqualizerAPO", 0, flags) as key:
            return winreg.QueryValueEx(key, "InstallPath")[0]
    except OSError:
        return None


def apo_config_dir(reader=_registry_install_path) -> Path:
    path = reader()
    return Path(path) / "config" if path else DEFAULT_APO_DIR


def _coefficients(band: Band, fs: int):
    """Biquad nach dem RBJ Audio-EQ-Cookbook: (b0, b1, b2, a0, a1, a2)."""
    a = 10 ** (band.gain / 40)
    w0 = 2 * math.pi * band.fc / fs
    cos, alpha = math.cos(w0), math.sin(w0) / (2 * band.q)
    if band.kind == "PK":
        return (1 + alpha * a, -2 * cos, 1 - alpha * a,
                1 + alpha / a, -2 * cos, 1 - alpha / a)
    t = 2 * math.sqrt(a) * alpha
    if band.kind == "LSC":
        return (a * ((a + 1) - (a - 1) * cos + t),
                2 * a * ((a - 1) - (a + 1) * cos),
                a * ((a + 1) - (a - 1) * cos - t),
                (a + 1) + (a - 1) * cos + t,
                -2 * ((a - 1) + (a + 1) * cos),
                (a + 1) + (a - 1) * cos - t)
    return (a * ((a + 1) + (a - 1) * cos + t),
            -2 * a * ((a - 1) + (a + 1) * cos),
            a * ((a + 1) + (a - 1) * cos - t),
            (a + 1) - (a - 1) * cos + t,
            2 * ((a - 1) - (a + 1) * cos),
            (a + 1) - (a - 1) * cos - t)


def response_db(bands: list[Band], freqs: np.ndarray, fs: int = 48000) -> np.ndarray:
    z1 = np.exp(-2j * np.pi * np.asarray(freqs, dtype=float) / fs)
    total = np.zeros(len(z1))
    for band in bands:
        b0, b1, b2, a0, a1, a2 = _coefficients(band, fs)
        h = (b0 + b1 * z1 + b2 * z1**2) / (a0 + a1 * z1 + a2 * z1**2)
        total += 20 * np.log10(np.abs(h))
    return total


def compute_preamp(bands: list[Band], fs: int = 48000) -> float:
    peak = response_db(bands, np.geomspace(20, 20000, 2048), fs).max()
    if peak <= 1e-3:
        return 0.0
    return -math.ceil(peak * 10) / 10  # auf 0,1 dB abgerundet, damit die Ausgabe exakt stimmt


def level_db(bands: list[Band], fs: int = 48000) -> float:
    """Mittlerer Pegel unter rosa Rauschen (gleiche Energie je Oktave) in dB, Naeherung fuer die Lautheit."""
    power = 10 ** (response_db(bands, np.geomspace(50, 12000, 512), fs) / 10)
    return float(10 * np.log10(power.mean()))


def render_config(bands: list[Band], preamp: float) -> str:
    lines = [f"Preamp: {preamp:.1f} dB"]
    for i, b in enumerate(bands, 1):
        lines.append(f"Filter {i}: ON {b.kind} Fc {b.fc:g} Hz Gain {b.gain:.1f} dB Q {b.q:.2f}")
    return "\n".join(lines) + "\n"


def write_atomic(path: Path, text: str) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def ensure_include(config_txt: Path, name: str = "eq-auto.txt") -> bool:
    line = INCLUDE_LINE.format(name)
    text = config_txt.read_text(encoding="utf-8")
    if line in text.splitlines():
        return False
    sep = "" if text.endswith("\n") or not text else "\n"
    config_txt.write_text(text + sep + line + "\n", encoding="utf-8")
    return True
