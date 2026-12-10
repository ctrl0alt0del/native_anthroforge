# Milestone 3 plan: the graph SCP as the only SCP (0.5.2)

**Status: decided 2026-12-08 (interview Q1–Q51); not implemented.** The requirements are in
[specification_052.md](../specification_052.md). This plan holds the work, the order and the
removal inventory.
- **Architecture:** [architecture_052.md](../architecture_052.md) (confirmed 2026-12-08;
  decisions A1–A12).
- **Background:** the [task record](graph-driven-scps.md), with the coupling map in "Milestone 3
  preparation: where code depends on the SCP kind" and the graph-to-graph prototype.
- **Code read:** branch `codex/graph-driven-scps` at `11140171`. Line numbers refer to that
  commit.

## 1. Decisions in short

All are in the specification. Q numbers refer to the interview.

- **Compatibility (Q1, Q12, Q13).**
  - No backward compatibility: every pre-0.5.2 project is refused, naming 0.5.1.
  - `.afgraph` moves to version 3, and version 2 is refused.
- **Entry (Q2, Q3, Q14, Q22).**
  - Bones come only from the graph editor: "New SCP from mesh…", adding a `.afgraph` file,
    and "Add to document".
  - Import mesh and the other kinds go. There is no shape source.
  - Grouping SCPs are pure hierarchy nodes.
- **Storage (Q27, Q51).**
  - The asset holds the prepared mesh, the raw graph and the Prepare settings.
  - The SCP's fields hold the rules, control edits and surface settings.
  - Control displacement and scale are property targets.
- **Editing (Q5, Q17, Q18, Q35).**
  - "Edit in graph editor", with apply-back.
  - A tree icon shows the graph in the viewport, with Shape-mode editing.
  - One writer per bone.
  - A drag frame takes under 50 ms.
- **Topology (Q4, Q15, Q16).**
  - Prepare changes, `faces`/`smooth` and Replace source change the topology. They are
    assessed and listed for approval, with no lock.
  - A graph rebuild recaptures joints and hooks with the automatic rule.
- **Joints (Q6, Q9, Q19, Q20, Q23).**
  - The automatic choice is the closest control pair at rest. The joint stores both control
    identities and their relative transform.
  - Eyedropper overrides.
  - A lever-arm frame.
  - Mirror-instance parents.
- **Hooks (Q7, Q21, Q28–Q34, Q43–Q45).**
  - A standalone object binding elements of construction objects: graph controls, free Curve
    points and handles, free Points.
  - Per-element weights and strength, added at evaluation.
  - It can follow a graph control.
  - Mirrored by the existing logic.
  - UI: a bottom-bar panel, a Hooks section in each hookable object's inspector, and a tree
    category.
- **Removed:**
  - Lattice, Shrinkwrap, Subdivision, Displace and thickness (Q8)
  - SCP surface attachment and its options
  - shortcut attachment policies
- **Surfaces (Q24, Q37–Q42, Q46–Q49).**
  - Guides stay on SCP surfaces.
  - AttachedPoint goes, replaced by "Place on guide".
  - AttachedCurve, tissue goals and catalogue regions move to guide layers. Regions are kept
    on SCP surfaces too.
- **Project-to-project workflows are kept, adapted (Q50).**
- **Delivery (Q10, Q11, Q25, Q26, Q36, Q41).**
  - One release, 0.5.2.
  - No per-kind registry: fixtures and hooks first, then delete by area.
  - `ec303eb3` stays unlanded, and AF-45 is narrowed.
  - Procedural `.afgraph` fixtures.
  - Nine acceptance steps.

## 2. Work stages

The order is 0 → A → A2 → (B, C) → D → E → F. Every step is its own green commit.

### Stage 0. Prerequisites

- **AF-45, narrowed (Q25).** Shared recapture triggers for the remaining surface dependents
  (guides, AttachedCurves on guide layers, tissue goals, catalogue regions), plus joint
  re-projection. The trigger set:
  - source replaced
  - surface topology changed
  - graph structure changed
  - graph rebuilt
- The fix `ec303eb3` stays on the branch history and is not landed.
- **Done 2026-12-08:** the reconciler and four strategies (see
  [architecture_052.md](../architecture_052.md) §6, "Implemented in stage 0"). The two graph
  triggers and the re-project outcome land with joints in stage C. The transitional child-SCP
  and AttachedPoint strategies are deleted in D3 and D5.

### Stage A. Test fixtures (Q26, Q41)

1. **The fixture tool.** `tools/make_graph_fixtures.py` builds small `.afgraph` files from
   procedural closed meshes (capsule, box, a branched shape) through the real pipeline:
   prepare, MCS, prune, surface. It commits them under `tests/data/graphs` and `examples`.
   The files are rebuilt whenever the `.afgraph` format changes (version 3 in stage B).
2. **The test helper.** A helper adds a fixture as a graph SCP.
   - About 54 test modules create LOFT, BODY or SEGMENT_CHAIN SCPs only as fixture geometry
     for unrelated features, and about 26 import meshes.
   - Move them to the helper while the old kinds still exist, so that stage D deletes only
     the tests of removed behaviour.
3. **The already-broken old calls.** Port tests, tools and examples that call
   `anchor.create(parent, role)` or `fiber.create(bindings)` to the guide paths. Delete what
   can't be ported, and report it. The known callers:
   - **Tests:** `test_tissue_anchor_material.py:21,67`, `test_tissue_retarget.py:103`,
     `test_skin_ownership_workflow.py:48`, `test_tissue_fiber_material.py:24`,
     `test_routed_surface_consumers.py:30`, `test_routing_conversion_preference.py:156`,
     `routed_surface_scene.py:41,57`.
   - **Tools:** `tissue_retarget_acceptance.py:35`, `tissue_shapes_acceptance.py:54`,
     `tissue_routing_scene.py:19`, `skin_source_portable.py:17`,
     `skin_foundation_acceptance.py:127`, `skull_construction_fixture.py:38`,
     `solver_routing_acceptance.py:88`, `experiments/routed_sampling/scene.py`.
   - **Examples:** `examples/construction.json:15-23`, `examples/mirroring.json:11`.
