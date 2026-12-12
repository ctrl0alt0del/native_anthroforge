# Combined Qhull passes for the skeletal guide

**Implementation target 0.5.3 · 12 December 2026 · baseline `main` at `41a5e045`**

Build the ribs and sternum as **one extension of the existing guide**. Give the
extension all of their physical geometry, including every generated mirror, in
one Qhull call. Keep the bones separate for editing, collisions, attachments
and later motion. Adding a rib replaces the input to that extension and
regenerates its checkpoint from the complete set.

This specification concerns skeletal guide construction (layer 0). It changes
neither the anatomy hierarchy nor the sequence of [drawing layers](skin_workflow.md).
The 0.5.3 implementation follows this design. The acceptance cases below
are the test plan. See [implementation and validation](tasks/combined-qhull-053.md)
and [CH-106](computation_history.md) for measured results and limits.

## 1. What the author sees

**Required behavior.** Under **Guide settings → Combined Qhull passes**, the
author can create, list and delete passes. Creation requires choosing an existing
parent SCP. Several passes can attach to the same parent. In the SCP tree the
**Add to combined Qhull pass** action looks only at the clicked SCP's direct
parent. The pass depends on the parent's checkpoint. Every direct child of
every member depends on the pass checkpoint. All members and their generated
mirrors contribute together. The guide algorithm receives ready inputs without
knowing their origin.

**Proposed interaction details.** Show each pass with its label, parent path,
member names and count, plus its current build state. Generate a distinct
default label per parent, editable at creation, so the parent is the only
required input. Disambiguate same-named SCPs by path and stable ID. A new
pass starts empty. Show how to add a member from the tree. Delete removes
the definition and releases all members in one undoable edit.

| Clicked row | Result |
| --- | --- |
| No direct parent, or no pass attached to it | Omit the add action. A grandparent's pass never qualifies. |
| One attached pass | Add directly in one edit. No chooser. |
| Two or more attached passes | Open a modal listing this parent's passes only. Show names and member counts. Select one and confirm. Cancel or Escape changes nothing. |
| Already assigned | Show the current pass and **Remove from pass**. For multiple passes the same chooser can move the member atomically. Choosing its current pass is a no-op. |
| Generated mirror, read-only row, tissue, bound object or browser folder | No independent membership edit. The original SCP controls its mirrors. |

Use the existing [Guide settings editor](../src/anthroforge/desktop/qml/GuidingSurfacePane.qml)
and [Object Browser options menu](../src/anthroforge/desktop/qml/ObjectBrowser.qml)
for pointer and keyboard access. Use the clicked row ID, even when selection
differs. [Browser folders](../src/anthroforge/desktop/qml/BrowserTree.js)
are presentation only. Query the domain for eligible passes. Recheck the
member, parent and chosen pass at commit. If the target changed while the
modal was open, refresh it with a reason and perform no edit.

### Worked example

The author creates **Chest** under **Spine**, adds **Rib 1**, **Rib 2** and
**Sternum**, and leaves **Shoulder** independent. Both ribs have generated
mirrors. The example assumes the sternum has none.

```text
Authored SCP tree                 Derived guide-build tree

Spine                             Spine
├─ Shoulder                       ├─ Shoulder
├─ Rib 1                          └─ Chest  [5 physical inputs, 1 hull]
│  └─ A                              ├─ A
├─ Rib 2                             ├─ B
│  └─ B                              └─ C
└─ Sternum
   └─ C
```

| Step in execution order | Required checkpoint | Surface extended | Result |
| --- | --- | --- | --- |
| Spine | Start | Root seed | K0 |
| Shoulder | K0 | K0 | K1 |
| Chest | K0 | K1, which includes K0 | K2 |
| A | K2 | K2 | K3 |
| B | K2 | K3, which includes K2 | K4 |
| C | K2 | K4, which includes K2 | K5 |

**Add Rib 3**, another child after Sternum with one mirror. Keep K0 and K1.
Regenerate K2 from K1 using **seven** input meshes in one hull. Rebuild A,
B and C against the new history. Never start from old K2 or add a separate
Rib 3 stage. A new member earlier than Shoulder can move Chest earlier in the
order. In that case, reuse ends before the first changed step.

