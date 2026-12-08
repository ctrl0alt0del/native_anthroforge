# Graph-driven SCPs, graph-to-graph attachment and symmetric graphs

- Task branch: `codex/graph-driven-scps` (local only, in the `E:` checkout; not pushed)
- Integration branch: `main`
- Starting revision: `origin/main` at `60bea317` (0.4.9). All code paths below were checked
  against it.
- Status: the [0.5.0 specification](../specification_050.md) (milestone 1) was approved on
  2026-12-07 and implementation has started. Done: native MCS extraction with a Python binding
  (see "Milestone 1 implementation progress"). `PRODUCT.md` and `DESIGN.md` are drafted and
  await the user's review before any editor UI work.
- Release: milestone 1 ships as 0.5.0. Muscle Paint, previously 0.5.0, is postponed with no
  version; its documents were renamed to version-neutral names.
- Last updated: 2026-12-07 (local time)
- Active writer: Claude desktop session (implementation moved here from Codex).

## Outcome and acceptance

The user wants every SCP (bone) to carry a skeleton graph extracted with Mean Curvature
Skeletons (MCS), and the graph to be the bone's editing handle and its attachment target:

1. **Graph-driven SCP.** A bone mesh is deformed by its own graph: moving or scaling graph
   controls reshapes the bone. The initial guide surface is still built from the bone surface.
2. **Graph-to-graph attachment.** A child SCP attaches to a frame on its parent's graph *and*
   holds the joint with a frame on its own graph. After capture no surface is involved on either
   side. User correction, verbatim: "child scp not only attaches to parent graph but it also
   attaches by it's own graph - not surface".
3. **Children react correctly to graph updates of the parent.** This covers shape edits (node
   moves, cross-section scale) and graph structure changes (detail level).
4. **Symmetry.** Bilaterally symmetric bones (sacrum, vertebrae) must have symmetric graphs:
   - **Mirror half of a bone:** the user can replace a bone by one half mirrored across a plane.
   - **Mirror the graph:** a separate control makes the graph itself mirror-symmetric and turns
     on mirrored editing of the graph.
   - **The plane is the user's:** start from an automatic fit and let the user adjust it.

Accepted as is for now ("acceptable on this level"):
- Disc spacing has no explicit control; it changes only through bone shape edits.
- Graph frames have no twist.

These are the deferred items listed under limitations, not part of this task's acceptance.

Acceptance (targets taken from the prototype measurements below, on the BodyParts3D sacrum,
L5–L1 and hip bones):
- **Parent shape edits:** after bend, side or tall edits of a parent graph, every graph-attached
  child stays seated within 1 mm. After a ×1.25 cross-section scale, within 3 mm.
- **Edited child:** a vertebra whose own graph was edited stays seated within 2 mm. The right hip
  bent sideways (−4.4 mm, or −4.0 mm with thickening) is a known exception; see limitation 3.
- **Detail changes:** changing the parent's graph detail level keeps graph-attached children
  within 1 mm.
- **Round trips:** going to another detail level and back returns the edits to within 0.05 mm.
- **Symmetric graphs:** with graph mirroring on, the graph is exactly symmetric in topology and
  positions (to floating-point tolerance) at every detail level, and after any mirrored edit.
- **Undo:** each user gesture remains one undo step; persistence and asynchronous publication
  follow the existing contracts.

## Decisions and relevant files

### Confirmed by the user

1. The graph (not the bone surface) is the primary attachment target for SCP-to-SCP binding.
2. The child binds by its own graph frame, not by its surface (graph-to-graph, above).
3. Children must follow graph updates in the parent, including structure changes.
4. Users may mirror half of a bone. A separate control mirrors the graph and enables mirrored
   graph editing.
5. The mirror plane is user-adjustable, starting from an automatic fit.
6. Explicit joint gap/angle controls and twist are deferred.
7. Delivery runs in four milestones (below). Graph SCPs eventually become the only way to create
   and represent an SCP. Each milestone merges to `main` with a `dist` build.
8. Milestone 1 decisions (Q1–Q50) are the [0.5.0 specification](../specification_050.md). In
   short: in-app non-modal window; one standalone file per bone; native C++ from the start;
   stages Preparation → Graph → Shape, where an earlier-stage change warns and then resets later
   stages (no edit transfer); the designer only refines the MCS graph; a free per-bone mirror
   plane; node move/rotate/scale with local or FK rotation; identity and reserved fields for
   milestones 2–3.

### Milestone 2 decisions (interview 2026-12-08, Q1–Q20)

The [0.5.1 specification](../specification_051.md) holds them. In short:
- **Kind and storage:** a new primitive kind `GRAPH`. The whole `.afgraph` content is embedded
  as a project asset (Q1, Q2).
- **Geometry:** the deformed simplified surface is baked once on add or replace, and evaluation
  reads it like an imported mesh (Q3, Q14). Mirroring done in the editor is already in it (Q7).
- **Entry points:** Import mesh accepts `.afgraph`, and the editor gets "Add to document" for
  its current state, even unsaved. Either works as soon as a graph exists (Q4, Q15, Q18).
- **Placement:** the source file's own coordinates (Q5). The parent comes from the document and
  the 0.5.0 unmatched-parent queue is dropped (Q6). The name comes from the source (Q16).
- **Otherwise like any SCP:** deformers and thickness are allowed, and document mirror instances
  work unchanged (Q8, Q13).
- **Updating a bone:** "Replace source" takes a new `.afgraph` through the existing replacement
  flow (Q17).
- **Moved to milestone 3:** editing a document graph SCP, applying back, exporting `.afgraph`,
  the graph in the main viewport, and converting imported SCPs (Q9, Q10, Q12, Q19).
- **Release:** 0.5.1 (Q11), with the acceptance run of specification §6 (Q20).

### Milestone 3 decisions (interview 2026-12-08, Q1–Q51)

The [0.5.2 specification](../specification_052.md) holds them; the
[milestone 3 plan](graph-scps-milestone-3-plan.md) holds the work and the removal inventory.
Before the interview the user decided:
- graph node to graph node is the only attachment between SCPs
- graph deformation replaces the SCP deformer stack
- hooks become a standalone feature

In short:
- **Compatibility:** none for projects or `.afgraph` files. Pre-0.5.2 projects are refused,
  naming 0.5.1, and `.afgraph` moves to version 3 (Q1, Q12, Q13).
- **Entry:** only through the graph editor. Import mesh, the other kinds and every shape
  source are removed (Q2, Q3, Q14). Grouping SCPs are hierarchy only (Q22).
- **Storage:** the asset holds the prepared mesh, raw graph and Prepare settings; the SCP's
  fields hold rules, control edits and surface settings. Control channels are property
  targets (Q27, Q51).
- **Editing:** "Edit in graph editor" with apply-back, and a tree icon that shows the graph in
  the viewport with Shape-mode editing. One writer per bone; under 50 ms per drag frame
  (Q5, Q17, Q18, Q35).
- **Topology:** assessed and listed for approval, with no lock. A Prepare-stage rebuild
  recaptures with the automatic rule (Q4, Q15, Q16).
- **Joints:**
  - closest control pair at rest, storing both control identities and their relative
    transform
  - eyedropper overrides
  - a lever-arm frame
  - mirror-instance parents

  (Q6, Q9, Q19, Q20, Q23)
- **Hooks:**
  - a standalone object binding graph controls, free Curve points and handles, and free
    Points
  - per-element weights, added at evaluation
  - can follow a graph control
  - existing mirror logic
  - a bottom-bar panel, a Hooks section on each hookable object, and a tree category

  (Q7, Q21, Q28–Q34, Q43–Q45)
- **Removed:**
  - Lattice, Shrinkwrap, Subdivision, Displace and thickness (Q8)
  - SCP surface attachment and its options
  - shortcut attachment policies
- **Surfaces:**
  - Guides keep using SCP surfaces.
  - AttachedPoint is removed in favour of "Place on guide".
  - AttachedCurve, tissue goals and catalogue regions move to guide layers; regions also stay
    on SCP surfaces.
  - The picker drops SCP surfaces. Read-only uses stay.

  (Q24, Q37–Q42, Q46–Q49)
- **Kept and adapted:** Update Skeleton from Project and Import Anatomy from Project (Q50).
- **Delivery:**
  - one release, 0.5.2 (Q11)
  - fixtures and hooks first, then delete by area (Q10)
  - `ec303eb3` stays unlanded, and AF-45 is narrowed (Q25)
  - procedural `.afgraph` fixtures (Q26)
  - the already-broken old calls are ported (Q41)
  - nine acceptance steps (Q36)

### Milestone 3 architecture (interview 2026-12-08, A1–A12)

[architecture_052.md](../architecture_052.md) holds the design; every recommendation was
accepted. In short:
- **Hooks (A1, A7):** `Hook` replaces `Control` and owns its bindings. Three `Hookable`
  providers (graph controls, curve elements, Points) add offsets inside their own evaluation,
  computed by the shared `af_hook` batch.
- **Control identity (A2):** derived from the immutable raw graph (key node; branch key nodes
  plus ordinal, nearest by arc length when ordinals shift). No stored table. Rejected: ids
  stored in `.afgraph` and threaded through every prune, merge and slide.
- **Derived data (A3):** prepared graph, built graph, rest surface and binding live in a runtime
  `GraphSkinCache`, rebuilt on open. Saving the rest surface is the fallback if the measured
  cold open is too slow.
- **Ports (A4):** a new `graph` port. Child poses and hook frames read `parent.graph`, never
  `parent.geometry`.
- **Reconciler first (A5):** AF-45 is built in stage 0 with six strategies; the topology
  assessment is the reconciler on a candidate document. Rejected: per-operation handling
  first, which rewrites the removed code twice.
- **Editor bridge (A6):** command-guard hold; Apply runs candidate → assessment → one
  transaction.
- **Control channels (A8):** `["construction", "controls", <ControlKey>, field]` for `dx dy dz
  scale`. Drivers write authored values; no separate driven layer.
- **Guide relocation (A9):** `GuideLandmark` for AttachedCurve bound points and tissue goals; a
  `GUIDE_LAYER` role for supports and regions.
- **Kernel (A10):** a graph frame rule inside the existing 28-double record (two control
  indices as integral doubles, the 16-double relative transform). `HINT`, `FLOW` and
  `EDGE_FLOW` are deleted; checked that `EDGE_FLOW` has no producer once `FLOW` is gone.
- **Group children (A11):** plain hierarchy, no joint; a joint is captured on reparenting
  under a graph SCP.
- **Drag path (A12):** the existing Live inline policy; over budget, `geometry` is demoted to
  the worker first.

### Milestones (confirmed order, 2026-12-07)

1. **SCP graph editor.** Input a mesh; output it as an SCP with a graph. The editor opens in its own
   window but is part of the application, not a standalone tool. `Main.qml` already hosts a second
   top-level `Window` (Reconstruction) in the same QML engine, which is the pattern to follow.
   Mesh input reuses the native importer (`af_mesh_import`: OBJ, STL, PLY, units, Y-up).
2. **Graph SCPs in the workspace.** Add graph SCPs directly to the document. The attachment
   framework is unchanged at this stage: graph SCPs take part through their surface, like any
   other SCP.
3. **Graph attachment, and the graph SCP as the only SCP.** Add graph-to-graph attachment to the
   framework and remove every other way to create an SCP (`IMPORTED`, `LOFT`, `BODY`,
   `SEGMENT_CHAIN` primitives today).
4. **Fast guide-surface update through graph attachment.** Use the shared graph deformation to make
   guide updates fast (hypotheses under "Earlier feasibility review").

Observed property that shapes milestones 2 and 3: the SCP surface topology does not depend on the
graph. Changing the detail level, pins, removes or merges changes only vertex positions (the
skinning is rebuilt on the same triangles). Existing surface bindings therefore stay valid across
graph-structure changes. Only a change of the surface resolution itself changes topology.

### Contract conflicts

D2–D4 are resolved for milestone 1 by the specification. D1 is resolved for milestone 3 by
[specification_052.md](../specification_052.md) §4.3: graph structure edits re-project joints,
and topology changes are assessed and listed for approval, with no hard lock (Q4, Q15, Q16).

- **D1, structure changes vs the topology lock (milestone 3). Resolved 2026-12-08, see above.** [primitives_012.md §4.1](../primitives_012.md)
  disables topology-changing edits while an SCP has children or incoming surface attachments, and
  excludes automatic remapping through 1.0. The prototype instead:
  - re-projects graph joints automatically when the graph structure changes
  - recaptures surface bindings when the simplified surface changes

  For graph attachments the remap is deterministic: re-project the captured rest joint onto the new
  graph. Recommendation:
  - allow graph-structure changes for graph-only dependents, re-projecting them
  - keep the existing lock for surface dependents (Fibers, Anchors, VCP constraints, surface-mode
    children), which applies only to surface-resolution changes: graph-structure changes keep the
    surface topology (see "Milestones")
- **D2, plane representation. Resolved for milestone 1:** a free per-bone plane (point and
  normal in bone-local coordinates) stored in the graph SCP file. The relation to the document
  contract below is decided in milestone 2. Original analysis: `MirrorRule` and `SymmetricHalf`
  ([core/mirroring.py](../../src/anthroforge/core/mirroring.py)) support only a document X/Y/Z
  plane plus a shift. The 0.3.5 contract ([specification_035.md](../specification_035.md) §1)
  excludes rotated planes. The user asked to "adjust the plane". Recommendation:
  - v1 uses `SymmetricHalf` (axis + shift), defaulting to one shared body midline plane
  - a tilted per-bone plane needs a contract extension, because 0.3.5 mirror instances must stay
    strict reflections through one plane

  Evidence: the forced X = 0 plane gives a mirror residual only 0.15–0.5 mm worse than each bone's
  best-fit plane (table below).
- **D3, persistence. Resolved:** specification §8 (raw graph, rules, edits, built results; open
  never re-runs MCS; only weights are recomputed). Original analysis: store the graph as authored SCP data and never re-run MCS on open:
  - raw graph (nodes, edges, node↔vertex correspondence)
  - detail level and pin/remove/merge rules
  - control edits
  - mirror settings

  MCS output depends on floating-point order, so it is not a reproducible derived value. This is a
  project-schema change.
- **D4, MCS implementation. Resolved:** native C++ port of the prototype MCS. Original
  analysis: port the prototype's own MCS (plain code, no dependency) to native
  C++. CGAL's `Mean_curvature_flow_skeletonization` is GPL or commercial; check the licence before
  using it.

### Where it fits on `main`

- **Attachment kind.** [core/entities.py](../../src/anthroforge/core/entities.py) `Attachment`
  allows:
  - `parent_mode`: `SURFACE_NEAREST`, `OBJECT_ORIGIN`
  - `child_mode`: `FACE_CENTER`, `VERTEX_NEAREST`, `OBJECT_ORIGIN`

  Add `GRAPH` to both. `OBJECT_ORIGIN` is already a frame-only parent mode with no surface query;
  `GRAPH` is the same idea with indexed graph frames.
