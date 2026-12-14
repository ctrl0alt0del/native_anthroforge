# 0.5.2 architecture: graph SCPs, joints and standalone hooks

**Status: confirmed design, 2026-12-08 (architecture interview). Not implemented.** This
document describes how the [0.5.2 specification](specification_052.md) fits the existing boundaries in
[architecture.md](architecture.md). The work order and the removal inventory are in the
[milestone 3 plan](tasks/graph-scps-milestone-3-plan.md). Decisions marked **A1–A12** in §10
were confirmed in the architecture interview on 2026-12-08.

## 1. Principles carried over

- **Layers stay as they are.** `core` holds immutable records and policies. `application`
  holds operations, evaluation, scheduling and persistence. `native` holds every numerical
  loop. `desktop` holds presentation only. The graph editor stays an application session of
  its own.
- **Four kinds of state stay distinct:**

  | Kind | Examples |
  |---|---|
  | Authored | document records, embedded assets |
  | Accepted | published results with revision provenance |
  | Provisional | drag previews, editor states, candidate documents |
  | Presentation | graph overlay toggles, picker mode |

- **Work runs in the existing coordinator,** not in new workers or timers:
  - Jobs capture immutable inputs at dispatch.
  - Ports declare ordering, and complete read sets are validated before publication.
  - Small Live updates may run inline under the existing budget.
- **Native boundary rule:** Python never loops over vertices, samples or controls. Batches
  cross the C ABI.

## 2. Domain model (core)

Most of the current construction model collapses into the records below.

```text
SCP
├── construction: GraphConstruction | None      # None: grouping SCP (hierarchy only)
├── joint: Joint | None                         # None: root, or parent is a group
├── matrix, geometry_offset, update_mode, ...   # unchanged
└── result, revisions, pose_receipt             # unchanged

GraphConstruction                               # replaces Primitive, Deformer stack, Thickness
├── asset: str                # immutable bone asset: prepared mesh, raw graph, Prepare settings
├── threshold: float          # detail level
├── rules: GraphRules         # protect / suppress / collapse on raw node ids, slides
├── surface: SurfaceSettings  # faces, smooth
└── controls: tuple[(ControlKey, ControlValue), ...]   # authored edits, sparse

ControlKey                    # persistent, derived from the immutable raw graph (A2)
├── KeyControl(node)                      # end or junction: its raw key node
└── MidControl(node_a, node_z, ordinal)   # mid handle: its branch's key nodes and order

ControlValue                  # bone_skin.CONTROL_FIELDS
└── dx dy dz rx ry rz scale width thickness

Joint                         # replaces Attachment for SCPs
├── parent: ControlKey
├── child: ControlKey
├── relative: (quaternion, translation)   # child control frame in parent control frame, at rest
├── manual: bool                          # picked by eyedropper
├── follow_rotation: bool
└── parent_instance: str                  # mirror-instance parent

Hook                          # replaces Control (A1); bindings move from targets into the hook
├── matrix, follow: ElementRef | None     # world, or one graph control
├── strength, enabled
└── bindings: tuple[HookBinding, ...]

HookBinding
├── element: ElementRef
├── weight: float
└── bind: tuple[float, ...]               # 4×4 captured at link time

ElementRef                    # a hookable element (A7)
├── GraphControlRef(scp, ControlKey)
├── CurveElementRef(curve, point, part)   # part: point | left | right
└── PointRef(point)

SurfaceReference.role         # gains GUIDE_LAYER (target = layer id); SCP_GEOMETRY stays for
                              # guides, catalogue regions and read-only uses
```

**Key points:**
- **Control identity is derived, not stored (A2).** The raw graph never changes after Prepare,
  and rules already address raw node ids, as do slides through raw edges.
  - A key control is named by its raw key node.
  - A mid handle is named by its branch's two key nodes and its order along the branch.
  - Detail, pin, remove and merge edits keep these keys whenever the element survives. A
    vanished key is the "picked node disappeared" case.
  - A Prepare-stage change makes a new raw graph and a new asset, so every key is new by
    design: the rebuild case.
- **Authored control values are sparse and keyed by `ControlKey`,** so they survive structure
  edits. The editor's positional control array becomes a view built from them.
