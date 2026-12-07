"""Harmonic capture and whole-guide correction surrounding shared frame propagation."""

import json
from dataclasses import replace
from typing import Any

from anthroforge.core.attachment_graph import FrameRule, OffsetTransport
from anthroforge.core.entities import IDENTITY
from anthroforge.harmonic_runtime.geometry import normals
from anthroforge.native import construction, point_attachment_adapter

from . import guide_attachment_audit, guide_attachment_motion, harmonic_worker, skin_assets
from .guide_kinetic_facade import GuideEndpoint


def geometry(asset: Any) -> dict[str, Any]:
    a = asset.arrays
    return dict(
        x=a["vertices"],
        f=a["triangles"],
        a=a["contact_points"],
        b=a["contact_points"],
        faces=a["contact_faces"],
        ranges=a["contact_ranges"],
    )


def captured(request: Any, asset: Any) -> Any:
    if "harmonic_bindings" in asset.arrays:
        return asset
    rows = harmonic_worker.run(request, "capture", geometry(asset))
    additions = {"harmonic_" + key: value for key, value in rows.items()}
    return skin_assets.create(
        dict(asset.arrays) | additions, json.loads(asset.metadata) | {"harmonic_version": 1}
    )


class HarmonicUpdate(GuideEndpoint):
    def gather(self) -> Any:
        rows = {
            k.removeprefix("harmonic_"): v
            for k, v in self.asset.arrays.items()
            if k.startswith("harmonic_")
        }
        rows["vertices"] = self.asset.arrays["vertices"]
        rows["references"] = rows["vertices"][rows["point_ids"]]
        sources = self.sources()
        poses = {s.pose: IDENTITY for s in sources}
        return point_attachment_adapter.gather(
            poses, sources, rows, OffsetTransport.RIGID, FrameRule.SMOOTH_EDGE
        ), self.frame

    def sources(self) -> Any:
        from . import guide_attachment_transport as transport
        from .skin_avbd_capture import identity

        info = json.loads(self.asset.metadata)
        live = {identity(row.identity): row for row in self.request.capture.sources}
        sources = []
        for record, (region, faces) in zip(
            info["sources"], list(self.reference.slices())[::2], strict=True
        ):
            source = transport.source(self.request.document, live[record["key"]], record, IDENTITY)
            points = self.current[region]
            sources.append(replace(source, vertices=points, normals=normals(points, faces)))
        return tuple(sources)

    def audited(self, prediction: Any) -> Any:
        points = guide_attachment_motion.apply(self.inverse, prediction.array(0))
        inputs = geometry(self.asset) | dict(b=self.current, prediction=points)
        corrected = harmonic_worker.run(self.request, "correct", inputs)["vertices"]
        mesh = construction.deformed(
            prediction, guide_attachment_motion.apply(self.frame, corrected), self.request.cancel
        )
        audit = guide_attachment_audit.run(self.request, mesh)
        if not all(row["strict_valid"] for row in audit.values()):
            raise ValueError("Harmonic guide failed the strict endpoint audit: " + str(audit))
        return mesh, audit