- **Actor-independent propagation.**
  [core/attachment_graph.py](../../src/anthroforge/core/attachment_graph.py) has
  `Source`/`Consumer`/`PointSum`, dependency waves and
  `FrameRule {ORIGIN, HINT, FLOW, EDGE, EDGE_FLOW, SMOOTH_EDGE}`. Add `FrameRule.GRAPH`.
- **Native kernel.** [native/attachment_math/operations.hpp](../../native/attachment_math/operations.hpp)
  `resolve()` builds a `Support {position, axes}` per frame rule (`op[3]`), and `place()` applies
  the 28-double record:
  - parent triangle 0–2
  - barycentric 3–5
  - flow 6–11
  - hint 12
  - offset 15
  - child origin 18
  - child axes 21/24

  A graph rule needs a new source buffer of per-sample graph frames, and a child-side graph frame
  (see the math below).

  [native/attachment_math/README.md](../../native/attachment_math/README.md) describes the CPU/CUDA
  tables and retained plans.
- **Mirroring.** The [0.3.5 contract](../specification_035.md) and
  [architecture §0.3.5](../architecture.md):
  - Source-linked mirror instances are strict reflections with no second solver. A bilateral pair
    (left/right hip) stays a mirror instance of the source bone, as in the prototype.
  - `SymmetricHalf` and [application/symmetric_paths.py](../../src/anthroforge/application/symmetric_paths.py)
    already implement "author one half, generate the reflected half read-only" for curves. Mirror
    half of a bone and graph mirroring follow the same pattern for meshes and graphs.
- **Imported meshes.** [primitives_012.md §2.4](../primitives_012.md): the source mesh stays
  unchanged and evaluation determines its shape. So mirror half of a bone must be a
  non-destructive construction step, not an edit of the source mesh.
- **Guide-update context.** The earlier feasibility review is summarised below; see also
  [guided-surface-update-optimization.md](guided-surface-update-optimization.md) and
  [guided-surface-scp-profile-results.md](guided-surface-scp-profile-results.md) on `main`.

### Earlier feasibility review (code read on `main` 0.4.9, no changes made)

There is no hard blocker:
- **Pose slots.** The native kernel works on generic 4×4 pose slots, so graph frames can be extra
  slots that the SCP writes.
- **Graph-shaped primitives.** Most primitives are already graph-shaped (`SEGMENT_CHAIN`, `BODY`
  and `LOFT` are curve- or chain-based). Only imported meshes need MCS.

Design rule: bind to graph *samples* (branch, arc length s, local offset), not only discrete
nodes. Node-only frames give lever-arm errors when a branch bends between nodes.

Expected effect on fast guide update. These are hypotheses to measure, not results:
- **Enclosure is preserved by construction.** The bone, its children and the guide move under one
  continuous deformation, so crossings are needed only at joints where several SCP fields blend.
- **Captures survive topology changes.** They are keyed by graph identity, not SCP mesh topology.
- **Child placement can run early.** It can run on graph frames before any mesh is regenerated.

What it will not fix:
- **Enclosure replay.** The measured 165 s sternum edit is mostly ordered enclosure replay, which
  the separate construction-vs-resolution trigger split addresses.
- **Geodesic jobs.** Exact geodesic jobs stay.
- **Audits.** An audit is still required in joint regions.

Risks:
- **Persistent node IDs.** Topology changes need persistent node IDs; pruning merges already record
  absorption.
- **No twist.** Twist is missing.
- **Flat bones.** They need anisotropic section scale.
- **Other deformers.** Hook, Lattice, Thickness and boolean edits are outside the shared
  deformation.
- **Reflected frames.** They need a handedness check.

## Current state

### Milestone 1 implementation progress

**1. Native MCS extraction: done, committed in `9b4b52d5`.**
- Native code:
  - `native/src/skeleton.hpp` (settings, raw graph, `version = 1`)
  - `skeleton_math.hpp` (vector helpers)
  - `skeleton_poles.cpp` (input validation, k-d tree, shrinking-ball poles)
  - `skeleton_flow.hpp/.cpp` (flow state and connectivity surgery)
  - `skeleton_contract.cpp` (cotangent Laplacian and PCG contraction step)
  - `skeleton_meso.cpp` (meso-skeleton to curve graph, `extract`)
  - `skeleton_api.cpp` with the C API in `native/include/anthroforge/skeleton.h`
  - build in `native/skeleton.cmake`
- Python: `src/anthroforge/native/skeleton.py` (`extract`, `default_settings`, `RawGraph`),
  registered in `GeometryEngine._skeleton_signatures`.
- Tests: `native/tests/skeleton_test.cpp` (ctest `native_skeleton`) and
  `tests/test_native_skeleton.py`. Both check a capsule (axial tree; every input vertex owned
  by exactly one node), determinism, rejection of open and inverted meshes, and settings.
- **A faithful port, not a re-implementation.** It keeps the prototype's order of operations so
  results match bit for bit:
  - insertion-ordered vertex-face sets and edge lists
  - stable sorts
  - per-row Laplacian summation order
  - the same matrix-free PCG
  - `length()` reproducing V8's `Math.hypot` (max-normalised Kahan sum)

  A faster solver (for example a sparse Cholesky factorisation) would change the bits, so the
  prototype graphs would no longer serve as references.
- Input contract: a closed, consistently oriented, outward-facing triangle mesh. Violations are
  reported, not repaired; repair belongs to the Preparation stage.
- **Evidence (2026-12-07, Release, clang-cl):** on the seven BodyParts3D bones, with the welded
  meshes the prototype feeds to `MCS`, native and JS give identical iterations, edges and
  correspondence, and node positions differ by exactly 0.

  | Bone | Vertices | Iterations | Nodes | JS (Node 22) | Native |
  |---|---|---|---|---|---|
  | Sacrum | 4,486 | 101 | 404 | 5,180 ms | 1,685 ms |
  | L5 | 4,500 | 122 | 257 | 3,418 ms | 1,082 ms |
  | L4 | 4,500 | 111 | 318 | 4,459 ms | 1,461 ms |
  | L3 | 4,500 | 106 | 262 | 3,659 ms | 1,174 ms |
  | L2 | 3,473 | 163 | 316 | 4,898 ms | 1,603 ms |
  | L1 | 4,499 | 152 | 264 | 3,959 ms | 1,271 ms |
  | Right hip | 4,858 | 45 | 284 | 2,883 ms | 952 ms |

  Every bone meets the ≤ 2 s target (specification §10), but the sacrum is within 0.32 s of
  it. Time grows with the iteration count. Any speed-up must keep the result bit-identical,
  or the reference graphs must be re-reviewed.

**2. Native graph stage: done, committed in `5a945b1c`.** Ports `prepareGraph`, `pruneOrder` /
`buildAtLevel` (with protect, suppress and collapse rules), `branchesFromG` and the controls.
- Native code (namespace `af::bone_graph`):
  - `native/src/bone_graph.hpp` (rules, graph, branches, keys, controls, node homes)
  - `bone_graph_prepare.cpp` (tiny-edge merge, vertex areas, node radii, chains)
  - `bone_graph_prune.cpp` (leaf ranking with the pinned-sibling extension, tidy and marked
    passes, `prune_order`, `build`)
  - `bone_graph_branches.cpp` (smoothing, resampling, tangents, kinds, importance, controls)
  - `bone_graph_api.cpp` with the C API in `native/include/anthroforge/bone_graph.h`
  - `native/src/ordered_set.hpp`: `af::OrderedSet`, an insertion-ordered set with ECMAScript
    `Set` semantics; the MCS flow (`skeleton_flow.hpp`) now uses it too.
- Python: `src/anthroforge/native/bone_graph.py` (`PreparedGraph` with `vertex_nodes`, `order`
  and `build`; `Rules`; `BuiltGraph` holding the copied arrays).
- Rules refer to raw node ids, so they survive rebuilds at another detail threshold.
- Same faithful-port rule as MCS: the JS iteration order of `Set`s and arrays is kept.

**3. Native graph skinning: done, committed in `5a945b1c`.** Ports `SkelModel` and extends it with the
specification's per-control rotation, width and thickness (§6.1).
- Native code (namespace `af::bone_skin`): `native/src/bone_skin.hpp`, `bone_skin_bind.cpp`
  (anchor projection on the home branch, Gaussian graph-geodesic weights),
  `bone_skin_axes.cpp` (node frames), `bone_skin_deform.cpp` (Hermite displacement and
  smoothstep scale interpolation, slerp of rotations, minimal rotation, radial-only scales),
  `bone_skin_rotation.hpp` (quaternions), `bone_skin_api.cpp` with the C API in
  `native/include/anthroforge/bone_skin.h`.
- Python: `src/anthroforge/native/bone_skin.py` (`Binding` with `anchors`, `axes` and `deform`).
  Control values are one row per graph control (`CONTROL_FIELDS`): displacement, rotation vector,
  uniform scale, width and thickness.
- **Node frames (user decision 2026-12-07: principal axes).** Width is the major principal axis
  of a control's own points in its cross-section plane, thickness the minor one (specification
  §6.1). Points are shared between the two surrounding controls with the skinning smoothstep
  weights. A first version gave each point to the nearest control only; on a 2:1 flattened capsule
  whose skeleton wanders sideways, that left some controls with one-sided point bands. Sections
  whose eigenvalue gap is under 2% of their sum count as round and take the nearest control's
  axis on the branch.
- **Rotation** is a world-space rotation vector, applied about the deformed control after the
  minimal rotation of the tangent; rotations blend by slerp with the skinning smoothstep. This is
  the local mode. FK is item 4.
- **Displacement slopes (added with FK; user decision 2026-12-07: keep them; specification §6.2).**
  - *Old:* the prototype blends neighbouring control displacements with smoothstep only. That is
    cubic Hermite with zero slopes, so the deformed centreline keeps its rest direction at every
    control and turns only between them. Frames follow the centreline, so cross-sections wobble
    whenever neighbouring controls move by different amounts.
  - *New:* the same Hermite blend with slopes at the controls: the weighted harmonic mean of the
    two adjacent secants, `(a·|b| + b·|a|) / (|a| + |b|)`, and the one secant at a branch end. It
    is zero when either secant is zero or they oppose, so a lone moved control gets the
    prototype's result bit for bit, with no ripple. Linear motion stays linear.
  - *Rejected:* Catmull-Rom (central-difference) slopes. They are as good for FK, but moving one
    control dips its far neighbours' segments by about 7% of the move.
  - *Rejected:* frames from control-level tangents with the old positions. The centreline would
    still step, by up to about 9% of the control spacing × |I − R|.
- **Exactness:** with zero rotation, equal width and thickness and zero slopes, the arithmetic is
  the prototype's. Rest, uniform moves and lone-control moves match JS to 1e-12 mm. The
  prototype's demo edits move all 30 controls by random amounts up to 10 mm, so their slopes are
  not zero; they now differ from JS by 2.3–3.7 mm. With the slopes forced to zero, the comparison
  matches to 1e-12 mm again, so the slope term is the only difference.
- A point whose source vertex is unknown (`-1`) or outside the graph's mesh is projected on
  every branch, as in the prototype.
- **Evidence (2026-12-07, Release, clang-cl), against the JS prototype:**
  - Graph stage, 35 scenarios (7 bones × default threshold 3, all detail at 0, coarse at 10,
    surface ranking, and a rule set with protect, suppress, collapse, tidy 1 and spacing 0.05):
    pruning order, scores, branches, samples, tangents, arc, keys, controls and vertex owners
    are identical. Prepare takes 0.2–0.3 ms; order and build 0.3–1.4 ms each.
  - Skinning, 7 bones with the prototype's demo edits: anchors identical; rest and edited
    positions within 8e-13 mm of JS (target 1e-6); rest pose reproduces the input within
    1.3e-12 mm.

    | Bone | Points | Bind native / JS | Deform native / JS |
    |---|---|---|---|
    | Sacrum | 4,486 | 11 / 69 ms | 0.45 / 12.8 ms |
    | L5 | 4,500 | 9 / 32 ms | 0.35 / 6.0 ms |
    | L4 | 4,500 | 7 / 30 ms | 0.37 / 5.3 ms |
    | L3 | 4,500 | 8 / 26 ms | 0.30 / 4.7 ms |
    | L2 | 3,473 | 5 / 15 ms | 0.30 / 4.7 ms |
    | L1 | 4,499 | 8 / 28 ms | 0.33 / 5.2 ms |
    | Right hip | 4,858 | 8 / 21 ms | 0.32 / 5.0 ms |

    Deformation is far inside the ≤ 16 ms interactive target (specification §10). With rotation,
    width, thickness and slopes it takes 0.39–0.74 ms; bind with node frames 6–11 ms.
  - Node frames on the right hip bone: on all 12 controls of the iliac wing (upper 30% of the
    bone), the thickness axis is within 27° of the wing's plane normal (|dot| 0.89–1.00) and the
    width axis lies in the blade. Inspected in a view along the wing normal.

**4. FK rotation: done, committed in `5a945b1c`** (specification §6.1; user decision 2026-12-07: graph-centre
root).
- Native code: `native/src/bone_skin_fk.cpp`.
  - It builds a control graph from the branch segments between consecutive controls.
  - Default root: the eccentricity minimum by Dijkstra, with ties to carried surface (mesh
    vertex area through node homes, shared like skinning), then to the lower id. The built
    skeleton now keeps the vertex areas for this.
  - Loops: a segment lies on a cycle when its ends stay connected without it.
  - Downstream part: what the root reaches only through the control.
- C API: `af_bone_skin_fk_root`, `af_bone_skin_in_loop` and `af_bone_skin_fk_rotate`, on the built
  graph handle. Python: `bone_skin.fk_root`, `in_loop` and `fk_rotate` (root defaults to
  `fk_root`).
- An FK edit writes plain control values:
  - Carried controls are rotated rigidly about the deformed control.
  - Each turned control's rotation becomes `R · S · B_old · B_new⁻¹`, where `B` is the bend at its
    sample. At a junction the per-branch results are averaged.
  - The control itself turns as local rotation does, and its position is the pivot.
  - A free end with nothing downstream therefore gets the local rotation (to 1e-12).
- **Evidence (2026-12-07):**
  - Capsule (radius 1.5, length 10): FK by 60–90° at a mid control keeps every upstream value
    bit for bit. Downstream points stay within 0.007–0.027 of the rigid motion, measured 1.5
    or more from the pivot. Upstream points move by at most 0.005–0.014 (Gaussian tails).
  - Right hip bone (281 mm diagonal), FK of 30° at the control next to the root, which carries
    the iliac wing (14 of 25 controls) while the obturator loop stays still:
    - Downstream deviation from rigid: median 0.31 mm, p95 1.09 mm, max 2.1 mm. Upstream: median
      0, max 2.5 mm, in the joint's Gaussian band.
    - With the prototype's zero slopes the same edit deviates by a median of 5.4 mm and a max of
      15.6 mm. Inspected as a per-vertex deviation map.
  - FK takes under 0.1 ms on the capsule.
  - Loop coverage on the reference bones: L5 has 11 of 12 controls in a loop and the sacrum 28
    of 30, because the foramina join their rings. FK is therefore practical only on tree-like
    parts, such as the iliac wing.