- **The asset is immutable per Prepare result.** The built graph, rest surface, binding and
  baked mesh are all derived from the asset plus `GraphConstruction` (§4).
- **Validation (core):**
  - every `ControlKey` named by a joint, hook or value must exist in the built graph
  - hook elements must be hookable (no guided Point, Anchor, guide Fiber or tissue)
  - a joint needs graph constructions on both sides
  - `SCP_GEOMETRY` references are refused for attachment purposes, except guides and
    catalogue regions

## 3. Dependency graph and ports

One new port, `graph`, separates control frames from geometry. Children and hooks can then
move before any mesh is rebuilt.

```mermaid
flowchart LR
  subgraph Parent SCP P
    Pa[authored construction + driver values] --> Pg[P.graph<br/>deformed control frames]
    Hk[hook.control frame] -->|bound P controls| Pg
    Pg --> Pgeo[P.geometry<br/>skinned mesh]
    Ppose[P.pose] --> Pworld[world frames]
  end
  subgraph Child SCP C
    Cg[C.graph] --> Cpose
    Pg -->|joint parent control| Cpose[C.pose]
    Ppose --> Cpose
    Cg --> Cgeo[C.geometry]
  end
  Pg -->|followed control| Hk
  Ppose --> Hk
  Pgeo --> Guides[guides, catalogue regions<br/>surface dependents]
```

| Port | Inputs | Output |
|---|---|---|
| `X.graph` | X's construction (drivers write its control channels), `hook.control` of hooks bound to X's controls | Deformed control frames in X-local space |
| `X.pose` | `parent.pose`, `parent.graph`, `X.graph` (child control frame), mirror plane for an instance parent | World matrix |
| `X.geometry` | `X.graph` (skinning) | Accepted mesh |
| `hook.control` | followed `S.graph` + `S.pose`, or nothing | Hook world frame |
| curve/point outputs | as today, plus `hook.control` of hooks bound to their elements | |

- **Cycles stay real errors,** reported by the existing bounded failure. Example: a hook that
  follows a control of X and binds X's controls.
- **A child's pose no longer reads `parent.geometry`.** The capture-only surface read
  disappears for SCPs. Guides keep reading `geometry`.
- **Grouping SCPs** have only `pose`. A child of a group gets `pose` from the group's
  transform alone.

## 4. Evaluation

### 4.1 Graph construction evaluation

```text
asset + GraphConstruction ──► GraphSkinCache (engine-owned, leased, bounded)
                               ├── prepared graph   (bone_graph.prepare: raw + working mesh)
                               ├── built graph      (build: threshold + rules)
                               ├── rest surface     (bone_mesh.surface: working + faces/smooth)
                               └── binding          (bone_skin.bind: built + rest surface)
control values = authored ⊕ Σ hook offsets               (per ControlKey → positional rows)
built + binding + values ──► af_bone_skin_frames ──► graph port (control frames)
                         └─► af_bone_skin_deform ──► geometry port (mesh, finalized)
```

- **The `GraphSkinCache`** follows the existing Body base cache pattern: a locked LRU owned by
  the `GeometryEngine`, bounded by entries and native bytes. Each layer is keyed by exactly
  its inputs:
  - prepared graph by `asset`
  - built graph by `+threshold, rules`
  - rest surface by `asset, faces, smooth`
  - binding by both
- Eviction releases only the cache's ownership; workers keep their leases. A drag that changes
  only control values reuses every layer and pays for `deform` alone.
- The runtime LRU locks lookup and publication. Misses compute outside the lock
  and concurrent misses reuse the first published value. The archive reader
  retains one verified compressed source and its decoded bytes across graph assets.
  Each bone still decodes its own manifest and arrays.
- **A new native call, `af_bone_skin_frames`,** returns each control's deformed frame:
  position, and rotation from the skinning (tangent minimal rotation, no twist). The joint
  frame uses the lever arm (spec §5): the direction from the control to the joint point is
  the primary axis and the tangent the secondary. It is computed in C++ with the rest of the
  frame.
- **Persisted results.** The accepted mesh stays a persisted resource, as today. The cache
  layers are runtime data, rebuilt on open (A3).

### 4.2 Joint placement

