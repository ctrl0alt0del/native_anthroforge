# Local authoring API

## Direct Membranes for 0.6.2

See [drawing and editing Membranes](direct_membranes.md) and the
[headless example](../examples/muscle_paint.json). Coordinates are world XYZ in metres.
An author can keep a Membrane without Tissue or directions.

| Operation | Arguments and result |
| --- | --- |
| `membrane.create` | Supply `loops` as a list of point lists with the closing point omitted. Supply an `interior` point in the material. Optional `name`, `checkpoint` and signed `clearance_mm`. Returns the Membrane ID. |
| `guide.paint.preview` | Supply explicitly connected `segments`, an `interior` and current guide `revision`. Wait for `guide.paint.status` to report ready. Use `guide.paint.commit(token, membrane_only=True, name="Membrane")` to keep just the sheet. The combined commit creates the sheet and its Tissue. |
| `membrane.inspect` | Pass `target` and optional `spacing_mm` (zero shows every handle). Returns generation, layer, loops of identified points, clearance and arrows. |
| `membrane.boundary` | Supply `target`, `action` and optional `generation` from inspection. Use a zero-based `loop` and stable `point` ID for point operations. See below for each action. |
| `membrane.direction` | Pass `target`, `action`, optional `generation` and the `arrow` ID for edits. Use `draw` with `positions` and an optional parent index per node. `[-1,0,1,1]` forks at the second point. |
| `membrane.mcs.preview` | Pass `target` and optionally a graph with aligned `positions` and index pairs in `edges`. Returns a token. Without a graph, extracts from the sheet. |
| `membrane.mcs.status` | After `wait`, read `ready`, `graph`, `terminals` within the graph and any error. |
| `membrane.mcs.review` | Pass `token` and `action`. Use `cut` with edge `index` and a `root` to keep, `restore` for the original graph or `reset` for the initial proposal. Read the new indices after each change. |
| `membrane.mcs.accept` | Pass `token` and starting terminal index `root` to replace the arrows. `membrane.mcs.cancel` discards a proposal. |
| `tissue.pin` | Pass Tissue `target`, `side`, and `action`. Add with `action="add"` and one world `position`. Update or remove by pin ID in `key`. Updates take a new position or `changes` with `lift_percent` or `spread_mm`. |
| `tissue.thickness` | Pass Tissue `target`, `side` (a or b), signed `amount_mm` or `erase=True`, and `indices` on Base or world `positions` with `radius_mm`. |

For `move` or `grab` pass `position`. Local falloff uses `radius_mm` (default 40).
Use `single=True` for precise movement. `smooth` acts on the selected point and its
neighborhood. `insert` adds `position` after the point. `delete` removes it.
`redraw` replaces the forward span to the `end` point ID using intermediate `positions`.
`add` and `erase` use stroke `positions` and a radius. `hole` takes a closed outline as
`positions` without the repeated first point. `remove_hole` takes the hole loop index.
`clearance` sets `clearance_mm`. A changed outline may include a new `interior`.

For arrows, `move` takes a `node` index and a single point in `positions`.
`branch` adds a chain from `node`. For a junction on the incoming segment use
`shaft=True` and put the junction first in `positions`. `remove_branch` removes a node
and its descendants. `reverse` and `delete` apply to a whole arrow tree.

Direct Membrane supports these `tissue.inflation` and `tissue.preview` changes on
either side. Set `mode` explicitly to switch. Lengths use metres. All six accept
`enabled`, `amount`, `minimum` and `power`. Keep 0 ≤ minimum ≤ amount and power positive.

| Mode | Additional keys and initial values | Direction |
|---|---|---|
| `EDGE_BAND` (creation default) | `edge_width=0.010` | Optional |
| `BETA` | `edge_width=0.010`, `peak=0.5`, `concentration=4` | Required. Progress runs from the tail to each tip. |
| `SUPERELLIPSE` | `apex=0`, `section_exponent=2` | One unbranched arrow on a simple strip. Its endpoints define the projection axis. |
| `SCREENED_POISSON` | `screen_length=0.009` | Optional |
| `IMPLICIT_LOBES` | `lobe_spacing=0.44`, `lobe_balance=0.8`, `edge_width=0.010` | Uses arrow progress or the sheet's long axis without arrows. |
| `MEDIAL_SPOKES` | `spoke_split=0.38`, `spoke_tilt=0.4014257279586958`, `edge_width=0.010` | Uses the first arrow or the sheet's long axis without arrows. |

Lobe spacing is a length fraction in [0, 0.5]. Balance is a relative Gaussian
weight in [0.1, 2]. Spoke split is a fraction in [0, 1] allocated to the opposite
face. Tilt is in **radians** for commands and formulas. The inspector displays
degrees from −89 to 89 and starts at 23°. A second side contributes independently.
Pins and paint change the perpendicular height before the split.

Widths, screen length and concentration must be positive. Use 0 < peak < 1,
−1 < apex < 1 and section_exponent ≥ 1. For example, the following edit moves
the belly toward the arrow tail.

```json
{"operation":"tissue.inflation","arguments":{"target":"$muscle","changes":{"mode":"BETA","peak":0.35,"concentration":6}}}
```

Direct Membrane rejects the old `NORMAL` and `LONGITUDINAL` modes and station
profile edits. Other supported sources keep their own strategies. Opening a project
checks both stored sides, retained parts, accepted material settings and reconstruction
snapshots. Unsupported or missing strategies block the entire open. There is no
conversion. Wait for dependent geometry and check its status before using the result.

## Guide checkpoints in 0.6.4

Use `guide.reconciliation.set` with `mode="FAST"` (default) or `mode="FULL"`.
The choice is undoable and saved with the project. Selecting Full waits
for a request. Only `guide.checkpoint.build` addressed to a
skeletal checkpoint requests a Full rebuild. An initial guide can still be
created through ordinary evaluation. Retry, Final prerequisites, Paint and
Update export must respect a blocked guide.

`guide.inspect` returns `reconciliation`, `checkpoints`, `active`, `terminal`, `orphans`,
`review` and `incomplete`. Each row reports its instance ID, construction
kind, action, predecessor, physical count, members, readiness and warnings.
Check `current`, `assignable`, `state` and `reason` before using a row.
`reference` identifies RigidRBF or Legacy for accepted skeletal work.
`route` identifies Built, RigidRBF, Legacy or Displacement. Missing
skeletal results have empty route and reference values.
Use `guide.checkpoint.select` or `guide.checkpoint.build` with a
`checkpoint` ID obtained from inspection. Never infer an ID from an index.
The retired `guide.layer.*` commands report the replacement operations.

For a skeletal build, `contact_cache_slots=0` chooses automatic sizing. If the
skeletal worker reports an out-of-memory error for a specific guide extension,
the job can resume once from validated checkpoints with 2,097,152 slots.
Explicit nonzero slot counts remain fixed. The retry leaves preferences
unchanged. Cancellation and geometry failures do not trigger this retry.

`construction.point.create` with `guided=true`, `curve.create` with
`engine="GEODESIC"`, `guide.paint.preview`, `membrane.create` and `tissue.create` accept
`checkpoint`. A tissue inherits the concrete support of its source. Batch
peer edits in one transaction for a common displacement.
See the [two-muscle example](../examples/tissues.json).

For an existing live assignment, use `guide.move.begin` with `target`
and `checkpoint`. Wait for `guide.move.status` to reach `awaiting_place`,
then call `guide.move.place`. Wait for `review` and check `destination`, the
concrete instance being proposed. It can differ from the original request
if excluding the moving tissue changed a later skeletal checkpoint.
`destinationLabel` names the proposal, `rebuilt` indicates a new instance,
and `detaching` counts other objects that would lose support. A disappearing
output cannot be selected. Only `guide.move.commit` publishes the reviewed
assignment. Use `guide.move.cancel` to discard the preview.

For a detached assignment call `guide.orphan.preview` with a destination
`checkpoint` and a list of object IDs in `targets`. Optional `corrections`
map a source ID to a complete ordered list of world positions. Review the
returned groups. Pass the preview `token` and a list of valid group IDs in
`approved` to `guide.orphan.commit`. Use `guide.orphan.cancel` to discard
the preview. A document change invalidates the review.

For selective assembly, choose `guide_strategy="include_supports"` to include lower anatomy or `guide_strategy="map"` to import only the selected constructions. Both require a `guide_layer_map` from source checkpoint IDs to concrete destination checkpoint IDs. `destination_layer` is a shortcut for one support. Review `assembly.status` evidence before committing. A bones-only extraction can read older files containing unsupported VCPs.

The [0.4.3 authoring additions](authoring_043.md) close audit A1вЂ“A4: resolved component
reads, immutable candidate inspection, contextual choices and literal JSON arguments.
See [qualification status](tasks/authoring-fixes-043.md). The historical
[UI/authoring audit](authoring_audit_043.md) records the original gaps.

## Current editing and candidates (0.4.3)

These operations use the desktop's application services. They do not apply previews,
change authored state or request anatomy recalculation. `object.inspect` still returns
authored definitions; use `editing.inspect` for a moved Fiber's current resolved controls.

| Operation | Arguments and output |
| --- | --- |
| `editing.inspect` | `target`, `category="CURVE"`, optional `context`, `offset=0`, `limit=4096`, `expected_revision`. Returns component `key`, `reference`, `local`, `world`, `frame`, position/weight editability and reasons, provenance, topology locks and page signature. |
| `inspection.capture` | `kind`, exact `token` from a completed current preview/preparation. Returns `snapshot`, source status and layer metadata. |
| `inspection.capture.status` | `snapshot`. Historical captures remain readable; `current=false` means the live source changed or disappeared. |
| `inspection.geometry` | `snapshot`, `layer`, `buffer`, `offset=0`, `limit=4096`. Returns `values`, dtype, complete shape, transform and continuation offset. |
| `inspection.release` | `snapshot`. Releases the API-held capture, independently of an active export or viewport. |
| `inspection.export` | Existing document-report arguments remain supported. With `snapshot`, accept `path`, `images=true`, optional `view`, `wait=false`. Produces an atomic `.afinspection.zip`; numerical-only exports need no Qt. |