The dependency tree names the checkpoint that must be present. Execution
continues from the latest compatible cumulative surface containing that
checkpoint. Restoring K0 at Chest would lose Shoulder. Restoring K2 at B
would lose A. This keeps the current extension model and requires no branch
mesh merge.

## 2. Authoring model and lifecycle

The remaining policies are design recommendations unless explicitly marked
as requirements or existing behavior. They give implementers a testable
default where the request leaves a choice.

Store immutable definitions on [`GuidingSurface`](../src/anthroforge/core/guiding_surface.py)
as `combined_passes`, defaulting to an empty tuple. These are structural
relationships, like the SCP parent links. This lets a membership edit
schedule a guide rebuild without applying unrelated pending solver settings.
Use one source of truth for membership. Derive the reverse index and build
tree when needed.

```text
CombinedPass(id, parent_id, label, member_ids)
Chest = ("p7", "spine", "Chest", ["rib1", "rib2", "sternum"])
```

- IDs are stable and opaque. Store authored SCP IDs once. Resolve mirrors
  at capture. Names, transforms, selected rows, display order and physical
  instance IDs do not identify a pass.
- A member is one direct child of the specified parent and belongs to at
  most one pass. Each member contributes its own geometry only. Children
  continue independently, even when the member owns another pass.
- Empty passes remain editable and produce no work or checkpoint. One member
  already defines one hull over that member and all its mirrors. This gives
  the pass a stable identity as more members arrive.
- A geometry-free group may own a pass and forward its nearest upstream
  checkpoint. It contributes no points. Disallow a geometry-free **member**
  with an explanation. Do not pull its descendants in implicitly.
- If a group has no physical ancestor, it forwards the start token. The
  first numerical operation still needs the existing single-surface seed.
  In the first implementation, report a pass that would have to seed
  multiple surfaces as unsupported before dispatch. A multi-source cold
  start needs separate solver qualification (§7). Never invent a parent mesh.
- Resolve inherited mode and limb settings on the authored tree first.
  Use **Follow geometry** members and the highest effective member patch
  density. Display it in Guide settings. Report the offending members
  for incompatible extension settings, limb or Fill Region routes. Keep ordinary route
  behavior and descendant overrides. Refuse a conflicting explicit developer
  `bones` order while a pass is active. Keep compatible normalization and
  tissue settings. Do not silently rewrite the developer plan.

### Shared operations

Register these proposed operations in the existing
[command set](../src/anthroforge/application/command_sets/skin.py). Use the same
domain edits and projections from QML, scripts and headless clients.

| Operation | Contract |
| --- | --- |
| `guide.pass.create(parent, label?)` | Validate the parent and return a new pass ID. |
| `guide.pass.list(parent?)` | Return definitions, resolved names, membership, counts and diagnostics. An omitted parent lists all. |
| `guide.pass.options(member)` | Return the current assignment and direct parent's choices, including any reason assignment is unavailable. |
| `guide.pass.assign(member, pass_id)` | Validate eligibility, add or move once, and invalidate the earliest affected step. |
| `guide.pass.remove(member, pass_id)` | Check the expected assignment and restore independent construction. |
| `guide.pass.delete(pass_id)` | Remove only this definition. No SCP, mirror rule, attachment or guide layer is deleted. |

Use the existing project edit transaction for mutations and read-only queries
for inspection. Reject missing IDs, duplicates in serialized input, cross-parent
membership, self-reference and overlapping membership. A repeated assignment
to the same pass creates no history entry or work. No partial changes on error.

**Hierarchy edits.** Reconcile the post-edit hierarchy in the same transaction
as [reparent](../src/anthroforge/application/operations.py) or
[delete and promote](../src/anthroforge/application/deletion.py). Moving a
member away detaches it. Removing a member removes its reference. Deleting a
parent deletes its passes, and promoted children stay unassigned. Moving a
whole parent preserves passes whose direct links survive. Undo and redo
restore both hierarchy and definitions with the same IDs. Rename, visibility
and selection leave build identity unchanged.

**Copy and import.** Remap a complete copied pass to fresh pass and SCP IDs.
An individually copied member starts unassigned. For partial imports, report
omitted incomplete passes in the existing review and preserve destination
definitions. Integrate with [assembly guide settings](../src/anthroforge/application/assembly_guide.py)
and [plan remapping](../src/anthroforge/application/assembly_guide_plan.py).
Never reuse source project checkpoints under remapped IDs.

