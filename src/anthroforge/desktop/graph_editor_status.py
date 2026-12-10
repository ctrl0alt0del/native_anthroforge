"""The graph SCP editor's state as plain values for QML: stage availability, the preparation
report, the mirror plane and residual, graph counts, the selection and its actions, and the
selected control's values. Lengths are shown in millimetres; the document stores metres."""

from typing import Any

import numpy as np

from anthroforge.application import graph_editor_shape as shape_stage
from anthroforge.application.graph_editor import EditorState
from anthroforge.native import bone_skin
from anthroforge.native.bone_mirror import Residual

from .graph_editor_scene import END, GRAPH, HANDLE, JUNCTION, PREPARATION, SHAPE, View

MM = 1000.0  # Millimetres per metre.
KINDS = {END: "Graph end", JUNCTION: "Junction", HANDLE: "Handle"}
REPORT = (
    ("welded", "Welded vertices"),
    ("removed_degenerate", "Degenerate triangles removed"),
    ("removed_duplicates", "Duplicate triangles removed"),
    ("removed_unreferenced", "Unused vertices removed"),
    ("flipped", "Triangles reoriented"),
    ("holes_filled", "Holes filled"),
    ("holes_left", "Holes left"),
    ("boundary_edges", "Boundary edges left"),
    ("nonmanifold_edges", "Non-manifold edges left"),
    ("nonmanifold_vertices", "Non-manifold vertices left"),
)


def stages(state: EditorState | None) -> dict[str, bool]:
    graph = state is not None and state.document.graph is not None
    return {PREPARATION: state is not None, GRAPH: graph, SHAPE: graph}


def preparation(state: EditorState, view: View, residual: Residual | None) -> dict[str, Any]:
    p = state.document.preparation
    return dict(
        **_source(state),
        **_reduction(p),
        mirror=_mirror(state, view),
        residual=None if residual is None else _residual(residual),
        mirrorHalf=p.mirror_half,
        reflection=view.reflection,
    )


def _source(state: EditorState) -> dict[str, Any]:
    inputs = state.document.inputs
    return dict(
        file=inputs.file_name,
        identity=dict(kind=inputs.source.kind, name=inputs.source.name, piece=inputs.source.piece),
        inputVertices=state.preparation.bone.counts[0] if state.preparation else 0,
        inputFaces=state.preparation.bone.counts[3] if state.preparation else 0,
        pieces=state.preparation.pieces if state.preparation is not None else 1,
    )


def _reduction(p: Any) -> dict[str, Any]:
    after = p.reduction.volume if p.reduction else None
    return dict(
        report=[dict(label=label, value=int(getattr(p.report, key))) for key, label in REPORT],
        closed=bool(p.report.closed_manifold),
        ready=p.working is not None,
        target=p.target,
        keepPercent=p.keep_percent,
        faces=0 if p.working is None else len(p.working.triangles),
        volumeChange=_volume_change(p.report.volume, after),
    )


def _volume_change(before: float, after: float | None) -> float | None:
    return None if after is None or before == 0 else 100.0 * (after - before) / before


def _mirror(state: EditorState, view: View) -> dict[str, Any] | None:
    mirror = state.document.preparation.mirror
    plane = view.plane or (mirror.plane if mirror is not None else None)
    if plane is None:
        return None
    side = mirror.side if mirror is not None else 1
    return dict(point=list(plane.point), normal=list(plane.normal), side=side)


def _residual(residual: Residual) -> dict[str, float]:
    values = (residual.rms, residual.positive, residual.negative)
    return dict(zip(("rms", "positive", "negative"), (v * MM for v in values), strict=True))


def graph(state: EditorState, view: View, pruned: int) -> dict[str, Any]:
    document = state.document
    if document.graph is None or state.built is None:
        return dict(available=False)
    return dict(
        available=True,
        threshold=document.graph.threshold,
        mirrored=document.graph.mirrored,
        canMirror=document.preparation.mirror is not None,
        **_counts(state.built.arrays),
        pruned=pruned,
        slides=len(document.graph.rules.slides),
        selection=_graph_selection(state, view),
    )


def _counts(arrays: Any) -> dict[str, int]:
    kinds = np.asarray(arrays["control_kind"])
    junctions = int((kinds == JUNCTION).sum())
    return dict(branches=len(arrays["branch_kind"]), junctions=junctions, controls=len(kinds))


def _graph_selection(state: EditorState, view: View) -> dict[str, Any] | None:
    if view.selection is None or state.built is None:
        return None
    kind, index = view.selection
    arrays = state.built.arrays
    if kind == "control":
        label = KINDS[int(arrays["control_kind"][index])]
        return dict(kind=kind, index=index, label=label, movable=label == "Handle")
    if kind == "branch":
        leaf = int(arrays["branch_kind"][index]) == 0
        label = "End branch" if leaf else "Branch between junctions"
        return dict(kind=kind, index=index, label=label, leaf=leaf)
    return dict(kind=kind, index=index, label="Pruned branch")


def shape(state: EditorState, view: View) -> dict[str, Any]:
    document = state.document
    if document.shape is None or state.binding is None:
        return dict(available=False)
    return dict(
        available=True,
        rotation=document.shape.rotation,
        rootChosen=document.graph is not None and document.graph.fk_root is not None,
        root=shape_stage.fk_root(state),
        **_surface_size(document),
        smooth=document.shape.surface.smooth,
        edited=_edited(document.shape.controls),
        selection=_control(state, view),
    )


def _edited(controls: Any) -> bool:
    return not np.array_equal(controls, bone_skin.rest_controls(len(controls)))


def _control(state: EditorState, view: View) -> dict[str, Any] | None:
    if view.selection is None or view.selection[0] != "control" or state.binding is None:
        return None
    index, graph = view.selection[1], state.binding.graph
    values = view.controls if view.controls is not None else _controls(state)
    loop = bool(bone_skin.in_loop(graph)[index])
    kind = KINDS[int(graph.arrays["control_kind"][index])]
    return dict(index=index, label=kind, inLoop=loop, **_values(values[index]))


def _values(values: Any) -> dict[str, list[float]]:
    """A control row as the pane shows it: offset in mm, rotation in degrees, scale factors."""
    row = np.asarray(values, float)
    offset, rotation = (row[0:3] * MM).tolist(), np.degrees(row[3:6]).tolist()
    return dict(offset=offset, rotation=rotation, scales=row[6:9].tolist())


def _controls(state: EditorState) -> Any:
    assert state.document.shape is not None
    return state.document.shape.controls


def _surface_size(document: Any) -> dict[str, Any]:
    working = document.preparation.working
    settings = document.shape.surface
    return dict(inputVertices=len(working.vertices), inputFaces=len(working.triangles),
                faces=settings.faces, keepPercent=settings.keep_percent)