**5. Moved rest points: done, committed in `5a945b1c`; replaced by item 19** (specification §5.2; user decision 2026-12-07: junctions
and handles, never ends).
- Native code: `native/src/bone_graph_rest.cpp`.
  - `move_rest` runs at the end of `build`. The rules carry `moves`: raw node → rest offset.
  - `rest_move` solves for the offset that puts a control on a target.
  - The branch helpers `cumulative`, `sample_tangents` and `sample_at` are now shared, with
    unchanged arithmetic.
- C API: `AfBoneGraphRules` gains `moved`, `moved_offsets` and `moved_count`;
  `af_bone_graph_rest_move` is new. Python: `Rules.moves` and `PreparedGraph.move_rest(threshold,
  rules, control, target)`, which returns new rules.
- Model:
  - A move bends sample positions by bumps. Arc lengths, tangents and lengths are recomputed;
    control and interior-node arcs are remapped piecewise linearly.
  - Handles take the offset at their own arc. They may sit off the resampled polyline by the
    interpolation error, a second-order fraction of the offset.
  - A control's position is linear in its anchor's offset, so the solve is exact with one unit
    probe.
- A first version gave every bump the control spacing as its width. Because the anchor node sits
  slightly off its handle, a move then nudged the neighbouring handles by up to 9% of the move.
  Bumps now reach exactly to the neighbouring controls on each side, so other controls stay
  exactly in place.
- **Evidence (2026-12-07):**
  - Capsule: a handle lands within 1e-16 of its target and every other control is bit-identical.
    A second move on the neighbouring handle leaves the first exactly in place. The moved graph
    still reproduces the rest surface (4e-15).
  - Right hip bone: a junction moved by 4% of the diagonal and a ring handle moved by 4% land
    exactly. Every other control is unchanged, branch ends sit exactly on their keys, and the
    rest surface is reproduced within 1e-12 mm. Builds at thresholds 0 and 10 accept the same
    moves. Inspected as before-and-after rest graphs: the junction's three branches bend
    smoothly to meet it, and the handle bends only its stretch of the ring.
  - A rest move takes 0.53 ms on the hip bone (one build plus two applications); a build with
    moves takes 0.52 ms.
  - With no moves, the graph comparison against JS is still identical on all 35 scenarios.

**6. Preparation mesh checks, repair and reduction: committed in `08406202`** (specification §4.1).
- Native code (namespace `af::bone_mesh`):
  - `native/src/bone_mesh.hpp`
  - `bone_mesh_check.cpp` (edge uses, fans at vertices, signed volume, pieces largest first)
  - `bone_mesh_repair.cpp` (grid weld, face and vertex cleanup, orientation by spreading across
    manifold edges, centroid-fan hole filling)
  - `bone_mesh_api.cpp` with the C API in `native/include/anthroforge/bone_mesh.h`
  - Everything works on `af_mesh` handles. Reduction reuses `af::blender_mesh::decimate`.
- Python: `src/anthroforge/native/bone_mesh.py`, with `check`, `weld`, `pieces`, `piece`,
  `repair` and `reduce`; `Report`; `RepairSettings`; and `WORKING_FACES = 9000`.
- The importer does not weld: an STL arrives as a triangle soup with one vertex per corner, so
  welding is the first repair step.
- Repair orients before filling holes because a hole's rim is a directed loop only once its
  neighbours agree. It orients again afterwards, so the outward side of a formerly open piece
  is decided on the closed result. Filling first left holes next to flipped faces unfilled.
- **Evidence (2026-12-07):**
  - The seven raw BodyParts3D STLs need only welding, which merges 17k–111k corner copies. After
    repair each is one closed, manifold, outward piece, in 19–127 ms.
  - Reduction to 9,000 faces keeps every bone closed and manifold, with a volume change of 0 to
    −0.08% (sacrum, 44,416 faces, 86 ms).
  - The whole native pipeline runs on every bone: raw STL, repair, reduce, MCS, graph.
    Preparation takes 36–281 ms and MCS 0.87–1.61 s, under the 2 s target.
    - These working meshes come from Blender's decimator rather than the prototype's pyvista
      reduction. Their graphs therefore differ from the prototype's (for example 6 branches on
      the hip instead of 8).
    - The prototype comparisons stay valid, because they feed both implementations the same
      mesh.

**7. Source identity and the preparation operation: committed in `34f1e5f1`** (specification §4.1).
- `src/anthroforge/application/graph_preparation.py` is the one Preparation operation:
  `import_source` (native import plus named sources), `default_identity`, and `prepare`
  (select the named source, repair, select the piece, reduce when closed).
  - `SourceIdentity(kind, name, piece)`: kind is `object`, `group` or the whole file.
  - `Preparation` holds the piece count, the repaired bone and its report, and the working mesh
    with its reduction check. `ready` says whether MCS can run.
  - A bone that stays open is not reduced and keeps its report, so the editor can stay in
    Preparation.
- OBJ names are read in Python (`read_labels`). The native reader (igl `readOBJ`) drops `o` and
  `g` lines, so the Python reader counts faces the same way: one face per line whose first word
  is `f`. Faces before the first name get the empty name. `import_source` refuses a file whose
  label count differs from the imported face count.
  - Rejected: extending the native reader, because it would need a string-returning C API for a
    text scan that is not numerical work.
- Native `af_bone_mesh_faces` selects faces by a label per polygon, before triangulation, so a
  quad is kept or dropped whole.
- **Evidence (2026-12-07):**
  - Tests cover two named objects (triangles and quads), groups without objects, unnamed pieces
    as the fallback, an unknown name, a missing piece, a bone that stays open, and an STL.
  - The seven raw STLs go from import to a ready working mesh in 34–306 ms.
  - Reading the names of a 496k-face, four-object OBJ takes 196 ms, against 1.2 s for the native
    import.

**8. Mirror plane fit and residual: committed in `bef6bedc`** (specification §4.2).
- Native `af::bone_mirror` in `native/src/bone_mirror.hpp` and `bone_mirror.cpp`. The C API is
  `af_bone_mirror_fit` and `af_bone_mirror_residual` in `native/include/anthroforge/bone_mirror.h`.
- Python: `src/anthroforge/native/bone_mirror.py` (`Plane`, `Residual`, whose `better_side`
  gives the default source side; `fit`, `residual`). Preparation adds `Mirror(plane, side)`,
  `fit_mirror` and `mirror_residual`, which need a bone that passed preparation.
- Approach: reflect the vertices, match each to the nearest surface point, improve the plane, and
  repeat from each of the three principal planes, keeping the lowest residual.
  - Rejected: the paper's closed-form point-to-point plane update. It needed up to the 50-step
    limit, with a fit of 0.26–0.88 s, against 4–25 Gauss-Newton steps and 0.11–0.35 s. The
    planes agree within about 0.2°.
  - Rejected: a fixed movement tolerance. Trimming and switches between nearest triangles keep
    the plane moving about 1e-4 of the diagonal, so refinement stops when the residual stops
    improving and keeps the best plane.
  - The nearest-point queries are serial: `af_native` does not link OpenMP. The timings below
    meet the budget without it.
- **Evidence (2026-12-08):**
  - A bent, flattened capsule with one mirror plane, placed by an arbitrary rotation and shift:
    the fit recovers the plane within 1e-7 with a residual below 1e-7.
  - On the five lumbar vertebrae and the sacrum the fit finds the mid-sagittal plane, tilted
    0.8–3° from the atlas x = 0 plane. It lies 0.2–0.9 mm from it, with a lower residual
    (0.81–1.46 mm against 1.04–1.67 mm).
  - The right hip bone has no mirror plane; its best fit leaves 12.8 mm against a 281 mm
    diagonal.
  - The fit takes 112–345 ms. A residual for a plane the user moves takes 4.6–8.5 ms, within a
    16 ms frame.

**9. Mirror half: committed in `2e9bd1fd`** (specification §4.3).
- `af_bone_mirror_half` in `native/src/bone_mirror_half.cpp`; Python `bone_mirror.half` and
  Preparation's `mirror_half(preparation, mirror)`.
- It reuses `af::blender_mesh::half`, the bisect behind skin symmetry, and the bone mesh weld and
  cleanup. The skin-symmetry mirror itself was not reused: it assumes an open quad skin and
  flattens everything on the far side onto the plane.
- `native/src/bone_mesh_handles.hpp` now shares the handle-to-soup conversion and report writing
  between the bone C interfaces.
- **Evidence (2026-12-08):**
  - On the five lumbar vertebrae and the sacrum, both sides give one closed, manifold piece in
    19–24 ms, welding 185–277 seam vertices. The result reflects onto itself within 1e-17 m.
    Volume changes by 0.35–1.6% against the full bone, with opposite signs for the two sides.
  - The right hip bone, which has no mirror plane, fails the check, as it should.

**10. Graph mirroring with mirrored editing: committed in `e98f6c8b`** (specification §5.3).
- Native code:
  - `native/src/bone_graph_mirror.cpp`: construction, twin paths and control twins.
  - Pair-aware pruning and merges in `bone_graph_prune.cpp`.
  - Midline cycle starts in `bone_graph_prepare.cpp`.
  - `Graph` gains `mirror` and `twin`; `Skeleton` gains `control_twin`.
  - The C API adds `af_bone_graph_mirror`, `af_bone_graph_twins` and
    `af_bone_graph_control_twins`.
- Python:
  - `PreparedGraph.mirrored`, `twins`, and `BuiltGraph.control_twins`.
  - `src/anthroforge/application/graph_mirroring.py` holds the mirrored editing rules: reflected
    rows, midline rows, `symmetrize` after any edit (FK included), closed rules, and mirrored
    rest moves.
- Problems found and fixed while qualifying:
  - **Twin skipped:** a leaf ending on a midline junction shares that junction with its twin, so
    the overlap test that detects self-symmetric branches had skipped the twin. Only branch
    bodies are compared now.
  - **Cycle keys:** a pure cycle's key was its lowest node id, often off the midline, so its
    controls had no twins.
  - **Disconnection:** mirroring split 4 of the 6 symmetric reference bones into 2–3 parts,
    because the source side met the midline through far-side nodes just off the plane. The plane
    points of each far region are now linked.
- **Evidence (2026-12-08):**
  - On the five lumbar vertebrae and the sacrum, with and without mirror half, every build at
    thresholds 0, 1, 2, 3, 5, 10 and unlimited is connected. Every control has a twin, and twins
    lie within 5.1e-16 m of each other's reflections. Mirroring takes 0.2–0.6 ms.
  - Inspected as plotted graphs (L3 and the sacrum, thresholds 0 and 3): arms, foramen rings and
    sacral loops pair up across the plane, and spinous and coccygeal chains stay on it.
  - Tests on a branched, deliberately asymmetric marching-cubes bone check:
    - the far-side stub is dropped
    - every vertex keeps a live owner
    - controls and branch samples are symmetric within 1e-12 at every listed detail level
    - removing a branch removes its twin
    - a mirrored rest move lands both twins exactly
    - a midline move stays on the plane
  - A native contract check covers the capsule, whose mirrored graph is all midline.

**11. Shape-stage rest surface: committed in `5777c0d5`** (specification §6.2).
- Native code:
  - `native/src/bone_mesh_surface.cpp`: Taubin smoothing with the prototype's factors.
  - `af_bone_mesh_surface` smooths, then reduces when the mesh has more faces than the target.
  - `af_bone_mesh_nearest_vertices` gives, per point, the nearest corner of the nearest
    triangle, using the mesh's AABB tree.
- Python:
  - `bone_mesh.surface` and `nearest_vertices`.
  - `src/anthroforge/application/graph_shape.py`: `SurfaceSettings`, `RestSurface` (vertices,
    triangles, source working vertices), `rest_surface` and `bind`.
- The specification describes the deformed surface as skinning followed by reduction. Reducing
  once at rest and skinning the reduced surface through source vertices gives the same surface
  structure, matches the prototype, and keeps a shape update far below its budget.
- **Evidence (2026-12-08):** on the six closed reference bones, a 3,000-face surface deforms in
  0.17–0.23 ms (median of 20), against the 16 ms budget. 1,500 faces take 0.09–0.14 ms.
  Rebuilding the surface after a settings change takes 19–27 ms; binding takes 1.4–8 ms.
- `tests/test_graph_shape.py` checks:
  - the rest surface is closed, within its face count, and sourced from nearby working vertices
  - invalid settings are refused
  - rest controls reproduce it, and a uniform displacement translates it within 1e-9

**12. Built-graph restore: committed in `8d0830a2`** (specification §8: opening never rebuilds
structure).
- `AfBoneGraphArrays` gains `path_arc`, the arc length of each path node. Rest moves remap
  interior arcs, so they cannot be recomputed from the path.
- `af_bone_graph_restore` (`native/src/bone_graph_restore.cpp`) rebuilds the native skeleton
  from the copied arrays and the working mesh:
  - key incidence in branch order, as the builder adds it
  - node homes through the builder's own `set_homes`
  - vertex areas through `vertex_area`, now shared with preparation
  - control twins when given
  - every offset and index is checked, and the vertex count must match the mesh
- `bone_graph.restore(engine, arrays, mesh, twins)` checks array shapes against the sizes they
  imply.
- **Evidence:** on the mirrored, asymmetric test bone with a mirrored rest move
  (`tests/test_bone_graph_restore.py`):
  - every array and the control twins come back identical
  - skinning, node frames and FK give bit-identical results
  - damaged keys, wrong shapes, another mesh and a wrong twin count are refused
  - the native contract test restores the capsule and refuses a damaged key and a smaller mesh

**13. Graph SCP file: committed in `d20916e2`** (specification §8).
- `src/anthroforge/application/graph_scp.py`: the document by stage (`Identity` with
  `Placement`, `Inputs` with the embedded source, `PreparationState` with the working mesh MCS
  ran on, `GraphState` with raw graph, rules, built arrays and twins, `ShapeState` with control
  values, rotation mode, surface settings and rest surface). Later stages are optional.
- `src/anthroforge/application/graph_scp_file.py`: `encode`, `decode`, atomic `save`, `load`.
- **Problem found:** `np.ascontiguousarray` returned the native mesh's borrowed view unchanged,
  so a document outliving its mesh crashed on save. Documents now own copies.
