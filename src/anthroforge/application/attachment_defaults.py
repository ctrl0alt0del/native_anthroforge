"""Use only the author's selected drawing checkpoint; all geometric searches stay in the native service."""

from typing import Any

from anthroforge.native import point_attachments

from . import attachment_assets, attachment_candidates


def candidates(document: Any) -> tuple[Any, ...]:
    targets = tuple(
        ref for ref in attachment_candidates.eligible(document, "") if ref.role == "GUIDE_LAYER"
        and ref.target == document.guiding_surface.active
    )
    if not targets:
        raise ValueError("Select a current checkpoint or choose binding targets.")
    return targets


def nearest(engine: Any, document: Any, resources: Any, positions: Any, cancel: int) -> Any:
    targets = candidates(document)
    from .guide_layers import require_assignable

    require_assignable(document, resources, targets[0].target)
    surfaces = attachment_assets.surface_inputs(engine, document, resources.meshes, targets, cancel)
    handles, frames = surfaces
    owners, _ = point_attachments.capture(engine, handles, frames, positions, cancel=cancel)
    return tuple(targets[index] for index in owners)
