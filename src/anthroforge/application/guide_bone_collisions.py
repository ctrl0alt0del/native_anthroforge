"""Name the bones that newly collide when the Kinetic Facade cannot carry the guide.

A guide near two prescribed bones that drive into each other can be left with no
intersection-free path, and the contact solver then rejects the trajectory. In the milestone 4
measurements every rejected reasonable-looking edit came with large new bone-to-bone overlap, so
the rejection is reported as that collision: the bone pairs whose shared volume grew since the
guide was captured, largest first. The volumes are exact intersections (manifold3d) of the
facade's own closed minimum-thickness surfaces at capture and now; only pairs with a moved bone
and overlapping bounds are measured, so the report stays cheap on large skeletons.
"""

from typing import Any

import manifold3d as mf
import numpy as np

from .guide_contact_surfaces import Surfaces
from .skin_avbd_capture import identity

GROWTH = 1e-7  # Shared volume grown by more than this (cubic metres, 0.1 cm³) counts as new.
MOVED = 1e-9  # A bone whose surface moved less than this (metres) is unchanged.
SHOWN = 3


def rejection(request: Any, reference: Surfaces, current: Any, error: Exception) -> ValueError:
    """The error to publish in place of a contact-solver rejection."""
    found = collisions(reference, current)
    if not found:
        return ValueError(f"{error}; no new bone collision explains it. Accepted guide retained.")
    names = bone_names(request)
    listed = "; ".join(
        f"{names[a]} and {names[b]} {1e6 * grown:.1f} cm³" for grown, a, b in found[:SHOWN]
    )
    return ValueError(
        "The guide cannot follow this edit because bones now drive into each other (overlap "
        f"added since the guide was built: {listed}). Reduce the edit or move the bones apart. "
        "Accepted guide retained."
    )


def bone_names(request: Any) -> list[str]:
    """Display names in the facade's source order (sorted capture keys)."""
    rows = sorted(request.capture.sources, key=lambda row: identity(row.identity))
    return [name(request.document, row.identity) for row in rows]


def name(document: Any, source: Any) -> str:
    named = document.entity(source.owner).name
    return f"{named} (mirrored)" if source.instance else named


def collisions(reference: Surfaces, current: Any) -> list[Any]:
    """(grown volume, a, b) per bone pair whose shared volume grew since capture, largest first."""
    sections = list(reference.slices())
    solids = [sections[i + 1] for i in range(0, len(sections), 2)]
    found = []
    for a, b in candidates(solids, reference.points, current):
        before, after = (shared(p, solids[a], solids[b]) for p in (reference.points, current))
        if after - before > GROWTH:
            found.append((after - before, a, b))
    return sorted(found, reverse=True)


def candidates(solids: Any, rest: Any, end: Any) -> list[tuple[int, int]]:
    """Pairs with at least one moved bone whose end bounds overlap."""
    moved = [not np.allclose(rest[region], end[region], rtol=0, atol=MOVED) for region, _ in solids]
    boxes = [(end[region].min(axis=0), end[region].max(axis=0)) for region, _ in solids]
    return [(a, b) for a in range(len(solids)) for b in range(a + 1, len(solids))
            if (moved[a] or moved[b]) and overlapping(boxes[a], boxes[b])]


def overlapping(first: Any, second: Any) -> bool:
    return bool(np.all(first[0] <= second[1]) and np.all(second[0] <= first[1]))


def shared(points: Any, first: Any, second: Any) -> float:
    """The volume two closed surfaces share; zero when either is not a valid solid."""
    solids = [solid(points[region], faces) for region, faces in (first, second)]
    if any(s is None for s in solids):
        return 0.0
    return float((solids[0] ^ solids[1]).volume())


def solid(points: Any, faces: Any) -> Any:
    mesh = mf.Mesh(vert_properties=np.asarray(points, np.float32),
                   tri_verts=np.asarray(faces, np.uint32).reshape(-1, 3))
    result = mf.Manifold(mesh)
    if result.status() != mf.Error.NoError or result.volume() <= 0:
        return None
    return result