- **The native attachment kernel gets a graph frame rule (A10).** Each parent publishes its
  control frames into a frame buffer, beside the existing pose slots. Placement is
  `parent × Fp × relative × Fc⁻¹`, in CPU and CUDA paths with parity tests.
- **The published control frame carries the twist (Q6).** `graph_joints.joint_frames` turns
  each frame by the lever's minimal rotation, then by the least-squares twist about the
  deformed lever fitted from the controls off the control's home branch, then by the authored
  turn. The kernel is unchanged: it reads the frame points the parent publishes.
- **The record fits the existing 28 doubles.** It holds the two control indices, resolved from
  `ControlKey` in Python at dispatch, so the kernel never sees identities. It also holds the
  16-double relative transform. The indices are stored as integral doubles, as the kernel
  already stores triangle addresses, so the pair row keeps its five ints.
- **The surface frame rules that only SCP surface attachment used are deleted:**
  - `HINT` (1) and `FLOW` (2), produced only by `scp_attachment_adapter`
  - `EDGE_FLOW` (4), the chart-tangent path, which `material_frame_adapter` produces only
    from a `FLOW` consumer

  `ORIGIN`, `EDGE` (material frames of Points), `SMOOTH_EDGE` (harmonic guides), pins, point
  contributions and the kinetic guide path stay.
- **Capture runs in the worker** at rest:
  - closest control pair (world positions of both built graphs)
  - the relative transform
  - the pose receipt
- **Re-projection** after a structure edit re-resolves the same keys. If a key vanished, the
  joint falls back to capture with the automatic rule.

**Implemented in stage C (2026-12-09).**
- **The frame buffer is the source's vertex block:** four points per control (origin and three
  scaled axis tips) in the parent's geometry frame, so the existing pose, reflection and
  geometry-offset transforms place it. There is no separate buffer or ABI table.
- **The relative transform is stored as two rotation rows** (doubles 21–26) plus the joint point
  in both control frames (15–17 parent, 18–20 child), the layout `place()` already reads. The
  stored child part is turned into the child's current anchor and turn at dispatch, which gives
  `parent × Fp × relative × Fc⁻¹`.
- **The joint frame is built in Python per SCP from the native sample frames,** batched over
  controls (`graph_joints.joint_frames`), rather than in `af_bone_skin_frames`: the lever needs
  the branch's far end and the control's authored turn, which the per-sample export already
  provides. The frames are cached per construction and control values
  (`joint_operations.FRAMES`), apart from the skin cache, so a drag's new values do not evict
  the bindings of the bones it carries.
- **Re-projection** happens in `graph_operations.install`: surviving keys stay, and a joint
  whose key vanished, or every joint after a Prepare rebuild, is marked for an automatic
  recapture where it stands, with a report line.
- **Until B8,** a graph child's pose reads both graphs from the snapshot's constructions and is
  re-requested after either construction publishes, in place of the `graph` port. A pose ← own
  geometry edge was rejected: deformers already make geometry read the pose, so a hooked child
  formed a cycle.

### 4.3 Hooks

- **The hook frame (`hook.control`)** comes from `control_frames`, extended to follow a graph
  control (S.pose × S.graph frame).
- **Hook offsets are computed by one shared native batch,** reusing `af_hook`: each element's
  rest-plus-authored position goes through `strength × weight × (H·B⁻¹·p − p)`. On graph
  controls, the hook's scale multiplies `scale`.
- **Each hookable type supplies a `Hookable` provider (A7):**
  - which elements it has
  - their current positions in hook-binding space
  - where offsets enter its own evaluation:
    - graph controls: before `af_bone_skin_frames`
    - curve records: before native sampling
    - points: after their evaluated position
- Offsets never write authored data (spec §6).

### 4.4 Scheduling and interactivity

- **One construction policy remains:** the graph SCP. Its estimate is cache-aware: a hit costs
  `deform` plus `frames`, a miss adds build, surface and bind. Hook, Lattice, Thickness and
  the old primitive estimates are deleted.
- **A viewport drag** uses the existing transaction: repeated updates collapse into one undo
  step, and cancellation restores. The edited SCP's `graph` and `geometry` and its
  graph-attached children's `pose`, and the hooks that follow it, qualify for the existing inline
  Live path (64 entities, 2 ms) when they fit its budget. Otherwise they coalesce in workers.
  There is no new scheduling mechanism (A12).
