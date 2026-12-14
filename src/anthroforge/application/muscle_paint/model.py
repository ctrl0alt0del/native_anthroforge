"""Immutable inputs shared by both authoring clients and fitting workers."""

from dataclasses import dataclass, field
from math import isfinite
from uuid import uuid4


def identity():
    return str(uuid4())


@dataclass(frozen=True)
class Stroke:
    mode: str
    points: tuple
    normals: tuple
    widths: tuple
    width: float
    separate: bool = False
    clearance: float = 0.0
    root: int = -1
    flow: tuple = ()
    sheet: int = 0
    stations: tuple = ()
    regions: tuple = field(default=(), repr=False, compare=False)


@dataclass(frozen=True)
class Draft:
    name: str
    layer: str
    asset: str
    id: str = field(default_factory=identity)
    strokes: tuple[Stroke, ...] = ()
    support: tuple = ()
    membrane: str = ""
    generated: tuple = ()
    findings: tuple = ()
    revision: int = 0
    fitted: int = -1
    ribbon: object = field(default=None, compare=False, repr=False)


@dataclass(frozen=True)
class Options:
    count: int | None = None
    tolerance: float = 0.001
    angle: float = 10.0

    def __post_init__(self):
        if self.count is not None and (type(self.count) is not int or self.count < 2):
            raise ValueError("Choose Auto or a whole Membrane count of at least 2 Fibers.")
        if not isfinite(self.tolerance) or self.tolerance <= 0 or not 0 < self.angle <= 90:
            raise ValueError("Use a positive distance and an angle above 0 and up to 90 degrees.")
