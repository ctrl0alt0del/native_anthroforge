"""Place paired material samples without changing the membrane's indexing or connectivity."""

import numpy as np

from anthroforge.native import membrane_profiles

from .membrane_geometry import normals


def offsets(ctx, normal, settings, height):
    if settings.mode != "MEDIAL_SPOKES" or not settings.enabled:
        return normal * height[:, None], 0.
    if not settings.spoke_tilt:
        return normal * height[:, None], settings.spoke_split
    across = membrane_profiles.transverse(normal, ctx.axis, ctx.outline)
    vector = membrane_profiles.spoke_vector(normal, across, settings.spoke_tilt, height)
    return vector, settings.spoke_split


def panels(ctx, item, a, b):
    part = item.parts[0]
    xyz = ctx.base.array(0)
    normal = normals(ctx.base) * (-1 if item.reverse else 1)
    da, sa = offsets(ctx, normal, part.a.inflation, a)
    front = xyz + (1 - sa) * da
    back = xyz - sa * da
    if item.both_sides:
        db, sb = offsets(ctx, normal, part.b.inflation, b)
        front += sb * db
        back -= (1 - sb) * db
    return np.vstack((front, back))