## 3. Two trees, one execution contract

### Where coupling exists today

At the inspected revision, [`skin_tree.preorder`](../src/anthroforge/core/skin_tree.py)
walks authored children and inherits policy through groups.
[`skin_stage_policy`](../src/anthroforge/application/skin_stage_policy.py)
expands owners into physical instances.
[`skin_avbd_capture.stage`](../src/anthroforge/application/skin_avbd_capture.py)
writes one recipe row and mesh index per physical source. There is no
independent representation of which meshes make one hull.

[`mirror_pairs.groups`](../src/anthroforge/avbd_runtime/mirror_pairs.py)
is consulted for both execution and resume. [Joint enclosure](../src/anthroforge/avbd_runtime/joint_enclosure.py)
prepares **two** patches before sharing a solve. The [worker](../src/anthroforge/avbd_runtime/enclosures.py)
saves a cumulative checkpoint at each group end. Completion counts physical
rows. The [collector](../src/anthroforge/application/skin_avbd_checkpoints.py)
uses the last physical row's ID as its checkpoint source. These assumptions
break when a single extension has several physical owners.

### Proposed boundaries

```text
SCP tree + authored passes + resolved settings + evaluated physical sources
                         │
             authoring adapter and compiler
                ┌────────┴─────────┐
                ▼                  ▼
     immutable GuideBuildTree    source bindings (application only)
                │                  │
     ordered operations            │
                ▼                  │
     checkpoint runner             │
                ▼                  │
     numerical extension → validated geometry, slot masks and receipts
                                   │
                     bind slots to physical identities
                                   ▼
                     publish one accepted layer 0
```

| Owner | Responsibility and code changes |
| --- | --- |
| New `core/guide_passes.py` | Immutable definitions, validation, membership queries and structural reconciliation. No Qt, mesh buffers or worker calls. |
| New `core/guide_build_tree.py` | Pure ordered nodes, predecessor lookup and invariant checks. Accept opaque keys and slots. No anatomy imports. |
| New `application/guide_pass_operations.py` | Apply domain changes in document history and provide menu and settings projections. |
| New `application/guide_build_plan.py` | Adapt the authored hierarchy, pass declarations and existing route strategies to the tree. Own the mapping back to names and physical IDs. |
| Existing capture, identity and checkpoint modules | Serialize the same compiled plan, hash its operations, validate receipts and materialize owned resume files. |
| `avbd_runtime` | Consume a versioned numerical recipe. Select seed, extension or independent patch strategies by numerical work. Keep one validation, cancellation and checkpoint lifecycle. |
| [Result adapter](../src/anthroforge/application/skin_avbd.py) and [jobs](../src/anthroforge/application/skin_jobs.py) | Verify the plan was completed, restore physical identities, bind surfaces and publish against the captured revision. |

The **Adapter** ends where the numerical recipe starts. Reuse the existing
**Strategy** mechanism for variable geometry policies. Depend on small
immutable values at the boundary. A new source supplying the same values
must run without changes to the executor. Do not introduce an SCP subclass,
a fake bone, a second editable tree or a scheduler for each source type.
Keep new and modified functions within 15 physical lines.

### Data passed across the boundary

Proposed value shapes, with identifiers shown symbolically for readability.

```text
GuideBuildTree(start_key, nodes_in_order)
BuildNode(key, required_checkpoint, patches)
Patch(route, input_slots, effective_settings)
BuildRequest(tree, physical_meshes, frame, solver_settings, resume, cancel)
Receipt(node_key, prefix, completed_slots, state, files)

ordinary extension       patches = [Follow([2])]
independent mirror pair  patches = [Follow([2]), Follow([3])]
one combined extension   patches = [Follow([2, 3, 4, 5, 6])]
```

A slot addresses an owned, indexed surface in the captured mesh table.
The patch is the unit of hull construction. A node is the unit of checkpoint
publication. An ordinary source may yield more than one node under existing
instance rules. Each node names its required predecessor or the start token.
No node contains an SCP, pass object, source-kind flag, callback into the
document or mutable UI state. The application retains a separate mapping
from opaque node keys to display subjects and from slots to physical keys.
Use disjoint key namespaces before encoding, stable across save and reload.
The executor never parses keys to infer behavior.

