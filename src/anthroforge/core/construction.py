"""Editable geometric definitions, independent of evaluated meshes and presentation."""

from dataclasses import dataclass, field
from math import isfinite
from uuid import uuid4

from .construction_values import integer as integer
from .construction_values import validate_range as validate_range
from .curve_engines import (
    BezierSettings,
    GeodesicSettings,
    PathSettings,
    PolylineSettings,
    RoutingSettings,
)
from .entities import IDENTITY, validate_matrix
from .guide_landmarks import GuideLandmark
from .hooks import HookBinding, validate_bindings, validate_follow
from .mirroring import SymmetricHalf
from .objects import ConstructionObject
from .parametric import ParametricSettings
from .results import ControlResult


def identity() -> str:
    return str(uuid4())


def finite(values: tuple[float, ...], count: int) -> None:
    if len(values) != count or not all(map(isfinite, values)):
        raise ValueError(f"Expected {count} finite values.")


@dataclass(frozen=True, slots=True)
class CurvePoint:
    position: tuple[float, ...] = (0.0, 0.0, 0.0)
    left: tuple[float, ...] = (-0.1, 0.0, 0.0)
    right: tuple[float, ...] = (0.1, 0.0, 0.0)
    left_mode: str = "AUTO"
    right_mode: str = "AUTO"
    radius: float = 1.0
    tilt: float = 0.0
    id: str = field(default_factory=identity)
    junction: str = ""
    stacking_fixed: bool = False
    protected_crease: bool = False
    clearance: float = 0.0
    guide: GuideLandmark | None = None

    def __post_init__(self) -> None:
        for value in (self.position, self.left, self.right):
            finite(value, 3)
        modes = ("AUTO", "ALIGNED", "FREE", "VECTOR")
        if self.left_mode not in modes or self.right_mode not in modes:
            raise ValueError("Unknown Bézier handle mode.")
        if not isfinite(self.clearance):
            raise ValueError("Clearance must be finite.")
        if not isfinite(self.radius) or self.radius < 0 or not isfinite(self.tilt):
            raise ValueError("Curve radius must be nonnegative and radius/tilt finite.")
        if type(self.stacking_fixed) is not bool or type(self.protected_crease) is not bool:
            raise ValueError("Curve point protection flags must be Boolean.")


@dataclass(frozen=True, slots=True)
class Curve(ConstructionObject):
    points: tuple[CurvePoint, ...]
    name: str = field(default="Curve", kw_only=True)
    closed: bool = False
    start: float | None = None
    span: float | None = None
    engine_settings: PathSettings = field(default_factory=BezierSettings)
    paint_boundary: bool = field(default=False, kw_only=True)
    parametric_definition: ParametricSettings | None = None
    symmetric: SymmetricHalf | None = None

    @property
    def engine(self) -> str:
        return self.engine_settings.kind

    @property
    def path_closed(self) -> bool:
        """Engine input topology; symmetric expansion closes the complete source afterward."""
        return self.closed and self.symmetric is None

    @property
    def resolution(self) -> int:
        if isinstance(self.engine_settings, ParametricSettings):
            return (
                self.engine_settings.bezier_resolution
                if self.engine_settings.interpolation == "BEZIER"
                else 1
            )
        return (
            self.engine_settings.resolution
            if isinstance(self.engine_settings, BezierSettings)
            else 1
        )

    def __post_init__(self) -> None:
        ConstructionObject.__post_init__(self)
        if len(self.points) < 2 or len({p.id for p in self.points}) != len(self.points):
            raise ValueError("A curve needs at least two distinct control points.")
        config = self.engine_settings
        count = config.resolution if isinstance(config, ParametricSettings) else len(self.points)
        if self.closed and count < 3:
            raise ValueError("A closed curve needs at least three authored points.")
        if not isinstance(
            self.engine_settings,
            (BezierSettings, PolylineSettings, RoutingSettings, ParametricSettings, GeodesicSettings),
        ):
            raise ValueError("Curve requires typed path engine settings.")
        validate_curve_frame(self)


def validate_curve_frame(curve: Curve) -> None:
    validate_matrix(curve.matrix)
    validate_range(curve.start, curve.span)
    if curve.symmetric and not curve.closed:
        raise ValueError("A symmetric half-path is a complete closed curve.")


@dataclass(frozen=True, slots=True)
class Primitive:
    """A graph SCP's construction source: its baked .afgraph asset. Milestone 3 removed the
    curve-built kinds (BODY, LOFT, SEGMENT_CHAIN) and imported meshes (IMPORTED)."""

    kind: str
    source: str = ""

    def __post_init__(self) -> None:
        if self.kind != "GRAPH":
            raise ValueError(f"Unknown SCP construction {self.kind!r}; SCPs are graph SCPs.")
        if not self.source:
            raise ValueError("Graph construction requires a source asset.")


@dataclass(frozen=True, slots=True)
class Control:
    """A hook (specification_052 §6): a transform that moves the elements it binds. The record
    keeps its transitional name until the project format changes (stage E); milestone 3 removed
    the lattice cages and SCP deformer bindings it also carried."""

    name: str
    kind: str = "HOOK"
    id: str = field(default_factory=identity)
    follow: str = ""
    # A hook following a graph control (specification_052 §6): its key text; follow is the SCP.
    follow_part: str = ""
    owners: tuple[str, ...] = ()
    matrix: tuple[float, ...] = IDENTITY
    generation: int = 0
    result: ControlResult = field(default_factory=ControlResult)
    # The elements it moves, and its overall effect.
    bindings: tuple[HookBinding, ...] = ()
    strength: float = 1.0
    enabled: bool = True

    def __post_init__(self) -> None:
        validate_matrix(self.matrix)
        if self.kind != "HOOK" or not self.name.strip():
            raise ValueError("Invalid hook.")
        validate_bindings(self.bindings, self.kind, self.strength)
        validate_follow(self.follow, self.follow_part, self.kind)
