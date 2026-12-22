"""Surface-owned outlines and direction trees. Rail membranes remain readable."""

from dataclasses import dataclass, field, replace
from math import isfinite
from uuid import uuid4

from .attachment_pairs import AttachmentField
from .guide_landmarks import GuideLandmark
from .objects import ConstructionObject
from .surfaces import Surface, validate_layout


@dataclass(frozen=True, slots=True)
class Membrane(Surface):
    support_layer: str = "root"


@dataclass(frozen=True, slots=True)
class BoundaryPoint:
    hit: GuideLandmark
    manual: bool = True
    id: str = field(default_factory=lambda: str(uuid4()))


@dataclass(frozen=True, slots=True)
class Route:
    domain: str
    generation: str
    faces: tuple[int, ...]
    weights: tuple[tuple[float, float, float], ...]
    parameters: tuple[float, ...]

    def __post_init__(self):
        if not self.faces or min(self.faces) < 0 or len(self.parameters) != len(self.faces):
            raise ValueError("Incomplete Membrane route.")
        if len(self.weights) != len(self.faces) or not all(map(isfinite, self.parameters)):
            raise ValueError("Missing boundary attachment.")
        for row in self.weights:
            if len(row) != 3 or not all(map(isfinite, row)) or min(row) < -1e-6 or abs(sum(row)-1) > 1e-7:
                raise ValueError("Invalid boundary attachment.")


@dataclass(frozen=True, slots=True)
class Arrow:
    hits: tuple[GuideLandmark, ...]
    parents: tuple[int, ...]
    provider: str = "Manual"
    reversed: bool = False
    broken: tuple[int, ...] = ()
    id: str = field(default_factory=lambda: str(uuid4()))

    def __post_init__(self):
        if len(self.hits) < 2 or len(self.hits) != len(self.parents) or self.parents[0] != -1:
            raise ValueError("A direction needs a tail and a tip.")
        if any(not 0 <= p < i for i, p in enumerate(self.parents) if i) or self.parents.count(0) != 1:
            raise ValueError("Start the tree at a terminal and break cycles explicitly.")


@dataclass(frozen=True, slots=True)
class DirectMembrane(Membrane):
    kind: str = "PATCH"
    loops: tuple[tuple[BoundaryPoint, ...], ...] = ()
    routes: tuple[Route, ...] = ()
    clearance_mm: float = 0
    arrows: tuple[Arrow, ...] = ()
    face_selection: tuple[int, ...] = ()
    attachments: AttachmentField | None = None

    def __post_init__(self):
        ConstructionObject.__post_init__(self)
        validate_layout(self)
        if self.kind != "PATCH" or self.inputs or self.branches or self.mirrored_rows or not self.guide_interior:
            raise ValueError("Direct Membranes require an interior and their own boundary.")
        if not self.loops or any(len(row) < 3 for row in self.loops) or not isfinite(self.clearance_mm):
            raise ValueError("Each loop needs three points and clearance must be finite.")
        if self.routes and len(self.routes) != len(self.loops):
            raise ValueError("Incomplete Membrane routes.")
        if len(set(self.keys())) != len(self.keys()) or any(h.layer != self.support_layer for h in self.hits()):
            raise ValueError("Membrane points must be distinct and share one checkpoint.")

    def keys(self):
        points = tuple(p.id for row in self.loops for p in row)
        nodes = tuple(f"{a.id}/{i}" for a in self.arrows for i in range(len(a.hits)))
        return ("", *points, *nodes)

    def hits(self):
        return (self.guide_interior, *(p.hit for row in self.loops for p in row),
                *(h for a in self.arrows for h in a.hits))

    def rebound(self, hits):
        values = iter(hits)
        seed = next(values)
        loops = tuple(tuple(replace(p, hit=next(values)) for p in row) for row in self.loops)
        arrows = tuple(replace(a, hits=tuple(next(values) for _ in a.hits)) for a in self.arrows)
        return replace(self, loops=loops, arrows=arrows, guide_interior=seed, support_layer=seed.layer, routes=())
