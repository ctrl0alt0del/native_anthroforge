import numpy as np
import warp as wp


@wp.kernel
def segments(
    mesh: wp.uint64,
    orig: wp.array(dtype=wp.vec3),
    delta: wp.array(dtype=wp.vec3),
    face: wp.array(dtype=int),
    length: wp.array(dtype=float),
):
    i = wp.tid()
    norm = wp.length(delta[i])
    hit = wp.mesh_query_ray(mesh, orig[i], wp.normalize(delta[i]), norm)
    face[i] = -1
    length[i] = norm
    if hit.result:
        face[i] = hit.face
        length[i] = hit.t


class Skeleton:
    def __init__(self, parts):
        points = [a for a, _, _ in parts]
        offsets = np.cumsum([0] + [len(a) for a in points])
        self.points = np.vstack(points)
        self.faces = np.vstack(
            [f + start for (_, _, f), start in zip(parts, offsets[:-1], strict=True)]
        )
        self.owner = np.repeat(np.arange(len(parts)), [len(f) for _, _, f in parts])
        self.starts = np.cumsum([0] + [len(f) for _, _, f in parts])
        self.mesh = wp.Mesh(
            wp.array(self.points, dtype=wp.vec3), wp.array(self.faces.ravel(), dtype=int)
        )

    def cast(self, orig, delta):
        args = [wp.array(np.ascontiguousarray(x), dtype=wp.vec3) for x in (orig, delta)]
        face = wp.empty(len(orig), dtype=int)
        length = wp.empty(len(orig), dtype=float)
        wp.launch(segments, len(orig), [self.mesh.id, *args, face, length])
        return face.numpy(), length.numpy()
