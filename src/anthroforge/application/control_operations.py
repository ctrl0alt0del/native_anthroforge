"""Hook record authoring: create, place, follow, rename and delete (lattices left in 0.5.2)."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

from anthroforge.core.construction import Control
from anthroforge.core.entities import IDENTITY
from anthroforge.native import construction as native
from anthroforge.native.mesh import NativeCancellation

from . import construction_codec as codec
from . import construction_tasks as tasks
from . import dependencies as dep
from . import dependent_tasks
from .construction_evaluator import Evaluation
from .control_frames import detached, remember, stable_frame
from .object_creation import require_parent
from .object_frames import Frames
from .object_removal import install as install_removal
from .object_removal import retain_objects
from .variant_policy import require as require_variant_edit
from .workspace_policy import associations, included

if TYPE_CHECKING:
    from .session import Session


def evaluation(session: "Session") -> Evaluation:
    return Evaluation(
        session.engine,
        session.document,
        {k: a.mesh for k, a in session.assets.items()},
        NativeCancellation(session.engine),
    )


def editable(session: "Session", control: str) -> Control:
    require_variant_edit(session, control)
    if session.waiting_save:
        raise ValueError("Editing is blocked while waiting to save.")
    if not included(session.document, session.workspace, control):
        raise ValueError("This control is outside the focused workspace and is read-only.")
    return session.document.control(control)


def install(session: "Session", item: Control) -> None:
    item = replace(item, generation=item.generation + 1)
    controls = tuple(item if c.id == item.id else c for c in session.document.controls)
    session.scheduler.invalidate({item.id})
    session.replace_document(controls=controls)
    dependent_tasks.changed(session, {dep.Port(item.id, "control")})


def add(session: "Session", item: Control) -> str:
    item = remember(item, evaluation(session).follow_frame(item))
    session.replace_document(controls=(*session.document.controls, item))
    return item.id


def create(
    session: "Session",
    kind: str = "HOOK",
    entity: str = "",
    name: str = "Control",
    values: list[float] | None = None,
) -> str:
    validate_owner(session, entity)
    transform = session.engine.transform(values) if values else IDENTITY
    owners = tuple(sorted(associations(session.document, entity))) if entity else ()
    return add(session, Control(name, kind, follow=entity, owners=owners, matrix=transform))


def validate_owner(session: "Session", entity: str) -> None:
    require_parent(session, entity)
    if entity and not included(session.document, session.workspace, entity):
        raise ValueError("The control's creation context is outside this workspace.")


def transform(session: "Session", control: str, values: list[float]) -> None:
    item = editable(session, control)
    install(session, replace(item, matrix=session.engine.transform(values)))


def follow(session: "Session", control: str, entity: str = "") -> None:
    item = editable(session, control)
    require_parent(session, entity)
    world = stable_frame(session, item)
    parent = Frames(session.engine, session.document).world(entity)
    local = native.matrix(session.engine, parent, world, relative=True)
    install(session, replace(item, follow=entity, matrix=local))  # A cycle finishes as failed.


def require_acyclic(session: "Session", item: Control, reason: str) -> None:
    """Refuse a change that makes the hook wait on itself; the command's change is undone."""
    if dep.Port(item.id, "control") in dep.blocked(dep.graph(session.document)):
        raise ValueError(f"{item.name} {reason}.")


def update(session: "Session", control: str, **options: Any) -> None:
    item = editable(session, control)
    if set(options) - {"name"}:
        raise ValueError("Unknown control setting.")
    install(session, replace(item, **codec.tuples(options)))


def affected(session: "Session", control: str) -> list[str]:
    return sorted(dep.affected(session.document, {dep.Port(control, "control")}))


def delete(session: "Session", control: str) -> dict[str, Any]:
    item = editable(session, control)
    targets = affected(session, control)
    controls = tuple(
        detach_reference(session, c, control) for c in session.document.controls if c.id != control
    )
    session.scheduler.invalidate({control, *targets})
    install_removal(
        session,
        entities=session.document.entities,
        controls=controls,
        objects=retain_objects(session, item, None),
    )
    tasks.edited(session, set(targets))
    return {"deleted": control, "affected": targets}


def refresh_references(session: "Session", controls: set[str]) -> None:
    seeds = {dep.Port(key, "control") for key in controls}
    dependent_tasks.changed(session, seeds)


def detach_reference(session: "Session", item: Control, removed: str) -> Control:
    """A hook that followed the deleted hook keeps its world place."""
    return detached(session, item) if item.follow == removed else item
