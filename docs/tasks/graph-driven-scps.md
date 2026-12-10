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

- **Standalone hooks (stage A2, first part): free Curves and free Points.**
  - **Transitional record (deviation from A1).** The hook is the existing `Control` record of
    kind `HOOK`, extended with `bindings`, `strength` and `enabled`, rather than a new `Hook`
    record. This reuses control frames, control tasks, the codec, deletion and undo
    unchanged while `Control` still carries lattices and SCP deformer hooks. Stage D deletes
    the lattice fields and the deformer use and renames the record to `Hook`, which is then
    the A1 design. Rejected for now: a parallel `Hook` record, which would duplicate the frame
    port, the tasks and the codec for the weeks until stage D removes `Control`.
  - **Model.** `core/hooks.py` holds `ElementRef` (kind `CURVE` with part
    `"<point>:point|left|right"`, or kind `POINT`), `HookBinding` (element, weight, bind) and
    their validation: only a `HOOK` binds, elements are unique, strength lies in [0, 1].
    `core/hook_targets.py` refuses anything but a free Point (no guide, not an Anchor or
    AttachedPoint) or a point or handle of a free Bezier or polyline Curve (not a Fiber, no
    guided points). The object registry runs this validation.
  - **Evaluation.** Each hook adds `strength × weight × (H·B⁻¹·p − p)` through the native
    `af_hook` batch (`native.construction.weighted_hook`), with radius and falloff off so the
    per-element weight is the only weight. Offsets of several hooks add, each computed from
    the authored position; nothing writes authored data. `hookables.py` applies them to a
    free Point's evaluated world position and to a free Curve's control records (in world
    space, converted back to the curve's frame) before sampling.
  - **Dependencies.** A hook is a producer of each target's output port (`dependency_graph`),
    and `mirror_resolution.dependencies` reads its bound targets, so a hook joins its targets'
    mirror rule. Deleting a target drops its bindings (`control_frames.remove_supports`).
  - **Operations.** `hook_operations` adds `hook.create` (at the elements' centroid),
    `hook.link`, `hook.unlink`, `hook.weight`, `hook.update` (name, strength, enabled) and
    `hook.rebind`; each is one undoable change through `control_operations.install`. The old
    deformer commands `hook.reset` and `hook.recenter` stay until stage D.
  - **Deferred.** Graph-control hooks and `follow` need the persistent control identity
    (`ControlKey`, stage B1). Lifecycle on graph structure changes, the desktop panel,
    inspector section, tree category and hook inspector follow with them.
  - **Evidence.** `tests/test_standalone_hooks.py`, 10 tests: weighted point motion,
    disable, strength and unlink restore the authored position, a curve point moves the path
    while the other end stays, two hooks add, rebind, link is one undo, anchors and guided
    objects are refused, deleting a target removes its binding, save and open keep the
    weights, and a hook joins a scoped mirror rule of its target and leaves it on unlink.
    A free object mirrors only through its dependencies or a scoped (imported) rule, never
    through its hierarchy parent, so the mirror test uses a scoped rule.
  - **Full suite** with the mock skin builder against `8f3eafc9`: 177 failed before, 172 after,
    and no new failures beyond intermittent ones. Three tests failed only after:
    the shortcut-retention and legacy-point tests listed under stage A, and
    `test_origin_relocation_preserves_deformation_and_following_controls[False]`, which fails
    on both trees with "Kinetic contact projection did not converge" from the mock guide
    transport (3 in 8 before, 5 in 8 after).

- **Persistent control identity (stage B1).**
  - **Old:** a graph SCP file stored one control-value row per built control in
    `shape/controls.npy` and the FK root as a control index, so any rebuild that changed the
    control order invalidated every stored value.
  - **New:** `core/graph_controls.py` names each control from the raw graph: `KeyControl(node)`
    for ends and junctions, `MidControl(node_a, node_z, ordinal, via)` for mid handles, with
    the lower key node first and the ordinal counted from it. `application/graph_control_keys.py`
    derives the keys from the built-graph arrays (`key_nodes`, `branch_keys`, `control_offsets`,
    `control_ids`, `control_arc`) and lays sparse values out as the editor's positional rows.
    `.afgraph` version 3 stores only the edited controls, keyed by their text (`k12`,
    `m3-7.0`), and the FK root as a key; versions 1 and 2 are refused with a message naming
    0.5.1. The fixtures are rebuilt.
  - **Deviation from A2:** `via`, the middle raw node of the branch's path, is added to a mid
    handle's key only when two branches join the same key nodes (a loop); it is -1 otherwise,
    so detail edits elsewhere never rename a handle. Without it, the two handles of a loop's
    branches would share a key.
  - **Deferred:** re-keying values by nearest arc length when a merge shifts the ordinals
    belongs to the structure-change lifecycle (stage C7 and A2 item 6); today a value whose
    key vanishes is dropped and reported.
  - **Evidence.** `tests/test_graph_control_keys.py` (4 tests: keys name raw key nodes and
    branch order, removing a branch keeps every other end's key and place, loop handles get
    distinct keys counted from the lower node, sparse values round-trip and refuse unknown
    keys) and the codec tests (values and FK root stored by key, versions 1 and 2 refused, an
    unknown key refused). The 26 graph test modules pass (65 tests).

- **Storage split (stage B2).**
  - **Old:** a graph SCP's asset held the mesh baked from its `.afgraph` file at import, and the
    SCP only named that asset (`Primitive("GRAPH", source=...)`), so the detail level, rules,
    surface settings and control values could change only by re-importing a file.
  - **New:** `SCP.construction` holds a `GraphConstruction` (`core/graph_construction.py`): detail
    level, rest surface faces and smoothing, `GraphRules` (protect, suppress, collapse,
    slides), mirroring, sparse control values keyed by `ControlKey`, and the editor's
    rotation mode and FK root. Import and "Add to document" fill it from the file
    (`graph_constructions.construction`), so the asset keeps the file only as the prepared
    mesh, raw graph and Prepare settings. Evaluation derives the mesh from asset plus
    construction (`Evaluation.source_mesh`), through the runtime `graph_skin_cache` (A3),
    which keys each derived step by the asset digest and the fields it reads: a control
    value reuses the binding, a detail change reuses the rest surface. `construction` is a geometry
    field, so an edit bumps the construction revision and rebuilds only the SCP's geometry.
    The project codec stores it with the SCP. `graph.update` changes detail, faces and
    smoothing as one undoable change; values of controls the new graph lacks are dropped
    and reported. `graph_constructions.editor_document` joins asset and construction for
    "Edit in graph editor" (B4).
  - **Deviation from architecture §4.1:** the cache is a locked module-level LRU in
    `graph_skin_cache.py` (not `graph_evaluation.py`), bounded by 32 entries rather than by
    native bytes, with native entries keyed by the engine that made them. Python references
    are the leases: an evicted entry stays alive while a worker holds it. Bounding by bytes
    waits for the speed measurement (B8; measured 2026-12-09, see "Drag speed with
    graph-attached children": a drag reuses every layer, so the entry bound stays).
  - **Kept for now:** the asset still carries the mesh baked at import, which the workload
    estimate reads for its counts and which an SCP without `graph` (a 0.5.1 project) still
    evaluates. Stage E refuses those projects, and the baked mesh goes with them.
  - **Evidence.** `tests/test_graph_construction.py` (7 tests): adding a file stores its
    construction and derives the same mesh as the bake; a faces edit rebuilds and undoes as
    one change; control values survive an edit that keeps their control; values of missing
    controls are dropped and reported; save and open keep the construction; the editor
    document carries the construction back; and the deletion test ported from
    `test_deletion` (the parent goes while its graph child rebuilds).
  - **Full suite** with the mock skin builder against `2c08e533`: 179 failed before, 175 after.
    Three failures were real and are fixed: Replace source on a graph SCP evaluated its
    candidate without the graph assets, and now also takes the new file's construction
    (`importing.with_construction`), as a new raw graph has new control keys; and
    `test_attachment_auto_strategy` turned the graph fixture into a BODY while keeping its
    construction, so its helper now clears `graph`. The other new failures were the B4 tests,
    written before their code was wired in. The repaired modules pass (25 tests with the graph
    editor desktop tests).

- **Entry points and Edit in graph editor (stages B3, B4).**
  - **New SCP from mesh…** in the main File menu opens the graph editor and its own mesh dialog
    (`GraphEditorPanel.startNewFromMesh`, the editor's New from mesh action), so the mesh,
    units and Y-up choice are asked in one place. Adding an `.afgraph` file stays; Import mesh
    is removed in stage D part 1.
  - **Edit in graph editor** (Edit menu, for a graph SCP) opens the bone in the editor:
    `graph_editing.open_state` joins the asset's document with the SCP's construction through
    the runtime cache and holds the bone. While held, every edit command naming the bone in an
    edit subject is refused ("… is open in the graph editor"; `graph_holds.require` in
    `command_execution.require`, beside the mirror and variant guards). Closing the file or
    the window, or opening another bone or file, releases it (`graph.release`).
  - **Apply** (`graph.apply`, the editor's "Apply to <bone>" button and File menu item) writes
    the editor's document back as one undoable change. A Graph- or Shape-stage result changes
    only `SCP.construction`; a Prepare-stage result (other inputs, preparation or raw graph) also
    bakes a new asset and points the SCP at it, and undo returns to the old one. Values of
    controls the new graph lacks are dropped and reported, as for `graph.update`.
  - **Limits.** Apply does not raise the stage 0 triggers yet: a Prepare change or a new
    surface size changes the surface topology, and surface dependents meet the existing
    `attachment_domains.require` refusals. The topology assessment before Apply is stage C8.
    Leaving the editor with unapplied changes offers to save a file, not to apply.
  - **Evidence.** `tests/test_graph_editing.py` (6 tests: opening holds the bone and refuses
    other edits until released; a shape edit applies, changes only the construction and undoes
    once; a graph edit keeps the asset; a Prepare change gives a new asset and undo restores
    the old; equal prepared data is no Prepare change; Apply needs the bone open) and
    `tests/test_graph_editor_bones_desktop.py` (3 headless panel tests: New SCP from mesh asks
    for the mesh, Edit holds and Apply writes back and Close releases, closing the window
    releases). The desktop quit probe, which loads both windows and requires no QML warnings,
    passes. The new menu items and button are not yet inspected in the running app; that comes
    with the viewport graph (B5) acceptance.

- **Control channels (stage B6).**
  - **Derived key set (deviation from architecture §2).** `GraphConstruction.keys` holds the
    built graph's control identities, set wherever the graph is built (import, Replace source,
    `graph.update`, Apply). Core validation then refuses a value or FK root naming a missing
    control, and property discovery lists every control, without reading the asset. It is the
    one derived value in the record. Rejected: reading keys from the runtime cache in the
    catalogue, which sees only the document, and a hidden per-entity registry.
  - **The SCP field is `construction`,** as in the architecture's domain model (it was
    `graph` in the B2 commit), so the channel path is the specified
    `["construction", "controls", <ControlKey text>, field]` with field `dx`, `dy`, `dz` or
    `scale` (`application/property_graph_controls.py`). Every control has its four channels;
    a write stores a sparse value in control order, and a channel set back to rest leaves no
    record. The catalogue, property reads and writes, and the two generic path readers in the
    formula code (`formula_candidates.group`, `formula_inputs.authored_value`) route these
    paths to the provider. `install_scp` now rebuilds on any `GEOMETRY_FIELDS` change instead
    of a hand-kept list.
  - **Driven channels** follow the existing writer ownership: a driver writes the authored
    value, and no driven layer exists.
  - **Evidence.** `tests/test_graph_control_channels.py` (4 tests: every control lists four
    channels; a write is sparse, rebuilds and undoes; a missing control's channel is refused;
    a driver writes the authored channel), and the 155 property, formula, driver and graph
    tests pass.

- **Graph frames (stage B7).**
  - **Native export.** `af_bone_skin_frames(built, controls, count, output)` writes the frames
    the skinning already computes (`frames()` in `bone_skin_deform.cpp`), 17 doubles per global
    sample: rest and deformed points, the rotation from rest to deformed, and the width and
    thickness factors. `native/bone_skin.frames` returns them as `SampleFrames`.
  - **Control frames** (`application/graph_frames.py`). A control's rest frame is its graph
    point with a deterministic basis of the rest branch tangent; its deformed frame is the point
    moved by the control's displacement, with that basis turned by the skinning rotation of the
    nearest sample on the first branch that lists the control. The rotation includes the bend
    from neighbouring controls and the control's own spin, so a child placed on it follows the
    surface. Frames are rigid; scale and the width and thickness factors stay in the samples.
    `graph_skin_cache.frames(engine, asset, construction)` gives them per SCP from the cached
    built graph, so MCS never re-runs.
  - **Not yet in the evaluation graph.** No consumer exists until joints (stage C) and
    graph-control hooks, so the `graph` port (A4) and its publication as an evaluation input
    land with the first consumer instead of as an unused port.
  - **Rejected:** recomputing frames in Python from the built arrays and control values. The
    native frames blend neighbours' motion with Hermite slopes and minimal rotations; a second
    implementation would drift from the surface.
  - **Evidence.** `tests/test_graph_frames.py` (7 tests): rest values leave every frame at rest
    with orthonormal right-handed axes; a uniform move translates every frame; a moved handle
    lands exactly and bends its neighbours while distant controls stay still; each sample
    rotation turns the rest tangent onto the deformed curve within 3°; a spun end turns its
    frame by the spin; frames are found by identity; an SCP publishes the frames of its stored
    values. The 92 graph and bone-skin tests pass.

- **Graph in the main viewport (stage B5).**
  - **Command.** `graph.controls.set(entity, controls)` writes control rows by key text, mirrors
    them on a mirrored graph (`graph_mirroring.symmetrize`) and stores the edited rows sparsely
    in canonical key order (`application/graph_control_edits.py`). A driven channel is refused
    by the existing formula-writer guard, and a held bone by the editor hold. Channel writes
    (B6) now use the same canonical order, so equal values compare equal.
  - **Shared edits.** Move, local turn, scale, FK turn and the midline FK rule moved from
    `graph_editor_shape` to `graph_control_values`, which works on positional arrays; the
    editor's Shape stage delegates to it, so both surfaces edit controls identically.
  - **Desktop.** `desktop/graph_display.py` (`App.graphDisplay`): a tree-row toggle per graph
    SCP, several at once; the Shape-stage drawing (a polyline through the displaced controls)
    in world space in an overlay view (`GraphDisplayView.qml`), so controls stay pickable
    inside the bone; a ray pick within the viewport's selection tolerance. A picked control
    feeds the workbench gizmo (`Viewport.selected`) with its world position and node frame;
    `start_transform`, `transform_delta`, `end_transform` and `rebase_transform` route to it
    first. Gizmo totals arrive in world space and are turned into the bone's frame: moves by
    the frame's inverse linear map, turns by its rotation part (polar decomposition), scale
    factors along the node frame as in the editor. A drag is one transaction of
    `graph.controls.set` commands: one undo step, and Esc restores.
  - **Read-only:** a held bone, a bone outside the editable scope, or a control with a driven
    channel shows the gizmo read-only.
  - **Live re-skin** uses the existing scheduling: each update changes the construction and the
    geometry job reuses the cached binding (deform only). Graph-attached children follow in
    stage C; the measurement is B8.
  - **Rejected:** folding graph controls into the curve authoring layer (`desktop/authoring*`),
    which is built around curve components and goes in stage D; and recomputing the drawing
    from sample frames, which the editor's Shape stage does not use.
  - **Evidence.** `tests/test_graph_control_edits.py` (8: sparse write, rebuild and undo; a
    drag is one undo step; rest leaves no record; unknown keys and short rows refused; a held
    bone refused; move, scale and local turn; an FK turn carries downstream controls and never
    the root) and `tests/test_graph_display_desktop.py` (5: placement in world space, pick and
    miss, a drag through the gizmo actions as one undo step, read-only while held, gizmo totals
    in the bone's frame). The mirrored write path has no fixture yet (no mirrored `.afgraph`).
  - **GUI inspection (2026-12-09)**, by a probe that drives the real window and grabs frames
    (screen control was unavailable over Remote Control): the graph toggle shows on both graph
    rows; the Shape-stage polyline and controls draw over the bone; a picked end control
    carries the gizmo; a Move drag lifts the end, the bone re-skins and the polyline and gizmo
    follow; undo restores. "Edit in graph editor" opens the bone in the editor's Shape stage
    titled "(document)" with "Apply to Branched"; while it is held the viewport gizmo is
    read-only, and closing the editor releases it. Not inspected: hand dragging with the mouse
    and the menus opened on screen (their actions are covered by the probe and tests).

- **Graph-to-graph joints (stage C, items 1–5, 9 and 10).**
  - **Old approach.** A graph SCP child of a graph SCP parent attached to the parent's skinned
    surface like any SCP child: a captured triangle and barycentric weights, the HINT or FLOW
    frame rule, and a receipt keyed by the parent's mesh asset. Its pose followed only after the
    parent's mesh was rebuilt, and its own reshaping moved its surface away from the joint.
  - **New approach.**
    - **Record.** `core/joints.py` `Joint(parent, child, manual)` names one control on each side
      (`SCP.joint`, persisted by `construction_codec`). The rigid relation stays in the
      attachment's 28-double binding, so receipts, recapture and the kernel keep one record. A
      pair joins graph-to-graph when both SCPs have a construction (`graph_pair`); a grouping
      parent has none (Q22).
    - **Joint frame** (`application/graph_joints.py`). Primary axis: the lever, from the far end
      of the control's branch to the control. Rest secondary axis: the branch tangent's frame.
      When the graph deforms the frame turns by the lever's minimal rotation, then by the
      control's own authored turn; the two cross axes carry the control's section scale
      (√(width·thickness)), so a thicker parent pushes its child out.
    - **Capture** (`joint_operations.capture`, worker). The closest control pair in world space
      (Q19), or the picked pair while both controls exist (Q20). The joint point is the midpoint
      of the two controls. The binding stores the control indices (0, 1), the joint point in the
      parent's scaled frame axes (15–17) and in the child's (18–20), and the child's frame
      relative to the parent's as two rotation rows (21–26), the layout `place()` already
      reads. Every SCP child capture (evaluation, skeleton update, assembly, the reconciler's
      child strategy) goes through `joint_operations.capture_child`, which picks the joint for a
      graph pair.
    - **Kernel** (`operations.hpp` `graph_support`, rule `FrameRule.GRAPH` = 6, attachment ABI 7).
      A parent publishes four points per control (origin and three scaled axis tips) as its
      source vertex block, read through the parent's pose, reflection and geometry offset like
      a surface. Placement reuses `place()`: support position = origin + axes·joint point,
      rotation = orthonormal support axes × relative turn. Dispatch
      (`joint_operations.inputs`) resolves the indices from the keys and turns the stored child
      part into the child's current anchor and turn, so placement is
      parent × Fp × relative × Fc⁻¹ and a reshaped child stays seated. CPU and CUDA share the
      header.
    - **Inputs.** The pose job's payload carries the assets, so the worker reads both graphs'
      frames from the snapshot's constructions through `GraphSkinCache` (deform only on a control
      edit), never from a geometry result. A graph child's pose is re-requested after its own
      construction publishes (`construction_tasks.pose_targets`), and its receipt names both
      constructions and the joint (`joints.provenance`). These stand in for the `graph` port
      (A4) until B8 measures whether children must move before the mesh.
    - **Mirror instances (Q23).** A reflected parent's published points are reflected by the
      source's pre-instance transform; the frame is rebuilt right-handed from the reflected axes
      at capture and placement alike, so the child stays proper.
  - **Rejected.**
    - The skinning frame at the control (the minimal rotation of the branch tangent) as the
      joint frame or its roll: an MCS branch's end tangent curls into the cap (76° off the lever
      on the capsule fixture), so a handle lift rolled the joint by 1.6° there, and the 0.5.0
      prototype measured a 31° swing of L4 for a 5 mm handle lift.
    - Binding to the nearest graph point to the joint (the prototype's rule): specification §5
      binds controls, which the user can pick and which keep identities through structure edits.
    - A 16-double relative transform in the record: two rotation rows and the existing
      offset/anchor fields reuse `place()` and `follow()` unchanged.
    - A pose ← own geometry edge to re-run a reshaped child: an SCP with deformers already has
      geometry ← pose, so a hooked graph child formed a cycle ("Cyclic pose dependency" in
      `test_origin_relocation_preserves_deformation_and_following_controls[False]`). The frames
      come from the construction, so the explicit request after the construction publishes is
      enough. The `graph` port must keep this in mind: once hook offsets enter the control values
      (§4.3), a child hooked to a control that follows its own pose depends on that pose.
  - **Evidence.**
    - `tests/test_graph_joints.py` (11): capture picks the closest pair and keeps the child in
      place; a rigid parent move carries the child; moving every parent control translates it;
      a reshaped child stays seated; a thicker parent pushes it out, seated; a lift inside the
      branch turns the joint frame by less than 0.5°; turning the parent's joint control turns
      the child by the same rotation; a picked pair is kept until a control disappears; save and
      open keep the joint; a reflected parent places a proper, seated child on CPU and CUDA;
      CPU and CUDA agree within 1e-12.
    - Four surface-attachment tests that paired two graph fixtures now check the joint
      equivalent (a new parent graph invalidates the receipt; a duplicate keeps the joint) or
      capture a surface binding explicitly before testing the surface rule.
    - **Real vertebrae** (BodyParts3D L3–L5 from the prototype's local data, through the editor
      pipeline into scratch `.afgraph` files; not committed): every joint seated within 1e-13 mm.
      Lifting the L4 mid handle next to its joint 5 mm turns the old tangent frame 8.18° and L4
      0.00°. Scaling L3's joint control on L4 ×1.3 lifts L3 3.57 mm and widens the L3–L4
      centroid spacing from 30.37 to 33.81 mm (prototype: 31.7 → 36.8 mm on its own graph).
  - **Not yet:** the topology assessment (item 8). Items 6 and 7 and the B8 measurement follow
    below.

- **Joint overrides and joint-aware attachment commands (stage C, item 6).**
  - **Old approach.** The Anchors page offered the surface anchor modes and the face and vertex
    locks for every SCP child. After stage C a graph pair ignored them silently: the joint
    replaced the surface binding, and `scp.attachment` accepted a lock that did nothing. The
    origin move read doubles 18–20 as the child-local anchor, which for a joint hold the joint
    point in the child's scaled control axes, so it would have moved the origin to the wrong
    place.
  - **New approach.**
    - **Commands** (`joint_operations.pick`, `reset`; `joint.pick`, `joint.reset`). A pick names
      the parent control, the child control or both by key text; the side not named keeps its
      current control. It records a manual joint and recaptures at the current pose, as one
      undoable edit. Reset clears `manual` and recaptures, so capture chooses the closest pair
      again. Keys outside the owner's graph and non-graph parents are refused with the reason.
    - **Eyedropper** (`desktop/graph_picker.py`). `GraphPicker.start` remembers the shown
      graphs, shows the parent's and the child's, and turns the next viewport control pick into
      the command with the picked key. The pick, a second press of the eyedropper or Esc ends it
      and restores the shown graphs. The viewport routes picks to it first
      (`GraphDisplay.pick`).
    - **Inspector.** For a jointed SCP the Anchors page shows Parent node and Child node
      (`JointNodeField.qml`: read-only key and an eyedropper), a line saying whether the nodes
      were picked or chosen automatically, and Reset (enabled for picked nodes). The surface
      anchor controls are shown only for children without a joint. The scene row carries
      `joint` (parent, child, manual).
    - **Surface settings refused on a graph pair** (`operations.refuse_surface_anchor`). A
      change of anchor mode or lock is refused with "joins its parent at graph nodes; pick the
      nodes instead"; the other settings, such as follow rotation, still apply.
    - **Origin move on a joint child** (`operations.anchored`, `joint_operations.located`). The
      move reads the kernel record, whose doubles 18–20 hold the joint's child-local anchor, so
      the origin lands on the joint point and the joint stays seated; the stored binding is kept.
  - **Rejected.** Disabling the surface controls instead of hiding them: a graph pair has no
    surface anchor to show, and the joint fields carry the same decision.
  - **Evidence.**
    - `tests/test_graph_joints.py` (15): pick, undo, redo and reset; refusals for unknown keys
      and non-graph parents; surface settings refused while follow rotation applies; the origin
      move keeps the world geometry, lands on the joint point and stays seated after a parent
      move.
    - `tests/test_graph_display_desktop.py`: the eyedropper shows both graphs, a viewport pick
      sets a manual parent node and restores the shown graphs; Esc cancels without picking.
    - Two surface-lock tests that ran on two graph fixtures (`test_anchor_lock_and_origin_move`,
      `test_failed_anchor_is_saved_and_can_be_repaired`) failed after stage C because the joint
      replaced the locks; they now run on `cube_assembly`, the fixture for surface behaviour that
      stage D removes with mesh import.
    - `test_origin_relocation_preserves_deformation_and_following_controls` compared a control
      frame with a relative tolerance only; its zero entries differ by 2e-16 after the move, so
      the comparison now has an absolute tolerance of 1e-12 (it failed this way on the baseline
      too).
    - **GUI** (offscreen probe with window grabs, scratch): the fields show the automatic keys
      (k5, k0); while picking the field reads "Pick a node in the viewport…", both graphs are
      shown and the eyedropper is highlighted; a pick sets k126 with "Picked nodes" and enables
      Reset; Reset returns to k5. No QML warnings. The probe's failed job is "Build skeletal
      guide layer: AVBD runtime unavailable", a source run without the AVBD runtime.
  - The fallback report when a picked control disappears comes with item 7 below.

- **Joint re-projection after structure edits (stage C, item 7).**
  - **Old approach.** A structure edit (`graph.update`, or Apply from the graph editor) replaced
    the construction and left the joints touching the bone alone. A joint whose node survived
    re-projected through its key at dispatch. One whose node vanished failed at dispatch
    ("Joint control … is no longer in the graph; recapture"), and a Prepare rebuild kept joints
    expressed in the old graph's control frames. Apply's report of dropped control values never
    reached the user: `BoneLink.apply` returned only whether the command ran.
  - **New approach.**
    - `graph_operations.install`, the one path for structure edits, calls
      `joint_operations.reprojected(session, entity, rebuilt)` after it installs the
      construction, in the same undoable edit. It looks at the bone's own joint and its jointed
      children.
    - A joint whose node on the bone survives keeps its key, so it re-projects through the
      persistent identity at dispatch (Q4).
    - A joint whose node vanished, and every joint touching the bone after a Prepare rebuild
      (`graph.apply` with a new asset; Q16), drops its picks (`manual=False`) and is marked
      edited with the parent's current placement remembered. The next evaluation recaptures it
      with the automatic rule where it stands.
    - Each rejoined SCP gives one report line, for example "Child rejoins at the closest nodes:
      node k12 is no longer in Parent's graph. Its picked nodes are cleared." The command
      returns `{"dropped": [...], "rejoined": [...]}`, and the graph editor's Apply notice now
      lists both (`graph_editor_bones.applied_notice`).
  - **Rejected.**
    - Re-choosing the closest pair after every structure edit: a surviving key keeps the joint
      the user saw, which is what persistent identities are for.
    - Recapturing inside the dispatch when a key is missing: the worker would publish a new
      joint the user never saw, with no report and no undo step.
  - **Evidence.** `tests/test_graph_joints.py` (18):
    - a faces edit keeps the joint, reports nothing and stays seated
    - suppressing the branch of a picked parent node reports the rejoin and clears the pick; the
      child stays where it stood, seated at the closest nodes
    - a Prepare rebuild of the child reports "rejoins at the closest nodes after its rebuild",
      keeps it in place and seated, and undo restores the joint
  - **Not yet:** the review rows for the rebuild come with the topology assessment (item 8),
    which runs before Apply; until then the report follows Apply.

- **Drag speed with graph-attached children (stage B8, measured 2026-12-09).**
  - **Measurement.** One `graph.controls.set` on a parent control per frame inside a drag
    transaction, timed until the parent's geometry and every jointed child's pose are published
    (`session.wait`), frames 6–40, on the `branched` fixture (1500 faces) with capsule children
    joined to it. Source run with the attachment ABI 7 build and the mock skin builder
    (scratch probe `b8_children.py`).

    | Children | Frame median | p90 | Max |
    |---|---|---|---|
    | 0 | 23.2 ms | 25.3 ms | 26.6 ms |
    | 3 | 28.7 ms | 29.4 ms | 29.6 ms |
    | 8 | 34.1 ms | 35.3 ms | 36.3 ms |

  - **Where the time goes** (3 children, per-job timestamps): the construction job (deform and
    finalize) runs in 3.0 ms and the pose job, joints included, in 5.4 ms; the construction job
    waits 17.6 ms in the queue. About 8 ms of each frame is computation; the rest is
    scheduling.
  - **Result.** Under the 50 ms budget with eight children, so `geometry` stays inline and
    nothing is demoted to the worker. The queue wait is the next place to look if a larger
    assembly approaches the budget. Children joined to an unaffected branch do not move (their
    control frames are unchanged).
  - **Not measured:** the desktop frame with rendering, and the GraphSkinCache byte bound
    (still 32 entries; nothing in the drag evicts).

- **Topology assessment for graph edits (stage C, item 8, 2026-12-09).**
  - **Old approach.** `graph.apply` and `graph.update` installed the edit directly. An edit that
    rebuilt the surface left surface dependents to fail at evaluation. Checked at ffd8c9e2:
    `faces` +300 on `branched` with an imported cube on its surface applied, and the cube failed
    with "Attachment topology or indexing changed; recapture/rebuild required."
  - **New approach.** `graph_proposals` decides whether the edit reshapes the bone (a Prepare
    change, which gives a new asset, or new `faces`/`smooth`) and what it breaks. Reshaping edits
    with breaking dependents go through `graph.replace.assess` → review → `graph.replace.apply`,
    which reuses the mesh replacement pipeline (`replacement_assessments`, the reconciler's
    `assess`/`recapture`, `replacement_reviews.install_records`, the review dialog). The worker
    builds the proposed bone with its own asset copy and compares surfaces with
    `topology.same_topology`, so a reshape that keeps the topology needs no review.
  - `graph.apply`/`graph.update` call `require_reviewed`: an unassessed breaking edit is refused
    with "This change gives {name} a new surface that N dependent binding(s) cannot follow;
    assess it for approval first." No client can skip the review.
  - **Rows.** The reconciler's rows for `replaced(False)`, plus the owned rows of the mesh
    replacement policy. For a graph bone the owner binding row appears only when a child locks
    an anchor face or vertex. Jointed children are never rows: `owner_binding` skips them and
    they re-project (item 7), after both an approved rebuild and Replace source.
  - **Desktop.** `GraphReplacementPanel` subclasses the shared `ReplacementPanel`. The editor's
    Apply assesses first; with nothing to review it runs `graph.apply` at once, otherwise the
    review opens in the graph editor window (heading "Apply graph changes", confirm "Apply
    changes"; the confirm label is now a per-producer property). Each Apply concludes once with
    the report, a refusal or a cancel, which the editor shows as before. Closing the editor
    cancels an open review.
  - **Topology lock.** `construction_policy.topology_locks` guards curve and primitive sampling
    settings. Graph edits never consulted it, so the plan's "no hard lock" needed no change.
  - **Evidence.**
    - `tests/test_graph_replacement.py` covers five cases: a refused reshaping edit; no review
      for a threshold edit or a jointed capsule's faces edit; an approved faces edit
      recapturing the cube, with undo; a refused-then-reviewed Prepare change with a new
      asset, with undo; and an approved rebuild rejoining a joint in place.
    - `tests/test_graph_editor_bones_desktop.py` checks the editor Apply opening the review and
      applying on approval.
    - Source run, `branched` (1800 faces) with a cube child: `graph.update` refused; assessment
      19–37 ms (4 runs) with one row; apply recaptures the cube (ready).
    - GUI: the probe `gui_review_probe.py` shows the review over the graph editor, listing the
      cube's recapture row, the confirm disabled until approved, and "Applied to Femur." after
      approval. No QML warnings.
  - **Rejected approaches.**
    - Counting every graph child under the bone as an owner binding row. This broke the
      deletion-during-construction case and listed joints, which re-project without approval.
    - Assessing every Apply. Edits that keep the surface stay one step, as before.
    - Running the assessment on the GUI thread. The proposed bone's skin build belongs on the
      worker, like Replace source.
  - **Limits.** Guides and catalogue regions are not rows yet; they join with guide layers
    (stage D5) and are still refused at evaluation. A rebuild's cleared joint picks show in the
    applied notice rather than as review rows.

- **Stage D part 1: BODY, LOFT and SEGMENT_CHAIN removed (2026-12-09).**
  - **Old approach.** Seven SCP kinds and their editors existed side by side:
    - BODY and LOFT SCPs built from Curves they consumed, with sampling settings, body pieces
      and a native base cache (`af_body_base`, `af_curve_deform`, `af_loft`).
    - SEGMENT_CHAIN built a parameter-driven boolean union (`af_segment_chain`).
    - Split along guide (`scp.split`), Body from guide, Base topology editing and the
      CURVE/BASE deformer stages on SCPs.
  - **New approach.** The graph SCP is the only authored SCP kind. IMPORTED stays until SCP
    surface attachment goes in part 3 (see the plan's order note), together with the legacy
    `SCP.asset` migration (`construction_codec.migrate_imported`), which feeds IMPORTED.
    - New Curves are standalone (`object_operations.straight_curve`).
    - Curves are edited with the `curve.*` object commands; graph SCPs with
      `graph.controls.set` and the graph editor.
    - Surfaces keep `consumed_paths` and `curve_consumers`, now Surface-only.
  - **Removed.**
    - Commands: `primitive.create`, `primitive.update`, `primitive.from_curves`,
      `primitive.curve_mode`, `primitive.make_independent`, the entity-scoped `curve.*` and
      `point.*` commands, `body.update`, `chain.*` and `scp.split`. `primitive.inspect`
      stays for IMPORTED and GRAPH.
    - Modules: `scp_splitting`, `segment_operations`, `core/primitive_sampling`,
      `core/segment_chain`, `native/bodies`, `native/segment_chain`, `native/base_cache` and
      `desktop/body_guide_span`.
    - Native: `curve_body.cpp`, `curve_deform.cpp`, `loft.cpp` and `segment_chain.cpp`, with
      their CMake entries and header declarations. `grid_faces` moved to
      `construction_mesh.cpp` (Surfaces and tissues use it). `af_path_body` stays; an
      experiment script uses it.
    - QML: `BodyDimensions`, `BodyFromGuide`, `BodyGuideSpan`, `SegmentChainInspector`,
      `SplitAction` and `SplitTool`, and the Body fit, Base topology, Segment chain and
      Sampling pages of `PrimitiveInspector`.
    - Examples: `primitives.json` and `segment_chain.json`. The new `graph_scps.json`
      imports two graph SCPs, hooks a construction point and saves; `issues.json` uses a
      cube import with a thickness edit.
  - **Tests.**
    - Ported to graph SCPs: `tests/graph_fixtures.bend` (a `graph.controls.set` on the first
      control) replaces the old curve-point lift. Height assertions became relative to the
      bone's bounds before the edit, since a graph bone's top is not at a fixed height.
    - Ported: construction contracts, primitive lifecycle, profile diagnostics and lifecycle,
      issue integration and lifecycle, deletion, reconstruction desktop, shortcut geometry
      barriers, skeleton update reuse, guide ink, view gestures, authoring transport, curve
      queries, property addresses (the SEGMENT_CHAIN case became GRAPH), automatic routing
      lifecycle, headless issues, document index, property projection, assembly
      graph/mirrors/lifecycle and skeleton update controls.
    - "Pose edit during first construction" became "pose edit during construction". A graph
      SCP exists only once its import job finishes, so the edit lands during a rebuild.
    - Deleted test files: `test_segment_chain`, `test_segment_material`, `test_body_closure`,
      `test_curve_parity`, `test_boolean_exterior_bindings`, `test_attachment_auto_strategy`,
      `test_scp_splitting`, `test_consumer_sampling`, `test_direct_navigation`,
      `test_fiber_consumers`, `test_fiber_copy` and `test_parametric_deformation`, with the
      Blender 5.0.1 curve, segment and retained-thumb fixtures.
    - Deleted single tests: 56 more that created SCP curve consumers (`primitive.from_curves`)
      or SCP CURVE-stage deformers, in curve conversion and engine, editing query domains,
      fiber bindings and editing, junction identity, mirror junctions, parametric Bézier and
      consumers, parametric resolution policy, property queries, shared curves, shortcut copy,
      standalone editing and the variant tests. Also: the body/loft tests in
      `test_primitives`, the consumer cases in automatic routing and routing layout, the
      body-piece backsolve cases in shortcut attachment edits, the base cache eviction case and
      the two collapse cases in skeletal enclosure inputs.
    - Coverage lost with no replacement:
      - Union material backsolve (segment chain).
      - Shared-curve consumer locks: what they protected no longer exists.
      - The collapsed-guide cases: a shrinkwrapped loft sheet collapsed, which a graph SCP
        does not reproduce. Shrinkwrap goes in part 2.
  - **Tools.**
    - Ported:
      - `check_portable` (`graph_scps` and `curve_edits`), `workflow_portable`,
        `profiler_portable`, `check_headless_workshop`, `construction_portable` and
        `authoring_workflows_portable` (replace mesh in place of replace-and-split).
      - `shortcuts_portable` and `comparison_portable`: a graph subject beside the
        Parametric circle; a project with a graph asset saves as format 15.
      - `curve_interaction_acceptance`, `view_gesture_acceptance` and `snap_drag_diagnostic`.
      - Shared helpers moved to `tools/acceptance_support.py`.
    - Deleted: `primitive_acceptance`, `primitive_interaction`, `primitive_performance`,
      `primitive_workshop`, `scp_split_acceptance`, `consumer_sampling_acceptance`,
      `construction_extensions_acceptance`, `standalone_audit`, `standalone_geometry_audit`,
      `geometry_pipeline_comparison`, `segment_chain_portable`, `check_shortcut_parity`,
      `usability_render_checks` and `projection_acceptance`.
    - **Pending, not qualification steps.** These GUI and diagnostic tools still create
      bodies or open removed panels. They are ported after parts 2–4, which change the same
      panels again:
      - `inspection_acceptance`, `numeric_input_acceptance`, `stable_inspector_acceptance`,
        `usability_037_acceptance`, `usability_acceptance` and `workbench_layout_acceptance`
      - `workbench_048_acceptance`, `workflow_acceptance`, `construction_editor_acceptance`
        and `issues_acceptance`
      - `shortcuts_editor_acceptance`, `shortcuts_migration_ui`,
        `shortcuts_profile_workload`, `shortcuts_scene_acceptance`,
        `shortcuts_workflow_acceptance`, `shortcut_policy_layout_acceptance` and
        `snapped_routing_acceptance`
  - **Evidence.**
    - Full suite (source, mock skin builder, attachment ABI 7): 164 failed, 2954 passed,
      against 170 failures at the stage C close (c8 baseline, before part 1).
      - Six failures are new by name. One is the renamed origin relocation test, which
        failed under its old name.
      - Two fail on 81465a59 too when run alone: skeleton update preview, legacy tissue point.
      - Two are intermittent on both trees, 6 runs each: nested child emergence failed 2/6
        here and 4/6 at 81465a59; surface origin relocation failed 2/6 on both.
      - The last, shortcut retained bindings, passes alone.
    - Packaged-step equivalents from source (scratch runner that maps `--cli` to
      `python -m anthroforge`): `graph_scps`, `curve_edits`, `shortcuts` and `comparison`
      pass. The desktop smoke reports one QML warning, `BrowserTreeRow.qml:44: ReferenceError:
      App is not defined`, which HEAD (81465a59) shows too.
    - mypy (configured files): 474 errors against 828 at 81465a59, none new. Two new
      `Primitive | None` reads in graph code now go through `graph_proposals.primitive`.
    - No new function over 15 lines.
    - Native: `af_native` rebuilt with the four sources gone. Native paths, geometry
      preparation, Surface, Surface-branch and tissue refinement tests pass on the new
      library. The failures left in those files are the baseline ones.
    - QML check: 225 files, 0 API errors.
  - **Limits.** The pending GUI tools above are not run. `tools/skeleton_shortcut_migration.py`
    and `finalize_skeleton_shortcuts.py` are historical and unchanged.

- **Graph-control hooks (stage A2, second part): evaluation, follow and lifecycle (2026-12-09).**
  - **Model.** `ElementRef` gains kind `GRAPH`, whose `part` is a control key's text (`k4`,
    `m3-7.0`), and `core/hook_targets.py` accepts it only when the target SCP's construction
    has that key. `Control` gains `follow_part`: a hook that follows a graph control stores the
    SCP in `follow` and the key in `follow_part` (validated in `core/hooks.validate_follow`).
  - **Evaluation (`application/graph_hooks.py`).**
    - Old: graph SCPs had no hooks; SCP deformer hooks moved generated vertices after
      construction.
    - New: a hooked control's point (after its authored edit, in world) moves by the same
      `strength × weight × (H·B⁻¹·p − p)` as every hook element, brought back into the SCP's
      local frame and added to the control's displacement. The hook's uniform scale (the cube
      root of its relative motion's determinant) multiplies the control's cross-section scale.
      The result is an evaluation-only construction; nothing writes it to the document.
    - It applies where a construction is read for geometry or joints:
      `Evaluation.geometry`, pose propagation (`evaluation.hooked_propagation`) and every joint
      capture (`graph_hooks.capture_child`, used by evaluation, dependent recapture, skeleton
      update and assembly import). Each restores the authored construction afterwards, so the
      captured offsets match what propagation reads.
    - Propagation receives the hooked SCPs, so the joint's provenance hash (and the pose
      receipt) names the hooked construction. Before this, a hook's motion left the receipt
      unchanged, and the jointed child was skipped as up to date.
  - **Dependencies.**
    - A hook is a producer of a bound graph SCP's `geometry` (`dependency_graph.hook_edges`),
      and a finished geometry result already requests the jointed children's poses.
    - A jointed child's pose now depends on its parent's `geometry`, as a surface-attached
      child depends on its parent's surface. This edge was missing since stage C (joints were
      scheduled only through `construction_tasks.pose_targets`); without it, a hook following
      a control of a jointed child of the bone it moves would loop undetected.
    - A hook following a graph control reads that SCP's `pose` and `geometry`.
  - **Follow.** `hook.follow` (control, entity, part) keeps the hook's world placement. The
    followed frame is the control's rigid graph frame after authored edits and the other
    hooks on that graph. `Frames` resolves it live when given the graph assets
    (`control_tasks` does, and publishes the result); without them it reads the hook's
    accepted frame, since about 60 callers build `Frames` without assets. Following a control
    the hook moves, on its own bone or through a joint, is a dependency cycle: the command
    refuses it and its transaction is cancelled.
  - **Lifecycle (`application/graph_hook_lifecycle.py`, Q33).**
    - A Graph-stage edit keeps the bindings and follows whose controls survive and drops the
      rest, one report line each. A hook that loses its followed control stays where it was.
    - A Prepare-stage rebuild moves every binding and follow to the new control nearest the
      old one's rest point; weights, bind transforms and a follower's offset are kept.
    - The changed hooks are installed in the same document replacement as the bone (through a
      `**fields` pass-through on `Session.replace_entities` and `install_records`), since
      validation refuses a binding to a control the construction no longer has. Both apply
      paths use it: `graph_operations.install` and the reviewed `graph_replacement.apply`.
    - **Deviation from the plan:** the rebuild's moves are listed in the apply result
      (`hooks`, beside `rejoined`), not in the review before approval, as the joints are.
  - **Mirroring.** Unchanged rule: a hook joins its targets' mirror rule through its bound
    targets, which now include graph SCPs. A hook on a mirrored graph SCP is not tested yet.
  - **Pending.** The legacy deformer commands `hook.reset`/`hook.recenter` stay until stage D
    part 2. The desktop is the next entry.
  - **Evidence.** `tests/test_graph_hooks.py`, 12 tests:
    - one hooked control moves the mesh exactly like the same authored edit, and the
      authored construction is unchanged;
    - disabling restores the surface; hook scale equals the same cross-section scale;
    - hooking every parent control carries the jointed child by the hook's translation;
    - only existing controls of a graph SCP can be hooked; save and open keep the binding
      and its effect;
    - a suppressed branch drops its bindings with a report; a Prepare rebuild moves the
      bindings to existing controls and undoes once;
    - a following hook moves with its control and carries what it moves, and save keeps the
      follow; following a control it moves (own bone, or a jointed child) is refused; a hook
      whose followed control is removed stays where it was.
  - **Full suite** (source, mock skin builder): 163 failed, 2967 passed, against 164 at the
    stage D part 1 run. Two of the four failures new by name pinned the graph edit's result
    dict and now expect its `hooks` key. The shortcut readiness test (`MANUAL`) passes 3 of 3
    alone. `test_origin_relocation_preserves_deformation_and_following_controls` fails on
    HEAD too when run alone (both parameters), from the mock guide transport ("Kinetic
    contact projection did not converge"). mypy: no new errors. No new or modified function
    over 15 lines; `Control.__post_init__` gave its lattice checks to `validate_cage`, and
    `control_edges` now adds the hook edges, to stay within it.
- **Hook desktop (stage A2, item 8, 2026-12-09).**
  - **Where each task is now.**
    - *Hook something:* select a graph SCP, a Curve or a Point (or pick one graph control, or
      curve points and handles in curve editing) and use **Hook…** in the bottom bar. Its
      panel names what will be hooked ("Hook 9 controls of Forearm"), offers **New hook** and
      a searchable list of existing hooks to link to. A hook already moving every element shows
      "· linked". A new hook is selected at once.
    - *See and tune what moves an object:* the object's inspector gains a **Hooks** topic
      (category "Placement & links") listing each hook that moves it, with its enabled check,
      select and unlink. Choosing a hook shows its strength and the weight of each of this
      object's elements, with unlink per element.
    - *Edit a hook:* the hook inspector's Bindings page has **Effect** (enabled, strength,
      Rebind here), **Follows** (a parent list running `hook.follow`; for a graph SCP a
      control field with an eyedropper that picks the control in the viewport) and **Moves**
      (every bound element, owner and label, with weight and unlink).
    - *Find a hook:* the tree lists a hook under each graph SCP whose controls it moves, as it
      lists a bound curve; workspace focus on that SCP keeps the hook
      (`workspace_policy.hooked_graphs`). In the viewport a hook is a control marker in the
      "hooks" category (hide and lock as before); a hook inside a bone is reached with
      Alt-click (deeper selection), since the bone hides its marker.
  - **Ownership.** `application/hook_queries.py` derives the hookable elements of a selection
    and the hook rows (no Qt); `desktop/hook_tools.py` (`App.hookTools`) publishes them and runs
    `hook.create`/`hook.link`. Every edit goes through the existing `hook.*` commands, so undo
    and validation are unchanged.
  - **Routes moved.** The hook inspector replaces the hook's Connections / Following / Add
    binding editor; "Add binding" is now the Hook tool on the object. The deformer stack's
    "Hook" entry (a legacy SCP deformer hook) is removed; existing legacy deformer hooks keep
    their cards until stage D part 2 removes the deformer stack.
  - **Found in passing.** `BrowserTreeRow.qml` (stage B5) used `App` without importing
    `AnthroForge.Desktop`, so the tree's show-graph toggle raised a ReferenceError and did
    nothing. It now imports the module; no other QML file uses `App` without it.
  - **Evidence.**
    - `tests/test_hook_tools_desktop.py`, 6 tests: a bone offers all its controls and a
      picked control alone; New hook binds and is selected; linking an existing hook; a
      non-hookable child offers nothing; curve components map to elements; a hook sits under
      its bone in the tree and in focus (fails on the old `object_anatomy`).
    - Real Qt input on the main workbench (scratch probe, captures in `build/hook-gui/`, not
      committed), 1440 × 900 and 1050 × 680: the Hook tool and panel, New hook (9 controls
      bound, selected), the Hooks topic, a weight typed to 0.50, unlink and Ctrl+Z, following
      Forearm (the control field and eyedropper appear; picking starts and cancels), the tree's
      graph toggle, and Alt-click selecting a hook inside the capsule. No QML warnings.
      Fixed on the way: the Hooks topic showed an empty block above its rows, sections had no
      headers, the hook overview said "No objects bound." for a hook moving graph controls, a
      free Point's element read "Point · Point", and the tool's tooltip covered the panel's
      last row.
    - Not exercised: picking a control with the eyedropper (the graph picker is the one
      stage B5 tests), and a hook on a mirrored graph SCP.
    - **Full suite** (source, mock skin builder): 159 failed, 2976 passed, against 163 at the
      A2 second-part run; five failures from that run now pass. The one failure new by name,
      `test_preview_is_isolated_and_apply_propagates_with_one_undo` ("Acknowledge the current
      attachment changes"), fails 4 of 4 alone at HEAD `2de7a466` and passes 1 of 3 alone on
      this tree. mypy: 472 errors against 473, none new. No new or modified function over 15
      lines.

- **Stage D part 2: deformers other than Hook, lattices, Shrinkwrap, modifiers and SCP
  thickness removed (2026-12-09).**
  - **Old approach.** An SCP carried `deformers`: `Deformer` bindings from a `Control` to a
    `Target` stage (BASE, CURVE, GEOMETRY, LATTICE) of kind HOOK, LATTICE, SHRINKWRAP,
    SUBDIVISION or DISPLACE. `construction_evaluator` ran them in a stage loop after
    construction (`deform`, `apply_binding`, `wrap`, `cage`, `mesh_binding`, `applies`), then
    Simple Solidify from `SCP.thickness`. A `Control` was a HOOK or a LATTICE cage (points,
    resolution, interpolation, outside, weights), and the workload estimate had one stage
    per deformer kind.
  - **New approach.** A graph SCP's geometry is its hooked construction, finalized:
    `finalize(construct(hooked(...)))`. Standalone hooks (A2) are the only control. The
    workload has one construction stage. An imported SCP is its source mesh until part 3.
  - **Deviations from the plan.**
    - `Control` keeps its name, kind HOOK only, until stage E. The plan renamed it to `Hook`
      here; the rename changes saved field names, so it goes with the stage E format change
      instead of changing the codec twice.
    - `af_solidify` stays: skeletal volumes thicken open sheets with it. Its settings moved to
      `core/solidify.SolidifySettings`; they are no longer an SCP property. `af_hook` stays
      for standalone hooks (`native/construction.weighted_hook`); the falloff hook went.
  - **Removed.**
    - Data: `Deformer`, `Target`, `Thickness`, the cage fields and `validate_cage`,
      `SCP.deformers`, `SCP.thickness`, `core/shrinkwrap.py`, `core/deformer_references.py`.
    - Commands: `deformer.*`, `lattice.point`, `lattice.resize`, `shrinkwrap.*`,
      `modifier.*`, `thickness.update`, `hook.reset`, `hook.recenter`; `control.create`
      accepts only hooks and `control.update` only a name.
    - Modules: `deformer_operations`, `membership`, `shrinkwrap_operations`,
      `geometry_modifiers` (application and native), `native/falloff`, `native/influence`,
      `native/shrinkwrap`.
    - Native: `lattices.cpp`, `shrinkwrap.cpp`, `simple_subdivision.cpp`,
      `curve_mapping.cpp` and `influence.cpp`, with their CMake entries and declarations.
    - Desktop: `DeformerStack`, `ModifierCard`, `ShrinkwrapSettings`, `ThicknessInspector`
      and `WeightValues`; the cage pages of `ControlInspector` (now a hook's Transform and
      Bindings pages); the Deformers and Thickness pages of `PrimitiveInspector`; lattice
      branches in `SelectionTools`, `WorkbenchToolStrip`, `BrowserTreeRow` and
      `InspectorNavigation`; cage lines, deformer member/weight selection and the "cages"
      presentation category.
  - **Persistence.** The codec refuses a project that still has deformers, cage data,
    non-hook controls or thickness: "Deformers, lattice cages and thickness were removed in
    0.5.2; <name> uses them." (the part 1 precedent). A saved view that names the "cages"
    category opens with that entry dropped, since it is display state only.
  - **Behaviour that had to move.**
    - The registry now records a hook as consumed by the objects whose elements it moves
      (`object_registry.construction_consumers`). The removed deformer edge had carried this,
      and shortcut ownership walks it: a shortcut driving a hook's transform names the SCP the
      hook moves as its attachment scope (`test_surface_override_waits_for_parent_geometry...`).
    - `document_index.reference_signature` for a hook includes its bound targets and
      `follow_part`, so a change to either is no longer reused as unchanged structure.
    - Numerical edits no longer resize cages (`property_geometry`). Replacement and graph
      proposal reviews no longer list deformer or thickness changes. A curve's resolution is
      no longer locked by point membership. Relationship refreshes watch `bindings` instead
      of `deformers`.
    - `examples/issues.json` makes its pending output with an `scp.transform`; the
      thickness edit is gone.
  - **Tests.**
    - Ported: the construction contract hook cases (a hook on every control of a graph SCP;
      a new hook follows the SCP unless it is jointed; moves are relative, since a hook is
      made at its elements' centre), primitive lifecycle, control parenting, delete impact,
      shortcut barriers, document index, native preparation (the grouped edit now spans two
      framed curves), geometry preparation (a weighted hook), editing query domains (a hook's
      single CONTROL component), property address resolution (HOOK replaces LATTICE),
      reconstruction desktop and shortcut comparison. Solidify parity moved to
      `test_solidify_parity.py`; a native `weighted_hook` case joined `test_standalone_hooks`.
    - Deleted test files: `test_geometry_modifiers`, `test_shrinkwrap`,
      `test_shrinkwrap_parity`, `test_anatomy_primitives`, `test_primitives` and
      `test_primitive_parity`, with the fixtures `blender501_edges`, `blender501_shrinkwrap`,
      `blender501_simple`, `skeleton_primitives` and `skull_primitives`.
    - Deleted single tests: zero-weight shell round trip, duplicate remapping of shared
      hooks (duplication copies no hooks), indexed deformer removal review, cage resize,
      cage formula locks (two), positional cage arrays, single-weight vectors (two), influence
      semantics and cage edges.
    - Coverage lost: positional (`#n`) member addresses. No authored property of a curve,
      graph SCP, hook or tissue is a positional array any more, so the canonical-index rules
      in `property_catalog` have no test.
  - **Tools.**
    - Deleted: `capture_deformer_edges`, `capture_shrinkwrap` and
      `capture_anatomy_primitives`. `check_portable` labels its hook step "hooks".
    - No longer import (removed `Deformer`): `native_boundary_audit`,
      `qualify_shortcut_owner_binding`, `qualify_shortcut_parity_metrics`,
      `shortcut_parity_compare`, `shortcut_parity_metrics`, `shortcut_parity_summarize` and
      `skeleton_shortcut_shape_review`. With `skeleton_shortcut_pelvis`,
      `skeleton_shortcut_pelvic_hooks` and `check_skeleton_shortcut_hooks`, which issue
      lattice and deformer commands, they belong to the 0.4 skeleton-shortcut migration and
      Blender parity work and are historical, like `skeleton_shortcut_migration`.
    - Added to the pending GUI tools: `direct_workflow_acceptance` (adds a deformer, selects
      members). Already pending and now also deformer-bound: `issues_acceptance`,
      `shortcuts_editor_acceptance`, `workbench_layout_acceptance`, `workflow_acceptance`.
  - **Found in passing (not part 2).**
    - A hook that follows a jointed graph SCP whose controls it moves never finishes: the
      jointed SCP's pose reads its own joint control, the control reads the hook, and the
      hook follows the pose. `control.follow` and `hook.follow` both accept it and the
      attachment job runs on with the scheduler blocked. It fails the same way at
      `2de7a466` (HEAD's native library rebuilt in a scratch directory). The follow-child case
      of `test_origin_relocation_preserves_deformation_and_following_controls` is a strict
      expected failure until it is refused or finishes as a failed cycle.
    - The `assembly` fixture (box with a capsule child at x = 7) sometimes reports "Kinetic
      contact projection did not converge": 1 of 6 runs at `2de7a466`. Tests that assert no
      scheduler errors after it are intermittent on both trees.
  - **Overview route kept.** The overview's "Affects" row for a hook read the removed
    `bindings` state. The authoring state now publishes `moves` (the objects whose elements
    the hook moves, from `bound_targets`), and `test_hook_overview_names_the_objects_it_moves`
    covers it.
  - **Batching test rebuilt.** `test_full_evaluation_crosses_pose_geometry_boundaries` made
    each SCP's hook follow its jointed SCP, which is the cycle above. Its child hook now
    follows a sibling, and the test asserts the three batches by name
    (`[{parent}, {child, sibling}, {leaf}]`) instead of only their count.
  - **Evidence.**
    - Full suite (mock AVBD, attachment-graph library): 162 failed, 2840 passed, 1 xfailed,
      against 159 failed and 2976 passed at `2de7a466`; the passed count fell with the
      deleted tests. By name, three baseline failures are gone (two in deleted files, one
      retained-binding case now passing) and six are new. The batching test was ported as
      above and passes 3 of 3. The other five fail intermittently at `2de7a466` too, in
      repeated isolated runs on both trees: the origin relocation `[False]` case (the
      `assembly` fixture), `test_backsolve_preserves_owner_anchor_and_authored_binding`,
      `test_readiness_survives_edit_pause_and_evaluation[MANUAL]`,
      `test_surface_origin_relocation_preserves_world` and
      `test_saved_legacy_point_refreshes_rest_once_on_open`. A rerun of the desktop,
      authoring, control and late-touched test files gave 13 failures, all baseline.
    - Native rebuild (windows-dev) after the source removals: ctest 5 of 5.
    - mypy: 472 errors, as at `2de7a466`; one `hook_operations` message changed wording.
    - QML check: 224 files, 0 API errors. No new or modified function exceeds 15 lines
      (`property_writes.prepare`, 16, is unchanged from `2de7a466`). Ruff: only the
      pre-existing long lines; touched files keep their formatting.
    - GUI probe (headless workbench, captured and inspected): the SCP topic menu offers
      Source mesh, Hooks, Transform, Bindings, Calculation, Guide surface and Display &
      evaluation, with no Deformers or Thickness; a hook offers Bindings and Transform, its
      overview reads "Affects · Forearm" and its Moves list names the graph control; no QML
      warnings.
    - CLI: `examples/issues.json` and `examples/graph_scps.json` run with every operation ok;
      the saved graph project inspects as 3 entities and 1 hook.

- **Review fixes from Codex (2026-12-09), after stage D part 2.** Ten findings, all checked
  against the code; each fixed one has a test that fails on `0f849d2c` and passes now, except
  item 8.
  1. **Replace source compared the wrong surfaces (P1).** It compared the old and new *source*
     meshes, but dependents are bound to the evaluated surface, and a graph SCP's surface is not
     its source (a `faces` edit, for one). It now evaluates the candidate first and compares the
     accepted surface with the candidate's, as the graph edit review already did. The anchor
     lock adjustment moved after the comparison; it places the bone and leaves its surface
     alone. Test: `test_a_reshaped_bone_is_compared_by_its_evaluated_surface`.
  2. **Replace source evaluated with stale hooks (P1).** A new graph file's identities mean other
     controls, but the candidate was evaluated with the hooks still bound to the old ones (the
     document then failed validation), and apply did not move them. `graph_hook_lifecycle` now
     has a pure `hooks_after(engine, document, assets, item, previous)` that both workers call
     before evaluating, through `with_hooks`, which replaces the bone and its hooks together
     (a binding is valid only against the construction it names). Replace source's apply
     installs the moved hooks with the bone. A Prepare rebuild in the graph edit review had the
     same gap and takes the same path. Test: `test_replace_source_moves_hooks_to_the_new_graph`.
  3. **A link could close a cycle (P1).** `hook.link` had no cycle check, unlike `hook.follow`.
     Both now call `control_operations.require_acyclic`. The same review showed the cause of the
     jointed self-follow hang recorded under part 2: the dependency graph did not know that a
     jointed SCP's pose reads its own control frame, which its hooks move. `hook_edges` now makes
     each hook a producer of a jointed SCP's pose as well as its geometry. `hook.follow` refuses
     that cycle; `control.follow` accepts cycles by contract (the cycle tests), and this one now
     finishes as failed instead of never finishing. The strict expected failure in
     `test_origin_relocation_preserves_deformation_and_following_controls` became a test of the
     failed cycle (`test_following_the_jointed_bone_it_moves_finishes_as_a_failed_cycle`), and
     the batching test's child now waits for the sibling its hook follows:
     `[{parent}, {sibling}, {child, leaf}]`. The proposed follow-up task is moot.
  4. **A rebuild cleared manual joint picks without review (P2).** Plan C7 lists them in the
     review; a rebuild that broke nothing else applied at once and only reported them. Each
     manually picked joint touching a rebuilt bone (graph edit review or Replace source with a
     new graph) is now a `JOINT_PICK` row to approve, `graph.apply` refuses such a rebuild
     unassessed, and the candidate's baseline covers every listed target, so the review can
     name it and refuses if it changed. Test:
     `test_a_rebuild_lists_the_manual_joint_picks_it_clears_for_approval`.
  5. **The viewport drew and picked hooked controls at their authored positions (P2).**
     `graph_display.shown` now reads the hooked construction, like skinning and joints.
  6. **Properties and drivers broke graph symmetry (P2).** `graph.controls.set` mirrored a write
     onto the twin; the property path did not. Both now use
     `graph_control_edits.symmetrized`. Test:
     `test_a_property_write_on_a_mirrored_bone_moves_the_twin_too`.
  7. **An editor graph edit discarded surviving control values (P2).** The editor still applied
     the 0.5.0 rule (a graph change resets shape edits, specification_050 §3); architecture_052
     A2 keys authored values by persistent identity so they survive, and the bone-level path
     already kept them. Detail, remove, merge and slide edits now keep each surviving control's
     values and the FK root (`graph_editor_graph.kept`); turning graph mirroring on or off and
     Prepare changes still reset them. The confirmation now says "edits of the controls it
     removes". specification_050 §3's example is superseded for graph-stage edits.
  8. **Skinning snapped to no turn near a reversed tangent (P2).** `minimal_rotation` returned the
     identity from a dot product of -0.999 (about 177.4°), a jump from a near half turn. The
     closed form is accurate to about eps/sqrt(1+c), so it now runs until 1+c < 1e-12 and takes
     a half turn about a perpendicular axis only there. No test reproduces a visible jump: two
     sweeps of an end control through a full reversal on the mirroring fixture gave the same
     deformation before and after (largest step 0.0040 against a median of 0.0022), so this
     path is not reached there. Native rebuilt, ctest 5 of 5.
  9. **The viewport kept a selection whose control an edit removed (P2).** `synchronize` now
     clears it (`present`), instead of failing in `scene_data`.
  10. **Invalid control scales failed only at evaluation (P2).** The core record now refuses a
      scale, width or thickness that is not positive, so the edit is refused before it commits.
  - **Not covered.** Codex also saw divide-by-zero warnings while the right hip built its joint
    frames (final frames finite); not reproduced here, as it needs the real hip data. The 0.5.2
    acceptance scenario (spec §11) and a rendered drag measurement on real bones remain for
    qualification.
  - **Evidence.** Full suite: 161 failed, 2851 passed, against 162 and 2840 after part 2. New by
    name: the driver channel test, which failed only on an intermediate state (drivers write
    through a formula context with `resources` but no `assets`; fixed and passing), and the
    renamed origin relocation test, the known `assembly` fixture flake (passes 2 of 3). Gone:
    the old batching expectation, the old `[False]` name and one surface relocation flake. The
    graph, hook, joint, editor, replacement and dependency test files pass (194). mypy 472, as
    after part 2; no new or modified function over 15 lines; ruff clean on touched files.
    Native rebuilt (windows-dev), ctest 5 of 5.

- **Stage D part 4: shortcut attachment policies (2026-12-09).** Done before part 3, because
  the shortcut capture read the attachment fields part 3 deletes.
  - **Old approach.** A shortcut or driver carried an `AttachmentPolicy`: an optional scope,
    owner backsolve (keep the owner's anchor by translating it) and per-descendant overrides of
    anchor modes, rotation following and strategy. Opening a shortcut edit with a policy ran a
    capture job that snapshotted the owner and its descendants, captured override bindings and
    the owner anchor natively (`af_shortcut_*`), and attachment evaluation backsolved the owner
    and gave it a `shortcut_pose` output. The inspector had an Attachment policy page and an
    Attachments topic with a viewport overlay of authored and effective anchor pairs.
  - **New approach.** All of that is removed: anchor modes and surface strategies no longer
    exist (part 3), so there is nothing to override. `shortcut_attachment_evaluation` keeps
    only the retained bindings of CH-067 (a confirmed contract: a shortcut-driven transform
    resolves with the bindings from before the edit, without recapture). `ShortcutEdit` keeps
    `shortcut`, `owner` (now always the inferred owner), `targets`, `id` and `bindings`; the
    policy, opening snapshot, owner anchor and capture status went. Without a capture job the
    context is ready at once, so its status checks, the `shortcut_capture` scheduler and the
    resume on load went too. Batching plans over the plain dependency graph.
  - **Removed.** `AttachmentPolicy`, `DescendantOverride`, `Shortcut.policy`,
    `DrivingShortcut.policy`, `OwnerAnchor`; `shortcut.configure`, the `policy` change of
    `driver.configure`, `shortcut.attachment_policy`, the `shortcut` anatomy query;
    `shortcut_capture`, `shortcut_capture_tasks`, `shortcut_policy_inspection`,
    `shortcut_anchor_query`, `native/shortcut_attachments.py`,
    `native/shortcut_attachment_adapter.py`, `native/src/shortcut_attachments.cpp` and its five
    exports; `ShortcutPolicies.qml`, `shortcut_policy_editor.py`, the Attachments topic and
    the anchor overlay (Show effects keeps its direct and downstream colours); the skeleton
    policy migration tools (`skeleton_shortcut_policies`, `repair_skeleton_shortcut_policies`,
    `repair_skeleton_child_anchors`) and the pelvic stage's policy step. A property shortcut's
    editor no longer shows a one-page topic strip.
  - **Preserved.** Saved projects load: a saved `policy` on a shortcut or driver is ignored, and
    a saved edit context keeps its bindings and drops the rest
    (`test_a_saved_policy_and_owner_anchor_load_without_them`). Retained bindings, their
    supersession by direct edits and recapture, update modes, undo and saving are unchanged.
  - **Tests.** Deleted as policy-only: `test_shortcut_backsolve`, `test_shortcut_owner_material`,
    `test_shortcut_explicit_scope`, `test_shortcut_geometry_barriers`,
    `test_skeleton_shortcut_policies`, the policy cases of the attachment edit, copy,
    inspection, editor control and skin sampling tests. `test_shortcut_attachment_edits` became
    the helper module `tests/shortcut_anchors.py`; its anchor measurement is now numpy
    (bound face centre, vertex or origin in the parent's frame) instead of the removed native
    call, and reproduces the old value digit for digit in the baseline failures. The Show
    effects view test now checks that effects write nothing and clear on editor exit.
  - **Evidence.** Full suite: 157 failed, 2838 passed (164 deselected), against 161 and 2851;
    17 fewer tests, the deleted policy cases. New by name: five renames of baseline failures
    (`test_default_shortcut_keeps_binding` x3, `test_multi_owner_driver_keeps_bindings`,
    `test_driver_sampling_matches_explicit_edit`), the rewritten view test (now passing) and
    `test_direct_edit_supersedes_pending_shortcut_retention[property.set]`, the known
    `assembly` fixture flake (Kinetic contact projection did not converge; both of its cases
    fail in earlier HEAD runs and pass 1 in 3 here). Gone besides the deleted tests: the
    driver channel test, the origin relocation flake and a tissue region flake. mypy 472 with
    the same errors; QML check 0 API errors; no new or modified function over 15 lines; ruff
    clean on touched files. Native rebuilt, ctest 5 of 5. Desktop probe (offscreen, a graph bone with a property
    shortcut and a driver, opened through Model controls and the Inspect shortcut button): the
    property shortcut opens straight on its value field with no topic strip; the driver shows
    Value and Formulas; the inspector shows Anatomy, Formulas, Compare and Updates, which still
    fit at 1050 x 680; no QML warnings.

- **Stage D part 3a: SCP surface attachment (2026-12-09).** Part 3 is split: 3a removes SCP
  surface attachment and keeps imported meshes; 3b removes mesh import, the IMPORTED kind and
  the native flow rules (plan, part 3).
  - **Old approach.** A child SCP bound its anchor (face centre, nearest vertex or origin) to
    the nearest point of its parent's surface or to the parent's origin, with face and vertex
    locks, a rotation strategy (stable surface or deformation flow) and a material domain for
    copies and replacements. Its pose read the parent's surface, so surface changes and mesh
    replacements listed it for rebind review, and the skin limb, the inspector and the viewport
    marker read the bound anchor pair.
  - **New approach.** A child follows its parent through a graph joint (stage C) or, without
    one, the parent's origin. `Attachment` keeps `follow_rotation`, the 28-double `binding` and
    `parent_instance`; capture is the native origin capture or the joint record.
    `scp_attachment_adapter` keeps two describers (origin and joint) instead of being deleted,
    since both rows need one. A child SCP is no reconciliation dependent: it never needs a
    rebind. The limb, the inspector's anchor readout and the viewport marker read
    `attachment_ends`: the two joined controls' world origins, or the two origins. A limb's
    automatic radius is the child's largest radial distance in a thin band across the lever at
    its joint control (5 % of its extent); an origin-following child needs an authored radius.
    The attachment command takes only `follow_rotation` and refuses the root.
  - **Removed.** The anchor fields and their validation (`validate_anchor`,
    `validate_attachment`, `refuse_surface_anchor`, `parent_anchor`, `origin_if_empty`),
    `core/attachment_strategy.py`, the native wrapper's surface capture and packed propagation
    (`capture_binding`, `capture_arrays`, `capture_surface`, `capture_options`,
    `anchor_points`, `packed`, `apply_batch`), the surface port of a child's pose, the child-SCP
    reconciliation strategy and `OWNER_BINDING`, SCP surface evidence in assembly repair, the
    copy-time material-domain rebase, the missing-surface issue for SCPs, anchor locks (the
    skeleton replacement's lock finding and checkbox), the anchor-mode capture workload, and in
    the desktop the Anchors page, the Rotation strategy combo, the Pick anchor viewport mode and
    the dependency inspector's anchor rows. Origin to anchor became Origin to joint on the Joint
    page; a child of a group sees why it has no joint. Tools: the ribs surface diagnosis, the
    native surface replay and the shortcut policy layout acceptance (left over from part 4).
  - **Preserved.** Saved projects load until stage E refuses pre-0.5.2 projects: legacy
    attachment keys are dropped, a surface-anchored
    child without a joint loses its binding and recaptures at the origin where it stands, and
    receipts bump the evaluator version, so poses re-evaluate once. Joint bindings, retained
    shortcut bindings (CH-067), mirror-instance parents, follow rotation, recapture and the
    origin move are unchanged. The Blender reference passes for all origin-to-origin cases
    (12 in the parity tool, max error 4e-8).
  - **Fixed on the way.** The dependency cache keyed an SCP by parent, instance and kind but not
    by its joint. The joint's edge to the parent's geometry coincided with the surface edge, so
    nothing showed; with the surface edge gone, a joint captured after import left the cached
    graph without it until an unrelated edit rebuilt it (a skeleton update went stale on any
    edit). The signature now includes whether the SCP has a joint
    (`test_a_captured_joint_reads_its_parents_geometry`, which fails without it).
  - **Tests.** Ported: the frame parity cases now check origin following against its closed
    form on both backends; the Blender cases keep the origin-to-origin rows; graph and mesh
    replacement and the graph editor review use a curve bound to the bone's surface as the
    dependent a reshaping edit breaks; the retained-anchor helper measures the joint's anchor;
    reconciliation, assembly, joint, lifecycle and dependency tests test origin following.
    Deleted as surface-only: the failed face-lock repair, the owner-binding expiry and the
    surface-domain reopen check of mesh replacement.
  - **Evidence.** Full suite (mock skin builder): 152 failed, 2743 passed (164 deselected),
    against 157 and 2838 after part 4. 100 fewer tests: the Blender rows (72 to 4), the
    anchor-mode rows (18 to 2), the frame parity rows (18 to 6), three reconciliation cases,
    the two deleted tests, and one new joint-edge test. Gone:
    five shortcut-retention baseline failures, which now measure the joint's anchor, and two
    intermittent ones. New by name: one,
    `test_readiness_survives_edit_pause_and_evaluation[MANUAL]`, intermittent on both trees
    (4 in 8 here and at HEAD). `test_nested_child_emerges_with_same_guide_topology_and_valid_audits`
    passed in this run but is intermittent on both trees (5 in 12 here, 7 in 12 at HEAD, unloaded):
    its skin rebuild fails with "Kinetic contact projection did not converge" and keeps the old
    stage. mypy 472 with the same errors; QML check 0 API errors; no new or modified function
    over 15 lines; ruff clean on touched files. Parity tool: 12 origin-to-origin Blender cases,
    max error 4e-8. Desktop probe (offscreen, 1440 x 900 and 1050 x 680): a jointed child's
    Joint page shows Parent node, Child node, Reset and Origin to joint; Follow rotation shows
    the check box and Recapture; a child of a group shows why it has no joint; nothing clips
    and there are no QML warnings. Native unchanged: `af_propagate`, `af_propagate_spatial` and
    `af_anchor_points` are bound but unused until 3b removes them.
- **Stage D part 3b: mesh import, the IMPORTED kind and the native flow rules (2026-12-09).**
  - **Old approach.** `import` turned a mesh file into an IMPORTED SCP (with units and up axis)
    or an `.afgraph` file into a graph SCP; the main window asked for units in an options
    dialog. An SCP also stored its source asset as `SCP.asset`. Source replacement took a mesh
    for an imported SCP. The attachment kernel kept HINT (1), FLOW (2) and EDGE_FLOW (4) for
    SCP surface attachment, with a flow triangle (record 6-11) and a hint (12); the mesh
    library kept its packed propagation (`af_propagate`, `af_propagate_spatial`) and anchor
    readout (`af_anchor_points`) from the addon bridge.
  - **New approach.** `import` takes only a graph SCP file and refuses a mesh, naming New SCP
    from mesh (the SCP graph editor, specification_052 Q2 and Q14); the main window's Import
    graph SCP opens a file dialog and imports at once, since the file records its units. Source
    replacement takes only a graph SCP file. `Primitive` accepts only GRAPH, and geometry is read
    from the accepted result (`geometry_asset`). The kernel keeps ORIGIN (0), EDGE (3),
    SMOOTH_EDGE (5) and GRAPH (6), and refuses any other rule number instead of treating it as
    EDGE; `af_capture` lost its flow argument.
  - **Removed.** The IMPORTED kind and `MESH_KINDS`, `SCP.asset`, the import options dialog,
    `importMesh` (now `importGraph`), mesh replacement's units and kind checks, the three
    native rules with `hint`, `chart_tangent` and `tangent`, the three native exports and the
    addon-bridge helpers only they used, the mesh library's flow capture, and the tools that
    built SCPs from arbitrary meshes (`skull_construction_fixture`, `skull_scene_acceptance`,
    `tissue_skull_scene`; the exterior placement check's cavity case).
  - **Preserved.** Reconstruction stages still import meshes (they are references, not SCPs).
    New SCP from mesh is unchanged. Source replacement keeps its review, staleness and undo
    contract with graph files. The `importMesh` keyboard command id stays, since saved shortcut
    preferences name it. Until stage E refuses pre-0.5.2 projects, a saved imported SCP or a
    record with only `asset` is refused with the same message, and `asset` is dropped from
    graph SCP records.
  - **Fixed on the way.**
    - The skeleton update recaptured an unchanged child whose frame was rotated, and raised a
      finding to acknowledge: `property_transforms.equivalent` compared each matrix entry
      within 8 ULP of itself, so the zero rotation terms' 1e-16 roundoff failed. A flat tuple's
      entries now share the roundoff of its largest entry (still no absolute tolerance).
      Cubes had an exact identity rotation, which hid it
      (`test_unchanged_bone_attachment_is_not_recaptured` on the box and capsule assembly).
    - The skeleton update copied the source's `asset` field into the destination SCP.
  - **Tests.** About 45 files ported from cube imports to the graph fixtures: `cube_assembly`
    went (its tests use `assembly`); the source replacement tests use the box file for the same
    topology and the capsule file for a changed one; tests whose subject needs geometry no graph
    builds (an open sheet for minimum thickness, a self-crossing surface for the geometry check)
    swap a graph SCP's accepted asset in (`graph_fixtures.mesh_scp`); hookability and project
    version tests use a grouping SCP where they used an imported one. Deleted as mesh-only: the
    cube's canonical polygon counts and mesh replacement's retained import units. New: a mesh
    file is refused by `import`. The origin move test checks idempotence instead of a zero anchor,
    which only held for the cube's geometry. Examples: every script now imports the box or small
    box graph file.
  - **Evidence.** Native rebuilt: the mesh library (ctest 5/5) and the CPU and CUDA attachment
    libraries. Full suite with the mocked AVBD builder: 155 failed, 2739 passed, against 152 and
    2743 after part 3a. The five failures new by name all report kinetic contact projection not
    converging, the intermittent family recorded since stage 0: the nested-child guide test,
    manual retention, the skeleton update preview and both origin relocation tests (the surface
    one passed 3 of 6 reruns; HEAD cannot load against the new library, which lacks
    `af_anchor_points`). Two such tests that failed after part 3a passed. The 30 other new
    failures of the first run (tests still building IMPORTED primitives or passing
    `SCP(asset=)`, and `Main.qml` still naming the removed dialog) were ported and pass. mypy:
    the same 472 errors. QML check: 0 API errors. Examples: every script runs except painting,
    reconstruction, skin and tissues, which fail the same way at HEAD (their scripts name
    commands removed earlier, such as `skin.collagen.fill`). The tool scripts were ported
    mechanically and linted, not run, apart from `check_addon_parity` (12 origin cases, largest
    error 4e-8); `painting_qualification` now requires `--project`, and it
    was already broken at HEAD for the same reason as the painting example. Offscreen GUI probe:
    the empty project offers Import graph SCP…, the File and outliner menus say Import graph
    SCP, the Source mesh page offers Replace graph SCP source, and no QML warning appeared.
- **Stage D part 5 item 1: AttachedPoint and Place on guide (2026-12-09).**
  - **Old approach.** An `AttachedPoint` captured its position on an SCP surface or a tissue
    (`anchor_capture`), followed it through `PointDependent`, and could be mirrored, rebound
    and used as a tissue goal's target. `construction.point.attach` made one from a Point.
  - **New approach (spec §8, A9).** A Point is free or on a guide layer (`Point.guide`). The
    Point inspector's Place on guide section (`construction.point.guide`) gives a free Point a
    guide landmark at its nearest position on a chosen current layer, in one undo step, and
    the Point then follows that layer. Guide Anchors are unchanged.
  - **Removed.** `AttachedPoint`, `anchor_capture`, `PointDependent`, `point_evaluation.resolve`,
    the attach and rebind commands, the inspector's Anatomical attachment section and mirror
    sharing row, every AttachedPoint branch in evidence, inspection, mirroring, ownership,
    scheduling and the registry. A saved `attached_point` record is refused with a message
    naming Place on guide. Deleted with them: `test_tissue_anchor_material`,
    `test_mirror_relationships` (their subjects no longer exist; guide-layer mirror tests come
    with item 6), the anchor cases of eight other test files, and the tools
    `tissue_anchor_acceptance` and `routed_material_acceptance`. Tests that used an anchor as
    a tissue goal target now use a guided Anchor or a tissue's Final surface.
  - **Fixed on the way.** `tests/routed_surface_scene.py` placed its boxes at ±1.25, inside the
    box graph SCP's actual extent (about ±1.258), which my part 3b port introduced; they are
    at ±2.76 now. The scene builds a static tissue goal instead of an anchor.
  - **Open findings.** The opt-in routed tests (`-m routed`) still fail at tissue creation:
    their tissue scenes have needed an Anchor, guide Fiber or Membrane source since 0.4.7
    (`a7104129`). `test_constraint_target_material_survives_tissue_compaction` now reaches its
    assertion and fails (goals move 0.019 when side a is disabled); at HEAD it failed earlier.
    A topology-change review on two junction fibers fails with a cyclic dependency in the
    follower; the ported test uses one fiber, and the junction case belongs to item 2.
  - **Evidence.** Full suite with mock AVBD: 149 failed, 2724 passed (part 3b: 155 failed,
    2739 passed; the difference is the deleted tests). Three failures are new by name: the
    known intermittent `test_saved_legacy_point_refreshes_rest_once_on_open`, and two
    `test_shortcut_retained_bindings` cases that fail in a different set on every rerun, at HEAD
    as here ("Kinetic contact projection did not converge"). mypy 471 errors, none new (472
    before). No ruff finding is new in the changed files. QML check: no API errors. Offscreen GUI
    probe: the Point inspector shows Place on guide and no Anatomical attachment; clicking it
    puts the Point on the guide, hides the section and offers Create Anchor; no QML warning.
- **Stage D part 5 item 2: AttachedCurve on guide layers (2026-12-09).**
  - **Old approach.** An AttachedCurve bound its points to SCP surfaces or tissues and captured
    a dense support field over them. Automatic supports added every SCP to an SCP-bound curve,
    and "Attach curve…" chose the nearest SCP.
  - **New approach (spec §8, architecture §7, A9).**
    - `SurfaceReference` gains the `GUIDE_LAYER` role, whose target is a layer id.
      `surface_providers` resolves it to the layer's accepted stage mesh in world space.
      `Port(<layer>, "guide_layer")` is an alias that `guide_dependencies` makes read the layer's
      output (and that refuses a reference to a missing layer); job inputs read that output
      directly. A layer has no pose port.
    - The attachable surfaces (`surface_providers.references`, the surface picker) are guide
      layers and tissues; SCP surfaces are refused as binding or support targets
      (`attachment_candidates.require_attachable`). "Attach curve…" binds to the nearest guide
      layer. Supports are the bound surfaces plus overrides; `FiberSupportPolicy.automatic` no
      longer has an effect (it stays readable until format v3) and its checkbox is gone.
    - Each bound point on a layer stores a `GuideLandmark` (`FiberBinding.guide`) built from its
      captured triangle (`guide_bindings`). The support field stays valid through transport,
      which keeps the layer's topology. When a rebuild remeshes the layer, the evaluation that
      notices it moves the bound points to their landmarks' resolved positions, keeping each
      binding's own offset, rebases the last accepted path onto them and recaptures through the
      shared edit recapture, in the same publication.
    - Skin ownership and mirror participation follow the landmarks' contributors. A reflected
      binding keeps its layer. Removing an emptied layer moves its curves to the predecessor.
  - **Rejected.** Landmarks alone, rebuilding every free sample's supports on each guide change:
    the layer's stable topology already keeps the dense field valid. Relocating by nearest
    projection of the last path: it would lose contributor-aware correspondence across a
    remesh, which landmarks already provide for guided points.
  - **Associations.** Workspace focus and the inspection neighbourhood relate a guide-bound
    curve to the bones its landmarks read (`guide_landmarks.bound_anatomy`). Collision checks
    keep testing SCP and tissue surfaces only. A landmark is kept while its capture is
    unchanged, so an edit that keeps an anchor keeps its record. Import Anatomy record
    discovery skips layer ids, which name no document object.
  - **Hang found and fixed.** The first version gave every layer a `guide_layer` alias edge.
    `guiding_surface.prepare_consumers` reads any outside consumer of the guide as a reason to
    request a full guide rebuild, so dragging a bone in a scene with no guided objects queued a
    rebuild whose result is held until the gesture ends, and `session.wait()` during the
    gesture never returned (`test_final_follows_project_gesture_policy[LIVE]`). Aliases now
    exist only for layers a curve or tissue goal references.
  - **Tests.** New `test_guide_bindings` (nearest-layer attach and SCP refusal, relocation
    with the binding offset after a remesh, landmark save and reopen). Shared helpers attach
    to `"root"` where a test named a bone (`graph_fixtures.attach_target`). Removed as moot,
    since they chose between two SCP surfaces: reassignment to a second bone, ANY_PARENT
    candidate scope and its junction sharing, different nearest SCP per endpoint, mixed
    override, manual junction source rebinding, reflected SCP supports
    (`test_fiber_mirror_assignment`), mirrored SCP pin repair and internal supports on a
    second bone. Assigning an SCP surface to a junction follower is now a refusal test.
  - **Evidence.** The affected files: 109 passed. Failures that remain against the item 1
    baseline, each with its owner:
    - Graph replacement and the desktop bone apply review (5) assess a curve bound to the
      bone. No SCP-surface dependent is reviewed until item 4 adds catalogue regions to the
      topology assessment; the tests move to a region there.
    - Import Anatomy from Project (`test_assembly_*`, three `test_authoring_choice_queries`,
      15) and Update Skeleton placements (3) map curve supports between bones; stage E
      rewrites both workflows.
    - `test_shortcut_retained_bindings` and `test_primitive_lifecycle` ("Kinetic contact
      projection did not converge"): intermittent under the mock solver, with five of the same
      cases failing at item 1. Those tests have no curves.
    - mypy: no new errors. Ruff: nothing new. QML check: 0 API errors. Not yet inspected in
      the GUI.
- **Stage D part 5 items 3 to 6: goals, catalogue regions, picker, mirroring (2026-12-10).**
  - **Old approach.** A tissue goal region and a catalogue region could target an SCP surface;
    a goal moved rigidly with that bone. A bone's reshape review listed the AttachedCurves and
    goals bound to its surface.
  - **New approach.**
    - Goals (`tissue_region_capture.goal_reference`) accept a guide layer or a tissue's Base or
      Final surface and refuse an SCP with the shared `require_attachable`. The goal picker is
      the shared `SurfaceSelector`, already narrowed in item 2.
    - A goal on a layer captures against the layer's stage mesh, which transport keeps. When a
      rebuild remeshes it, `tissue_region_goals` recaptures the goal from the tissue's rest
      surface on the new mesh, cached per guide asset, instead of storing per-vertex
      landmarks; the rest surface already follows the guide.
    - Catalogue regions accept `GUIDE_LAYER` (lineage construction `GUIDE_LAYER`). Inspection
      already reports a changed topology as "redefine this region", for both kinds. SCP
      regions also join the graph reshape review (C8) as `REDEFINE` rows. The proposal carries
      the project's regions (`graph_proposals.with_regions`), since regions are project
      metadata and the worker gets owned inputs. Review rows without a document record are
      named and skipped by the staleness baseline.
    - After items 2 and 3 no document record binds an SCP surface, so regions are the only
      surface dependents the reshape review lists, besides cleared joint picks.
    - Mirroring: a reflected curve keeps its guide-layer bindings (`mirror_bindings.kept`).
  - **Rejected.** Per-vertex goal landmarks: as large as the tissue and redundant with its rest
    surface. Storing catalogue regions in the document so the review could read them: it
    would move project metadata into the authored scene for one check.
  - **Tests.** New `test_guide_layer_regions` and `test_guide_layer_mirroring`; a goal test for
    SCP refusal and remesh recapture. Goal tests bind to `"root"`. Removed, since they moved
    goals rigidly with a bone: SCP target motion, structural backing contradiction, historical
    parent pose capture. Graph replacement and the desktop apply review use a catalogue
    region as the dependent; `graph_fixtures.surface_curve` went.
  - **Evidence.** See "Stage E" below; one suite run covers both.
- **Part 6 and stage E: topology lock, project format 16, project workflows (2026-12-10).**
  - **Old approach.** Projects were written as version 14, or 15 when a graph SCP was present,
    and versions 4 to 15 were read. Import Anatomy and Update Skeleton mapped curve supports
    bone to bone and reviewed rebinds per bone surface; hooks were not copied by an import.
    A curve's topology locked while a downstream SCP had children.
  - **New approach.**
    - Version 16 only (`storage.READ_VERSIONS == (16,)`). `require_version`, shared by
      opening and Import Anatomy, refuses an older project naming AnthroForge 0.5.1 as the
      last build that opens it (Q12). The `SurfaceBinding` type and reader went.
    - Imported or updated AttachedCurves keep their guide-layer bindings by layer id; their
      landmarks relocate them when the destination guide mesh differs, so no bone-to-bone
      review is needed. An imported curve's owner bone remains an ordinary external
      reference.
    - Import Anatomy copies the hooks bound to the selection once, with only the selected
      bindings (`assembly_selection.required_hooks`). `hooks.ElementRef` joined the copy
      contracts: its target is mapped, and a CURVE part's point id is remapped with the new
      `member` field mode.
    - The topology lock counts only records bound to a surface built from the curve.
  - **Rejected.** Keeping readers for versions 14 and 15 behind a conversion: Q12 chose a clean
    break with 0.5.1 as the bridge. Copying every bound object of a selected hook: it would
    pull unrelated objects into an import.
  - **Tests.** New `test_assembly_hooks`. Version tests assert the refusal and the one
    version. Removed, since they mapped or reviewed SCP surface supports: two
    `test_assembly_bindings` cases, `test_rebinding_one_support_keeps_other_unresolved_binding`,
    two `test_assembly_mirrors` cases, `test_assembly_support_aliases` and the Update Skeleton
    topology rebind case. The import fixture's external reference is now the curve's owner.
  - **Evidence.** Full suite (mock solver, no AVBD runtime): 152 failed, 2706 passed, no
    hangs. Against the item 1 baseline, 3 fewer failures and these new ones:
    - `test_skeleton_update_placements` placement corrections (2): Update Skeleton now
      transports the guide, and in this two-bone scene guide transport reports "Kinetic
      contact projection did not converge" under the mock solver. Unverified with the CUDA
      runtime.
    - `test_shortcut_retained_bindings` (2) and `test_primitive_lifecycle` (1): the same
      intermittent convergence failures; these tests have no curves or goals.
    - `test_constraint_goal_inspection` moved the layer id as if it were a bone; fixed to move
      the bone, and it passes.
    mypy: no new errors. Ruff on changed files: nothing new. QML check: 0 API errors. Not
    inspected in the GUI yet; stage F covers that.
- **Stage F: qualification on real bones (2026-12-10).**
  - **Acceptance** (`tools/graph_attachment_acceptance.py`, spec §11): the sacrum, L5–L1 and
    the right hip built in the editor and brought in through both entry points, then in the
    running workbench. Gizmo, eyedropper and hook-tool steps call the view-model slots their
    controls call. All nine steps pass:
    1–2. Six children join at the closest control pair; every joint seated (0.0 mm).
    3. A 10 mm gizmo drag of the sacrum control holding L5: every joint seated to 1e-13 mm;
       the lumbar chain turns 18.7° (L1's centroid travels 50 mm), the lever-arm frame at a
       lever of about 30 mm.
    4. The L4 control at the L3 joint scaled ×1.3: L4–L3 centroid spacing 30.7 → 33.1 mm.
    5. An eyedropper pick of an L4 end key for L3, then a Graph-stage threshold change of L4:
       the pick is kept and the joint re-projects seated. (A picked mid handle, `m12-190.0`,
       vanished with the threshold change and fell back with a report, as Q20 specifies; mid
       handle ids depend on branch geometry.)
    6. A Prepare-stage target change of L4: the review lists clearing L3's picked nodes; L4
       and L3 rejoin at the closest nodes and stay seated.
    7. A hook made from the hook tools on every sacrum control, moved 18 mm and turned 10°:
       the sacrum re-skins, L1 turns 9.97°, every joint seated (hook-aware check: evaluation
       places children through the hooked graphs).
    8. The mirrored left hip is drawn as the reflection of the right hip where it stands and
       travels 21 mm with it.
    9. Save and reopen give identical geometry (format 16); the packaged 0.5.1 build refuses
       the project ("Unsupported AnthroForge project format/version.").
    The captures were inspected. Activity's only failed job is the skeletal guide layer build
    (no AVBD runtime in source runs).
  - **Drag speed (§4.2, Q35).** 20 gizmo frames of step 3, with seven bones: the bone and its
    children evaluated in 32 ms median (first, cold frame 105 ms); the workbench refreshed in
    44 ms; rendered in 54–58 ms. Before the change below: 62–68 ms evaluated and refreshed.
  - **Old approach.** `joint_operations.frames` rebuilt each SCP's joint frames on every call:
    19 times per drag frame (evaluation dispatch and the viewport's joint markers), about
    40 ms of the frame.
  - **New approach.** Joint frames are cached per construction and control values in their
    own cache (`joint_operations.FRAMES`, 64 entries) with read-only arrays.
    `graph_joints.joint_frames` computes the lever turn only for long levers instead of
    dividing by zero-length ones and overwriting the result.
  - **Rejected.** Caching joint frames in the shared skin cache: its 32 entries already hold
    about 35 for seven bones, so each frame's new entries evicted bindings and the drag got
    slower (90 ms).
  - **Limits found.**
    - A rigid turn of the whole parent graph loses its roll about each joint lever: the hook's
      10° turn turned the right hip 1.4°. This follows from the recorded choice of the lever's
      minimal rotation over the branch-tangent roll.
    - The workbench refresh adds about 12 ms per drag frame, mostly the skin panel, whose
      refresh key includes the entity index and so rebuilds on every frame.
  - **Automated.** CPU and CUDA joint placement agree (`test_cpu_and_cuda_place_the_child_
    identically`, real attachment library). Full suite (mock solver): 149 failed, 2709
    passed, no hangs; against the stage E run, 5 fewer failures and 2 new ones, both
    `test_shortcut_retained_bindings` cases failing with the intermittent "Kinetic contact
    projection did not converge" (no graph joints in those tests).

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
   confirmed the same day ([architecture_052.md](../architecture_052.md), A1–A12). In
   progress.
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
   - **Next:** stage D part 3 (SCP surface attachment). Stages 0, A, A2, B, B8, C and D
     parts 1–2 are done; see
     "Milestone 3 implementation progress".
6. **Milestone 4, fast guide update:** transport the guide with the graph deformation on the
   58-SCP fixture with the same sternum and humerus edits; compare crossings before correction,
   the size of the correction region and the time against the current path.
   - **Carried into this milestone: joint-frame twist (measured 2026-12-10, not implemented).**
     The 0.5.2 joint frame turns only by the lever's minimal rotation (A10), so roll about the
     lever is lost. In the stage F acceptance a hook turned the pelvis 10° but the right hip only
     1.4°, because the hip's sacrum control sits on a nearly straight branch.
     - **Proposed fix:** keep the lever swing and add a least-squares twist about the deformed
       lever, fitted from every control *off* the control's own first branch: project the
       swung rest offsets and the deformed offsets (both from the lever's far end) onto the plane
       across the lever, and take θ = atan2(Σ (a × b)·u, Σ a·b). A control with no off-branch
       controls (a single-branch graph such as the capsule) keeps today's frame. The twist is
       zero at rest, so undeformed parents place children exactly as in 0.5.2. It changes the
       joint-frame rule of spec Q6 and architecture A10; both must be updated with it.
     - **Evidence** (Python probe on the stage F bones; rigid turns of all parent controls by 10°
       about each axis and 25° about X; one-control 5 mm moves along each axis):

       | Rule | Rigid-turn error at the child joint | Mean / worst joint turn, one-control moves |
       |---|---|---|
       | Lever only (0.5.2) | sacrum 24.8°, L4 8.1°, L5 9.7° | sacrum 0.47° / 19.0°, L4 0.77° / 17.0°, L5 0.46° / 8.0° |
       | **Lever + off-branch twist** | **0.000° on all three** | sacrum 0.66° / 24.9°, L4 1.1° / 17.2°, L5 1.2° / 10.5° |

       Pure translation turns no frame. On the branched fixture, 50 mm mid-handle lifts turn end
       frames at most 1.2° (lever only: 1.15°); the capsule handle-lift test (< 0.5°) is unaffected.
     - **Rejected:** a best-fit rotation of the skinned samples near the control (shape matching
       / ARAP local step, Müller et al. 2005, Sorkine and Alexa 2007): those samples lie along the
       lever, so the twist stays unobservable (hip 1.4°) and a capsule handle lift turned the end
       frame 3.7–4.4°. A two-vector frame from the nearest control on another branch was exact for
       rigid turns but one 5 mm lift near the junction rolled a joint 57°. Gaussian distance
       weights on the twist fit made L5 more sensitive (worst 17°), so the fit is unweighted.
     - **Not fixed by it:** the swing for a joint-control move (18.7° for 10 mm on L5) follows
       from the ~30 mm lever and the branch-edit guarantee; changing it is a separate decision.
   - **Investigation 2026-12-10: guide transport on graph frames (probe only, no app change).**
     - **What fast update is today (0.4.6–0.5.2):** an ordinary edit of an existing SCP must not
       rebuild the skeletal enclosure (the 0.4.5 sternum edit took 165 s, mostly ordered enclosure
       replay). Instead each layer-0 guide vertex keeps one frame on the closest contributing SCP
       surface (triangle, barycentric, source-affine offset). An edit resolves those frames
       through the shared attachment executor, the Kinetic Facade corrects contacts in five swept
       steps, the strict audit checks the endpoint, and the guide publishes or the last accepted
       guide is kept. Tree changes and attachment-domain changes rebuild.
     - **Graph transport tried:** bind each guide vertex to its captured SCP's graph with the same
       native skinning as the SCP surface (`bone_skin.Binding` in the geometry frame, anchor on the
       home branch, Gaussian sample weights), deform by the SCP's hooked control values, add the
       displacement since capture, then apply the instance pose. A second variant blends across
       neighbouring SCPs: every SCP within d_min + 3σ of the vertex contributes its graph
       transport, with normalized weights exp(−(d − d_min)²/σ²) (a partition of unity, unlike the
       0.4.6 multi-frame sums that added displacements and damaged neighbouring regions).
     - **Fixture and metric:** the stage F bones (sacrum, L1–L5, right hip) with a real guide built
       by the AVBD runtime: 2,616 vertices, 11 s. Crossings are bone vertices more than 0.2 mm
       outside the guide plus guide vertices more than 0.2 mm inside a bone (libigl signed
       distance). The correction is the existing Kinetic Facade on each prediction.

       | Edit | Surface frames (0.5.2) | Graph, per SCP | Graph, blend σ = 2 mm |
       |---|---|---|---|
       | Sacrum end control +10 mm | 229 crossings; 549 vertices corrected, max 55 mm | same | **30; 379, max 22 mm** |
       | Sacrum mid handle +5 mm | 100; 125, max 25 mm | same | **0; 90, max 1.4 mm** |
       | Sacrum width ×1.15 | 24; 71, max 2.5 mm | 44; 77, max 2.5 mm | 25; 50, max 1.4 mm |
       | L4 scale ×1.1 | 31; 35, max 3.2 mm | 31; 28, max 3.2 mm | **2; 14, max 1.1 mm** |

       Every variant corrected to zero crossings. σ = 5 and 10 mm blend more vertices (31% and 51%
       against 14%) and are slightly worse than 2 mm. Prediction took 1–2 ms on graph frames against
       13–16 ms through the attachment executor (Python wall time); the correction stays at
       0.3–0.8 s for every variant, so the gain is quality, not speed, on this small guide.
     - **Findings:** per-SCP graph transport matches surface frames (median difference 0, max 6 mm
       on the edited bone): binding to the graph alone changes little. The crossings come from the
       seams between SCPs, where neighbouring guide vertices follow different bones; the end-control
       move swings the lumbar chain and the guide tears at each joint. The normalized cross-SCP
       blend removes most of them and shrinks the correction region. The blend weights here use
       surface distance; the transports use graph skinning.
     - **Proposed design for this milestone:**
       1. **Capture** per guide vertex up to a few (SCP instance, weight) supports from the blend
          rule, and per SCP the guide points in its geometry frame with their graph binding
          (deterministic from the graph and the points, so only points and owners are stored, as
          for the surface).
       2. **Resolve** on control, hook and joint edits by deforming each SCP's bound points with
          its hooked controls, applying pose, geometry offset and reflection, and blending; then the
          unchanged Kinetic Facade and audit. Child poses come from joints, so the twist fix above
          improves guide transport at joints too.
       3. **Lifecycle:** an SCP surface-resolution change no longer invalidates guide bindings (they
          name no triangles); a graph-structure change re-binds the stored capture points (AF-45
          recapture); tree changes still rebuild.
     - **Open before specifying:** the 58-SCP fixture is a pre-0.5.2 project that 0.5.2 refuses.
       The measurement uses duplicated real-bone fixtures instead (implementation item 4 below).
       Also to decide: blend weights by surface
       distance or by graph distance across joints, the support count per vertex, CUDA execution
       of the graph deform, and capture at non-rest controls (the probe transports displacement
       since capture).
     - **Probe:** `build/fast-guide-study/test_guide_graph_probe.py` (and `test_roll_probe.py`
       for the twist), run as pytest with `ANTHROFORGE_AVBD_RUNTIME` set to the AVBD worker
       checkout (`build/application-boundaries`).
   - **Investigation 2026-12-10, part 2: intersection-free update by construction (rejected).**
     The question was whether the guide can stay free of self-intersections and crossings by
     construction, outside the attachment flow, without an optimization solve.
     - **Idea:** fill the space around the bones once, at capture, with tetrahedra (a box minus
       the bone union). Move the bone boundary exactly on each edit, move the interior by a direct
       map, and carry the guide with it. If no tetrahedron inverts, the map is injective (a locally
       injective piecewise-linear map that is bijective on the boundary is globally bijective:
       Lipman 2014, Aigerman and Lipman 2013), so the guide could neither cross a bone nor itself.
     - **Obstacles found on the stage F bones:**
       - The bones overlap one another at joints: hip and sacrum, L5 and L4, L2 and L1. The hole
         must therefore be their union (manifold3d).
       - The accepted guide touches the bones: 99 union vertices lie within 0.01 mm of it. TetGen
         cannot mesh touching surfaces that share no vertices. Shrinking the hole 0.1–1 mm made
         the thin bony features self-intersect, and TetGen still failed. Meshing only the box minus
         the union worked (40,883 tetrahedra in 0.35 s, factorization 0.02 s), with the guide
         carried as barycentric points; 32 contact vertices fell outside every tetrahedron.
       - **Every direct map inverts tetrahedra on ordinary edits**, because the bones close the
         gaps between them:

         | Edit | Harmonic displacement | Graph blend (σ 2 mm) | Blend + harmonic residual |
         |---|---|---|---|
         | Sacrum end control +10 mm | 4,225 inverted; 712 crossings | 884; 30 | 913; 52 |
         | Sacrum end control +20 mm | — | 1,432; 152 | 1,458; 184 |
         | Sacrum width ×1.4 | — | 206; 52 | 269; 10 |
         | L4 scale ×1.3 | — | 142; 11 | 181; 14 |

         The update itself costs 8–11 ms. Harmonic interpolation cannot follow the lumbar chain's
         rotation, and its prediction made the Kinetic Facade fail to converge.
     - **Why rejected:** restoring injectivity after an inversion needs an injective-mapping
       solve (bounded-distortion projection, Aigerman and Lipman 2013; Fang et al. 2021), an
       optimization that is not faster than the current correction. A guarantee also needs positive
       clearance and non-overlapping bones, which the anatomy does not give. Licensing is a further
       cost: TetGen is AGPL, CGAL's 3D constrained triangulation GPL or commercial, the Diazzi et al.
       2023 CDT GPL or LGPL; fTetWild (MPL 2.0) only approximates the input surfaces.
     - **Not tested:** a time-integrated flow of the blended bone velocities with the weights
       re-evaluated at each step (von Funck, Theisel and Seidel 2006 show flows of smooth fields
       cannot self-intersect). Bones would not move exactly along the flow, so the contacts still
       need swept checks, and each step needs re-binding to every nearby graph.
     - **Conclusion:** the guarantee stays where it is: swept vertex–face and edge–edge contacts
       along the motion (the Kinetic Facade) and the strict endpoint audit, publishing only a
       zero-crossing guide. These are certification and contact handling, not an optimization
       solve; their cost grows with the contacts, so the speed lever is the prediction. The blended
       graph transport cut crossings before correction from 229 to 30, 100 to 0 and 31 to 2. It
       runs as a dedicated guide transport (native skinning per SCP, normalized blend) outside
       the attachment executor: 1–2 ms against 13–16 ms, with no solver. The remaining crossings
       come from gaps that close between moving bones (152 for the +20 mm end move), which only
       contact handling can resolve. The correction took 0.3–0.8 s on this 2,616-vertex guide;
       its scaling on a full skeleton is the measurement still needed.
   - **Investigation 2026-12-10, part 3: flow, a fast projection solver and the facade's cost.**
     The audit is now exact: guide self-intersections and guide–bone face crossings from
     `igl.predicates.find_self_intersections` on the guide and bones together, plus guide vertices
     inside a bone (winding number). The accepted guide audits at zero in 54 ms.

     | Edit | Blend prediction | Flow, 16 steps | Blend + projection solver | Blend + Kinetic Facade |
     |---|---|---|---|---|
     | Sacrum end +10 mm | 142 crossings, 156 self | 431, 49 (1.2 s) | 125, 164 (4.1 s) | **0, 0 (0.74 s)** |
     | Sacrum end +20 mm | 817, 360 | 579, 444 | 861, 379 | fails to converge |
     | Sacrum mid +5 mm | 0, 0 | 257, 0 | 14, 0 | **0, 0 (0.40 s)** |
     | Sacrum width ×1.4 | 236, 26 | 224, 0 | 102, 26 | **0, 0 (0.32 s)** |
     | L4 scale ×1.3 | 84, 0 | 109, 0 | 40, 0 | **0, 0 (0.29 s)** |

     - **Flow, rejected:** the guide moved in small steps along the bones' velocities, taken at the
       closest bone point and blended with weights re-evaluated each step. Closest-point velocity
       drops each bone's rotation, so offsets drift into the bones; more steps do not help.
     - **Projection solver, rejected:** each iteration sets targets (guide vertices pushed out of
       bones to 0.3 mm; faces pushed off bone vertices that poke through) and solves
       (LᵀL + wI)x = LᵀL·x_pred + w·targets, with the cotangent Laplacian factored once at capture
       (54 ms). The pushes fight each other and 12 iterations leave crossings; the time is Python
       signed-distance queries, but it fails on correctness, not only speed.
     - **Where the facade's time goes:** 94% is the native swept-contact step (six calls of about
       88 ms on the +10 mm edit). The CPU and CUDA backends take the same time on ordinary edits
       (L4 ×1.1: 97 against 94 ms with one milestone), so the cost is the host broad phase: each
       step rebuilds Boost R-trees over every swept vertex, face and edge box, up to 16 passes.
       CUDA's projection only pays under heavy contact (+10 mm: 0.49 s against 2.2 s on CPU).
     - **Milestones:** one milestone instead of five reached zero crossings on width ×1.4 and L4
       ×1.1 in 144 and 94 ms (against 335 and 292 ms) but failed to converge on the +10 mm swing,
       which needs five. The +20 mm swing fails at 5, 10 and 20 milestones from either prediction;
       the swing probably closes joint gaps the guide runs through, an infeasible target for a
       fixed-topology guide (not verified).
     - **Fastest path found:** the blended graph prediction (1–2 ms), then the Kinetic Facade
       with adaptive milestones (try one; on rejection retry with five), then the exact audit.
       Next to measure natively: a retained bounding-volume hierarchy refitted between passes, or a
       GPU LBVH, in place of the per-pass R-tree rebuild, since the broad phase sets the floor.
   - **Investigation 2026-12-10, part 4: when the Kinetic Facade fails, and why.**
     Blend prediction (σ 2 mm), then the unchanged facade (CUDA, five milestones), then the exact
     audit.
     - **Case matrix (60 edits):** Sacrum, L4, L3, L1 and the right hip, each with
       - scale ×0.8, ×0.9, ×1.1 and ×1.25;
       - a 10 mm shift of all its controls along ±x, ±y and ±z;
       - its end (joint) control moved ±10 mm in z.

       57 pass with exactly zero crossings, self-intersections and buried vertices: shifts in
       121–220 ms, scales in 186–355 ms, joint-control moves in 184–605 ms. **All three failures are a
       joint control moved −10 mm** (Sacrum, L4, L3). Sacrum +20 mm also fails. L1 passes both ways:
       nothing hangs above it.
     - **Rule 1, a joint-driven bone collision (confirmed).** Moving a parent's joint control
       swings the child subtree, and the child drives into a neighbour. In the failures, L3 enters
       L4 by 278 vertices, L2 enters L3 by 199, and L5 enters the hip by 52, against 0 at rest. The
       passing joint moves create at most 39. Guide vertices lying on one bone end up inside the
       other, where the two overlap (11–12 mm deep). The facade cannot move bones, and its
       per-vertex projection pushes those vertices out of one bone into the other, so it never
       converges.
       - **Evidence:** removing the new overlap from the facade's obstacle path makes all three
         converge (L4 −z 0.63 s, L3 −z 0.29 s, Sacrum −z 1.04 s). The removal translates the incoming
         subtree (child and descendants) along the static bones' outward normals; for the sacrum
         the hip is a second group.
       - **What does not work:** pushing one bone alone fails, because it then collides with its
         own children. Pushing the static parent away removed the overlap but did not converge
         (L4).
     - **Rule 2, a wedge.** L5 is pressed between the sacrum and the hip, so no translation clears
       both; 26 vertices of overlap remained, yet the facade converged. A deeper wedge needs a
       rotation or an accepted contact.
     - **Ruled out as causes:**
       - Self-intersections in the prediction (seam folds where neighbours follow different
         bones; 28 at +5 mm, 360 at +20 mm on the sacrum). L4 −z fails with a 20 mm blend that
         has zero, and passes with 110 once the bones are separated.
       - Straight-line milestones against the true kinematic path: replaying through real
         intermediate control values did not rescue any failure.
       - The endpoint target: projecting buried guide vertices onto the bone union before the
         facade changed nothing, because the failure is on the path.
       - Squeezed guide sheets: no guide vertex lies within 3 mm of two bones at rest, and no
         distant guide sheets meet at the end.
     - **Unresolved:** Sacrum +z 20 mm (guide travel up to 250 mm) still fails with the new
       overlap removed. The separated kinematic replay failed at its first milestone, a 2 mm
       move that passes on its own, so that probe is suspect.
     - **Dynamic updates to consider (none implemented):**
       1. **Detect early:** compare bone–bone penetration with its capture-time value (joints touch
          at rest: 9–24 vertices here) and report a joint-driven collision before the guide job,
          naming the bones and the depth, instead of a contact solver error.
       2. **Union obstacle (guide-side, untested):** drop from the facade's contact set the
          obstacle faces that lie inside another bone at both ends of a step. The guide then reacts
          only to the union, which encloses both real bones, so the result can still be audited
          against them. This is the option that keeps the user's skeleton unchanged.
       3. **Contact-aware joints (skeleton-side):** correct the child's joint placement so the
          subtree stays out of its neighbour, as the separation test did (5.6–35 mm here). Pushing
          the static bone is the wrong side in a chain. This changes the bones the user sees, so it
          is a product decision, not a guide fix: the obstacle-only separation tested above is not
          publishable, because the guide must enclose the real bones.
     - **Probe:** `build/fast-guide-study/test_guide_graph_probe.py` (`test_failure_hunt`,
       `test_separate_all`, `test_sacrum_groups`, `test_blend_width_large`); the matrix results
       are in `build/fast-guide-study/failure_hunt.json`.
   - **Investigation 2026-12-10, part 5: the failures from an anatomical point of view.**
     A body never has to repair bones colliding: its structure stops the collision from happening,
     and skin is not glued to any one bone. Each anatomical mechanism maps onto a graph or guide
     change:

     | Anatomy | What it does | Graph or guide counterpart |
     | --- | --- | --- |
     | Disc and facet joints | each vertebra pivots near its disc, so neighbours roll rather than collide | joint pivot taken from the rest contact between the bones, not the control point |
     | Segmental rhythm | bending is a little motion at every level; lumbar levels move about 6–10° in flexion–extension ([in vivo imaging](https://pmc.ncbi.nlm.nih.gov/articles/PMC12077527), [cadaver testing](https://researchdiscovery.drexel.edu/esploro/outputs/journalArticle/Range-of-Motion-of-the-Intact/991021930447304721)) | spread a joint edit across the chain |
     | Ligaments | stop a joint at its range or on contact | joint limits, contact-aware joints |
     | Retinacula cutis and superficial fascia | skin hangs off the deep fascia by flexible bands and slides over it ([review](https://pmc.ncbi.nlm.nih.gov/articles/PMC4815355)) | a guide that keeps its distance to the bones underneath and slides sideways |

     Two of these were probed on the part 4 cases.
     - **Contact pivot (mixed, not adopted alone).** The probe kept the centre of the rest contact
       between parent and child attached to the parent. With the same joint rotation this
       translates the child chain by P(c) − C(c).

       | Edit | Joint turn | New overlap before → after | Facade |
       | --- | --- | --- | --- |
       | L4 joint −10 mm | 37.9° | 278 → 84 | no convergence |
       | L3 joint −10 mm | 26.2° | 199 → 82 | converges, 248 ms |
       | Sacrum joint −10 mm | 18.6° | L5 in hip 52 → 36 | no convergence |
       | Sacrum joint +20 mm | 84.0° | 29 → 273 | no convergence |
       | L4 joint +10 mm (passed) | 20.9° | 0 → 23 | converges, 243 ms |
       | Sacrum joint +10 mm (passed) | 41.6° | 20 → 67 | converges, 440 ms |

       It reduces the overlap in every failure but rescues only L3, and it makes overlap worse on
       the edits that already passed. **The finding is the joint turn:** a 10 mm joint control move
       turns that joint 19–42°, and 20 mm turns it 84°. That is 2–8 times what a real lumbar level
       allows. At those angles no pivot placement avoids collision. The cause is the magnitude a
       single control drives, so shared motion and joint limits are the anatomical fixes, not the
       pivot. Turn alone does not predict failure, though: Sacrum +10 mm (42°) passes and −10 mm
       (19°) fails, because what matters is which way the swing closes onto a neighbour.
     - **Skin sleeve as a predictor (rejected).** Each guide vertex was placed at its rest distance
       from the end-pose bone union (manifold3d), with 0, 3 or 10 rounds of sliding (smooth, then
       restore the distance).
       - **Buried vertices drop:** for example 33 → 2–5 on L4 −10 mm and 124 → 9 on Sacrum +20 mm.
       - **Crossings rise everywhere, even on a rigid sacrum shift:** 0 for the blend against 119
         for the sleeve, and 1,352–1,848 after 10 rounds. Self-intersections stay about the same or
         rise (Sacrum +20 mm: 360 → 2,412–2,808).
       - **Cost:** 180–225 ms before any sliding.
       - **Why:** the guide touches the bones at rest. A per-vertex offset keeps vertices outside,
         but triangle edges then cut across curved bone, and smoothing shrinks the sheet inward.
         Skin works because it is a volume that slides continuously. A vertex projection is not
         that, so the sleeve belongs inside the facade's contact model (tangential slip on
         contact), not in front of it as a predictor.
     - **Where this leaves part 4's options:**
       - Early detection still applies.
       - The union obstacle should be built as sliding contact inside the facade, not as a
         re-projection.
       - The contact-aware joint becomes a product question: should one joint control be allowed
         to turn a level by tens of degrees, or should the edit be shared along the chain and
         limited?
     - **Probe:** `test_contact_pivot` and `test_sleeve` in the same probe file.
   - **Investigation 2026-12-10, part 6: proposed fast update for reasonable edits.**
     Pipeline: blended graph transport (σ 2 mm) as the prediction, then the unchanged Kinetic
     Facade (CUDA, five milestones), then the exact audit.
     - **Broad sweep (36 edits):**
       - The editor's own Rotate gesture at the joint of Sacrum, L4 and L3, about x and y, by
         ±10° and ±20°.
       - 12 random combined edits on all seven bones at once. Each bone gets one shift of up to
         5 mm, a uniform scale of 0.92–1.08, and an extra end-control move of up to 5 mm.

       35 of 36 came back with exactly zero self-intersections, crossings and buried vertices. Time:
       prediction 1–2 ms, facade 110–362 ms, audit 38–44 ms, so at most about 0.45 s end to end.
       The one failure (random edit 7) drives L3 93 vertices into L2 and L5 23 into the sacrum and
       19 into the hip. Results are in `build/fast-guide-study/reasonable_sweep.json`.
     - **Across part 4 and part 6:** 92 of 96 edits pass with zero issues. Every failure, and the
       unresolved Sacrum +20 mm, comes with large new bone–bone collisions. Collisions alone do not
       predict failure, though: passing edits create up to 83 new overlap vertices.
     - **Why the joint failures were misleading:** the Rotate gesture turns the subtree about the
       joint and moves the guide at most 44 mm at 20°, and all of those pass. Translating a joint
       control 10 mm instead levers the joint through 19–42° (part 5) and moves the guide up to
       132 mm. That is an amplified edit, not an ordinary one.
     - **Relation to fast solvers in the literature:** Penetration-free Projective Dynamics on the
       GPU ([Lan et al. 2022](https://www.math.ucla.edu/multiples/publication/lan2022pdipc.pdf))
       combines linear local–global solves with a CCD-based reversion, and guarantees
       intersection-free trajectories only when bodies are apart at rest. The facade has the same
       structure: linear milestones, swept contact checks and projection. So it is already in the
       fast linearized family, not a slow optimizer. Its failures match the precondition it shares
       with that method: two prescribed bones colliding with the guide near them can leave no
       intersection-free path for any solver. A heavier optimizer would not change that.
     - **Remaining risk, guide density.** Midpoint subdivision of the same guide (geometry
       unchanged) on three passing edits:

       | Guide vertices | Facade time |
       | --- | --- |
       | 2,616 | 128–279 ms |
       | 10,458 | 389–964 ms |
       | 41,826 | 1,375–4,672 ms |

       Time grows somewhat faster than the vertex count. A production guide denser than about
       10,000 vertices needs one or both of:
       - **Locality:** replay only the region whose prediction moved, with the rest frozen as a
         static obstacle.
       - **A GPU broad phase**, in place of the per-pass host R-tree rebuild (part 3).

       Which one is needed depends on the production guide size, which this fixture cannot show.
     - **Proposed milestone 4 scope:**
       1. Replace the closest-contributor surface frames in the attachment executor with blended
          graph transport, plus the joint-twist fix.
       2. Keep the facade and the strict audit unchanged as the guarantee.
       3. When the facade fails, name the colliding bone pairs and their depth from bone overlap
          against capture, instead of a contact-solver error.
       4. Measure on a production-size real-bone fixture, then add locality and the GPU broad
          phase only if the 1–1.5 s target is missed.
     - **Probe:** `test_reasonable_sweep` and `test_density` in the same probe file.
   - **Investigation 2026-12-10, part 7: what the app already does (supersedes part 6's scope).**
     - **The blend fits the existing capture format.** Each guide point already stores
       `point_ids`, `targets`, `weights` and `references`. The executor's `PointSum` computes
       baseline + Σ wᵢ·(contributionᵢ − reference), and the metadata already names a
       `capture_policy`. A blended capture is therefore only a different
       `guide_attachment_capture.records` policy: all contributors within d_min + 3σ, with
       normalized Gaussian weights. The executor, facade and audit are untouched.
       - Measured: 369 blended vertices and 3,184 contributions; capture takes 60 ms and leaves
         the rest pose unchanged (0.0 mm). Prediction through the executor takes 10–12 ms either
         way.
       - Through surface frames it differs from the probe's graph-transport blend by up to 9 mm on
         scale and joint edits, and is identical on a rigid shift.
     - **Today's pipeline already passes.** Across the same 97 edits (part 4's 60 plus part 6's 36
       plus Sacrum +20 mm), the current closest-contributor capture with the unchanged facade
       gives 92/97 zero-issue, worst facade 702 ms. The blended capture gives 91/97, worst 499 ms;
       it also fails random edit 11. The failures are the same bone-collision cases in both.
     - **Correction to part 6:** the blend improves the prediction (for example Sacrum joint
       +10 mm: crossings before correction 519 → 142, facade 692 → 500 ms), but it is not what
       makes the update succeed. Releases 0.4.6–0.5.2 already have the working method: capture,
       the attachment executor, the Kinetic Facade and the strict audit.
     - **Revised milestone 4 scope (no new pipeline):**
       1. Keep the capture policy. Revisit the blended policy only if a production-size fixture
          shows the facade time needs the better prediction.
       2. When the facade fails, report the colliding bone pairs and their depth instead of a
          contact-solver error. This belongs in the failure reporting of `guide_attachment_transport.result`.
       3. Measure on a production-size real-bone fixture. If the 1–1.5 s target is missed, add
          locality and a GPU broad phase inside the native kinetic module.
       4. Make the joint-twist fix in the graph joint rule (A10), where joint placement already
          lives.
     - **Probe:** `test_blend_as_capture` and `test_sweep_app_paths` in the same probe file.
   - **Implementation (2026-12-10, in 0.5.2, branch `codex/fast-guide-update`):**
     1. **Joint twist** (`graph_joints.joint_frames`): swing, then the off-branch twist
        (`twisted`, `home_branches`, `twist`), then the authored turn. Spec Q6 and
        architecture §4.2 are updated. The kernel is unchanged; it reads the published frame
        points.
        - Tests: a rigid turn of the branched fixture by 10° about each axis and by 25° turns
          every end frame by exactly that turn (1e-9). Under the old swing-only rule all four
          cases fail.
        - On a single-branch graph the twist returns the swings unchanged, and at rest the
          twist is zero.
     2. **Bone-collision report** (`guide_bone_collisions`, raised from
        `KineticFacade.correct`). It replaces a contact rejection with the bone pairs whose
        shared volume grew since capture, up to three, largest first. Volumes are exact
        manifold3d intersections of the facade's own closed minimum-thickness surfaces.
        - Only pairs with a moved bone and overlapping end bounds are measured.
        - The native volume inspection was rejected for this: it samples at most 512 vertices
          per bone and missed overlaps that an exact signed distance found (for example 0
          against 3.4 mm).
        - On the fixture: L4 joint −10 mm reports "FMA13074 and L4 17.8 cm³; FMA13076 and
          FMA13074 4.9 cm³; FMA13076 and L4 1.4 cm³". Sacrum −10 mm names the right hip
          against the sacrum, L5 and L4. The rejection plus the report takes 0.1–0.5 s.
     3. **Capture policy** unchanged (part 7).
     4. **Production-size real-bone fixtures** (`build/fast-guide-study`, not committed):
        - Built from the 7-bone fixture. The bones are wrapped under one root and the sacrum
          subtree is duplicated on a grid: 3 groups give 21 bones and a 10,642-vertex guide
          (`skeleton21`, close to the 12–13k of the old 58-SCP guide). 8 groups give 56 bones
          and a 37,345-vertex guide (`skeleton56`).
        - Duplicates of real bones replace the export of the 58 surfaces, which needed the
          deleted SCP types.
        - Probe: `test_big_sweep` / `test_mid_sweep`. Each edit goes through the shipped stages
          (capture, predict, facade, audit, publish) with an exact zero-issue audit after each.
     5. **Speed-ups.** The first measurement at 37k vertices missed the target: rest 2.5 s,
        single-bone edits 3.5–5.1 s. Three causes were fixed, each with unchanged output:
        - **Roundoff counted as motion** (`guide_kinetic_facade.unmoved`). Re-evaluating
          untouched bones and frames leaves changes below 1e-12 m on 28k of 37k guide vertices
          and 8k bone vertices. The contact search treated that as motion and replayed the
          whole skeleton. Points within half the existing noise step now return to their
          capture position exactly. Facade time for a single-bone edit fell from 1.6–5.2 s to
          0.26–0.71 s.
        - **Edge deduplication** (`kinetic.unique_edges`). Row-wise `np.unique` took 0.3 s on
          the 37k guide. One int64 code per edge gives the same edges in the same order in a
          few milliseconds.
        - **Publish binding** (native `af_skin_gap.hpp` / `af_skin_bind.hpp`). Each binding pass
          excludes the bones already chosen but still walked all of their faces. BVH nodes now
          record a single owning bone, and subtrees of excluded bones are skipped. The bind
          output is bit-identical on both fixtures. The bind fell from 503 to 260 ms (21 bones)
          and from 1.68 to 0.75 s (56 bones).
     6. **Result** (all audits zero-issue; times include capture, prediction, facade, audit and
        publish):

        | Fixture | Rest | 16 single-bone edits (turn ±20°, scale 0.9/1.1, shift 5 mm) | All bones of a group, random |
        |---|---|---|---|
        | 21 bones, 10.6k vertices | 0.71 s | 0.56–0.87 s | 2.3–2.4 s |
        | 56 bones, 37.3k vertices | 1.85 s | 1.58–2.06 s | 3.4–3.6 s |

        - At production size every single-bone edit meets the 1–1.5 s target. A simultaneous
          random edit of a whole group exceeds it; there the facade itself takes 1.8–2.2 s.
        - Of 6 random multi-bone edits per fixture, 3–4 drive bones into each other. These are
          rejected with the bone report and the accepted guide is retained.
        - The 37k fixture is about three times the production guide size and stays above the
          target.
        - Not done: a GPU broad phase for the facade, the next step if many-bone edits must
          meet the target.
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