The proposed runner uses the same control flow for all producers.

```text
execute(request, geometry, checkpoints):
    state = checkpoints.restore_prefix(request)
    for node in request.tree.remaining_after(state.cursor):
        request.cancel.check()
        state.require_completed(node.required_checkpoint)
        inputs = request.physical_meshes.select(node.patches)
        trial = geometry.advance(state.surface, state.obstacles, inputs, request.cancel)
        accepted = geometry.validate(trial, state.obstacles, inputs)
        request.cancel.check()
        state = checkpoints.commit_step(state, node, accepted)
    return state.result()
```

Here `state.surface` includes the warm solver data. The geometry adapter
owns the frame, numerical settings and temporary trial files for the job.
`select` preserves patch partitions, settings and slot ranges. The worker
commits only to job-local storage. The application owns document publication.

### Deterministic compilation

1. Validate definitions against direct parent IDs. Resolve inherited policy,
   current physical originals and mirrors in authored sibling order. Keep
   current instance ordering within an owner. Check readiness for **every**
   expected source before grouping. Missing input blocks the affected build.
2. Build an index from each member to its pass. Collect each pass's ordered
   inputs up front. Use authored order, independent of click order. Preserve
   every physical instance exactly once, even if spatially coincident.
3. Walk the existing preorder. Emit a pass once at its first member's position.
   Skip only subsequent emissions of member geometry. Always visit each
   member's descendants in their original positions. Unrelated siblings
   retain their relative order, even between two members.
4. Map each member to the pass's completion key. For ordinary owners map to
   the last boundary covering that owner's instances. Connect the owner's
   first operation to its authored parent's representative and chain any
   further instance operations in order. Empty groups forward the inherited
   key. A nested pass attached to a member depends on the outer pass.
   A child below A still depends on A.
5. Preserve ordinary root, mirror pairing, coincident-source and route
   constraints outside combined work. Resolve pairing at the adapter, before
   serialization. Never pair across a pass, skip a combined extension via
   the coincident-source shortcut or split one of its patches.
   Reject unsupported route order with a precise diagnostic.
6. Use one virtual start with no geometry or stored checkpoint. It satisfies
   the initial dependency even when the authored root is a group. Check
   unique node keys, earlier predecessors, nonempty patches, valid slots
   and exact one-time coverage of all scheduled physical inputs.
   A strict earlier-predecessor check excludes cycles. Serialize the order
   once for execution, recovery, diagnostics and tests.

