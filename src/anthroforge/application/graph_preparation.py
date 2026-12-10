"""Preparation stage of the graph SCP editor (specification §4.1–4.2): import a mesh file,
identify the bone by named object, group or connected piece, repair it with a report, reduce it
to the working resolution and fit its mirror plane. The imported source mesh is kept unmodified."""

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from anthroforge.core.bone_resolution import DEFAULT_PERCENT, face_target
from anthroforge.native import bone_mesh, bone_mirror
from anthroforge.native.bone_mesh import DEFAULT_REPAIR, RepairSettings, Report
from anthroforge.native.bone_mirror import Plane, Residual
from anthroforge.native.mesh import GeometryEngine, Mesh

WHOLE_FILE = ""  # Source kind when the file names no objects or groups.


@dataclass(frozen=True)
class Labels:
    """Named sources of a file: one label per face, indexing names."""

    kind: str  # "object", "group" or WHOLE_FILE.
    names: tuple[str, ...]
    faces: NDArray[Any]


@dataclass(frozen=True)
class SourceIdentity:
    """Which part of the file is the bone; recorded in the graph SCP file (§8)."""

    kind: str = WHOLE_FILE
    name: str = ""
    piece: int = 0  # Connected piece after repair, largest area first.


@dataclass(frozen=True)
class ImportSettings:
    units: float = 1.0  # Metres per file unit.
    y_up: bool = False


@dataclass(frozen=True)
class Source:
    """An imported file and its named sources; never modified."""

    path: Path
    settings: ImportSettings
    mesh: Mesh
    labels: Labels


@dataclass(frozen=True)
class Preparation:
    """The bone identified in a source, repaired, and reduced when it is a closed manifold."""

    identity: SourceIdentity
    pieces: int  # Connected pieces after repair; identity.piece selects one.
    bone: Mesh  # The repaired selected piece.
    report: Report  # Repair changes and the check of the selected piece.
    working: Mesh | None
    reduction: Report | None
    target: int
    keep_percent: float | None

    @property
    def ready(self) -> bool:
        """Whether MCS can run: the working mesh is a closed manifold."""
        return self.reduction is not None and self.reduction.closed_manifold


@dataclass(frozen=True)
class Mirror:
    """The bone's mirror plane in bone-local coordinates and its authoritative side (§4.2)."""

    plane: Plane
    side: int  # +1: the side the normal points to; -1: the other side.


def read_labels(path: Path) -> Labels:
    """Object names first, group names second, in the face order of the native OBJ reader."""
    objects, groups = _face_names(path) if path.suffix.lower() == ".obj" else ([], [])
    for kind, names in (("object", objects), ("group", groups)):
        if any(names):
            return _labels(kind, names)
    return _labels(WHOLE_FILE, [""] * len(objects))


def import_source(engine: GeometryEngine, path: Path, settings: ImportSettings) -> Source:
    mesh = engine.import_mesh(path, settings.units, settings.y_up)
    labels = read_labels(path)
    if labels.kind != WHOLE_FILE and len(labels.faces) != mesh.counts[1]:
        raise ValueError("The OBJ object and group names do not match the imported faces.")
    return Source(path, settings, mesh, labels)


def default_identity(source: Source) -> SourceIdentity:
    labels = source.labels
    return SourceIdentity(labels.kind, labels.names[0] if labels.names else "")


def prepare(
    source: Source,
    identity: SourceIdentity,
    repair: RepairSettings = DEFAULT_REPAIR,
    target: int | None = None,
    *,
    keep_percent: float | None = None,
) -> Preparation:
    repaired, report = bone_mesh.repair(_selected(source, identity), repair)
    if not 0 <= identity.piece < report.pieces:
        raise ValueError(f"The bone has {report.pieces} pieces; piece {identity.piece} is missing.")
    bone, checked = _piece(repaired, report, identity.piece)
    target, keep_percent = resolution(bone, target, keep_percent)
    result = _reduce_checked(bone, checked, target, keep_percent)
    return Preparation(identity, report.pieces, bone, checked, *result, target, keep_percent)


def _reduce_checked(
    bone: Mesh, checked: Report, target: int, percent: float | None
) -> tuple[Mesh | None, Report | None]:
    if not checked.closed_manifold:
        return None, None
    return bone_mesh.reduce(bone, target, relative=percent is not None)


