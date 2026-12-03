"""Physical tissue spacing and the independent local displacement scale, in metres."""

from math import isfinite
from typing import NamedTuple

DISPLACEMENT_VERSION = "local_clearance_v1"


class Lengths(NamedTuple):
    clearance: float
    movement: float

    @classmethod
    def from_extent(cls, metres: float) -> "Lengths":
        if not isfinite(metres) or metres <= 0:
            raise ValueError("Guide normalization requires a positive finite length.")
        return cls(min(0.0001, metres * 1e-5), metres * 0.005)
