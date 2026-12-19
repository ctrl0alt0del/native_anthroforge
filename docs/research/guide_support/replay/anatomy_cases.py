"""Independent evaluations of span, disc and abdominal controls on the supplied data."""

import argparse
import json
import zipfile
from io import BytesIO
from pathlib import Path

import igl
import numpy as np
from body import gap_probe
from geometry import Review, chamber, closed_volume, length, material, spacer, span
from reconcile import screen


def rail(vertices, stations, up):
    indices = []
    for y in stations:
        rows = np.flatnonzero((vertices[:, 0] < -70) & (np.abs(vertices[:, 1] - y) <= .7))
        if not len(rows):
            raise Review("No eligible lateral rib sample")
        score = up * vertices[rows, 2] - .5 * vertices[rows, 0]
        indices.append(rows[np.argmax(score)])
    return np.array(indices)


def rib_pair(root):
    folder = root / "skeleton-v3/stl"
    upper, _ = gap_probe.read_stl(folder / "FMA8066.stl")
    lower, _ = gap_probe.read_stl(folder / "FMA8175.stl")
    stations = np.linspace(-130, -70, 7)
    a = upper[rail(upper, stations, -1)]
    b = lower[rail(lower, stations, 1)]
    v = np.linspace(0., 1., 5)[:, None, None]
    side = np.array([-1., 0., 0.])
    initial = span(a, b, v, 1.5, side)
    edited = span(a, b + [-6., 0., -4.], v, 1.5, side)
    return dict(upper=a[3], lower=b[3], initial=initial[2, 3], edited=edited[2, 3],
                max_motion=length(edited - initial).max(), fixed_error=length(edited[0] - a).max())


def facing(folder, key, pts, sign):
    vertices, faces = gap_probe.read_stl(folder / f"FMA{key}.stl")
    tree = igl.AABB()
    tree.init(vertices, faces)
    axes = np.zeros_like(pts)
    axes[:, 2] = sign
    rows = tree.intersect_ray(vertices, faces, pts, axes)
    if not all(rows):
        raise Review("Incomplete endplate coverage")
    hits = np.array([min(ray, key=lambda h: h[1]) for ray in rows])
    u, v = hits[:, 2:].T
    weights = np.column_stack((1 - u - v, u, v))
    return material(vertices, faces[hits[:, 0].astype(int)], weights)


def disc(root):
    folder = root / "skeleton-v3/stl"
    ref, _ = gap_probe.read_stl(root / "surface-muscles/stl/FMA16035.stl")
    center = (ref.min(0) + ref.max(0)) / 2
    t = np.arange(16) * np.pi / 8
    p = center + np.column_stack((16*np.cos(t), 12*np.sin(t), np.zeros(16)))
    upper = facing(folder, 13074, p, 1.)
    lower = facing(folder, 13075, p, -1.)
    v = np.linspace(0., 1., 5)[:, None, None]
    before = spacer(lower, upper, v, 1.)
    moved = upper + [2., 0., -1.]
    after = spacer(lower, moved, v, 1.)
    return dict(initial=before[2, 0], edited=after[2, 0], min_height=(moved - lower)[:, 2].min(),
                rim_error=max(length(after[0] - lower).max(), length(after[-1] - moved).max()))


def read_graph(root):
    with zipfile.ZipFile(root / "skeleton-v3/Intestinal-envelope.afgraph") as z:
        v = np.load(BytesIO(z.read("arrays/rest/vertices.npy")))
        f = np.load(BytesIO(z.read("arrays/rest/triangles.npy")))
    return 1000 * v.astype(float), f.astype(np.int64)


def cage_rows(p):
    low, high = p.min(0), p.max(0)
    bits = np.indices((2, 2, 2)).reshape(3, -1).T
    cage = np.where(bits, high, low)
    uvw = ((p - low) / (high - low))[:, None, :]
    weights = np.prod(np.where(bits[None], uvw, 1 - uvw), axis=2)
    ids = np.broadcast_to(np.arange(8), weights.shape)
    return cage, ids, weights, uvw[:, 0, 2]


def preserve_caps(q, f, s, target):
    mode = np.zeros_like(q)
    mode[:, 0] = 4 * s * (1 - s) * (q[:, 0] - q[:, 0].mean())
    volume = closed_volume(q, f)
    rate = closed_volume(q + mode, f) - volume
    if abs(rate) < 1e-8:
        raise Review("No volume freedom along the selected axis")
    gain = (target - volume) / rate
    corrected = q + gain * mode
    if not np.isclose(closed_volume(corrected, f), target, rtol=1e-10):
        raise Review("Volume residual exceeds tolerance")
    return corrected, gain


def edit_cage(box):
    angle = np.deg2rad(6)
    c, s = np.cos(angle), np.sin(angle)
    rotation = np.array([[1., 0., 0.], [0., c, -s], [0., s, c]])
    low = box[:, 2] == box[:, 2].min()
    pivot = box[low].mean(0)
    out = box.copy()
    out[low] = (box[low] - pivot) @ rotation.T + pivot
    out[~low, 0] = pivot[0] + 1.08 * (box[~low, 0] - pivot[0])
    return out


def abdomen(root):
    p, f = read_graph(root)
    target = closed_volume(p, f)
    box, ids, weights, s = cage_rows(p)
    before = material(box, ids, weights)
    q = chamber(edit_cage(box), ids, weights, f, box.mean(0))
    corrected, gain = preserve_caps(q, f, s, target)
    screen(p, f, corrected)
    cap = (s == 0) | (s == 1)
    return dict(reference_cm3=target/1000, moved_cm3=closed_volume(q, f)/1000,
                corrected_cm3=closed_volume(corrected, f)/1000, gain=gain,
                cap_error=length(q[cap] - corrected[cap]).max(),
                rest_error=length(p - before).max(),
                peak_motion=length(corrected - p).max())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    outputs = dict(span=rib_pair(root), disc=disc(root), envelope=abdomen(root))
    print(json.dumps(outputs, default=lambda x: x.tolist(), indent=2))