- **Measured demotion.** The 50 ms target (spec §4.2) is measured on the fixture. If deform
  misses the budget on a real bone, `geometry` alone moves to the worker. `graph`, child
  `pose` and hook frames stay inline, so children and hooks keep up with the cursor and the
  mesh trails by a frame or two.

#### Desktop implementation, 14 December 2026

The desktop uses the existing coordinator to dispatch eligible work after a
gizmo command. Graph construction stays on workers. A single interactive graph
stage estimated below 16 ms has no added delay. Measured outliers still inform
the cost estimate. Larger jobs and surfaces keep their previous scheduling.
The overlay synchronizes immediately and the next controller tick projects
the document. The skin settings panel refreshes at the end of the gesture.

During a drag, the viewport can rebind up to two changed chunks when all
owners and chunk indices still match. Picks and their resource leases advance
at frame presentation. Other layouts keep the normal staging barrier.
See [SCP node edit latency](tasks/scp-node-latency.md) for the measured scope.

## 5. Application services

New modules and changed modules, by responsibility. Each stays a cohesive unit with functions
of 15 lines or fewer.

| Module | Responsibility |
|---|---|
| `application/graph_constructions.py` (from `graph_assets.py`) | Translate between an editor `GraphScp` state and (asset, `GraphConstruction`); create the asset from an `.afgraph` v3 file; "Add to document". |
| `application/graph_evaluation.py` | `GraphSkinCache`, control-value assembly (authored ⊕ hooks), frames and skinned mesh for the construction job. |
| `application/graph_scp_operations.py` | Viewport control commands (`scp.graph.control.set`, `.slide`, `.scale`), surface settings, Edit-in-editor hold and release, apply-back. |
| `application/joint_operations.py` | Capture (automatic), pick parent/child control, reset, recapture; the worker capture adapter. |
| `application/hook_operations.py`, `hook_evaluation.py`, `hookables.py` | Hook create/link/unlink/weight/strength/follow/reset; offset batch; the three `Hookable` providers. |
| `application/reconciliation.py` (AF-45) | Triggers, dependent strategies, the topology assessment (§6). |
| `application/property_catalog.py` | Control channels as numeric properties (`["construction", "controls", <ControlKey>, "dx"]`, and `dy`, `dz`, `scale`); drivers write authored values under the existing writer ownership, with no separate driven layer; the driven-property rule in `parametric_policy` makes driven channels read-only (A8). |
| `application/storage.py`, `object_codec.py`, `construction_codec.py` | Project format 16 only; the new records; legacy readers deleted. |
| `application/graph_scp_file.py` | `.afgraph` v3: control values keyed by `ControlKey`; v2 refused. |

**Editor–document bridge.**
- The graph editor keeps its own immutable `EditorState` session.
- "Edit in graph editor" asks the document for a hold on the SCP. This is a command guard in
  `command_execution`, so viewport edits of that SCP are refused while it is held (A6).
- **Apply** builds a candidate document: the new asset if Prepare changed, plus the new
  `GraphConstruction`. It runs the reconciler on that candidate, shows the assessment, and
  publishes everything as one undoable transaction. Joint recaptures and hook rebinds land in
  the same transaction.
- Closing the editor releases the hold.

## 6. Reconciliation of dependents (AF-45)

```text
operation ──raises──► Trigger {SOURCE_REPLACED, SURFACE_TOPOLOGY_CHANGED,
                              GRAPH_STRUCTURE_CHANGED, GRAPH_REBUILT}
          ──► reconcile(candidate document, triggers)
                for each registered DependentStrategy:
                  key(dependent) vs key(current parent)
                  ├── unchanged      → follow
                  ├── re-project     → automatic (joints, hook bindings)
                  └── needs approval → Assessment item (guides, AttachedCurves,
                                        tissue goals, catalogue regions)
          ──► Assessment (shown in the existing replacement review UI)
          ──► publish on approval, as one transaction
```

- **Strategies, registered once:**
  - graph joint
  - hook binding
  - guide
  - AttachedCurve
  - tissue goal
  - catalogue region
- Operations raise triggers and never touch dependents. This replaces the per-type branches
  in `replacement_bindings`, `skeleton_bindings`, `assembly_bindings` and
  `attachment_copies`.
