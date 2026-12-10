"""Surface inputs declared by path engines and anatomical binding capabilities."""

from . import anatomical_surfaces
from .construction import Curve
from .curve_engines import RoutingSettings
from .fiber_support_policy import selected_targets
from .fibers import AttachedCurve
from .mirroring import parse, source
from .results import Port
from .surface_references import SurfaceReference


def targets(item: Curve) -> set[str]:
    """Document objects a curve reads; guide_dependencies checks guide layers."""
    return {ref.target for ref in references(item) if ref.role != "GUIDE_LAYER"}


def inputs(item: Curve, objects: tuple[object, ...] = ()) -> set[Port]:
    if not isinstance(item, AttachedCurve) and not isinstance(item.engine_settings, RoutingSettings):
        return set()
    scope = {Port(item.id, "routing_scope")} if item.engine == "ROUTED" else set()
    refs = references(item, objects)
    surfaces = {port for ref in refs for port in anatomical_surfaces.inputs(ref)}
    return scope | {Port(item.id, "pose")} | surfaces


def references(item: Curve, objects: tuple[object, ...] = ()) -> set[SurfaceReference]:
    result = routing_references(item.engine_settings, objects)
    if isinstance(item, AttachedCurve):
        result.update(s.reference for s in item.supports)
        result.update(b.reference for b in item.bindings)
        result.update(item.support_policy.included)
        if item.edit:
            result.update(edit_references(item))
    return result


def routing_references(settings: object, objects: tuple[object, ...]) -> set[SurfaceReference]:
    if not isinstance(settings, RoutingSettings) or settings.obstacle_mode != "MANUAL":
        return set()
    tissues = {r.target for r in anatomical_surfaces.defaults((), objects)}
    return {routing_reference(k, tissues) for k in settings.obstacles}


def routing_reference(value: str, tissues: set[str]) -> SurfaceReference:
    instance = parse(value)
    role = "TISSUE_FINAL" if source(value) in tissues else "SCP_GEOMETRY"
    return SurfaceReference(source(value), role, instance.rule if instance else "")


def edit_references(item: AttachedCurve) -> set[SurfaceReference]:
    if item.edit is None:
        return set()
    searching = any(
        b.capture_scope == "ANY_PARENT" and b.attachment is not None and b.point in item.edit.rebind
        for b in item.bindings
    )
    if searching:
        return set(item.edit.candidates)
    parents = tuple(b.reference for b in item.bindings)
    return set(selected_targets(parents, item.support_policy))
