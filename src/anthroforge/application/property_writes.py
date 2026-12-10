"""Semantic candidate installation; numeric addressing never bypasses object policies."""

from typing import Any

from anthroforge.core.construction import Control, Curve
from anthroforge.core.entities import SCP
from anthroforge.core.surfaces import Surface
from anthroforge.core.tissues import TissueVCP

from . import control_operations, object_operations, tissue_operations
from .construction_policy import require_topology_edit


def editable(session: Any, target: str) -> Any:
    item = session.document.object(target)
    if isinstance(item, SCP):
        return session.editable(target)
    if isinstance(item, Control):
        return control_operations.editable(session, target)
    from .curve_edit_state import current

    return current(session, object_operations.editable(session, target))


def prepare(session: Any, target: str, updates: Any) -> tuple[Any, Any]:
    from . import property_graph_controls as graph_controls
    from .property_geometry import changed as geometry_changed
    from .property_transforms import changed as transform_changed

    before = editable(session, target)
    transforms = tuple(v for v in updates if v[0].path[0] == "transform")
    controls = tuple(v for v in updates if graph_controls.owns(v[0].path))
    fields = tuple(v for v in updates if v not in transforms and v not in controls)
    after = geometry_changed(session, before, fields)
    if controls:
        after = graph_controls.changed(session, after, controls)
    if transforms:
        after = transform_changed(session, after, transforms)
    validate(session, before, after)
    return before, after


def validate(session: Any, before: Any, after: Any) -> None:
    from .parametric_policy import require_change

    require_change(session.document, before, after)
    if isinstance(before, TissueVCP):
        from anthroforge.core.tissue_policy import validate as tissue_validate

        tissue_validate(after, session.document.registry.records)
        tissue_operations.require_inflation_topology(session, before, after)
    if topology_changed(before, after):
        require_topology_edit(session.document, before.id)


def topology_changed(before: Any, after: Any) -> bool:
    if isinstance(before, Curve):
        return any(
            getattr(before.engine_settings, n, None) != getattr(after.engine_settings, n, None)
            for n in ("resolution", "samples")
        )
    if isinstance(before, TissueVCP):
        return bool(before.resolution != after.resolution)
    if isinstance(before, Surface):
        return (before.strips, before.patch_resolution) != (after.strips, after.patch_resolution)
    return False


def install(session: Any, before: Any, after: Any) -> None:
    if before == after:
        return
    if isinstance(after, SCP):
        install_scp(session, before, after)
    elif isinstance(after, Control):
        control_operations.install(session, after)
    else:
        object_operations.install(session, after)


def install_scp(session: Any, before: SCP, after: SCP) -> None:
    from . import construction_tasks
    from .entity_revisions import GEOMETRY_FIELDS, differs

    session.replace_entities({after.id: after})
    if differs(before, after, GEOMETRY_FIELDS):
        construction_tasks.edited(session, {after.id})
    if (before.matrix, before.geometry_offset) != (after.matrix, after.geometry_offset):
        schedule_pose(session, after.id)


def schedule_pose(session: Any, target: str) -> None:
    from anthroforge.core.entities import descendants

    from .operations import schedule_edit, transform_dependents

    schedule_edit(session, target, descendants(session.document.entities, target), None)
    transform_dependents(session, target)
