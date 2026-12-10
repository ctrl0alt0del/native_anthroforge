"""Immutable authored SCP records; mesh buffers have independent ownership."""

from dataclasses import dataclass, field
from math import isfinite
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from .fiber_presentation import FiberPresentation
from .image_presentation import ImagePresentation
from .inspection_views import CameraBookmark, Measurement
from .presentation import validate_categories
from .results import EvaluationResult
from .units import factor

if TYPE_CHECKING:
    from .construction import Primitive
    from .graph_construction import GraphConstruction
    from .joints import Joint

IDENTITY = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0)


@dataclass(frozen=True, slots=True)
class Attachment:
    """How a child follows its parent: a graph joint (`SCP.joint`) or the parent's origin, from
    the 28-double `binding` captured where the child stood. Points, curves and tissue goals that
    bind a surface keep their surface record in `binding` too. Surface anchors for SCPs (modes,
    locks, the rotation strategy, material domains) left in 0.5.2, milestone 3 stage D part 3."""

    follow_rotation: bool = True
    binding: tuple[float, ...] = ()
    parent_instance: str = ""

    def __post_init__(self) -> None:
        if self.binding and (len(self.binding) != 28 or not all(map(isfinite, self.binding))):
            raise ValueError("Invalid attachment binding.")


LEGACY_ATTACHMENT = (
    "parent_mode", "child_mode", "strategy", "face_lock", "vertex_lock", "material_asset",
    "material_domain",
)


def attachment_from(data: dict[str, Any]) -> Attachment:
    """An attachment read from a saved project, without the settings removed in 0.5.2."""
    kept = {k: v for k, v in data.items() if k not in LEGACY_ATTACHMENT}
    return Attachment(**dict(kept, binding=tuple(kept.get("binding", ()))))


@dataclass(frozen=True, slots=True)
class AttachmentReceipt:
    parent: str
    parent_matrix: tuple[float, ...]
    parent_offset: tuple[float, ...]
    parent_asset: str
    child_matrix: tuple[float, ...]
    child_offset: tuple[float, ...]
    settings: Attachment
    evaluator_version: int = 0
    effective: Attachment | None = None
    parent_reflection: tuple[float, ...] = ()


@dataclass(frozen=True, slots=True)
class SCP:
    name: str
    id: str = field(default_factory=lambda: str(uuid4()))
    parent: str = ""
    matrix: tuple[float, ...] = IDENTITY
    geometry_offset: tuple[float, ...] = (0.0, 0.0, 0.0)
    attachment: Attachment = field(default_factory=Attachment)
    color: str = "#72b8ad"
    update_mode: str = "INHERIT"
    generation: int = 0
    status: str = "ready"
    error: str = ""
    capture_parent_matrix: tuple[float, ...] = ()
    capture_parent_offset: tuple[float, ...] = (0.0, 0.0, 0.0)
    primitive: "Primitive | None" = None
    construction: "GraphConstruction | None" = None  # A graph SCP's authored work (0.5.2).
    joint: "Joint | None" = None  # Its graph-to-graph joint on a graph SCP parent (0.5.2).
    result: EvaluationResult = field(default_factory=EvaluationResult)
    result_generation: int = 0
    pose_revision: int = 0
    construction_revision: int = 0
    pose_receipt: AttachmentReceipt | None = None

    def __post_init__(self) -> None:
        if not self.id or not self.name.strip():
            raise ValueError("SCP identity and name must not be empty.")
        validate_matrix(self.matrix)
        if self.capture_parent_matrix:
            validate_matrix(self.capture_parent_matrix)
        if len(self.geometry_offset) != 3 or not all(map(isfinite, self.geometry_offset)):
            raise ValueError("Invalid geometry offset.")
        if self.update_mode not in ("INHERIT", "LIVE", "ON_RELEASE", "MANUAL"):
            raise ValueError("Invalid SCP update mode.")
        if self.construction is not None and getattr(self.primitive, "kind", "") != "GRAPH":
            raise ValueError("Only a graph SCP has a graph construction.")
        if self.joint is not None and self.construction is None:
            raise ValueError("Only a graph SCP has a graph joint.")


