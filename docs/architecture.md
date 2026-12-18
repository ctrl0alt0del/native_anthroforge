# AnthroForge architecture

## Skeletal guide updates in 0.6.4

[Guide reconciliation](../src/anthroforge/core/guide_reconciliation.py)
selects a permitted action. Application jobs capture project settings,
checkpoint identity and generation. They recheck inputs before publication.
Only a user request addressed to a skeletal checkpoint authorizes Full rebuild.

[The adapter](../src/anthroforge/application/guide_rigidrbf.py) matches ordered
source instances, leases a derived binding and submits each candidate to the
independent whole-shell audit. [The solver](../src/anthroforge/native/rigidrbf)
works on owned arrays. Its input is the retained construction reference.
An accepted pose never becomes the next neutral reference. Intervening
tissue still uses native displacement. Isolated Calculate Bones sampling
keeps its existing path and sample reuse.

See the [implementation design](review/rigidrbf-implementation.md) and
[measured evidence](review/rigidrbf-validation.md).

## VCP rest inflation rework

The [first release design](architecture_vcp_inflation.md) replaces Direct Membrane
Normal and Longitudinal with Edge Band, Beta, Superellipse and Screened Poisson.
It specifies rejection of unsupported saved strategies before opening a project,
preserves other source strategies and shares the command and preview lifecycle.
The implementation is on the development branch. The published 0.6.2 release still uses the original laws.

The [combined Qhull pass proposal](specification_combined_qhull_passes.md)
describes how layer 0 could build one hull from selected sibling SCPs while
preserving their individual identities and the authored anatomy tree.

## Ordered guide layers in 0.4.5

`GuidingSurface.layers` owns stable layer identities and accepted stage records. The project owns the explicit drawing selection. Guide witnesses carry their support identity, material reference and barycentric coordinates. The object registry validates the support of each complete construction. The dependency graph observes the preceding accepted guide and the evaluated material bodies on it. A worker owns a frozen snapshot and publishes only when its observations still match. Each publication wakes the geodesics, surfaces and tissues that read that specific layer. Physical tissue remains an independent material body.

The guide coordinator composes peer displacement fields, audits enclosure and inter-layer penetration, and passes an empty layer through using the predecessor’s mesh and metadata. The move coordinator owns its provisional document and resources through destination rebuild, placement and review. Commit adopts the candidate in one history edit. Final topology and deformation consume the terminal guide independently of the drawing selection. See the [decision record](tasks/layer-n-guides-refinement/grilling.md).

## Shared authoring inspection (0.4.3)

The [authoring parity contract](authoring_043.md) exposes existing editing and preview
state without creating authored objects. `core.component_reads` owns immutable read records;
application `editing_queries`, `component_buffers`, `component_tissue` and
`component_restrictions` resolve positions, native frames, restrictions and provenance.
Desktop models consume these reads. JSON pages serialize slices of retained buffers, with
one cached query and changed-input rejection. Raw authored inspection remains separate.

`inspection_sources` qualifies exact tokens; `inspection_candidate_layers` adapts the eight
existing candidate families to shared `Layer` records. `inspection_snapshots` retains one
API capture. Existing report jobs hold independent leases, retire through the coordinator,
and export a versioned inspection scene with canonical geometry. The isolated desktop
renderer consumes that scene through the existing staged comparison models. It does not
open/adopt a project or invent dummy anatomy. Source failure or replacement cannot mutate
a captured layer; unavailable and retained outputs are explicit. Existing profiler resource
inventory attributes API captures and export payloads without off-recording collection.

`mapping_queries`, `surface_options` and `skin_contributor_queries` expose existing domain
policies to both clients. Reference IDs come from actual preparations or persisted external
references; compatibility queries do not bypass publication validation. Transport-only
`authoring_arguments` implements RFC6901 literal subtrees. Schema 9 and all numerical
algorithms remain unchanged. See [qualification](tasks/authoring-fixes-043.md).

## Persistent reconstruction contexts (0.4.2)

[Reconstruction](reconstruction_042.md) uses explicit editing contexts within one Session.
Each context owns document/history, dependency services and provisional review/comparison
state. The shared coordinator tags jobs and output reservations with context identity;
dispatch and publication enter that context on the application thread. All contexts share
one executor, resource admission and inline budget. Switching pauses inactive authored work.
Pinned external supports are enforced by shared edit capabilities, not inspector disabling.

Core records hold non-recursive snapshots, variants/checkpoints, types/assignments, material
regions, stage references, evidence, review decisions and work ownership. Project saves
project committed context states into schema 9; active gestures, native handles, running
jobs and undo histories are excluded. Readers accept schemas 4–9. Resource reachability
includes snapshots, historical regions/stages and embedded evidence; runtime contexts are
released when no document/history owner needs them and their jobs have finished.

Variant preparation reuses identity-preserving replacement candidates and the shared
evaluation context. Three-way reconciliation separates accepted edits from variant edits;
complete read validation precedes one-action adoption. Pinned formula values borrowed from
accepted anatomy have explicit publication authority and input provenance, separately from
newly evaluated formula outputs. Normal attachment, routing, inflation, stacking and skin
algorithms are unchanged. Preparation cannot write into accepted anatomy.

Comparison owns frozen stage resources and view-local cameras/sections. Imported references
never become anatomical surface providers. C++ computes distances, section contours, batched
region outlines and transformed bounds. Material displacement additionally requires source
lineage and matching native material domains. Desktop navigation, hidden capture and headless
operations use this same state; exporting an image launches the existing isolated renderer.
The review queue organizes human/API ownership and does not schedule numerical reconstruction.

0.4.2 extends [shared status and spatial inspection](inspection_042.md). Application-owned
eligibility is shared by commands and UI. Accepted surface descriptors and witnesses feed
generic inspection strategies through the existing coordinator. Native diagnostics return
owned evidence, never authored geometry changes. Desktop filters/cameras remain view-local;
frozen exports retain matching measurements, section planes, revisions and geometry resources.

See the [current addon functionality audit](addon_functionality_audit.md) for implemented
families and missing authoring details, and [known parity findings](addon_parity_findings.md)
for source-frame, effective-policy and child-anchor fidelity defects. The distinction
between a supported operation and faithful migration must remain explicit.

## 0.3.5 source-linked mirroring

The [confirmed contract](specification_035.md) and [implementation plan](implementation_035.md)
introduce source/rule spatial instances at the typed-reference and surface-provider
boundaries, not additional authored hierarchy nodes. Every stage is a strict reflection
of the corresponding source output; independent mirrored solvers and stacking are forbidden.
Shared controls/resources retain their identity and ownership. Instance-aware attachment
findings do not deform reflected geometry. The existing coordinator and staged viewport
must preserve source/mirror revision agreement, accepted-input provenance and resource leases.
Desktop and headless use the same read-only capabilities and removal policies. The
[runtime walkthrough](mirroring_035.md) describes commands and observed qualification.
Core owns cached rule/instance resolution and retained conflict planes. Virtual graph
aliases name source geometry/pose and plane inputs; they are never job writers.
Providers reuse source resources with reflected frames. Symmetric half-path expansion
and mirrored-row lofts are native source construction; mirrors have no second solver.
Frozen measurements distinguish roles, stages and spatial instances. Qt publication
reuses source leases, reverses render-only indices for negative frames and separates
read-only capability from workspace dimming. Project schema 6 reads 4/5/6 and stores
relationships/accepted placement metadata without reflected geometry payloads.

## 0.3.3 observation and scheduling costs

The desktop property-query service owns bounded metadata caching and per-object QML
epochs. Shared property adapters remain authoritative for edit restrictions; value
bindings remain independent. Session-owned formula invalidation indexes conservative
read candidates, retaining exact input checks and full structural invalidation. The
active job registry owns prerequisite links; ranking and temporary urgency donation
consume those links without changing scheduling policy. Immutable publication avoids
an unnecessary second document construction when edit contexts are unchanged.
See [measurements and preservation evidence](shortcuts_033.md) and CH-070.

## 0.3.2 comparison and evidence ownership

The session comparison service owns one accepted baseline, independent resource catalogue,
and bounded semantic journal. Existing read-only coordinator jobs own frozen comparison
and export inputs. Native fingerprints detect changes without defining attachment or vertex
correspondence. Historical viewport models stage their own leases and never enter picking
or snapping. Feedback drafts freeze evidence before their modal opens, and the generic
consumer contract streams owned file attachments. Replay validates its archive and runs
only whitelisted operations in an isolated session, preserving the active session and user
preferences. See [the feature contract](shortcuts_032.md) and CH-069.

## 0.3 shortcut and Parametric boundaries

Migration extensions retain Bézier knot metadata under native Parametric evaluation;
interpolation and segment sampling belong to the engine definition. The application
validates compatible topology before atomically switching definitions. Attachment
policy scope is a separate validated reference from inferred shortcut ownership.

`formula_batches` partitions expression work where it crosses an evaluated pose/path/
geometry output; a formula worker cannot calculate those intermediate outputs itself.
Coherent property groups stay together. The existing coordinator schedules each batch,
captures dispatch state and rejects stale publications. No second executor is introduced.
Immutable document snapshots retain formula lookup indexes across result-only publication.
Effective shortcut policy reads also participate in pose batch planning, so temporary
Surface Nearest overrides cannot create artificial waits inside a joint pose batch.

The [confirmed shortcut/Parametric contract](specification_030.md) and
[implementation plan](implementation_030.md) govern this extension. Lower-level
numerical properties remain independent of shortcut wrappers. A property catalogue maps
stable references to existing semantic edit operations; wrappers own exposure. (Optional
attachment-edit policies were removed in 0.5.2, stage D part 4.) Direct property editing does not activate wrapper policy, while
shared validation still protects driven, read-only and topology-locked targets.

Shortcut edit contexts also retain existing bindings for controlled SCP transform
properties before writes. Attachment evaluation resolves those bindings without
recapture. Retention is ready immediately and uses no preparation job. Context ownership already spans delayed
formula publication, update modes, history and persistence; direct property edits and
explicit rebinding supersede it (CH-067).

