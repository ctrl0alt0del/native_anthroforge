"""The graph SCP editor's gestures as calls of the shared editor operations.

Each action reads its arguments from QML, names the later work it would reset (specification §3)
so the window can warn first, and says whether it runs on the worker. The rules stay in the
application operations; this table only adapts arguments.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

from anthroforge.application import graph_editor_graph as graph_stage
from anthroforge.application import graph_editor_preparation as preparation
from anthroforge.application import graph_editor_shape as shape
from anthroforge.application import graph_preparation as prep
from anthroforge.application.graph_editor import EditorState, Session

Run = Callable[[Session, EditorState, dict[str, Any]], EditorState]
Resets = Callable[[EditorState, dict[str, Any]], tuple[str, ...]]


@dataclass(frozen=True)
class Action:
    run: Run
    resets: Resets
    slow: bool = False


def no_resets(state: EditorState, args: dict[str, Any]) -> tuple[str, ...]:
    return ()


def preparation_resets(state: EditorState, args: dict[str, Any]) -> tuple[str, ...]:
    return preparation.resets(state)


def mirror_resets(state: EditorState, args: dict[str, Any]) -> tuple[str, ...]:
    """A plane change resets the graph only when the graph depends on the plane."""
    p, graph = state.document.preparation, state.document.graph
    depends = p.mirror_half or (graph is not None and graph.mirrored)
    return preparation.resets(state) if depends else ()


def graph_resets(state: EditorState, args: dict[str, Any]) -> tuple[str, ...]:
    return graph_stage.edit_resets(state)


def mirroring_resets(state: EditorState, args: dict[str, Any]) -> tuple[str, ...]:
    return graph_stage.mirroring_resets(state)


def target(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return preparation.reprepare(
        session, state, target=args.get("faces"), keep_percent=args.get("keep_percent")
    )


def identity(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    chosen = prep.SourceIdentity(str(args["kind"]), str(args["name"]), int(args["piece"]))
    return preparation.reprepare(session, state, identity=chosen)


def fit_mirror(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    mirror, _ = preparation.fit_mirror(session, state)
    return preparation.set_mirror(session, state, mirror)


def place_mirror(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    working = state.document.preparation.working
    if working is None:
        raise ValueError("The mirror plane needs a bone that passed preparation.")
    point, normal, side = args["point"], args["normal"], int(args["side"])
    mirror = prep.placed_mirror(working.vertices, working.triangles, point, normal, side)
    return preparation.set_mirror(session, state, mirror)


def clear_mirror(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return preparation.set_mirror(session, state, None)


def mirror_half(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return preparation.set_mirror_half(session, state, bool(args["on"]))


def extract(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return preparation.extract(session, state)


def threshold(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return graph_stage.set_threshold(session, state, float(args["value"]))


def delete(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return graph_stage.delete_branch(session, state, int(args["branch"]))


def restore(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    """Restore by end node, or by index into the pruned branches the viewport shows."""
    if "node" in args:
        return graph_stage.restore_branch(session, state, int(args["node"]))
    node, _ = graph_stage.pruned_branches(state)[int(args["pruned"])]
    return graph_stage.restore_branch(session, state, node)


def merge(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return graph_stage.merge_branch(session, state, int(args["branch"]))


def slide_handle(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return graph_stage.slide_handle(session, state, int(args["control"]), args["target"])


def graph_mirroring(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return graph_stage.set_graph_mirroring(session, state, bool(args["on"]))


def controls(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return shape.set_controls(state, args["values"])


def rotation_mode(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    return shape.set_rotation_mode(state, str(args["mode"]))


def fk_root(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    control = args.get("control")
    return shape.set_fk_root(state, None if control is None or control < 0 else int(control))


def surface(session: Session, state: EditorState, args: dict[str, Any]) -> EditorState:
    current = state.document.shape
    if current is None:
        raise ValueError("Surface settings require a shape.")
    if "faces" in args and "keep_percent" in args:
        raise ValueError("Specify a face target or a retention percentage.")
    settings = replace(current.surface, smooth=int(args.get("smooth", current.surface.smooth)))
    if "keep_percent" in args:
        settings = replace(settings, faces=None, keep_percent=args["keep_percent"])
    elif "faces" in args:
        settings = replace(settings, faces=int(args["faces"]), keep_percent=None)
    return shape.set_surface(session, state, settings)


ACTIONS = {
    "target": Action(target, preparation_resets, slow=True),
    "identity": Action(identity, preparation_resets, slow=True),
    "fitMirror": Action(fit_mirror, mirror_resets, slow=True),
    "placeMirror": Action(place_mirror, mirror_resets),
    "clearMirror": Action(clear_mirror, mirror_resets),
    "mirrorHalf": Action(mirror_half, preparation_resets, slow=True),
    "extract": Action(extract, preparation_resets, slow=True),
    "threshold": Action(threshold, graph_resets),
    "delete": Action(delete, graph_resets),
    "restore": Action(restore, graph_resets),
    "merge": Action(merge, graph_resets),
    "slideHandle": Action(slide_handle, graph_resets),
    "graphMirroring": Action(graph_mirroring, mirroring_resets, slow=True),
    "controls": Action(controls, no_resets),
    "rotationMode": Action(rotation_mode, no_resets),
    "fkRoot": Action(fk_root, no_resets),
    "surface": Action(surface, no_resets, slow=True),
}