- **Evidence (2026-12-08):**
  - `tests/test_graph_scp_file.py`, on a mirrored graph with a mirrored rest move, FK rotation
    mode, shape edits and a rest surface:
    - save, open and save gives identical bytes, and leaves no temporary file
    - every section and array comes back equal
    - the opened file restores a graph whose shaped surface is bit-identical to the original's
    - a Preparation-only file round-trips
    - later major versions, foreign formats, hash mismatches, missing members and path-like
      source names are refused
    - a failed save keeps the previous file
  - On the seven reference bones (threshold 2, 9,000-face working mesh, 1,500-face rest
    surface): files take 0.24–0.96 MB for sources of 0.3–2.2 MB. Save takes 23–57 ms, load
    10–14 ms, and restore plus skinning bind 1.5–2.2 ms.

**14. Shared editor operations and undo: committed in `52d8a48b`** (specification §3, §5–7).
- `graph_editor.py`:
  - `Session`: the engine and the imported embedded source.
  - `EditorState`: the document plus its derived native results (preparation, prepared graph,
    built graph, binding, shaped surface).
  - `History`: push, undo, redo, a 200-step limit, and `refine` to add cached results to the
    current step without a new one.
  - `start` (New from mesh), `open_file` (restores the built graph and recomputes only the
    skinning), `save`.
- `graph_editor_preparation.py`: `reprepare` (bone, repair, working resolution), `fit_mirror`,
  `mirror_residual`, `set_mirror`, `set_mirror_half` (refused when the result is not closed) and
  `extract`, plus `resets`, which names what a graph-invalidating change would discard.
- `graph_editor_graph.py`: `set_threshold`, `delete_branch`, `restore_branch` with
  `pruned_branches`, `merge_branch`, `move_rest` and `set_graph_mirroring`. Every change rebuilds
  and resets shape edits; the rest surface stays. On a mirrored graph the rules and rest moves
  hold both twins.
- `graph_editor_shape.py`: `preview` and `set_controls` (symmetrized on a mirrored graph),
  `fk_rotate` (refused inside loops; a midline control keeps only its turn about the normal),
  `fk_root`, `set_fk_root`, `set_rotation_mode` and `set_surface` (edits stay).
- **Decisions:**
  - Operations are pure functions from state to state with owned inputs, so the window can run
    MCS on a worker and push the result.
  - A plane change resets the graph only when the graph depends on the plane: with mirror half
    on, or with a mirrored graph.
  - Turning graph mirroring on or off keeps restore, delete and merge rules on remaining nodes,
    closed under twins, and drops moved rest points; `mirroring_resets` names them.
  - Delete applies to end branches, merge to branches between two junctions. Restore pins the
    end node of a pruned or deleted end branch.
- **Evidence (2026-12-08):**
  - `tests/test_graph_editor.py`, 10 tests on the asymmetric test bone, covers:
    - New from mesh, and extraction defaults
    - undo returning the identical cached state
    - delete, restore and merge
    - graph and preparation resets, with the names of what they discard
    - mirror half re-extraction
    - mirrored rest moves and shape edits staying exactly symmetric
    - FK root, rotation mode and surface settings
    - save, reopen and save again giving identical bytes, with mirroring kept for further
      editing
  - Timing on the seven reference bones (Release native build, editor operations end to end):

    | Operation | Measured | Budget (§10) |
    | --- | --- | --- |
    | New from mesh | 30–271 ms | – |
    | Plane fit | 100–296 ms | – |
    | MCS | 0.95–1.6 s | 2 s |
    | Detail change, including rebind and deform | 1.8–4.0 ms | 50 ms |
    | Turning on graph mirroring | 2.2–2.8 ms | – |
    | Shape update, 1,500-face surface | 0.09–0.14 ms | 16 ms |
    | Surface rebuild at 3,000 faces | 28–37 ms | – |

**15. Test-inventory fetch script: committed in `e50abfae`; run 2026-12-08** (specification §10).
- `tools/fetch_graph_inventory.py` and `tools/graph_inventory.json`. The 22 entries were found
  through the mirror's parts list and git tree, read as metadata only; no mesh was downloaded.
  Every entry has a size and git blob SHA-1 from mirror commit `2c83c698`.
- The seven reference STLs already on this machine match the mirror exactly, so their SHA-256
  values are pinned and `--seed build/bone-graph-editor/data` copies them instead of
  downloading.
- **Evidence:**
  - `--check` on a copy of the seven local files reports them present and the other 15 missing,
    with no network use.
  - `tests/test_fetch_graph_inventory.py` (5 tests, with the download function replaced) covers
    seeding with verification and credit, pinning, offline checks, mismatching files never being
    written, refusal of a destination inside the repository, and coverage of the specified
    inventory.
- **Run (user-approved, 2026-12-08):** `--seed build/bone-graph-editor/data --pin` into
  `E:\developmentodyparts3d`. 15 meshes were downloaded (13.9 MB) and 7 seeded, all verified;
  every entry now has a pinned SHA-256.
- **Whole inventory through the editor operations:** all 22 bones prepare as closed manifolds,
  fit a plane, extract, rebuild at another detail level in 1.4–13 ms, and turn on graph
  mirroring.
  - Before item 16, C2 (4.8 s) and the sphenoid (2.2 s) exceeded the 2 s MCS budget.
  - The body of the sternum and the mandible fit planes with residuals near 0.03 mm, as an
    almost exactly mirrored source would give.

**16. Meso-skeleton stage made incremental: committed in `965ad451`.** The MCS budget is 2 s
(specification §10).
- **Old approach:** every contraction of the meso-skeleton's shortest face edge rebuilt three
  structures, which is quadratic in the faces left after the flow:
  - every face, through a `std::map`
  - every edge, through a hash map
  - a fresh list of face edges
  
  Raw C2 (6,870 faces, not reduced) stops the flow with many faces left and spent 3.5 s of its
  4.8 s there.
- **New approach** (`native/src/skeleton_meso.cpp`):
  - Faces and edges keep stable positions with alive flags, an index by key and per-vertex
    position lists. A contraction touches only the faces and edges of the removed vertex.
  - The shortest edge comes from one scan over face edges, with no list. Lengths are computed
    the same way, and the first minimum in face order wins, as before.
  - The prototype's ordering is preserved: a duplicate keeps the first position, and a face
    takes the later value.
- **Preserved contract:** identical raw graphs, edge order, correspondence, iteration count and
  area ratio.
- **Evidence (Release, 2026-12-08):**
  - 28 meshes were compared array by array before and after, with no difference. They are the
    22 inventory bones, fitted-plane and x-plane mirror halves of L3 and the sacrum (exact
    length ties), and the test bone and its mirror half.
  - MCS times went from 0.24–4.75 s to 0.20–1.48 s:

    | Bone | Before | After |
    | --- | --- | --- |
    | C2 | 4.75 s | 1.48 s |
    | Sphenoid | 2.15 s | 1.45 s |
    | Sacrum | 1.55 s | 1.01 s |
    | L3 | 1.08 s | 0.73 s |

  - The native contract test, the skeleton, graph, mirroring and editor tests, and clang-tidy
    pass.

**17. SCP graph editor window: first version committed in `6297fa4c`; GUI-qualified 2026-12-08**
(specification §2, §3, §9).
- **Design gate:** `PRODUCT.md` and `DESIGN.md` were written from the UI documents and approved
  by the user as written (2026-12-07).
- **Desktop layer** (`src/anthroforge/desktop/graph_editor_*.py`). It adapts QML to the shared
  operations and holds no editing rules:
  - `graph_editor_panel.py` (`App.graphEditor`): files, undo and redo, stages, selection, and the
    `request` → reset warning → `confirm` flow.
  - `graph_editor_actions.py`: one table naming each gesture's operation, the later work it
    resets and whether it runs on the worker.
  - `graph_editor_jobs.py`: a one-job worker polled from the UI thread.
  - `graph_editor_scene.py` and `graph_editor_picking.py`: viewport data and ray picking, where
    controls win over segments within 9 px.
  - `graph_editor_status.py`: the panes' state, with lengths in mm.
  - `graph_editor_gestures.py` and `graph_editor_gesture_state.py`: previews for the plane
    gizmo, rest drags and the control gizmo. Previews never touch history, and each gesture
    commits one step.
- **New shared operations:**
  - `graph_editor_shape.moved`, `turned`, `scaled`, `reset` and the public `symmetric`, for the
    control gizmo
  - `rotation_vectors`: local turns composed through quaternions
  - `graph_preparation.placed_mirror`: a placed plane stored canonically, like a fitted one
- **QML:**
  - `GraphEditorWindow.qml` is an `ApplicationWindow` with `transientParent: null`. As a
    transient child of the main window, the main window's window-wide shortcuts (Ctrl+Z among
    them) also matched inside the editor and took its keys.
  - The editor's shortcuts are `Shortcut` items in the window content. W, E, R, F and Delete
    are window-level too, so they still work after typing into a value field.
  - The stage panes are `GraphEditorPreparation`, `GraphEditorGraph` and `GraphEditorShape`.
    Their state property is `info`, because `data` would override an Item's children list.
  - The viewport draws the mesh through native `MeshGeometry` and the graph in a second
    transparent View3D, so the graph is always on top. X-ray applies in the Graph stage only.
  - The workbench transform gizmo is reused. In Scale mode it shows width and thickness handles
    only (no scale along the branch), and the centre scales uniformly.
  - `GraphEditorDialogButtons.qml` pads the dialog buttons.
- **GUI acceptance** (`tools/graph_editor_acceptance.py` and `tools/graph_editor_acceptance_graph.py`):
  - The tool drives the real window with QTest mouse and key events. Only the native file
    dialogs are bypassed, by calling the panel's file slots.
  - It writes screenshots and `steps.json` to `build/graph-editor-acceptance/`. The default
    mesh is L3 (`FMA13074.stl`, mm).
  - **Run 2026-12-08 (before item 19): all 21 steps pass, with no QML warnings:**
    - New from mesh: 9,000 faces, closed manifold.
    - Plane fit: residual about 1.0 mm. A gizmo drag moves the plane 4.8 mm along its unchanged
      normal, and Ctrl+Z restores it.
    - Mirror half: 9,206 faces. Extraction enters Graph with 2 branches, 12 controls and 21
      pruned branches.
    - Detail 1.5: 10 branches. Graph mirroring: 20 controls, 4 of them on the midline.
    - Graph edits: deleting a picked end branch (10 → 8 branches), restoring a picked pruned
      branch (8 → 12), merging (5 → 4 junctions), and a rest drag that moves the twin too.
    - Shape stage: a picked control moved 6.0 mm with its twin at −6.0 mm, rotated 14.8°,
      scaled 1.17 and given a typed width of 1.2.
    - FK: a turn at one control carries 8 controls.
    - Ctrl+Z and Ctrl+Shift+Z work.
    - A detail change after shape edits warns "shape edits". "Reset and apply" resets them, and
      Ctrl+Z brings them back.
    - Save, reopen and save again give identical bytes.
    - Closing with unsaved changes asks first, and Cancel keeps the file.
  - The screenshots were inspected against `DESIGN.md`. Fixes found this way:
    - empty panes, from the `data` clash
    - toolbar icons that did not render
    - Ctrl+Z swallowed by the main window
    - shortcuts lost after typing into a field
    - a numpy comparison error in the residual cache
    - unpadded dialog buttons
    - a duplicate, unthemed detail slider
- **Tests:**
  - `tests/test_graph_editor.py` gained gizmo operation and mirrored-gizmo tests.
  - `tests/test_rotation_vectors.py` checks composition against rotation matrices.
  - `tests/test_graph_preparation.py` checks the canonical placed plane.
  - `tests/test_graph_editor_desktop.py` checks the panel headless: worker steps, reset
    confirmation, cancel and undo, save.
  - The smoke panel `--smoke-panel graph-editor` loads the window with no warnings.

**18. The surface follows a moved control: committed in `786160a6`** (specification §6.2;
user report 2026-12-08: a node moved far in Shape leaves the mesh).
- **Diagnosis:** a model limitation shared with the prototype, not a port bug; the port is exact
  for lone moves. The old model set x′ = x + Σ wₖ · (shiftₖ + carryₖ). A point between a moved
  control and still ones got only a weighted fraction of the shift of its own anchor, so the
  section at a far-moved control lagged behind the control.
- **New model:** x′ = a′ + Σ wₖ · carryₖ(x − a). The anchor a is the branch point at the
  point's anchor arc, and a′ adds the Hermite displacement there (`Controls::displacement`).
  `carry` scales in the sample's rest frame and turns by its rotation, about the anchor.
  - Rest controls reproduce the surface as before.
  - A uniform displacement translates it exactly.
  - Weights, frames and slopes are unchanged.
- **Evidence (lone moves along node-frame axes, 20% of the diagonal, 1,500-face surface; share of
  nodes ending outside the deformed surface):**

  | Bone | Old model | New model |
  |---|---|---|
  | L3 | 72% | 40% |
  | femur | 58% | 48% |
  | hip | 75% | 55% |
  | sacrum | 74% | 54% |
  | C2 | 81% | 62% |
  | scapula | 75% | 48% |

  The mean gap of the nodes outside roughly halved. A dense 9,000-face surface brings the
  femur's 10% moves from 30% outside to 8%, so much of the rest is coarse-surface tenting.
  `test_the_surface_follows_a_control_however_far_it_moves` moves a capsule handle by (3, 0, 0)
  and (0, 2.5, 1): its section follows by more than 85% and the handle stays inside.
- **Rejected variants:**
  - Shifting by the anchor alone, without the frame carry about it, overshot.
  - Anchoring to keys left scapula control 13 moving no surface: a regression, reverted.
  - Blending anchors on other branches near a junction gave no measurable benefit, reverted.
- **Limits:** extreme moves still leave a coarse surface tenting between few vertices, and a
  control with no surface within the 3σ blend radius (C2 controls 28–30) moves nothing under
  either model.

**19. Handles slide along their branch in Graph: done** (specification §5.2; user decisions
2026-12-08: "the node must be moved only along the existing branch", junctions fixed in Graph).
- **Old approach (item 5):** free rest moves of junctions and handles, stored as raw-node
  offsets; the branch bent with smooth bumps to meet the moved node, so a node could leave its
  branch.
- **New approach:** `native/src/bone_graph_slide.cpp` (renamed from `bone_graph_rest.cpp`).
  - `Slide{at, home}` holds two raw edge points `Edge{a, b, t}`, lower node id first. `at` is
    where the handle sits; `home` is the edge point of the even position it left.
  - At build, `slide_handles` pins the handle whose even position is nearest each slide's home,
    a later slide on the same handle winning. A pinned handle is clamped strictly between its
    neighbours, a margin of 0.25 × step × diagonal apart. Branch samples, junctions, ends and
    other handles are untouched.
  - `slide` builds the even and current skeletons, takes the branch point nearest the target,
    clamps it, and keeps an existing slide's home so a handle can be slid again.
  - C API: `AfBoneGraphRules` ends with `slide_nodes`, `slide_t`, `slide_count`;
    `af_bone_graph_slide` replaces `af_bone_graph_rest_move`. Python: `Rules.slides`,
    `PreparedGraph.slide`; application `slide_handle` and `mirrored_slide`.
  - Desktop: the viewport passes the view ray; `slid_point` previews the branch point nearest
    it, with the same clamp. Only a selected handle arms the drag.
  - File version `[2, 0]`. A version 1 file with rest moves is refused with a message: a free
    move has no exact place on a branch, and projecting it silently would change the bone.
