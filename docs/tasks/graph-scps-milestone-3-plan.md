# Milestone 3 plan: graph attachment, and the graph SCP as the only SCP

**Status: proposal, 2026-12-08. Not yet grilled or specified.** This plan collects the work
milestone 3 needs. It does not replace a specification. The open decisions in §2 go through
an interview first, and the confirmed answers then become `specification_060.md`.

Sources:
- the [task record](graph-driven-scps.md): "Milestones", D1, "Where it fits on `main`", the
  graph-to-graph attachment prototype, the symmetry design, the limitations, and "Milestone 3
  preparation: where code depends on the SCP kind" (the coupling map this plan builds on)
- [specification_050.md](../specification_050.md) §8 (later milestones) and
  [specification_051.md](../specification_051.md) §1 (moved out of milestone 2)
- Jira AF-45, shared attachment recapture triggers

This is a code read of branch `codex/graph-driven-scps` at `11140171`. Line numbers refer to
that commit.

## 1. Outcome

- **Graph-to-graph attachment.** A child graph SCP sits on its parent's graph through a joint
  captured at rest, as validated in the prototype. Parent graph edits carry the child. Graph
  structure changes re-project the joints instead of locking (D1).
- **The graph SCP is the only SCP.** No path creates an `IMPORTED`, `LOFT`, `BODY` or
  `SEGMENT_CHAIN` primitive any more, and no code, data field, native kernel, UI page or
  stored record depends on the kind. "Primitive kind" stops being a concept. The code
  then has one SCP construction: a stored mesh, plus an optional graph that deforms it.
- **One attachment between SCPs: graph node to graph node** (the user's decision,
  2026-12-08). The parent and child anchor modes, face and vertex locks, the rotation strategy
  (Auto, Stable surface, Deformation flow) and the surface record for SCP children go away.
  Follow rotation stays a plain switch. Shortcut attachment policies (backsolve, scope,
  descendant overrides) go away, because they only chose among those options.
