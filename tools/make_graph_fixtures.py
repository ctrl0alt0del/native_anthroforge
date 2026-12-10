"""Build the procedural graph SCP fixtures through the graph editor's own pipeline.

Each shape is a closed signed-distance surface meshed by marching cubes, written as an OBJ, then
taken through the editor exactly as "New SCP from mesh" does: prepare, MCS, the default detail
level and rules, and explicit working and surface budgets for reproducible geometry. The identity is
derived from the shape's name. Rebuild whenever the `.afgraph` format changes:

    uv run --no-sync python tools/make_graph_fixtures.py
"""

import sys
import tempfile
import uuid
from dataclasses import replace
from pathlib import Path

import numpy as np
from skimage.measure import marching_cubes

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from anthroforge.application import graph_editor  # noqa: E402
from anthroforge.application import graph_editor_preparation as preparation  # noqa: E402
from anthroforge.application import graph_editor_shape as shape  # noqa: E402
from anthroforge.application.graph_shape import SurfaceSettings  # noqa: E402
from anthroforge.native.mesh import GeometryEngine  # noqa: E402

OUTPUTS = (ROOT / "tests" / "data" / "graphs", ROOT / "examples" / "graphs")
SPACING = 0.2
NAMESPACE = uuid.UUID("6f1d8a52-3c4e-4f0b-9a7e-2b5d0c9e7a11")
Segment = tuple[tuple[float, float, float], tuple[float, float, float], float]

CAPSULE: tuple[Segment, ...] = (((-3.0, 0.0, 0.0), (3.0, 0.0, 0.0), 1.0),)
BRANCHED: tuple[Segment, ...] = (
    ((-3.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.8),
    ((0.0, 0.0, 0.0), (2.5, 2.0, 0.0), 0.7),
    ((0.0, 0.0, 0.0), (2.5, -2.0, 0.0), 0.7),
)


def grid(low: float, high: float) -> tuple[np.ndarray, ...]:
    axis = np.arange(low, high, SPACING)
    return tuple(np.meshgrid(axis, axis, axis, indexing="ij"))


def capsules(points: tuple[np.ndarray, ...], segments: tuple[Segment, ...]) -> np.ndarray:
    offsets = np.stack(points, axis=-1)
    fields = []
    for start, end, radius in segments:
        a, d = np.asarray(start), np.subtract(end, start)
        t = np.clip((offsets - a) @ d / d.dot(d), 0.0, 1.0)
        fields.append(np.linalg.norm(offsets - a - t[..., None] * d, axis=-1) - radius)
    return np.min(fields, axis=0)


def rounded_box(points: tuple[np.ndarray, ...]) -> np.ndarray:
    half, rounding = np.array([2.5, 1.5, 1.0]), 0.3
    q = np.abs(np.stack(points, axis=-1)) - (half - rounding)
    outside = np.linalg.norm(np.maximum(q, 0.0), axis=-1)
    return outside + np.minimum(q.max(axis=-1), 0.0) - rounding


SHAPES = {
    "capsule": lambda points: capsules(points, CAPSULE),
    "box": rounded_box,
    "small_box": rounded_box,
    "branched": lambda points: capsules(points, BRANCHED),
}
# The box is built at half size, so its top face lies at z = 0.5 like the unit cube that tests
# placed membranes and points on before; meshing it at full size keeps the grid resolution.
# The small box stands in for the small cubes that tests attached as child bones.
SCALES = {"capsule": 1.0, "box": 0.5, "small_box": 0.1, "branched": 1.0}


def surface(field: np.ndarray, low: float) -> tuple[np.ndarray, np.ndarray]:
    """The zero level set, without the zero-area slivers marching cubes leaves."""
    vertices, triangles, _, _ = marching_cubes(field, 0.0, spacing=(SPACING,) * 3)
    corners = (vertices + low)[triangles]
    edges = corners[:, 1:] - corners[:, :1]
    keep = np.linalg.norm(np.cross(edges[:, 0], edges[:, 1]), axis=1) > 1e-9
    return vertices + low, triangles[keep]


def write_obj(path: Path, vertices: np.ndarray, triangles: np.ndarray) -> None:
    lines = [f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in vertices]
    lines += [f"f {a + 1} {b + 1} {c + 1}" for a, b, c in triangles]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build(engine: GeometryEngine, name: str, folder: Path) -> graph_editor.EditorState:
    low = -4.4
    path = folder / f"{name}.obj"
    vertices, triangles = surface(SHAPES[name](grid(low, -low)), low)
    write_obj(path, vertices * SCALES[name], triangles)
    session, state = graph_editor.start(engine, path)
    state = preparation.reprepare(session, state, target=9000)
    state = preparation.extract(session, state)
    state = shape.set_surface(session, state, SurfaceSettings(faces=1500))
    identity = replace(state.document.identity, uuid=str(uuid.uuid5(NAMESPACE, name)))
    return replace(state, document=replace(state.document, identity=identity))


def publish(state: graph_editor.EditorState, name: str) -> None:
    controls = len(state.document.graph.built["control_kind"])
    for folder in OUTPUTS:
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{name}.afgraph"
        graph_editor.save(state, target)
        print(f"{target.relative_to(ROOT)}: {controls} controls, {target.stat().st_size} bytes")


def main() -> None:
    engine = GeometryEngine()
    with tempfile.TemporaryDirectory() as folder:
        for name in SHAPES:
            publish(build(engine, name, Path(folder)), name)


if __name__ == "__main__":
    main()