- Binding keys exclude source asset identity; they cover parent identity, connectivity and
  material layout. A topology-preserving change therefore needs no special case.
- Evaluation keeps `attachment_domains.require` as the last line of defence for surface
  dependents.

**Implemented in stage 0 (2026-12-08).**
- `application/reconciliation.py` holds the triggers, the `Recapture` inputs, the `Strategy`
  protocol and the shared operations: `dependents`, `follows`, `assess`, `recapture`,
  `rebound`, `placed` and `references`. `application/dependent_strategies.py` registers one
  strategy per dependent type.
- **Triggers raised today:** `SOURCE_REPLACED` and `SURFACE_TOPOLOGY_CHANGED`
  (`reconciliation.replaced(matching)`). `GRAPH_STRUCTURE_CHANGED` and `GRAPH_REBUILT` arrive
  with joints in stage C, together with the re-project outcome.
- **Registered now:** AttachedCurve, tissue goal, and two transitional strategies (child SCP on
  a surface, AttachedPoint) that stage D deletes with their types. Joint and hook binding
  register in stages C and A2.
- **Guides and catalogue regions** are not document dependents of an SCP. They follow through
  the key fix: a guide's retained domain and a region's lineage no longer name the source asset.
  Changed topology still refuses them with the existing messages. Listing them in the
  assessment comes with their move to guide layers (stage D5).

**Graph edits (stage C, item 8, 2026-12-09).**
- `application/graph_proposals.py` decides whether an edit reshapes the bone (a new asset, or new
  `faces`/`smooth`) and what it breaks: the reconciler's assessment for `replaced(False)`, plus
  the owned rows of the mesh replacement policy. A joint is never a row: it re-projects.
- `application/graph_replacement.py` runs that assessment on the worker in the `graph_replacement`
  preview slot and applies it through the shared `replacement_reviews` install, like mesh
  replacement. `graph.apply` and `graph.update` call `require_reviewed`, so no client can apply a
  breaking edit unreviewed.
- `mesh_replacement_policy.owner_binding` skips jointed children, and Replace source rejoins the
  joints touching the bone after its install.
- **Deviation: joints are not a registered strategy.** The `Strategy` protocol assesses and
  recaptures approved rows; it has no re-project outcome. Joints re-project through one entry
  point, `joint_operations.reprojected`, which the three operations that change a bone's graph
  call after their install (`graph_operations.install`, `graph_replacement.apply`,
  `mesh_replacement.apply`). A protocol outcome for one strategy would only move that call; add
  it when hook bindings (stage A2) need the same outcome. The `GRAPH_STRUCTURE_CHANGED` and
  `GRAPH_REBUILT` triggers are therefore not raised; `reprojected(rebuilt)` carries the same
  distinction.
- **Callers:** Replace source, tissue retarget, skeleton update (dependent rebinds and placement
  corrections) and assembly import (support rebinds). The per-type branches in
  `replacement_bindings`, `replacement_reviews` and `skeleton_placements` are gone. The
  matching-replacement rename (`ec303eb3`) is gone too: the key no longer changes.
- **Still per operation until stage D:** the bone's own attachment in skeleton update and
  assembly roots (`capture_bones`, `Bindings.root`) and branch copies (`attachment_copies`),
  all SCP surface attachment.

## 7. Surfaces after relocation

- `SurfaceReference(GUIDE_LAYER)` resolves through `surface_providers` to the accepted guide
  layer output (`scp_guide`, `layer_<id>`).
- **AttachedCurve bound points and the tissue goal store a `GuideLandmark`.** This is the type
  guided Points already use, and it already carries contributors and transport across guide
  changes. AttachedCurve supports become guide layer references.
- **`SCP_GEOMETRY` remains for:**
  - guide capture
  - catalogue regions
  - read-only queries: routing obstacles, collisions, snapping, measurements, the skin bone
    source
- The attachment picker (`surface_options`) stops listing it.

## 8. Desktop

