"""Direct guide-bound creation for scripting and the desktop."""

from dataclasses import replace

from anthroforge.core.membranes import DirectMembrane

from . import (
    guide_landmarks,
    guide_layers,
    guide_paint,
    membrane_boundary,
    membrane_geometry,
    object_operations,
)


def create(session, loops=(), interior=None, name="Membrane", layer="", clearance_mm=0, fibers=None, curves=None):
    if fibers is not None or curves is not None:
        raise ValueError("Membranes cannot be created from Fibers or Curves. Place boundary points.")
    if interior is None or not loops:
        raise ValueError("Place points around the outline and choose its interior.")
    layer = layer or session.document.guiding_surface.active
    guide_layers.require_hit(session, layer)
    preview = guide_paint.prepare(session.document, session.resources, loops, interior, 0, layer, clearance=clearance_mm)
    return guide_paint.install(session, preview, name, "", True)


def current(session, target, generation=None):
    item = object_operations.editable(session, target)
    if not isinstance(item, DirectMembrane):
        raise ValueError("Select a directly authored Membrane.")
    if generation is not None and generation != item.generation:
        raise ValueError("The Membrane changed. Start a new edit.")
    return membrane_geometry.current(session.document, session.resources, item)


def inspect(session, target, spacing_mm=40):
    item = current(session, target)
    _, guide = guide_landmarks.mesh(session.document, session.resources, item.support_layer)
    rows = [membrane_boundary.describe(row, route, guide, spacing_mm)
            for row, route in zip(item.loops, item.routes, strict=True)]
    return dict(generation=item.generation, loops=rows, clearance_mm=item.clearance_mm,
                layer=item.support_layer, arrows=[describe(a) for a in item.arrows])


def describe(arrow):
    return dict(id=arrow.id, provider=arrow.provider, parents=arrow.parents, broken=arrow.broken,
                positions=[h.position for h in arrow.hits], reversed=arrow.reversed)


def edit(session, target, action, generation=None, **args):
    item = current(session, target, generation)
    guide_layers.require_hit(session, item.support_layer)
    _, guide = guide_landmarks.mesh(session.document, session.resources, item.support_layer)
    if action == "clearance":
        changed = replace(item, clearance_mm=args["clearance_mm"])
    else:
        changed = membrane_boundary.modify(session, guide, item, action, **args)
    mesh = membrane_geometry.clip(guide, changed, 0)
    if changed.arrows:
        from . import membrane_directions
        changed = membrane_directions.checked(changed, guide, mesh, repair=True)
    object_operations.install(session, changed)