Categories: `CURVE`, `CONTROL` (a hook's frame), `VERTEX` (`GEOMETRY` alias), `BASE`,
`TISSUE_CONTROL`, `TISSUE_FIELD`. Tissue control context takes `part`/`side`; field context
takes `field`. Only tissue field points claim weight editability. Generated Parametric controls, driven
positions, junction followers and membership points retain their ordinary restrictions.

Pages contain 1вЂ“16,384 rows. Reuse the returned revision with `expected_revision` for editing
and choice pages; changed inputs raise an error rather than mix revisions. Snapshot geometry
is already immutable and uses the snapshot identity instead.

Candidate kinds: `curve_conversion`, `surface`, `tissue_inflation`, `mesh_replacement`,
`tissue_retarget`, `skin_fit`, `skeleton_update`, `variant_review`. Inflation previews expose
their computed rest surface. Context and unevaluated dependents are identified separately;
prepared skin appears when present. Failed/unavailable/superseded candidates cannot be captured.
One API capture is held per session; creating another replaces it.

Mesh buffers: `positions`, `corners`, `offsets`, `triangles`, `triangle_faces` (native canonical
topology). Path buffers: `samples` (11 columns), `parameters`, `positions` (first three columns).
Lengths use metres and right-handed Z-up; `frame` is a row-major local-to-world affine matrix.
No native handles are exposed.

Snapshot reports use inspection payload **schema 2**, independent of project schema 9.
`inspection.json` includes candidate/token/revisions, layer roles/status/provenance and buffer
shapes/dtypes/relative `.npy` paths. Optional `image.png`/`image.png.json` contain the isolated
render and staged layer evidence. Existing document-report inputs remain schema 1. A renderer
failure preserves the capture and previous destination for retry.

`view` accepts `mode` (`Before`, `After`, `Split`, `Overlay`), seven-value workspace `camera`,
`hidden` (layer IDs or categories `bones`, `tissues`, `construction`, `skin`), and `mirrors`
(`Both`, `Source only`, `Mirror only`). The existing comparison perspective camera shares
position, orientation and distance between sides and uses its existing 45-degree lens.
Images are optional; geometry evidence is always included. See
[the JSON example](../examples/authoring-inspection.json).

## Compatible choices and effective settings (0.4.3)

| Operation | Context |
| --- | --- |
| `assembly.mapping.targets` | `token`, `reference` key from that preparation; empty token selects a persisted unresolved reference ID for repair. |
| `assembly.mapping.properties` | Same context plus destination `target`; returns compatible typed property references. |
| `skeleton_update.mapping.targets/properties` | Same preparation context. `controls=true` selects destination-control findings from `status.controls`; otherwise use `status.mappings`. |
| `surface.options` | Supported SCP/tissue roles, mirrored identities, readiness and reasons. |
| `skin.contributor.inspect` | `owner`; authored defaults, `authored_override`, effective values, editability, FLOW availability, budget findings and revision. Creates no override. |
| `skin.fit.refit.eligibility` | Fitted-result `identity`; availability, reason and warnings from the desktop policy. |

Mapping/surface lists accept `search`, `offset`, `limit`, `expected_revision`; return `items`,
`total`, `next_offset`, `revision`. Names aid search only. Compatible kind does not establish
material correspondence: preparation still checks it and requires explicit Rebind when needed.
Eligibility queries never bypass later write validation.

## Literal `$` text in JSON requests (0.4.3)

`$result.path` still resolves earlier results. Request-level `literal_paths` contains RFC 6901
pointers into `arguments` whose subtrees bypass substitution:

```json
{"operation":"scp.empty","arguments":{"name":"$pelvis","parent":"$root"},"literal_paths":["/name"]}
```

Only `name` is literal; `parent` resolves normally. `""` marks all arguments literal; `/`
selects an empty dictionary key. Escape slashes with `~1`, tildes with `~0`; list indices
must be canonical integers. Invalid/missing paths fail before the command runs. No dictionary
shape is reserved. Direct Python commands already receive literal strings and remain unchanged.

## Spatial inspection (0.4.2)

See [workflow and limits](inspection_042.md). These operations are read-only:

| Operation | Arguments / result |
| --- | --- |
| `scp.mesh.replace.eligibility`, `tissue.source.replace.eligibility` | `target`; shared start/apply eligibility and reasons. |
| `geometry.check` | `target`, optional `stage="final"`; explicit advisory Issues request. Use `"skin"` for document skin. |
| `geometry.finding` | `identity` Issue ID; current stage/asset/frame/triangle witness. |
| `geometry.measure` | `target`, optional `stage`, `plane=[nx,ny,nz,d]`, `expected_asset`; async world extents, scale/topology and section spans. |
| `geometry.volume` | `target`, `other`, optional `stage`, `other_stage`; async qualified sample containment and inside distances. |
| `geometry.placement` | `target` inspection owner, `targets` surface references, `position`, optional `direction` and `offset`; async preview/confirmed comparison. Omit direction for nearest-point inspection. |
| `geometry.binding.options` | `target`; inspectable retained binding point identities. |
| `geometry.binding` | `target`, `point`; async explanation against the existing bound support. |
| `geometry.neighborhood` | `target`; relationship members, explanation and revision. Does not change workspace. |

Async status uses `.status` appended to measure/volume/placement/binding operations. Existing
`wait` and inspection cancellation apply; query kinds are `measurements`, `volume`, `placement`
and `binding`. Reports become stale when inputs change. `inspection.export` accepts optional
`spatial` with active `finding`, `measurements`, `placement` or `binding`, `volume`, and a
`neighborhood` target. Desktop adds section settings and its private view camera. Export
validates current evidence before freezing it.

The [skin workflow](skin_workflow.md) and `examples/skin.json` demonstrate the 0.4.0
build, fitting, independent playback and OBJ operations. Validation and release packaging
status are recorded in [the skin task](tasks/skin-040.md).

The 0.3.3 performance work adds no public commands. The
[addon functionality audit](addon_functionality_audit.md) distinguishes supported
operations from missing convenience/lifecycle operations; known migrated-assembly
limitations are in [parity findings](addon_parity_findings.md).

## Mirroring operations (0.3.5)

See the [confirmed specification](specification_035.md) and
[implementation plan](implementation_035.md). Shared operations cover source
mirror rules/inheritance, plane conflict overrides, instance/source inspection,
same-target attachment choices, removal blockers, mirrored rows, symmetric loops and
presentation. The [runtime command table and example](mirroring_035.md#shared-operations)
give concrete signatures, typed references and schema-6 storage behavior.
Mirrored properties, geometry, controls and shortcuts are read-only through every API
path. Typed surface references must distinguish the spatial instance and role; mirrored
geometry always reflects source output, without independent attachment/routing/stacking
solves. Existing independent counterparts require a separate explicit migration.

`measurement.point(entity, triangle, weights, role="", stage="")` accepts source or
instance identities and either an anatomical role or an explicit accepted tissue stage.
Witnesses remain frozen; plane/geometry changes mark them stale rather than rebinding.

## Shortcut comparison and replay (0.3.2)

`shortcut.comparison.capture(shortcut)` replaces the session-only accepted baseline.
`shortcut.comparison.inspect(refresh=False, wait=False)` reports readiness, replay
completeness and optional native geometry differences. `shortcut.comparison.clear()`
releases it without an authored edit. Capture during work is supported and labeled.

`inspection.export` adds `comparison=True` and `replay=False`. Replay explicitly includes
the complete starting project. `inspection.replay(path, output="")` validates the report
and executes supported operations in an isolated session with in-memory preferences;
it never edits the caller's document. See [archive contents, examples and limitations](shortcuts_032.md).

## Shortcuts and Parametric curves (0.3.0)

October 23 migration extensions are qualified in the
[migration record](tasks/skeleton-shortcuts-migration.md):
`curve.engine` accepts optional typed `settings` together with the engine switch in one
transaction. Parametric settings add `interpolation: "POLYLINE" | "BEZIER"` and
`bezier_resolution` (samples per segment, 1вЂ“1024). `resolution` still counts generated
knots. Retained BГ©zier modes/handle offsets preserve imported authored construction.
`curve.parametric.configure` edits these settings through the same topology policies.

Shortcut attachment policies (`policy.scope`, backsolve and descendant overrides,
`shortcut.configure` and the `policy` change of `driver.configure`) were removed in 0.5.2
(milestone 3, stage D part 4); saved policies are ignored on load. Read-only
`world_transform.volume_scale` is the signed cube root of the affine determinant,
matching Blender's SCALE_AVG driver input even with shear/reflection.

The [walkthrough and operation signatures](shortcuts_030.md) describe
implemented property discovery, shortcut exposure/configuration/editing, driving-formula
lifecycle and policies, and Parametric definitions/variables. Desktop and headless clients
share these operations and their validation.

Ordinary property operations remain below wrappers; wrapper edits alone activate their
attachment policies. Both respect shared driven-property/type/topology restrictions.
There is no manual shortcut-owner or backsolve-target parameter. Existing curve-engine,
Fiber, junction, evaluation and transaction operations share the same command catalogue.
0.3.0 writes schema 5 and reads existing 0.2.4/schema-4 projects.

## Current operations

Existing operations and the 0.2.4 profiling additions remain available. Reports
include `tissue_preparations`, `collision_pairs` and `stacking_sessions` resource
categories and cache events. Stacking storage is a conservative upper bound because
the pinned solver owns an opaque cache. Preparation uses accepted geometry; no
authoring command changes are needed. See [performance qualification](performance_024.md).

The [0.2.2 tissue contract](specification_022.md) uses the same catalogue as existing
construction operations. Ownership and acceptance are in the
[implementation plan](implementation_022.md) and [release validation](development_status.md#unified-tissues-022).

## Tissue operations

Pass an existing Anchor, Fiber or Membrane to `tissue.create(source, name?, preset?)` to create a VCP and receive its ID. Multiple Fibers cannot define a sheet.

`tissue.configure(target, changes)` edits general settings,
and `tissue.inflation(target, changes, part="main", side="a")` retains mode-specific data.
`tissue.relaxation(target, changes)` edits None/Geometric/Static PBD settings. Unsupported
combinations fail through the same capability policy in desktop and headless clients.

`tissue.preview(target, changes, part="main", side="a", reset="")` queues an owned
inflated-rest candidate without changing the document, undo history, save checkpoint or
accepted surface. Optional reset is PROFILE or CONTROL. `tissue.preview.status` returns
its token/state/settings; `tissue.preview.accept(token)` commits parameters in one undo
action using the shared inflation policy. `tissue.preview.cancel` discards it. Only a current
successful candidate can be accepted. Desktop **Preview inflation edits** renders a green,
unpickable candidate while keeping accepted geometry/picking; it shows rest inflation before
relaxation/crop/stacking. Selecting a different object cancels the desktop preview.

`tissue.constraint.add(target, mask="ALL", mode="FIXED", strength?, feather?, offset?)`
returns a region ID. Use `tissue.constraint.update(target, constraint, changes)` or
`tissue.constraint.remove(target, constraint)` to edit/remove it. Regions are source-relative
by default. `tissue.constraint.bind(target, constraint, parent, role?)` captures or explicitly
recaptures target-relative goals against accepted inflated rest geometry; it returns a job
ID. `parent` is a concrete checkpoint ID (role `GUIDE_LAYER`) or a tissue (`TISSUE_BASE` or
`TISSUE_FINAL`). Choose a current checkpoint explicitly if a previous one was retired. `tissue.constraint.unlink(target, constraint)` restores source-relative goals. Capture
and target movement preserve shared sources. Normal offsets follow the captured target
frame; changed rest topology requires explicit rebind/unlink. Contradictory exact goals
fail evaluation and retain accepted geometry. Iteration-limit solves can publish usable
output with a separate convergence warning.

`tissue.field.set(target, name, values, domain="BASE")` stores explicit normalized weights
against the accepted Base or Rest domain, including all-zero values. `INFLATION` is reserved
for normal-shell Base thickness weights; other names become custom constraint masks.
Incompatible topology changes require explicit replacement/removal of the field.
`tissue.field.remove(target, name)` requires removing its constraint references first.
`tissue.field.create(target, name, domain="BASE", value=0)` initializes a named field.
`tissue.field.assign(target, name, indices, value, topology)` assigns selected weights
through the native adapter and rejects stale material signatures. The desktop Weight fields
disclosure creates/selects/removes fields and assigns weights to selected material points.
Point colors distinguish zero, partial and full weight; generated vertex coordinates stay read-only.
Generated tissue transforms remain unavailable. Generic object deletion preserves sources.

Fiber creation binding rows accept an explicit `role`: `GUIDE_LAYER`, `TISSUE_BASE`,
or `TISSUE_FINAL`. `construction.curve.binding.set(curve, point, target, scope?, role?)` uses the same
provider policy. A guide checkpoint uses its concrete instance ID. Omitted
roles choose the provider's ordinary surface (the checkpoint or tissue final). An explicitly
unavailable role is rejected, and SCP surfaces are refused since 0.5.2. Captured material geometry
is retained through deformation and untouched endpoints are not recaptured during edits.
Desktop selectors show the role and availability. Automatic routing includes tissue final
surfaces; existing obstacle/exclusion IDs accept tissues. A base-bound Fiber retains that
explicit binding role. Failed roles are not replaced by displayed intrinsic fallback.
An inspection cutaway preserves the complete routing obstacle. An empty muscle previously saved with an authored material cut has no collider.

Adaptive exact surfaces retain material coordinates independently of their evaluated
vertex counts. Anchor frames, dense Fiber influences and tissue target-region goals
resolve on the current Base/Final surface without changing captured bindings. Offsets
and orientation are transported in the same native query. This is automatic evaluation,
not a new authoring command. Authored topology restrictions and cropped-away material
errors remain enforced. Indexed weight fields/face selections still use their explicit
topology qualification.

`curve.point.update` also accepts Boolean `stacking_fixed`
and `protected_crease` fields. Bound Fiber points are protected automatically. Surface
evaluation retains these locations in its accepted material data; tissue refinement
preserves their exact coordinates. Manual surfaces keep their previous pin snapshot
until evaluated. Protection-only edits do not recapture Fiber attachments or alter shape.
The curve inspector exposes both flags.

`tissue.stacking.configure(target, changes)` controls search distance,
clearance, smoothing radius/strength, blend distance, preservation and maximum adjustment.
`displacement` is the native discovery allowance in metres (default 0.5, range 0..1000),
not a displacement clamp. `tissue.configure(target, changes={"group": "name"})` assigns
an automatic stacking group; matching nonempty names suppress automatic comparisons.
Names are trimmed, case-sensitive and at most 256 characters; empty means independent.
Explicit pair overrides are still eligible. Policy changes invalidate affected plans/read
sets while retaining accepted intrinsic geometry. `tissue.stacking.inspect` includes group.
`tissue.stacking.relationship(target, other, side="a", other_side="a", mode="AUTO",
cover="SELF", excluded=False, regions?)` saves persistent pair intent. Modes are AUTO,
REQUESTED (must agree with geometry) and EXPLICIT (still independently validated); cover is
SELF or OTHER. Regions are `[part_identity, material_face]` pairs on the covering tissue,
captured against its accepted Base topology. Omitted existing region settings are retained.
`tissue.stacking.remove(target, other, side="a", other_side="a")` restores automatic behavior.
`tissue.stacking.inspect(target)` returns settings, intent, detected order/providers and final
status. Both surface participants opt into stacking; disabled inflation sides remain inactive.
The desktop Stacking disclosure provides searchable tissue pairs, settings and order/exclusion
editing with ordinary undo. Requested/Explicit relationships provide **Select support footprint**:
click covering faces to toggle a non-mutating draft, inspect its green outlines, then Accept or
Cancel. Empty selection explicitly uses the entire footprint. Optional `topology` on a region
assignment rejects a stale caller; unknown parts/faces and implicit cover changes are rejected.
No successful final surface is published from failed stacking.

## Construction commands

The desktop and headless clients share these operations, policies and transactions.
See the [construction walkthrough](construction_020.md) and
[release validation](development_status.md#construction-objects-020).

Attached-point operations added in 0.2.2:

| Operation | Arguments | Result |
| --- | --- | --- |
| `construction.point.create` | optional `name`, `position`, `parent`, `owner`, TRS `values`, `guided` and `checkpoint` | Returns a Point ID. Omitted position uses the workspace cursor. A guided Point starts on that checkpoint. |
| `construction.point.update` | `target`, local `position` | Ordinary Point edit; Anchors require explicit rebind. |
| `anchor.create` | Guided Point `source`, optional `name` | Returns the new Anchor ID in `object_id`. The Point continues to define its guide position. |
| `anchor.rebind` | Anchor `target` | Refreshes its capture on the checkpoint of its defining Point. |
| `construction.point.guide` | Free Point `target`, optional `checkpoint` (the active choice by default) | Moves the Point to its nearest position on the checkpoint and gives it a guide landmark. Points attached to SCP or tissue surfaces were removed in 0.5.2. |
| `membrane.create` | `loops`, `interior`, optional `name`, `checkpoint` and `clearance_mm` | Returns a direct Membrane ID. |

For a Curve attachment, a per-control `target` identifies the provider: a guide checkpoint (`GUIDE_LAYER`) or a tissue (`TISSUE_BASE`, `TISSUE_FINAL`). Automatic capture uses the selected current checkpoint. SCP surfaces are read-only for attachment since 0.5.2; routing, collisions, snapping and measurements still read them.
Generic inspection, naming, deletion and Make Independent retain their existing meanings.
Primitive `curve.point.*` operations are unrelated to construction-point lifecycle.
See the [tissue walkthrough](tissues_022.md) and [executable example](../examples/tissues.json).

| Operation | Arguments | Result |
| --- | --- | --- |
| `curve.create` | optional `name`, `points` (CurvePoint records), `parent`, anatomical `owner`, `engine`, typed `settings`, `closed`, TRS `values` | Independent curve ID; BEZIER default; POLYLINE and ROUTED supported; no SCP needed. |
| `curve.edit` | `curve`, optional `name`, `closed`, `resolution` | Shared authored edit; validates all consumers' topology locks. |
| `curve.point.update` | `curve`, `point`, point/handle/radius/tilt fields | Shared point edit using native handle behavior. |
| `object.inspect` | `target` | Typed authored construction record and consumer IDs. |
| `object.rename` | `target`, `name` | Metadata edit without geometry scheduling. |
| `object.transform` | `target`, nine TRS `values` | Ordinary local transform; rejects whole-fiber transforms. |
| `object.reparent` | `target`, optional `parent` | Preserves world placement and consumer placement. |
| `object.delete` | `target` | Blocks referenced sources; preserves ordinary children. |
| `object.delete.inspect` | `target` | Read-only shared validation and impact query; returns command/arguments and affected object IDs/names. Desktop asks for confirmation only when other objects are affected. Actual deletion revalidates current state. |
| `consumer.sampling` | `entity`, `curve`, `samples` | Consumer-owned override; null inherits primitive density (32 for surfaces). Incoming attachments lock changes. |

Primitive inspect retains resolved curve records for editing clients; project storage
holds references and separate objects. Schema 4 rejects earlier schemas, including 3. Standalone path
evaluation and explicit engine conversion, including native routing, are described below.

## Existing command catalogue

The [0.2.0 contract](specification_020.md) adds object/curve/fiber/surface/image operations
and retires direct control-surface attachment. The commands below are implemented; release
qualification is tracked in [the implementation record](tasks/020-construction.md).

The desktop and JSON clients call application/commands.py. A request has operation,
arguments (an object) and optionally id. Success responses contain ok, revision and
result; failures contain ok=false, error and revision. An ID stores the result for
later references such as "$root.entity_id". No Python expressions are evaluated.

run accepts a JSON array; serve accepts one JSON object per stdin line and returns
one response per stdout line. Native import diagnostics may appear on stderr.
serve continues scheduling between requests. Ending the process does not save.

| Operation | Arguments | Result/meaning |
| --- | --- | --- |
| import | path to a graph SCP file (.afgraph); optional parent, name | entity_id and job_id; one graph SCP per file. The file records its units and up axis. Since 0.5.2 a mesh file is refused: prepare it with New SCP from mesh (the SCP graph editor). |
| scp.empty | name; optional parent | New empty SCP ID |
| scp.wrap_root | optional name="Assembly" | New empty root ID |
| scp.rename | entity, name | Change display name |
| scp.color | entity, value="#RRGGBB" | Authored SCP colour |
| scp.transform | entity, values=[x,y,z,rx,ry,rz,sx,sy,sz] | World transform; metres and Euler degrees |
| scp.duplicate | entity; optional parent | Independent subtree copy ID |
| scp.delete | entity | Remove only this SCP and preserve children; returns the new parent/group ID, or empty string |
| scp.reparent | entity, parent | Preserve pose, change relation and capture |
| scp.attachment | entity and follow_rotation | Change/capture attachment |
| scp.recapture | entity | Queue capture from the current pose |
| scp.origin | entity | Move origin to captured anchor while preserving mesh position |
| attachments.enable | enabled | Freeze/rebind all attachments |
| update_mode | mode; optional entity | LIVE, ON_RELEASE, MANUAL; per-SCP also INHERIT |
| begin / commit / cancel | none | One editing transaction |
| undo / redo | none | Navigate authored history |
| evaluate | optional entities=[SCP IDs] | Explicit IDs request fresh construction, prerequisites and attachments. Omit IDs for a whole-project refresh that reuses current skeletal meshes, Direct Membranes and their up-to-date tissues. Pending geometry, other surfaces and attachments still evaluate. |
| tick | none | One scheduler dispatch/publication pass |
| wait | optional timeout in seconds | Drain running and queued jobs |
| job.cancel | job_id | Request cooperative cancellation |
| job.retry | job_id | Restart a retryable terminal job |
| inspect | none | Current entities, jobs, checkpoint and workspace |
| inspect.target | entity (SCP or control ID) | Read-only relationships, attachment/frame, revision, geometry and topology-lock details |
| inspect.snapshot | optional entities=[IDs] | JSON inspection with full issue coverage/freshness; no Qt initialization |
| inspection.export | path ending .afinspection.zip; optional selected="", editing=false, wait=false | Frozen current revision, image/JSON archive; returns job/path/revision/state; read-only background work |
| units.convert | value; optional source="m", target="m" | Convert length between m/cm/mm; API geometry always uses metres |
| workspace.remove | index > 0 | Remove named workspace; active removal selects whole document |
| workspace.preset | name=all/shape/surface/attachments | Apply category show/select preset |
| save | path, blocked_policy | Saved revision/path or pending jobs |
| open | path | Load the project and queue equivalent SCP startup synchronization |
| workspace.create | name, members; optional children=false | Create and activate focused workspace |
| workspace.select | index | Activate named workspace |
| workspace.update | presentation settings below | Update active workspace without an anatomical undo step |
| profile.start | optional seconds=120, memory_mib=128 | Start explicit runtime recording without an authored edit |
| profile.status | none | Recording/export state, storage, output path and collector health |
| profile.stop | optional path, wait=false | Freeze and export, or retry failed export; headless can wait for completion |

`workspace.create` accepts mixed SCP/control `members`; `children=true` expands only
SCP descendants. `workspace.update` accepts an optional `index` (default active),
`name`, `members`, `display_units` (m/cm/mm), `hidden_categories` and
`unpickable_categories` in addition to existing camera/object/overlay settings.
Categories are geometry/curves/points/handles/hooks/anchors; anchors are visual
markers. A saved view that names the `cages` category of 0.5.1 opens with that entry
dropped. The whole-document workspace cannot restrict membership. New unknown
references are rejected; references retained for undo after deletion are allowed.
See [workflow inspection](workflow_inspection.md) for archive contents and CLI usage.
Profiling operations use a session-owned runtime service, outside the document command
catalogue and save checkpoints. See [profiler report/API details](profiling.md).

Parent is required when adding to a populated document; an empty document's first SCP
is the root. The root cannot be reparented; wrap it in an empty root first. Imported
geometry is immutable, while its transform and attachment remain editable.
units is metres per source unit: 1 for metres, 0.01 for centimetres, 0.001 for millimetres.

Deleting an SCP promotes its direct children to its parent, preserving world poses and
recapturing attachment bindings. A root with children is replaced with an empty grouping
root at the former root's pose; a leaf root leaves an empty document. Referencing controls
detach at their accepted world pose, other consumers remain, and obsolete jobs cannot publish.
Deletion is one undoable operation and indirect child changes respect the full dependency
graph even outside the focused workspace. This intentionally replaces 0.1.2 subtree deletion.

Attachment settings:

- follow_rotation: boolean. A child follows its parent through a graph joint (`joint.pick`,
  `joint.reset`) or, without one, its parent's origin. The anchor modes, strategy and face and
  vertex locks left in 0.5.2 (milestone 3 stage D part 3); the root has no attachment.

Workspace settings include name, members (SCP/control IDs), focused, hidden, unpickable,
camera=[x,y,z,pitch,yaw,roll,distance], orthographic, handles, anchors and diagnostics.
Presentation camera angles are degrees. Setting a workspace does not remove entities or
relations from the document. Its outside entities are read-only for authoring commands.

save requires an explicit policy even if no calculation is running:
wait drains document-writing calculations; checkpoint saves the historical committed revision when blocked;
pending reports that saving is blocked without writing. Read-only background work does
not block commitment. A failed calculation is terminal and its failed state can be saved.

Opening still queues SCP startup synchronization. Accepted attachment poses now carry
exact input receipts (including evaluator version); matching inputs retain the saved pose
without floating-point drift or downstream invalidation. Missing/changed receipts use the
normal native evaluation. Schema-4 projects without receipts remain readable. Receipts are
derived output, not authoring parameters; use the attachment operations for rebinding.
Queued fixed-output requests may share a job ID until input capture. Explicit cancellation,
undo, read validation and checkpoint rules remain unchanged.

Use begin/update/commit for a drag-like sequence. A single editing command implicitly
creates one transaction. Manual mode needs evaluate. Do not infer calculation completion
from a returned job ID: use wait or inspect jobs. File inspection and revision-matched GPU
capture also have process-level CLI commands documented in quickstart.md.

## Measurement and camera operations

These operations use the active workspace. Measurements freeze two picked world-space
surface points; they do not calculate minimum clearance between whole meshes. Distances,
XYZ and delta coordinates are always metres in the API, regardless of display units.

| Operation | Arguments | Result/meaning |
| --- | --- | --- |
| measurement.point | entity, triangle, weights=[a,b,c] | Validated surface witness from accepted geometry: IDs/revision, barycentric coordinates, world position and frame |
| measurement.add | start, end (witness records); optional name="Distance" | Persist frozen ruler; returns ID |
| measurement.list | none | Endpoints, delta XYZ, Euclidean distance and stale status |
| measurement.remove | measurement (ID) | Remove ruler from active workspace |
| bookmark.add | name | Save current workspace camera/projection; returns ID |
| bookmark.list | none | Named cameras and IDs |
| bookmark.restore | bookmark (ID) | Restore exact camera/projection; return bookmark record |
| bookmark.rename | bookmark, name | Rename saved view |
| bookmark.remove | bookmark | Remove saved view |

Rulers become stale when their source surface or frame changes or disappears. They retain
their captured values and do not keep mesh allocations alive. Desktop picks capture the
displayed revision even while newer geometry is staging. Bookmarks preserve active edit
transactions; desktop restoration rebases the current gesture without moving geometry.
All annotations are workspace presentation, persisted outside anatomical undo. Annotation
changes are rejected while the save-wait edit lock is active. Inspection archives include
the frozen rulers, stale flags and workspace bookmarks. See the [walkthrough](workflow_inspection.md).

## Issue reporting operations


All operations use the session issue system; numerical headless use initializes no Qt.
See [component responsibilities and coverage](issues.md) and the executable
[JSON example](../examples/issues.json). Rechecking never repairs or changes undo state.

| Operation | Arguments | Result/meaning |
| --- | --- | --- |
| issues.list | optional filters={}, text="", offset=0, limit=100, include_dismissed=false | Paginated records and whole-document check coverage; maximum page size 200 |
| issues.status | none | Repository revision, issue/dismissal counts, check states, complete and clean flags |
| issues.get | identity | Finding, immutable evidence, source identity, target/related IDs, freshness |
| issues.recheck | optional provider | Request a fresh check from one/all available providers |
| issues.cancel | optional provider | Cancel queued/running diagnostic checks; retained evidence becomes stale |
| issues.dismiss | identity, optional dismissed=true | Hide current finding; false restores it |
| issues.fixes | identity | Applicable explicit repair names/labels; empty when stale or read-only |
| issues.fix | identity, name | Start registered repair; result is not proof of resolution |
| issues.repairs | none | REQUESTED/VERIFYING/DONE/FAILED/CANCELLED/UNRESOLVED records |
| issues.cancel_fix | identity | Request safe cancellation of a repair's submitted jobs |

Filters are provider, scope, target, kind, stage, severity and code. Invalid filters
are rejected. Status/coverage is global even when the returned rows are filtered.
Use `wait` to finish queued checks and repairs, then query again. A check can finish
successfully while reporting a defect. Failed checks retain earlier evidence with
`freshness=stale`; an empty filtered page is not a clean certificate. Dismissals and
check records are session state and reset on opening a document or navigating history.
Built-in providers are evaluation.v1, dependencies.v1, fiber_collisions.v1 and the direct
lifecycle producer tasks.v1. Only asynchronous detectors can be cancelled. Registration ports
for Python integrations are `session.issues.listening.register(Provider(...))`,
`session.issues.reporting.report(Issue(...))`, and `session.issues.resolution.register(Solver(...))`.

## Primitive and shared-control operations

Since 0.5.2 an SCP is a graph SCP or a grouping SCP without geometry. Imported meshes, BODY,
LOFT and SEGMENT_CHAIN SCPs and their curve and piece commands are gone; edit a
graph SCP's shape with `graph.controls.set` and the graph editor commands. IDs returned as
strings can be used as `$point` or `$hook`; nested result references also accept array
indices. See [examples/graph_scps.json](../examples/graph_scps.json) for a batch that imports
two graph SCPs, hooks a construction point and saves.

| Operation | Arguments | Result/meaning |
| --- | --- | --- |
| primitive.inspect | entity | Definition, accepted result/provenance and topology dependents |
| control.create | optional entity, name, values | New hook with no bindings; follows entity or document |
| control.transform | control, values=[x,y,z,rx,ry,rz,sx,sy,sz] | Ordinary parent-local TRS, or world TRS without a parent |
| control.follow | control; optional entity="" | Follow any eligible ordinary transform source, preserving world placement; images cannot be parents |
| control.update | control; name | Rename the hook |
| control.affected | control | Affected SCP IDs, including indirect consumers |
| control.delete | control | Remove the hook and its bindings; return deleted/affected IDs |
| hook.create | elements=[{kind, target, part}]; optional name | New standalone hook at the elements' centroid, each bound with weight 1. `kind` is CURVE (part `<point id>:point\|left\|right` of a free Curve), POINT (a free Point, no part) or GRAPH (part a graph SCP control key, such as `k4`) |
| hook.link / hook.unlink | control, elements=[...] | Bind more elements at the hook's current frame, or drop bindings |
| hook.weight | control, element={kind, target, part}, value | One binding's weight |
| hook.update | control; name, strength, enabled | Hook settings; disabling restores the authored shape |
| hook.rebind | control | Capture the hook's current frame for every binding, so it no longer moves them |
| hook.follow | control; optional entity="", part="" | Follow an object, the graph control `part` of graph SCP `entity`, or nothing, keeping the hook's world placement; following a control the hook moves (its own bone, or through a joint) is refused |

In 0.2.0 `control.attach` is retired and rejected as an unknown operation. Hooks never
have anatomical bindings. They appear in Construction; workspace inclusion follows their
anatomical associations and the objects they move, while explicit workspace membership
accepts anatomy only. Ordinary following does
not lock topology. Deleting a transform parent preserves its children's world frames.

Curve definitions contain points, name, closed, matrix, resolution and optional
start/span. Points contain position/left/right triples, AUTO/ALIGNED/FREE/VECTOR handle
modes, nonnegative radius and tilt in radians. IDs can be supplied explicitly but must
be unique across the document; omitted IDs are generated.
All coordinate matrices are row-major affine 4x4 arrays in metres; transform commands
use Euler degrees.

Removed in 0.5.2: SCP deformers and their commands (`deformer.*`, `hook.reset`,
`hook.recenter`), lattice controls (`lattice.point`, `lattice.resize`, `control.create`
with `kind=LATTICE`), Shrinkwrap (`shrinkwrap.*`), Simple Subdivision and Displace
(`modifier.*`) and SCP thickness (`thickness.update`). They are unknown operations. A
project saved with any of them is refused on open with a message naming the object.

`inspect` reports shared controls and accepted results. Result `inputs` records owner,
output port, authored revision and accepted revision; `pending` names upstream Manual
inputs with newer authored changes. Failed cycles retain previous geometry and finish
unsuccessfully, so they do not block saves indefinitely. Read `jobs` and result status
after `wait`; successful command dispatch alone does not guarantee successful calculation.

The released 0.1.x implementation used schema 2 with version-1 migration; 0.2.0/0.2.1
used schema 3. Current 0.2.2 uses **schema 4 only** and clearly rejects all earlier
formats. Native handles and undo history are never serialized.
## Reference images

Image operations use the same session command API, with no Qt dependency:

- `image.import(path, width=1, name="", parent="", owner="", values=None, axis="")` returns
  `object_id` and `job_id`. PNG/JPEG decoding and native preparation are asynchronous.
  `values` uses the existing position/rotation/scale convention, in metres/degrees.
  Optional `axis` X/Y/Z sets world-axis orientation while preserving the initial world
  position and scale, including beneath a rotated ordinary parent. Omit it to retain
  the supplied local orientation. Parenting and initial alignment share the import undo step.
- `image.replace(target, path)` replaces one assignment asynchronously. Position and
  physical width remain; height follows the new aspect ratio; landmark calibration clears.
- `image.instance(source, name="")` creates an independent placement sharing its image asset.
- `image.size(target, width)` preserves aspect ratio and clears landmark calibration.
- `image.align(target, axis)` faces world X, Y or Z while retaining position and scale.
- `image.calibrate(target, first, second, distance)` takes two normalized image UV points
  (top-left origin, each component in `[0,1]`) and a positive world distance in metres.
  Native calibration respects the complete parent/world transform and creates one undo step.
- `image.inspect(target)` returns asset identity, pixel dimensions, format, physical size
  and calibration status. Generic `object.inspect`, `object.transform`, `object.reparent`,
  `object.rename` and `object.delete` also apply. Images cannot be transform parents.
- `image.presentation(target, **settings)` updates the current workspace without anatomical
  undo or geometry work. Settings: `opacity` (0вЂ“1), `depth` (`NORMAL`, `FRONT`, `BACK`),
  `side` (`BOTH`, `FRONT`, `BACK`), `orthographic`, `perspective`, `only_axis_aligned`,
  and `pickable`. Axis-only visibility uses Blender's local-Z/view-axis tolerance and
  affects both drawing and picking without changing the image's transform.

`wait` includes image jobs. Import/replacement uses the initiating undo step; cancel/failure
never publishes a partial image. Source bytes are embedded once per unique asset in schema 4.

## First-class drawing

`curve.create` creates an editable standalone curve; no SCP is required. Its optional
placement defaults to the workspace 3D cursor. `curve.draw(points, settings)` accepts
world-space xyz or xyz/radius samples, fits asynchronously and returns `object_id` and
`job_id`. A complete accepted curve is published into the initiating undo entry.
Settings: `method` (`REFIT`, `SPLIT`, `POLYLINE`), `error` in document units,
`corner_angle` in radians, and `closed`. Fitting remains editable, with no baked-only path.

`drawing.project(rays, plane, surfaces, image, settings, interpolate)` is a Qt-free
read-only operation. Each ray is `[ox,oy,oz,dx,dy,dz,screen_x,screen_y,radius]`.
`plane` is `[px,py,pz,nx,ny,nz]`; `surfaces` lists SCPs with accepted geometry.
Projection settings: `depth` (`VIEW`, `SURFACE`, `IMAGE`), `first_plane` (0 follow,
1 view, 2 surface, 3 tangent view), `offset`, `relative`. IMAGE depth uses `image`'s
world plane. Returned xyz/radius samples can be supplied to `curve.draw`; neither
operation creates an enduring source-image/surface relationship. Surface snapshots use
accepted results; desktop drawing instead captures the exact displayed revision.

Native projection uses exact triangle queries rather than Blender's depth-buffer pixels.
The first-hit/fallback/offset policies are adapted from Blender 5.0.1. Fitting uses its
pinned curve_fit_nd implementation. Cancellation is checked around the atomic fit call;
obsolete output cannot publish. `tools/drawing_qualification.py` records this interval.

## Curve engines and optional conversion

Authored curves store typed `engine_settings`: BГ©zier (`kind`, `resolution`), exact
polyline (`kind`), or routing (`kind`, `samples`, `radius`, `accepted_steps`, `obstacle_mode`,
`obstacles`, `excluded_obstacles`).
There is no public solver generation selector. `curve.create` accepts `engine` and a
`settings` dictionary; the existing BГ©zier `curve.edit(resolution=...)` operation remains
an alias for its typed setting. Curve/Fiber consumers still share the same path contract.

`curve.engine(curve, engine)` directly selects BEZIER, POLYLINE or ROUTED as one undoable
edit. Switching to ROUTED uses the `routing_conversion_points` preference: `ENDPOINTS`
(default) or `ALL_POINTS`. Closed curves retain all points. Endpoints mode also retains
shared junctions and anatomical binding points. Other engine switches retain authored
points, handles and identities; Fiber edits use their current resolved authored points
and preserve bindings. The chosen engine defines the new path,
without resampling accepted output. Selecting the current engine is a no-op. A different
engine starts with its typed defaults (routing samples are at least the authored point
count), respects shared topology/workspace policies and follows ordinary task/update modes.
The authored selection changes immediately; pending or failed evaluation retains accepted
geometry. This is the desktop Path engine selector's command.

The separate optional preview API supports explicit resampling or point-subset conversion:

- `curve.conversion.preview(curve, engine, mode="EVALUATED", samples=64, points=None, settings={})`
  starts a read-only coordinator job. EVALUATED resamples the accepted path into editable
  vector-handle points; AUTHORED retains authored points. Routing selects AUTHORED and retains
  the preferred routing points when `points` is omitted. An explicit subset must retain open
  endpoints, anatomical bindings and junctions; an explicit empty list fails.
  Sampled conversion retains bound point identities and positions, allocating its exact
  point budget between required anchors in native work. Insufficient budgets fail explicitly.
- `curve.conversion.status()` returns the token, job, state and candidate point count/settings.
- `curve.conversion.accept(token)` validates the captured read set and shared topology locks,
  then commits one undoable edit. It preserves metadata edited after preview and retains
  accepted geometry while the converted path evaluates.
- `curve.conversion.cancel()` releases the candidate and cancels pending preview work.

Only one preview is retained. It does not alter saving, document state or undo; it is not
serialized. The desktop displays it in green and excludes it from picking. Source edits
invalidate acceptance. Routing runs through the native production solver and the existing
coordinator. `curve.engine_settings(curve, **settings)` changes
the current engine's parameters; use `curve.engine` for ordinary engine changes.
Routing defaults to `obstacle_mode="AUTO"`: every SCP geometry provider is eligible,
minus `excluded_obstacles` and automatic cycle exclusions. Fiber binding/support surfaces
remain required. Visibility and workspace do not remove obstacles. `MANUAL` uses explicit
`obstacles`; providing that field without `obstacle_mode` retains manual API intent, including
an empty list. Set AUTO explicitly to adopt automatic selection. Auto cycle exclusions
cannot hide explicit cycles. Project schemas earlier than 4 are rejected before decoding.
All eligible surface poses/results and structural scene membership are declared inputs.
New/deleted providers invalidate pending work/previews. Missing accepted inputs fail rather
than becoming empty space. Manual inputs retain accepted geometry and pending provenance;
publication triggers consumers at their workspace priority. Failed solves retain accepted paths.
The inspector keeps clearance accessible and moves sampling/iteration settings to Advanced.
Routing `samples` is a preferred total: the evaluated path may contain more points to
retain obstacle-avoiding bends and authored knots. The authored setting stays unchanged.
`object.inspect` reports the accepted geometry's actual `samples`; consumers retain
their own sampling settings and topology locks. Solver preparation preserves the same
validated layout for geometry, fixed knots and reference parameters. Growth is bounded
by the existing one-million-point native limit. Clearance and iteration caps do not
adjust automatically.

Accepted BГ©zier/polyline fibers are checked by the read-only `fiber_collisions.v1` Issues
provider. `issues.recheck` and `issues.cancel` use the ordinary advisory coordinator. A
`FIBER_COLLISION` finding identifies the fiber, intersected SCP, first offending sampled
segment, accepted path/surface assets and numerical tolerance. Segment crossings and closed
mesh containment are checked, including the closing edge. Only tiny neighborhoods around
explicit bound knots permit their expected surface contact. This is a centerline check of
the accepted sampled path, not a continuous BГ©zier proof or a physical fiber-radius test.
It never changes engines, geometry, undo history or save checkpoints. Stale captures cannot
publish current findings; failed or cancelled checks remain explicitly incomplete.
Pinned actual-addon fixtures cover cold/warm skull routes, attachment deformation and surfaces.
Recorded shared-fiber profiling includes preparation, publication and resource release; evidence
and its limits are in [release validation](development_status.md#construction-objects-020).

### Fiber creation and material attachment

`fiber.create(curve, name="Fiber")` creates an independent Fiber from a geodesic Curve on its selected guide checkpoint. A current accepted Curve returns the new Fiber ID immediately. A pending Curve returns object and job IDs. Each generated path sample retains its own triangle and material frame. Compatible pose changes move those samples. A retired checkpoint requires reviewed reassignment. Edit `clearance` with `curve.point.update` to republish the cosmetic offset. [Capture, branching and persistence](tasks/fiber-guide-attachments.md)

`construction.curve.attach(curve, bindings?)` attaches an ordinary BГ©zier, polyline or routed Curve in place. With no explicit bindings, both open endpoints or the first closed control bind to the selected current checkpoint. Each binding can specify a control point, target and surface role. A point bound to a checkpoint stores a landmark. If the checkpoint is retired, review the projection before restoring the binding. The command returns a capture job ID. Existing Hook and surface consumers continue to reference the same Curve and authored control IDs.

Use `construction.curve.binding.set`, `construction.curve.binding.remove`, `construction.curve.binding.offset` and `construction.curve.binding.scope` to edit an anatomical capture. Scope can be `CURRENT_PARENT` or `ANY_PARENT`. Both open endpoints or at least one closed control must retain a binding. `construction.curve.rebind` explicitly renews the captures. Ordinarily, motion of the provider resolves the retained binding.

## Tissue creation and inspection cropping

`tissue.create(source, preset)` applies editable defaults for `MUSCLE`, `CUSTOM`,
`CLOSED_BULK` (Anchor), `RIM` (Fiber), and `LAYER`/`POUCH` (Membrane). Incompatible
source/preset combinations fail before creation. All presets use the same TissueVCP.
`tissue.configure(..., changes={"classification": "..."})` changes only its label;
it never reapplies defaults or changes stacking. See [release validation](development_status.md#unified-tissues-022)
for numerical/visual evidence and its limits.

Tissue acceptance checks finite coordinates, canonical connectivity and newly collapsed
faces. Self-intersections within one tissue are explicitly permitted; inflation and
smoothing formulas are unchanged. Failed candidates retain the last accepted geometry
and expose the reason in Issues. `ITERATION_LIMIT` alone remains a warning for usable
output. The low-level native relaxation adapter and application share this acceptance
policy. Strict crossing diagnostics remain available separately.

`tissue.crop(target, changes)` configures a session-local cutaway of the accepted final
tissue. Pass `enabled`, muscle-local `origin` and `normal`, or `positive` to choose the
visible half. Partial updates reuse the last settings for the active target. The command
returns the corresponding world plane. Read contours with `tissue.inspect.status(kind="section")`.
Moving the plane past the muscle yields an empty contour. Disabling the cutaway restores
the complete view. Crop inspection leaves tissue, guides, routing, final skin and undo
history intact. For another stage or a world-space plane, use `tissue.inspect.section`.

Older projects retain any material trim already saved as anatomy. A fully trimmed muscle
contributes no surface to the displacement. Its other dependencies and assignment
remain intact.

`consumer.make_independent(entity=tissue_id)` copies its complete attached construction
graph once and returns the new source ID. Internal junctions and branch part identities
are remapped together; external anatomical targets and ordinary parents remain explicit.
Accepted geometry stays available, including Manual sources with pending authored edits.
The same command still accepts `entity` and `curve` for primitive/surface consumers.

## Existing curve surfaces

Creation from Curves or Fibers is retired. `surface.create`, creation previews,
`tissue.create(fibers=...)` and Muscle Paint generation reject these requests.
Existing ordinary Surfaces can still be edited.

- `surface.preview(target=existing_surface)` previews Realign.
  Read `surface.preview.status()`, then call `surface.preview.accept(token)` or
  `surface.preview.cancel()`. Source and frame changes invalidate the proposal.
- `surface.update(target, **settings)` edits `exact`, `strips`, `patch_resolution`,
  `close_across`, `flip` or `name`. Exact sampling retains evaluated corners. `strips=0`
  retains density fitted at creation/Realign; a positive count selects fixed subdivisions.
- `surface.source(target, curve, **settings)` edits per-consumer `mode`, `reverse`,
  `start`, `span` and `samples`. Transform-mode switching preserves visible placement.
- `surface.order(target, curves)` reorders every source exactly once, retaining its
  correspondence. `surface.realign(target)` asynchronously rebuilds closed direction/start
  and fitted density in one undo action. Ordinary deformation never realigns silently.
- `consumer.make_independent(entity, curve)` works for surfaces. It copies
  authored points/resources, remaps correspondence identities, and preserves accepted output.
- Generic object transforms, parenting, update modes, inspection, evaluation and deletion
  apply. Referenced source deletion is blocked; deleting the surface preserves all sources.

These commands share the desktop Construction menu and inspector policies. Accepted meshes
remain visible on pending/failed calculation; Issues expose failure and explicit recalculation.
Defaults remain inherited until explicitly overridden.

`surface.sources(target, curves)`, `surface.source.add(target, curve, index?)` and
`surface.source.remove(target, curve)` manage live sources while preserving existing settings
and correspondence. Removed sources remain in the document. For branched assemblies, remove
branches before changing main source order or membership.

`surface.branch.add(target, boundary, curves)` connects open branch curves through explicit
junctions on an outer main boundary. Roots must be ordered, interior and nonoverlapping;
closed/nested branches are rejected. `surface.branch.remove(target, branch)` preserves source
curves. Making a branched consumer independent copies its complete source/junction assembly.

### Direct branched construction

`curve.branch.create(source={curve, point}, points=[{position, ...}, ...],
name="Branch curve", owner="", engine="BEZIER", closed=false)` creates an ordinary curve
with world-space authored points. Its first position is resolved from the chosen existing
authored control, and its junction is created/reused atomically. The source must be editable
in the active workspace; native source frames and accepted Fiber inputs remain authoritative.
The operation preserves the source shape and forms one undo action. Cancellation before
submission is presentation-only. Regular `curve.create` behavior is unchanged.

`surface.grouping(curves=[...])` inspects two or more ordered curves without mutation,
returning `ambiguous`, named `curves`, and a suggested `plan` with `main` and `branches`.
Each branch describes a boundary curve and its connected curves. Grouping is read-only.

### Tissue part and side operations

`tissue.inflation(target, changes, part="main", side="a")` edits one accepted material
part and side. Inactive mode settings remain authored. First Section Profile activation
initializes from the effective amount unless explicit profile settings are supplied.
`tissue.profile.reset` and `tissue.control.reset` accept the same target/part/side keys.
`tissue.side.copy(target, source, destination, part="main", all_parts=False)` copies the
inflation and height-smoothing settings between opposite `a`/`b` sides. Each side
keeps its own painted thickness corrections. The selected part must be accepted.
`all_parts` includes current parts and preserves inactive historical parts, connectors
and construction. Shared topology/capability policies
apply. `tissue.profile.scale(target, factor, part="main", side="a")` proportionally scales
four depths through the native parameter adapter; factor is finite/nonnegative and all
results must remain within 0..10 m. Other profile settings are preserved. Both commands
use ordinary edit transactions and undo. `tissue.profile.scaled(profile, factor)` is a
read-only parameter transformation for previews; it returns owned profile values without
changing the document. The desktop Overall depth control uses this same transformation.
`tissue.connector(target, part, width, fullness)` edits one branch connector. All use
normal shared transactions and topology/capability validation.

`tissue.smoothing(target, changes, part="main", side="a")` configures `mode` (OFF/HEIGHT),
`radius`, `strength` and `maximum_change` for muscle grid inflation. Unsupported mode
combinations fail shared validation. Accepted rest diagnostics include part/side, fixed
sample count, KKT residuals and solver duration; they are separate from relaxation reports.
## Surface placement modes

Preview picking reads the original accepted surface. Confirmed surface placement uses
an in-memory exterior query mesh; buried and sealed-cavity faces and temporary closure
are not selectable. Attachments retain original source triangle/material coordinates.
Existing deformation resolves those coordinates without automatic nearest-surface rebinding.
Confirmed queries retain the original mesh when native qualification proves that its
topology, exposure, orientation and material correspondence already satisfy these rules.
Otherwise the existing Boolean cleanup runs. This is automatic and lazy for the requested
source/backing revision; no command, project setting or authored geometry changes.

`drawing.project` accepts `mode="PREVIEW"` (default) or `"CONFIRMED"` and role-aware
surface references. This explicit numerical query is synchronous. Desktop gestures use
coordinator jobs instead: `surface.snap.curves`, `surface.snap.points`, and
`cursor.place.surface`. `curve.create`, `curve.branch.create`, and `curve.draw` may carry
owned `projection={targets, queries}` intent; each query row is ray origin XYZ, direction
XYZ, offset, and hit flag. Unsnapped samples remain unchanged. Completed confirmation is
part of the initiating undo step; a newer authored curve edit supersedes pending placement.

## Application preferences (0.2.3)

`preferences.get` returns `routing_backend`, `routing_conversion_points`, `fiber_propagation`,
`autosave_enabled`, `autosave_minutes`, `autosave_max_files`, `path`, and any loading `error`.
`autosave_max_files` is a positive integer and defaults to 10 total recovery files.
`preferences.set` accepts `routing_backend: "CUSTOM" | "PIQP"` and
`routing_conversion_points: "ENDPOINTS" | "ALL_POINTS"`, and
`fiber_propagation: "SMOOTH_SHAPE" | "LOCAL_SURFACE"`, and returns updated state
after persistence. These are runtime operations: no document revision, undo entry,
recalculation or checkpoint change. The choice applies at future dispatch, including
routed Fibers and conversion previews. Running jobs and accepted results remain unchanged.
`evaluate` explicitly requests fresh calculations.

From 0.3.7, `preferences.set` also accepts `autosave_enabled` (boolean, default true)
and `autosave_minutes` (integer 1вЂ“1440, default 5). The desktop hosts the periodic
recovery service; headless scripts can configure the preference but do not implicitly
start a timer. The Qt-independent application Autosave service shares the coordinator,
committed checkpoints and cancellable atomic storage. It neither invokes manual Save
nor mutates document/undo state. See [project continuity](usability_037.md) for retention,
recovery opening, recent projects and file locations.

Fiber propagation defaults to `SMOOTH_SHAPE` (Smooth Shape Preservation), including when
older preferences omit the setting. `LOCAL_SURFACE` (Local Surface Following) retains
the original dense surface-frame transport. Both preserve anatomical bindings and are
independent of the selected curve engine. Smooth propagation does not promise obstacle
clearance. Selection neither recomputes existing results nor modifies saved projects;
queued calculations use the choice at dispatch. Inspection/replay retains the captured choice.

The conversion-point preference applies only to future switches into ROUTED and optional
conversion previews without an explicit point list. It does not change existing ROUTED
curves, ordinary recalculation, or jobs already requested. Closed curves keep all points.
Mandatory junctions and anatomical bindings are preserved. Removing optional points updates
consumer material stations for the retained identities in the same undo transaction;
incoming attachments continue to enforce topology locks. Existing preferences files without
this field default to `ENDPOINTS` without changing the solver choice.

```json
[
  {"operation":"preferences.get"},
  {"operation":"preferences.set","arguments":{"routing_backend":"PIQP"}}
]
```

Use `ANTHROFORGE_PREFERENCES_PATH` for isolated automation, or inject
`Session(preferences=PreferenceStore())` for an in-memory embedded session. The CLI
loads the same user preferences as desktop without Qt. See [the contract](specification_023.md).

## Read-only tissue inspection (0.2.3)

Desktop: select a tissue and open **Inspect tissue**. Choose the displayed accepted stage,
an optional reference, and **Overlay** or **Displacement**. **Explain a surface point**
arms one-click inspection; **Check geometry** runs detailed advisory checks on demand.
Selecting a spatial finding frames and outlines its triangles. Dashed yellow x-ray guides
remain visible through occluders. These actions do not edit anatomy or create undo entries.

| Operation | Arguments and result |
| --- | --- |
| `tissue.inspect.stages` | `target`; available base/rest/intrinsic/final resources, accepted result provenance and frames. Point/curve bases retain their native presentation. |
| `tissue.inspect.compare` | `target`, `stage`, `reference`; starts a read-only background comparison. Surface stages must share material correspondence. |
| `tissue.inspect.point` | `target`, `stage`, `triangle`, `weights` (three barycentric weights); optional `expected_asset` rejects a stale displayed pick. Starts background point/constraint inspection. |
| `tissue.inspect.status` | `kind: "comparison" \| "point" \| "stacking" \| "paint" \| "section"`; lifecycle state, job, error and report. |
| `tissue.inspect.cancel` | Optional `kind`; cancels inspection and releases its retained result. |
| `tissue.inspect.check` | `target`, optional `stage="final"`; enqueues `tissue_geometry.v1` for this stage only. Read results with `issues.query`. |

Comparison statistics are vertex-weighted world-space displacement magnitudes in metres,
using canonical identities or retained material coordinates, never nearest-surface matching.
Blue в†’ yellow в†’ red spans zero to the report maximum; it is not an absolute shared color scale.
When comparing against a base, display the inflated stage and select the base as reference:
one base sample can have several inflated sides, so reverse matching would be ambiguous.
Different accepted construction revisions fail explicitly. Desktop displacement refreshes
after new accepted geometry; headless clients explicitly request another comparison.

Point reports include local position, material source position, delta, normal, part/side,
source boundary/seam contributions, retained zero-height rest samples, structural backing,
and native evaluated region core/feather/strength/target-reference information. Constraints
come from the settings of the accepted stage, not pending authored edits. This explains
constraint inputs, not an inverse decomposition of solver forces. Source navigation describes
current construction relationships; it is not historical evidence of each source's influence.

Geometry checks detect degenerate triangles and transverse self/other-surface crossings,
with original triangle IDs, assets, accepted/document revisions, world frames and bounds.
Self pairs sharing a vertex and touching/coplanar contact are excluded. Containment and
penetration depth are not measured. Checks stop at 512 findings and report truncation.
**Self-intersections remain allowed.** Checks never repair or replace accepted geometry.
Changed inputs mark evidence stale; no expensive automatic rerun occurs. "No findings"
applies only to the stated checks/revision, not to a general collision-free certificate.

`inspection.export` additionally accepts `tissue={stage,reference,mode,finding?}` with a
selected tissue. It freezes the stage view, a current point explanation and optional current
Issue identity, then renders that exact document snapshot in the isolated renderer. The
`.afinspection.zip` includes matching `image.png` and `inspection.json`. Native handles and
comparison buffers are temporary presentation resources, excluded from project files.

### Stacking, painting, sections and route evidence

| Operation | Arguments and result |
| --- | --- |
| `tissue.inspect.stacking` | `target`, `other`, optional `side="a"`, `other_side="a"`; production support polygons/lines, active support, accepted order, assets and frames. Rejects pending plans. |
| `tissue.inspect.paint` | `target`, `name`, `stage`, `view`, `samples`, `brush`; optional displayed `expected_asset` and `obstacles=[{asset,frame}]`. Starts a read-only colored field preview; its completed job token can commit the computed field. |
| `tissue.field.paint.commit` | `job`; commits a current completed paint preview as one undo action. Stale/cancelled tokens are rejected. |
| `tissue.inspect.section` | `target`, `stage`, optional `reference`, world `plane=[nx,ny,nz,d]`; optionally explicit displayed `surfaces=[{owner,stage,asset,frame}]`. Returns bounded contours and truncation/coplanar counts. |
| `curve.inspect.route` | `target`, optional `cold=false`; separate diagnostic calculation with current dispatched preferences. Does not publish geometry. `cold=true` bypasses warm continuation to include planning. |
| `curve.inspect.status` | No arguments; state/job/error/report for the route diagnostic. A completed diagnostic can describe a failed route: inspect `report.success` and `report.error`. |
| `curve.inspect.cancel` | Cancels/releases route diagnostics. |

Paint `view` is camera origin/right/up/forward (XYZ each), pixels per unit at depth one,
and perspective flag. Samples are a screen-space XY polyline centered on the viewport,
Y upward. `brush=[radius_px,weight,strength,falloff_power,paint_through]`; weights/strength
are 0вЂ“1. The default desktop brush affects visible samples; Paint Through is explicit.
Base fields map through thickness; Rest fields retain their own material domain. Stroke
coverage is based on the entire polyline and starting weights, not pointer event count.

Constraint point reports additionally contain world-space `goal`, `actual`, `residual`,
and `goal_basis` for influencing regions. Source-relative goals use accepted rest data;
target-relative goals resolve the retained binding against **current accepted targets**.
They are not historical solver-force evidence. Unavailable goals report `goal_error`.

Section planes keep `nВ·p+d >= 0`; no anatomical geometry is capped or replaced. Desktop
section scope defaults to the selected tissue and comparison stages, with an explicit
surrounding-geometry switch. Picking skips discarded intersections and returns original
triangle IDs/material locations from the same displayed mesh.

Route records identify Reference, Planner, Solver seed, Solver trial and Final, plus span,
attempt, trial, accepted iteration count and termination. Coordinates are world metres.
Contacts contain edge/collider/face/feature/contained/limiting/factor/gap, path XYZ,
surface XYZ and normal XYZ. Limits are 128 complete path records, 131072 points and 4096
contacts. `omitted` reports overflow; a final record may be unavailable when the limit is
reached. The desktop displays at most 8192 points/512 contacts per selected record and
labels that additional viewport limit. A missing planner stage during warm continuation
is expected. Diagnostic capture is not performed during ordinary solves.

`inspection.export` accepts `route={index,showContacts}` for a selected routed curve/Fiber;
the frozen report includes the captured trace and restores its selected step without
rerouting. Tissue exports also preserve current stacking/paint evidence and optional
`tissue.section={enabled,target,axis,position,flip,cut,wholeScene}` presentation.
Camera persistence does not invalidate these geometry diagnostics. Authored/accepted scene
changes invalidate their conservative input signatures. API callers supply visible occluders
for visible-only painting; the desktop captures them from the displayed scene automatically.

`evaluate` splits attachment work across intervening
geometry dependencies so complete assemblies do not wait on their own batched poses.
The returned ID identifies the final submitted pose batch; use `wait` to await all work.


### Retained material correspondence for authored open lofts

`surface.correspondence(target, mapping, across)` installs explicit correspondence
for an open ordinary or branched Surface or Membrane. `mapping` maps each source curve ID to
ordered `[point_id, station]` pairs, including both endpoints. Stations are finite,
strictly increasing and start at zero; their final value is normalized by the native
adapter. For ordinary lofts, `across` supplies one retained insertion count per
adjacent curve pair. For branches use `across=[]`: connector sampling retains its
existing shared-seam rules, while main and branch curves use their authored stations.
This operation is useful when reproducing an authored material loft whose sections
must not move with changing curve arclength. It uses normal topology locks, undo,
dependency evaluation and resource ownership. It does not import a Blender file.

Stable point IDs survive deformation, persistence and Make Independent. Native
sampling interpolates additional evaluated points without dropping corners. Removing
a referenced station fails explicitly and retains the previous result. **Realign**
resets this explicit mapping. Closed curves, partial source ranges and uniform sampling
require resetting correspondence first; there is no silent
replacement with another interpretation. Default loft authoring is unchanged.
Adding a branch to an already mapped ordinary loft still requires explicit Realign;
configure the complete assembly's correspondence after establishing its junctions.
## Shortcut inspection (0.3.1)

Read-only `shortcut.effects`, `shortcut.formulas` and `shortcut.progress` expose influence,
captured numerical evidence and downstream readiness without edits
(`shortcut.attachment_policy` was removed in 0.5.2). See [operation signatures and walkthrough](shortcuts_031.md).

## Audited authoring workflows (0.3.6): Fiber deformation supports

`construction.curve.supports.inspect(curve)` returns authored policy, accepted captures and eligible
surface references without editing. `construction.curve.supports.configure(curve, policy)` sets
`automatic` (default true), `included` and `excluded` reference arrays. Each reference
contains target identity, role and optional mirror instance. These are deformation supports,
not routing obstacles.
Required pin targets cannot be excluded. Reconfiguration retains current shape and
captures new fields through the coordinator with normal cancellation/undo semantics.
Schema 6 persists policy; schemas 4/5 load with existing automatic behavior and retain
accepted results. The preserved 0.3.4 implementation is delivered as
[0.3.6](workflows_036.md), with current package qualification tracked there.

`construction.curve.rebind(curve)` recaptures all bound points at current resolved positions on
their existing target roles, as one undo action. It does not silently choose new parents.
`construction.curve.binding.offset(curve, point, value)` sets signed normal distance in metres on
the retained material pin. Native worker evaluation updates controls and handles; the
point retains its surface reference. Manual-mode pending edits survive save/open.
Bulk repair uses the explicit Issues operations below.

`construction.curve.pins.check(curves=None)` requests on-demand read-only Issues checks. Query
`issues.list` with provider `fiber_pins.v1` for proposed per-pin repairs.
`construction.curve.pins.repair(identities=[issue IDs])` explicitly approves selected proposals,
validates all sources, and applies one transaction. Stale proposals must be rescanned.
The existing Issues repair lifecycle verifies results after dependent publication.

`curve.reroute(curve)` requests an authoritative cold routed calculation without
changing authored settings. It preserves accepted geometry until successful publication.
ROUTED `use_warm_start` defaults true; disabling it makes subsequent calculations cold.
This applies equally to curves and Fibers; route inspection remains read-only.

`surface.source_ids(target)` returns all source Curve/Fiber identities in stored
consumer order, including branch sources. Desktop Select all source curves replaces
object selection as one batch without editing construction or entering multi-curve
component editing. Invalid batch identities leave selection unchanged.

ROUTED `curve.engine_settings(curve, **settings)` includes nonnegative `length_weight`
(default .9) and integer `checkpoint_steps` (1вЂ“1000, default 1). The latter sets native
trial steps between checkpoints; `accepted_steps` still caps accepted solver updates.
Neither disables collision validation. Inspection records every trial independently.

`scp.mesh.replace.assess(target, path)` takes a new graph SCP file (.afgraph) for a graph SCP
and prepares a native candidate without editing the document. Inspect
`scp.mesh.replace.status()` for token/state/changes; `scp.mesh.replace.apply(token,
approved=[change keys])` requires every listed approval. `scp.mesh.replace.cancel()` releases
the candidate. The file records its units and axis. Reliable material references remain;
incompatible indexed data and required recaptures are explicit. Missing approval or a stale
assessment leaves the document intact.
Changing the mirror plane expires the old review. A new assessment reads the current
plane and its geometry inputs. A downstream skeletal guide can finish rebuilding while
that assessment remains ready.

`tissue.source.options(target)` lists attached construction. The matching
`tissue.source.replace.assess(target, source)`, `.status()`, `.apply(token, approved=[])`
and `.cancel()` workflow supports Anchor/Fiber/Membrane source changes. Reviews identify
incompatible evaluator/settings/fields/masks, cropping, relationships and recaptures.
Unavailable Base/Final roles reject actionably; no role is substituted. A successful
candidate installs prepared tissue stages together without recomputing those same stages;
consumers update normally. Old source objects remain. Application is one undo action.

`tissue.preset.apply(target, preset)` resets inflation, relaxation and preset-owned
constraints on an existing compatible tissue. It preserves classification, source,
custom fields/regions/constraints, cropping, smoothing and stacking intent. Conflicts
or an incompatible field layout require explicit resolution, without silent discard.


### Skin contributor authoring (0.4.0)

Physical draft/deformation sources are SCP/VCP surfaces, including reflected instances.
Fiber paths remain available to topology guidance; missing tissue geometry never causes
fallback to its construction. See [the specification](specification_040.md).

`skin.contributor.configure(owner, values)` edits eligible SCP topology density, SCP or
point-tissue `build_mode`, child-SCP `limb`, or Fiber `flow`. Build modes are `INHERIT`,
`FOLLOW` and `FILL`. `INHERIT` means the independent Follow geometry default for point
tissue; SCPs inherit through their structural tree. Fill is persisted but requires explicit
compartment inputs before building. Limb attachment settings are unavailable to tissues.
Surface-based tissues retain displacement processing and do not accept enclosure modes.
Legacy FIELD gap and collagen authoring operations are retired.

`skin.contributor.inspect(owner).draft` returns shared `choices`, `configurable`, `phase`,
effective mode/source and limb context. Desktop controls consume these choices directly.
Point tissues retain their true identity while using enclosure; surface tissues use
displacement. FLOW changes invalidate topology inputs without changing envelope capture.
See [construction strategies](tasks/skin-source-strategies.md).

Selected-source Skin controls also expose SCP subtree quad budgets and open-Fiber FLOW
guide selection. Closed Fibers use the loop-guide workflow, not the open FLOW flag.
Nested budget conflicts are shown without preventing users from editing their settings;
topology generation must validate the complete budget tree before dispatch.

SkinStatusProvider exposes
operation-specific eligibility, blocking reasons, warnings and assessed skin/reference
revisions through `skin.status`. Desktop subscriptions and headless operations share these policies.
Unapplied build settings allow fitting with a warning when the existing reference is
usable; missing skin or incompatible material/vertex identities prevents fitting. Every
sample must still validate. No status read initiates computation or edits document state.
`skin.reference.build` retains accepted topology and prepares its tetrahedral proxy from
the Decimate-reduced draft envelope (topology fallback only when no draft exists); `skin.evaluate`
updates positions while preserving connectivity and the reference's captured tissue choice.
`preferences.set(skin_tissue_surface="FINISHED" | "INFLATED_REST")` affects new references;
finished/cropped is the default and both sides contribute. Main `skin.build` includes reference
preparation. Failed replacement retains old output and pending new topology for retry.
Wider status-provider migration remains future work, outside 0.4.1.

`skin.fit(shortcut, settings)` queues isolated sampling and publishes one independent
result with coherent undo. Settings require `minimum`/`maximum`; optional `bones=4`,
`samples=9`, `smoothing=1.0` retain addon defaults. Samples must be odd, 5вЂ“33; bones 1вЂ“64.
Public strategy is `SCALE_AWARE`; `skin.fit.authoring` additionally permits `SINGLE_ACTIVE`.
`skin.fit.eligibility(identity)` returns the shared scalar/readiness assessment.
`skin.fit.inspect(identity)` includes source provenance, stale state and per-sample errors,
plus `report.active_bones` and `report.moving_validation_p95` (percent of model height).
`skin.fit.preview(identity,value)`, `.preview.status()` and `.preview.cancel()` use stored
linear TRS channels without evaluating anatomy, modifying history or blocking saving.
`skin.fit.remove(identity)` removes the independent result through normal undo.

`skin.export(path, policy, wait=False)` exports final skin only. Policy is required:
`accepted` captures the current accepted skin; `update` evaluates a frozen input revision
and updates/rebuilds skin in an isolated session; `cancel` writes nothing. Only OBJ is
currently supported, with canonical metres/application axes and original polygons/quads.
Atomic replacement protects an existing destination on error/cancellation. No original
anatomy, debug objects, bones or weights are included. A missing final skin blocks export.
The result identifies job, path, captured revision and state. See the skin task for
qualification evidence, remesher quality warnings and offscreen acceptance limits.

`skin.envelope.reset()` resets the six draft fields in one undo transaction, preserving
per-source policies and all other settings. `skin.report()` is a read-only query returning
accepted envelope/topology/final revisions and their retained reports. Reports include
solver/contact diagnostics, bounded intersection witnesses, sampled clearance and achieved
exclusive-region budgets. Unavailable checks are explicit; these findings do not repair
or reject output. The query neither schedules work nor mutates document state.

### Cross-project anatomy assembly (0.4.2)

See [workflow and relationship contract](assembly_042.md). These operations work without Qt;
preparation and numerical rebinding use the existing task coordinator.

| Operation | Arguments and result |
| --- | --- |
| `assembly.inspect` | `path`; returns a `source` token and loading state. `wait`/`assembly.status` expose saved inventory. Never opens/adopts the source. |
| `assembly.prepare` | `source`, `selected` IDs, optional `parent`, `include_attached_tissues`, `rebind_roots`, `mappings`; returns a preparation `token`. |
| `assembly.status` | Source/preparation states, selection reasons, grouped mappings, blocking findings, unresolved count and original/proposed attachment evidence. |
| `assembly.cancel` | Releases/cancels preparation without changing the document. |
| `assembly.import` | `token`; commits a ready current candidate in one undo action. Returns `identities`, `provenance`, unresolved-reference `issues` and affected job IDs. Finish any existing gesture first. |
| `assembly.references` | Persisted declarations, resolution targets, source identities, roles/properties and affected consumers. |
| `assembly.resolve` | `mappings` keyed by unresolved reference IDs; prepares repair. Commit its returned token through `assembly.import`. Source file is unnecessary. |

Mappings use the grouped reference `key` returned by status; a source entity ID applies the
same choice to all its groups. `action: map` takes `target`, optional mirror-rule `instance`,
optional explicit numerical `property`, and `rebind: true` when desired. `include` expands the
source graph; `later` retains a declared missing reference; `detach` applies only to ordinary
parenting/following and preserves world placement. A string mapping is shorthand for `map`.
Separate groups allow distinct property/role choices. Numerical types, dimensions and component
counts must match. Mapped external formulas remain disabled until explicitly enabled; normal
one-writer and edit restrictions still apply.

Headless sequence: inspect в†’ wait в†’ prepare в†’ wait в†’ import. `ready` stays false while a required
placement/material decision blocks commit. Mapping edits create new candidates; stale tokens
or destination reads cannot publish. Saved source output for missing/changed inputs is noncurrent.
Manual remains Manual. Saving emits schema 9 with required assets and provenance, excluding source
skin/fits, workspaces and cameras. Readers retain schema-4вЂ“8 support. Reconstruction metadata for
selected anatomy is copied; include saved alternatives explicitly with `variants=[variant_id]`.

### Whole-skeleton updates (0.4.2)

See [replacement and review contract](skeleton_update_042.md). These operations are Qt-free
and share the desktop policies. Source packages are pinned and never adopted as the document.

| Operation | Arguments and result |
| --- | --- |
| `skeleton_update.inspect` | `path`; returns loading state/source token. Status exposes one-to-one identity/provenance suggestions; ambiguous matches remain empty. |
| `skeleton_update.prepare` | `source`, `matches` (sourceв†’destination IDs or source/target rows), optional choices below. Returns a new preparation token/job. |
| `skeleton_update.status` | Optional `wait=False`, `timeout=300`; inventory, readiness, changes, required sources, mapping/property findings, comparison rows, anchor evidence and skin impact. |
| `skeleton_update.cancel` | Cancel/release the source and candidate; live document/history remain unchanged. |
| `skeleton_update.apply` | `token`, `approved` (exact current acknowledgment keys); atomically adopts authored records and prepared outputs with one undo action. Returns identity mapping and affected owners. |

Preparation choices: `additions` maps explicitly added source bones to destination parents;
`mappings` uses assembly's include/map/detach policies for external construction dependencies.
Required relationships cannot be left unresolved. `property_mappings` maps the reported
property key to an explicit numerical reference. `disable_formulas`, `use_formula_values` and
`remove_shortcuts` contain IDs; no writer is disabled implicitly. `clear_locks` maps bone IDs
to `true`; `rebind` maps reported `rebind:<owner>:<target>` keys to `true`.

`placements` maps owner IDs and bound point IDs to `{position:[x,y,z], target, role, instance}`
using world metres. Corrections keep the target/role and use existing confirmed capture in
the replacement geometry's old frame. Shared-junction follower corrections route to their
designated source; conflicting goals are rejected. `preview_skin=True` uses an existing
compatible final-skin reference, never regenerating topology. `geometry_checks` lists IDs
for existing advisory checks. Changed choices cancel obsolete preparation automatically.

After `status(wait=True)`, review blocking findings and current acknowledgments before Apply.
`ready` means no blocking construction/relationship errors; it does not imply acknowledgments
have been supplied. Unrelated destination edits can survive; changed reads require preparation
again. Manual update modes remain unchanged. Retained failures remain explicit failed outputs
with Issues. Saving uses ordinary records in schema 9; source deletion does not break the result.

### Persistent reconstruction (0.4.2)

See [workflow, ownership and limits](reconstruction_042.md). Operations below are shared by
desktop and Qt-free callers. Names never substitute for object or material identities.

| Operation | Arguments and behavior |
| --- | --- |
| `variant.create` | `subjects=[anatomy_id]`, optional `name`, `enter=True`; copy required editable construction and pin external supports. Return the variant record. |
| `variant.enter` / `variant.leave` | `variant` for enter; switch the editing context without adopting it into accepted anatomy. Finish a gesture/save first. |
| `variant.inspect` | Optional `variant`; active ID, saved alternatives, checkpoint and support freshness. |
| `variant.checkpoint` / `variant.fork` | Checkpoint the active variant with optional `name`; fork takes `variant`, optional `name`, `enter=True`. Checkpoints are read-only. |
| `variant.rename` / `variant.remove` | `variant`, and `name` for rename; removal respects retained references. |
| `variant.review.prepare` | `variant`, `mode="promote"` or `"refresh"`; optional explicit conflict/binding choices below. Returns token/job. |
| `variant.review.status` / `.cancel` | Status accepts `wait=False`, `timeout=300`; changes, blocking findings, skin impact, geometry/anchor evidence. Cancel releases preparation. |
| `variant.review.apply` | Current `token`, optional `approved=[finding_id]`; revalidate and atomically adopt the reviewed candidate. Returns promotion/checkpoint or refresh identity. |
| `catalogue.type.create` / `.update` / `.remove` | Create: `name`, optional `category`, `aliases`, `description`; update: `type_id`, `changes`; remove: `type_id`. |
| `catalogue.assign` / `.assign_many` | `target` or `targets`, `type_id`, optional `side`, `label` (single only), `variant`. Empty type removes assignment. |
| `catalogue.collection.set` / `.remove` | `name`, `members` (anatomy/region IDs), optional `collection`; remove with `id`. |
| `catalogue.region.set` / `.inspect` / `.remove` | Set: `target`, `name`, `triangles`, optional `role` (`SCP_GEOMETRY` by default, `GUIDE_LAYER` with a layer id, or a tissue role), `variant`, existing `region` to redefine. A graph edit that changes an SCP's topology lists its regions for approval; inspection reports any region whose surface topology changed. Inspect: `region`; remove: `id`. Retains source/domain proof, no nearest remapping. |
| `catalogue.inspect` | Project types, assignments, collections and retained region definitions. Use region.inspect for current availability. |
| `review.set` | `subject`, `dimension`; optional `variant`, `stage`, `region`, `decision`, `reviewer`, `comment`, `evidence=[id]`. Appends history. A nonpending decision requires reviewer. |
| `review.inspect` | Optional `subject`, `variant`; decisions and independent `CURRENT`, `OUTDATED` or `UNAVAILABLE` freshness. |
| `reconstruction.queue.add` | `subject`, optional `type_id`, `variant`, `next_action`; returns work ID. |
| `reconstruction.queue.claim` | `owner`, optional `work`, `takeover=False`; without work claims next eligible item. Type ownership prevents another owner claiming an instance. |
| `reconstruction.queue.update` | `work`, `owner`, `status`; optional `next_action`, `blocker`, `approach`, `checkpoint`. Status: TODO/ACTIVE/PAUSED/BLOCKED/COMPLETE; blocked requires explanation. |
| `reconstruction.queue.inspect` | Retained owner/status/resume metadata; does not execute anatomy work. |
| `reconstruction.stage.import_mesh` | `subject`, `stage="ORIGINAL"` or `"TRANSFERRED"`, `path`, `units`; optional `y_up`, `frame`, `variant`, `name`. Returns stage ID and authored job. |
| `reconstruction.stage.import_project` | Same stage/subject fields, `path`, `source_entity`, optional `role="final"`; copies a saved mesh stage without recalculation. Saved frame plus optional placement is preserved. |
| `reconstruction.stage.inspect` / `.remove` | Optional `subject` for inspect; `stage` for remove. Referenced review history protects deletion. |
| `reconstruction.evidence.import_file` | `path`; embeds PNG/JPEG, `.afinspection.zip` or `.afprofile.zip` with digest/media type, returning ID/job. Wait before using it in a review. |
| `reconstruction.compare.options` | `subject`; available accepted/variant/reference stages, with names and IDs. |
| `reconstruction.compare.start` | `subject`, `before` and `after` (`stage`, optional `variant`), optional `plane=[nx,ny,nz,offset]`; freeze owned resources and compute evidence. |
| `reconstruction.compare.status` / `.cancel` | Status supports `wait`/`timeout`; frozen revision/provenance and available distance/section evidence. |
| `reconstruction.compare.export` | `path`, six-value `camera=[x,y,z,pitch,yaw,distance]`, optional image/export settings; `wait=True` waits for a self-contained `.afinspection.zip`. The caller remains Qt-free. |

Review dimensions are ANATOMY, ROUTE_COLLISION, ATTACHMENT, STACKING, PERSISTENCE and DISPLAY.
Decisions are PENDING, APPROVED, REJECTED and NOT_APPLICABLE. They never alter calculation
acceptance. Region or input changes make old evidence noncurrent without erasing the decision.
Reference import and comparison return jobs; use `wait` or their status operations before
reading results. Comparison mesh metrics and mesh section contours do not imply a material
mapping for point/path views.

Promotion options use the shared replacement review policies: `choices={record_id: "VARIANT"}`
or `"ACCEPTED"` selects a conflicting record; `rebind={finding_id: true}` requests explicit
rebinding; `placements={owner_id: {point_id: goal}}` supplies surface corrections through the
same goal contract as skeleton updates; `preview_skin` requests compatible final-skin evaluation.
Read the returned
finding IDs and compatibility reasons before applying. Required failures block; acknowledged
dependent failures retain accepted geometry and Issues. See tests/test_variant_review.py and
tests/test_variant_lifecycle.py for executable lifecycle examples.


## Painting System

Use the shared [painting operations and lifecycle](painting_system.md) for tissue-weight
and collagen strokes. `painting.finish` commits automatically through the coordinator;
`Session.wait()` completes it without Qt. `painting.preview` / `painting.commit` support
explicit read-only preparation. Legacy paint inspection/job-commit commands remain valid.

## Automatic skin targets

Desktop and headless clients use the same saved mode and coordinator lifecycle:

| Operation | Behavior |
| --- | --- |
| `skin.update_mode`, `mode="DRAFT"` or `"FINAL"` | One undoable target switch. Draft updates after committed anatomy edits; Final hands off through current Draft and then preserves compatible topology. |
| `skin.status` | Read-only `pipeline` state: mode, phase, stage, reason, readiness conditions, `can_retry` and label. Polling does not submit work. |
| `skin.retry` | Retry ordinary work using its captured configuration. A failed Full rebuild requires another explicit checkpoint request. |
| `skin.build` | Select Final and explicitly build the full pipeline in one undo action. |
| `skin.configure`, `section="draft_settings"`, `values={"backend":"AVBD"}` | AVBD is the active default. Builder parameter edits stay pending until successfully applied; legacy FIELD selection is no longer authorable. |
| `skin.configure`, `section="draft_settings"`, `values={"root_vertices":802}` with AVBD selected | Sets the initial root sampling target (integer 4вЂ“500000, default 402). Apply to an existing guide with `guide.checkpoint.build` on its first skeletal checkpoint, then `wait`. It affects only the first envelope; later SCP/VCP stages can increase the mesh count. |
| `guide.configure`, `values={"patch_remesh_density":1.25}` | Project-wide starting vertex multiplier for added Follow Geometry and limb patches. Default 1.0, positive finite number. Rebuild the skeletal guide to apply. |
| `skin.contributor.configure`, `owner=<SCP source id>`, `values={"patch_remesh_density":2.0}` | Use this absolute multiplier for the SCP and its mirror instances. Pass `null` to inherit the project setting. Inspect authored and resolved values with `skin.contributor.inspect`. Earlier unaffected stage checkpoints remain reusable. |
| `skin.configure`, `section="topology_settings"`, `values={"target_quads":8100}` | Sets the document's quad topology target, independently of Draft initialization. Subtree reservations draw from this total or their nearest explicit ancestor budget. |

Automatic edits use the last applied builder configuration. Automatic Draft jobs reject
user cancellation through `job.cancel`; internal invalidation still rejects obsolete results.
Final follows project Live/On Release/Manual policy. Explicit evaluation can force a Manual
update. Required producer outputs must be ready; a Manual prerequisite is not silently forced.
Use `wait` to await admitted work, and inspect pipeline readiness for blocked prerequisites.

Save/open accept `.anthroforge` and `.anthroforgex`. Guide versions 26 and 27
retain the target and pending and applied configurations. Extended files
also retain drawing instances and durable AVBD checkpoints. Opening starts no calculations. See [the skin workflow](skin_workflow.md) for
builder/runtime requirements, parameter isolation and failure behavior.
