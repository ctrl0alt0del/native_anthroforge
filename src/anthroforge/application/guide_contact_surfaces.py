"""Pack corresponding raw and minimum-thickness surfaces in stable physical-instance order."""

from dataclasses import dataclass
from typing import Any

import numpy as np

from . import guide_attachment_audit, skeletal_volumes, skin_avbd_capture


def parts(request: Any) -> Any:
    table = skin_avbd_capture.indexed_surfaces(request.capture)
    physical: Any = skeletal_volumes.source_volume
    for key in sorted(table):
        for record in (table[key], physical(request, table[key])):
            yield guide_attachment_audit.surface_record(*record[1:])[:2]


@dataclass
class Surfaces:
    points: Any
    faces: Any
    ranges: Any

    @classmethod
    def capture(cls, request: Any) -> "Surfaces":
        meshes = list(parts(request))
        ranges = np.cumsum([(0, 0), *((len(p), len(f)) for p, f in meshes)], axis=0)
        return cls(np.concatenate([p for p, _ in meshes]), np.concatenate([f for _, f in meshes]),
                   ranges)

    @classmethod
    def retained(cls, arrays: Any) -> "Surfaces":
        return cls(arrays["contact_points"], arrays["contact_faces"], arrays["contact_ranges"])

    def arrays(self) -> dict[str, Any]:
        return dict(contact_points=self.points, contact_faces=self.faces,
                    contact_ranges=self.ranges)

    def require_domain(self, other: "Surfaces") -> None:
        matched = np.array_equal(self.ranges, other.ranges)
        if not matched or not np.array_equal(self.faces, other.faces):
            raise ValueError("Guide contact surface indexing changed; recapture/rebuild required.")

    def slices(self) -> Any:
        for (v, f), (end_v, end_f) in zip(self.ranges[:-1], self.ranges[1:], strict=True):
            yield slice(v, end_v), self.faces[f:end_f]


def unique_parts(surfaces: Surfaces, endpoints: tuple[Any, ...]) -> Any:
    sections = list(surfaces.slices())
    for i in range(0, len(sections), 2):
        raw, physical = sections[i:i + 2]
        yield raw
        if not np.array_equal(raw[1], physical[1]) or any(
            not np.array_equal(x[raw[0]], x[physical[0]]) for x in endpoints
        ):
            yield physical


def geometry(guide_faces: Any, size: int, sections: Any) -> tuple[Any, Any]:
    ids, faces = [], [guide_faces]
    for region, triangles in sections:
        ids.append(np.arange(region.start, region.stop))
        faces.append(triangles + size)
        size += region.stop - region.start
    return np.concatenate(ids), np.concatenate(faces)