- **Done 2026-12-08: items 1 and 3.** The fixtures are committed in both folders, and the
  old calls are ported, with nothing deleted. Item 3 used the construction attach commands,
  not the guide paths, because the callers test attachment to a parent with a role (see the
  task record, "Stage A"). 15 tests in those modules still fail as they did before, and wait
  for D5.
- **Done 2026-12-08: item 2. Stage A is complete.** Every test that used a cube import or an
  old kind only as geometry for a surviving feature now adds a graph fixture (a `small_box`
  was added for child bones). On inspection, far fewer than the estimated 54 modules used
  the old kinds as plain geometry. Most create a BODY from curves to test the SCP consumer
  itself, which stage D removes with `curve_consumers`. Two findings move to later stages
  (see the task record, "Stage A"): the shipped examples (D part 1) and one deletion test
  (B2).

**Rejected (Q10): a per-kind behaviour registry before deletion.** It would live only a few
weeks before collapsing into the graph SCP's module. The coupling map in the task record
serves as the deletion checklist instead.

### Stage A2. Hooks become a standalone feature (spec §6)

Build this before stage D removes `SCP.deformers`, `Deformer` and `Target`, so hooks never
lose their home.

1. **The model.** `core/hooks.py` holds:
   - `Hook`: name, `matrix`, and `follow` (nothing, or one graph control as SCP id plus
     control identity)
   - `HookBinding`: target object id, element reference (graph control identity; Curve point
     or handle `"<point>:point|left|right"`; Point id), `weight`, and the `bind` transform
     captured at link time
   - the hook's own `strength` and `enabled`

   Radius, centre, falloff, custom curves, `uniform`, `invert`, `indices` and `restrict` are
   not carried over (Q30).
2. **Hookable elements (Q43).**
   - graph controls
   - control points and handles of free Curves (not guided, not Fiber)
   - free Points (not guided Points or Anchors)

   Validation refuses guide-derived objects and tissue VCPs.
3. **Evaluation (Q28, Q29).** Each hook contributes at evaluation and never writes authored
   data:
   - **Graph controls:** add (hook transform relative to bind) to the control's position after
     authored edits and driven values. The hook's scale multiplies the cross-section scale.
     This happens before skinning, so the mesh, graph-attached children and surface
     dependents follow.
   - **Curve points and handles:** applied to the curve's control records before sampling.
     This replaces the CURVE-stage path in `construction_evaluator.deformed_path` for free
     curves.
   - **Points:** applied to the evaluated position.
4. **Dependencies.**
   - A hook is a producer for each target object: `dependency_graph` :97/:151,
     `object_registry` :119–151 and `core/deformer_references`.
   - Hook frames keep using `control_frames` and `control_tasks`.
   - The `HookStagePolicy` workload entry moves to the hook.
5. **Operations.** Move these out of `deformer_operations` and `control_operations` into
   `hook_operations`:
   - create at the selection centroid
   - link and unlink elements
   - weights
   - strength
   - follow
   - reset bind

   Each is one undoable change.
6. **Lifecycle (Q33).**
   - If a Graph-stage edit removes a bound control, that binding is dropped and reported.
   - A graph rebuild moves each binding to the nearest control at rest and lists it in the
     review.
   - Deleting a target object removes its bindings.
7. **Mirroring (Q34).** Keep the existing rule: a hook joins its targets' mirror rule through
   its dependencies (`mirror_resolution` :52, now reading hook bindings), and its instance is
   a read-only reflection.
8. **Desktop (Q32, Q44, Q45).**
   - **Bottom-bar tool:** selecting anything hookable shows it. It opens a floating panel
     with a searchable list of existing hooks to link, and "New hook".
   - **A Hooks section** in the SCP, Curve and Point inspectors lists the hooks bound to that
     object, with weight and strength fields and unlink.
   - **A Hooks tree category.** Hooks can be selected in the viewport. The hook inspector
     shows transform, follow (eyedropper) and every bound element with its weight.
   - These replace the hook parts of `DeformerStack.qml`, `ModifierCard.qml` and
     `ControlInspector.qml`.
9. **Tests.**
   - Weighted motion of each element type.
   - Additivity: disabling the hook restores the authored shape.
   - Follow a graph control.
   - Mirror reflection.
   - Drop and rebind on structure change.

**Done 2026-12-08 (first part):** free Curves and free Points are hookable, with items 1, 3, 4,
5 and 7 for those elements (see the task record, "Standalone hooks"). The hook is
transitionally the `Control` record of kind `HOOK` until stage D renames it. Graph-control
hooks, `follow`, the lifecycle (item 6) and the desktop (item 8) wait for `ControlKey`
(stage B1).

**Done 2026-12-09 (second part):** graph-control hooks, `follow` of a graph control and the
lifecycle (item 6), with tests. Differences: a rebuild lists the moved bindings in the apply
result rather than in the review, and a jointed child's pose now depends on its parent's
geometry in the dependency graph, so a follow through a joint is refused as a cycle. The
desktop (item 8) is next, before stage D part 2.

**Done 2026-12-09 (desktop, item 8):** the Hook tool and panel, the Hooks inspector topic,
the hook inspector (effect, follow with eyedropper, moved elements) and hooks listed under the
graph SCPs they move. Differences: the "Hooks tree category" is the existing "hooks" viewport
category plus the tree placement, and a hook inside a bone is selected with Alt-click; it is
not drawn in front of the bone. The deformer stack's Hook entry is removed; legacy deformer
hook cards remain until part 2.

### Stage B. The graph SCP as an editable document object (spec §3, §4)

1. **`.afgraph` version 3 (Q13, A2).** Persistent control identities are derived from the
   immutable raw graph, not stored: an end or junction control is its raw key node; a mid
   handle is its branch's two key nodes plus its ordinal, falling back to the nearest by arc
   length when a merge shifts the ordinals. Control values are keyed by `ControlKey`. Refuse
   version 2. Rebuild the fixtures from stage A.