@dataclass(frozen=True, slots=True)
class Workspace:
    name: str = "Whole document"
    members: tuple[str, ...] = ()
    focused: bool = False
    hidden: tuple[str, ...] = ()
    unpickable: tuple[str, ...] = ()
    camera: tuple[float, ...] = (0.0, 0.0, 0.0, -20.0, 25.0, 0.0, 4.0)
    orthographic: bool = False
    handles: bool = True
    anchors: bool = True
    diagnostics: bool = True
    hidden_categories: tuple[str, ...] = ()
    unpickable_categories: tuple[str, ...] = ()
    display_units: str = "m"
    measurements: tuple[Measurement, ...] = ()
    bookmarks: tuple[CameraBookmark, ...] = ()
    reference_images: tuple[ImagePresentation, ...] = ()
    fibers: tuple[FiberPresentation, ...] = ()
    cursor: tuple[float, ...] = (0.0, 0.0, 0.0)
    mirror_display: str = "BOTH"
    skin_display: str = "AUTO"
    show_scp_guide: bool | None = None
    show_vcp_guide: bool | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Workspace name must not be empty.")
        factor(self.display_units)
        validate_display(self.mirror_display, self.skin_display)
        if any(flag is not None and type(flag) is not bool for flag in (self.show_scp_guide, self.show_vcp_guide)):
            raise ValueError("Guide visibility requires a boolean.")
        validate_categories(self.hidden_categories)
        validate_categories(self.unpickable_categories)
        validate_presentations(self.reference_images, "Image")
        validate_presentations(self.fibers, "Fiber")
        if len(self.camera) != 7 or not all(map(isfinite, self.camera)) or self.camera[6] <= 0:
            raise ValueError("Invalid workspace camera.")
        if len(self.cursor) != 3 or not all(map(isfinite, self.cursor)):
            raise ValueError("Cursor needs three finite world coordinates.")


def validate_display(mirrors: str, skin: str) -> None:
    if mirrors not in ("BOTH", "SOURCE", "MIRROR"):
        raise ValueError("Mirror display must be BOTH, SOURCE or MIRROR.")
    if skin not in ("AUTO", "SCP_GUIDE", "ENVELOPE", "TOPOLOGY", "FINAL", "NONE"):
        raise ValueError("Unknown skin display stage.")


def validate_presentations(
    values: tuple[ImagePresentation, ...] | tuple[FiberPresentation, ...], name: str
) -> None:
    if len({v.target for v in values}) != len(values):
        raise ValueError(f"{name} appearance must have unique targets.")


def validate_matrix(matrix: tuple[float, ...]) -> None:
    if len(matrix) != 16 or not all(map(isfinite, matrix)):
        raise ValueError("Transform must have sixteen finite elements.")
    if matrix[12:] != (0.0, 0.0, 0.0, 1.0):
        raise ValueError("Transform must be affine.")
    a, b, c, d, e, f, g, h, i = (matrix[x] for x in (0, 1, 2, 4, 5, 6, 8, 9, 10))
    if abs(a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)) < 1e-30:
        raise ValueError("Transform scale must be nonzero.")


def descendants(entities: tuple[SCP, ...], entity_id: str) -> set[str]:
    children: dict[str, list[str]] = {}
    for item in entities:
        children.setdefault(item.parent, []).append(item.id)
    result, pending = set(), [entity_id]
    while pending:
        current = pending.pop()
        if current in result:
            raise ValueError("Cyclic SCP hierarchy.")
        result.add(current)
        pending.extend(children.get(current, ()))
    return result


def validate_tree(entities: tuple[SCP, ...]) -> None:
    ids = {item.id for item in entities}
    roots = [item.id for item in entities if not item.parent]
    if len(ids) != len(entities):
        raise ValueError("Duplicate SCP identity.")
    if entities and (len(roots) != 1 or descendants(entities, roots[0]) != ids):
        raise ValueError("SCPs must form one connected tree with exactly one root.")
    if any(item.parent and item.parent not in ids for item in entities):
        raise ValueError("Missing SCP parent.")