For example, input preorder `P, R1, A, U, R2, B` with R1 and R2 grouped
produces `P, Chest, A, U, B`. A and B require Chest. U requires P. Do not
derive execution order from a fresh depth-first walk of the contracted tree.
An ordered, single-predecessor tree already provides a valid schedule.
[Python's topological sorter](https://docs.python.org/3.12/library/graphlib.html)
would still need an explicit ordering policy for independent work.

## 4. One geometry extension

Use the same extension for one or many input slots. Capture mirrored
transforms and winding through the existing physical source path. Prepare
each volume independently with [`skeletal_volumes.source_volume`](../src/anthroforge/application/skeletal_volumes.py)
for minimum thickness and open sheets. Retain the runtime's indexed-surface
validation and exclusion of unreferenced vertices. Preserve the original
surface captures for binding. Use the existing common frame and normalization.
Never normalize each member to its own bounds.

1. Concatenate the prepared vertices in patch slot order, keeping vertex
   ranges back to each slot. Pass this single point array to
   [SciPy 1.15.3 `ConvexHull`](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.spatial.ConvexHull.html)
   once per fresh patch. Only patch inputs supply hull points. The previously
   accepted guide supplies the join surface and warm state. No descendant,
   unrelated sibling or parent mesh is implicitly appended to the point set.
2. Reuse the resulting facets for the existing padding, join, enclosing
   remesh, cleanup and warm AVBD step. Run one logical extension and
   acceptance cycle. Retain existing numerical retries with the same hull
   where applicable. A failed combined hull cannot fall back to sequential
   member extensions, per-member hull union or separate mirror solves.
3. Add every new physical volume to the cumulative obstacle list. Audit
   against prior and new physical meshes individually. Preserve enclosure,
   clearance, crossing, self-intersection, degeneracy and material checks.
   A point inside the hull can still belong to a required obstacle.
4. Record the accepted mesh, material, contacts, velocities, obstacle state,
   contributor masks and completed operation in one checkpoint. Make it
   available to dependents only after full validation. A cached step performs
   zero hull calls.

**Runtime integration.** The inspected 0.5.2 bundle's `skin_recipe.Bone`
addresses one mesh. `local_skin_seed.extension` passes `bones[-1]` to
`frame_limb_iteration_trial.child_proposal`, which calls `ConvexHull` on
that mesh. Appending several meshes to today's input would hull only the
last one. Extend the repository-owned [isolated adapter](../src/anthroforge/avbd_runtime/worker.py)
with an ordered operation table alongside the flat physical mesh table.
Use a single patch-local vertex buffer for the child proposal. If a helper
needs indexed triangles, rebase indices by vertex offsets without welding.
Keep temporary proposal inputs separate from the full collision and audit
inputs. Verify which files native padding and remeshing read before reuse.
Change the runtime source and packaging contract if necessary. Never patch
a delivered distribution.

Keep physical rows available for [stage validation](../src/anthroforge/application/skin_avbd.py)
and [displacement inputs](../src/anthroforge/avbd_runtime/displacements.py).
Record execution timing and frame counts once per operation. Retain a row
per physical contributor in `construction.enclosures` in the exact order
used by the bit masks. Supply physical metadata from the application mapping.
Use a separate operation receipt for checkpoint identity and resume progress.

### Physical attribution is part of correctness

[`guide_ancestry.record`](../src/anthroforge/avbd_runtime/guide_ancestry.py)
currently assigns one bit to new faces. [Landmark correspondence](../src/anthroforge/application/guide_correspondence.py)
interprets those bits as physical IDs. [Attachment capture](../src/anthroforge/application/guide_attachment_capture.py)
uses them to select valid supports for each vertex.

Carry input-slot ownership from indexed hull simplices through padding, join,
remeshing and cleanup. Union supported source bits on a bridge. Preserve
retained face IDs and existing seam inheritance. Preserve all owners at
coincident supports. A fully interior member remains in the audit table even
if it generates no facet. Verify the final face ordering and mask width,
including slots crossing 64-bit boundaries.

The existing old-face map distinguishes retained and generated faces. It
does not by itself identify which inputs produced a new bridge. Prototype
facet lineage through the native operations before release. Require an
explicit correspondence output wherever a stage loses that information.
Reject absent or inconsistent lineage. Assigning every member to every
face, picking the last rib, or publishing a pass ID as a physical support
would change attachment and repair behavior.

## 5. Checkpoints, publication and persistence

### Prefix identity and resume

Keep [complete-prefix matching](../src/anthroforge/core/skin_checkpoints.py)
and the existing `ENCLOSURE` kind. Replace physical row endpoints as the
unit of [prefix hashing](../src/anthroforge/application/skin_avbd_identity.py),
restore and collection. Set `Checkpoint.source` to the stable operation key.
Do not key a pass by its label, first member, last member or ordinal.

```text
base = digest(runtime, protocol, frame, effective global numerical inputs)
step = digest(key, required_key, ordered patches and settings,
              ordered physical keys and prepared mesh digests)
prefix[i] = digest(prefix[i-1], prefix[required_key], step)
```

Use the base at start. Resolve the required key against previously completed
nodes. Hash only data available through the current step. Hashing the whole
plan into the base would destroy parent reuse on every membership change.
Offset and length fields must distinguish patch partitions, including
`[[a,b]]` versus `[[a],[b]]`. Existing tissue prefixes continue from the
final enclosure prefix.

| Change | Reuse on the next construction |
| --- | --- |
| Add, remove, move, delete or reorder active members | Recompile. Keep the common prefix before the earliest changed operation in either order. Build each affected pass from its complete new set. |
| Edit a member mesh, transform, mirror rule or effective numerical setting | Regenerate the pass and subsequent steps if their captured inputs change. |
| Edit a member's child only | Reuse the pass if its inputs and preceding prefix match. Restart at the changed child. |
| Change parent geometry or the normalization frame | Restart at the parent, or at the root when the frame changes. |
| Rename a pass, change selection, create or delete an empty pass | No change to numerical identity. |
| Change an earlier independent sibling | Later cumulative surfaces must be rebuilt even if their logical parent is unchanged. |

Validate builder, version, kind, operation key, prefix, slot coverage and
resource checksums. A normal prefix mismatch ends reuse. Malformed receipts,
unsafe paths and corrupt resources are errors. Restore the last complete
compatible boundary, its material and obstacles, its physical rows and an
explicit completed-operation cursor. Never use `len(run.rows)` as that
cursor. Verify the entire preceding sequence, including the required key,
before advancing. There is no resumable middle of a combined pass.

### Edits and in-flight work

- Share one canonical projection of active definitions among
  [guide inputs](../src/anthroforge/application/guiding_surface.py),
  [builder signatures](../src/anthroforge/application/skin_avbd_configuration.py)
  and [attachment structure](../src/anthroforge/application/guide_attachment_capture.py).
  Exclude labels and empty definitions. Keep the legacy representation for
  the empty projection to avoid making existing projects stale on open.
- On a membership change, immediately invalidate the affected checkpoint
  for reuse and request layer 0 through the [existing pipeline](../src/anthroforge/application/skin_pipeline.py).
  Schedule regeneration on every edit. Cancel superseded work and
  reject stale results. Automatic work uses [applied solver settings](../src/anthroforge/application/skin_builder_configuration.py).
  Explicit **Rebuild** uses the selected settings. Preserve pending edits.
- Force construction on a changed grouping, including deleting the last
  pass. [Attachment transport](../src/anthroforge/application/guide_attachment_transport.py),
  [translation reuse](../src/anthroforge/application/translated_enclosure.py)
  and [candidate updates](../src/anthroforge/application/candidate_guides.py)
  must never bypass that check. Preserve eligible motion-only updates for
  unchanged grouping. Transport does not produce a new hull checkpoint.
- Capture immutable inputs and owned buffers. At publication recheck
  [job intent](../src/anthroforge/application/skin_job_intents.py), epoch,
  input revisions and grouping. Discard obsolete or cancelled work. Undo
  during execution must not resurrect the invalidated result.
- If input is pending or collapsed, name the affected member and wait.
  On hull, join, solver or attribution failure, stop before dependents.
  Report the pass, parent, implicated physical inputs and failed stage.
  Retain the last accepted guide and attachments. The existing failure
  path may retain earlier fully validated checkpoints for a current job.
  Never promote an incomplete layer or new solver settings on failure.
- After success, publish layer 0 and its bindings once. Notify dependent
  landmarks, raised layers and Final Skin through the existing job path.
  Preserve drawing selection and explicit repair for ambiguous witnesses.

### File compatibility

Persist definitions in normal saves, extended saves, recovery copies and
reconstruction snapshots. Extend [guide serialization](../src/anthroforge/application/skin_builder_codec.py)
and [`decode_guiding_surface`](../src/anthroforge/application/storage.py).
Validate references after the SCP index exists. Include definitions in
[assembly revision checks](../src/anthroforge/application/assembly_candidate.py).
Keep authored definitions distinct from the accepted grouping recorded in
stage inputs. A saved project can legitimately contain newer authored edits.

Read current formats 16 and 17 with an absent collection as empty. Use new
format versions for pass-bearing projects so older readers cannot silently
discard the field. Check nested snapshots when choosing the version. Keep
ordinary and packed history readers distinct. Do not start work on open.
[Ordinary saves](../src/anthroforge/application/skin_checkpoint_storage.py)
omit construction checkpoints. Extended saves retain complete durable
operation records and existing displacement retention rules.

Version the builder, recipe protocol and checkpoint layout together at
rollout (baseline builder 6, protocol 6, checkpoint 7). Reject incompatible
worker protocols before execution. Old physical-row checkpoints cannot
resume as operations. Preserve accepted surfaces and historical resources.
The first subsequent build may need a cold start.

## 6. Implementation sequence and acceptance

1. **Extract the tree and recipe.** Characterize the no-pass path, then
   switch planning, hashing, worker execution and resume to the same ordered
   contract. Use a synthetic source adapter to prove independence.
2. **Qualify the extension.** Prove a warm multi-input patch, full physical
   validation and bridge attribution in the packaged runtime. Resolve the
   recovery and attribution checks in §7 before exposing editable passes.
3. **Integrate authoring.** Add definitions, operations, persistence,
   hierarchy reconciliation, job invalidation and QML. Verify the full
   create → assign → rebuild → edit → undo → redo → save → reopen workflow.
4. **Qualify the rib cage.** Use a representative user-provided project.
   Capture actual input IDs, hull calls, receipts, resumed boundaries,
   validation reports and front, side and cross-section views. Inspect the
   sternum, intercostal bridges and unrelated branches. Compare separate
   passes with the combined result at identical settings.

| Acceptance case | Observable result |
| --- | --- |
| Menu and history | Exercise zero, one and multiple choices by mouse and keyboard. No grandparent shortcut. Cancel, stale modal, duplicate and invalid command leave document and history unchanged. One undo restores a move or deletion. |
| Tree projection | Check the worked example, nonadjacent members, two passes under one parent, nested passes, forwarded groups and promoted children. Exact keys, slot order and dependencies match. Authored hierarchy is unchanged by grouping. |
| One hull | Instrument the child proposal and assert exactly one call with all five prepared inputs, then seven after the edit. No extra rib or mirror stage. Shoulder and A/B/C are absent from the point set. Compare hull support planes against the concatenated reference within numerical tolerance. |
| Checkpoint replacement | Inspect K0–K5. Add Rib 3, reuse K0–K1 and replace K2 onward. Edit only B and reuse through K3. Fail immediately before and after K2, retry, and compare resumed geometry, material, masks and source order with a clean build. |
| Provenance | Exercise a cross-member facet, seam, coincident pair, interior member, open sheet and more than 64 physical sources. Resolve a rib landmark and a sternum landmark after motion and reopen. Removing a required support gives the existing repair diagnostic. |
| Failure and concurrency | Inject missing geometry, invalid settings, a degenerate hull, failed validation, bad checksum, an out-of-order receipt, cancellation and an edit during solve. No incomplete checkpoint, stale publication or lost accepted layer. |
| Persistence | Round-trip both formats, older files, snapshots, remapped imports and pending solver edits. Reopen starts no work. Valid extended history resumes. A missing middle boundary prevents suffix reuse. |
| Parity and isolation | With no active passes preserve root seeding, mirror pairing and serial retry, coincident sources, route order, guide transport and downstream behavior. A non-SCP producer supplying equivalent numerical data produces equivalent results without changing the executor. |

Extend existing [mirror](../tests/test_incremental_mirror_pairs.py),
[physical enclosure](../tests/test_skeletal_enclosure_inputs.py),
[checkpoint](../tests/test_skin_avbd_checkpoints.py),
[storage](../tests/test_skin_checkpoint_storage.py),
[configuration](../tests/test_skin_builder_configuration.py) and
[attachment](../tests/test_guide_attachment_lifecycle.py) tests.
Report automated, packaged runtime and desktop visual results separately.

## 7. Evidence and remaining qualification

- **Cumulative recovery.** Prove uninterrupted and resumed runs agree across
  the new boundary. A checkpoint keyed to the last physical row cannot
  establish that the full patch completed.
- **Attribution.** Prove the native join and remesh can carry physical
  lineage on genuinely shared faces. The existing solver's unchanged
  triangle ordering alone cannot prove it.
- **Cold start.** The [previous batching study](tasks/scp-guide-batching.md)
  needed a special collider representation for multiple inputs without a
  warm parent. Qualify that separately before supporting a combined root.
  The study also found that broad convex hulls span unwanted gaps. Restrict
  the hull to explicitly chosen siblings. A convex seed does not guarantee
  that relaxation preserves every bridge.
- **Scope of evidence.** The original design used synthetic cube hulls.
  The 0.5.3 replay also checks actual chest geometry, operation receipts
  and warm restores. Generated face support uses geometric projection
  onto the raw hull after native remeshing. Internal remesher edit history,
  cold multi-source seeding and anatomical correctness on other skeletons
  remain outside the validation evidence.
