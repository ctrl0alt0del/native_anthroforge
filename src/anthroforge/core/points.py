"""Construction points: free or on a guide layer, and the guide Anchors they define."""

from dataclasses import dataclass, field
from math import isfinite

from .entities import validate_matrix
from .guide_landmarks import GuideLandmark
from .objects import ConstructionObject


@dataclass(frozen=True, slots=True)
class Point(ConstructionObject):
    position: tuple[float, ...] = (0.0, 0.0, 0.0)
    guide: GuideLandmark | None = field(default=None, kw_only=True)

    def __post_init__(self) -> None:
        ConstructionObject.__post_init__(self)
        if len(self.position) != 3 or not all(map(isfinite, self.position)):
            raise ValueError("A point needs three finite coordinates.")


@dataclass(frozen=True, slots=True)
class Anchor(Point):
    source: str = field(kw_only=True)
    material_angle: float = 0.0
    resolved_frame: tuple[float, ...] = ()
    resolved_position: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        Point.__post_init__(self)
        if self.resolved_frame:
            validate_matrix(self.resolved_frame)
        if not isfinite(self.material_angle):
            raise ValueError("Invalid guide frame orientation.")
        if not self.source or self.guide is None:
            raise ValueError("An Anchor requires a defining guided Point.")
