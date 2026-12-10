"""A portable point on one immutable SCP guide, in document material coordinates."""

from dataclasses import dataclass
from math import isfinite
from typing import Any


def physical_contributors(item: Any) -> frozenset[str]:
    witnesses = [getattr(item, "guide", None), getattr(item, "guide_interior", None)]
    if getattr(item, "engine", "") == "GEODESIC":
        witnesses.extend(point.guide for point in item.points)
    witnesses.extend(getattr(binding, "guide", None) for binding in getattr(item, "bindings", ()))
    return frozenset(owner for hit in witnesses if hit for owner in hit.contributors)


def bound_anatomy(binding: Any) -> frozenset[str]:
    """What a binding attaches to: its target, or on a guide layer the bones its landmark reads."""
    if getattr(binding, "role", "") != "GUIDE_LAYER":
        return frozenset({binding.target})
    guide = getattr(binding, "guide", None)
    return frozenset(guide.contributors) if guide else frozenset()


@dataclass(frozen=True, slots=True)
class GuideLandmark:
    asset: str
    corners: tuple[int, int, int]
    weights: tuple[float, float, float]
    position: tuple[float, float, float]
    contributors: tuple[str, ...] = ()
    guide_frame: tuple[float, ...] = ()
    layer: str = "root"
    construction_generation: str = ""
    indexed_domain: str = ""

    def __post_init__(self) -> None:
        if self.guide_frame and (len(self.guide_frame) != 16 or not all(map(isfinite, self.guide_frame))):
            raise ValueError("Invalid authored guiding surface frame.")
        if not self.asset or len(self.corners) != 3 or min(self.corners) < 0:
            raise ValueError("A guide landmark requires the accepted asset and triangle corners.")
        if len(self.weights) != 3 or abs(sum(self.weights) - 1) > 1e-8:
            raise ValueError("Invalid guide barycentric coordinates.")
        if not all(isfinite(v) and -1e-8 <= v <= 1 + 1e-8 for v in self.weights):
            raise ValueError("Guide landmark lies outside its face.")
        if len(self.position) != 3 or not all(map(isfinite, self.position)):
            raise ValueError("Invalid guide landmark position.")
