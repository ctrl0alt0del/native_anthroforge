"""Anatomical bindings extend the same curve contract consumed by construction."""

from dataclasses import dataclass

from .construction import Curve
from .entities import Attachment
from .fiber_support_policy import FiberSupportPolicy
from .guide_landmarks import GuideLandmark
from .surface_references import CapturedSurface, SurfaceReference


@dataclass(frozen=True, slots=True)
class FiberEdit:
    baseline: str
    candidates: tuple[SurfaceReference, ...]
    rebind: tuple[str, ...] = ()
    shape: bool = True
    offsets: tuple[str, ...] = ()
    frozen_baseline: bool = False


@dataclass(frozen=True, slots=True)
class FiberBinding:
    point: str
    target: str
    attachment: Attachment | None = None
    capture_scope: str = "CURRENT_PARENT"
    role: str = "SCP_GEOMETRY"
    material_asset: str = ""
    instance: str = ""
    guide: GuideLandmark | None = None
    """On a guide layer, the captured position as a landmark that survives remeshing (A9)."""

    def __post_init__(self) -> None:
        SurfaceReference(self.target, self.role)
        if not self.point or not self.target:
            raise ValueError("Fiber binding requires an authored point and anatomical target.")
        if self.attachment is not None and not self.attachment.binding:
            raise ValueError("A captured fiber attachment requires its surface binding.")
        if self.capture_scope not in ("CURRENT_PARENT", "ANY_PARENT"):
            raise ValueError("Invalid fiber capture scope.")

    @property
    def reference(self) -> SurfaceReference:
        return SurfaceReference(self.target, self.role, self.instance)

    @property
    def capture(self) -> CapturedSurface:
        return CapturedSurface(self.reference, self.material_asset)


@dataclass(frozen=True, slots=True)
class AttachedCurve(Curve):
    bindings: tuple[FiberBinding, ...] = ()
    attachment_asset: str = ""
    supports: tuple[CapturedSurface, ...] = ()
    edit: FiberEdit | None = None
    support_policy: FiberSupportPolicy = FiberSupportPolicy()

    def __post_init__(self) -> None:
        Curve.__post_init__(self)
        if self.engine == "PARAMETRIC":
            raise ValueError("Fibers use an independent Bézier copy of a Parametric path in 0.3.")
        keys = [binding.point for binding in self.bindings]
        if len(keys) != len(set(keys)) or set(keys) - {point.id for point in self.points}:
            raise ValueError("Fiber bindings require unique authored point identities.")
        if self.closed and not keys:
            raise ValueError("A closed fiber requires at least one anatomical binding.")
        endpoints = {self.points[0].id, self.points[-1].id}
        if not self.closed and not endpoints.issubset(keys):
            raise ValueError("An open fiber requires both endpoint bindings.")


@dataclass(frozen=True, slots=True)
class Fiber(Curve):
    """An independent geodesic with a material witness for every authored control."""

    def __post_init__(self) -> None:
        Curve.__post_init__(self)
        if self.engine != "GEODESIC" or any(p.guide is None for p in self.points):
            raise ValueError("A Fiber requires a guided geodesic at every control.")
        if len({p.guide.layer for p in self.points}) != 1:
            raise ValueError("A Fiber must belong to one guide layer.")
