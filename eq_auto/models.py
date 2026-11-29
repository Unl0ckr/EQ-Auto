from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Band:
    kind: Literal["PK", "LSC", "HSC"]
    fc: float
    gain: float
    q: float