2. **Storage split (Q27).**
   - The asset keeps the prepared mesh, the raw graph and the Prepare settings.
   - The SCP gains document fields: detail level; pin, remove and merge rules; control edits
     (slides, displacements, scales); and surface settings (`faces`, `smooth`).
   - The baked mesh is a derived result.
   - Once an edit to these fields rebuilds the SCP, port
     `test_deletion.test_delete_during_child_construction_finishes_surviving_geometry` to
     it. The test deletes a parent while its LOFT child rebuilds, and no graph SCP edit
     rebuilds yet (an import is not comparable: deleting the parent obsoletes it).
   - "Add to document" and "Edit in graph editor" translate between the editor state and the
     two parts.
3. **Entry points (Q14).**
   - "New SCP from mesh…" in the main window opens the editor with the mesh loaded.
   - Adding a `.afgraph` file stays.
   - Import mesh is removed (see D part 1).
4. **Edit in graph editor (Q5, Q18).**
   - Open a document bone in the editor window.
   - Apply back as one undoable change that re-bakes the mesh and raises the stage 0 triggers.
   - While the editor holds the bone, viewport editing of it is disabled.
5. **Graph in the main viewport (Q5, Q17).**
   - A tree-row icon toggles graph display per SCP.
   - Controls can be picked, and the workbench gizmo slides, moves and scales them as in
     Shape mode. Each finished drag is one undoable change.
   - The SCP re-skins live during a drag. Graph-attached children are placed live from graph
     frames. Surface dependents update according to the SCP's update mode.
6. **Property channels (Q51).**
   - Expose each control's displacement x/y/z and cross-section scale in `property_catalog`
     as numeric properties.
   - Path `["construction", "controls", <ControlKey>, field]` (A8). Drivers write the
     authored value under the existing writer ownership; there is no separate driven layer.
   - Driven channels are read-only in the editor and the viewport (`parametric_policy`
     readonly rule).
   - Hooks add on top of the (possibly driven) authored values.
7. **Graph frames for evaluation.** Publish per-control and per-sample frames from the stored
   graph and edits, at rest and deformed, as owned evaluation inputs. MCS never re-runs.
8. **Speed (Q35, A12).** Measure a drag frame on the fixture: the bone plus its graph-attached
   children must take under 50 ms. Report the result. The drag reuses the Live inline policy
   (64 entities, 2 ms) for `graph`, `geometry`, child `pose` and following hooks; if deform
   misses the budget, demote `geometry` alone to the worker.

**Done 2026-12-08: item 1.** `.afgraph` version 3 keys control values and the FK root by
`ControlKey`; versions 1 and 2 are refused and the fixtures are rebuilt (see the task record,
"Persistent control identity"). A mid handle's key gains `via` only on parallel branches.

**Done 2026-12-08: item 2.** `SCP.construction` holds the construction, evaluation derives the mesh
through the runtime cache, and `graph.update` edits detail and surface sizes; the deletion test
is ported (see the task record, "Storage split").

**Done 2026-12-08: items 3 and 4** (GUI inspected 2026-12-09 with item 5). "New SCP from mesh…"
opens the editor's mesh dialog; "Edit in graph editor" holds the bone, and Apply writes it back
as one undoable change. The stage 0 triggers on Apply wait for joints (stage C) and the
topology assessment (C8) (see the task record, "Entry points and Edit in graph editor").

**Done 2026-12-08: item 6.** Control channels at `["construction", "controls", <key>, field]`;
the construction keeps the built graph's key set for validation and discovery (see the task
record, "Control channels").

**Done 2026-12-08: item 7.** Native per-sample frames and rigid control frames by `ControlKey`,
read per SCP from the cached built graph; the `graph` port joins the evaluation graph with its
first consumer in stage C (see the task record, "Graph frames").

**Done 2026-12-09: item 5**, with the GUI inspection of items 3–5. A tree-row toggle shows a bone's graph in
the viewport; a picked control drives the workbench gizmo, and each drag is one transaction of
`graph.controls.set` updates. Graph-attached children follow with joints (stage C) (see the
task record, "Graph in the main viewport").

### Stage C. Graph-to-graph attachment (spec §5)

1. **Domain.** The SCP `Attachment`
   ([core/entities.py](../../src/anthroforge/core/entities.py)) becomes the joint record:
   - parent control identity and child control identity
   - the rigid relative transform between their frames, captured at rest
   - `follow_rotation`
   - `parent_instance`, for mirror-instance parents
   - `manual`, true when picked by eyedropper

   The parent and the child must both be graph SCPs. A grouping parent means no joint (Q22).
2. **Automatic choice (Q19).** The closest parent–child control pair in space at rest, over the
   Shape-mode controls (end and junction keys, mid handles).
3. **The joint frame from the lever arm (Q6).** The joint direction (graph point to joint) is
   the primary axis, and the branch tangent is the secondary axis.
4. **Placement.** Child = parent × parent control frame × relative transform × inverse child
   control frame. It runs on graph frames before any mesh is regenerated.
5. **Propagation and kernel.**
   - Add a graph frame rule in `core/attachment_graph.py` and in `operations.hpp`
     `resolve()`/`place()`, with CPU and CUDA paths.
   - Lay out the record inside the existing 28 doubles (A10): the two control indices as
     integral doubles (resolved from `ControlKey` in Python at dispatch, as triangle
     addresses are stored today), the 16-double relative transform, and the rest set to
     zero. The pair row keeps its five ints.
   - Parents publish their control frames (the `graph` port, A4) into a new frame buffer
     beside the pose slots.
   - Update the `attachment_math/README.md` tables.
6. **Overrides (Q20).**
   - Two eyedropper fields, Parent node and Child node, replace the Anchors page.
   - While an eyedropper is active, both graphs are shown.
   - A pick recaptures. Reset returns to automatic.
   - If a picked control disappears, the joint falls back to automatic, with a report.
7. **Structure changes and rebuilds (Q4, Q16).**
   - Graph-stage edits re-project joints through persistent identities.
   - A Prepare-stage rebuild recaptures with the automatic rule at the current pose, clears
     manual picks and lists them in the review.
