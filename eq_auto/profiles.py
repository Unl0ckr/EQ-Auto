from eq_auto.models import Band

TEMPLATES: dict[str, list[Band]] = {
    "Neutral": [],
    "Shooter": [Band("LSC", 100, 4.0, 0.7), Band("PK", 3000, 2.0, 1.0)],
    "Musik": [Band("LSC", 100, 2.0, 0.7), Band("HSC", 8000, 1.5, 0.7)],
    "Sprache": [Band("PK", 2500, 3.0, 1.0), Band("LSC", 120, -3.0, 0.7)],
    "Film": [Band("LSC", 80, 3.0, 0.7), Band("HSC", 8000, 1.0, 0.7)],
}


def compose(
    correction: list[Band], profile: list[Band], adjust: list[Band], bypass: bool = False
) -> list[Band]:
    if bypass:
        return []
    return [*correction, *profile, *adjust]
