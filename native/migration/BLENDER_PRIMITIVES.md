# Blender 5.0.1 primitive/deformer provenance

AnthroForge 0.1.2 adapts the following Blender algorithms to owned arrays, immutable
construction records, and the existing C ABI. Blender objects, dependency graph,
operators, RNA and Python runtime are not compiled into or required by the application.
The adaptations are included in the corresponding AnthroForge source distribution.

Upstream revision: **v5.0.1**, reference executable build **a3db93c5b259**.
Original sources carry **GPL-2.0-or-later** notices; AnthroForge's adaptations are
distributed under **GPL-3.0-or-later**. Original attribution is retained in adapted
files. See the repository LICENSE and licenses/GPL-2.0.txt.

| AnthroForge implementation | Blender source / behavior |
| --- | --- |
| native/src/curves.cpp | [curve.cc](https://github.com/blender/blender/blob/v5.0.1/source/blender/blenkernel/intern/curve.cc): Bézier handles, vector/automatic handling and evaluation; aligned handles change only during explicit handle editing |
| native/src/curve_frames.cpp | curve.cc, [math_rotation_c.cc](https://github.com/blender/blender/blob/v5.0.1/source/blender/blenlib/intern/math_rotation_c.cc), displist.cc: minimum-twist frames, tilt and radius |
| native/src/hooks.cpp | [MOD_hook.cc](https://github.com/blender/blender/blob/v5.0.1/source/blender/modifiers/intern/MOD_hook.cc), object_hook.cc: binding transforms and per-point weights; since 0.5.2 standalone hooks call it with weights only (`native/construction.weighted_hook`) |
| native/src/solidify.cpp | [MOD_solidify_extrude.cc](https://github.com/blender/blender/blob/v5.0.1/source/blender/modifiers/intern/MOD_solidify_extrude.cc), math_vector.cc: Simple Solidify offsets, rims, normal correction, signed angles and clamping |

The adjacent `blender_501_sources.json` pins the SHA-256 and original attribution of
the inspected upstream files. These are algorithm sources, not runtime dependencies.
Body base construction and connected loft topology are AnthroForge implementations.
Generated quads use Blender 5.0.1 `mesh_tessellate.cc` and
`math_geom.cc:is_quad_flip_v3_first_third_fast` to choose their initial diagonal
when the fixed split would overlap. Their source hashes are pinned alongside the
other references. NaN Holding BV / Blender Authors, GPL-2.0-or-later.
Subsequent deformation retains the accepted triangulation; this is not adaptive
retessellation while editing. Concave-quad picking and connectivity reuse are
covered by `test_geometry_preparation.py`.
Connected adjacent loft seams deliberately differ from the reference Geometry Nodes
graph, which emitted disconnected strips. Complex Solidify, Blender animation and
shape-key systems are outside this release.

Compact reference data live in tests/fixtures/primitives. Their generators under tools
create in-memory reference scenes or read the two original anatomical .blend files
with automatic script execution disabled. They never save those .blend files.
The scene fixtures embed source paths and SHA-256 identifiers. Synthetic fixtures
record their Blender version/build. Comparison tolerances and exercised options are
explicit in test_solidify_parity.py.
Passing those cases qualifies the stated coverage, not every possible Blender scene.

## Removed in 0.5.2

Graph SCPs are the only SCP kind (docs/tasks/graph-scps-milestone-3-plan.md, stage D).
These adaptations were removed with the features that used them; their provenance
remains in git history:

- Part 1: `curve_deform.cpp` (curve deformation), `curve_body.cpp`, `loft.cpp` and
  `segment_chain.cpp` (the Segment Chain primitive and its Blender Curve-to-Mesh capture).
- Part 2: `lattices.cpp` (lattice deform), `curve_mapping.cpp` (custom falloff curves),
  `influence.cpp`, `shrinkwrap.cpp` (nearest-surface Shrinkwrap), and
  `simple_subdivision.cpp` with constant displacement. Their fixtures (`blender501_edges`,
  `blender501_shrinkwrap`, `blender501_simple`, the skeleton and skull primitive captures)
  and generators (`capture_deformer_edges.py`, `capture_shrinkwrap.py`,
  `capture_anatomy_primitives.py`) went with them.

`hooks.cpp` and `solidify.cpp` stay: standalone hooks and skeletal volumes use them.
`capture_primitive_parity.py` still writes the reference mesh that the solidify parity test
reads; its hook and lattice cases are no longer read.