8. **Topology assessment (Q15).**
   - Prepare changes, `faces`/`smooth` and Replace source assess the new surface and list the
     guides, catalogue regions and guide-bound items they would break, for approval.
   - There is no hard lock.
   - Surface dependents are no longer counted by the lock in
     `construction_policy.topology_dependents` for graph structure edits.
9. **Mirror instances (Q23).** Reflected graph frames (`S R S`), with a handedness check.
10. **Tests.** CPU and CUDA parity on the prototype invariants:
    - the joint stays seated exactly
    - the L4 body control ×1.3 changes the spacing from 31.7 to 36.8 mm
    - the lever-arm frame removes the 31° swing

**Done 2026-12-09: items 1–5, 9 and 10.** `SCP.joint` names the two controls; the binding keeps
the joint point in both control frames and the relative turn. Capture picks the closest pair, and
every SCP child capture goes through one entry point. The kernel's `GRAPH` rule (ABI 7) reads the
parent's published control frames on CPU and CUDA, and dispatch resolves the indices and the
child's current frame. On real L3–L5 the joints stay seated within 1e-13 mm, a 5 mm handle lift
next to L4's joint leaves L4 unturned (the tangent frame turned 8.18°), and L3's joint control
×1.3 widens the spacing 30.37 → 33.81 mm. The `graph` port is still stood in for by the geometry
ports; items 6–8 and the B8 measurement remain (see the task record, "Graph-to-graph joints").

**Done 2026-12-09: items 6 and 7.** `joint.pick` and `joint.reset`; the Parent node and Child
node eyedroppers on the Anchors page, with both graphs shown while picking; surface anchor
settings refused on a graph pair; the origin move landing on the joint. A structure edit keeps
joints whose nodes survive and rejoins the others, and after a Prepare rebuild every joint
touching the bone, at the closest nodes where they stand, with a report in Apply's notice (see
the task record, "Joint overrides" and "Joint re-projection"). The review rows wait for item 8.

**Done 2026-12-09: B8 measured.** A parent control drag frame with eight jointed children takes
34 ms (median; 23 ms without children), under the 50 ms budget, so `geometry` stays inline (see
the task record, "Drag speed with graph-attached children").

**Done 2026-12-09: item 8.** An edit that gives the bone a new surface (a Prepare change or a new
`faces`/`smooth`) is assessed before it applies: `graph.replace.assess` builds the proposed bone
on the worker, compares the surfaces and lists the surface dependents it would break in the
shared replacement review, now opened from the graph editor window; `graph.replace.apply`
installs it with the approved recaptures as one undoable change, and rejoins the joints after a
rebuild. Any other edit applies at once. `graph.apply` and `graph.update` refuse an unassessed
breaking edit. Replace source rejoins the joints touching the bone too. Graph edits never
consulted the topology lock (it covers curve and primitive sampling), so nothing locks them
(see the task record, "Topology assessment for graph edits").

**Stage C done 2026-12-09.** Two items stay open, by decision: the `graph` evaluation port
(joints read the parent's published control frames through the geometry ports, which B8 shows
fast enough), and a registered joint strategy (see architecture §6, "Deviation").

### Stage D. Remove by area

Each part is its own green commit.

**Order changed 2026-12-09: mesh import goes with part 3.** Since stage C, graph pairs join at
nodes and refuse surface anchors, so SCP surface attachment is tested only through imported
meshes (the `cube_assembly` fixture and about 15 other cube imports). Removing the IMPORTED kind
in part 1 would break part 3's tests before part 3 deletes them. Part 1 removes BODY, LOFT and
SEGMENT_CHAIN; the IMPORTED kind, `import_mesh` for mesh files and the Import mesh menu go with
SCP surface attachment in part 3.

**Part 1. The other SCP kinds and mesh import.**

1. **Creation entry points.**
   - **Application:**
     - `importing.import_mesh` and `imported_entity`'s IMPORTED branch (`importing.py:28-72`)
     - `primitive_operations.create`/`default_primitive`
     - `curve_consumers` (body from guide)
     - `scp_splitting` (split along guide)
     - `segment_operations`
     - the SCP curve and piece editing in `primitive_operations` :200–285 (`point_remove`,
       `curve_split`, `curve_add`, `curve_remove`, `curve_order`, `piece_update`)
   - **Desktop:**
     - the Import mesh menu and dialog
     - `authoring.createBodyFromGuide`/`create_arguments`
     - `construction_creation.create` for BODY, LOFT and SEGMENT_CHAIN
     - the `authoring_state` split checks (:195–215)
     - `body_guide_span`
   - **QML:**
     - `BodyFromGuide.qml` and the create menu entries
     - `Main.qml` :170 ("Split body along guide")
     - the "Ends connected by a Hook" split result in `SelectionTools.qml` :105–109
     - `WorkbenchToolStrip` :163/:166
   - The command and API names those operations registered, and `docs/authoring_api.md`.
   - **Examples.** Ten shipped scripts import `examples/primitives/cube.obj` (`assembly`,
     `automatic_routing`, `branched_curves`, `construction`, `mirroring`, `painting`,
     `primitives`, `reconstruction`, `skin`, `tissues`). Port them to the
     `examples/graphs` fixtures, or delete the ones that only show removed kinds.
2. **Type-related data** in `core/construction.py`.
   - Delete:
     - `PrimitiveParameters` (`kind`, `pieces`, `samples`, `strips`, `start`, `span`, `caps`,
       `chain`)
     - `Primitive.curves`
     - `ResolvedPrimitive`
     - `MESH_KINDS`, `from_mesh` and `validate_family`
     - `BodyPiece`, `body_closed` and `cyclic(curve, primitive)`
     - `core/segment_chain.py`
   - The SCP's construction becomes its graph asset plus the authored graph fields
     (stage B2).
   - Also delete:
     - the legacy `SCP.asset` field and `construction_codec.migrate_imported`
     - piece identities in `construction_validation.identities` and in
       `document_index.primitive_references`
   - `Curve.start`/`Curve.span` are read only by `consumed_paths`, `curve_sources` and
     `scp_splitting`. Verify that no Surface or Fiber reads them, then delete them.
     `CurveUse` stays: Surfaces use all its fields.
