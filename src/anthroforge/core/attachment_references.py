"""Incoming anatomical binding references, independent of transform parenting and routing."""

from .fibers import AttachedCurve
from .surface_references import SurfaceReference
from .tissues import TissueVCP


def targets(item: object) -> frozenset[str]:
    """Referenced document objects; a guide layer is none (its bones come from landmarks)."""
    return frozenset(ref.target for ref in references(item) if ref.role != "GUIDE_LAYER")


def references(item: object) -> tuple[SurfaceReference, ...]:
    if isinstance(item, AttachedCurve):
        return (
            *(s.reference for s in item.supports),
            *(b.reference for b in item.bindings),
            *item.support_policy.included,
        )
    if isinstance(item, TissueVCP):
        return tuple(c.reference for c in item.constraints if c.reference)
    return ()