def resolution(
    bone: Mesh, target: int | None, keep_percent: float | None
) -> tuple[int, float | None]:
    if target is not None and keep_percent is not None:
        raise ValueError("Specify a face target or a retention percentage.")
    if target is None:
        keep_percent = DEFAULT_PERCENT if keep_percent is None else keep_percent
        target = face_target(bone.counts[0], bone.counts[3], keep_percent)
    return target, keep_percent


def fit_mirror(preparation: Preparation) -> tuple[Mirror, Residual]:
    """The automatic plane on the working mesh, with the lower-residual side as the source."""
    plane, residual = bone_mirror.fit(_working(preparation))
    return Mirror(plane, residual.better_side), residual


def mirror_residual(preparation: Preparation, plane: Plane) -> Residual:
    """The live residual of a plane the user moves."""
    return bone_mirror.residual(_working(preparation), plane)


def placed_mirror(vertices: Any, triangles: Any, point: Any, normal: Any, side: int) -> Mirror:
    """A plane the user placed, stored as a fitted one is (§4.2): a unit normal with its largest
    component positive, the side flipped with it, and the area centroid projected onto it."""
    n = np.asarray(normal, float)
    n = n / np.linalg.norm(n)
    sign = 1 if n[int(np.argmax(np.abs(n)))] >= 0 else -1
    n, centroid = n * sign, _area_centroid(np.asarray(vertices, float), np.asarray(triangles))
    on_plane = centroid - np.dot(centroid - np.asarray(point, float), n) * n
    plane = Plane(tuple(on_plane.tolist()), tuple(n.tolist()))
    return Mirror(plane, side * sign)


def _area_centroid(vertices: NDArray[Any], triangles: NDArray[Any]) -> NDArray[Any]:
    corners = vertices[triangles]
    areas = np.linalg.norm(
        np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]), axis=1
    )
    result: NDArray[Any] = (corners.mean(axis=1) * areas[:, None]).sum(axis=0) / areas.sum()
    return result


def mirror_half(preparation: Preparation, mirror: Mirror) -> tuple[Mesh, Report]:
    """The working mesh rebuilt from its source side (§4.3); MCS needs report.closed_manifold."""
    return bone_mirror.half(_working(preparation), mirror.plane, mirror.side)


def _working(preparation: Preparation) -> Mesh:
    if not preparation.ready or preparation.working is None:
        raise ValueError("The mirror plane needs a bone that passed preparation.")
    return preparation.working


def _selected(source: Source, identity: SourceIdentity) -> Mesh:
    labels = source.labels
    if identity.kind == WHOLE_FILE and labels.kind == WHOLE_FILE:
        return source.mesh
    if identity.kind != labels.kind or identity.name not in labels.names:
        raise ValueError(f"The file has no {identity.kind or 'source'} named {identity.name!r}.")
    return bone_mesh.faces(source.mesh, labels.faces, labels.names.index(identity.name))


def _piece(repaired: Mesh, report: Report, index: int) -> tuple[Mesh, Report]:
    if report.pieces == 1:
        return repaired, report
    chosen = bone_mesh.piece(repaired, index)
    checked = bone_mesh.check(chosen)
    return chosen, replace(report, **_check_fields(checked))


def _check_fields(report: Report) -> dict[str, Any]:
    names = "pieces boundary_edges nonmanifold_edges nonmanifold_vertices orientation_conflicts"
    keys = [*names.split(), "degenerate", "volume", "area", "diagonal", "closed_manifold"]
    return {key: getattr(report, key) for key in keys}


def _face_names(path: Path) -> tuple[list[str], list[str]]:
    """The current object and group name of every face line, as the native reader counts faces."""
    objects, groups, current = [], [], {"o": "", "g": ""}
    with path.open("rb") as stream:
        for raw in stream:
            words = raw.decode("utf-8", "replace").split(maxsplit=1)
            if not words:
                continue
            if words[0] in current:
                current[words[0]] = words[1].strip() if len(words) > 1 else ""
            elif words[0] == "f":
                objects.append(current["o"])
                groups.append(current["g"])
    return objects, groups


def _labels(kind: str, names: list[str]) -> Labels:
    order = tuple(dict.fromkeys(names))
    index = {name: i for i, name in enumerate(order)}
    faces = np.array([index[name] for name in names], np.int64)
    return Labels(kind, order if kind != WHOLE_FILE else (), faces)