3. **Behaviour modules emptied by the removal.**
   - Delete:
     - `consumed_paths`
     - the SCP parts of `curve_sources` and `curve_independence`
     - `curve_consumers`
     - `primitive_sampling`
     - `segment_operations`
     - `scp_splitting`
     - the BASE and curve branches of `component_buffers`
     - the family branches of `construction_scheduling`, `reconstruction_regions` and
       `construction_copy` :40–46
     - the per-kind checks in `construction_capabilities`, `editing_queries` and
       `consumed_paths`
     - the four duplicated topology comparisons (`skeleton_correspondence` :47,
       `variant_correspondence` :48, `reconstruction_correspondence` :33, `property_writes`
       :96–103), which reduce to source identity plus mesh content
   - Keep the SCP-independent parts of `dependency_graph` :99, `object_registry` :187 and
     `core/curve_consumption`, which serve Surfaces.
4. **Native code.**
   - Delete `native/src/curve_body.cpp` (`af_body_base`, `af_body_base_geometry`),
     `curve_deform.cpp` (`af_curve_deform`), `loft.cpp` (`af_loft`, `af_loft_geometry`) and
     `segment_chain.cpp` (`af_segment_chain`), with their CMake entries and exports.
   - Delete `native/bodies.py` (also `af_curve_path`; check for other users first),
     `native/segment_chain.py`, and `loft`/`loft_arguments` in `native/construction.py`.
   - Keep `curve_surface.cpp` and `native/curve_surfaces.py`, which build the Surface loft.
5. **Desktop and QML.**
   - `PrimitiveInspector.qml`: remove the Sampling, Body fit, Base topology, Segment chain and
     Guide & points pages, and the curve sampling-range controls (:112, :142–144).
   - Remove `SelectionTools.body`, the kind entries in `DisplayNames`, the `InspectorNavigation`
     defaults, and the kind in `scene_projection` :22 and `scene_state` :38.
   - `Main.qml` :23: `replacingGraph` becomes unconditional.
6. **Properties.** Remove the old primitive paths from `property_catalog` :17, and the
   matching descriptors and readonly rules in `parametric_policy`. The new control channels
   come from stage B6.
7. **Example scripts.** Delete `examples/primitives.json` and `examples/segment_chain.json`.
   Rewrite `examples/issues.json` with fixture bones. The `LOFT` in `examples/tissues.json`
   is a `surface.create` and stays.
8. **Tests.** Delete `test_segment_chain`, `test_segment_material`, `test_scp_splitting`,
   `test_body_closure`, `test_primitive_parity`, `test_primitives` and the import-mesh tests,
   reviewing each first. Adjust `test_primitive_lifecycle`, `test_construction_*` and
   `test_symmetric_construction`.

**Done 2026-12-09: part 1** (see the task record, "Stage D part 1"). Differences from the list
above:
- IMPORTED, `import_mesh`, the Import mesh menu, the legacy `SCP.asset` migration and
  `MESH_KINDS` stay until part 3.
- `consumed_paths` and `curve_consumers` stay, now Surface-only.
- `af_path_body` stays (an experiment script uses it).
- `test_primitives` keeps its two lattice and Hook math tests.
- GUI acceptance tools that still create bodies are listed in the record and ported after
  part 4.

**Part 2. Deformers other than Hook, and thickness (Q8).**

1. **Data.** Delete from `core/construction.py`:
   - `Deformer`, with `validate_deformer_settings`, `validate_geometry_modifier` and
     `validate_membership`
   - `Target` and its stages
   - `Control` (its hook use moves to `Hook` in A2), including the lattice fields `points`,
     `resolution`, `interpolation`, `outside`, `weights` and `validate_cage`
   - `core/shrinkwrap.py`. `SurfaceReference` stays.
   - `Thickness`, and the `SCP.thickness` and `SCP.deformers` fields
2. **Behaviour.** Delete:
   - `geometry_modifiers`
   - `shrinkwrap_operations`
   - the lattice parts of `control_operations`
   - the non-hook weight bindings in `component_restrictions`
   - `construction_validation.target`/`primitive_target`
   - the `deformer_operations` remainder
   - `primitive_operations.thickness`
   - the workload `POLICIES` entries `LATTICE`, `thickness`, `SHRINKWRAP`, `SUBDIVISION` and
     `DISPLACE` (`construction_scheduling` :55–62)
   - the stage loop in `construction_evaluator` (`deform`, `apply_binding`, `wrap`, `cage`,
     `mesh_binding`, `applies`)
3. **Native code.**
   - Delete the lattice functions in `native/construction.py` (`lattice_grid`,
     `lattice_resolution`, `lattice_points`, `lattice`, `apply_lattice`, `lattice_arguments`,
     `cage_weight_pointer`), `solidify`/`thickness_arguments`, the shrinkwrap binding, and
     their C++ sources.
   - Keep `hook`/`hook_arguments` if A2 reuses them.
4. **Desktop.**
   - Remove `DeformerStack.qml`, `ModifierCard.qml`, `ShrinkwrapSettings.qml`, the lattice
     pages of `ControlInspector.qml` and the thickness page.
   - Remove the deformer entries in `SelectionTools`, `WorkbenchToolStrip`, `BrowserTreeRow`
     and `InspectorNavigation`.
   - Remove the lattice drawing in `authoring_visuals`, `authoring_lines` and `mirror_scene`.
5. **Tests.** Delete `test_shrinkwrap`, `test_shrinkwrap_parity`, `test_geometry_modifiers`,
   and the lattice, subdivision, displace and thickness tests, reviewing each first.
   `test_skeletal_enclosure_inputs` needs a look.

**Done 2026-12-09: part 2** (see the task record, "Stage D part 2"). Differences from the
list: `Control` keeps its name, kind HOOK only, until the stage E format change renames it;
`af_solidify` and `SolidifySettings` stay for skeletal volumes, and `af_hook` stays as
`weighted_hook` for standalone hooks. A hook is now a registry consumer of the objects it
moves, which the removed deformer edge had provided for shortcut ownership.

