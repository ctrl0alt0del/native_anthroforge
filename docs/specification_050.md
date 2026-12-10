# AnthroForge 0.5.0 — SCP graph editor

**Status: confirmed product requirements for milestone 1, awaiting final review; not
implemented.** Consolidated on 2026-12-07 from the milestone 1 interview (Q1–Q50). Design
evidence, the browser prototype and later milestones are in the
[task record](tasks/graph-driven-scps.md). This document defines behavior. Numerical
defaults that are not stated here come from the prototype and need qualification.
Muscle Paint, previously planned for 0.5.0, is [postponed](specification_muscle_paint.md).

## 1. Outcome and boundaries

Users turn one bone mesh into a **graph SCP**: a standalone file holding the mesh, a skeleton
graph extracted by Mean Curvature Skeletons (MCS), and a surface that the graph deforms. The
editor is an application window, not a standalone tool.

Graph SCPs are the long-term representation of every SCP. Four milestones deliver them:

1. **0.5.0, this document:** the SCP graph editor (mesh in, graph SCP file out).
2. Graph SCPs in the workspace. The attachment framework is unchanged; graph SCPs attach by
   their surface like any other SCP.
3. Graph-to-graph attachment. The graph SCP becomes the only way to create and represent an
   SCP.
4. Fast guide-surface updates through graph attachment.

Out of scope for 0.5.0:
- adding graph SCPs to a project, attachments, mirror instances of graph SCPs
- sexual dimorphism, flat-bone extras (anisotropic section scale beyond §6, medial surfaces)
- new branches or new routing, reconnecting or splitting graph edges
- starting from an empty graph or a template
- dual-quaternion blending, twist, joint gap/angle controls

Follow the [engineering guidelines](engineering_guidelines.md): native numerical work, shared
application operations, functions of at most 15 physical lines.

## 2. Window and file lifecycle

- **Window.** The main menu opens the editor as a non-modal top-level window in the same
  application and QML engine, like the Reconstruction window. One editor window at a time; the
  main window stays usable.
- **No project needed.** The editor works on its own files: **New from mesh**, **Open**,
  **Save**, **Save As**. Closing the window or starting another file with unsaved changes asks
  to save, discard or cancel.
- **Shared operations.** Every editor action is a shared application operation with headless
  access, so scripts and tests use the same rules as the window. QML holds no editing policy.
- **Native computation.** MCS, graph preparation, pruning, skinning and surface reduction run
  in native C++ from the start, off the UI thread. The JS prototype is the numerical reference.

## 3. Stages

Work proceeds through three ordered stages: **Preparation → Graph → Shape**.

- Each stage's result is an input of the next.
- A change in an earlier stage that would invalidate later work first warns the user and names
  what will be reset. On confirmation the later stages are reset to their defaults, not
  transferred. Example: changing the graph after shape edits resets the shape edits.
- The change and its reset are one undo step.
- This stage rule is SCP-wide and will govern graph SCPs in later milestones too.

## 4. Preparation stage

### 4.1 Input mesh

- One file holds one bone. Input uses the native importer (OBJ, STL, PLY, with units and
  Y-up conversion).
- When the file holds several objects, the bone is identified by named objects or groups
  first, and by connected pieces as the fallback. The chosen source identity is recorded (§8).
  - An OBJ's `o` names are used when any face has one, otherwise its `g` names. Faces before
    the first name form the source with the empty name. STL and PLY have no names.
  - The identity is the kind (object, group or whole file), the name, and the connected piece
    after repair, counted largest area first. The default is the first name and the largest
    piece.
  - A bone that still fails the check after repair is not reduced.
