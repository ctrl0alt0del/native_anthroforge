"""Preserve indexed membrane material across a change of support connectivity."""
from dataclasses import replace

import numpy as np

from anthroforge.native import triangle_material

from .. import fiber_trace, guide_correspondence, guide_material_transfer, guide_paint


class MaterialMap:
    def __init__(self, stage, old, new):
        self.old = stage.assets[old.stage.asset].mesh
        self.mesh = stage.assets[new.stage.asset].mesh
        self.payload = stage.resources.skin[new.stage.data]
        self.row = new
        before = stage.resources.skin[old.stage.data].arrays
        self.vertices = guide_material_transfer.mapping(before["vertex_origins"],
                                                         self.payload.arrays["vertex_origins"])
        self.lookup = {tuple(sorted(f)): i for i, f in enumerate(self.mesh.array(3).tolist())}

    def destinations(self, corners):
        mapped = self.vertices[corners]
        ids = np.array([self.lookup.get(tuple(sorted(row)), -1) for row in mapped], dtype=int)
        if np.any(ids < 0):
            raise ValueError("A parent triangle was replaced.")
        triangles = self.mesh.array(3)[ids]
        order = (triangles[:, :, None] == mapped[:, None, :]).argmax(axis=2)
        if np.any((order[:, 1]-order[:, 0]) % 3 != 1):
            raise ValueError("A matched triangle reversed orientation.")
        xyz = self.mesh.array(0)[mapped]
        if not np.allclose(xyz, self.old.array(0)[corners], atol=1e-10, rtol=0):
            raise ValueError("The matched material has moved.")
        return ids, order

    def landmark(self, point):
        ids, order = self.destinations(np.array([point.corners]))
        corners = self.mesh.array(3)[ids[0]]
        weights = np.asarray(point.weights)[order[0]]
        return guide_correspondence.captured(self.row.stage, self.mesh, self.payload,
                                             corners, weights, self.row.id)

    def route(self, value):
        ids, order = self.destinations(self.old.array(3)[list(value.faces)])
        weights = np.take_along_axis(np.asarray(value.weights), order, axis=1)
        return replace(value, generation=guide_correspondence.generation(self.row.stage),
                       domain=fiber_trace.domain(self.mesh), faces=tuple(ids.tolist()),
                       weights=tuple(map(tuple, weights.tolist())))

    def patch(self, mesh, cancel):
        parents, coordinates = triangle_material.arrays(mesh)
        if not len(parents) or parents[0] != self.old.counts[3]:
            raise ValueError("Missing parent material.")
        ids, order = self.destinations(self.old.array(3)[parents[1:]])
        weights = np.take_along_axis(coordinates.reshape(-1, 3, 3), order[:, None, :], axis=2)
        return triangle_material.restore(mesh, np.r_[self.mesh.counts[3], ids], weights.ravel(), cancel)

    def preview(self, item, mesh, cancel):
        rebound = item.rebound(self.landmark(p) for p in item.hits())
        routes = tuple(self.route(path) for path in item.routes)
        faces = ()
        if item.face_selection:
            ids, _ = self.destinations(self.old.array(3)[list(item.face_selection)])
            faces = tuple(ids.tolist())
        surface = replace(rebound, routes=routes, face_selection=faces)
        return guide_paint.Preview(self.row.stage.asset, surface, self.patch(mesh, cancel))
