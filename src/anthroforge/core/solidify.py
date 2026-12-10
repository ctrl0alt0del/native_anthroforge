"""Settings for thickening an open sheet into a closed volume (`af_solidify`).

Skeletal volumes thicken open bone sheets with it. Until 0.5.2 the same settings were an
authored SCP property (`SCP.thickness`); graph SCPs have no thickness.
"""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class SolidifySettings:
    enabled: bool = True
    thickness: float = 0.01
    offset: float = -1.0
    rim: bool = True
    rim_only: bool = False
    even: bool = False
    high_quality_normals: bool = False
    flip: bool = False
    clamp: float = 0.0
    angle_clamp: bool = False
    weights: tuple[float, ...] = ()
    invert: bool = False
    minimum: float = 0.0

    def __post_init__(self) -> None:
        values = (self.thickness, self.offset, self.clamp, self.minimum, *self.weights)
        if not all(map(isfinite, values)):
            raise ValueError("Solidify settings must be finite.")
        if not -1 <= self.offset <= 1 or not 0 <= self.clamp <= 2 or not 0 <= self.minimum <= 1:
            raise ValueError("Invalid Simple Solidify settings.")
        if any(not 0 <= w <= 1 for w in self.weights):
            raise ValueError("Solidify weights must be between zero and one.")