**Part 3. SCP surface attachment.**

1. **Data.** Remove from the SCP `Attachment`:
   - `parent_mode`, `child_mode`, `strategy`, `face_lock` and `vertex_lock`
   - the surface `binding`, `material_asset` and `material_domain`

   Stage C1 defines what replaces them. `AttachmentReceipt` keeps the pose capture.
2. **Behaviour.**
   - Delete `core/attachment_strategy.py` and `native/scp_attachment_adapter.py`.
   - Delete the SCP capture in `native/attachments.py` (`capture_binding`, `capture_arrays`,
     `capture_surface`, `capture_options`, `anchor_points`).
   - Remove `operations.parent_anchor`/`origin_if_empty` :85–91 and the surface choices in
     `operations.attachment`/`validate_attachment` :191–216.
   - Remove the SCP-child branches of:
     - `attachment_defaults` and `attachment_candidates`
     - `attachment_copies`
     - the transitional `ChildScp` strategy in `dependent_strategies` (stage 0) and
       `OWNER_BINDING` in `mesh_replacement_policy`
     - `skeleton_bindings`, `assembly_bindings` and `assembly_evidence`
     - `mirror_bindings`, `mirror_attachment_checks` and `scp_surface_parents`
   - Attachment domains (`native/attachment_domains.py`) stay for surface dependents only.
3. **Native kernel (A10).**
   - Remove `HINT` (1) and `FLOW` (2), which only `scp_attachment_adapter` :45–47 produces.
   - Remove `EDGE_FLOW` (4), the chart-tangent path. Checked 2026-12-08:
     `material_frame_adapter` :27–30 produces it only from a `FLOW` consumer, so it has no
     producer once `FLOW` is gone. Remove its flow fields (record 6–11) and the hint (12).
   - Keep `ORIGIN` (0), `EDGE` (3, material frames of Points), `SMOOTH_EDGE` (5, harmonic
     guides), pins, point contributions and the kinetic guide path.
   - Update the CPU and CUDA tables.
4. **Desktop.**
   - `Inspector.qml` :123–170 keeps Parent (with the mirror-instance choice), Follow rotation
     and Recapture.
   - It loses the Anchors page and the Rotation strategy combo, and gains the Parent node and
     Child node pickers (C6).
   - `scene_state`, `selection_view` and `mirror_view` stop publishing the removed fields.
5. **Tests.** Remove the SCP surface-attachment and strategy tests.

**Done 2026-12-09: part 3a** (see the task record, "Stage D part 3a"). Part 3 is split in two:
3a removes SCP surface attachment and keeps imported meshes, whose children now follow their
parent's origin; 3b removes the IMPORTED kind and mesh import, ports the `assembly`-era tests
that still import cubes, and removes the native `HINT`, `FLOW` and `EDGE_FLOW` rules (item 3).
Differences from the list:
- `native/scp_attachment_adapter.py` stays, cut to the two rules an SCP child still has: the
  parent's origin and a graph joint. Without it the joint and origin rows would need a second
  describer.
- `scp_surface_parents` and `mirror_bindings` keep their SCP branches: they resolve the
  mirror-instance parent, which part 3 keeps.
- The skin limb pipeline read the surface anchor pair and the attachment face; it now reads the
  two joined graph controls (`attachment_ends`), and its automatic radius is the child's
  cross-section at its joint control. A child that follows its parent's origin needs an authored
  radius. The inspector's anchor readout and the viewport marker use the same ends.
- The anchor locks went with the anchors: the skeleton replacement's lock finding and its
  checkbox, and the viewport's Pick anchor mode. Origin to anchor became Origin to joint, on the
  Joint page.

**Done 2026-12-09: part 3b** (see the task record, "Stage D part 3b"). Differences from the
list:
- `import` takes only a graph SCP file and refuses a mesh, naming New SCP from mesh; the main
  window's import dialog went with the units and up-axis options. Source replacement takes only
  a graph SCP file. Reconstruction stages still import meshes: they are references, not SCPs.
- `SCP.asset` went with the IMPORTED kind; geometry is read from the accepted result. Opening a
  pre-0.5.2 project with an imported SCP is refused, naming New SCP from mesh.
- The native mesh library also lost its flow capture: `af_capture` no longer takes a flow
  argument, since only the origin capture still calls it.
- Tests that need geometry no graph builds (an open sheet, a self-crossing surface) swap a graph
  SCP's accepted asset in the test (`graph_fixtures.mesh_scp`). Tools that build SCPs from
  arbitrary meshes went: the skull routing scene tools; the exterior placement check lost its
  cavity case.


**Part 4. Shortcut attachment policies.**

1. **Data.** Delete:
   - `AttachmentPolicy` and `DescendantOverride` (`core/shortcuts.py` :11–43)
   - `Shortcut.policy`
   - the `policy` field of shortcut edits (`core/shortcut_edits.py` :32–44)
   - the `graph_contracts` :104 entry
   - the policy reader in `shortcut_codec` :20
2. **Behaviour.** Delete:
   - `shortcut_attachment_evaluation`
   - `native/shortcut_attachment_adapter.py` and `native/shortcut_attachments.py`
   - the `shortcut_capture.effective` and backsolve path (:100)
   - `shortcut_policy_inspection` and the `shortcut.attachment_policy` inspection and
     comparison entries
   - the policy checks in `shortcut_contexts` :33/:89 and `shortcut_operations` :64
3. **Desktop.** Delete `ShortcutPolicies.qml` and its entry in `ShortcutInspection.qml`.
4. **Docs.** Mark the policy sections of [shortcuts_030.md](../shortcuts_030.md) and
   [shortcuts_031.md](../shortcuts_031.md) as superseded.

