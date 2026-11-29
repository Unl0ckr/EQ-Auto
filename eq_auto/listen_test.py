"""Hoerprobe: Rauschen im Wechsel ohne (1 Piepton) und mit (2 Pieptoene) Korrektur."""
import io
import wave

import numpy as np

FS = 48000
NOISE_SECONDS = 6.0
NOISE_LEVEL = 0.05  # leise, etwa -26 dBFS
ROUNDS = 3


def _pink(samples: int, rng: np.random.Generator) -> np.ndarray:
    spectrum = np.fft.rfft(rng.standard_normal(samples))
    bins = np.arange(len(spectrum))
    bins[0] = 1
    noise = np.fft.irfft(spectrum / np.sqrt(bins), samples)
    noise /= np.sqrt((noise**2).mean())
    ramp = np.minimum(1, np.minimum(np.arange(samples), samples - np.arange(samples)) / (0.02 * FS))
    return noise * ramp * NOISE_LEVEL


def _beep() -> np.ndarray:
    t = np.arange(int(0.25 * FS)) / FS
    return 0.15 * np.sin(2 * np.pi * 1000 * t) * np.hanning(len(t))


def build_wav() -> tuple[bytes, list[tuple[float, bool]], float]:
    """(WAV-Bytes, Zeitplan [(Sekunden ab Start, mit Korrektur)], Dauer in Sekunden)."""
    rng = np.random.default_rng(1)
    parts, schedule, elapsed = [], [], 0.0
    for with_eq, beeps in [(False, 1), (True, 2)] * ROUNDS:
        schedule.append((elapsed, with_eq))
        segment = []
        for _ in range(beeps):
            segment += [_beep(), np.zeros(int(0.25 * FS))]
        segment += [np.zeros(int(0.3 * FS)), _pink(int(NOISE_SECONDS * FS), rng), np.zeros(int(0.3 * FS))]
        segment = np.concatenate(segment)
        parts.append(segment)
        elapsed += len(segment) / FS
    pcm = (np.concatenate(parts) * 32767).astype(np.int16)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FS)
        w.writeframes(pcm.tobytes())
    return buffer.getvalue(), schedule, elapsed