- **Rejected:** keeping free moves (the user's requirement); letting junctions slide along one
  of their branches (offered; the user chose junctions fixed in Graph, shaped in Shape).
- **Evidence (2026-12-08):**
  - Capsule: a handle slides 0.3 along the axis for a target 0.3 along and 0.6 across; samples
    and every other control are bit-identical, and the rest surface is reproduced (1e-9).
    Sliding far is clamped short of the neighbour and replaces the slide with the same home.
    A coarser control spacing pins a handle exactly at the slid point. Ends and torus
    junctions are refused.
  - Mirrored test bone: the twin lands exactly at the reflection and the graph stays
    symmetric; a midline handle stays on the plane.
  - GUI acceptance on L3: a dragged paired handle slides with its twin (2 slides), lies on its
    branch (distance 0.0) between its neighbours, and dragging a junction moves no control.
  - The time of a slide was not measured separately; it is two builds.

**20. The application quits after its windows close: done** (user report 2026-12-08: a closed
AnthroForge kept running with no window and held `dist/0.5.0` open, so a build install failed).
- **Cause:** the editor window was created on first open and afterwards only hidden. Its close
  handler always refused the close and hid the window instead. Qt quits only after an *accepted*
  close of the last visible window, and a shown-then-hidden `QQuickWindow` kept it from quitting
  even after the main window's close. The never-shown Reconstruction window does not.
- **Observed (probe with a running event loop):** before the fix the application stayed running
  with no visible window when the main window closed first, when the editor closed first, and
  after reopening the editor. With the editor never opened it quit.
- **Fix:**
  - `Main.qml` binds the editor's `Loader.active` to `App.graphEditor.opened`, so closing
    destroys the window.
  - `GraphEditorWindow.qml` accepts its close once there is no unsaved work. With unsaved work
    it refuses, asks, and closes again after Discard or a successful Save.
  - Rejected: destroying the window but still refusing the close. It quit when the editor closed
    first but not when the main window closed first, because Qt's quit check never ran.
- **Evidence:** `tests/test_desktop_quit.py` runs `tests/desktop_quit_probe.py` offscreen in its
  own process for four orders: main first, editor first, reopen, and unsaved work answered with
  Discard. All four fail on the old QML and pass now. GUI acceptance still passes 22 steps,
  including Cancel at the unsaved prompt keeping the window and file, and the smoke test has no
  warnings.

### Milestone 2 implementation progress

**Graph SCPs in the document: implemented 2026-12-08 on `codex/graph-driven-scps`; released as
0.5.1 the same day.**
- **Old approach:** a bone from the editor existed only as an `.afgraph` file. The document had
  no way to hold one, and Import mesh took only `.obj`, `.stl` and `.ply`.
- **New approach:**
  - **Kind:** `core/construction.py` adds the primitive kind `GRAPH`. `MESH_KINDS` and
    `PrimitiveParameters.from_mesh` replace the `kind == "IMPORTED"` checks in evaluation,
    scheduling, editing queries and correspondence, so a graph SCP evaluates like an imported
    mesh everywhere else (Q12: "for anything else in mil 2 this type scp is no different").
  - **Asset:** `Asset.graph` holds the whole `.afgraph` document. `application/graph_assets.py`
    decodes it and bakes the deformed simplified surface once: `bone_graph.restore`, then
    `graph_shape.bind(...).deform(controls)`, or the default shape when the file has none. A
    file with no graph is refused ("extract one in the editor first"). The digest is the
    document's SHA-256.
  - **Entry points:** `importing.import_mesh` sends `.afgraph` paths through
    `graph_assets.source_asset`. The import dialog hides units and the Y-up option for them
    (the file records its own). The editor's File > Add to document encodes the current
    document, saved or not, and runs `graph.add`.
  - **Parent:** the SCP selected in the main window, else the root (`default_parent`).
  - **Name:** the recorded object or piece name, else a stem. Import uses the `.afgraph`
    file's stem. Add to document uses the editor file's stem, or the source mesh's stem when
    the file is unsaved. STL sources record no object name, so the stem decides for them.
  - **Placement:** identity transform. The baked surface is already in the source file's
    coordinates.
  - **Replace source:** `mesh_replacement.require_kind` accepts only `.afgraph` for a graph SCP
    and only mesh files for an imported one. The inspector button reads "Replace graph SCP
    source", and the file dialog filters by the selected SCP's kind.
  - **Project files:** the embedded document is stored as `assets/{key}/source.afgraph` and
    checked against the asset digest on read. `storage.project_version` writes version 15
    only when a graph SCP exists; other projects stay at 14, so 0.5.0 still opens them.
- **Rejected:**
  - A `graphSource` Qt property on `MeshReplacementPanel` notified by the base class's
    `changed` signal. Loading `Main.qml` crashed with an access violation in the property
    binding. The dialog now reads the kind from the selected SCP in QML (`replacingGraph`).
  - Re-deforming the graph on every evaluation (Q14: bake once).
- **Evidence (2026-12-08):**
  - `tests/test_graph_scp_import.py` (7 tests):
    - the baked surface equals `graph_assets.surface` and differs from the rest shape
    - a bone without shape bakes its rest surface; one without graph is refused
    - import at the source position
    - Add to document takes the root as parent; version 15 on save; identical bytes on reopen
    - version 14 without graph SCPs
    - the replacement kind checks, and a full replace
    - a mirrored graph SCP
  - `tests/test_graph_editor_desktop.py` covers Add to document from the panel.
    `tests/test_desktop_quit.py` still passes all four orders.
  - **Full suite:** 704 failed and 26 errors here, against 705 failed on `3b0c75f0` in a clean
    worktree. Every failure is environmental (no `af_attachment_cuda.dll` in `build/dev`, no
    AVBD runtime, no QuadWild bundle in the worktree), and no failure is new.
  - **GUI acceptance** (`tools/graph_scp_document_acceptance.py`, real windows, 12 steps):
    - Sacrum, L5–L1 and the right hip are built in the editor (mirrored half for the
      symmetric bones). They come in alternately through Import mesh and Add to document,
      each under the selected SCP.
    - Each lands at its source position: the bounding box is within 0.4–2.0 mm of the STL's
      (simplification and the mirrored half).
    - L3 is reshaped (width 1.3) and saved as a second file. An anchor is attached at the
      vertex that edit moves most. Replace source through the inspector button applies the
      file; the anchor follows exactly (0.0 mm) and the child L2 stays ready.
    - The left hip is the sacrum's mirror instance; L5 opts out, so the lumbar chain is not
      mirrored.
    - Save and reopen: 7 SCPs with bit-identical geometry, project version 15.
    - The packaged 0.5.0 build's smoke test refuses the project ("Unsupported AnthroForge
      project format/version.").
  - Smoke test with the editor panel: no warnings.
- **How to run in this checkout:** anchors need `af_attachment_cuda.dll`, which `build/dev`
  lacks here. The native code is unchanged since 0.5.0, so the run points
  `ANTHROFORGE_ATTACHMENT_LIBRARY_DIR` at `dist/0.5.0/AnthroForge.dist/anthroforge/_runtime/bin`.
  The tool uses Qt's own file dialogs. Dismissing a native Windows dialog by script as soon as
  it opened crashed the next event loop pass, even for the unchanged import path.
- **Released 2026-12-08:** `main` `0112578d`, tag `0.5.1`. Branch Builds Quick from main
  installed `dist/0.5.1/AnthroForge.dist` and `dist/AnthroForge-0.5.1-source.zip`.
  - Packaged smoke test with the editor panel: no warnings.
  - The packaged build opens the acceptance project with all 7 SCPs. It warns that L2 needs
    recapture and that L1 fails through it; the source build gives the same warnings.
- **Defect found, older than milestone 2:** replacing a parent's source with the same topology
  (applied without review) keeps each surface-attached child's `material_asset` and
  `material_domain` from the old surface. The session still shows the child ready. On reopen,
  `attachment_domains.require` compares against the new parent and refuses ("Attachment
  topology or indexing changed; recapture/rebuild required."). Reproduced with an imported
  cube on the 0.5.0 code (`36b2f75a`), and that project fails the same way in the 0.5.0 build.
  The acceptance checked the child only before saving, so it missed this; its reopen step
  compared geometry only.
- **Fix (2026-12-08, on the branch, not yet on `main`):**
  - **Cause:** `attachment_domains.producer` names the parent's source asset, and a replacement
    always gives the parent a new source key. With matching topology there are no review rows,
    so no child was recaptured and each kept a domain hash naming the old source.
  - **Approach:** `mesh_replacement.renamed_children` moves each child's retained domain to the
    new source when the topology matches, in its attachment and its pose receipt. It reuses
    `attachment_copies.rebased`, the rule a copied branch already uses: a domain is renamed
    only if it matched the old parent, and the indexed binding is kept, so the child follows
    the reshaped surface. A recaptured child (changed topology, reviewed) still takes
    precedence.
  - **Rejected:** recapturing every child on a matching replacement. That would bind the child
    where it stands, so it would no longer follow the parent's new shape.
  - **Evidence:**
    - `test_matching_replacement_keeps_surface_children_valid_after_reopen` fails before the
      fix with the reopen refusal and passes after.
    - The branch-copy tests give the same results with and without the change (14
      environmental failures either way).
    - The acceptance (13 steps) now checks every surface attachment's domain after reopening
      and reopens the project in a fresh source process with no warnings. The installed 0.5.1
      build also opens the new project with all 7 SCPs and no warnings.

### Milestone 3 preparation: where code depends on the SCP kind (analysis 2026-12-08)

The user asked for a map of the code that depends on the SCP kind, and a refactoring that
decouples it before milestone 3 makes GRAPH the only kind. This is a code read of the branch at
`9f717f0d`. Nothing has been changed yet.

**Root cause.** `PrimitiveParameters` ([core/construction.py](../../src/anthroforge/core/construction.py))
is one union record for every family:

- the `kind` tag
- `source` (IMPORTED and GRAPH)
- `pieces` (BODY)
- `samples`, `strips`, `start`, `span` and `caps` (LOFT and BODY)
- `chain` (SEGMENT_CHAIN)
- `curves`

`validate_family` holds every family's rule. No object owns a family's behaviour, so consumers
decide it themselves. They do so either by checking `kind` or by testing which fields are
present (`from_mesh`, `.chain`, `.pieces`). The scale:

- 41 kind checks in 21 Python modules (not counting Surface and tissue)
- 29 kind checks in QML
- 14 `replace(..., primitive=...)` rebuilds

**Codex's three regions are confirmed:**

- **BODY.** The evidence:
  - `core/attachment_strategy.py:7`, where AUTO means deformation flow
  - `construction_evaluator.body`/`body_piece`, which deform BASE before bending
  - `scp_splitting.py:48`, which needs one guide and one piece
  - `editing_queries.py:94`, which offers the BASE groups
- **LOFT.** The evidence:
  - `core/primitive_sampling.py:15`, a shared sample count
  - `primitive_operations.require_loft_settings`
  - `construction_tasks.py:171`
  - native `loft`
- **SEGMENT_CHAIN.** The evidence:
  - `core/construction_capabilities.stable_geometry_members`
  - `construction_scheduling.mesh_size` and the UNION stage
  - `native/segment_chain.py`

Surface `LOFT`/`BRANCHED`/`PATCH` (`core/surfaces.py`, `surface_*`, `tissue_policy`) is a
different object and stays.

**Couplings Codex's table does not cover, grouped by responsibility:**

1. **Topology signature and lineage, the same rule written four times.**
   - `primitive_operations.topology_signature` packs every family's fields into one tuple:
     samples, strips, caps, curves, body topology and chain topology.
   - Three modules each re-implement the rule "same kind; for a mesh family compare the mesh
     content; otherwise compare the resolved signatures":
     - `skeleton_correspondence.construction_lineage` (:47)
     - `variant_correspondence.primitive` (:48)
     - `reconstruction_correspondence` (:33)
   - `property_writes` (:96–103) uses the signature again for topology edits.
2. **Which edits change topology.** The lock itself (`construction_policy.topology_locks`) does
   not depend on the kind. Which options count as topology changes is hard-coded per operation:
   - `primitive_operations` :145–149 (`samples`, `strips`, `caps`)
   - the curve operations

   This is where D1 attaches: for GRAPH, structure changes keep the surface topology. Yet the
   GUI already shows "Topology locked by child or surface attachments" on a GRAPH SCP.
3. **Deformer target stages.** `CURVE` and `BASE` belong to the curve and BODY families:
   - `construction_validation` :33–47 builds the CURVE and BASE target sets from `curves` and
     `pieces`.
   - `deformer_operations` :46–58 resolves a BASE target through `pieces`.
   - `component_buffers.base`/`imported`/`curve` choose the component groups.
   - `editing_queries.primitive_groups` chooses between those three.
4. **Curve-source dependency.** These modules assume that a primitive is fed by curves:
   - `core/curve_consumption`
   - `dependency_graph:99`
   - `object_registry:187`
   - `document_index:35`, whose references include piece ids
   - `consumed_paths:43`
   - `curve_sources`, which resolves, owns and publishes the curves and rebuilds `Primitive`
   - `curve_independence:71–81`, which remaps curves and pieces
   - `construction_copy:40–46`
   - `curve_consumers:43`, which creates one BodyPiece per curve

   None of them checks the kind, but all of them disappear for GRAPH, whose `curves` stay empty.
5. **Workload and regions.**
   - `construction_scheduling.parametric_size`/`mesh_size` estimate the cost per family.
   - `reconstruction_regions:89–92` collects its region sources from curves, pieces and chain
     segments, plus `kind`.
6. **Creation paths.**
   - `primitive_operations.default_primitive` creates a default per family.
   - `primitive_operations` :229 appends a piece when a curve is added to a BODY.
   - `curve_consumers.source_definition` builds a primitive from curves.
   - On the desktop: `authoring.create_arguments` (names), `construction_creation.create` (BODY
     and LOFT take the selected curves) and `BodyFromGuide.qml`.
7. **Persistence and migration, which matter most for milestone 3:**
   - `construction_codec.primitive`/`resolved_primitive` build every family's fields. The
     legacy `migrate_imported` turns `asset` into IMPORTED.
   - **The attachment-domain producer includes the kind and the primitive type**
     (`native/attachment_domains.py:24`). Converting an existing SCP to GRAPH therefore changes
     the identity of every domain bound to it, and its children are refused on reopen
     ("recapture/rebuild required"). Migration has to keep the producer stable across the
     conversion, or recapture through the shared triggers of AF-45.
   - `property_catalog:17` exposes `primitive` sub-paths to formulas, Shortcuts and Parametric
     drivers (`["primitive","samples"]`, chain segment fields). `shortcut_capture:36` captures
     the whole primitive. Stored drivers on parameters that are removed would dangle.
8. **Desktop presentation.**
   - Python:
     - `authoring_state` :199/:212 (split body)
     - `body_guide_span` (pieces)
     - `scene_projection:22` and `scene_state:38` (the kind is in the row and the cache key)
   - QML:
     - `PrimitiveInspector.qml` builds its page list by kind, and its Sampling, Body fit,
       Segment chain and Source mesh pages check the kind.
     - `SelectionTools.body`
     - `WorkbenchToolStrip` :163/:166
     - `Main.qml` :23/:170
     - `InspectorNavigation` default topics and `DisplayNames`

**Checked and not coupled:**

- `graph_preparation.pieces` means connected components, which is unrelated.
- `mirror_resolution` is generic over curve consumers.
- The `kind` in `skin_sources` is the object kind.
- `construction_policy` locks are generic.

**Superseded 2026-12-08 (Q10):** the interview chose to delete by area after moving test
fixtures and hooks, without the intermediate registry below. The coupling map above serves as
the deletion checklist in the [milestone 3 plan](graph-scps-milestone-3-plan.md).

**Proposed refactoring: ask the family, not the kind.**

1. **A family behaviour module per kind.** Add a narrow core contract
   (`core/primitive_families.py`) holding a registry keyed by `kind`. Each family answers the
   questions consumers now settle with `kind` checks:
   - `validate(params)`, which moves `validate_family` apart
   - `source_curves(primitive)`
   - `target_stages(primitive)` → `{"CURVE": ids, "BASE": ids}`
   - `stable_members`
   - `deformation_flow`
   - `topology_options`
   - `topology_signature(resolved)`
   - `workload(primitive, assets)`
   - `region_sources(primitive)`

   Evaluation and creation need native code and the session, so they go in an application-side
   counterpart:
   - `construct(evaluator, entity, definition)`
   - `default(shape)`
   - `component_groups(session, item, category)`

   This follows the existing `POLICIES` pattern in `construction_scheduling`.
2. **Route the consumers through it**, one behaviour-preserving step at a time:
   - `construction_capabilities`, `attachment_strategy`, `construction_validation`,
     `deformer_operations` and `editing_queries`
   - one shared `same_construction(context, old, new, mapping)` for the three correspondence
     modules and `property_writes`
   - workload and regions
   - `construction_evaluator.construct` and creation
3. **Desktop capabilities.** `authoring_state` publishes the selected primitive's capabilities:
   - inspector pages
   - `can_split`
   - `replaces_source`
   - target stages

   QML reads these instead of comparing kind strings. `InspectorNavigation` defaults come from
   the same list.
4. **Milestone 3 itself.** Removing IMPORTED, LOFT, BODY and SEGMENT_CHAIN creation then deletes
   family modules and their registrations. The deletion leaves the migration:
   - a codec branch that converts old records to GRAPH
   - a stable attachment producer, or AF-45 recapture
   - reported drivers on removed parameter paths

   Once only GRAPH remains, collapse the registry into GRAPH's module rather than keep a
   one-entry framework.

Decisions that belong to milestone 3 design, not to this refactoring:

- what AUTO attachment means for GRAPH (deformation flow through graph attachment, or surface)
- whether `CURVE` and `BASE` deformers on existing projects are baked or refused
- how existing projects are converted (D1, AF-45)

**Rejected:**

- **Splitting `Primitive` into typed per-family records now.** Every codec, `asdict` and
  `replace` site would churn for families that milestone 3 deletes, and saved projects would
  need a format change twice.
- **Primitive subclasses with polymorphic methods.** Frozen, slotted dataclasses rebuilt with
  `replace(...)` in 14 places, plus codec dispatch by class: more churn than a registry for
  the same result.
- **Deleting the families directly in milestone 3 without this step.** The same 21 modules and
  the QML would change in one step together with the new graph attachment, with no green
  checkpoint in between.

### Milestone 3 implementation progress

**Stage 0, the AF-45 reconciler (2026-12-08).**

- **Old approach.** Each parent-changing operation decided what happened to the objects bound
  to the parent, and branched on their type:
  - `replacement_reviews.description`/`requires_rebind`/`binding_changes`/`incoming`
  - `replacement_bindings.recapture`/`rebound`/`non_curve`
  - `skeleton_placements.apply`/`references` and three per-type placement helpers

  Retained material domains named the parent's source asset (`attachment_domains.producer`),
  so a Replace source with matching topology had to rename every child's domain (`ec303eb3`),
  and guides and catalogue regions still refused it.
- **New approach.**
  - `application/reconciliation.py`: triggers, `Recapture` inputs, the `Strategy` protocol,
    `dependents`/`follows`/`assess`/`recapture`/`rebound`/`placed`/`references`.
  - `application/dependent_strategies.py`: one strategy per dependent type (AttachedCurve, tissue
    goal, and the transitional child SCP and AttachedPoint).
  - Replace source, tissue retarget, skeleton update and assembly import raise
    `reconciliation.replaced(matching)` and call the shared operations.
  - The domain producer is the parent identity and construction kind, without the source asset.
    Catalogue-region compatibility ignores `source_asset` likewise. The rename is deleted.
- **Rationale.** AF-45 and A5: one place decides recapture, new dependent types register a
  strategy instead of editing every operation, and a topology-preserving change needs no
  special case.
- **Preserved contracts.**
  - Changed topology still lists the same REBIND rows with the same descriptions, and nothing
    is recaptured without approval.
  - The recapture services, placement corrections and evaluation-time refusal
    (`attachment_domains.require`) are unchanged.
- **Behaviour changes.**
  - Skeleton update no longer asks to rebind an OBJECT_ORIGIN child SCP when correspondence is
    unverified; its binding never depended on the surface. Replace source already behaved
    this way.
  - A guide and a catalogue region stay valid after a same-topology Replace source.
- **Evidence.**
  - New `tests/test_reconciliation.py` (6 tests).
  - Two tests that asserted the old rule were rewritten to the new contract, with the
    changed-topology refusal tested beside each (`test_guide_attachment_transport`,
    `test_reconstruction_catalogue`).
  - `test_tissue_retarget` fails in source runs before reaching the recapture: its fixture
    needs a skeletal guide, and source runs have no AVBD runtime (`tools/runtime/skin` is
    absent here), so only an earlier test's leftover state lets a guide build. Run locally
    with the `test_tissue_workflow` mock skin builder imported, 8 of 11 pass with this change.
    The other 3 fail the same way without it: two use the old `anchor.create(parent=)` call
    (stage A, Q41). The import is not committed: it shifts the suite's leftover state, and 39
    other tissue tests that fail on their own in the baseline then fail in the full run too.
  - On the 15 affected test files, 19 failures before and after, all present without this
    change and at the 0.5.1 tag. The two old-rule tests became new passes, and two baseline
    failures now pass (`test_shared_fiber_correction_uses_junction_source`,
    `test_unchanged_bone_attachment_is_not_recaptured`). Both pass because of the asset-free
    key: with the old producer restored they fail again (a stale-domain recapture and a
    "cyclic or missing dependency" failure).
  - Tests run against the 0.5.1 CUDA attachment library
    (`ANTHROFORGE_ATTACHMENT_LIBRARY_DIR`), because `build/dev` has no CUDA build and native
    code is unchanged since 0.5.1.
  - **Full suite** (`python -m pytest tests`, same libraries): baseline at `2fb5136b` 409
    failed, 26 errors; with this change 400 failed, 26 errors, and no test fails that passed
    before. The 9 newly passing are the two above, `test_inspection_source_adapters`
    (skeleton capture) and six desktop-quit and QuadWild tests that look timing-dependent.
    The remaining failures are environmental (no AVBD runtime, no CUDA build in `build/dev`)
    or old calls that stage A ports.
- **Limits.**
  - Triggers `GRAPH_STRUCTURE_CHANGED`/`GRAPH_REBUILT` and the re-project outcome arrive with
    joints (stage C). Hook bindings register in A2.
  - The bone's own attachment in skeleton update and assembly roots, and branch copies, stay
    per operation until SCP surface attachment is deleted (D3).
  - Guides and catalogue regions are not listed in the assessment yet (D5).

**Stage A, fixtures and the already-broken calls (2026-12-08).**

- **Fixtures (item 1).**
  - `tools/make_graph_fixtures.py` meshes a capsule, a rounded box and a branched Y by
    marching cubes and runs the editor pipeline (prepare, MCS, default shape).
  - It writes identical copies to `tests/data/graphs` and `examples/graphs`;
    `package_release` ships `examples`. The identity uuid is derived from the fixture name,
    so rebuilds are byte-identical.
  - `tests/graph_fixtures.add_graph(session, name, parent, label)` imports a fixture and
    waits for its geometry.
  - `tests/test_graph_fixtures.py` (10 tests) checks three things: a fresh build equals the
    committed file, the shipped copy equals the test copy, and each fixture becomes a ready
    graph SCP under its parent.
- **Old calls (item 3).**
  - **Old approach.** `anchor.create(source, parent, role)` and
    `fiber.create(curve, bindings[, name])` lost those arguments when Anchors and Fibers
    became guide-only. Their callers raised before doing anything (for example the examples:
    "create() got an unexpected keyword argument 'bindings'").
  - **New approach.**
    - A point bound to a parent with a role becomes `construction.point.attach`.
    - A curve with bindings becomes `construction.curve.attach`. It converts the curve in
      place and keeps its id, so callers now use the source id and no longer delete the
      source. That would delete the result. Names are set with `object.rename`.
    - An Anchor on a bone used as a tissue source becomes a guided point plus
      `anchor.create(source)`. This applies to four tools.
  - **Rationale.** The plan said "guide paths". But these callers test attachment to a tissue
    or SCP with a role, which the construction attach commands still provide. Guide paths
    would test different features. AttachedPoint and AttachedCurve are deleted or moved in
    D5, where these tests are revisited.
  - **Deleted:** nothing.
  - **Evidence.**
    - The 7 affected test modules ran with a local mock skin builder (source runs have no AVBD
      runtime), against a clean HEAD checkout. Default run: 10 failed and 11 passed at HEAD;
      6 failed and 15 passed with the port. Routed run: 10 failed at HEAD; 9 with the port.
      No test fails that passed before.
    - The 15 still failing also fail at HEAD:
      - 11 raise "VCP construction requires an Anchor, Fiber or Membrane". Their scene's
        tissue source is an AttachedPoint (`test_anchor_operations.scene`) or a surface
        lofted from AttachedCurves.
      - 4 have stale frame or message expectations.

      They wait for D5.
    - `examples/construction.json` and `examples/mirroring.json` now run from source through
      `authoring.batch` with no failed operation. At HEAD both exit 1 on the removed
      arguments.
    - The ported tools pass lint. The GUI acceptance and portable tools were not run: they
      need guides, which need the AVBD runtime.
- **Fixture-geometry tests (item 2, first part).**
  - **Moved:** the conftest `assembly` fixture (49 modules), `test_tissue_workflow.guided_bone`
    and `test_fiber_creation.scene` (105 modules import them). They now add the box graph
    fixture, and the assembly's child is the capsule. Tests of behaviour that stage D removes
    (cube polygons, SCP surface attachment modes, skeleton-update attachment reuse) use a
    `cube_assembly` fixture that is deleted with them.
  - **The box is built at half size** (half extents 1.25, 0.75, 0.5), so its top lies at
    z = 0.5 like the unit cube's. The shared scenes place membranes, geodesics and points on
    that face. At full size they were inside the bone, and the guide transport then failed
    ("Kinetic contact has no initial separating plane").
  - **`add_graph` settles the session** after the geometry is accepted, as the cube import
    did. Otherwise guided creation met "Wait for the supporting guide layer to finish
    rebuilding".
  - **The test mock envelope is offset 0.005 outward** (`test_skin_jobs.captured_draft`).
    Before, it copied the bone surface exactly. A flat cube tolerated that, but a curved
    graph skin left the guide transport no separating plane. A built envelope encloses its
    bone, so the offset mock is the closer stand-in.
  - **Graph SCP surfaces are skinned approximations.** The box top lies within 1e-4 of
    z = 0.5 and is not flat. Tests that compared exact cube values now read the fixture:
    `graph_fixtures.surface_point` (a downward pick), mesh bounds and triangle counts, a
    probe depth, or a tolerance for normal-direction offsets. Exact float comparisons that
    held only on an axis-aligned cube use tolerances or rotation matrices.
  - **One test passed only because guide transport failed under the old mock.**
    `test_scp_target_motion_preserves_material_direction_and_binding` compared the whole
    source Anchor. With working transport, moving the sibling bone rebases the Anchor's
    landmark onto the new guide asset. The test now checks that the landmark's corners,
    weights and position are unchanged.
  - **Evidence.** The 152 affected modules ran with the mock skin builder against
    `9cd182e1` (before item 2). Before: 117 failed, 753 passed, 4 skipped. After: 111
    failed, 763 passed, and no test fails that passed before. Six baseline failures now pass:
    two parametric, three shortcut and one skeleton-update test. Some may be
    timing-dependent. The 4 skips are the QuadWild tests, whose bundle exists only in the
    main checkout; they run and pass after. `test_saved_legacy_point_refreshes_rest_once_on_open` is flaky before and
    after (1 failure in 4 isolated runs at `9cd182e1`).
- **Fixture-geometry tests (item 2, second part).**
  - **Moved:** the local cube imports in 40 modules, for example `test_anchor_operations.scene`,
    `test_skin_jobs.imported`, `test_automatic_routing.cube`, `test_fiber_consumers.supports`,
    `test_material_pins.assembly` and `test_view_framing`. Cubes at units 1 became the box.
  - **A `small_box` fixture** (the box shape at scale 0.1, half extents 0.25, 0.15 and 0.1)
    replaces the cubes that tests attached as small child bones (units 0.05 to 0.6). The size
    is baked into the geometry, as units were, rather than set as a scale in the SCP's
    matrix, which attachment frames do not expect.
  - **The import command stays for graph files.** `test_interleaving` and
    `test_authoring_transport` test the command itself, so they import the box's `.afgraph`
    path. The interleaving gate now holds `graph_assets.graph_asset`, the step a graph
    import blocks on.
  - **Engine-level OBJ reading stays.** Stage D removes the document's mesh import, not
    `GeometryEngine.import_mesh`, which the graph editor uses. 25 test modules read meshes
    through it as pure geometry and are unchanged. The scene-bounds test in `test_view_framing`
    now does so too, which keeps its hand-derived bounds.
  - **Expectations read the fixture.** Positions that were exactly zero on the cube carry
    `atol=1e-12`. Vertex counts of 8 come from the bone mesh. The self-comparison volume
    report expects every sampled vertex on the boundary. The nested-child test moves the
    child to x = 2, because x = 1 still lies inside the box.
  - **The skin topology stays quads.** `test_skin_reference.topology` used the bone's own
    mesh as the skin topology, and the 17 skin fit modules build on it. Bone fitting requires
    quads, and a graph SCP's skinned mesh is triangles, so the helper now gives the graph
    bone a quad cube topology asset read through the engine.
  - **Tests of removed behaviour keep their own cube.** `test_mesh_replacement` borrowed
    `test_anchor_operations.scene`; mesh replacement rightly refuses a graph SCP, so that
    test now attaches its anchor to the module's own imported cube.
  - **Evidence.** The 183 affected modules (every changed module, every module that imports
    one, and the 152 of the first part) ran with the mock skin builder against `6b4fd141`.
    Before: 122 failed, 835 passed, 4 skipped (QuadWild). After: 119 failed, 845 passed.
    Two tests failed only after, and both fail at `6b4fd141` too when repeated in isolation:
    `test_direct_edit_supersedes_pending_shortcut_retention[property.set]`, and
    `test_surface_origin_relocation_preserves_world` (3 failures in 5 on each tree, "Kinetic
    contact projection did not converge" from the mock guide transport). The nested-child
    and legacy-point tests are intermittent in the same way (3 in 8 before, 4 in 8 after
    for the legacy point).
- **Fixture-geometry tests (item 2, third part). Stage A is complete.**
  - **Mesh-replacement dependents.** `test_volume_inspection` and `test_surface_measurements`
    used `test_mesh_replacement.source` only to obtain a mesh. Their native inspection tests
    now read the cube through the engine and keep their exact values. Their document-level
    tests add graph fixtures. The volume query nests a `small_box` in the box, because two
    coincident curved meshes split their samples between inside, boundary and outside: the
    boundary test has no tolerance, so tiny floating-point noise decides the side (21 of
    512 samples on the boundary).
  - **Plain-geometry primitives.** `test_profiling` profiles a graph import,
    `test_reconstruction_stages` binds to the box, and `test_automatic_routing_lifecycle`
    uses the box as an obstacle, and adds a graph SCP while a route is running.
    `tests/guided_synthetic.py` substitutes the box for the example's cube.
  - **One curve consumer survives.** `test_path_lifecycle`'s manual-source test checks the
    curve's own lifecycle, so its consumer is now a Surface. The other BODY-from-curves
    tests (20 modules: consumer locks, routing exclusion, hooks, independence, copies,
    variants, mirroring through a consumer, editing queries) test SCP consumer behaviour, which stage D removes with
    `curve_consumers`. The estimate of 54 plain-geometry modules counted these.
  - **Left for their stage.** `test_construction_contracts` tests hooks, curve shapes,
    thickness weights and topology locks (stage D). The deletion-during-rebuild test needs a
    graph SCP edit that rebuilds (stage B2): an import does not compare, because deleting the
    parent obsoletes it and the child never exists. The ten shipped examples that import the
    cube are on the stage D checklist.
  - **Evidence.** The 17 changed and importing modules ran with the mock skin builder
    against `00e0f0cd`: the same 12 failures before and after, and no new failures.
- **Limits.**
  - Still on cube imports, as tests of behaviour stage D removes: mesh replacement and its
    review tests, import formats, skeleton update, reconstruction, SCP splitting, shortcut
    and parametric conversion, shrinkwrap and primitive lifecycle.
  - The baselines are mock-builder runs: no AVBD runtime in source runs, so skin and guide
    tests that need it fail on both sides.

### Prototype, which is the reference implementation

Location: `E:\development\anthroforge\build\bone-graph-editor\`. **It is gitignored and on no
branch.** Treat it as a reference to port, not code to copy. It breaks the repository's 15-line
function rule and uses three.js and browser globals.

| File | Contents |
|---|---|
| `skel.js` | Mesh utilities, shrinking-ball poles, the MCS flow (`MCS`), raw graph (`mesoToGraph`), pruning hierarchy (`prepareGraph`, `pruneOrder`, `buildAtLevel`), graph skinning (`SkelModel`), Taubin smoothing + meshoptimizer simplification. Runs in Node. |
| `attach.js` | Attachment math: AnthroForge-faithful SURFACE and OBJECT_ORIGIN capture/place, and the GRAPH capture/place. Runs in Node. |
| `assembly.html`, `assembly.js`, `style.css` | Multi-bone editor: sacrum, L5–L1, right hip and its mirror instance; mode switch GRAPH/SURFACE/ORIGIN; seat-error table; detail and triangle sliders; demo edits; undo. `window.asm.tick()` steps it when the pane is hidden. |
| `index.html`, `app.js`, `pelvis.js`, `hip.json` | Single-bone editor: live MCS on the right hip, importance-ranked detail slider, pin/remove/merge, node editing, export; pelvis mirror and sexual-dimorphism demo. |
| `tools/test_attach.mjs` | Node checks of `attach.js` on the real sacrum and L5. |
| `tools/decimate.py`, `tools/graphs.mjs`, `tools/check_joints.mjs` | Data preparation: quadric decimation to about 9,000 faces, MCS per bone, joint gap checks. |
| `data/*.stl`, `data/bones/*.json`, `assembly.json` | BodyParts3D meshes (CC BY-SA 2.1 Japan; keep the credit). Not for commits. |

Run it:
```powershell
python -m http.server 8766 --bind 127.0.0.1 --directory build/bone-graph-editor
```
Then open `/assembly.html` or `/index.html`. To run the tests:
```powershell
cd build/bone-graph-editor; node tools/test_attach.mjs
```

### Graph extraction pipeline (prototype)

1. **MCS** (Tagliasacchi et al. 2012). Per iteration it minimises
   `wL‖Lx‖² + wH‖x − x_t‖² + wM‖x − pole‖²` with cotangent weights clamped to [0, 20], then:
   - collapses edges shorter than 0.004 × diagonal
   - splits obtuse angles over 110°
   - fixes degenerate vertices

   The poles are shrinking-ball medial points. Defaults: `wL 1, wH 0.1, wM 0.2, wFix 1e3`;
   stop when the relative area change is below 1e-4 or after 300 iterations. In Node 22 the JS
   version takes 2.9 s for the 4,858-vertex hip (45 steps); the native port takes 0.95 s. It
   needs a closed manifold mesh.
2. **`mesoToGraph`** collapses the remaining triangles into a curve graph. Each node keeps its
   correspondence (`corr`), the original vertices it absorbed.
3. **`prepareGraph`** contracts edges shorter than 0.006 × diagonal. Node radius = mean distance
   to its `corr` vertices.
4. **Importance-ranked pruning** (`pruneOrder`/`buildAtLevel`). End branches are removed least
   important first. Score options:
   - length ÷ base thickness (default)
   - share of surface

   The detail threshold defaults to 3 (that is, 3× thickness). Junctions joined by a chain shorter
   than 2× local thickness are merged ("tidy"). Loops are never pruned. User rules:
   - `protect` (pin a tip)
   - `suppress` (remove a branch)
   - `collapse` (merge junctions)
5. **Branches** are smoothed (6 passes) and resampled every 0.012 × diagonal. Controls:
   - end and junction keys
   - mid handles every 0.09 × diagonal along each branch
6. **Graph skinning** (`SkelModel`):
   - Each control carries a displacement `d` and a cross-section `scale`.
   - Per sample, `d` and `scale` are smoothstep-interpolated along the branch. This gives the
     deformed point `cp`, the rotation `R` = minimal rotation from the rest tangent to the deformed
     tangent (no twist), and the scale `sc`.
   - Each vertex is anchored at (branch, s) and blended over samples with Gaussian weights of
     graph-geodesic distance (σ = 0.035 × diagonal, cut-off 3σ).
   - Deformed vertex: `x' = Σ w · (cp + R·(sc·radial(x − c) + along(x − c)))`, where the along
     part is the component on the rest tangent `t` and the radial part is the remainder.
7. **Simplified surface:** Taubin smoothing (12 iterations) + meshoptimizer to about 1,500 faces.
   It carries the edits and the surface-mode bindings.

### Graph-to-graph attachment (prototype; validated)

Capture happens at rest. All bones share the BodyParts3D body frame, so rest world matrices are
identity.
- **Child anchor:** the AnthroForge `FACE_CENTER` rule, i.e. the child face centre nearest the
  parent surface, or a locked face (`face_lock`).
- **Joint point:** `J = midpoint(anchor, nearest parent-surface point)`.
- **Graph points:**
  - `atP = nearestOnGraph(parent rest branches, J)`
  - `atC = nearestOnGraph(child rest branches, J)`

  Each is `{branch, s}` in that bone's local frame.
- **Record:** `{J_p = J in parent local, J_c = J in child local, atP, atC, rRel = Rp_restᵀ·Rc_rest}`.

Frame at `(b, s)`:
- Interpolate the two neighbouring samples: lerp `c`, `cp`, `sc`; normalise the lerped `t`;
  nlerp `R` as quaternions.
- `carry(f, x) = f.cp + f.R·(f.sc·(v − (v·t)t) + (v·t)t)`, with `v = x − f.c`.

Placement, with `fp = parentFrame(atP)` and `fc = childFrame(atC)`:
```
Rc = rot(Mp) · fp.R · rRel · fc.Rᵀ        (follow rotation; otherwise Rc = rest rotation)
tc = Mp · carry(fp, J_p) − Rc · carry(fc, J_c)
Mc = [Rc | tc]
```
- Parent graph edits move `J` through the parent frame.
- Edits to the child's own graph move the child so that its own frame still delivers `J` to the
  same place.
- No surface is read after capture.

Structure changes (detail level, pins, merges): re-project the captured rest joint (`atP`/`atC` ←
`nearestOnGraph` of `J_p`/`J_c` on the new graph). Edits move to the new graph as follows:
- **New skeleton:** each new control samples the deformation of the graph the edits were authored
  on, at its rest position: `d = carry(f_old, p) − p`, `scale = f_old.sc`. The authored field is
  kept until the next edit, so coarse-and-back round trips are lossless.
- **Same skeleton, new surface simplification:** copy edits by index.

Mirror instances (left hip):
- Geometry is the reflection `S = diag(−1, 1, 1)` about X = 0, with flipped winding.
- Frames are reflected: `c, cp → S·c`; `t → S·t`; `R → S R S`; `sc` unchanged.

The minimal-rotation frame commutes with reflection, so mirrored graphs produce mirrored frames
automatically.

Surface and origin modes in `attach.js` are faithful ports of the AnthroForge record:
- `axes = basis(Rp·hint, current face normal)`
- `position = bary + axes·offset`
- `Rc = axes·Lᵀ`
- `t = position − Rc·origin`

Assembly tree:
- L5 on the sacrum, L4 on L5, …, L1 on L2. Vertebrae use a locked inferior endplate face,
  because the nearest-face rule picks facet joints.
- Both hip bones on the sacrum at the sacroiliac joints; the left hip is a mirror instance.

### Evidence (prototype, 2026-12-07)

**Seat error** is the signed gap from the child's contact point (skinned by the child's graph) to
the parent's current surface, minus the rest gap, in mm. It applies to every mode.

| Edit on parent | Graph↔graph | Surface | Origin |
|---|---|---|---|
| Sacrum bent forward | ≤ 0.5 | 0 | 2–9 |
| Sacrum bent sideways | ≤ 0.9 | 0 | 2–17 |
| Sacrum taller | ≤ 0.4 | 0 | 11–14 |
| Sacrum ×1.25 cross-sections | ≤ 2.7 | 0 | ~3 |
| Sacrum bent, detail level swept 0→1000 | ≤ 0.5 at every level | 0 | 1–9 |

- **Surface mode is 0 by construction**: it slides on the parent surface. Its weakness is edits to
  the child's own graph, which it ignores:
  - L5 ×1.25: Graph +1.7, Surface −3.1
  - L4 taller: Graph 0, Surface +2.5
  - right hip bent sideways: Graph −4.4, Surface +9.5
- **Rotation also differs.** With the sacrum bent, the spine tilts 7.1° in Graph mode and 2.8° in
  Surface mode, where it leans sideways with the endplate triangle.
- **Lumbar chain:** L5–L1 move as one rigid unit.
- **Mirror:** the mirrored left hip follows right-hip edits (−0.2 to −0.6 mm).
- **Metric sensitivity:** the seat metric reads the parent's simplified surface. Changing its
  resolution moves the readings by a few mm (the right hip's −4.4 read +0.7 with the sacrum at
  3,000 faces), so compare modes at one resolution. All numbers here use the default 1,500 faces.
- **Round trip:** the detail round trip drifts by at most 0.03 mm on a 25 mm edit.
- **Node test:** `tools/test_attach.mjs` passes its exact invariants (to 1e-6), in all three modes
  unless noted:
  - rest = identity
  - a rigid parent motion moves the child rigidly
  - translating every parent node by v moves the child by v in Graph and Surface modes
  - translating every node of the child's own graph by v moves the child by −v in Graph mode only

**Asymmetry** (mirror plane fitted per bone by reflection + ICP; mean / max distance of the
reflection, in mm):

| Bone | Mesh | Raw MCS graph | Pruned graph (default detail) |
|---|---|---|---|
| Sacrum | 1.8 / 9.1 | 2.3 / 7.2 | 3.3 / 10.5; 12 branches; 2 of 5 junctions have a mirror partner |
| L5 | 1.3 / 4.7 | 1.9 / 6.6 | 2 branches, one-sided |
| L4 | 1.1 / 4.1 | 2.1 / 14.9 | 6 branches, max 23.6 |
| L3 | 1.2 / 4.0 | 2.9 / 19.1 | 1 branch |
| L2 | 1.3 / 4.5 | 3.0 / 18.3 | 4 branches, max 22.1 |
| L1 | 1.1 / 4.5 | 2.5 / 16.2 | 3 branches, max 15.7 |

Mirror residual with the plane forced to X = 0 instead of the per-bone fit: sacrum 1.98 vs 1.83,
L5 1.57 vs 1.26, L4 1.29 vs 1.13, L3 1.41 vs 1.16, L2 1.53 vs 1.25, L1 1.63 vs 1.11.

Causes, largest first:
1. **Greedy pruning and junction merging** remove or merge one item at a time, so mirrored twins
   straddle the threshold, and merge order decides where hubs land. The sacrum's 8 loops (sacral
   foramina) end up on 5 lopsided hubs.
2. **The MCS flow** applies sequential collapses, so small differences grow.
3. **The data:** BodyParts3D is one person, with 1–2 mm of genuine asymmetry.

Conclusion: MCS alone cannot guarantee symmetry, even on a symmetric mesh. The guarantee must come
from building the graph with mirror pairs and keeping pairs through every later step.

### Symmetry design (not prototyped)

Plane:
- **Default:** one body midline plane shared by midline bones and bilateral pairs
  (`SymmetricHalf`/`MirrorRule`, X + shift).
- **UI:** auto-fit as the start value, a gizmo to adjust it, a live mirror residual, an overlay of
  the reflected mesh, and a left/right source-side choice. Tilt is subject to D2.
- **The guarantee comes from the construction, not the plane:** any plane yields an exactly
  symmetric graph. The plane only decides how well that graph fits the real bone.

**A. Mirror half of a bone.** A non-destructive construction on the imported mesh, with inputs
(source mesh, plane, kept side):
- cut triangles at the plane
- discard the other side
- reflect the kept half with flipped winding
- weld the seam vertices, snapped exactly onto the plane
- validate that the result is closed and manifold before MCS (MCS requires it)

Changing the plane or side is a construction change: rebuild the graph and reset later stages
(specification §3); in milestone 3 also re-project graph joints and keep the surface-dependent
lock (D1). On its own, A gives a
nearly but not exactly symmetric MCS graph.

**B. Mirror the graph (guarantee, plus mirrored editing).** Works with or without A:
1. **Build a symmetric raw graph.** Take the full-detail raw graph:
   - keep the source half plus the midline
   - split edges that cross the plane with a node on the plane
   - snap nodes within ε of the plane onto it; suggested ε = min(0.25 × node radius,
     0.005 × diagonal)
   - drop the other half, reflect the kept half, and merge the self-paired midline nodes

   This yields the mirror map `m(v)`.
2. **Correspondence.** A vertex on the mirrored side is reflected; the nearest source-side vertex's
   node, through `m`, becomes its node. Use the mean of each pair's radii.
3. **Pair-aware pruning.**
   - Score a mirror pair as one unit with the pair mean; leaves on the plane are scored alone.
   - Remove both twins in one step.
   - Expand pins, removes and merges to pairs.
   - Merge junction pairs together; place merged midline junctions on the plane.
4. **Self-mirrored branches.** Their resampling must be symmetric (sample one half and reflect).
   Mirrored branches have equal lengths, so their controls pair by (branch pair, s).
5. **Control pairs and mirrored editing.**
   - **On by default with graph mirroring:** an edit to control `i` writes `m(i)` with `S·d` and
     the same scale.
   - **Midline controls** lose the plane-normal component of `d`.
   - **One-sided edits** are a deliberate, explicit option. Structure symmetry stays guaranteed;
     shape symmetry holds only while mirrored editing is on.
6. **Frames.** Mirrored samples produce `S R S` frames automatically, with no special casing.

Bilateral children of a symmetric parent (left and right hips on the sacrum) stay 0.3.5 mirror
instances, with no independent capture. Their joints sit at mirrored graph addresses.

**C. Bilateral pairs across bones** (left/right hip) use the existing source-linked mirror
instance. With mirrored graphs, a left hip could later become an independent bone whose graph is
the mirror of the right one. That is out of scope here.

### Limitations and deferred items

1. **No twist:** frames use the minimal rotation of the tangent, so axial twist is not transmitted.
2. **Joint frame from a short branch tangent:** lifting an L4 mid-handle 5 mm swings L4 by 31°
   while the joints stay put. Deferred fix: build the joint frame from the lever arm (graph point →
   joint) with the branch tangent as the secondary axis.
3. **Single-frame joint vs blended skinning:** under radial scaling the joint, carried by one
   frame, and the surface, blended over several frames, disagree by 2–5 mm. Rejected fix: blend
   the joint like a surface point, which would stop it being a graph-node frame.
4. **No explicit joint gap/angle:** disc spacing changes only through cross-section scale (L4 body
   handle ×1.3 → spacing 31.7 → 36.8 mm, L3 up 5.1 mm). Moving a handle does not change spacing,
   because both joints of a vertebra attach to nearly the same graph point. Future: per-joint
   gap/angle transform `Mc = Mp·Fp·Joint(gap, angles)·Fcᵀ`; a disc VCP can later fill the gap.
5. **Rest-pose capture only:** the endplate lock is a BodyParts3D-specific heuristic (−y anterior,
   +z superior). In-app, use `face_lock` or let the user pick the joint.
6. **Single tree:** the SCP hierarchy is one tree, so closed loops such as the pubic symphysis are
   not modelled.
7. **Flat bones** (ilium, scapula, sternum) give fans of branches. They need anisotropic section
   scale, and eventually a medial-surface primitive (sphere-meshes / Q-MAT).
8. **Linear blending pinches under large bends:** dual-quaternion blending is the upgrade.
9. **Out-of-graph deformers** (Hook, Lattice, Thickness, boolean unite) do not take part in the
   shared deformation.
10. **Input meshes** must be closed and manifold. VTK `decimate_pro` produced non-manifold edges,
    so the prototype uses quadric decimation with volume preservation.

### Rejected approaches (keep the reasons)

- **Graph mode that skinned the child's contact point on both graphs:** it is surface-based on the
  child side. Rejected by the user in favour of graph-to-graph.
- **Tuning MCS weights to shape the graph:** the weights control the flow, not the graph.
  Superseded by importance-ranked pruning and direct graph rules.
- **Copying edits to the nearest old control (within 3% of the diagonal) after a structure
  change:** unmatched controls lost their edits and the shape tore; joint error reached −31 mm at
  detail 200. Replaced by field sampling.
- **Re-sampling from the latest (possibly coarse) graph:** lossy round trips. Replaced by keeping
  the authored field until the next edit.
- **Field-sampling edit transfer in the application:** works in the prototype, but the user chose
  a simpler, predictable rule for the app: a graph change warns and resets shape edits
  (specification §3). The prototype method stays here as evidence.
- **Relying on a symmetric mesh for a symmetric graph:** insufficient; see the causes above.

## Verification

All prototype checks ran on Windows 11 in the desktop app's browser pane (Chromium) and Node,
against the files in `build/bone-graph-editor` as of 2026-12-07:
- `node tools/test_attach.mjs`: all exact invariants pass.
- Browser, `assembly.html`: loads with no console errors; all 8 bones seated. The tables above were
  measured through `window.asm` after demo edits, detail sweeps and surface-triangle changes.
- Asymmetry tables: disposable scripts (reflection + ICP with scipy) in the session scratchpad,
  since deleted. To reproduce: reflect the vertices, align the reflection to the mesh with rigid
  ICP, and query nearest distances for the mesh and for the graph sampled every 1 mm.
- Native MCS (2026-12-07):
  - `ctest -R "native_skeleton|native_contract"` passes.
  - `pytest tests/test_native_skeleton.py tests/test_native.py`: 10 passed.
  - clang-tidy `readability-function-size` (15 lines) is clean on the new sources.
  - The JS-versus-native comparison scripts were disposable, in the session scratchpad. To
    reproduce:
    1. In Node, run `weld`, `computePoles`, `MCS` and `mesoToGraph` on each
       `data/bones/*.json`, as `tools/graphs.mjs` does, and write V, F and the graph at full
       precision.
    2. Call `af_skeleton_extract` on the same V and F.
    3. Compare edges, correspondence and node positions exactly.
- Native graph stage and skinning (2026-12-07):
  - `af_skeleton_tests` passes; it now also builds the capsule into one branch with two end keys,
    checks that rest controls reproduce the surface and a uniform displacement translates it
    (1e-9), and that a wrong control count and unknown handles are rejected.
  - `af_skeleton_tests` also checks FK: a root inside the graph, no loops on the capsule, values
    unchanged by a zero rotation at the root (1e-12), and an out-of-range control rejected.
  - `af_skeleton_tests` also checks rest moves: a handle lands on its target, an end is
    refused, and a negative node id is rejected.
  - `af_skeleton_tests` also checks preparation: the capsule passes the closed-manifold check,
    reduction to 300 faces keeps it closed, and a target below 4 is refused.
  - `pytest tests/test_native_bone_mesh.py`: 5 passed. The tests cover:
    - a broken soup repaired with exact counts (weld, sliver, duplicate, 30 flips, 3 holes)
    - pieces largest first, and selecting one
    - large holes and non-manifold edges reported rather than hidden
    - invalid settings rejected
    - reduction keeping a closed manifold and its volume
  - `pytest tests/test_native_bone_graph.py tests/test_native_skeleton.py tests/test_native.py`:
    25 passed. Rest-move tests cover:
    - exact landing with other controls unchanged
    - replacement of a move on the same node
    - rest-surface reproduction after binding
    - the effect at a finer control spacing
    - a torus junction carrying its branch ends
    - refusal of ends

    FK tests cover:
    - the capsule's centre root
    - rigid carrying of the downstream part, with upstream values untouched
    - a free end getting exactly the local rotation
    - loop controls refused on a torus whose spurs stay available
    - index validation

    The tests also cover node frames on a 1.5:1 flattened capsule (thickness along the narrow
    direction, orthonormal frames), width and thickness edits scaling the matching extents, and a
    90° rotation turning the cross-section about the axis.
  - Ruff and strict mypy are clean on `bone_graph.py`, `bone_skin.py` and `skeleton.py`.
  - clang-tidy is clean on every `bone_graph*` and `bone_skin*` source and the test.
  - `compare_skin` against the JS references: anchors and rest identical; edited shapes differ
    only by the slope term, as described under item 3.
  - FK probes (capsule rigidity, hip-bone deviation map) were disposable scripts in the session
    scratchpad. To reproduce: rotate with `fk_rotate`, deform, and compare each point anchored
    between two carried controls with the rigid motion about the pivot, and each point between
    two still controls with its rest position.
  - The full pytest suite cannot pass against `build/dev`: it is configured with
    `AF_ATTACHMENT_CUDA=OFF` and no `AF_AVBD_SOURCE`, so attachment and skeletal-guide jobs fail
    for every SCP fixture (704 failures, unrelated to this work). Run it with a CUDA and AVBD
    build, for example through Branch Builds.
  - Comparison scripts were disposable, in the session scratchpad. To reproduce: in Node, run
    `prepareGraph`, `pruneOrder`, `buildAtLevel`, `branchesFromG` and `SkelModel` on the MCS
    output of each bone at full precision; call the C API on the same raw graph and mesh;
    compare every array exactly (graph) or by maximum distance (skinning).
- Not run yet: the full `tools/check.ps1` gate, any GUI test, any packaging.

## Next actions and blockers

1. **Done 2026-12-07:** the user approved [specification_050.md](../specification_050.md).
2. **Milestone 1, SCP graph editor: released 2026-12-08** (items 1–17).
   - Squashed onto `main` as `7c5c0ccd` and tagged `0.5.0`, with the user's go-ahead.
   - Branch Builds Quick from main installed `dist/0.5.0/AnthroForge.dist` and
     `dist/AnthroForge-0.5.0-source.zip`. The portable smoke test opens the graph editor panel
     with no warnings.
   - The Quick build needs `AF_CUDA_ROOT` set when the main project folder has no CUDA toolkit
     in `.tools`. This machine's toolkit is in the guided-surface-update-plan worktree.
3. **Items 18 and 19 landed on `main` as `050d046f`, 2026-12-08,** with no version change and
   no tag (the user's decision: "do not tag anything, we continue it as is"). Builds stay
   0.5.0, and Branch Builds Quick from main replaces `dist/0.5.0`. GUI acceptance passes 22
   steps after item 19, with the slide and junction steps in place of the rest drag. Item 20
   and the corrected message for version 1 files followed on `main` without a rebuild (the
   user's instruction), so `dist/0.5.0` is still the `050d046f` build.
4. **Milestone 2, graph SCPs in the document: specified 2026-12-08 as 0.5.1**
   ([specification_051.md](../specification_051.md), interview Q1–Q20). Implemented and
   accepted in the source GUI (see "Milestone 2 implementation progress"). Released with the
   user's go-ahead ("Yes, release 0.5.1"): squashed onto `main` and tagged `0.5.1`, then built
   with Branch Builds Quick from main (see "Milestone 2 implementation progress"). The stale
   surface attachment after a matching replacement (older than milestone 2) is fixed on the
   branch as `ec303eb3`.
   - **Superseded by milestone 3 (Q25):** SCP surface attachment is removed in 0.5.2, so the
     fix stays unlanded in the branch history.
   - Shared recapture triggers are tracked as Jira AF-45 (created 2026-12-08), narrowed by Q25
     to the remaining surface dependents plus joint re-projection.
5. **Milestone 3, the graph SCP as the only SCP: specified 2026-12-08 as 0.5.2**
   ([specification_052.md](../specification_052.md), interview Q1–Q51). Architecture
   confirmed the same day ([architecture_052.md](../architecture_052.md), A1–A12). Not
   implemented.
   - **Work and removal inventory:** [graph-scps-milestone-3-plan.md](graph-scps-milestone-3-plan.md).
   - **Order:**
     1. the AF-45 reconciler (stage 0, A5)
     2. procedural `.afgraph` fixtures
     3. standalone hooks
     4. storage split, editing and the viewport graph
     5. graph-to-graph joints
     6. deletion by area
     7. the new project format
     8. acceptance and release
   - **Next:** start stage 0 (the reconciler) and stage A (the fixtures).
6. **Milestone 4, fast guide update:** transport the guide with the graph deformation on the
   58-SCP fixture with the same sternum and humerus edits; compare crossings before correction,
   the size of the correction region and the time against the current path.
7. **Qualification fixture for milestones 2–3:** sacrum + L5–L1 + both hips; reproduce the
   acceptance numbers in the app. For 0.5.2 this is the nine-step acceptance in
   [specification_052.md](../specification_052.md) §11.

## Recovery inputs

- **Prototype:** `E:\development\anthroforge\build\bone-graph-editor\` (untracked; only on this
  machine). If it must survive cleanup, copy the source files (not `data/`, `hip.json` or
  `assembly.json`) to a versioned experiment folder.
- **Data:** BodyParts3D STLs FMA16202 (sacrum), FMA13072–13076 (L1–L5), FMA16586 (right hip),
  CC BY-SA 2.1 Japan:
  - [GitHub mirror](https://github.com/Kevin-Mattheus-Moerman/BodyParts3D)
  - [BodyParts3D download page](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html)

  Regenerate with:
  ```powershell
  .venv/Scripts/python -I build/bone-graph-editor/tools/decimate.py build/bone-graph-editor/data build/bone-graph-editor/data/bones
  ```
  It needs pyvista. Then run `node tools/graphs.mjs` from `build/bone-graph-editor`.
- **References:**
  - Tagliasacchi, Alhashim, Olson, Zhang, *Mean Curvature Skeletons* (SGP 2012)
  - Au et al., *Skeleton Extraction by Mesh Contraction* (SIGGRAPH 2008)
  - Mitra, Guibas, Pauly, [*Symmetrization*](https://infoscience.epfl.ch/record/149327/files/mitra_2007_SYM.pdf) (SIGGRAPH 2007)
  - Zheng et al., [*Skeleton-Intrinsic Symmetrization of Shapes*](https://diglib.eg.org/handle/10.1111/cgf12559) (CGF 2015)
  - Giesen et al., *Scale Axis Transform* (2009), on thickness-relative pruning
  - Thiery et al., *Sphere-Meshes* (2013), and Li et al., *Q-MAT* (2015), for flat bones

The containing Git commit identifies this checkpoint. Inspect branch history and remote
reachability to determine which checkpoint is pushed; do not predict this commit's hash
or assert its future push succeeded. Update this note together with the described code.
