from eq_auto.models import Band

TEMPLATES: dict[str, list[Band]] = {
    "Neutral": [],
    "Shooter": [Band("LSC", 100, 4.0, 0.7), Band("PK", 3000, 2.0, 1.0)],
    "Musik": [Band("LSC", 100, 2.0, 0.7), Band("HSC", 8000, 1.5, 0.7)],
    "Sprache": [Band("PK", 2500, 3.0, 1.0), Band("LSC", 120, -3.0, 0.7)],
    "Film": [Band("LSC", 80, 3.0, 0.7), Band("HSC", 8000, 1.0, 0.7)],
}


# Schritte-Modus: hebt den Mittenbereich, in dem Schritte und Stimmen liegen (zusaetzlich zum Profil).
FOOTSTEPS = [Band("PK", 2000, 3.0, 1.0), Band("PK", 3500, 3.0, 1.2)]

# Klangregler pro App: Art, Frequenz und Q der drei Baender (Bass, Mitten, Hoehen).
TONE = (("LSC", 100, 0.7), ("PK", 1000, 0.8), ("HSC", 8000, 0.7))


def tone_bands(bass: float, mid: float, treble: float) -> list[Band]:
    gains = (bass, mid, treble)
    return [Band(kind, fc, gain, q) for (kind, fc, q), gain in zip(TONE, gains) if gain]


def read_tone(bands: list[Band]) -> tuple[float, float, float]:
    gains = []
    for kind, fc, _ in TONE:
        gains.append(next((b.gain for b in bands if (b.kind, b.fc) == (kind, fc)), 0))
    return tuple(gains)


def compose(
    correction: list[Band], profile: list[Band], adjust: list[Band], bypass: bool = False
) -> list[Band]:
    if bypass:
        return []
    return [*correction, *profile, *adjust]
