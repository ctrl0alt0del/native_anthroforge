"""Graph SCP document (specification §8): everything one graph SCP file holds, by stage.

Later stages are optional: a file saved in Preparation has no graph, and one saved in Graph has no
shape. The working mesh stored is the mesh MCS ran on (after mirror half when it was applied); the
raw graph's correspondence and the built graph index it, so opening never rebuilds structure.
"""

import hashlib
import uuid
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.native.bone_graph import Rules
from anthroforge.native.bone_mesh import RepairSettings, Report
from anthroforge.native.skeleton import RawGraph

from .graph_preparation import ImportSettings, Mirror, SourceIdentity
from .graph_shape import RestSurface, SurfaceSettings

FORMAT = "anthroforge-graph-scp"
VERSION = (3, 0)  # Major, minor: readers reject any other major version.
# Version 3 (0.5.2): control values and the FK root are keyed by persistent control identity
# (core.graph_controls), and only edited controls are stored. Version 2 (0.5.0 update): handles
# slide along their branches; version 1 stored free rest moves.
LOCAL, FK = "local", "fk"  # Rotation modes (§6.1).


@dataclass(frozen=True)
class Placement:
    """A recommended position in an established space, not a constraint."""

    point: tuple[float, float, float]  # Metres.
    space: str  # The space's identity: the input content hash.
    name: str = ""  # Optional name of the space.


@dataclass(frozen=True)
class Identity:
    uuid: str  # Permanent.
    placement: Placement
    parent: str = ""  # Empty in 0.5.0.


@dataclass(frozen=True)
class Inputs:
    """The embedded source file, never modified, and how the bone was taken from it."""

    file_name: str  # Its suffix selects the importer.
    data: bytes
    sha256: str
    source: SourceIdentity
    settings: ImportSettings


@dataclass(frozen=True)
class Working:
    vertices: NDArray[Any]
    triangles: NDArray[Any]


@dataclass(frozen=True)
class PreparationState:
    repair: RepairSettings
    report: Report  # Repair changes and the check of the selected piece.
    target: int  # Working-resolution face target.
    reduction: Report | None  # None when the bone stayed open.
    working: Working | None  # The mesh MCS runs on; None until preparation passes.
    mirror: Mirror | None = None
    mirror_half: bool = False
    keep_percent: float | None = None

    @property
    def resolution(self) -> tuple[int | None, float | None]:
        return (self.target if self.keep_percent is None else None, self.keep_percent)


@dataclass(frozen=True)
class GraphState:
    raw: RawGraph
    threshold: float  # Detail level.
    rules: Rules  # Restore, delete and merge rules and slid handles.
    mirrored: bool
    fk_root: int | None  # None: the automatic root.
    built: dict[str, NDArray[Any]]  # BuiltGraph.arrays.
    twins: NDArray[Any] | None  # Control twins of a mirrored graph.


@dataclass(frozen=True)
class ShapeState:
    controls: NDArray[Any]  # One row of bone_skin.CONTROL_FIELDS per built control.
    rotation: str  # LOCAL or FK.
    surface: SurfaceSettings
    rest: RestSurface


@dataclass(frozen=True)
class GraphScp:
    identity: Identity
    inputs: Inputs
    preparation: PreparationState
    graph: GraphState | None = None
    shape: ShapeState | None = None


def content_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def new_identity(inputs: Inputs, vertices: Any) -> Identity:
    """A new permanent id placed at the bounding-box centre of the bone's vertices."""
    points = np.asarray(vertices, np.float64).reshape(-1, 3)
    low, high = points.min(axis=0), points.max(axis=0)
    centre = tuple(float(value) for value in (low + high) / 2)
    placement = Placement((centre[0], centre[1], centre[2]), inputs.sha256)
    return Identity(str(uuid.uuid4()), placement)


def working(vertices: Any, triangles: Any) -> Working:
    """Owned copies, so the document outlives the native mesh the arrays may borrow from."""
    points = np.array(vertices, np.float64).reshape(-1, 3)
    return Working(points, np.array(triangles, np.int64).reshape(-1, 3))