Driving ownership is inferred from controlled properties, chains and shared construction.
Only the initiating wrapper contributes temporary attachment policies. The current graph
and coordinator own formula outputs, coupled validation, accepted-value provenance
and gesture contexts; no second scheduler or recursive user-edit publication is introduced.
Native compiled expressions are shared by drivers and Parametric sampling, with numerical
types/units and the language restricted by AnthroForge rather than library defaults.

Curve authoring is engine-specific: formula definitions and generated points
cannot be treated as independent authored Bézier controls. Stored definitions, generated
identities, post-formula deformation, resolution locks for junctions and generated-point references, and exact independent
Fiber conversion are distinct responsibilities. Schema 5 includes schema-4 loading
for 0.2.4 projects without blanket recomputation. Native expression qualification and actual old-executable
compatibility checks are recorded in the [implementation review](research/shortcuts_030/windows_review.md).
Generated-point resolution policy is shared by direct, wrapper, formula and engine-switch
writes; property inspection presents the same reason in desktop editors. The canonical
0.3.0 package passes the portable checks, including native hidden rendering.

## Current architecture

The 0.2.4 VCP performance work preserves document, numerical and attachment contracts.
`TissueInspectionTools.state` exposes prepared field-level presentation through the
existing projection layer. Accepted-result provenance indexes pending owners once;
typed local TissueVCP strategy edits reuse relationship validation while still running
the full tissue capability policy. Other record/reference changes invalidate that reuse.

Native advisory collision checking owns an exclusive retained context with immutable
collider snapshots and revision-qualified pair evidence. It is bounded to 128 MiB;
changed geometry, transforms, contacts, ordering and metric tolerance invalidate the
affected evidence. Stacking uses exclusive multi-call leases across planning, solving,
group validation and inspection. Idle sessions are bounded to four/512 MiB and cannot
return across a lifecycle clear. Native signatures still qualify every captured input.

`tissue_preparation` owns immutable accepted-base vectors, Section Profile frames and
Distributed mass/cotangent operators. Its engine LRU charges source retention as well
as preparation (64 MiB/64 entries). Per-call solvers remain independent; changed
Distributed distance refactors the numerical matrix. Internal envelope sides use
existing draft meshes; accepted composed stages retain complete rendering/query data.
Height smoothing eliminates pinned variables and uses PIQP box bounds, then expands
primal/dual results for the original full-problem optimality certification.

Profiler resource observation remembers weak immutable catalogue groups rather than
expanding every shared payload repeatedly. Inventory expansion stays bounded and runs
only while recording. Cache ownership and hits/misses remain visible in reports;
opaque stacking cache storage is explicitly labelled as a conservative upper bound.
See computation records CH-039 through CH-044 for measurements and limits.

[0.2.3 preferences](specification_023.md) live in application-owned `PreferenceStore`,
separate from project/history state. Desktop and headless commands share atomic
persistence. Path jobs and conversion previews capture immutable preferences at dispatch
and pass the backend through the native ABI. Each native SQP job owns its candidate
strategy/context; sparse PIQP preparation/solving belongs to `routing_qp_problem.cpp`
and `routing_piqp.cpp`. Outer routing remains shared. Accepted path diagnostics retain
backend provenance; old schema-4 results without this field identify Custom.

Fiber propagation is another dispatch-captured preference, independent of path engines.
`application/fiber_deformation.py` selects the existing dense resolver or native Smooth Shape
Preservation. The latter owns regional affine fits, compact support-weight filtering, exact
pin elimination and sparse differential reconstruction. Preparation is cached with a 64 MiB
budget, including retained fields and conservative source-geometry ownership. Numerical work
stays in `native/src/fiber_deformation_*.cpp`; no per-point Python callback or extra worker
pool is introduced. Profiler native calls and cache events expose preparation and reuse.

New attachment fields retain bind-world and support frames. Older fields retain saved-pose
hints on loading, without evaluating paths or changing accepted geometry. Native recovery
validates hints against original capture evidence; a rank-revealing solve preserves the hint
in unobservable directions. Hard pins retain their own material records, while historical
captures of the same anatomical surface share a regional deformation source. Neighborhoods
exclude loose vertices and respect captured tissue sides. Tissue/topology changes use the
existing material correspondence service. Failure retains accepted output through normal
job publication; there is no silent switch to the other method.