- **Graph deformation replaces the SCP deformer stack** (the user's decision, 2026-12-08).
  Lattice, Shrinkwrap, Subdivision and Displace are removed, together with the CURVE, BASE
  and LATTICE target stages.
- **Hooks become a standalone feature.** A hook is its own document object that owns its
  targets, instead of a binding stored in each SCP's `deformers`.
- **Existing projects open.** Each project is converted, or refused with a clear message,
  according to the decision in §2.1.
- **Unchanged and kept apart:**
  - Surfaces, with their own `LOFT`/`BRANCHED`/`PATCH` kinds
  - Curves, used by Surfaces, Fibers, guides and tissues
  - surface attachment of **non-SCP** dependents to SCP surfaces: Anchors (AttachedPoint),
    Fibers, guides and tissue VCP constraints, with the attachment library they use
  - tissue VCPs
  - document mirror instances

## 2. Open decisions (for the interview)

Each has a recommendation. Several stages depend on them, as noted.

1. **Existing projects that hold other kinds** (blocks stage E).
   - **The options:**
     - convert on open
     - keep a read-only legacy evaluator
     - refuse
   - **Recommendation: convert on open.** Each SCP becomes a mesh-only graph SCP (see 2.2).
     Its mesh is the SCP's construction output as last evaluated: CURVE and BASE deformers
     are baked in, and GEOMETRY-stage deformers stay live.
   - The converter reports every change. The project format version rises, and saving
     writes only the new form.
   - A legacy evaluator would keep every deleted module alive, which defeats the milestone.
2. **A graph SCP with no graph yet.**
   - **The facts:** `Asset.graph` is already optional (`resource_storage.py:48`). An `IMPORTED`
     SCP is, in effect, a graph SCP whose graph was never built.
   - **Recommendation:** the graph is optional, so a mesh-only graph SCP replaces `IMPORTED`.
     It evaluates like today's imported mesh and gets a graph when the user opens it in the
     editor.
   - Graph attachment needs a graph on both sides, so surface attachment stays available.
   - Converted LOFT surfaces without caps are open meshes. MCS refuses them (it needs a closed
     manifold), so they stay mesh-only until repaired.
3. **Quick procedural shapes** (box, cylinder or capsule bodies; segment chains).
   - **Recommendation:** add a "Shape" source, which generates a closed procedural mesh and
     adds it as a mesh-only graph SCP, ready for the editor. Body-from-guide, split along
     guide, loft and segment chain are dropped. The graph editor covers shaping.
   - **Confirm:** whether any current workflow needs a curve-driven body that no shape mesh
     plus graph edits can replace. The body-from-guide workflow for muscles is the candidate.
4. **CURVE- and BASE-stage deformers on existing SCPs** (blocks E).
   - **Recommendation:** bake them into the converted mesh, remove them, and report them.
   - The stages themselves are deleted from `Target`.
5. **Formulas, Shortcuts and Parametric drivers on removed parameters** (blocks D6 and E).
   - **The affected paths:** `property_catalog:17` exposes `primitive` sub-paths such as
     `["primitive","samples"]` and the chain segment fields.
   - **Recommendation:** on conversion, drop drivers whose target path no longer exists and
     list them in the report. Shortcut captures (`shortcut_capture:36`) of a removed primitive
     are rewritten to the converted record.
6. **D1, structure changes against the topology lock** (blocks C5).
   - **Recommendation:** as the task record proposes:
     - graph-only dependents are re-projected on any structure change
     - surface dependents keep the lock, which then applies only when the surface resolution
       changes
7. **Attachment identity across conversion and source changes** (blocks E, ties to AF-45).
   - **The facts:** `attachment_domains.producer` hashes the kind and the primitive type
     (`native/attachment_domains.py:24`). Conversion would therefore refuse every bound child
     on reopen.
   - **Recommendation:**
     - The producer drops the kind and type and keeps the entity and source identity.
     - Conversion raises the AF-45 trigger "construction replaced". Matching topology then
       rebases the children, as the 0.5.1 fix `ec303eb3` does for replacement. Changed
       topology goes to the review list.
8. **What AUTO attachment means for graph SCPs. Settled by the user (2026-12-08):** there is
   no strategy. Graph node to graph node is the only attachment between SCPs, so AUTO,
   Stable surface and Deformation flow are all removed (stage D, part 3). Decision 2.13
   covers SCPs that have no graph.
9. **Editing a document graph SCP** (moved from milestone 2).
   - **Recommendation:** in scope. Without it, parent graph edits can only arrive through
     "Replace source", so graph attachment would show nothing live. The work:
     - open the bone in the editor from the document
     - apply back as an undoable document change
     - re-bake the mesh

     Exporting `.afgraph` from the document and drawing the graph in the main viewport stay
     deferred.
10. **The joint frame from a short branch tangent** (task record limitation 2, blocks C3).
    - **Recommendation:** build the joint frame from the lever arm (graph point to joint), with
      the branch tangent as the secondary axis, before the kernel record is fixed.
      Otherwise a small L4 handle edit swings the bone by 31°.
11. **Release split.**
    - **Recommendation:**
      - stage A (decoupling, no behaviour change) lands first with the pending fix, as 0.5.2
        or untagged
      - stages B–C land as 0.6.0
      - stages D–E land as 0.6.1, with the format change and the removal

      Each release stays usable, and the deletion is not mixed into the new attachment kernel.

12. **The standalone hook model** (blocks stage A2).
    - **Today:**
      - A hook is a `Control` (kind `HOOK`: frame, `follow`, `owners`).
      - Each target SCP stores a `Deformer` binding in `SCP.deformers`, holding strength,
        indices, weights, falloff, centre, radius and bind matrix.
      - The evaluator applies it on the GEOMETRY, CURVE, BASE or LATTICE stage.
    - **Recommendation:**
      - A `Hook` document object owns its frame and follow target, plus a list of targets.
        Each target holds an SCP and its per-target weights and falloff.
      - The hook deforms the target's mesh after the graph deformation and before
        finalization, as the GEOMETRY stage does today.
      - `SCP.deformers` and the `Control` kind field go away.
      - The hook gets its own operations, evaluation step, inspector and tree category.
    - **The open sub-question:** hooking the mesh means that graph-attached children do not
      follow the hooked shape (task record limitation 9), while surface dependents (Anchors,
      Fibers) do. The alternative is to drive the graph controls inside the falloff so that
      children follow. That changes how existing hooks behave, so the recommendation is the
      mesh first, and the graph-driven hook as a later option.
    - **Confirm:** whether hooks should also deform Curves, Fibers or tissue VCPs. Today they
      deform only SCPs (all stages) and lattice points. The recommendation is SCPs only.
13. **SCPs that cannot carry a graph under graph-only attachment** (blocks C and E). Three cases:
    - grouping SCPs (`primitive is None`), which today attach by `OBJECT_ORIGIN`
      (`operations.parent_anchor`)
    - mesh-only graph SCPs (decision 2.2)
    - converted open meshes that MCS refuses

    **Recommendation:**
    - The parent side always needs a graph.
    - A child without a graph attaches rigidly: its frame is its rest transform, and the joint
      is the parent graph address nearest its origin.
    - Children of a grouping SCP are moved by the group's transform only (pure hierarchy).
      They have no attachment to it until they are reparented under a graph SCP.
14. **How the joint is chosen** (replaces `child_mode`, `face_lock` and `vertex_lock`).
    - **Recommendation:** capture uses the prototype rule: the child face centre nearest the
      parent surface, and the joint at the midpoint.
    - An optional explicit joint pick replaces the face and vertex locks. Task record
      limitation 5 already names "let the user pick the joint" as the in-app answer.
15. **Thickness.** It is not a deformer, but it solidifies open shells. Graph SCPs are closed
    solids, so it doubles the wall.
    - **Recommendation:** remove it with the deformers.
    - Bake it into converted SCPs, so open lofts made solid by it stay solid.
16. **Existing SCP-to-SCP surface attachments** (blocks E).
    - **Recommendation:** on conversion, recapture each one as a graph joint at the current
      pose, so the child keeps its world placement.
    - Rigid-child joints (2.13) apply where a side has no graph.
    - The report lists every recaptured child.
17. **Existing Lattice, Shrinkwrap, Subdivision and Displace bindings** (blocks E).
    - **Recommendation:** bake them into the converted mesh at their current state.
    - Delete lattice `Control`s whose only targets were baked.
    - Report what was baked. A baked Shrinkwrap stops following its surface, and the report
      says so.

## 3. Work stages

The order is A → A2 → (B, C) → D → E → F. Stage 0 is a prerequisite for B and E.

### Stage 0. Prerequisites

- Land the matching-replacement fix `ec303eb3` on `main` (waiting for the user's decision).
- **AF-45, shared recapture triggers.** Replace per-operation recapture with named triggers:
  - source replaced
  - construction replaced
  - graph structure changed
  - surface resolution changed

  Conversion (E) and re-projection (C5) need them. Design them together with decision 2.7.

### Stage A. Route kind behaviour through per-family modules (no behaviour change)

From the coupling map in the task record. Each step keeps the tests green and is its own
commit.

1. **The family contract.** Add `core/primitive_families.py` with a registry keyed by `kind`,
   plus an application-side counterpart. The answers per family:
   - validation (`validate_family` moves apart)
   - source curves
   - deformer target stages
   - stable members
   - deformation flow
   - topology options and signature
   - workload
   - region sources
   - construct, default and component groups
2. **Capabilities.** Route these through the family:
   - `construction_capabilities.stable_geometry_members`
   - `attachment_strategy.supports_deformation_flow`
   - `construction_validation.primitive_target`
   - `deformer_operations` :46–58
   - `editing_queries.primitive_groups`
3. **One topology comparison.** A shared `same_construction(...)` replaces the copies in
   `skeleton_correspondence` :47, `variant_correspondence` :48, `reconstruction_correspondence`
   :33 and `property_writes` :96–103. The family supplies `topology_signature`.
4. **Which edits change topology.** `primitive_operations` :145–149 and
   `require_loft_settings` ask the family for its topology options.
5. **Workload and regions.** Route `construction_scheduling.parametric_size`/`mesh_size`, the
   UNION stage and `reconstruction_regions` :89–92 through the family.
6. **Evaluation and creation.** Route `construction_evaluator.construct`/`body`,
   `default_primitive`, `primitive_operations` :229 and `curve_consumers.source_definition`
   through the family.
7. **Desktop capabilities.** `authoring_state` publishes what the selected SCP supports:
   - inspector pages
   - `can_split`
   - `replaces_source`
   - target stages

   QML reads these instead of kind strings: `PrimitiveInspector`, `SelectionTools`,
   `WorkbenchToolStrip` :163/:166, `Main.qml` :23/:170 and `InspectorNavigation` defaults.
8. **Test fixtures first.** Add a test helper that creates a mesh-only graph SCP from a
   procedural mesh (box, capsule).
   - About 54 test modules create LOFT, BODY or SEGMENT_CHAIN SCPs only as fixture geometry
     for unrelated features (attachments, fibers, tissues, shrinkwrap), and about 26 import
     meshes.
   - Move those to the helper now, while the old kinds still exist, so that stage D deletes
     only the tests of the removed kinds themselves.

**Done when:** no module outside the family modules compares `primitive.kind` or tests
`from_mesh`, `.chain` or `.pieces`, and the full suite matches the environmental baseline.

### Stage A2. Hooks become a standalone feature (decision 2.12)

Build this before stage D removes `SCP.deformers`, so hooks never lose their home.

1. **The model.** `core/hooks.py` holds `Hook` (name, frame `matrix`, `follow`) and
   `HookTarget`. A target holds an SCP id and the per-target fields of today's `Deformer`:
   - `enabled` and `strength`
   - `indices`, `weights` and `invert`
   - `bind`, `center`, `radius` and `falloff`
   - `uniform`, `custom`, `custom_handles` and `custom_extrapolate`

   Curve memberships (`members`, `weighted_members`) and `restrict` go: they serve the CURVE
   stage only.
2. **Operations.** Move hook create, bind, rebind, weights and falloff out of
   `deformer_operations` and `control_operations` into `hook_operations`, using the existing
   transaction and validation lifecycle.
3. **Dependencies and evaluation.** The hook registers as a producer of its targets'
   geometry: `dependency_graph` :97/:151, `object_registry` :119–151 and
   `core/deformer_references`.
   - The evaluator applies the hooks targeting an SCP after `construct` and before finalize,
     replacing the GEOMETRY loop in `construction_evaluator.geometry` :171–177.
   - `control_frames` and `control_tasks` keep publishing hook frames.
   - The `HookStagePolicy` workload entry moves with it.
4. **Mirroring.** `mirror_resolution` :52 resolves hook references from the hook's targets
   instead of `SCP.deformers`.
5. **Desktop.** A Hooks category in the tree, and a hook inspector listing its targets. Its
   weights and falloff pages come from `DeformerStack.qml`, `ModifierCard.qml` and
   `ControlInspector.qml`. Hook creation moves out of the SCP deformer stack.
6. **Codec.** Read old `Control(kind="HOOK")` plus `SCP.deformers` HOOK bindings into `Hook`
   records (stage E carries the version bump). Write only the new form.
7. **Tests.** Port the hook evaluation, weights and falloff tests to the new object, with
   identical results on the same inputs.

### Stage B. The graph SCP as an editable document object

1. **Optional graph** (decision 2.2). `Asset.graph` may be empty. Import mesh creates a
   mesh-only graph SCP, which retires `IMPORTED`, and the editor can build the graph later.
2. **Edit in the editor and apply back** (decision 2.9).
   - Open the bone from the document with its embedded state.
   - Apply as one undoable document change that re-bakes the mesh.
   - Raise "graph structure changed" or "source replaced" (stage 0) for dependents.
3. **Graph frames for evaluation.** Publish per-sample graph frames (`c`, `cp`, `R`, `sc`,
   `t`) from the stored graph and edits, at rest and deformed. These are owned evaluation
   inputs, with no recomputation of MCS (D3).
4. **Persistent node and branch identities** across pruning, pins, merges and slides, so a
   captured graph address survives structure changes. Pruning merges already record
   absorption.

### Stage C. Graph-to-graph attachment

1. **Domain.** The SCP `Attachment`
   ([core/entities.py](../../src/anthroforge/core/entities.py)) becomes a graph joint record:
   - the parent graph address, `J_p`, the child address (or rigid, decision 2.13), `J_c` and
     `rRel`
   - `follow_rotation`
   - `parent_instance`, for mirror-instance parents
   - an optional joint pick (2.14)

   Validation requires a parent graph. The surface fields are removed in stage D, part 3.
2. **Propagation.** Add `FrameRule.GRAPH` in `core/attachment_graph.py`, with a graph-frame
   source buffer per parent and a child graph-frame input. Child placement runs on graph
   frames before any mesh is regenerated.
3. **Native kernel.** `operations.hpp` `resolve()`/`place()` for the graph rule. The proposed
   layout inside the 28-double record:

   | Doubles | Contents |
   |---|---|
   | 0–2 | parent address (branch, sample, u) |
   | 3–5 | `J_p` |
   | 6–8 | child address |
   | 9–11 | `J_c` |
   | 12–15 | `rRel` quaternion |
   | rest | reserved and zero |

   Include the lever-arm joint frame (decision 2.10). Add CPU and CUDA paths and update the
   `attachment_math/README.md` tables.
4. **Capture in the worker.** Capture at rest:
   - the child anchor is `FACE_CENTER` or a locked face
   - `J` is the midpoint of the anchor and the nearest parent-surface point
   - `nearestOnGraph` runs on both graphs
   - `rRel = Rp_restᵀ·Rc_rest`

   Store the result as the pose receipt.
5. **Re-projection** (D1, decision 2.6). On "graph structure changed", re-project each graph
   joint's rest point onto the new graph. Surface dependents keep the lock, which then applies
   only to surface-resolution changes.
6. **Mirroring.** Bilateral children of a symmetric parent stay 0.3.5 mirror instances. Check
   the handedness of reflected frames (`S R S`).
7. **Tests.** CPU and CUDA parity against the `tools/test_attach.mjs` invariants:
   - the anchor follows exactly
   - seat errors
   - L4 handle ×1.3 changes the spacing from 31.7 to 36.8 mm

### Stage D. Remove the other kinds, including their data

**Part 1. The other SCP kinds.**

The coupling map's stage A makes most of these deletions of whole family modules.

1. **Creation entry points.**
   - Application: `primitive_operations.create`/`default_primitive`, `curve_consumers` (body
     from guide), `scp_splitting` (split along guide), `segment_operations`, and the SCP
     curve and piece editing in `primitive_operations` :200–285 (`point_remove`,
     `curve_split`, `curve_add`, `curve_remove`, `curve_order`, `piece_update`). Keep
     `thickness`, which every SCP uses.
   - Desktop: `authoring.createBodyFromGuide`/`create_arguments`, `construction_creation.create`
     for BODY/LOFT/SEGMENT_CHAIN, `authoring_state` split checks (:195–215) and
     `body_guide_span`.
   - QML: `BodyFromGuide.qml`, the create menu entries, `Main.qml` :170 ("Split body along
     guide") and `WorkbenchToolStrip` :163/:166.
   - The command and API names those operations registered, and `docs/authoring_api.md`.
2. **Type-related data model** in `core/construction.py`:
   - Delete:
     - `PrimitiveParameters`'s `kind`, `pieces`, `samples`, `strips`, `start`, `span`, `caps`
       and `chain`
     - `Primitive.curves`
     - `ResolvedPrimitive` (SCPs no longer resolve curves)
     - `MESH_KINDS`, `from_mesh` and `validate_family`
     - `BodyPiece`, `body_closed` and `cyclic(curve, primitive)`
     - `core/segment_chain.py` (`SegmentChain`, `Segment`)
   - What remains of the primitive is the source mesh asset. Its graph is in the asset. The
     interview settles whether `SCP.primitive` collapses into `SCP.source`.
   - Also delete:
     - the legacy `SCP.asset` field and `construction_codec.migrate_imported` (once E converts
       old records)
     - the `Target` stages `CURVE` and `BASE` (decision 2.4). Part 2 then removes `Target`
       altogether, together with `construction_validation` :13–49.
     - piece identities in `construction_validation.identities` and in
       `document_index.primitive_references`
   - `Curve.start`/`Curve.span` are only read by `consumed_paths`, `curve_sources` and
     `scp_splitting`. Verify that no Surface or Fiber reads them; if none does, delete them.
     `CurveUse` stays: Surfaces use all its fields.
3. **Behaviour modules emptied by the removal.**
   - Delete:
     - `consumed_paths`
     - `curve_sources` (SCP part)
     - `curve_consumers`
     - `curve_independence` (SCP part)
     - `primitive_sampling`
     - `segment_operations`
     - `scp_splitting`
     - the BASE and curve branches of `component_buffers`
     - the family branches of `construction_scheduling`, `reconstruction_regions` and
       `construction_copy` :40–46
   - Keep the SCP-independent parts of `dependency_graph` :99, `object_registry` :187 and
     `core/curve_consumption`, which still serve Surfaces.
   - The family registry from stage A collapses into the graph SCP's module. Do not keep a
     framework with one entry.
4. **Native code.**
   - Delete `native/src/curve_body.cpp` (`af_body_base`, `af_body_base_geometry`),
     `curve_deform.cpp` (`af_curve_deform`), `loft.cpp` (`af_loft`, `af_loft_geometry`) and
     `segment_chain.cpp` (`af_segment_chain`), with their CMake entries and exports.
   - Delete the Python bindings `native/bodies.py` (also `af_curve_path`; check for other
     users first) and `native/segment_chain.py`, and `loft`/`loft_arguments` in
     `native/construction.py`.
   - Keep `curve_surface.cpp` and `native/curve_surfaces.py`, which build the Surface loft.
5. **Desktop and QML.**
   - `PrimitiveInspector.qml`: remove the Sampling, Body fit, Base topology, Segment chain and
     Guide & points pages, and the curve sampling-range controls (:112, :142–144).
   - `SelectionTools.body`, `DisplayNames`, the `InspectorNavigation` defaults, and the kind in
     `scene_projection` :22 and `scene_state` :38.
   - `Main.qml` :23 (`replacingGraph` becomes always true; keep only the graph file filter).
6. **Properties and drivers.** Remove the removed paths from `property_catalog` :17, and the
   numeric descriptors and readonly rules in `parametric_policy` that apply to them
   (decision 2.5).
7. **Attachment identity.** Change `attachment_domains.producer` as decision 2.7 settles.
8. **Example scripts.** The examples are operation scripts, not stored projects, so they are
   rewritten rather than converted. The full search of the repository finds old SCP kinds
   only in `examples/primitives.json` (BODY, LOFT), `examples/segment_chain.json`
   (SEGMENT_CHAIN) and `examples/issues.json` (BODY). The `LOFT` in `examples/tissues.json`
   is a `surface.create` and stays.
9. **Tests.**
   - Delete the tests of removed behaviour: `test_segment_chain`, `test_segment_material`,
     `test_scp_splitting`, `test_body_closure`, `test_primitive_parity`, `test_primitives`
     (review each before deleting).
   - Adjust `test_primitive_lifecycle`, `test_construction_*` and `test_symmetric_construction`.
   - Fixture moves were done in A8.
10. **Documentation.**
    - Mark [primitives_012.md](../primitives_012.md) and
      [construction_020.md](../construction_020.md) as superseded for SCPs.
    - Update [architecture.md](../architecture.md), [authoring_api.md](../authoring_api.md)
      and [quickstart.md](../quickstart.md).
    - Record the old and new approach, the evidence and the rejected options, per AGENTS.md.


**Part 2. Deformers other than Hook** (decisions 2.15 and 2.17).

1. **Data.** Delete from `core/construction.py`:
   - `Deformer` (replaced by `HookTarget` in A2), with `validate_deformer_settings`,
     `validate_geometry_modifier` and `validate_membership`
   - `Target` and its stages (`CURVE`, `BASE`, `GEOMETRY`, `LATTICE`)
   - `Control` kind `LATTICE` with `points`, `resolution`, `interpolation`, `outside`,
     `weights` and `validate_cage`
   - `core/shrinkwrap.py` (`Shrinkwrap`). `SurfaceReference` stays: Fibers, tissues,
     painting and mirrors use it.
   - `Thickness`, and the `SCP.thickness` and `SCP.deformers` fields
2. **Behaviour.** Delete:
   - `geometry_modifiers` (subdivide, displace)
   - `shrinkwrap_operations`
   - the lattice parts of `control_operations`
   - `component_restrictions` weight bindings for non-hook stages
   - `construction_validation.target`/`primitive_target`
   - the `deformer_operations` remainder
   - `primitive_operations.thickness`
   - workload `POLICIES` entries `LATTICE`, `thickness`, `SHRINKWRAP`, `SUBDIVISION` and
     `DISPLACE` (`construction_scheduling` :55–62)
   - the stage loop in `construction_evaluator` (`deform`, `apply_binding`, `wrap`, `cage`,
     `mesh_binding`, `applies`)
3. **Native code.** Delete the lattice functions (`lattice_grid`, `lattice_resolution`,
   `lattice_points`, `lattice`, `apply_lattice`, `lattice_arguments`, `cage_weight_pointer`),
   `solidify`/`thickness_arguments` in `native/construction.py`, the shrinkwrap binding and
   their C++ sources. Keep `hook`/`hook_arguments`.
4. **Desktop.**
   - Remove the lattice pages of `ControlInspector.qml` and the modifier kinds in
     `DeformerStack.qml`/`ModifierCard.qml`.
   - Remove the deformer entries in `SelectionTools`, `WorkbenchToolStrip`,
     `BrowserTreeRow` and `InspectorNavigation`.
   - Remove the lattice drawing in `authoring_visuals`/`authoring_lines`/`mirror_scene`.
   - Remove the thickness page.
5. **Tests.** Delete `test_shrinkwrap` and the lattice, subdivision, displace and thickness
   tests (review each first).

**Part 3. One SCP attachment: graph node to graph node** (decisions 2.8, 2.13, 2.14 and 2.16).

1. **Data.** Remove these from the SCP `Attachment`:
   - `parent_mode` (`SURFACE_NEAREST`, `OBJECT_ORIGIN`)
   - `child_mode` (`FACE_CENTER`, `VERTEX_NEAREST`, `OBJECT_ORIGIN`)
   - `strategy`, `face_lock` and `vertex_lock`
   - the 28-double surface `binding`, `material_asset` and `material_domain`

   `AttachmentReceipt` keeps the pose capture, minus the removed settings.
2. **Behaviour.**
   - Delete `core/attachment_strategy.py`.
   - Delete `native/scp_attachment_adapter.py`, and the SCP capture in `native/attachments.py`
     (`capture_binding`, `capture_arrays`, `capture_surface`, `capture_options`,
     `anchor_points`). Keep the shared surface queries and the point paths.
   - Remove the surface choices in `operations.attachment`/`validate_attachment` :191–216
     and `parent_anchor`/`origin_if_empty` :85–91.
   - Narrow these to non-SCP dependents, removing their SCP-child branches:
     - `attachment_defaults` and `attachment_candidates` (nearest-surface defaults)
     - `attachment_copies` (the SCP surface rebase from `ec303eb3`)
     - `replacement_bindings` and `mesh_replacement_policy`
     - `skeleton_bindings`, `assembly_bindings` and `assembly_evidence` (skeleton update
       rebinding)
     - `mirror_bindings`, `mirror_attachment_checks` and `scp_surface_parents`
   - **The topology lock** no longer counts SCP children
     (`construction_policy.topology_dependents`). Only surface dependents lock (D1).
   - **AF-45 triggers** for SCP children reduce to "re-project".
   - **Attachment domains** (`native/attachment_domains.py`) stay for non-SCP dependents only.
3. **Native kernel.**
   - Remove the frame rules that only SCP children use. `HINT` (Stable surface) and `FLOW`
     (Deformation flow) are produced only by `scp_attachment_adapter` :45–47.
   - **Verify** that `EDGE_FLOW`, produced by `material_frame_adapter` :27–30 when a consumer
     is `FLOW`, has no non-SCP producer before removing it and the flow fields (record 6–11)
     and hint (12) from `operations.hpp`.
   - Update the CPU and CUDA tables in `attachment_math/README.md`.
4. **Desktop.**
   - `Inspector.qml` :123–170 keeps Parent (with the mirror-instance choice), Follow rotation
     and Recapture. It loses the Anchors page (parent and child anchor, face and vertex lock,
     Clear) and the Rotation strategy combo. It gains the joint pick (2.14).
   - `scene_state`, `selection_view` and `mirror_view` stop publishing the removed fields.
5. **Tests.** Remove the SCP surface-attachment and strategy tests. The point, fiber and tissue
   attachment tests stay, with SCP fixtures from A8.

**Part 4. Shortcut attachment policies.**

1. **Data.** Delete `AttachmentPolicy` and `DescendantOverride` (`core/shortcuts.py` :11–43),
   and `Shortcut.policy`. Also delete the `policy` field of shortcut edits
   (`core/shortcut_edits.py` :32–44) and the `graph_contracts` :104 entry.
2. **Behaviour.** Delete:
   - `shortcut_attachment_evaluation`
   - `native/shortcut_attachment_adapter.py` and `native/shortcut_attachments.py` (owner
     backsolve)
   - `shortcut_capture.effective` and its backsolve path (:100)
   - `shortcut_policy_inspection` and the `shortcut.attachment_policy` inspection and
     comparison entries
   - the policy checks in `shortcut_contexts` :33/:89 and `shortcut_operations` :64

   A child's joint is carried by its own graph frame, so a reshaped owner stays seated
   without backsolve. The prototype's rule: edits to the child's own graph move the child so
   that its frame still delivers `J`.
3. **Desktop.** Delete `ShortcutPolicies.qml` and its entry in `ShortcutInspection.qml`.
4. **Codec.** `shortcut_codec.policy` :20 reads and drops old policies, and the conversion
   report lists the shortcuts that had one.
5. **Docs.** Mark the policy sections of [shortcuts_030.md](../shortcuts_030.md) and
   [shortcuts_031.md](../shortcuts_031.md) as superseded.

**Part 5. Other places milestone 3 makes moot.**

- **Topology-lock messages on SCPs.** "Topology locked by child or surface attachments" now
  shows only for surface dependents, and graph structure edits never trigger it (D1).
- **Construction lineage in correspondence.** `skeleton_correspondence`,
  `variant_correspondence` and `reconstruction_correspondence` reduce to the graph SCP's
  source identity and mesh content, once the stage A3 helper has only one family.
- **Component editing of SCP vertices.** `stable_geometry_members`, the BASE and curve
  component groups and curve memberships go. Vertex selection stays for hook weights and for
  painting.
- **Copying a subtree between projects** (`assembly_copy`, `curve_copy_resources`) no longer
  rebases SCP surface bindings. It copies graph joints, which do not depend on mesh indices.
- **Recapture.** For SCPs it means re-capturing the graph joint at the current pose. The
  surface-specific "recapture/rebuild required" refusal applies only to non-SCP dependents.
- **Checked and kept:**
  - global attachment release and toggle (`operations.release_attachments`,
    `toggle_attachments`)
  - `update_mode`
  - the skin pipeline (it reads SCP surfaces)
  - muscle painting
  - guide attachment to SCP surfaces (milestone 4 revisits it)
  - the routing and fiber collision queries over `SurfaceReference`

### Stage E. Migration of existing projects

- A converter in `construction_codec`/`storage` reads versions up to 15. It writes each
  removed-kind SCP as a mesh-only graph SCP (decisions 2.1, 2.2 and 2.4) and drops or
  rewrites drivers (2.5). It raises "construction replaced" for the children (2.7).
  It also:
  - bakes Lattice, Shrinkwrap, Subdivision, Displace and thickness (2.15, 2.17)
  - turns HOOK controls and bindings into `Hook` objects (A2)
  - recaptures SCP-to-SCP surface attachments as graph joints at the current pose (2.16)
  - drops shortcut attachment policies (part 4)
- **The report.** A conversion summary on open lists:
  - each converted SCP
  - baked deformers and thickness
  - converted hooks
  - recaptured SCP joints
  - dropped drivers and shortcut policies
  - children that need review
- The format version rises to 16. `storage.project_version` (:97–99) stops choosing between
  14 and 15 by kind and always writes 16. Older builds refuse a converted project with the existing
  "Unsupported AnthroForge project format/version." message.
- **Tests:**
  - every example project and a project saved by 0.5.1 with all four kinds converts, opens
    clean and reopens identically
  - surface children stay valid after conversion

### Stage F. Qualification and release

- **The fixture:** sacrum, L5–L1 and both hips (task record, next action 7). Reproduce the
  prototype's acceptance numbers in the app:
  - the anchor follows exactly
  - the spacing changes under L4 scale
  - mirrored hips
- **GUI acceptance script**, extending `tools/graph_scp_document_acceptance.py`:
  - attach by graph
  - edit the parent graph in the editor and apply back
  - the child follows
  - a structure change re-projects
  - open a 0.5.1 project with old kinds and check the report
- **Builds and packaging.** Branch Builds Quick for 0.6.0, then the 0.6.1 builds. Run a Full
  RC qualification if the user asks for it. Deliver to `dist/<version>/AnthroForge.dist`.

## 4. Risks and limits

- **Fixture churn.** Up to about 80 test modules (54 that create old kinds, 26 that import
  meshes, with some overlap) depend on the old kinds as fixtures. Moving them in
  A8, before any deletion, keeps the suite meaningful during D.
- **Open converted meshes.** Uncapped lofts cannot get a graph until repaired (2.2).
- **Existing limitations remain:**
  - no twist (1)
  - joint and surface disagree by 2–5 mm under radial scale (3)
  - no explicit joint gap (4)
  - flat bones (7)
  - linear blending pinches (8)
  - hooks and boolean union stay outside the shared deformation (9); Lattice and
    thickness leave with part 2

  Numbers refer to the task record's limitation list.
- **Baking is one-way.** Converted Shrinkwrap and Lattice results stop following their
  drivers. The report has to make that visible before the user saves.
- **Rigid children** (2.13) lose the surface-following placement that mesh-only children
  had, until they get a graph.
- **Persistent identities** (B4) are the riskiest new piece. Without them, re-projection falls
  back to nearest-point search after every structure change.
