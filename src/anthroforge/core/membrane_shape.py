"""Immutable, source-independent placement and shape on a Direct Membrane."""

from dataclasses import dataclass
from math import isfinite

Vector = tuple[float, float, float]


@dataclass(frozen=True, slots=True)
class Placement:
    binding: str
    faces: tuple[int, ...]
    delta: tuple[Vector, ...]
    rays: tuple[Vector, ...] = ()
    version: int = 1

    def __post_init__(self) -> None:
        if self.version != 1 or not self.binding or not self.faces:
            raise ValueError("Missing or unsupported placement binding.")
        if any(type(i) is not int or i < 0 for i in self.faces):
            raise ValueError("Invalid placement triangle index.")
        for vectors in (self.delta, self.rays or self.delta):
            if len(vectors) != len(self.faces):
                raise ValueError("One placement vector is required per vertex.")
            if any(len(row) != 3 or not all(map(isfinite, row)) for row in vectors):
                raise ValueError("Expected finite three-dimensional vectors.")
        if any(abs(sum(v*v for v in ray) - 1) > 1e-6 for ray in self.rays):
            raise ValueError("Inflation directions must have unit length.")


@dataclass(frozen=True, slots=True)
class Band:
    center: float
    width: float
    strength: float = 0

    def __post_init__(self) -> None:
        if not 0 <= self.center <= 1 or not 0 < self.width <= 1 or not -1 <= self.strength <= 1:
            raise ValueError("Invalid regional band position, width or strength.")


@dataclass(frozen=True, slots=True)
class Morphology:
    gain: float = 1
    fullness: float = 0
    length: float = 1
    peak: float = 0
    definition: float = 0
    bands: tuple[Band, ...] = ()

    def __post_init__(self) -> None:
        if not 0 <= self.gain <= 2 or not 0.5 <= self.length <= 1.5:
            raise ValueError("Invalid gain or length.")
        if not -1 <= self.fullness <= 1 or not -1 <= self.peak <= 1:
            raise ValueError("Invalid fullness or peak.")
        if not 0 <= self.definition <= 1:
            raise ValueError("Definition must be between zero and one.")


@dataclass(frozen=True, slots=True)
class NeutralProfile:
    binding: str
    law: str
    amount: float
    thickness: tuple[float, ...]
    station: tuple[float, ...]
    version: int = 1

    def __post_init__(self) -> None:
        valid = self.binding and self.law and 0 < self.amount < float("inf")
        if self.version != 1 or not valid:
            raise ValueError("Missing or unsupported inflation reference.")
        if not self.thickness or len(self.thickness) != len(self.station):
            raise ValueError("Missing neutral thickness samples.")
        if any(not isfinite(v) or v < 0 for v in self.thickness):
            raise ValueError("Expected finite nonnegative heights.")
        if any(not 0 <= v <= 1 for v in self.station):
            raise ValueError("Invalid longitudinal coordinate.")
