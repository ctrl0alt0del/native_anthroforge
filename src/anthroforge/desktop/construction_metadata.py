"""Construction presentation fields are queries over authored and workspace state."""

from dataclasses import asdict

from anthroforge.core import tissue_presets
from anthroforge.core.construction import Curve
from anthroforge.core.fiber_presentation import settings as fiber_settings
from anthroforge.core.fibers import Fiber
from anthroforge.core.image_presentation import settings
from anthroforge.core.points import Point
from anthroforge.core.reference_images import ReferenceImage
from anthroforge.core.surfaces import Surface

from .curve_usage import users


def describe(session, item):
    from .point_scene import metadata

    result = dict(users=users(session.document, item.id), **metadata(session, item))
    if isinstance(item, (Point, Curve, Surface)):
        result["tissue_presets"] = tissue_presets.available(item)
    if isinstance(item, Surface):
        result["direct_membrane"] = hasattr(item, "loops")
    if isinstance(item, Curve):
        result["engine"] = item.engine
    if isinstance(item, Fiber):
        result["fiber_radius"] = fiber_settings(session.workspace, item.id).radius
    if isinstance(item, ReferenceImage):
        result.update(image_metadata(session, item))
    return result


def tissue_action(row):
    if row.get("readonly"):
        return dict(available=False, reason="The selected object is read-only.")
    if row.get("tissue_presets") and not row.get("is_tissue"):
        return dict(available=True, reason="")
    if row.get("kind") == "CURVE" and row.get("engine") == "GEODESIC":
        return dict(available=False, reason="Create a Fiber from this geodesic Curve first.",
                    route="FIBER")
    if not row.get("id"):
        return dict(available=False, reason="Select an Anchor, Fiber, or Membrane.")
    return dict(available=False, route="GUIDE",
                reason="Select an Anchor, Fiber, or Membrane, or paint a boundary in Guide.")


def image_metadata(session, item):
    return dict(
        source=item.source,
        dimensions=[item.width, item.height],
        image_style=asdict(settings(session.workspace, item.id)),
    )
