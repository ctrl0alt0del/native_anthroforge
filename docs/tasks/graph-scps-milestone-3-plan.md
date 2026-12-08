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
- **Existing projects open.** Each project is converted, or refused with a clear message,
  according to the decision in §2.1.
- **Unchanged and kept apart:**
  - Surfaces, with their own `LOFT`/`BRANCHED`/`PATCH` kinds
  - Curves, used by Surfaces, Fibers, guides and tissues
  - Hook, Lattice, Shrinkwrap, Subdivision and Displace on the GEOMETRY stage
  - thickness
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
8. **What AUTO attachment means for graph SCPs** (blocks C).
   - **Today:** AUTO means deformation flow when the parent is a BODY
     (`core/attachment_strategy.py:7`).
   - **Recommendation:**
     - graph attachment when both SCPs have a graph
     - surface attachment otherwise
     - the deformation-flow strategy stays available explicitly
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

## 3. Work stages

The order is A → (B, C) → D → E → F. Stage 0 is a prerequisite for B and E.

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

1. **Domain.** Add `Attachment.parent_mode`/`child_mode` `GRAPH`
   ([core/entities.py](../../src/anthroforge/core/entities.py)), with validation (both sides
   need a graph) and AUTO resolution (decision 2.8).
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
     - the `Target` stages `CURVE` and `BASE` (decision 2.4), with `construction_validation`
       :13–49 reduced to GEOMETRY and LATTICE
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

### Stage E. Migration of existing projects

- A converter in `construction_codec`/`storage` reads versions up to 15. It writes each
  removed-kind SCP as a mesh-only graph SCP (decisions 2.1, 2.2 and 2.4) and drops or
  rewrites drivers (2.5). It raises "construction replaced" for the children (2.7).
- **The report.** A conversion summary on open lists:
  - each converted SCP
  - baked deformers
  - dropped drivers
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
  - Hook, Lattice, thickness and boolean edits stay outside the shared deformation (9)

  Numbers refer to the task record's limitation list.
- **Persistent identities** (B4) are the riskiest new piece. Without them, re-projection falls
  back to nearest-point search after every structure change.