- The source mesh is embedded in the graph SCP file and never modified.
- MCS needs a **closed manifold** mesh. Preparation offers assisted repair and reports what it
  changed or could not fix. A mesh that still fails stays in Preparation with the report.
  - **Closed manifold** means one piece, no boundary or non-manifold edges, no non-manifold
    vertices, consistent orientation, no degenerate triangles, and a positive (outward)
    volume.
  - **Repair, in order:**
    1. Weld vertices sharing a grid cell of 1e-6 × the diagonal.
    2. Drop degenerate triangles and duplicate triangles; two opposite copies cancel.
    3. Drop unreferenced vertices.
    4. Orient each piece consistently and outward.
    5. Fill holes up to a perimeter of 0.25 × the diagonal with a centroid fan.
    6. Orient again.
  - The report counts each change, and the holes, non-manifold elements and zero-area
    triangles left unfixed. The two numbers are defaults that still need qualification.
  - Connected pieces are found after welding and ordered largest area first.
- The working mesh is reduced to a user-adjustable percentage of the repaired selected piece (15% by default, retaining at least 300 vertices when available) with a
  volume-preserving quadric reduction that keeps it closed and manifold.
  - It uses quadric edge collapse (the Blender decimator already in the native library), and
    the result is checked again.
  - On the seven reference bones the volume changes by 0 to −0.08%, and every result stays
    closed and manifold.

### 4.2 Mirror plane

Each bone has at most one mirror plane. Mirror half (§4.3) and graph mirroring (§5.3) share it.

- **Free plane.** Start from an automatic fit (reflection plus rigid alignment). The user moves
  and tilts it with a gizmo. Show the mirror residual live and an overlay of the reflected mesh.
  - **Fit** (after Combès et al., CVPR 2008), on the working mesh:
    1. Start from the three principal planes through the area centroid.
    2. Reflect the vertices, match each to the nearest surface point, and improve the plane by
       a Gauss-Newton step on point-to-plane distances, ignoring the worst 10% of matches.
    3. Stop when the residual has not improved for three steps.
    4. Keep the plane with the lowest residual.
  - **Residual:** the area-weighted RMS distance from the reflected vertices to the surface,
    overall and for each side of the plane.
  - The stored normal has its largest component positive, and the stored point is the
    projection of the area centroid.
- **Stored explicitly** in bone-local coordinates (point and normal), never re-fitted on open.
- **Source side.** The user chooses which side is authoritative. The default is the side with
  the lower residual.

The free plane is a property of the graph SCP. How it relates to the document mirror contract
(`SymmetricHalf`, axis plus shift) is decided in milestone 2.

### 4.3 Mirror half

An optional, non-destructive construction on the working mesh: cut at the plane, keep the
source side, reflect it with flipped winding, weld the seam onto the plane, and validate that
the result is closed and manifold. The source mesh is unchanged. Turning mirror half on or off,
or changing the plane or side, is a Preparation change (§3).

- The cut is the Blender bisect already in the native library. Cut-rim vertices within 1e-6 ×
  the diagonal of the plane are snapped exactly onto it, so the rim meets its reflection. The
  two halves are welded at 1e-9 × the diagonal, and faces left degenerate or duplicated on the
  plane are dropped.
- The report counts the welded seam vertices and checks the result. A bone whose source side is
  not closed by its reflection, such as a bone the plane cuts into separate pieces, fails the
  check and stays in Preparation.

## 5. Graph stage

### 5.1 Extraction

- MCS runs on the prepared mesh and produces the raw graph, with each node's correspondence
  (the working-mesh vertices it absorbed) and the MCS implementation version.
- The raw graph is authored data once accepted. It is stored, and opening a file never re-runs
  MCS (§8). Re-running extraction is an explicit Preparation-stage action.

### 5.2 Refinement (designer)

The designer refines the MCS graph; it never invents structure.

- **Detail level:** importance-ranked pruning of end branches (default score: branch length
  divided by base thickness; default threshold 3).