**Done 2026-12-09: part 4**, before part 3 because the shortcut capture read the fields
part 3 deletes (see the task record, "Stage D part 4"). Differences from the list:
`shortcut_attachment_evaluation` stays, cut to the retained bindings of CH-067, which is a
confirmed contract separate from the policies; the shortcut edit context keeps its bindings and
loses its policy, opening snapshot, owner anchor and capture status. The capture job, the
`shortcut.configure` command, the shortcut anatomy query and its viewport anchor overlay, the
native `af_shortcut_*` exports and the skeleton policy migration tools went too.

**Part 5. Surfaces other objects attach to (spec §8).**

Inventory from the 2026-12-08 search. All five paths were reachable from the UI.

1. **AttachedPoint: removed (Q46).**
   - Delete `core/points.py:24-36` (`AttachedPoint`), `point_operations.attach`/`rebind_point`
     :44–57, and the `anchor_capture` create/bind/copy paths (:41–53, :134–147).
   - Delete the commands `construction.point.attach`/`construction.point.rebind`
     (`command_sets/construction.py:26-27`).
   - Delete the transitional `PointDependent` strategy (stage 0), which replaced the
     AttachedPoint branches in replacement, skeleton and assembly. Remove the remaining branches
     in mirror, copy and evaluation (`point_evaluation`, `anchor_tasks`).
   - **Add "Place on guide"** to `PointInspector.qml` in place of "Anatomical attachment"
     (:26–45). It gives the Point a guide landmark at its nearest position on the chosen
     layer.
2. **AttachedCurve: moved to guide layers (Q47).**
   - `FiberBinding.target/role` (`core/fibers.py:21-30`) becomes a guide landmark per bound
     point.
   - `supports` (:52) and `support_policy` (:54) name guide layers.
   - `fiber_tasks.capture_targets` (:37–47) and `fiber_support_policy` (:36–40) choose
     nearest guide layers instead of SCP surfaces.
   - Pins and repairs (`issues/fiber_pins.py`, `fiber_pin_repairs.py`) check guide layers.
   - **UI:**
     - `FiberCreation.qml` changes its text to say endpoints bind to the nearest guide layer
     - `FiberBinding.qml`, `FiberSupports.qml` and `FiberPinReview.qml` list guide layers
   - Routing obstacles and collision checks keep reading SCP surfaces (Q42).
   - Skin ownership through AttachedCurve bindings (`skin_ownership.py:56-68`) follows the
     guide's contributors.
   - **Design (2026-12-09).** The fiber machinery is generic over `SurfaceReference` and
     `surface_providers`, so the guide layer joins it as a surface role instead of a second
     binding path:
     - `GUIDE_LAYER` names a layer by its id. Its provider is the layer's accepted stage mesh
       in world space (identity frame). Its port is an alias, `Port(<layer id>,
       "guide_layer")`, which `guide_dependencies` makes depend on the layer's real output, so
       a reference needs no document id.
     - The guide mesh follows the skeleton through attachment transport and keeps its topology;
       only a rebuild changes it. Material captures on a layer therefore stay valid through
       skeleton motion, as on a tissue. Bound points also store a `GuideLandmark` (A9), so a
       rebuild recaptures them from the landmark's transported position without review.
     - "Attach curve…" and automatic supports choose the nearest current guide layer; an SCP
       surface is refused as a binding or support. Routing obstacles and collisions keep
       reading SCP surfaces.
     - Rejected: guide landmarks alone, with the free points' supports rebuilt on every guide
       change. The guide mesh's stable topology makes the existing dense support field valid
       without that.
3. **Tissue goals (Q48).**
   - Add a guide-layer role to `SurfaceReference` (`core/surface_references.py:7`).
   - `tissue_region_capture.bind` (:34–42) accepts guide layers and tissue Base/Final. It
     refuses SCP surfaces.
   - `TissueRegions.qml` "Goal target" lists guide layers and tissues.
4. **Catalogue regions (Q49).** `reconstruction_regions.set_region` (:37–50) also accepts
   guide layers. SCP-surface regions stay, and both kinds join the topology assessment (C8).
5. **The surface picker (Q42).** `surface_options` (:5–7) and `SurfaceSelector.qml` stop
   listing SCP surfaces for attachments. These keep reading SCP geometry:
   - routing (`core/routing_obstacles.py:22-25`)
   - collision issues
   - snapping
   - measurements
   - the skin bone source
6. **Mirroring.** `mirror_bindings` (:13–22) maps guide-layer bindings of AttachedCurves.
   Guide Fibers keep `mirror_fiber_captures`.
7. **Tests.**
   - Port the AttachedCurve tests listed in the search (`test_fiber_*`, `test_direct_workflows`,
     `test_assembly_*`, `test_mirror_conflicts`, among others) to guide layers.
   - Port `test_tissue_target_regions` to guide and tissue goals.
   - Delete the AttachedPoint tests or port them to "Place on guide".

**Done 2026-12-09: part 5 item 1** (see the task record, "Stage D part 5 item 1"). Differences
from the list:
- The command is `construction.point.guide`. A guided Point stays a `Point` with `guide`, so no
  new kind was needed; the layer choice appears only when more than one layer is current.
- Tests and tools whose subject was an attached point went with it; guide-layer mirror tests
  come with item 6.

**Done 2026-12-09: part 5 item 2** (see the task record, "Stage D part 5 item 2"). Differences
from the list:
- `FiberBinding` keeps its target and role (`GUIDE_LAYER`, the layer id) and gains the landmark
  as `guide`; the support field is still captured, on the layer's stage mesh. The landmark
  relocates bound points only when a rebuild remeshes the layer.
- Automatic supports no longer add anything: a layer spans every bone. The policy field stays
  readable until format v3; the Automatic supports checkbox went.
- The surface picker already lists only guide layers and tissues (item 5 for fibers).

**Done 2026-12-10: part 5 items 3 to 6** (see the task record, "Stage D part 5 items 3 to 6").
Differences from the list:
- Goals and catalogue regions reuse item 2's `GUIDE_LAYER` role; no second role was needed.
- SCP-surface catalogue regions join the graph reshape review as "redefine" rows. They are
  project metadata, so the proposal carries the regions it was made against. Replace source
  (`mesh_replacement`) does not list them yet; region inspection still reports the changed
  topology there.
