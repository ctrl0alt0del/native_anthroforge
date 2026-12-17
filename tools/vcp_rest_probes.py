"""Read-only comparison of two experimental rest geometries on a supplied Direct Membrane."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import dijkstra

from anthroforge.application import membrane_geometry, membrane_preparation, storage
from anthroforge.application import tissue_inspection_stages as stages
from anthroforge.application.inspection_context import InspectionContext
from anthroforge.application.issues import tissue_geometry
from anthroforge.application.session import Session
from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.results import geometry_asset
from anthroforge.core.tissues import TissueVCP
from anthroforge.desktop.runtime import native_runtime
from anthroforge.native import construction, inspection, tissue_shapes


def source(doc, target):
    items = [t for t in doc.objects if isinstance(t, TissueVCP) and (not target or t.id == target)
             and isinstance(doc.object(t.source), DirectMembrane)]
    if len(items) != 1:
        raise ValueError("Choose one Direct Membrane Tissue with --target.")
    return items[0]


class Probe:
    def __init__(self, ctx, settings, reverse):
        self.ctx = ctx
        self.xyz = self.ctx.base.array(0)
        self.normal = membrane_geometry.normals(self.ctx.base) * (-1 if reverse else 1)
        self.h = .0001 + .0029 * self.ctx.screened(.009)
        self.shell = tissue_shapes.normal(ctx.base, settings, np.ones_like(self.h), reverse, 0)
        self.axis = np.linalg.svd(self.xyz - self.xyz.mean(axis=0), full_matrices=False)[2][0]
        if self.axis[np.argmax(abs(self.axis))] < 0:
            self.axis *= -1

    def contacts(self, scene, item):
        self.frame = stages.frame(scene, item, "rest")
        self.neighbors = tissue_geometry.neighbors(scene.document, item.id)
        self.others = [scene.resources.meshes[geometry_asset(o)].mesh for o in self.neighbors]
        self.frames = [tissue_geometry.neighbor_frame(scene, o) for o in self.neighbors]

    def shell_for(self, height, split=0., tilt=0.):
        t = self.axis - (self.normal @ self.axis)[:, None] * self.normal
        t /= np.maximum(1e-12, np.linalg.norm(t, axis=1, keepdims=True))
        d = height[:, None] * (self.normal + np.tan(np.radians(tilt)) * t)
        points = np.vstack([self.xyz + (1 - split) * d, self.xyz - split * d])
        return construction.deformed(self.shell, points)

    def scan(self, label, height, split=0., tilt=0.):
        mesh = self.shell_for(height, split, tilt)
        ids, _, limit = inspection.findings(mesh, self.frame, self.others, self.frames, 4096, 0)
        counts = Counter(self.neighbors[j].name if kind == 3 else {1: "degenerate", 2: "self"}[kind]
                         for kind, j, *_ in ids)
        print(label, "peak mm", round(height.max() * 1000, 3), "findings", len(ids),
              dict(counts), "limit", limit)

    def centers(self):
        station = self.xyz @ self.axis
        station = (station - station.min()) / np.ptp(station)
        windows = [np.flatnonzero(abs(station - u) < .04) for u in (.28, .72)]
        if any(not len(ids) for ids in windows):
            raise ValueError("This probe requires samples near both longitudinal stations.")
        return [int(ids[self.h[ids].argmax()]) for ids in windows]

    def blend(self, fraction):
        ids = self.centers()
        path = dijkstra(self.ctx.links, indices=ids)
        distance = path[0, ids[1]]
        width = fraction * distance
        weights = np.array([1., .8]) @ np.exp(-.5 * (path / width)**2)
        height = .0001 + (self.h - .0001) * weights / weights.max()
        print("vertices", len(self.xyz), "centres", ids, "path mm", round(distance * 1000, 2))
        print("heights mm", np.round(height[ids] * 1000, 3))
        return height, ids, width

    def lobes(self):
        for fraction in (.35, .55):
            height, ids, width = self.blend(fraction)
            self.scan(f"sheet {fraction}", height)
            volume_runs(self, ids, width)


def density(probe, vertex, width, z, chunk):
    n = probe.normal[vertex]
    delta = probe.xyz[chunk] - (probe.xyz[vertex] + n * .0015)
    axial = (delta @ n)[:, None] + (probe.normal[chunk] @ n)[:, None] * z
    along = (delta * probe.normal[chunk]).sum(axis=1)[:, None]
    squared = (delta**2).sum(axis=1)[:, None] + 2 * along * z + z*z
    cost = (squared - axial**2) / width**2 + (axial / .0015)**2
    return np.exp(-.5 * cost)


def intervals(probe, ids, width, chunk):
    z = np.arange(-400, 401) * .0001
    field = density(probe, ids[0], width, z, chunk) + .8 * density(probe, ids[1], width, z, chunk)
    inside = field >= np.exp(-.5) - 1e-12
    runs = np.count_nonzero(np.diff(inside.astype(np.int8), axis=1, prepend=0) == 1, axis=1)
    return np.vstack((runs, (runs == 1) & ~inside[:, 400], inside[:, 0] | inside[:, -1]))


def volume_runs(probe, ids, width):
    chunks = (slice(i, i + 512) for i in range(0, len(probe.xyz), 512))
    runs, gap, truncated = np.hstack([intervals(probe, ids, width, part) for part in chunks])
    rim = np.unique(probe.ctx.rim)
    print("3D width mm", round(width * 1000, 2), "empty", sum(runs == 0), "detached", sum(gap),
          "multiple", sum(runs > 1), "rim occupied", sum(runs[rim] > 0), "/", len(rim),
          "truncated", sum(truncated))


def compare(session, path, target):
    doc, resources = storage.read_package(path, session.engine)
    scene = InspectionContext(doc, resources, session.engine, session.workspace)
    item = source(doc, target)
    ctx = membrane_preparation.prepare(doc, resources, item, 0)
    probe = Probe(ctx, item.parts[0].a.inflation, item.reverse)
    probe.contacts(scene, item)
    probe.scan("control", probe.h)
    probe.lobes()
    for split in (0., .1, .38, .5):
        for tilt in (0., 23., -23.):
            if split or tilt:
                probe.scan(f"split {split} tilt {tilt}", probe.h, split, tilt)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--target", default="")
    args = parser.parse_args()
    with native_runtime():
        session = Session("Read-only VCP probes")
        try:
            compare(session, args.project, args.target)
        finally:
            session.close()


if __name__ == "__main__":
    main()