- **Restore:** bring back a branch that MCS found and pruning removed (pin it).
- **Delete:** remove a branch.
- **Merge:** merge junctions.
- **Slide handles** (confirmed 2026-12-08, replacing 0.5.0's free rest moves): a mid-branch
  handle moves only along its existing branch, to the branch point nearest the drag, and stops a
  quarter of a sample step short of its neighbouring controls. The branch keeps its shape, and
  junctions and graph ends do not move in this stage. The surface stays where it is and is
  re-bound to the graph. Shape-stage control edits (§6.1) still apply to every node, junctions
  and ends included.
  - A slide is stored on raw graph edges, so it survives other detail levels: the edge point the
    handle sits on and the edge point of the even position it left. At each build the slide
    pins the handle whose even position is nearest its home; other handles keep their even
    spacing.
  - Sliding a handle again replaces its slide and keeps its home. A slide whose edges are not on
    one branch at a detail level has no effect there.

Reconnecting, splitting and adding new branches are out of scope (§1). Loops are never pruned.

### 5.3 Graph mirroring

A separate control makes the graph exactly mirror-symmetric about the bone's plane. It works
with or without mirror half.

- The symmetric graph is built in mirror pairs from the source side plus the midline, and pairs
  are kept through every later step: pair-aware pruning, restore, delete and merge apply to both
  twins, and merged midline junctions lie on the plane.
- **Mirrored editing** applies in both Graph and Shape modes: an edit to one control writes its
  twin with the reflected value; midline controls lose the component normal to the plane.
- Acceptance: topology and positions are exactly symmetric (to floating-point tolerance) at
  every detail level and after every mirrored edit.
- **Construction** (2026-12-08), on the prepared raw graph:
  - A node within half its thickness of the plane is on the midline and is snapped onto it.
  - Source-side and midline nodes keep their raw ids, so rules on them stay valid. Each source
    node gets a reflected twin with a new id. An edge from a source node to the far side gets a
    midline node where it crosses the plane.
  - Where the source side reached the rest of the graph only through a far-side region, the
    plane points that region touched are linked on the plane by the shortest edges joining parts
    not already connected. The graph stays connected, and existing loops are not doubled.
  - Mesh vertices owned by far-side nodes go to the nearest remaining node.
- **Pairs through every step:**
  - Pruning removes an end branch together with its twin.
  - Tidy and marked merges merge a chain together with its twin chain. A chain that shares nodes
    with its twin merges with it into one junction on the plane.
  - A pure cycle starts at a midline node, so its key is its own twin.
  - After a build, each control's twin is the control at its reflection.
- **Mirrored values:**
  - A twin's shape value has the reflected displacement and the reflected, negated rotation
    vector, because a rotation vector is axial; scales are shared.
  - A midline control keeps its in-plane displacement and only its rotation about the plane
    normal.
  - Restore, delete and merge rules hold both twins. A mirrored slide slides the twin towards
    the reflected target; a midline handle slides towards the target's projection onto the
    plane.

## 6. Shape stage

The graph is the bone's editing handle. Shape edits deform the rest graph's controls; the
surface follows.

### 6.1 Control edits

- **Move, rotate and scale** a node with one gizmo.
- **Scale** in the gizmo is uniform, plus **width** and **thickness** in the node frame. There
  is no scale along the branch.
- **Node frame** (confirmed 2026-12-07): the rest tangent at the control, and in the plane normal
  to it the principal axes of the control's own surface points. Width is the major axis and
  thickness the minor one, so on a flat part such as the iliac wing width lies in the blade.
  A control's own points are those its value moves: each bound point is shared by the two
  controls around its anchor with the skinning smoothstep weights. Round sections take the axis
  of the nearest control on the same branch. Between controls the axes blend with the same
  smoothstep.
- **Rotation mode** is the user's choice per bone: **local** (the node rotates alone) or
  **FK** (rotation carries the downstream part of the graph). FK uses one root per bone, chosen
  automatically and changeable by the user, and is unavailable on parts of the graph inside a
  loop.
- **FK rules** (root rule confirmed 2026-12-07):
  - Controls form a graph through the branch segments between consecutive controls.
  - **Default root:** the control at the graph centre, whose farthest control along the graph is
    nearest. Ties go to the control carrying more surface, then to the lower id.
  - **Downstream part** of a control: the controls the root cannot reach without passing it.
  - **Inside a loop:** a control on a segment that lies on a cycle. FK is refused there.
  - **An FK edit** turns the control as local rotation does and carries its downstream part
    rigidly about the deformed control. Each carried control's stored rotation absorbs the
    change of its bend, so its frame turns by exactly the edit's rotation.
- Results are stored as plain per-control values (displacement, rotation, scales), whatever
  mode produced them. Rotation is a world-space rotation vector about the deformed control;
  between controls rotations blend by spherical interpolation with the skinning smoothstep.
- Control semantics are SCP-wide. Their presentation is designed with the UI documents (§9).

### 6.2 Deformed surface

- The surface is the working mesh deformed by graph skinning, then reduced to a user-set face
  count with optional smoothing.
- **Rest surface** (as the prototype does): the working mesh gets the smoothing passes (Taubin,
  λ 0.5, μ −0.53) and the quadric reduction once, at rest. Each rest-surface vertex is skinned
  through the corner nearest it of the nearest working-mesh triangle, so a shape update deforms
  only the reduced surface. The default is 12 passes and 15% of the prepared working mesh’s faces, retaining at least 300 vertices when available. Both stage sliders show the percentage and the vertex target for the selected mesh as the handle moves. Releasing the slider commits one edit. Smaller inputs keep their vertex count. Older saved absolute targets remain effective until the author chooses a percentage.
- Skinning binds each vertex through its MCS correspondence and blends samples with Gaussian
  weights of graph-geodesic distance (prototype defaults: σ = 0.035 × diagonal, cut-off 3σ),
  with minimal-rotation frames (no twist).
- **Displacement interpolation** (confirmed 2026-12-07): control displacements are interpolated along a branch by cubic Hermite with the smoothstep
  blend of the prototype plus slopes at the controls: the weighted harmonic mean of the two
  adjacent secants, and the single secant at a branch end. The prototype's zero slopes left the
  deformed centreline parallel to its rest direction at every control. Linear motion stays
  linear, and moving a lone control gives the prototype's result exactly.
- **Each point follows its own anchor** (2026-12-08): a bound point's anchor is the branch point
  at its anchor arc. The point keeps its offset from the anchor, turned and scaled by the blended
  sample frames, and moves exactly with the anchor's interpolated displacement:
  x′ = a′ + Σ wₖ · carryₖ(x − a). The prototype blended the samples' shifts with the Gaussian
  weights, so a control moved far from its rest place left the surface behind and could end up
  outside it (task doc, item 18).
- Changing the surface face count or smoothing keeps shape edits.

## 7. Undo

The editor has its own history, separate from any project. Each user gesture is one undo
step. Undo restores cached results instead of recomputing them. Stage resets (§3) are undoable.

## 8. Graph SCP file

One standalone, versioned file per bone: a zip container of JSON plus binary arrays. Readers
reject unknown future major versions.

Contents:
- **Inputs:** the embedded source mesh, its content hash and source identity (§4.1), import
  settings.
- **Preparation:** repair report, working-resolution settings, mirror plane, source side,
  mirror-half flag.
- **Graph:** raw graph with correspondence and MCS version, detail level, restore/delete/merge
  rules, slid handles, graph-mirroring flag, FK root.
- **Shape:** per-control edits, rotation mode, surface settings and the rest surface.
- **Built results:** the built graph and controls, so opening never rebuilds structure. Only
  the skinning weights are recomputed on open.
- **Identity:**
  - a permanent UUID
  - a parent id, empty in 0.5.0
  - a position in an established space: coordinates in metres plus a space identity (the input
    content hash and an optional name). A recommendation for later placement, not a
    constraint.
- **Reserved, written empty in 0.5.0:** `joint` (joint point and optional lock) and
  `mirror_of` (UUID and plane).

Format details (2026-12-08):
- Extension `.afgraph`. Members: `graph_scp.json` (format `anthroforge-graph-scp`, version
  `[major, minor]`, one section per part above), `source/<file name>`, and one NumPy `.npy`
  array per member under `arrays/` (working mesh, raw graph, built graph, control twins,
  control values, rest surface).
- The working mesh stored is the one MCS ran on, after mirror half when applied; the raw graph
  and the built graph index it. Re-entering Preparation re-imports the embedded source.
- **Deterministic bytes:** fixed member order, dates and attributes, sorted JSON keys and
  shortest exact floats, so save, open and save again gives an identical file.
- Saving writes a temporary file beside the target and replaces it only once complete. Opening
  refuses a later major version, a source that does not match its hash, and missing members.
- The position defaults to the bounding-box centre of the bone as first prepared.
- Version `[2, 0]` (0.5.0 update of 2026-12-08, main `050d046f`) stores `slides` in place of
  version 1's free rest `moves`. A version 1 file with rest moves is refused with a message
  naming the first 0.5.0 build; one without any opens.

Later milestones, not 0.5.0:
- milestone 2 is specified in [specification_051.md](specification_051.md). It dropped the
  queue for files whose parent id is unmatched: the document decides the parent.
- milestone 3: resuming work across bones by input content hash, the output location, editing
  the hierarchy and attachment positions from the editor

## 9. User interface

Separate **Graph** and **Shape** modes in one viewport, following the stages (§3). Before UI
work, `PRODUCT.md` and `DESIGN.md` are written from the [UI philosophy](ui_philosophy.md),
[workbench](ui_workbench.md), [interaction](workbench_interaction.md) and
[overhaul design](ui_overhaul_design.md) documents and reviewed by the user. Layout and visual
details then follow those documents with the impeccable and better-* skills.
- **Implemented (2026-12-08).** `PRODUCT.md` and `DESIGN.md` were approved as written.
  - The window is a top-level `ApplicationWindow` with no transient parent, so the main window's
    shortcuts never take the editor's keys.
  - The editor window exists only while it is open. Closing it, after the unsaved-work prompt,
    is a real close, so the application quits once its last window closes, in either order.
  - A stage selector and undo and redo buttons sit in the header. The stage pane is on the left
    and the viewport with its toolbar on the right; status and busy state are in the footer.
  - Graph mode shows the graph over an optional x-ray surface. You pick branches, pruned
    branches and controls, and drag a handle to slide it along its branch (junctions and ends
    stay).
  - Shape mode shows the solid deformed surface. The workbench transform gizmo edits the
    selected control: W, E and R switch move, rotate and scale, F frames the view, and Delete
    deletes the selected branch.
  - `tools/graph_editor_acceptance.py` drives the whole workflow in the real window (task doc,
    item 17).

## 10. Acceptance

**Inventory.** Non-trivial bones chosen to expose edge cases: femur, humerus, rib, clavicle,
scapula, sternum, hip, sacrum, C1, C2, a thoracic vertebra, mandible, patella, a carpal, talus
or calcaneus, a phalanx, coccyx, sphenoid or hyoid, and L1–L5. A script fetches them with
checksums into a location outside the repository; the meshes are never committed.
- `tools/fetch_graph_inventory.py` with `tools/graph_inventory.json` (2026-12-08): 22
  BodyParts3D meshes pinned to one commit of the GitHub mirror. Each file is checked against its
  size, its git blob SHA-1 from the mirror's tree and, once pinned, its SHA-256 before it is
  kept. `--seed` uses matching local copies first, `--check` only verifies, `--pin` records
  SHA-256 values, and `CREDIT.txt` carries the licence credit.
- BodyParts3D has no separate coccyx (the sacrum mesh includes it) and no whole sternum (the
  body of the sternum stands for it). Right-side bones are used, with the talus and the sphenoid
  for the two alternatives.

**Correctness.**
- Graphs match the prototype where the prototype ran, and reviewed references elsewhere.
- Native skinning matches the JS reference within 1e-6 for anchors and the rest surface. Edited
  shapes differ by design: the Hermite slopes (§6.2) and each point following its own anchor.
- Graph mirroring is exactly symmetric (§5.3).
- Save, open and save again gives an identical file.

**Performance** (on the development machine, Release build):
- MCS ≤ 2 s on 9,000 faces
- detail change ≤ 50 ms
- shape update ≤ 16 ms on a 3,000-face surface

**Use.** The whole workflow (New from mesh, repair, plane, mirror half, graph refinement,
graph mirroring, shape edits, save, reopen) is exercised in the real GUI, not only through
automated tests.

**Delivery.** Milestone 1 merges to `main` as 0.5.0 with a portable build in `dist/0.5.0`.