- Items 5 and 6 needed no further code: item 2 already narrowed the picker, and
  `mirror_bindings.kept` keeps guide-layer bindings.

**Part 6. Other places milestone 3 makes moot.**

- **Topology lock messages.** "Topology locked by child or surface attachments" is replaced by
  the topology assessment (C8).
- **Component editing of SCP vertices.** `stable_geometry_members`, the BASE and curve
  component groups, and curve memberships go. Vertex selection stays for painting. Hooks
  select graph controls, curve points and Points.
- **Copying a subtree between projects** (`assembly_copy`, `curve_copy_resources`) copies
  joints and hooks, with no surface rebasing for SCPs.
- **Recapture** for SCPs re-captures the joint at the current pose.
- **Checked and kept:**
  - global attachment release and toggle
  - `update_mode`
  - the skin pipeline
  - muscle painting
  - guide attachment to SCP surfaces (milestone 4 revisits it)

**Done 2026-12-10: part 6.** Earlier stages had already removed SCP vertex component groups
(only the read-only VERTEX buffer for painting remains), surface rebasing in subtree copies,
and recapture beyond the joint (`scp.recapture` re-captures at the current pose, covered by
`test_graph_joints`). The topology lock now counts only records bound to a surface built from
the edited curve; SCP children follow by joint, so they no longer lock (message "Topology
locked by surface attachments").

**Part 7. Documentation.**

- Mark [primitives_012.md](../primitives_012.md) and [construction_020.md](../construction_020.md)
  as superseded for SCPs.
- Update [architecture.md](../architecture.md), [authoring_api.md](../authoring_api.md)
  (including :219, :240, :301–302, :708–710, :1052–1072 on SCP surface paths) and
  [quickstart.md](../quickstart.md).
- Record the old and new approach, the evidence and the rejected options, per AGENTS.md.

**Done 2026-12-10: part 7.** `primitives_012.md` and `construction_020.md` carry superseded
notes; `authoring_api.md` (attachment roles, tissue goals, catalogue regions), the quickstart
(its primitive section is now "Bring in bones and attach") and `architecture.md` (nearest
guide-layer policy, removed SCP construction and deformers) are updated.

### Stage E. Project format and project-to-project workflows

- **Project format.**
  - Raise the project format version.
  - `storage.READ_VERSIONS` holds only the new version.
  - `storage.project_version` (:97–99) stops choosing between 14 and 15 by kind.
  - Older projects are refused with a message naming 0.5.1 as the last build that opens
    them (Q12).
  - Delete the legacy readers: `object_codec` `attached_point`/`attached_curve` (:28–112),
    the old forms in `tissue_codec` (:26–68), and `migrate_imported`.
- **Update Skeleton from Project and Import Anatomy from Project (Q50)**, adapted:
  - copy the graph asset plus the authored fields
  - joint recapture or re-projection in place of bone-to-bone surface review
  - no face or vertex lock review
  - required hooks copied once
  - rebind review only for guides, AttachedCurves, tissue goals and catalogue regions
  - reconstruction comparisons by source identity and mesh

**Done 2026-12-10: stage E** (see the task record, "Stage E"). Differences from the list:
- The format is version 16; `storage.require_version` is shared by opening and by Import
  Anatomy, and names 0.5.1 for older projects.
- `migrate_imported` and the attached-point readers were already gone (stage D); the
  `SurfaceBinding` type and its reader went now. Decoders keep field defaults, which cost
  nothing for version 16 files.
- AttachedCurves need no rebind review in either workflow: their guide-layer bindings keep
  the layer id and are relocated through their landmarks when the destination's guide mesh
  differs. Bone-to-bone surface review and its tests went with SCP surface bindings.
- Import Anatomy copies the hooks bound to the selection once, keeping only the selected
  bindings (`assembly_selection.required_hooks`); hook elements joined the copy contracts.
- Not re-verified in this stage: reconstruction comparisons by source identity and mesh.

### Stage F. Qualification and release (spec §11, §12)

- **Automated:** the full suite against the environmental baseline, with the procedural
  fixtures. CPU and CUDA attachment parity.
- **GUI acceptance:** extend `tools/graph_scp_document_acceptance.py` to the nine steps of
  spec §11, on the sacrum, L5–L1 and both hips (local BodyParts3D meshes, not committed).
- **Speed:** measure and report the drag frame.
- **Release:**
  - Squash onto `main` and tag `0.5.2`.
  - Build with Branch Builds Quick into `dist/0.5.2/AnthroForge.dist`, and refresh the
    source zip.
  - Run a Full RC qualification only if the user asks for it.

**Done 2026-12-10: stage F qualification** (see the task record, "Stage F"); the release
waits for approval. Differences from the list: the acceptance is a new tool,
`tools/graph_attachment_acceptance.py`, that reuses the bring-in steps of
`graph_scp_document_acceptance.py` rather than extending it, and caches the built bones
(`--reuse`) so a rerun skips the editor builds.

## 3. Risks and limits

- **Fixture churn.** Up to about 80 test modules depend on the old kinds as fixtures (54 that
  create old kinds, 26 that import meshes, with some overlap). Stage A moves them first.
- **Persistent identities** (B1, A2) are the riskiest new piece. Joints, hooks and property
  drivers all reference control identities. Derived identities avoid threading ids through
  the editor's prune, merge and slide code, but a merge that changes a branch's handle count
  resolves mid handles by nearest arc length, which the assessment must show.
- **The Prepare-stage rebuild** loses identities by design. Recapturing with the automatic
  rule may choose a different pair than the user expects, so the review must show it.
- **Live viewport editing** has to meet the 50 ms budget with the skinning, child placement
  and hook evaluation on each frame.
- **Existing limitations remain** (numbered as in the task record's limitation list):
  - no twist (1)
  - joint and surface disagree by 2–5 mm under radial scale (3)
  - no explicit joint gap (4)
  - flat bones (7)
  - linear blending pinches (8)

  Hooks now act through graph controls, which removes them from limitation 9.
