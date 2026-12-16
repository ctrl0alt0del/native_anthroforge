"""Bounded padding for collateral tissue constraints on subsequent skeletal solves."""
import numpy as np

from . import guide_overlap, guide_tissue_boundary

PADDING = 25e-6


def padded(vertices, faces):
    a, b, c = vertices[faces].transpose(1, 0, 2)
    normals = np.cross(b-a, c-a)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    normals /= np.maximum(lengths, np.finfo(float).tiny)
    lhs = np.tile(np.eye(3)*.1, (len(vertices), 1, 1))
    rhs = np.zeros_like(vertices)
    products = normals[:, :, None] * normals[:, None, :]
    for corners in faces.T:
        np.add.at(lhs, corners, products)
        np.add.at(rhs, corners, normals)
    offsets = np.linalg.solve(lhs, rhs[:, :, None])[:, :, 0]
    return vertices + offsets*PADDING


def obstacle(arrays, i):
    """A rim chord can belong to four triangles after welding. Pad each side first."""
    faces = arrays[f"obstacle_faces{i}"]
    _, counts = guide_tissue_boundary.edge_uses(faces)
    if not np.any(counts > 2):
        return arrays[f"obstacle{i}"], faces
    if not np.array_equal(faces, arrays[f"tissue_faces{i}"]):
        raise ValueError("Nonmanifold tissue constraint has no matching material faces.")
    upper, lower, panel = guide_tissue_boundary.paired_panels(arrays[f"base{i}"], faces)
    rim = guide_tissue_boundary.welded_rim(upper, lower, panel)
    xyz = arrays[f"closed{i}"]
    points = np.vstack((padded(xyz[upper], panel), padded(xyz[lower], panel[:, ::-1])))
    walls = guide_tissue_boundary.walls(rim, len(upper))
    return points, np.vstack((panel, panel[:, ::-1] + len(upper), walls))


def capture(rows, arrays):
    for i, row in enumerate(rows):
        v, f = guide_overlap.closed_geometry(row)
        arrays[f"closed{i}"] = v
        arrays[f"obstacle{i}"] = padded(v, f)
        arrays[f"obstacle_faces{i}"] = f
        arrays[f"tissue{i}"] = row.mesh.array(0)
        arrays[f"tissue_faces{i}"] = row.mesh.array(3)
        arrays[f"base{i}"] = row.base


def overlaps(request, snapshots, rows, table):
    output = []
    first = snapshots[-1].checkpoint.count if snapshots else 0
    for snapshot in snapshots:
        step = snapshot.checkpoint
        if step.enclosure:
            continue
        arrays = request.resources.skin[step.stage.data].arrays
        for i, key in enumerate(step.sources):
            vertices = arrays["closed"+str(i)]
            faces = arrays["obstacle_faces"+str(i)]
            bones = (table[r["entity"]] for r in rows[first:])
            output.extend(intersections(request.document, bones, vertices, faces, key))
    return output


def intersections(doc, bones, vertices, faces, key):
    from .outer_guide import bone_surface
    from .skin_avbd_capture import identity

    tissue = None
    for row in bones:
        v, f, _ = bone_surface(row)
        tolerance = max(np.linalg.norm(np.ptp(v, axis=0))*1.e-8, np.finfo(float).eps)
        if np.any(np.minimum(v.max(0), vertices.max(0)) - np.maximum(v.min(0),
            vertices.min(0)) <= tolerance):
            continue
        other = identity(row.identity)
        if tissue is None:
            tissue = guide_overlap.closed_solid(vertices, faces, key)
        yield from warning(doc, row.identity.owner, (other, key), (v, f), tissue, tolerance)


def warning(doc, owner, pair, geometry, tissue, tolerance):
    bone = guide_overlap.closed_solid(*geometry, pair[0])
    volume = guide_overlap.intersection_volume(bone, tissue, tolerance, *pair)
    if volume > 0:
        item = doc.registry.records.get(pair[1].partition("/")[0])
        names = [doc.object(owner).name, item.name if item else pair[1]]
        yield dict(sources=pair, names=names, volume=volume)
