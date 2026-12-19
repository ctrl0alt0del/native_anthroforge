"""Exact domain of a carrier transform and fallbacks for changed guide-to-carrier rays."""

import numpy as np
from body import bind
from geometry import Review, length
from reconcile import propose, screen


def require_clear(result):
    hit, bad = result
    if bad:
        raise Review(f"Unresolved carrier samples: {len(bad)}")
    return hit


def resolve(index, old, base, n, guide_map, source_map):
    """Caller supplies verified transformations of both captures and unchanged domain IDs."""
    if source_map.common_similarity(guide_map):
        return "follow", old
    p, axes = source_map.inverse_rays(base, n)
    return "recast", require_clear(index.bind(p, axes))


def resolve_deformed(base, n, source, triangles):
    """Use a current index if the carrier itself no longer has a common affine map."""
    return "current index", require_clear(bind(base, n, source, triangles))


def apply_binding(base, f, n, source, binding):
    field = binding.resolve(base, source)
    out = propose(base, n, [field])
    screen(base, f, out)
    return out


def discrepancy(p, source, actual, oracle):
    if not np.array_equal(actual.rows, oracle.rows):
        raise Review("Coverage mismatch")
    a, b = actual.resolve(p, source), oracle.resolve(p, source)
    return length(a.motion - b.motion).max(initial=0)