| Piece | Kind | Notes |
|---|---|---|
| `GraphOverlayModel` | presentation | Which SCPs show their graph; built from accepted `graph` port frames; control picking through the existing render/picking lease. |
| Control gizmo editing | interaction | The workbench gizmo issues `scp.graph.control.*` in one transaction per drag; no domain rules in QML. |
| `PickerService` | interaction | One eyedropper contract: `PickRequest(kind=graph_control, filter, on_pick)`. It turns on the needed overlays while active and cancels with Esc. Used by joint fields, hook follow and the hook panel. |
| Tree row graph icon | presentation | Toggles `GraphOverlayModel`. |
| `HookPanel.qml` | interaction | Floating panel from the context bottom bar: searchable existing hooks plus "New hook". |
| `HooksSection.qml` | presentation | One component reused in the SCP, Curve and Point inspectors. |
| Hooks tree category, `HookInspector.qml` | presentation | Replaces `ControlInspector`. |
| Attachment inspector | presentation | Parent (with mirror instance), Parent node and Child node pickers, Reset, Follow rotation, Recapture. |
| Graph editor window | interaction | Gains document-bone mode (hold, Apply, assessment). |

View models read domain state through projections and issue commands. They own no domain
rules. Overlay toggles and picker mode are never saved in the project.

## 9. Persistence

- **Project format 16.** `READ_VERSIONS = (16,)`. Older projects are refused with the 0.5.1
  message.
- **New records:** `GraphConstruction`, `Joint`, `Hook`, `HookBinding`, `ElementRef`, the
  `GUIDE_LAYER` role, and guide landmarks on AttachedCurve bindings and tissue goals.
- **Bone assets** embed the `.afgraph` v3 content needed for the asset part:
  - the source file
  - the working mesh
  - the raw graph
  - the Prepare settings
- **Accepted meshes** stay persisted resources, as today. Cache layers are not persisted (A3).
- **Undo history** is not persisted (unchanged).

## 10. Confirmed decisions

| ID | Decision | Confirmed choice |
|---|---|---|
| A1 | Hook record | `Hook` replaces `Control` (lattices are gone), reusing the control-frame port and tasks. Bindings move from target objects into the hook. Until stage D the hook is the `Control` record of kind `HOOK` with `bindings`, `strength` and `enabled`; stage D renames it. |
| A2 | Control identity | Derived from the immutable raw graph (key node; branch key nodes plus ordinal). No stored id table. A mid handle whose ordinal shifts falls back to the nearest by arc length. |
| A3 | Derived graph data | The built graph, rest surface and binding are a runtime `GraphSkinCache`, not persisted. Measure cold-open cost on the fixture; persist the rest surface only if it is too slow. |
| A4 | Ports | Add a `graph` port; child pose reads `parent.graph`, never `parent.geometry`. |
| A5 | Reconciler | AF-45 is built in stage 0 as `reconciliation.py` with six registered strategies. The topology assessment is the reconciler on the candidate document. |
| A6 | Editor bridge | The editor keeps its own session. A command-guard hold blocks viewport edits. Apply goes candidate → assessment → one transaction. |
| A7 | Hookables | A `Hookable` provider interface with three implementations (graph controls, curve elements, points). Offsets are added inside each owner's evaluation. |
| A8 | Control channels | Property path `["construction", "controls", <ControlKey>, field]`, field one of `dx dy dz scale` (spec Q51); the path takes further `CONTROL_FIELDS` without a new mechanism. Drivers write authored values under the existing writer ownership. There is no separate driven layer, so control values are authored ⊕ hook offsets. Rejected: a driven layer added at evaluation, a second mechanism beside the one every other property uses. |
| A9 | Guide relocation | Reuse `GuideLandmark` for AttachedCurve bindings and tissue goals, plus a `GUIDE_LAYER` surface role for supports and regions. |
| A10 | Joint record in the kernel | A frame buffer of control frames plus a record holding the two control indices (integral doubles, resolved at dispatch) and the 16-double relative transform, inside the existing 28 doubles. `HINT`, `FLOW` and `EDGE_FLOW` are deleted; `ORIGIN`, `EDGE`, `SMOOTH_EDGE`, pins and the kinetic path stay. |
| A11 | Group children | A child of a grouping SCP has no `Joint`. Its pose is the group's transform times its local matrix. |
| A12 | Inline drag path | Reuse the existing Live inline policy and its budget for the edited SCP's `graph` and `geometry`, its children's `pose` and the hooks that follow it. Over budget, `geometry` is demoted to the worker first. No new scheduling mechanism. |