The [0.2.2 specification](specification_022.md) and [implementation plan](implementation_022.md)
define the implemented unified TissueVCP, Point/Anchor and Surface/Membrane extension,
shared surface providers and schema 4. [Validation](development_status.md#unified-tissues-022)
records current evidence; sections labelled with earlier versions preserve their history.

The [computation inventory and history](computation_history.md) maps current numerical
and supporting workloads to their owners/tests and records changes of approach,
observed causes, replacements, evidence and limitations. Update it with computational
changes; this architecture document remains the description of current boundaries.

Distributed muscle direction construction belongs to `native/src/tissue_directions.cpp`.
It uses an owned material mesh and physical mass/stiffness operators; no numerical
work or callbacks move into Python. The pinned addon kernels remain unchanged.
`smoothing_core.cpp` adapts their field preparation and QP for standalone publication,
while the shared `mesh_quality` boundary owns complete-mesh deformation acceptance.
Inflation, smoothing and relaxation use its tissue acceptance policy: finite output
and no new collapsed faces, with self-intersections allowed. Its separate diagnostic
plane-side predicate still distinguishes transverse crossings from coincident shell
boundary contact; strict diagnostic validation remains available without governing
tissue publication. Relaxation acceptance is native so direct and application callers
share the same rule. Refinement
subdivides existing material intervals instead of overlaying a second uniform grid.
Document settings, topology correspondence, scheduling and publication contracts remain
unchanged; the [repair record](tasks/muscle-height-smoothing.md) tracks qualification.

The surface-provider boundary retains bind-time geometry for Anchor
attachments. C++ resolves referenced material coordinates against the current accepted
surface into a geometry-only lease with the captured index layout. The shared attachment
kernel then resolves its unchanged frame/offset record. Canonical polygons and tissue-side
correspondence survive envelope compaction. Accepted crop provenance retains the base
that defined the material cut, so anatomical deformation does not clip away bindings.
Explicit plane edits redefine the cut; material removed by an explicit topology edit
still fails without reassignment. This lease is never a display/picking surface. Captured resource IDs are
serialized and included in document/history/job ownership. Fiber fields now use typed
surface-role/material captures too. Multiple captures can reference the same provider:
native field assembly retains unedited structural pins on their original capture while
new influences capture current real geometry. Target-relative regions retain an owned
batch of material bindings against inflated rest vertices. Native resolution applies the
captured target frame and normal offset in tissue-local coordinates; it does not rewrite
shared sources. Rest-topology changes require explicit rebind or unlink.

Asynchronous authored capture publication validates its read set against each affected
history entry. A capture from a later parent pose cannot populate an earlier entry:
that entry retains the capture request and runs it against its own inputs when revisited.
Every execution owns separate immutable resources, including history/redo captures.
This policy is shared by Anchor, Fiber and tissue-region creation/rebinding.

Accepted surface meshes retain structural material pins from their accepted Curve/Fiber
inputs. Native capture maps authored parameters to material chart coordinates (or exact
patch barycentric rows); source refinement and ordinary transforms preserve this metadata.
Stacking preparation resolves it to sparse exact displacement equations, retaining cropped
hidden variables. It does not pin every contributing vertex. Schema-4 resource storage,
history/checkpoints and native memory accounting own these records with the mesh. Point
protection is separate from curve shape, so changing it never silently recaptures bindings.

Tissue stacking separates native candidate/order planning from final evaluation. Candidate
geometry is observed without declaring every nearby tissue a prerequisite; accepted plans
install only actual provider-final dependencies. Complete read sets are validated at
publication. A read conflict retires the job as obsolete and retries through the existing
coordinator, rather than reporting a numerical failure. Frozen provider results retain
their matching material/settings snapshots, including Manual provenance. Identical final
geometry reuses its native resource and content revision to prevent publication feedback.
Explicit/excluded pair intent and selected material regions persist separately from order
evidence. The focused desktop inspector uses the shared operations. Whole-tissue strongly
connected stacking orders use one atomic final bundle: C++ solves the actual side graph
using each receiver's settings, while ordinary source/attachment dependencies remain intact.
The coordinator owns all selected output reservations and complete read validation; Manual
members supply retained accepted output until requested. Complete assembled shells/envelopes
undergo independent fold, bone and neighbor checks before publication. Crossings within
one tissue are permitted by the October 21 policy; distinct tissues remain separate.

Confirmed placement owns a transient exterior query through `application/surface_queries`
and the native CGAL/libigl adapter. Native qualification checks unique/nondegenerate
topology, intersections, ambient-cell exposure, orientation and complete original-face
correspondence against the same temporarily closed input. Eligible queries retain the
original immutable mesh and its acceleration structure; other inputs use full cleanup.
Exact intersection arrangement and ambient-cell
extraction exclude buried/sealed-cavity fragments; accepted material bases temporarily
close open tissue, with added closure excluded from selection. Original triangle
provenance is retained for attachment capture and subsequent deformation. The native
cache owns its resources within 64 MiB/64 entries; document/history contain originals.
Scoped native storage accounting includes prepared buffers/tree/render storage and
deduplicates shared allocations within a query. Live leases survive cache eviction.
Preview remains raw and responsive. Completed curve/point/drawing gestures run query
preparation in coordinator workers and merge into their initiating undo step. Newer
authored edits supersede pending placement; Undo can recover the earlier request.

Ambiguous stacking uses a separate native BVH query along geometric base normals,
choosing the farthest distinct positive hit. It changes support correspondence only
where multiple hits exist; vector transport, localized constrained solving, exact
attachments and unambiguous donor behavior remain. Cache versions include this policy.

Routing derives obstacle roles from dependency ports and sends the accepted provider
geometry to the existing native collision world. Empty accepted outputs remain dependencies
but are filtered before collider indexing. Automatic source-consumer cycles are excluded;
explicit cycles remain errors. Advisory collision queries isolate unavailable providers,
retain other findings and report the incomplete surface check without role substitution.

The [0.2.0 specification](specification_020.md) and
[implementation plan](implementation_020.md) introduced the construction boundaries:
first-class construction objects, referenced curves, Fiber as Curve subclass,
general surfaces, embedded images and schema 3 without older-schema migration.
Schema 4 replaces that storage format in 0.2.2; earlier formats are rejected.
See [implementation status](tasks/020-construction.md) for what is actually integrated.
Sections labelled with earlier release numbers describe their qualified baseline.

The confirmed specification remains authoritative. Imported meshes, lofts and curve-driven
bodies share the SCP document and evaluation lifecycle. Anatomical features enter through
the same core; unified tissue VCPs use it in 0.2.2. The
[0.2.1 contract](specification_021.md) adds the curve-workflow boundaries below.

## Automatic routing and optional editors (0.2.1)

`core/routing_obstacles.py` owns eligibility and automatic dependency edges. Its SCC pass
removes only automatically introduced cyclic geometry edges; explicit cycles remain errors.
The graph captures a structural scene signature, used by a `routing_scope` read revision.
Scene membership changes invalidate jobs/previews even when a provider was absent from the
previous capture. Surface pose/geometry reads remain conservative across the complete scene.
`dependent_tasks` marks geometry pending before fan-out to controls, paths and mesh jobs;
Manual shape changes therefore remain visible in consumer provenance without changing queues.

Native routing captures immutable collision worlds under independent shared-pointer leases.
The engine caches them by mesh handles, exact transforms and clearance through `ResourceCache`
(64 MiB, eight scenes). Solves retain their own leases across eviction, use native BVH queries,
and validate against the full eligible scene. No straight-segment-only obstacle pruning or
Python geometry loop is introduced. Capture and solve have separate profiled ABI boundaries;
cache events and observed native capture capacities join overlapping resource inventories.

`ChoiceModel` composes keyed `RecordModel` rows with a Qt sort/filter proxy. Both optional
editors use the same bounded virtualized QML component and filtered bulk semantics. Routing
descriptions cache structural inputs; result publication does not rebuild the candidate graph.
`core/curve_constraints.py` supplies required-point reasons to both API validation and UI.
The keyboard manager owns the continue-placement modifier; `DrawingTools` owns provisional
points, finalization and coherent undo. No document mode or calculation policy lives in QML.

## Issue reporting (0.1.6)

Each Session owns an `IssueSystem`, separate from document/history state. Reporting,
listening, presentation and explicit resolution share a provider-scoped repository.
See [the addon-to-standalone component mapping and contracts](issues.md).
Checks are read-only jobs in the existing task coordinator; failed or cancelled
checks retain stale evidence. Repairs invoke shared application operations and must
pass a fresh verification. Document replacement and history navigation invalidate
check epochs. UI/JSON clients share `issues.*`; geometry diagnostics do not run in draw.
`RecordModel` supplies stable keyed Qt rows to both Activity and Issues. These
diagnostics do not certify anatomical correctness or unimplemented skin/volume checks.
Authored fiber centerline collisions are read-only native checks over accepted geometry.

The [confirmed 0.1.2 specification](primitives_012.md) defines primitive and deformer behavior. Primitive
construction, deformers, shared controls and per-target bindings have separate
responsibilities. Authored parameters remain editable permanently; Apply/Bake is
excluded from UI and APIs.

## Ownership and execution

- core/document.py and entities.py hold immutable SCP records, UUID identities, canonical
  metre units, attachment bindings and named workspace state. A populated SCP hierarchy
  has exactly one root; an empty document is valid.
- application/session.py owns the current revision, immutable native mesh assets, history
  and scheduler. Commands are explicit and independent of viewport selection or Blender.
- `application/command_sets/` declares feature-owned operations; `commands.py` exposes the cached shared UI/headless catalogue. Transactions collapse
  repeated drag updates into one undo step; cancellation restores authored state.
- application/coordinator.py owns dispatch, output reservations, coalescing, priorities,
  safe cancellation, publication and save checkpoints. Jobs acquire their input revision
  at dispatch. Queued writers also block commitment; read-only jobs do not.
- application/task_schedulers.py supplies dedicated attachment, import, project-open
  project-save, construction and control-pose policies. Construction composes
  separate curve/body/loft, Hook, Lattice and Thickness stage estimates.
  Each assesses cheap metadata before admission and again
  before execution, returning an execution mode, estimated cost and coalescing delay.
  Policies share the coordinator's worker pool; they never start their own timers or
  publish results. Session.scheduler still names this coordinator for API compatibility.
- Each mesh asset owns a native handle. Workers retain snapshot mesh references; published
  geometry is immutable. Canonical polygon indices remain separate from render triangles.
- Native C++ handles import/triangulation, BVHs, exact picking, transforms and attachment
  calculations, curve evaluation, construction, Hook/Lattice and Simple Solidify.
  Numerical loops do not call Python per sample or iteration. Blender provenance and
  fixture limits are in native/migration/BLENDER_PRIMITIVES.md.

Python is an application-layer choice, not a Blender requirement. The original stack
decision retained it for command/authoring contracts, immutable document records,
scheduling policy, persistence and PySide adapters. Qt Quick also supports C++ models;
the headless API and AI integration do not intrinsically require Python. A full C++
application core is possible, but is a separate migration of those responsibilities.

The [native boundary audit](tasks/native-boundary-audit.md) checked current production
Python, native adapters and migration provenance. Influence inversion/membership,
display polyline/cage connectivity and cubic query preparation now run in native
batches. Default unit influence is represented by a null weight buffer. Component
editing groups world-to-local conversions by target frame, preserving selection order
and applying document commands only after all coordinate conversion succeeds.
Native callers retain buffer ownership through each call; nothing calls Python per
geometry sample or numerical iteration. Numerical algorithm ports must retain that rule.

Python still packs authored records/identities, applies document operations, validates
input and constructs Qt presentation records. Scalar UI arithmetic and fixed-size input
validation remain there. Those are not Blender algorithm fallbacks, but their allocation,
conversion and notification costs are real: eliminating Python numerical loops does not
establish a zero-overhead UI. Dense component presentation still materializes point
records and must be evaluated separately using actual GUI reports. Curve drawing/fitting,
Fiber deformation, routing preparation/solving/warm remapping, and surface construction
now run in C++. Muscles and skin remain later work; their numerical loops must follow
the same native-only boundary when they migrate.

## Construction and dependency boundaries

core/construction.py holds immutable Primitive, Curve, CurvePoint, BodyPiece, Control,
Target, Deformer and Thickness values. Shared controls own frames/cages; bindings own
membership, weights and settings. CURVE, BASE, GEOMETRY and LATTICE targets explicitly
identify the stage and optional owned component. Stable point IDs resolve to native
Bézier triple indices only when preparing evaluation. Lattice and mesh indices refer
to their canonical authored target, not a render triangle or temporary buffer.
Since 0.5.2 (milestone 3) SCPs are graph SCPs only: curve/body/loft SCP construction,
Lattice, Thickness, Shrinkwrap, Subdivision and Displace are removed, and this paragraph and
the stage estimates above describe the construction objects that remain. See
[architecture_052.md](architecture_052.md).

core/results.py holds accepted geometry/control output and input revision provenance.
Authored SCP generations, construction revisions, pose revisions and accepted-result
revisions are distinct. entity_revisions.py classifies authored changes. A pose edit
does not cancel unrelated local geometry work. Attachment publication merges only pose
outputs into current state, preserving a newer primitive, result, name or color.

core/dependency_graph.py owns immutable output relationships: pose, control frame, cage
and geometry. application/dependencies.py owns traversal and job contracts over those
indexes. Jobs declare prerequisites and provided ports as well as complete object
writer reservations. A cage following its SCP pose is valid; feedback from that SCP's
surface is a real cycle. Cyclic/downstream outputs fail boundedly and retain accepted
data. Missing accepted surfaces fail instead of waiting indefinitely.

construction_evaluator.py prepares batched native pipelines from dispatch snapshots.
Anatomical binding capture runs in the worker for SCPs and fibers. Controls use ordinary
transform following only. Complete read sets are checked
before result adoption. Live consumers can use a Manual prerequisite's accepted result
with its revision and pending provenance; publishing that prerequisite triggers its
consumers. Preview/control movement is not an accepted surface.

Capture-only reads are declared separately from ordering prerequisites. A child's local
anchor is captured once; subsequent propagation does not depend on new child geometry.
Treating that capture as a permanent dependency would falsely cycle anatomical
deformation. Geometry coordinates include the SCP geometry offset consistently in binding,
evaluation, component display and picking. Moving an origin rebases its following controls
to retain world placement and leaves the rendered geometry unchanged.
World-aligned viewport gizmos convert through control_frames.authored_frame before issuing
control.transform. Numeric fields continue to expose authored TRS in the documented frame;
the UI does not duplicate follow frame rules. In 0.2.0 controls use only ordinary
transform following. `object_frames.Frames` resolves generic object transforms with
one cycle guard; geometry offsets remain geometry-space data. Origin relocation
rebases ordinary children and live consumer placement atomically. Controls live in
the Construction projection, while the anatomical outliner contains only anatomy.

construction_policy.py and core construction validation own topology, references and
compatibility. Desktop controls expose those policies. Children and incoming surface
attachments lock topology; removing those dependents unlocks it. A follow reference
alone does not lock topology. Bindings are ordered within their actual target stage;
Simple Solidify follows generated-mesh deformation. Removal never bakes parameters.

construction_copy.py maps authored identities once across a copied subtree, preserving
internal sharing and independent copies. External support references remain explicit.
geometry_ownership.py traces current state, history, active snapshots and checkpoints;
render staging/display additionally lease native handles. Obsolete drag results are
collected rather than retained indefinitely in the asset catalogue.

## Attachments and history

`fiber_supports.py` owns dense deformation candidate policy for Fiber creation and
current-shape editing. Endpoint selection remains separate: skeletal fibers can
use nearby eligible SCPs; explicitly tissue-backed fields use selected parents.
Unrelated tissue proximity does not introduce an anatomical dependency. Native
capture/blending remains batched and retained material bindings remain authoritative.

Capture records a 28-double binding with parent triangle/weights, optional flow sample,
stable tangent hint, parent-frame offset and child-frame anchor/orientation. Direct child
edits retain the parent capture frame so an intervening queued parent edit cannot erase
the child edit. Publication checks relevant entity generations. Metadata edits retain
their newest name and colour while numerical results arrive.

The unchanged addon attachment-wave kernel performs propagation. Capture adapters preserve
triangle corner order and Blender's negative-scale decomposition; independent Blender
reference matrices test those choices. Failed dependencies become explicit failed SCP state.
No Python solver fallback is used.

Small Live attachment updates can execute through the coordinator on the calling
thread before a transform command returns, so the desktop publishes parent and child
poses in one event-loop turn. They use the same native evaluation and publication
validation as background work. The initial eligibility limits are 64 document entities,
64 capture candidates, 256 parent triangles involved in recapture, and an estimated
2 ms execution budget shared across a 16 ms window. Propagation of an existing binding
does not scan the parent mesh. These are conservative tuning values, not hard real-time
guarantees: synchronous work cannot be forcibly preempted. Measured overruns demote
subsequent similar requests to workers.

Larger interactive attachment requests use a delay derived from estimated work, between
16 and 100 ms. Replacements retain the first pending request's timestamp, including
when an edit invalidates its predecessor before submission. Coalescing cannot postpone
dispatch eligibility more than 100 ms; output reservations and worker availability can
add queue time. Explicit imports, opens, saves and recomputation have zero artificial
delay and remain background work. On Release and Manual activation rules are unchanged.

Estimates include whole-document ordering/packing and bounded metadata counts for
recapture; no mesh samples are evaluated during planning. Initial attachment costs are
heuristics. Up to 32 completed timing samples per workload-size bucket provide a
conservative measured estimate. File tasks begin with an unknown time estimate and
learn from matching size buckets; file metadata never makes file I/O eligible for inline
execution. Save estimation uses the selected immutable snapshot and its referenced assets.

Undo cancels jobs whose origin/start revision leaves history. Redo restarts their work;
it does not resume a paused solver. Historical entries share immutable data and retain
revision membership. Undo history itself is not persisted.

## Presentation and persistence

Qt owns its UI objects. RenderModel stages at most two 16,384-triangle chunks per tick.
QQuick3DGeometry owns its QByteArray buffers. Complete native meshes are prepared in workers;
the GUI retains the old complete mesh while preparing replacements. A frame boundary
activates the complete replacement; picking uses the displayed revision and retains its
handles until that frame is replaced. Superseded partial staging is discarded. Offscreen
capture advances the same publication protocol after completed GPU frames.
Hover, selection and visibility do not change authored mesh data. Mesh picking uses one
native scene call and per-mesh BVHs; no scene-level BVH yet. Component points and curve
segments use cached native AABB indices. Projection/inspector snapshots and geometry
notifications are separate from activity/status notifications.
Framing an empty group gathers its visible descendant meshes and asks the native scene
service for transformed bounds. It uses eight cached-bound corners per mesh, accounting
for rotation, reflection and geometry offsets without scanning every vertex on the UI thread.

Named workspaces preserve camera, orthographic mode, hidden/unpickable sets, member IDs and
independent overlays. Outside entities remain transparent/read-only while their dependencies
remain present. These presentation changes do not create anatomical undo steps.

Project schema 3 uses ZIP64 containers with JSON metadata and canonical NPY arrays
(allow_pickle=False). Saving writes a sibling temporary file, flushes it and atomically
replaces the target. A cooperative file lock prevents two writable application sessions.
Source/accepted geometry, paths, attachment fields and deduplicated image bytes are embedded.
Canonical triangulation survives deformation and reload. Native handles never serialize.
Unsupported older schemas are rejected clearly. The 0.1.x schema-1 migration belongs to
that historical release, not the current loader. Loaded SCP attachments receive equivalent
startup synchronization; unrelated solvers are not launched and paths do not blanket-reroute.

## Measurement and extension

Bounded samples record GUI ticks, frame intervals, picking, preparation, publication,
cancellation requests and safe completion. The Diagnostics overlay reports recent p95
values. tools/viewport_benchmark.py and tools/gui_acceptance.py record reproducible evidence.
Job inspection includes workload counts, estimated/actual cost, planned delay and execution
mode; Activity shows scheduling details when diagnostics are enabled. The scheduling
acceptance tool checks parent/child viewport-model poses at frame observations during
actual mouse drags. It does not claim to measure end-to-end input-to-photon latency.

JSON batch/line transports and numerical inspection run without Qt. Revision-matched image
capture starts Qt offscreen. The line server keeps scheduling while waiting for client input.
MCP, additional primitive families, fibres, muscles and skin remain separate feature migrations.

Qt/PySide versions must match when rebuilding the native viewport plugin. Windows DLL
preloading intentionally ensures Python and Qt use the same geometry registry. The current
portable package contains only dependencies needed by 0.1.5; numerical development extras
remain available for later migrations.

## Interaction and selection presentation (0.1.3)

`input_state.py` tracks physical held modifiers on the application window, including release,
auto-repeat suppression and window deactivation. `KeyboardManager.qml` owns semantic modifier
bindings and focus/modal policy; gesture consumers request insertion, surface snapping, extended
selection, precision, pan or deeper selection without knowing which modifier implements them.
Ctrl-click selection is resolved on release, allowing Ctrl to be held before a point drag.

`CurveEditor.qml` owns direct pointer gestures and transient preview lifetime; `curve_interaction.py`
adapts native cursor queries to `curve.split` and existing transform transactions. Cached world-space
cubics are rebuilt when authored geometry or its frame changes. C++ performs bounded closest-ray
queries and de Casteljau subdivision. Adjacent handles become Free to preserve the authored shape;
sampling resolution and stable references remain unchanged. Preview is never a document edit.

Surface snapping follows the addon's `core/scp_runtime/viewport_picker.py` contract: transform
the ray into mesh coordinates, raycast each eligible surface, and choose the nearest world hit.
The standalone's existing native batch scene/BVH queries already implement this numerical work.
Snapping uses displayed mesh revisions and their retained leases, excludes the edited SCP, and
allows visible read-only context as a target. It changes positions through shared point commands,
without adding an attachment. Complete gestures retain one undo transaction.

The viewport builds parallel orthographic rays and perspective rays from camera parameters.
Free translation uses the original pivot's camera depth. Editing geometry has a transparent
overlay pass with a shared camera projection, so outlines cannot hide component colors.
Curves, points and handles have distinct theme colors; point markers are native triangle buffers.
`PresentationCamera.qml` supplies the same camera to the outline and editing passes.

`KeyboardManager.qml` owns shortcut registration and context policy. Semantic commands
in the window reuse existing actions and the shared Delete dialog. Shortcut activation
is suppressed in modal/file dialogs and blocked saves; text fields retain editing keys,
and an active transform accepts explicitly declared view/transform/confirmation/cancellation
commands. No key event implements a core operation. Physical wheel/button capture belongs to
`InputState`; its semantic bindings and capture eligibility belong to the keyboard manager.

`TransformGizmo` owns gesture lifetime, `GizmoGeometry.js` owns projected handles/hit tests,
and `GizmoPaint.js` draws them. Projections refresh after frame synchronization, keyed by
camera, viewport, mode and transform. The Python transform adapter converts a complete
translation/angle/scale delta through native matrix operations and shared commands.
Object scaling remains local to avoid introducing shear into the existing TRS model;
world rotation is composed rather than added to Euler angles. Curve/cage transforms share
the same pivot/delta contract. Legacy axis-drag adapters remain compatible.

`ModalTransform` handles keyboard-started pointer transforms, using those same shared commands.
View changes recapture the current transform inputs without ending the original transaction.
Each gesture then resets its pointer reference in the new camera frame; stored cursor coordinates
are values, not live Qt property wrappers. Cancellation restores the original transaction snapshot.
Axis views center component selection or SCP bounds, retaining pixels per world unit at that depth.
The viewport captures a temporary camera value snapshot before the first axis alignment,
shared by keyboard and button paths. Further axis switches retain it; restore consumes it.
Position, Euler rotation, distance, projection and view label are restored through the same
gesture-rebase lifecycle as alignment. Workspace/document camera loading clears the snapshot.
Only the displayed camera uses existing workspace persistence; the return point is transient.
Modal rotation uses a native axis-angle adapter around the view direction. Selected curve points
include their handles during rotation/scale, while translation retains automatic handle behavior.

The transient curve interaction owns the nonnegative snap offset. It reuses the displayed surface hit
and asks the shared native `surface_snap` helper for outward placement, with inverse-transpose
handling of nonuniform/mirrored transforms and a scale-aware numerical margin. Native drawing,
point placement and cursor placement use the same policy. Exact picking and measurement hits
retain their unshifted coordinates. Wheel/reset events update the same active transform, not camera zoom or a second edit.
Offset and feedback clear on snapping release and gesture completion/cancellation.

`UiNumberField` owns decimal parsing, integer policy, display formatting and horizontal
scrubbing; scalar, vector and anatomical-transform controls all use it. Dot and comma
decimal separators are accepted independently of the OS locale; thousands separators
are not accepted. `NumericEdits` owns a scrub's existing application transaction, including
rollback on cancellation, lost window activation, destroyed controls or command failure.
Domain values update through the same commands as typed edits and commit as one undo step.
Draft tool settings and workspace-only values use release-only publication, without
pretending to participate in document undo. KeyboardManager retains shortcut ownership.

`SelectionOutline` renders a depth-tested selection mask with the same cameras, displayed
mesh resources and active staging flags as the main view. A small screen-space dilation
shader extracts the silhouette at two logical pixels, including open surfaces and concavities.
Opaque context occludes it; X-ray excludes context occluders. Qt Shader Tools compiles the
shader into the native viewport plugin's resources during the existing CMake build.
The pass adds rendering work but no duplicate Python/native mesh conversion. Curve-edit
opacity and the mask never modify authored records or trigger construction calculations.

`application/deletion.py` owns single-SCP removal, root replacement, pose-preserving child
promotion, control detachment and rescheduling. It installs a valid hierarchy atomically
and retains existing history/checkpoint contracts. UI, keyboard and JSON clients call the
same `scp.delete`; shared-control deletion continues using `control.delete`.

## Runtime profiling (0.1.4)

`profiling/RuntimeProfiler` owns explicit recording, bounded immutable events and
atomic background export. It has no dependency on Qt, documents or task policy.
The desktop controller owns it across New/Open; headless sessions own a recorder by
default or borrow an explicitly supplied one. Session composes it with command/transaction
boundaries, task lifecycle adapters and
registered native calls. UI and API operations use the same runtime operations;
recording is never an authored revision or checkpoint-blocking job.
Closing a borrowing session detaches its native engine without stopping the recorder.
Replacing a task coordinator always reconnects the same runtime service.

`desktop/QtProfiler` is the C ABI adapter to `native/profiling`. The Qt 6.12.0 private
client runs on its own thread and enables only profiling services via a local socket.
Native input dispatch, model observers and render signals feed a bounded queue. No
Python callback executes on the render thread. Collection is inactive until requested;
only recording/export uses a Python polling worker and status timer. Qt engine support
is initialized dormant before engine creation and qualified separately for idle cost.

Stop freezes application spans, flushes the collector and streams the frozen ring to
an atomic report ZIP. Failed exports retain the ring for retry. Late task returns
cannot append to an exporting capture. Revision/job metadata connects work without
making the profiler a scheduler or geometry owner. Read sets, publication and undo
rules are unchanged. See [report limits and interpretation](profiling.md).

## Activity presentation (0.1.5)

`desktop/ActivityModel` owns a stable QAbstractListModel for the latest 40 jobs, newest
first. Its read-only `activity_rows` projection uses job fields without serializing
full scheduling workloads. Rows are keyed by job ID; insertion/removal/movement use
Qt model notifications and field changes emit only the affected roles. Completed
elapsed times stay fixed, and target-name updates preserve row identity.

The controller owns the model across document replacement and synchronizes it on the
GUI thread using the existing notification cadence. Active count/failure summary changes
are independent of row changes; diagnostic metrics have a separate signal. QML never
reverses/replaces the job list or scans it to compute header status. The coordinator,
headless job descriptions, cancellation/retry operations and checkpoints are unchanged.

This is a presentation adapter for existing job contracts, not a second task registry.
The profiler's generic Qt model collector observes incremental notifications without
Activity-specific timing instrumentation.

## Incremental evaluation and presentation

`core/DocumentIndex` belongs to an immutable snapshot. It holds read-only entity/control
lookups and a shared `Structure` containing validated authored identities, hierarchy order,
depths, forward/reverse dependency edges and blocked outputs. Value edits reuse structure;
reference, membership or attachment-policy changes revalidate it completely. Revision-only
replacement reuses the entire index. Indexes are runtime data, excluded from project files.

The application `ChangeJournal` retains 64 compact field-change descriptions, without
owning old documents. Desktop consumers have independent cursors; a missed interval or
document replacement requires a complete refresh. `SceneProjection` reuses scene rows,
parent choices and unchanged render projections. `PropertyProjection` owns stable,
read-only QML objects for authored records and updates individual fields. Curves and points
retain their QObject identities across coordinate edits; membership/order changes still
notify their collection. Published render leases and displayed-revision picking remain
owned by `RenderModel`, independently of these metadata projections.

Native geometry-only construction roots expose immutable vertices, canonical topology
and inexpensive bounds. Deformation, joins and Simple Solidify propagate this deferred
state. `af_mesh_finalize` first selects compatible accepted topology, then constructs
spatial acceleration and render chunks once. It returns a separate ready handle; published
meshes and cached bases are never mutated. Draft picking is rejected, and no lazy native
work runs during viewport adoption. Prepared C ABI entry points remain available.

Each `GeometryEngine` owns a locked Body base cache, bounded to 64 entries and 32 MiB
of native buffer storage plus a per-record allowance. Keys include sampling, shape,
sides, dimensions, length and closure. Fit/position and deformer settings operate later
on independent geometry. Eviction releases only the cache's ownership; workers retaining
a base remain valid. Session close clears the cache after workers stop.

`JobRegistry` separates active scheduling indexes from historical rows. Only active jobs
participate in tick, admission, dependency waiting, invalidation and checkpoints. Terminal
records retain output IDs, timing/assessment, state and actionable retry recipes; they
release execution callbacks, captured documents, futures and native cancellation handles.
Undo records a compact restart recipe before cancellation retires a job. Cancelled workers
can finish cleanup while transaction publication is blocked. Cleanup registers dependent
work before retirement, preserving continuous save blocking. History remains inspectable;
the Activity panel's 40-row limit does not truncate application history.

`TaskPriorities` owns queue rank independently of per-task execution/delay hints.
Publication and automatic retry carry causal interactive urgency and original request
age; replacements and coalescing retain their first pending queue age too. Destination
workspace priority remains its own. Active consumers temporarily donate their full rank
to transitive prerequisite jobs. Ranking is recomputed from active port indexes, so
finished/cancelled consumers cannot leave stale boosts. A borrowed boost is not inherited
by unrelated work created during publication. Equal rank uses causal age, original queue
age and creation order, avoiding replacement starvation. Jobs still pass existing readiness,
exclusive-writer, dispatch capture and publication checks; workers are not preempted.
There are no anatomy IDs, task-kind exceptions or global anatomy-before-tissue barriers.
The profiler records requested/effective demand and its donor, plus prioritization cost.

## Workflow inspection and presentation

The dependency structure caches strongly connected components alongside reverse edges
and blocked outputs. Shared inspection queries label true cycle members and downstream
causes, expose attachment frames through existing batched native queries, and report
topology restrictions from their existing application policy. The desktop inspector is
opt-in and revision-gated; it reuses field-level property projection.

Workspace policies own anatomical membership, construction association and reference validation. Deleted
references remain valid presentation history for undo; new unknown references are
rejected. Category visibility/pickability are shared policies. Desktop projections apply
them to displayed geometry and cached native component indexes; pointer movement does
not introduce Python geometry scans. Numeric/vector adapters convert dimensional fields
at the UI boundary; canonical geometry and headless operations remain in metres.

Inspection export freezes document/geometry ownership and presentation at invocation.
Its read-only job uses the existing coordinator and a dedicated background scheduling
policy. Metadata generation, temporary project encoding, isolated GPU rendering and atomic
archive publication run outside the GUI thread. The child renderer disables its scheduler
timer and uses explicit saved-revision inputs; observed camera/selection are verified.
Job retirement releases snapshot assets; temporary files and processes have bounded,
cancellable owners. Export failure cannot replace a previous report. The headless core
does not import Qt; JSON-only inspection has no renderer dependency.

## Measurement evidence and recording-only resource observation

Workspace-owned immutable surface witnesses retain source identity, accepted revision,
frame and captured world coordinates. Native queries resolve barycentric positions and
Euclidean distances. The desktop shares existing displayed-revision picking and leases;
staging retains the visible geometry's provenance. Shared application operations own
annotation validation/persistence, while the viewport owns transient hover and gesture
rebasing. Frozen reports consume the same query contract. Camera bookmarks and rulers
remain outside anatomical undo and do not retain native mesh handles.

The runtime profiler observes changes at the ChangeJournal/coordinator boundaries and
cache policy at the engine-owned base cache. Its resource collector owns only weak
references, installed while recording. Native registry snapshots return bounded handle,
allocation-identity and capacity metadata without copying geometry. Owner traversal stays
on the session thread; job observation is synchronized and bounded. Rendering contributes
displayed/staged native leases through a weak adapter callback. Alias identities are
deduplicated before export; raw allocation addresses are not serialized. Owner totals
overlap and unobserved/transient or non-native allocations are explicitly outside coverage.
Recording off performs no new inventory queries, traversal or cache event collection.

## Construction image ownership and presentation (0.2.0)

`authored_jobs` owns the common initiating-history-step publication used by mesh and
image imports. Image jobs decode PNG/JPEG and apply EXIF orientation off-thread, then
prepare native 256-pixel RGBA tiles. Assignments own physical dimensions and ordinary
parent-local transforms; assets own source bytes and decoded/native image storage.
Multiple instances share one asset. History/checkpoints/jobs and viewport leases preserve
that asset until their last owner releases it. Native plane queries and calibration share
top-left normalized UV coordinates and full affine frames.

Workspace `ImagePresentation` records own opacity, depth, sides, projection visibility and
pickability. These changes do not author geometry or trigger calculation. Displayed-content
records preserve old dimensions and provenance during replacement. The shared staged model
filters content into Qt render layers; each layer creates only its own tile delegates.
Native image geometry transforms six vertices per tile, retaining affine shear. Texture
data is unchanged during transforms. Picking follows displayed content and the current
viewport projection rather than the delayed saved camera settings.

Texture-only experiments found instanced custom image quads invisible on this D3D11 setup;
adding normals/index buffers did not resolve it, whereas native-transformed non-instanced
quads rendered correctly. Dynamic reparenting between Qt View3D scenes also lost display.
The maintained implementation uses transformed quads and staged layer models, with tests
for orientation, occlusion and complete replacement. These are scoped observed results,
not a claim about every Qt backend. No visible-window acceptance has been performed.

## Curve surface ownership (0.2.0)

`core.curve_consumption` defines primitive/surface source references. The shared application
consumer policies own transforms, independence and reference rebasing across reparenting,
deletion and origin relocation. Surfaces own correspondence, density and range settings;
the source remains an independent authored curve or Fiber. Closed correspondence stores
authored point identity plus a segment fraction, and changes only on explicit Realign.

Creation/Realign uses the existing asynchronous authored-job boundary. Subsequent geometry
uses `construction_tasks`, with a surface workload strategy and generic geometry result
publication. Native loft/patch work returns complete finalized meshes. Construction
projection sends these to the same staged mesh model and displayed-revision picking used
by SCPs, while excluding them from anatomical snapping/attachment candidates. Issues use
generic object scopes and the shared evaluation operation. Explicit junctions supply shared
source identities to branch assembly; no proximity welding or separate Fiber loft exists.

## Curve engines, bindings and construction lifetime (0.2.0)

The object registry provides generic identities and poses without substituting construction
ownership for ordinary parenting or anatomical attachment. A Fiber subclasses Curve; its
bindings resolve current shape before the same engine interface evaluates it. No public
Free/Controlled or solver-generation hierarchy exists. Engine-specific settings are typed.
`curve.engine` preserves resolved authored points and installs the selected engine through
the common edit/revision/dependency pipeline, with one undo action. The desktop selector
dispatches only on user activation; state refreshes and undo do not author edits. Existing
coordinator policies own evaluation, cancellation and failure retention. Optional resampling
conversion has a separate read-only preview/acceptance API; ordinary selection does not use it.

Junction output ports distinguish canonical source publication from followers' path outputs.
Atomic authored edits update incident points together; the dependency graph retains accepted
Manual prerequisites and detects genuine cycles. Surface consumers own correspondence and
sampling, including persistent closed alignment and per-pair density. Primitive consumers
use the same source-reference and placement policies.

Authored creation jobs opt into input-invalidation restart through an explicit Job contract.
The coordinator waits for safe termination, registers replacement work before reporting the
old job terminal, and captures fresh inputs at dispatch. Explicit cancellation and history
navigation suppress that restart. Historical result adoption validates the complete read set;
an older document cannot inherit geometry evaluated against a newer pose.

Resources retain mesh/path/image/attachment allocations across current state, undo/checkpoints,
workers and displayed/staged leases. Profiler observation is read-only and recording-only.
Saved-revision rendering drains all staged resource models before capture. Schema 3 persists
owned editable state and accepted results, never native handles, undo history or preview data.

## Adaptive surface material correspondence

Exact surfaces retain normalized longitudinal stations independently of vertex indices.
Accepted tissue results own their source coordinate basis, including part charts, periodic
axes and patch projected positions/perimeter coordinates. This metadata survives deformation,
crops, envelope composition, snapshots and serialization and is included in memory accounting.
It contains no live source handles.

`surface_providers.binding_frames` is the shared boundary for Anchors, Fiber influence
fields and tissue target-region goals. Native material queries resolve captured locations
on current triangles and transport the captured frame/offset without recapturing them.
Ordinary unchanged-domain captures use the existing canonical mapping. Sampling changes
use material-space acceleration, cancellation and explicit coverage validation; missing
material remains a failure. Authored topology policies remain separate from this numerical
correspondence. Indexed authored fields and selected-face masks retain their existing
topology restrictions.

Patch transport uses signed mean-value coordinates on matched perimeter stations, including
both boundaries' corners. It preserves linear precision when only sampling changes; it does
not remesh or move the patch itself. At shared rim/sheet edges the native spatial lookup
selects the material plane compatible with the retained frame.

## User feedback reports

The [feedback reporting subsystem](feedback_reports.md) is separate from anatomical Issues,
inspection exports and profiling. Immutable Qt-independent report records cross a small
consumer boundary; the local consumer owns atomic, idempotent archive publication in a
version-independent user inbox. A receipt describes where to reveal the result, allowing
file or online destinations without changing the editor. The service owns one background
submission and explicit failure/retry; it does not enter document scheduling or history.
Desktop capture precedes the modal. One QPainter adapter draws source-pixel annotations
for both the fitted/zoomed preview and worker-side PNG export.

The separately injected `feedback.inbox.ReportInbox` capability owns listing, reading,
description edits and deletion; submit-only destinations retain their narrow consumer
contract. The local adapter uses bounded archive reads and atomic description replacement.
`desktop.report_browser` runs on-demand I/O/preview decoding on its own worker and exposes
a keyed model plus a single owned image. It has no idle work and never enters document
history. Failed edits retain the UI draft; deletion requires explicit confirmation.
Both desktop adapters use the same version-independent inbox in the composition root.

## Fiber interaction capabilities

`application.transform_policy` owns direct object-transform eligibility. The object
command enforces it and desktop selection projects it separately from workspace
read-only state. Component editing supplies its own transform target. Keyboard bindings
declare capabilities; toolbar, gizmo, modal transforms and numeric fields consume the
same eligibility instead of testing object names or kinds in QML.

`desktop.creation_selection` follows a declared primary object of an authored creation job through
publication, including replacement jobs for changed inputs. It consumes the selection
intent once, exits component editing and selects the accepted output. Document/session,
workspace, selection, edit-mode and undo-epoch changes invalidate the intent. It never
publishes geometry or changes scheduling/history; failure/cancellation leaves editing
context intact. Viewport toolbar containers consume unused pointer events so disabled
controls cannot accidentally select geometry behind them.

## Attached construction creation and transient feedback

`core.tissue_creation` separates creation eligibility from the strict evaluator contract:
Tissue sources remain Anchor/Fiber/Membrane. `application.attached_creation` plans an
independent required source graph for `membrane.create` and generic `tissue.create`.
The existing coordinator reserves all new object IDs. Owned worker snapshots use native
binding capture and surface evaluation; one publication installs the graph and its resources
into the initiating history action. Downstream tissue jobs are registered before creation
finishes. `attachment_defaults` owns the nearest-guide-layer policy for Curves (0.5.2; SCP surfaces are
read-only for attachment). Internal
junctions and existing Fiber bindings are retained by shared copy infrastructure.

`UiNotice` is nonvisual feedback, delivered to a bounded `ToastBus` and bottom-right
`ToastOverlay`. It cannot affect layouts or take input focus. Persistent details remain
in their existing models; no document, scheduler or undo state belongs to the toast.
Scroll views reserve a scrollbar gutter and changing detail values elide in stable rows.

## Publication barriers (0.2.2)

Accepted-output notifications traverse aliases to the next registered evaluator, then stop.
That evaluator's publication controls further propagation. This lets unchanged final tissue
geometry suppress downstream work even when candidate plans change. Authored invalidation
remains transitive; failure publications notify consumers through the same boundary. Candidate
observations remain separate from anatomical prerequisites. Tests cover creating supported
fibers after their tissue support exists, which previously caused a plan/path feedback loop.

## Branched construction interaction

`DrawingTools` owns the provisional placement lifecycle. `BranchPlacement` captures
authored controls from displayed path resources and caches owned coordinates in the native
component index. Perspective/orthographic closest-point projection is native; no Python
per-control scan runs on pointer motion. The first click seeds an owned native stroke.
`curve.branch.create` validates and publishes the new curve plus explicit junction as one
shared application edit, reusing canonical junction ownership and normal path scheduling.

`surface_grouping` resolves semantic source groups from explicit junction identities before
existing asynchronous surface construction. It never changes numerical loft/branch assembly.
Group partitions are generated lazily and stop after two valid answers. Small parent
assignments are exhaustive; larger graphs use exact shared-root matching. Since seven or
more branch curves on at most two outer boundaries force at least four roots on one
boundary, a valid allocation proves multiple valid partitions. No search cutoff is
reported as user ambiguity. `SurfaceCreation` only
presents ambiguous drafts, with virtualized lists and shared validation before publication.

### Read-only tissue inspection

`application.tissue_inspection_stages` owns accepted-stage availability, provenance and
compatibility. `tissue_inspection` schedules owned, cancellable read-only comparison/point
jobs through the existing coordinator and validates their complete accepted read signatures
before publication. Authored pending status alone does not invalidate accepted geometry.
`native/inspection_*` owns material sampling, displacement buffers, region feather evaluation
and bounded spatial queries. Numerical results do not enter the authored document or undo.

The generic Issues provider contract now declares whether a detector is automatic. The
tissue geometry provider is manual: document changes invalidate existing evidence, never
schedule a scan. Explicit requests capture owned geometry, poses and neighbors at dispatch.
Results remain advisory. Existing inflation, smoothing, relaxation and stacking acceptance
are unchanged. The findings implementation shares the stacking translation unit because
qualified donor headers contain non-inline definitions; its exported query contract stays
separate from stacking evaluation and no competing worker pool is introduced.

The desktop owns stage presentation and native leases. `RenderModel`'s immutable staged
content carries buffer type, displayed stage, frame and mesh picking handle together, so a
mesh handle can never temporarily be interpreted as a colored-buffer pointer. Complete
replacements activate at the same frame boundary used by ordinary anatomy. Bounded x-ray
guides are a presentation overlay, not an edit to anatomy visibility. Native comparisons
retain their source/target meshes; profiler inventory attributes both buffers and leases.

Frozen inspection export validates stage/finding selection in the application layer and
normalizes the view to its JSON transport contract. The isolated renderer reconstructs the
comparison from the captured revision and includes matching point/finding evidence. The
desktop collector and report renderer do not become dependencies of headless geometry APIs.

### Visual inspection and material painting

Inspection query strategies own validation, read signatures, workload estimates and native
execution. The existing read-only job service owns snapshots, cancellation and publication;
route diagnostics use this service alongside tissue comparisons. Native route capture is
optional and bounded inside the production planner/solver. `curve_evaluation.resolve`
shares Fiber attachment/junction resolution between evaluation and inspection, preventing
a diagnostic path from silently ignoring bindings. Solver preferences are frozen at dispatch.

Painting caches native projection/visibility with owned mesh leases in the shared bounded
resource cache. Native material coefficients transfer brush coverage to field domains.
Desktop stroke state owns pointer samples and retains its last complete colored preview
while replacements are prepared. Only the shared paint commit operation edits the document.
The view cancels an obsolete stroke instead of committing it against changed anatomy.

Section contours are native queries; cutaways are view-local shader presentation. Native
clipped BVH traversal skips discarded candidates while preserving original geometry and
material identity. Section scope and plane masks are cached for repeated pointer queries.
Neither sections nor diagnostic paths participate in anatomical attachments/dependencies.
Goal inspection shares the production region-goal formula; reports distinguish accepted
source goals from retained bindings resolved against current target geometry.

Inspection signatures distinguish the immutable scene from presentation metadata. Camera
saves do not invalidate route evidence, section contours or a pending paint stroke; scene
edits still invalidate the conservative read set. Large overlay arrays cross the Qt boundary
through `ViewSnapshot` on change. Small status properties exclude geometry; this avoids QML
reference-sequence getters copying thousands of points repeatedly during bindings/rendering.

## Target-driven deformation

The parameter-driven Segment Chain SCP (`core/segment_chain.py`, `native/segment_chain.cpp`,
an exact exterior union with retained construction charts) was removed in 0.5.2 with the
other non-graph SCP kinds; see the milestone 3 task record. Cage controls remain independent.

Before 0.5.2, Shrinkwrap bindings referenced surface roles rather than dummy controls (the
SCP deformer stack was removed in 0.5.2). Reference
queries, deletion/copy policies and the dependency graph consume those relationships;
workers use dispatch-time owned target geometry and target-local frames. Numeric work
runs in the existing native library; no Blender runtime or new worker pool is introduced.
Linear subdivision and vector displacement use the same ordered stage contract.

Attachment admission partitions multi-pose batches at intervening non-pose outputs.
Direct pose chains remain batched; pose/control/geometry/child-pose chains can publish
between batches without creating a job-level cycle. The coordinator still enforces all
read sets, output reservations, safe cancellation, undo and save checkpoint semantics.
The desktop value adapter converts identity-free typed parameter records to owned QML
values; identity-bearing records retain existing incremental projections.

## Opening and publication cost

Document snapshots own current record maps and reuse validated relationships. Per-record
links are cached only with a matching parent/type/junction context. Known evaluated-only
fields may reuse registry validation; new authored fields conservatively invalidate it.
Stack provider plans remain graph inputs. Pending tissue results publish in one batch.

Accepted SCP attachment receipts prove exact input identity across save/reopen without
changing the native attachment algorithm or introducing a distance tolerance. Absent or
changed receipts evaluate normally. They contain values/resource identities, never handles.

Fixed-output calculations may opt into renewable pending contracts: uncaptured requests
coalesce under one coordinator identity/deadline, with dependency-index renewal before
dispatch. Captured jobs retain safe cancellation and publication read validation. Explicit
cancel, undo, attachment recapture and payload-owning operations keep their existing rules.
Final tissue jobs also retain restart contracts: a changed stack plan can switch from
one output to a coupled group, which requires selecting a new evaluator and reservations.
Desktop command-line project opening uses the same background read/adoption path as File
Open; the window no longer waits for startup computations before it can be created.
## Shortcut observation and presentation (0.3.1)

Session-owned shortcut observation records causal IDs independently of attachment-edit
contexts. Coordinator submission, coalescing, retry and terminal notifications supply
evidence; the observer does not change reservations, priority, execution or publication.
The authoritative dependency graph supplies potential influence, while observed publications
and current output readiness supply completion. Related active work avoids repeated full
readiness scans. Formula values retain compact evaluation evidence outside document state.

Desktop adapters consume shared inspection operations and incremental models. Optional
effect masks own their Qt geometry in a lazily loaded scene, reading the same native
handles as the staged renderer; they release that scene when disabled. Native anchor
queries use owned revision-qualified inputs through the existing read-only job service.
No second scheduler, property engine, attachment solver or persistence format is added.

## Audited authoring workflows (0.3.6)

Replacement assessment lifecycle, immutable candidates, revision/registry membership
proofs, approval lists and atomic authored publication are shared by imported-mesh
replacement and tissue retargeting. Producer policies own topology/material compatibility
and explicit losses. Existing native evaluation and confirmed attachment services build
owned candidate bundles. Prepared outputs are excluded from redundant recomputation while
consumer fan-out retains update modes, provenance and the existing coordinator.

Quick Fiber creation composes confirmed attachment capture and native routing in one
authored asynchronous operation. Its seed is worker-local; no ordinary draft object or
second undo step is introduced. First publication is already a solved ROUTED Fiber.

Fiber radius is per-workspace presentation, separate from authored controls and collision
clearance. Read-only coordinator work builds native world-space tubes and picking trees.
Staged RenderModel leases retain current geometry through replacement; source paths and
display meshes have separate handle domains. Displayed-mesh picking cannot become an
anatomical surface provider. Cache/current/staging ownership is visible to the profiler.
Native ABI registration occurs during engine initialization, including display operations,
so recording observes worker calls consistently. None of these display jobs blocks saving.

Strict Fiber mirrors instance the source's accepted world-space tube through the mirror
plane; they allocate no additional tubes or numerical path results. Source/mirror chunks
share staged publication and picking uses the displayed frame. Read-only review validity
recognizes both authored identities and mirror output aliases; changed plane revisions
invalidate assessments. Pin proposals preserve complete surface references, including
instance identity. These contracts are qualified together in [0.3.6](workflows_036.md).

## Project continuity (0.3.7)

The application-owned Autosave service observes an injected clock and committed-state
contract; the desktop ProjectLibrary hosts polling and presentation. A low-priority,
read-only coordinator job captures document/resource ownership at dispatch, serializes
in the existing worker pool, and atomically publishes an independent recovery file.
It does not invoke manual Save, commit gestures, block checkpoints or mutate history.
RecoveryStore owns embedded metadata, discovery and bounded per-project retention.
Opening a recovery uses normal project adoption, then releases its file lock and marks
it dirty with no current path. Save As is therefore required; the source stays intact.

RecentProjects owns bounded canonical path history with shared atomic JSON storage.
It records successful desktop open/save only. All recent/recovery opening uses the
controller's existing unsaved-document and queued-open safeguards. Preferences remain
separate from project schemas. See [workflow and evidence](usability_037.md).

Explicit OS setup stays in desktop adapters. SystemIntegration registers the current
packaged executable through the Qt-independent Windows association adapter, then opens
Default Apps for the user's choice. Only HKCU application/ProgID capabilities are
written; no UserChoice changes or elevation. RecoveryBrowser owns opening its existing
store directory. Neither action participates in document commands, history or saving.

AnthroForgeStyle replaces only the attached ToolTip template and falls back to Qt Basic
for other controls. One shared popup provides bounded plain-text wrapping and theme
colors; callers retain their hover/focus/click behavior and authored help.

The [workbench](ui_workbench.md) composes existing editors into Shape, Shortcuts and
Inspect pages. WorkbenchState owns local QSettings layout persistence, separate from
project/preferences records and undo. Editors remain instantiated across page changes;
existing inspection adapters activate only when their visible disclosure is open.
UiCombo display labels and UiEnumCombo code/value bindings preserve raw command IDs.
ViewportHeader and WorkbenchStatus own presentation regions, not application operations.
No second command, calculation, selection, policy or geometry-lifetime system is added.

ConstructionFilter is a desktop Qt proxy over the existing incremental RecordModel.
It filters names and kinds without copying authored objects or changing selection.
RelatedObjects bounds dependency/consumer lists to eight rows with reused delegates
and search; filtering preserves the list height. Both remain presentation adapters.

## Shared operation status providers

**Implemented for skin and replacement workflows.** In 0.4.0, SkinStatusProvider follows
the [skin contract](specification_040.md). The application owns operation-specific readiness,
blocking reasons, advisory warnings and assessed document/result/reference identities.
Desktop views subscribe through existing document/result notifications; headless operations
use the same validation policies. Status reads neither start computation nor mutate state.
Keep Qt adapters separate from this shared assessment, and avoid polling or parallel status
stores that can disagree with command validation. Revalidate relevant inputs at execution.

A stale construction setting is not automatically a broken reference: fitting may use an
existing compatible skin with a warning. Missing skin or incompatible material/vertex
identities blocks fitting with an explanation. Update and export have their own eligibility;
do not reduce the provider to a global valid/invalid flag.

In **0.4.2**, Replace imported mesh and Change tissue source consume shared start/apply
eligibility through revision/context-keyed Qt projections. Existing topology/sampling and
transform restrictions already use shared policies and retain those owners. Future consumers
must reuse established notifications and command policies. Preserve feature-specific meanings rather than creating
one universal manager. This is a documented future direction, not authorization to refactor
other features during the skin release. See the [roadmap](roadmap.md).

## Skin execution and ownership (0.4.0)

Core records separate envelope, topology, immutable reference, current final output and fitted
results. Application stage jobs use the existing coordinator, typed dependency reads, cancellation
and complete publication. SkinStatusProvider owns shared readiness; the desktop adapts its
notifications. Failed reference preparation retains successful pending topology for retry while
preserving the previous final/reference pair. Source pose updates never imply retopology.

Numerical preparation, geometry queries, LE/FAST/contact, fitting and playback execute in C++.
External remeshing/tetrahedral processes own temporary inputs and bounded diagnostics, with
process-tree cancellation and resource-aware admission. They have no arbitrary production timeout.
Pinned tetrahedral binaries load without Qt, PyVista or VTK. No competing numerical worker pool
or Python optimization loop is introduced.

The October 28 skin execution fix (numerical/runtime qualification complete) isolates the pinned
gap/tile/binding/quality kernels in an OpenMP object target with a private query namespace.
Their source limit is four threads; the same coordinator reserves four CPUs for envelope,
reference, fitting and final-deformation jobs, and all CPUs for combined builds. Routing
retains its serial target. OpenMP cannot
silently disappear from the skin target. Source triangles and cancellation tokens remain
owned for the whole call; batched query/binding validation precedes parallel work and
cancellation is reported after the team joins. Post-smoothing field release follows the
addon: discard temporary voxel values/flags/coarse copies while retaining the geometry and
gap constraints required by diagnostics. Algorithms, output policy and budgets are unchanged.

Tile stitching uses contiguous source vertices and a sorted five-decimal key/index array,
retaining lexicographic final IDs and the first unrounded sample per key. Temporary keys,
source positions and remapping are released before mesh preparation. Coarse-field EDT lines
use the same bounded skin team with disjoint outputs and preallocated per-thread scratch;
axes remain sequential. Collagen skips absent quantization levels, and exterior flood fill
retains only its unprocessed FIFO frontier. Field equations, connectivity and precision stay
unchanged. The October 28 build, gate and exact production geometry/binding checks pass.
The combined fixes measure 3.425x faster generation and 13.4% lower peak working set on the
three-SCP/two-tissue capture; this does not isolate bulk stitching's contribution or establish
a whole-body guarantee. See the task record for method/variance. Portable release is pending.

Immutable resources span document/history/checkpoint/job/display leases. Prepared deformation
factors use a bounded cache keyed by reference and settings; oversized entries bypass retention,
not computation. Isolated fit/export sessions own their document and caches and borrow immutable
resources. They execute on the reserved coordinator worker and preserve initiating shortcut
policies. Fitting schedules affected output roles, avoiding needless pose-only geometry rebuilds.
Independent fitted playback owns transient meshes outside authored state and asset history.
Profiler snapshots account for retained skin data and preparation; parent fitting traces do not
fully attribute isolated sample-session internals. This limitation remains explicit.

## Cache ownership and display publication (0.4.2)

Camera and worker responsiveness (2026-11-27): workspace field deltas let scene projection
consume camera-only saves without rebuilding geometry. Scene cache keys omit camera and
orthographic fields; shared skin readiness keys retain immutable domain inputs and builder
configuration. Mirroring observes anatomical inputs, including pose, and excludes workspace
presentation. Status subscriptions retain document-change notifications; the skin panel filters
unchanged eligibility before emitting QML signals. Inspection resource selection and captured
skin read-revision preparation run
on owned workers; live validation and atomic installation stay on the session owner.
Desktop completion has a shared 2 ms admission window with rotating context order; one
atomic result may overrun it. The common pool admits up to four jobs, bounded by logical
CPU count minus one, with per-kind native-team and memory reservations.
See [the execution and CPU audit](main_thread_cpu_audit.md) for all registered job families,
remaining synchronous candidates, measured limits and ownership diagrams.

An engine-owned CacheBudget coordinates existing ResourceCache instances under one admission lock.
Native immutable mesh allocation receipts deduplicate aliases and resources shared across
preparations. Local entry/byte caps remain for specialized caches; fiber/skin preparation retention
shares the aggregate 4 GiB estimated-payload allowance. Aggregate eviction uses lookup-to-admission
elapsed cost, size and recency aging. Numerical work remains outside cache locks; no shared-flight
scheduler or competing worker pool is introduced. Documents, history, job payloads and
displayed/staged resources retain independent leases, so eviction never invalidates those owners.
Limits concern estimated cache-reachable payload, not process RSS or cache-exclusive memory.

FAST disk products are disposable, checksummed and atomically replaced under a writer lock.
Retention is bounded to 2 GiB/256 products with access-time LRU. Locked or oversized products bypass
persistence; solver equations and calculation admission do not change.

Desktop construction projections consume the document change journal and ordinary-transform
dependencies. Each pass shares frame resolution. Display picking reuses unchanged native transforms
only while their rows remain displayed; inspection offsets have distinct keys. Multiple model
activations in one presented frame publish together. Session-owned reachability caches immutable
document reference sets only while a document has a live current/history/checkpoint/job owner.
Collection still checks new resources even when the document has not changed.

[Implementation, profiling and qualification](tasks/display-cache-042.md).

## Cross-project assembly (0.4.2)

The [assembly contract](assembly_042.md) adds an application-owned import session, not
a second active document. Package inspection pins a checksummed snapshot and decodes its
inventory without writer ownership or startup work. Typed graph adapters declare identity,
relationship and resource fields; existing primitive/control copy helpers share them.
Selection closure distinguishes required construction and junction participants from optional
anatomical support. Names and recursive text replacement never establish correspondence.

Preparation uses the existing coordinator. Resources carry separate authored-path,
capture/material and accepted-result metadata. Selective loading shares the normal reader's
legacy capture-frame restoration. Native world transforms, full material-content comparison
and confirmed exterior/current-shape capture kernels remain unchanged. Explicit partial rebind
recaptures only the chosen support and retains the other pins.

Publication validates destination identity, mapped records/ancestors, mirror rules, formula
writers and repair inputs; unrelated edits remain valid. Accepted-output adoption distinguishes
saved formulas/tissue stages from new edits. Changed inputs use existing update policies.
Imported mirror rules own shared boundary scopes without placeholder anatomy. Mapped external
driver writes stay disabled. One import/repair owns one undo step, separate from current gestures.

Schema 8 records immutable import provenance and typed external references, with readers for
4–7. Declared missing references are validation/readiness capabilities, never scene objects.
Affected outputs remain visibly noncurrent with actionable Issues; unrelated components continue.
Repair uses retained evidence without the source file. Removing the last consumer releases its
declaration/evidence from current state; history retains its copy. Source skin, fits, workspaces
and active calculations never enter the destination. Desktop lists use these same operations,
virtualized/searchable choices and cached unchanged state.

## Whole-skeleton replacement candidates (0.4.2)

[Skeleton updates](skeleton_update_042.md) extend the pinned assembly source and typed
graph-copy boundaries. Matched SCPs keep destination identity/organization while required
construction copies independently. Material correspondence requires qualified topology and
construction provenance, not counts or names. Driver authority, property remapping and
attachment recapture are explicit review decisions.

`EvaluationContext` owns the candidate document, resource snapshot, captured preferences and
accepted outputs. Existing output adapters, coherent formula groups and tissue final groups
run through the single coordinator; candidates never create another Session or worker pool.
Only affected dependencies evaluate, including Manual outputs for this explicit operation.
Compatible accepted resources are reused. Failures retain output and require review; required
skeleton failures block adoption. Skin uses only its existing fixed-topology deformation.

Apply validates affected records, formula/control dependencies, automatic routing/stacking
membership and skin state, then merges prepared results once through normal transactions.
Unrelated edits survive; relevant edits stale the candidate. Worker-selected publication
resources avoid adopting the whole captured history. Undo, checkpoints and displayed leases
retain their normal ownership. Schema 8 already holds the resulting ordinary records and
provenance; no preview session enters persistence.

Desktop exposes small status separately from cached review lists. Generic `PublicationGroup`
coordinates paired RenderModels at a frame boundary. Native picking uses cached displayed
mesh/path handles, and mirrored hits navigate to their source. Comparison distances are
native sampled surface distances; verified material displacement is a distinct measurement.

## Shared painting lifecycle

The [Painting System](painting_system.md) owns context-local stroke state, preview jobs,
finalization and resource lifetime for tissue weights and collagen. Consumer adapters
own baseline/eligibility, numerical effect and domain commit. Desktop and headless use
the same operations; legacy inspection commands delegate. Native kernels are unchanged.


## Command, context-service and desktop ownership

Feature command declarations are immutable `Command` records with an explicit `Policy`.
`command_execution` owns permission/variant guards, isolated-gesture admission, implicit
transactions and comparison journaling; `commands` wraps dispatch with profiling. Domain-owned
transactions and read-only candidate preparation retain their existing policies. Registration
is explicit, rejects duplicate names and resolves service methods against the current editing
context at dispatch. New feature operations do not add prefix branches to shared execution.

Each editing context composes a `Lifecycle` from named participants for preparation, shortcuts,
Issues, skin status and previews. Participants register only their required event callbacks;
Session announces lifecycle events and retains typed service accessors. The registry is not a
service locator. Close attempts all cleanup callbacks, releases them and is idempotent. Existing
`Preview` state transitions, coordinator ownership and status-provider contracts remain in use;
there is no competing preview state machine or scheduler.

Desktop Controller composes panels and coordinates staged publication/refresh. Project,
selection, viewport, construction, mirror and runtime view models own their interaction and
presentation contracts. QML imports `AnthroForge.Desktop 1.0`; the typed `App` composition is
explicitly bound per QQmlEngine. It neither owns domain behavior nor stores a process-global
session. Panel types are uncreatable from QML, and separate engines retain separate sessions.

`tools/check_qml.py` generates metadata from the registered models using Qt's tools, checks
all QML files and verifies that a deliberately invalid method is rejected. Registered model
API diagnostics fail the Windows development gate. Full diagnostics are retained: dynamic
`PropertyProjection` keys, QVariant payloads and legacy QML style warnings are not claimed to
be statically validated. Background runtime and hidden-render checks cover those bindings.
Core/application mypy coverage remains distinct from this desktop interface check.

## Exclusive skin target planning

`core.skin_pipeline` plans Draft/Final targets from typed source, Draft, topology and reference
assessments. `application.skin_pipeline` owns requested intent, committed-edit catch-up,
handoff, captured Retry and prerequisite repair. It is a context service, not an executor:
the existing TaskCoordinator retains queues, reservations, workers, cancellation and publication.
Automatic construction observes accepted main anatomy; variant/candidate contexts do not
request live Draft. Saved documents restore unarmed and do not compute merely on opening.

Draft builders own separate configuration, capture, signatures and validation policies.
AVBD is the active default; legacy FIELD configuration and accepted geometry remain readable.
Common contributors contain topology settings only. Pending settings, applied configuration,
legacy unknown provenance, accepted geometry and worker-owned inputs are separate values.
Captured epochs and read revisions reject late publication; successful Draft alone promotes
its applied configuration. Final failures preserve accepted output and fits. Typed compatibility
requirements permit repair; numerical errors do not imply reconstruction.

AVBD runs through the existing native subprocess boundary with an owned Python adapter and
a private packaged numerical runtime. `skin_avbd_runtime` owns discovery: packaged builds
require their own manifest/interpreter/solver files and never fall back to a development
override. Source runs retain explicit external-runtime configuration. CPython's relative
`._pth` file confines worker imports to the bundle; the adapter removes external native-library
and Python overrides and gives subprocesses a private runtime plus Windows system PATH.
Workers keep mutable job state outside the installation. Packaging copies qualified numerical
sources/binaries without changing their algorithms and records every file's SHA-256, package
versions and source provenance. The corresponding sources and dependency notices accompany
the runtime and source archive. Immutable checkpoint bundles retain
warm material state and complete ordered prefixes. Prefix identity includes source bytes,
recipe, normalization, adapter protocol, numerical runtime source/binary fingerprints and
the runtime's lock/configuration and installed Python distribution metadata. Packaged prefix
identities use the complete runtime manifest, covering interpreter, wheels and native helpers,
independently of installation location. Moving a bundle preserves compatibility; changing
runtime content invalidates old prefixes while preserving the saved accepted mesh.
The [source strategy policy](tasks/skin-source-strategies.md) selects enclosure for SCPs and
point-based tissue, and displacement for surface-based tissue. UI and authoring share
capability checks, effective Follow/Fill mode and dependency roles. Workers receive owned
geometry and resolved strategies; source anatomy type does not choose worker control flow.
Protocol 4 names checkpoint phases ENCLOSURE and DISPLACEMENT and preserves real source IDs.
Schema 10 stores mode/configuration and checkpoint references. Ordinary saves project away
checkpoints; extended `.anthroforgex` saves retain durable checkpoints, including those in
saved reconstruction snapshots. Atomic save chooses the policy from the final filename.
See [the specification](specification_skin_pipeline.md), [workflow](skin_workflow.md) and
[qualification record](tasks/skin-pipeline.md).
