# Computation inventory and approach history

This is the maintained register of **what AnthroForge computes, how it computes it,
and why an approach changed**. Update the current inventory and add a change record
in the same change set as the implementation. A passing solver return is not proof
that a shape is correct; records must connect the observed problem to the actual result.

[Muscle Paint](specification_muscle_paint.md) uses native geodesic capture,
adaptive rail placement and sampled loft validation. See CH-108 and CH-110.

The [guide compiler](../src/anthroforge/application/guide_build_plan.py)
orders ordinary extensions, sibling passes and explicit [batches](guide_batches.md).
See CH-107 for batch generation and CH-106 for numerical behavior and validation.
CH-116 covers [Connect chains](guide_batches.md#connect-chains), which adds
clipped bridge volumes to those batches. CH-117 covers the graph inputs
used to locate joints and the scheduling of independent contour work.
CH-118 covers resident collision candidate searches, contact page ownership
and recovery when a skeletal extension runs out of GPU workspace.

Initial inventory: **0.2.2**, source `a93b5149e853eefd71a7875a3885a3a68a1d4a3a`,
2026-10-20. The historical entries below are backfilled from identified implementation
and qualification records, not a claim to reconstruct every earlier commit.
Subsequent entries must record every computational approach change.

0.4.6 attachment work replaces ordinary SCP/guide placement with one mathematical
graph and CPU/CUDA executor; structural guide construction remains separate.
Canonical per-vertex guide bindings are durable schema-13 resources. Ordinary
edits transport and fully validate before existing coordinated publication; failed
candidates retain the accepted guide. Correction and guide-to-VCP migration remain
deferred. See [implementation and qualification](tasks/attachment-guide-046-implementation.md)
for parity evidence, domain semantics, rejected edit experiments and delivery status.

New layer-0 guides capture inverse-square contributor weights and nearby indexed vertices
on every contributing SCP. ABI 3 executes frame pairs and optional reductions on CPU
and CUDA. Worst measured depth fell 31.6%, while large Sternum edits crossed more
bone triangles. See the [capture rule and full comparison](tasks/weighted-guide-attachment-integration.md).

Current observational shortcut work is recorded in CH-068 (R01/R02 and A01 presentation).
It leaves numerical evaluation and scheduling policy unchanged.

Automatic skin targets (2026-11-27) extend R01/R02/R03/R04/R06 with exclusive Draft/Final
planning, applied builder configuration and immutable AVBD prefix checkpoints. The dated
record below describes preserved solvers, replay equivalence and qualification limits.

CH-098 updates R02/R04/R06/R07 with semantic camera invalidation, shared readiness caching,
owned worker preparation, bounded desktop completion and builder-owned CPU admission.
R03 history/publication contracts and existing numerical kernels remain unchanged.
See [the execution audit](main_thread_cpu_audit.md) for measurements and remaining main-thread work.

Whole-skeleton update preparation (0.4.2, in progress, 2026-10-29) extends R01/R02,
A01–A03 and resource publication. It evaluates an owned candidate through the existing
coordinator and production attachment/path/tissue/skin evaluators. The live document is
unchanged until reviewed adoption. No propagation, routing, inflation or stacking kernel
is replaced. The initial candidate rebuilt all copied geometry and recaptured every bone.
The unchanged 96-muscle fixture exposed unnecessary Boolean connectivity changes: saved
and rebuilt Thumb both have 415 vertices/826 triangles, but ordered native topology differs.
Candidate output reuse now requires unchanged definitions and accepted input revisions;
it retains the saved payload and publishes translated provenance only after that proof.
Prepared stages are not evaluated a second time during downstream traversal. Bone recapture
is skipped only when production propagation already reproduces the requested pose, using
the existing numerical roundoff equivalence policy. The identical full skeleton now prepares
without blocking rebinds, with two explicit recapture findings still requiring review.
Focused regression tests and offscreen application loading pass; full production shape,
timing, memory, stale-input and portable acceptance remain pending. See
[task record](tasks/skeleton-update-042.md) for evidence limits.

## Scope and reading guide

0.4.0 is qualified and accepted; see the skin stage and whole-body records below.
The 0.4.1 audit corrections and portable qualification are complete.
The existing addon remains the numerical baseline.

0.4.2 extends advisory inspection (Q05, G03, A01–A03), not production geometry:
native extents/section spans, scale/topology metrics, existing preview/confirmed placement
witnesses and bounded qualified-volume samples. See the dated record below.

The inventory groups operations by computational responsibility, rather than listing
every function, command alias or UI button. It includes numerical construction,
interactive geometry queries, evaluation coordination and supporting workloads.
Rows have permanent IDs; add IDs without renumbering or reusing old ones.

- Numerical geometry, fitting, optimization and repeated geometric queries run in
  the existing C++ library. Python supplies owned inputs, application policies and
  publication. Some fixed-size camera/UI arithmetic remains in Python.
- Qt/GPU rendering and Pillow image decoding are distinct supporting computations;
  they are not anatomical solvers. Scheduling policies are Python application logic.
- Fiber is a Curve with anatomical bindings. Membrane is a Surface made from Fibers.
  They reuse curve/surface engines rather than duplicating them.
- Tissue Base, Rest, Intrinsic, Plan and Final are separate evaluation stages.
  Muscle/fat classifications select defaults, not different evaluators.
- Test links identify maintained validation entry points. They do not claim that
  every possible input is valid or that this documentation task reran those tests.

Current behavior is governed by the [primitive](primitives_012.md),
[curve/fiber/surface](specification_020.md), [routing workflow](specification_021.md)
and [tissue](specification_022.md) specifications. See
[architecture](architecture.md) for ownership and [validation](development_status.md)
for qualified builds. Historical UI/version statements in linked task records are
evidence for those revisions, not current workflow instructions.

## Current computation inventory

The [0.6.1 guide queue](tasks/guide-construction-061.md) owns ordered
enclosures, combined tissue displacement, restart validation and terminal
material transfer. The earlier layered workflow is historical.

Additional active authoring/inspection work for T09, K01 and Q05 is recorded in CH-024/025.
Nearest attachment queries (A01–A03) exclude numerically unusable triangles from their
transient spatial index while preserving original material indices; see CH-032.
0.2.4 changes are recorded in CH-039–044: prepared inspection presentation and result
provenance; incremental native collision evidence (Q03); exclusive stacking leases (K01);
fixed-variable elimination/direct box bounds with original KKT checks (T11); immutable
material frames/operators and per-column profile coefficients (T02–T04); draft internal
envelope sides with fully prepared publication (G02/T05); bounded profiler ownership.
The numerical objectives, topology, retained bindings and acceptance rules stay unchanged.

The skeleton-controls migration qualifies CH-059–064: affine channel preservation (G03),
compatible base/rest tessellation (G02/T02–T05), Bézier Parametric interpolation (E02),
temporary attachment scope (A01/R03), evaluated-output formula batch boundaries (R02),
snapshot formula indexes and scale-specific prerequisites (R01/E01), and effective-policy
reads during pose batching (A01/R02). These changes retain the existing coordinator,
native algorithms and retained material-binding semantics. Final evidence is below.

### Meshes, primitives and deformers

| ID | Computation and current approach | Owning implementation | Validation entry point |
| --- | --- | --- | --- |
| G01 | Mesh import: parse OBJ/STL/PLY, convert units/axes and construct owned canonical mesh data. | [mesh_io.cpp](../native/src/mesh_io.cpp) | [import formats](../tests/test_import_formats.py) |
| G02 | Mesh preparation: polygon triangulation, topology reuse, joins/deformed copies, bounds, normals, spatial acceleration and render chunks. Generated quads choose a non-overlapping initial diagonal. Geometry-only intermediates finalize once; deformation preserves compatible accepted connectivity. | [mesh_build.cpp](../native/src/mesh_build.cpp), [mesh_topology.cpp](../native/src/mesh_topology.cpp) | [geometry preparation](../tests/test_geometry_preparation.py) |
| G03 | Coordinate/frame calculations: TRS, matrix products/inverses, parent-relative placement, batched point transforms, quaternion/axis rotation and transformed bounds. Shared by anatomy, controls, consumers and tools. | [transforms.cpp](../native/src/transforms.cpp), [object frames](../src/anthroforge/application/object_frames.py) | [transform deltas](../tests/test_transform_delta.py), [shared curves](../tests/test_shared_curves.py) |
| G04 | SCP loft primitives: sample ordered curve pairs, produce shared strips, caps and canonical polygons using consumer ranges, placement and density. | [loft.cpp](../native/src/loft.cpp), [construction adapter](../src/anthroforge/native/construction.py) | [primitive parity](../tests/test_primitive_parity.py) |
| G05 | Curve-deformed bodies: box/cylinder/capsule bases, whole-curve fit or fixed-length placement, radius/tilt-aware deformation and multiple-piece assembly. Cache reusable undeformed bases. | [curve_body.cpp](../native/src/curve_body.cpp), [curve_deform.cpp](../native/src/curve_deform.cpp) | [primitives](../tests/test_primitives.py), [geometry preparation](../tests/test_geometry_preparation.py) |
| G06 | Hook deformation: bind/reset/recenter transforms, point membership, weights, inversion, strength and distance/custom-curve falloff. Shared influence preparation is native. | [hooks.cpp](../native/src/hooks.cpp), [influence.cpp](../native/src/influence.cpp), [curve_mapping.cpp](../native/src/curve_mapping.cpp) | [primitive parity](../tests/test_primitive_parity.py), [native preparation](../tests/test_native_preparation.py) |
| G07 | Lattice deformation: grid generation/resizing, interpolation, cage/object frames, weighted influence and Outside behavior. | [lattices.cpp](../native/src/lattices.cpp) | [primitive parity](../tests/test_primitive_parity.py), [anatomical primitives](../tests/test_anatomy_primitives.py) |
| G08 | Thickness: Blender Simple Solidify behavior, weighted offsets, rims, even thickness, normal handling and clamping. Ordered after applicable deformation; Complex mode is absent. | [solidify.cpp](../native/src/solidify.cpp) | [primitive parity](../tests/test_primitive_parity.py) |
| G09 | Source-linked spatial reflection (0.3.5): reuse source assets with a native-composed reflection frame and distinct instance/role references. Shared targets reflect source bindings without a second anchor/contact claim. No independent mirror solver. | [mirror providers](../src/anthroforge/application/mirror_surfaces.py), [relationship resolution](../src/anthroforge/core/mirror_resolution.py) | [mirror contracts](../tests/test_mirroring.py), [desktop projection](../tests/test_mirroring_desktop.py); [runtime qualification](mirroring_035.md) |
| G12 | Graph SCP surface translations preserve triangle identities and check initially enclosed controls using signed winding. | [surface binding](../native/src/bone_skin_surface.cpp), [directional bounds](../native/src/bone_skin_direction.cpp) | [translation regression](../tests/test_graph_surface_translation.py) |

### Curves and path engines

| ID | Computation and current approach | Owning implementation | Validation entry point |
| --- | --- | --- | --- |
| C01 | Bézier path evaluation: handle modes, cubic sampling, open/closed paths and authored radius/tilt. | [curves.cpp](../native/src/curves.cpp), [path registry](../native/src/path_registry.cpp) | [curve parity](../tests/test_curve_parity.py), [curve engines](../tests/test_curve_engine.py) |
| C02 | Exact polyline evaluation: straight segments through authored points, including ordinary closure without a duplicated authored endpoint. | [path registry](../native/src/path_registry.cpp) | [native paths](../tests/test_native_paths.py) |
| C03 | Path frames and consumer sampling: arc-length/range sampling, direction and start correspondence, anchored sampling, frame transport and body placement. Solver samples remain separate from authored controls. | [curve_frames.cpp](../native/src/curve_frames.cpp), [path_resampling.cpp](../native/src/path_resampling.cpp) | [anchored sampling](../tests/test_anchored_sampling.py), [consumer sampling](../tests/test_consumer_sampling.py) |
| C04 | Drawing/fitting: pointer-stroke depth, surface projection/fallback, offsets, image-plane drawing, corner detection and native cubic fitting. Branch placement can explicitly seed an existing control position (CH-015). A completed stroke authors one curve. | [drawing.cpp](../native/src/drawing.cpp), [curve_fit.cpp](../native/src/curve_fit.cpp), [drawing tasks](../src/anthroforge/application/drawing_tasks.py) | [drawing parity](../tests/test_drawing_parity.py), [strokes](../tests/test_strokes.py), [branch placement](../tests/test_branch_placement.py) |
| C05 | Curve editing math: closest location to the pointer, cubic subdivision/insertion, handle updates, selected-control transforms and current-path rebasing/deformation. | [curve_queries.cpp](../native/src/curve_queries.cpp), [path_editing.cpp](../native/src/path_editing.cpp) | [curve queries](../tests/test_curve_queries.py), [standalone editing](../tests/test_standalone_editing.py) |
| C06 | Routed path solving: capture obstacles, classify contacts, plan corridors, retain required bends with adaptive sampling, validate warm starts, solve constrained SQP with collision/clearance checks and report termination. Open/cyclic paths share the engine. Geometry and correspondence use one prepared layout. Application preferences choose Custom or PIQP (CH-020). Optional bounded read-only path/contact snapshots use the same execution (CH-026), without changing accepted geometry. | [routing.cpp](../native/src/routing.cpp), [routing_planner.cpp](../native/src/routing_planner.cpp), [routing_handoff.cpp](../native/src/routing_handoff.cpp), [routing_trace.cpp](../native/src/routing_trace.cpp) | [routing parity](../tests/test_routing_parity.py), [surface pins](../tests/test_routing_surface_pins.py), [snapped routing](../tests/test_snapped_routing.py), [route diagnostics](../tests/test_route_inspection.py) |
| C07 | Explicit junction resolution: canonical shared-point identity, incident-curve updates, transforms and atomic propagation. Branched placement creates/reuses a junction in the new curve's single transaction (CH-015). Proximity alone never creates a junction. | [junction evaluation](../src/anthroforge/application/junction_evaluation.py), [junction edits](../src/anthroforge/application/junction_edits.py), [branch creation](../src/anthroforge/application/curve_branch_creation.py) | [junction workflow](../tests/test_junction_workflow.py), [fiber junctions](../tests/test_fiber_junctions.py), [branch creation](../tests/test_branch_creation.py) |
| C08 | Exact geodesic guide curves: MMP propagation stops once the destination bound is covered, including history retraces (CH-103). Face-interior endpoints, supporting triangles and equal-length history preference are preserved. Full-field section queries retain their separate propagation contract. | [guided geodesics](../native/src/guided_geodesic.cpp) | [guided paths](../tests/test_guided_paths.py) |

### Attachments and attached construction

| ID | Computation and current approach | Owning implementation | Validation entry point |
| --- | --- | --- | --- |
| A01 | SCP attachments: nearest/ray capture, retained surface/frame/offset records and batched parent-to-child transform propagation. Shortcut transform edits retain existing bindings; ordinary direct transforms still recapture (CH-067). | [attachment.cpp](../native/src/attachment.cpp), [attachment adapter](../src/anthroforge/native/attachments.py), [shortcut capture](../src/anthroforge/application/shortcut_capture.py) | [addon parity](../tests/test_addon_parity.py), [assembly](../tests/test_assembly.py), [shortcut retention](../tests/test_shortcut_retained_bindings.py) |
| A02 | Anchor/point bindings: capture and resolve explicit SCP or Tissue Base/Final material locations, orientation and offsets. Resolve against accepted deformed material without rewriting bindings; union-covered locations follow their own construction exterior (CH-065). | [point attachment adapter](../src/anthroforge/native/point_attachments.py), [material_binding.cpp](../native/src/material_binding.cpp), [surface providers](../src/anthroforge/application/surface_providers.py) | [point attachments](../tests/test_point_attachments.py), [tissue anchor material](../tests/test_tissue_anchor_material.py) |
| A03 | Fiber attachment fields: retained surface captures and pins. Smooth Shape Preservation (default) uses regional transport, compact arc-length weights and direct sparse differential reconstruction; Local Surface Following retains the original local-frame algorithm (CH-078). Automatic skeletal supports exclude unrelated tissues; explicitly tissue-backed fields use selected parents (CH-036). Applies across curve engines. | [propagation policy](../src/anthroforge/application/fiber_deformation.py), [native reconstruction](../native/src/fiber_deformation_solve.cpp), [attachment fields](../src/anthroforge/native/attachment_fields.py), [support policy](../src/anthroforge/application/fiber_supports.py) | [propagation contracts](../tests/test_fiber_propagation.py), [dense objective oracle](../tests/test_fiber_reconstruction.py), [support policy](../tests/test_fiber_support_policy.py) |
| A04 | Fiber resolution/editing: resolve its current attached shape with the captured propagation preference, edit authored controls, rebind edited endpoints using Current/Any eligible parent policy, preserve unedited pins, then evaluate its path engine. | [fiber bindings](../src/anthroforge/application/fiber_bindings.py), [fiber edit evaluation](../src/anthroforge/application/fiber_edit_evaluation.py), [path_editing.cpp](../native/src/path_editing.cpp) | [fiber editing](../tests/test_fiber_editing.py), [tissue fiber material](../tests/test_tissue_fiber_material.py), [propagation lifecycle](../tests/test_fiber_propagation.py) |
| A05 | Automatic attached construction: native nearest-SCP capture for new Anchor/Fiber bindings, independent graph copies, preserved existing Fiber bindings, and native Membrane evaluation under one reserved worker job. One atomic publication/undo; Tissue evaluation remains downstream. | [creation plan](../src/anthroforge/application/attached_creation.py), [worker assembly](../src/anthroforge/application/attached_creation_compute.py), [lifecycle](../src/anthroforge/application/attached_creation_jobs.py) | [conversion](../tests/test_attached_creation.py), [lifecycle](../tests/test_attached_creation_lifecycle.py) |

### Surfaces and membranes

| ID | Computation and current approach | Owning implementation | Validation entry point |
| --- | --- | --- | --- |
| S01 | Source correspondence: optional identity-qualified material stations preserve authored open loft correspondence (CH-031); align compatible closed paths initially, persist starting correspondence/direction, apply per-source sampling ranges and transforms; explicit Realign recalculates correspondence. | [surface_alignment.cpp](../native/src/surface_alignment.cpp), [surface_sampling.cpp](../native/src/surface_sampling.cpp) | [native surfaces](../tests/test_native_surfaces.py), [surface sources](../tests/test_surface_sources.py) |
| S02 | General lofts: preserve evaluated corners with normalized material axes, coalescing numerically coincident stations. Shared attachment frames use material charts across adaptive sample changes (CH-013). All-Fiber inputs produce a Membrane through the same evaluator. | [surface_loft.cpp](../native/src/surface_loft.cpp), [material_binding_frames.cpp](../native/src/material_binding_frames.cpp) | [surface workflow](../tests/test_surface_workflow.py), [adaptive material](../tests/test_adaptive_material_frames.py), [routed surface lifecycle](../tests/test_routed_surface_material.py) |
| S03 | Closed-curve patches: project and triangulate a boundary, subdivide, fair interior samples while retaining boundary constraints, and retain material correspondence. | [surface_patch_projection.cpp](../native/src/surface_patch_projection.cpp), [surface_patch_fairing.cpp](../native/src/surface_patch_fairing.cpp) | [native surfaces](../tests/test_native_surfaces.py) |
| S04 | Branched open lofts: infer semantic source groups from explicit junctions before unchanged native branch sampling, connector assembly and welded seams (CH-015). Ask for ambiguous groups; reject unsupported nested/closed branches and overlapping root intervals. | [grouping](../src/anthroforge/application/surface_grouping.py), [surface_branches.cpp](../native/src/surface_branches.cpp), [surface_branch_sampling.cpp](../native/src/surface_branch_sampling.cpp) | [native surface branches](../tests/test_native_surface_branches.py), [surface grouping](../tests/test_surface_grouping.py), [surface branches](../tests/test_surface_branches.py) |

### Tissue construction, inflation and relaxation

The [capability matrix](specification_022.md#supported-combinations) controls composition.
Presence in this inventory does not make every mode available on every source.

| ID | Computation and current approach | Owning implementation | Validation entry point |
| --- | --- | --- | --- |
| T01 | Base preparation: capture accepted Anchor frame, Fiber path or Membrane geometry; refine material grids/branches without editing sources. Subdivide existing intervals, retaining source grid lines and correspondence. | [tissue sources](../src/anthroforge/application/tissue_sources.py), [tissue_refinement.cpp](../native/src/tissue_refinement.cpp), [tissue_branch_refinement.cpp](../native/src/tissue_branch_refinement.cpp) | [tissue workflow](../tests/test_tissue_workflow.py), [inflation regression](../tests/test_tissue_inflation_regression.py) |
| T02 | Control Point inflation: displaced control, falloff, boundary attenuation, longitudinal taper, direction and enable/disable over supported material grids. | [tissue_inflation.cpp](../native/src/tissue_inflation.cpp), [pinned tissue kernels](../native/migration/tissue/sources.json) | [tissue inflation](../tests/test_tissue_inflation.py) |
| T03 | Distributed inflation: area-weighted source normals, physical mass/cotangent screened diffusion of directions, normalization and authored amount/edge/taper application. The old local height-reduction heuristic is removed. | [tissue_directions.cpp](../native/src/tissue_directions.cpp), [tissue_inflation.cpp](../native/src/tissue_inflation.cpp) | [inflation regression](../tests/test_tissue_inflation_regression.py) |
| T04 | Section Profile: four station depths/peaks, native proportional depth scaling (CH-022), roundness, initialization and Local/Smooth/Section directions, restricted to ordinary open lofts. | [tissue_inflation.cpp](../native/src/tissue_inflation.cpp), [tissue_parameters.cpp](../native/src/tissue_parameters.cpp) | [tissue inflation](../tests/test_tissue_inflation.py), [profile scaling](../tests/test_tissue_profile_scaling.py) |
| T05 | Parts/sides and envelope assembly: per-part inflation, branch geodesic fields, seam displacements, Hermite connectors, reversal and independent two-sided composition. | [tissue_parts.cpp](../native/src/tissue_parts.cpp), [tissue_branch_connector.cpp](../native/src/tissue_branch_connector.cpp), [tissue_envelope.cpp](../native/src/tissue_envelope.cpp) | [tissue branches](../tests/test_tissue_branches.py), [envelopes](../tests/test_tissue_envelopes.py) |
| T06 | Anchor-based radial tissue: sphere/ellipsoid construction in the resolved source frame. | [tissue_radial.cpp](../native/src/tissue_radial.cpp) | [tissue shapes](../tests/test_tissue_shapes.py) |
| T07 | Fiber-based tissue: open/cyclic profile sweep, width/depth/power, resolution, taper, backing and cap construction. | [tissue_profile_sweep.cpp](../native/src/tissue_profile_sweep.cpp) | [tissue shapes](../tests/test_tissue_shapes.py) |
| T08 | Retained membrane normal shell with weighted normals, thickness, power, backing and rims. Direct Membrane uses the same paired topology for four new height laws. | [tissue_normal_shell.cpp](../native/src/tissue_normal_shell.cpp), [rest evaluator](../src/anthroforge/application/membrane_inflation.py), [height laws](../src/anthroforge/native/membrane_laws.py) | [tissue shapes](../tests/test_tissue_shapes.py), [rest workflow](../tests/test_membrane_inflation_workflow.py) |
| T09 | Fields and regions: material-domain masks, boundary/geodesic distances, custom values, feathering, region selection/outline geometry and source-domain signature validation. Native visible/through brushes use cached projection and material weights, with one authored commit through the shared [Painting System](painting_system.md); goal witnesses share constraint formulas (CH-024/026). | [tissue_masks.cpp](../native/src/tissue_masks.cpp), [tissue_regions.cpp](../native/src/tissue_regions.cpp), [painting.cpp](../native/src/painting.cpp), [inspection_goals.cpp](../native/src/inspection_goals.cpp) | [field editing](../tests/test_tissue_field_editing.py), [painting](../tests/test_tissue_painting.py), [constraint goals](../tests/test_constraint_goal_inspection.py) |
| T10 | Constraint goals: source/target-relative Fixed/Soft regions, material binding resolution, normal offsets, tethers, exact backing and conflicting-goal detection. Constraint enforcement remains active with relaxation None. | [tissue_constraints.cpp](../native/src/tissue_constraints.cpp), [material bindings](../src/anthroforge/native/material_bindings.py) | [target regions](../tests/test_tissue_target_regions.py), [tissue relaxation](../tests/test_tissue_relaxation.py) |
| T11 | Height smoothing: cotangent-biharmonic bounded height QP with PIQP, exact boundary/seam/zero-height pins, independent optimality checks and complete-mesh acceptance. Off bypasses the solve. | [smoothing_core.cpp](../native/src/smoothing_core.cpp), [tissue_smoothing.cpp](../native/src/tissue_smoothing.cpp) | [tissue smoothing](../tests/test_tissue_smoothing.py), [inflation regression](../tests/test_tissue_inflation_regression.py) |
| T12 | Geometric relaxation: source-specific static sag; radial tissue iterates gravity, neighbor smoothing and host-surface projection, while sweep/shell use their supported geometric displacement rules. | [tissue_geometric.cpp](../native/src/tissue_geometric.cpp), [tissue_point_relaxation.cpp](../native/src/tissue_point_relaxation.cpp) | [relaxation parity](../tests/test_tissue_relaxation_parity.py) |
| T13 | Static PBD relaxation: native iterative gravity, shape/volume retention where applicable, slack, constraints and convergence diagnostics. Reuses canonical triangles; not animation or generalized contact. | [tissue_static.cpp](../native/src/tissue_static.cpp), [tissue_relaxation.cpp](../native/src/tissue_relaxation.cpp) | [relaxation parity](../tests/test_tissue_relaxation_parity.py), [relaxation quality](../tests/test_tissue_relaxation_quality.py) |
| T14 | Material-domain crop: retain the accepted cut base across deformation and clip corresponding output while retaining material mappings (CH-065). Crop edges do not become attachments or zero-inflation boundaries. | [tissue_crop.cpp](../native/src/tissue_crop.cpp), [tissue_crop_envelope.cpp](../native/src/tissue_crop_envelope.cpp) | [tissue crops](../tests/test_tissue_crops.py), [crop workflow](../tests/test_tissue_crop_workflow.py) |

### Stacking

| ID | Computation and current approach | Owning implementation | Validation entry point |
| --- | --- | --- | --- |
| K01 | Candidate/support planning: detect surface relationships/support regions with authored group and discovery allowance (CH-022), derive automatic order, apply explicit order/exclusions and retain provenance. Relationship lookup keys own their sorted IDs (CH-045). Policy changes invalidate observed plans without rebuilding intrinsic geometry. Only accepted providers become final prerequisites. | [stacking.cpp](../native/src/stacking.cpp), [stack evaluation](../src/anthroforge/application/tissue_stack_evaluation.py) | [stacking phases](../tests/test_stacking_phases.py), [authoring controls](../tests/test_tissue_authoring_controls.py) |
| K02 | Vector stacking: material correspondence and direction transport, selected support regions, multiple providers and provider-first chains without redundant ancestor displacement. | [tissue_stacking.cpp](../native/src/tissue_stacking.cpp), [tissue_stack_directions.cpp](../native/src/tissue_stack_directions.cpp) | [native stacking](../tests/test_tissue_stacking_native.py), [mixed stacking](../tests/test_tissue_mixed_stacking.py) |
| K03 | Constrained stacking smoothing: sparse exact material-pin/backing equations, localized displacement smoothing and assembled side/group output. Whole-tissue groups retain the actual side dependency graph. | [tissue_stack_constraints.cpp](../native/src/tissue_stack_constraints.cpp), [material_pin_equations.cpp](../native/src/material_pin_equations.cpp), [stack groups](../src/anthroforge/application/tissue_group_tasks.py) | [stack material](../tests/test_tissue_stack_material.py), [stack groups](../tests/test_tissue_stack_groups.py) |
| K04 | Final stacking validation: inspect complete assembled output for folds, self-intersections and bone/neighbor conflicts. Failed stacking displays current intrinsic geometry but does not publish a successful Final prerequisite. | [stacking_surface_validation.cpp](../native/src/stacking_surface_validation.cpp), [tissue_stack_assembly.cpp](../native/src/tissue_stack_assembly.cpp) | [complete geometry](../tests/test_stacking_complete_geometry.py), [group lifecycle](../tests/test_tissue_group_lifecycle.py) |

### Spatial queries, measurements and images

| ID | Computation and current approach | Owning implementation | Validation entry point |
| --- | --- | --- | --- |
| Q01 | Interactive picking/snapping: double-precision ray/surface hits, native outward snap margins and nonnegative user offsets, cached component queries, path picking and displayed-revision agreement. Exact measurement hits are not offset. Spatial instances reuse source acceleration with reflected frames. | [ray_queries.cpp](../native/src/ray_queries.cpp), [surface_snap.cpp](../native/src/surface_snap.cpp), [component_index.cpp](../native/src/component_index.cpp), [path_presentation.cpp](../native/src/path_presentation.cpp) | [surface snapping](../tests/test_surface_snapping.py), [component picking](../tests/test_component_picking.py), [surface picking](../tests/test_surface_picking.py), [held input](../tests/test_held_input.py) |
| Q02 | Confirmed placement: qualify topology, intersections, exterior exposure, orientation and original-face correspondence; retain qualified source geometry/BVH, otherwise build a transient Boolean exterior. Shared allocation-aware bounded cache; preview and material resolution remain separate (CH-021). | [qualification.cpp](../native/boolean/qualification.cpp), [surface_query_reuse.cpp](../native/src/surface_query_reuse.cpp) | [query reuse](../tests/test_surface_query_reuse.py), [exterior semantics](../tests/test_surface_query_modes.py) |
| Q02 | Tissue acceptance permits self-intersections; checks finite coordinates, canonical identity and new collapsed faces. Explicit diagnostics retain transverse-crossing counts and strict validation; large normal rotation is informational. Inflation/smoothing/relaxation use native tissue acceptance (CH-016). | [mesh_quality.cpp](../native/src/mesh_quality.cpp) | [mesh quality](../tests/test_mesh_quality.py), [intersection policy](../tests/test_tissue_intersection_policy.py), [inflation regression](../tests/test_tissue_inflation_regression.py) |
| Q03 | Advisory path collision: check accepted authored-engine Fiber centerline segments against eligible surfaces, with attachment-contact handling and incomplete-provider reporting. Does not silently reroute the curve. | [path_collisions.cpp](../native/src/path_collisions.cpp), [fiber collision Issues](../src/anthroforge/application/issues/fiber_collisions.py) | [path collisions](../tests/test_path_collisions.py), [fiber collision Issues](../tests/test_fiber_collision_issues.py) |
| Q04 | Measurements: resolve retained barycentric surface witnesses to world XYZ and compute straight-line distance. Camera framing/axis-view/restore calculations preserve gesture continuity. | [measurement.cpp](../native/src/measurement.cpp), [desktop view tools](../src/anthroforge/desktop) | [measurements](../tests/test_measurements.py), [view framing](../tests/test_view_framing.py), [view gestures](../tests/test_view_gestures.py) |
| Q05 | Read-only tissue stages, point/region explanation, advisory spatial checks, production stacking support polygons, and native triangle-plane sections. Material sampling produces displacement/field buffers. Cutaway picking skips hidden intersections while preserving original face identities. No repair or acceptance change (CH-023–026). | [inspection mapping](../native/src/inspection_mapping.cpp), [point inspection](../native/src/inspection_point.cpp), [stacking inspection](../native/src/stacking_inspection.cpp), [sections](../native/src/sections.cpp) | [inspection geometry](../tests/test_tissue_inspection_geometry.py), [stacking inspection](../tests/test_stacking_inspection.py), [sections](../tests/test_tissue_sections.py), [displayed revisions](../tests/test_tissue_inspection_view.py) |
| I01 | Image decoding/preparation: PNG/JPEG decode, EXIF orientation, asset sharing and native RGBA tile preparation, executed as background creation work. | [image assets](../src/anthroforge/application/image_assets.py), [image.cpp](../native/src/image.cpp) | [reference images](../tests/test_reference_images.py) |
| I02 | Image placement/presentation: world/local frames, world-preserving reparenting, two-point physical calibration, aspect-preserving replacement, plane picking, side/axis visibility and affine tile geometry. | [image_placement.cpp](../native/src/image_placement.cpp), [Qt image geometry](../native/qt/image_geometry.cpp) | [image presentation](../tests/test_image_presentation.py), [image tools](../tests/test_image_tools.py) |

### Evaluation and supporting application workloads

These are real costs but not numerical anatomy algorithms. Keep them visible when
explaining performance; a fast native kernel does not imply a responsive application.

| ID | Computation and current approach | Owning implementation | Validation entry point |
| --- | --- | --- | --- |
| R01 | Dependency/index computation: hierarchy/registry lookup, reference/topology restrictions, output-port graphs, reverse invalidation, SCC cycles, automatic obstacle eligibility and publication-frontier traversal. Reuse immutable structure on value-only edits. | [document index](../src/anthroforge/core/document_index.py), [routing obstacles](../src/anthroforge/core/routing_obstacles.py), [dependent tasks](../src/anthroforge/application/dependent_tasks.py) | [document index](../tests/test_document_index.py), [publication frontier](../tests/test_publication_frontier.py) |
| R02 | Task assessment/coordination: workload estimates plus measured history, coalescing/delays, causal urgency/age and transitive prerequisite rank, shared inline budget, worker admission, reservations, dispatch-time capture, cancellation and stale-result checks. | [coordinator](../src/anthroforge/application/coordinator.py), [priority policy](../src/anthroforge/application/task_priorities.py), [task schedulers](../src/anthroforge/application/task_schedulers.py), [tissue scheduling](../src/anthroforge/application/tissue_scheduling.py) | [task coordination](../tests/test_task_coordination.py), [priority inheritance](../tests/test_task_priorities.py), [active jobs](../tests/test_active_jobs.py) |
| R03 | Transactions/history/checkpoints: derive changes, commit/cancel edits, maintain undo/redo restart recipes, choose saveable revisions and validate historical asynchronous captures. | [history](../src/anthroforge/application/history.py), [changes](../src/anthroforge/application/changes.py), [authored jobs](../src/anthroforge/application/authored_jobs.py) | [interleaving](../tests/test_interleaving.py), [capture history](../tests/test_capture_history.py) |
| R04 | Cache/resource work: shared-allocation receipts, engine-wide cost-aware budgeting, bounded FAST disk retention, immutable leases and ownership across document/history/jobs/viewport. Includes Body bases, routing scenes, tissue material preparation and skin field/stitching buffers (October 28 numerical/performance qualification below; portable release pending). | [resource cache](../src/anthroforge/native/resource_cache.py), [base cache](../src/anthroforge/native/base_cache.py), [resources](../src/anthroforge/application/resources.py), [mesh_equivalence.cpp](../native/src/mesh_equivalence.cpp), [skin envelope](../native/src/skin_envelope.cpp), [skin assembly](../native/src/skin_assembly.cpp) | [routing scene cache](../tests/test_routing_scene_cache.py), [tissue material cache](../tests/test_tissue_material_cache.py), [construction resources](../tests/test_construction_resources.py), [skin buffer contracts](../native/tests/skin_buffers_test.cpp) |
| R05 | Viewport publication/rendering: stage complete native mesh/path/image buffers, coalesce same-frame activation, reuse displayed transforms, switch displayed geometry and picking together, generate controls, perform Qt Quick 3D shading, opacity/depth and selection-outline passes. | [Qt geometry adapters](../native/qt), [outline shader](../native/qt/shaders/outline.frag), [desktop](../src/anthroforge/desktop) | [viewport publication](../tests/test_viewport_publication.py), [capture staging](../tests/test_capture_staging.py), [path presentation](../tests/test_path_presentation.py) |
| R06 | UI projection/model work: change-journal-targeted construction with shared frame resolution, incremental scene/property/outliner/Activity/Issues/choice rows, summaries, display-unit conversion and filtered lists. Preserve identities instead of recreating whole models on every edit. Typed integer controls retain exact text through Qt and convert display units before shared command validation (CH-051). | [scene projection](../src/anthroforge/desktop/scene_projection.py), [property projection](../src/anthroforge/desktop/property_projection.py), [quantity transport](../src/anthroforge/desktop/quantity_values.py), [Activity](../src/anthroforge/desktop/activity_model.py) | [scene changes](../tests/test_scene_changes.py), [integer quantities](../tests/test_integer_quantity_controls.py), [Activity model](../tests/test_activity_model.py), [choice model](../tests/test_choice_model.py) |
| R07 | Issues checks: evaluate structural/readiness/attachment/dependency diagnostics and optional native collision checks, retain scoped stale evidence, and verify requested repairs. Read-only checks use the common coordinator. | [Issue system](../src/anthroforge/application/issues/system.py), [providers](../src/anthroforge/application/issues/providers.py) | [Issue lifecycle](../tests/test_issue_lifecycle.py), [Issue integration](../tests/test_issue_integration.py) |
| R08 | Runtime profiling: opt-in Qt/native/application events, monotonic alignment, bounded rings/queues, summaries, model churn, invalidation causes, cache/resource attribution and background trace archive export. | [profiling](../src/anthroforge/profiling), [Qt collector](../native/profiling) | [profiling](../tests/test_profiling.py), [profile diagnostics](../tests/test_profile_diagnostics.py) |
| R09 | Project persistence: schema-6 writing with schema-4/5/6 reading; encode/decode editable records and accepted resources, atomic saving and background opening. Periodic recovery captures committed snapshots without changing manual save ownership (CH-092). Never serialize native handles or undo history. | [storage](../src/anthroforge/application/storage.py), [resource storage](../src/anthroforge/application/resource_storage.py), [autosave](../src/anthroforge/application/autosave.py) | [headless](../tests/test_headless.py), [shortcut foundations](../tests/test_shortcut_foundations.py), [autosave](../tests/test_autosave.py) |
| R10 | Inspection/feedback reports: freeze a revision/presentation, hidden GPU capture and archive creation; screenshot annotations, PNG encoding, report preview decoding, atomic text updates and deletion are a separate reporting service. | [inspection report](../src/anthroforge/application/inspection_report.py), [feedback painting](../src/anthroforge/desktop/feedback_paint.py), [feedback storage](../src/anthroforge/feedback/storage.py) | [inspection export](../tests/test_inspection_export.py), [feedback](../tests/test_feedback.py), [feedback inbox](../tests/test_feedback_inbox.py) |

### Coverage and exclusions

0.3 adds the following responsibilities; release qualification is recorded in the
[Windows review](research/shortcuts_030/windows_review.md).

| ID | Computation | Owner | Evidence |
| --- | --- | --- | --- |
| E01 | Restricted expression compilation, integer/real and unit checking, immutable postfix evaluation, owned batched frames and bounded compiled-program caching. Construction copies preserve/remap formula graphs and accepted values (CH-050). Addressed property lookup traverses only the requested path, sharing discovery metadata and policy (CH-052). | [native expressions](../native/src/expression_parser.cpp), [adapter](../src/anthroforge/native/expressions.py), [copy state](../src/anthroforge/application/shortcut_copies.py), [property catalogue](../src/anthroforge/application/property_catalog.py) | [qualification](research/shortcuts_030/expression_qualification.md), [contracts](../tests/test_expressions.py), [copy lifecycle](../tests/test_shortcut_copy.py), [profiling](research/shortcuts_030/performance_qualification.md) |
| E02 | Native uniform Parametric XYZ sampling, generated controls and exact accepted-path Fiber conversion (CH-048). Optional Bézier interpolation preserves knot handle construction and separately controls segment sampling (CH-061). Shared policy locks resolution when junctions, attachments or generated-point references require stable membership (CH-058). | [native sampling](../native/src/parametric.cpp), [adapter](../src/anthroforge/native/parametric.py), [reference policy](../src/anthroforge/application/parametric_policy.py) | [curves](../tests/test_parametric_curves.py), [consumers](../tests/test_parametric_consumers.py), [resolution](../tests/test_parametric_resolution_policy.py) |

The inventory covers all public native interface families in
[native/include/anthroforge](../native/include/anthroforge), compiled geometry sources
in [native/CMakeLists.txt](../native/CMakeLists.txt), the Qt/profiling libraries, and
the registered application job families. Helper routines and variants belong to their
owning row rather than receiving separate IDs.

Coordinator job names map to the register as follows:

| Job family | Inventory |
| --- | --- |
| `attachments`, `control_pose` | A01, G03 |
| `mesh_import`, `construction` | G01–G08, S02–S04, G02 finalization |
| `curve_path`, `curve_routing`, `curve_draw`, `surface_layout` | C01–C06, S01 |
| `fiber_capture`, `fiber_path`, `anchor_capture`, `anchor_binding` | A02–A04 |
| `tissue_base`, `tissue_rest`, `tissue_intrinsic` | T01; T02–T11; T10, T12–T14 respectively |
| `tissue_plan`, `tissue_final`, `tissue_constraint_capture` | K01; K02–K04; T10 respectively |
| `image_decode`, `issue_check`, `inspection_report` | I01, R07, R10 |
| `project_open`, `project_save` | R09 |
| `generic` | Shared lifecycle fallback, not an additional numerical algorithm |

Not currently implemented product computations: Draft Skin generation/export,
automatic anatomical reconstruction/fitting, mirroring, animation dynamics,
general physical contact/mutual compression, Complex Solidify and Apply/Bake.
Installed numerical packages and unused vendor code do not establish a product feature.
The existing skin-only export policy is a restriction, not evidence of a working skin solver.

## How to maintain the history

Record any change to an algorithm, objective, constraints, numerical tolerance,
sampling/refinement, validation, dependency/invalidation policy, execution location,
cache strategy or preparation/publication approach. Include optimizations intended to
preserve geometry. Pure renaming, formatting and UI wording need no entry unless they
change how computation is invoked or interpreted.

1. Update the affected inventory rows and link new ownership/tests.
2. Add the next `CH-###` record with the template below. Several tightly related
   changes may share an entry if each old/new approach and effect is explicit.
3. Keep evidence adjacent to the claim: baseline/candidate revisions, fixture/settings,
   comparison method, result and limits. Link compact committed fixtures and tests;
   identify raw profiles, `.blend` files and project copies under `build/` as local-only.
4. Distinguish observed defects, suspected causes, experiments, qualified results and
   remaining failures. A proposal or successful API call is not a demonstrated fix.
5. Preserve historical records. When replaced, set `Superseded by CH-###`; never reuse
   the ID or rewrite an old result as if the new approach had always been used.
   Record failed alternatives that would otherwise be tempting to repeat.
6. Include the entry in the implementation checkpoint and finish its qualification
   before the validated merge. Link to detailed task evidence rather than duplicating
   entire investigation diaries. No new user-approval gate is introduced.

This adapts the context/decision/consequences structure of
[Michael Nygard's decision records](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions),
with explicit numerical and performance evidence.

### Entry template

```text
### CH-NNN — Specific computation change

- Date; application version; status: Proposed / Experimental / Implemented /
  Qualified / Rejected / Superseded by CH-NNN.
- Computation IDs; owning components.
- Baseline and changed commit(s), plus packaged runtime when applicable.
- Observed problem: exact fixture/settings/trigger and user-visible failure.
- Before: algorithm, preparation, validation or execution approach.
- After: replacement and the specific difference.
- Why it addresses the cause: mechanism, not merely the desired outcome.
- Preserved contracts / intentional differences: topology, units, parameters,
  bindings, cancellation, history, failure retention, parity deviations.
- Evidence: baseline vs candidate, regression and representative cases, shape
  inspection where needed, profiler method/variance/overhead when relevant.
- Outcome and limits: fixed / improved / unchanged / still failing; scope and costs.
- Rejected alternatives and reason, if any.
- Evidence links; raw artifact location and local/committed availability.
```

## Recorded approach changes

### 2026-12-15 · Checkpoints between skeletal operations

Waiting for all skeletal work obscured the rib cage under the arm. The new
queue accepts a displacement on the selected intermediate surface. Later
enclosures consume the displaced coordinates and retain tissue constraints.
The terminal transfer follows inherited material through remeshing and limits
correction to tissue support. See the [implementation record](tasks/guide-construction-061.md)
for alternatives, preserved contracts, fixture measurements and limitations.

### CH-001 — Incremental Activity presentation

- **2026-10-17; 0.1.5; Qualified.** R06, with R08 used for evidence.
  Baseline `3fa664d`; packaged correction `ce64fc3`.
- **Problem/before:** the user's 0.1.4 capture contained 170 Activity model
  replacements in 9.03 seconds, average binding time 13 ms; native picking averaged
  0.072 ms. Rebuilding list values/delegates made presentation expensive.
- **After/why:** one keyed Qt model updates changed rows/roles and inexpensive
  summaries. Stable delegates eliminate repeated model/binding construction.
  Job scheduling, recent 40-row scope, Cancel/Retry and geometry are unchanged.
- **Evidence/outcome:** serial comparisons over 24 processes and 48 gestures measured
  55.9–62.1% lower unrecorded handler means; snapping/undo passed. Retained candidate
  traces had no Activity replacements. Rings evicted older events, so total event
  counts across unequal retained windows must not be compared.
  This did not prove a twofold Ctrl-specific native snapping cost.
- [Investigation/qualification](tasks/activity-panel-015.md);
  [committed trial evidence](tasks/activity-panel-015-evidence.json).
  Raw profiles/captures are local under `build/activity-015/`.

### CH-002 — Incremental evaluation and deliberate geometry preparation

- **2026-10-18; 0.1.5; Qualified.** G02, G05, R01, R02, R04–R06.
  Baseline `d810557`; packaged correction `7436790`; implementation/qualification
  on the `codex/standalone-optimizations` history.

| Before and observed cause | Replacement and reason | Recorded outcome |
| --- | --- | --- |
| Deep scene/property projections and repeated object/model replacement during value edits. | Bounded ChangeJournal, incremental scene/property projections and stable field objects; recompute only affected presentation. | Integrated unrecorded ABBA handler means 9.27–11.20 ms → 3.99–4.94 ms; all expected snapping targets and undo checks passed. |
| Repeated document searches, relationship validation and dependency ordering on value-only edits. | Snapshot-owned lookup/structure indexes; rebuild on structural edits, reuse on value/revision changes. | Synthetic 1,024-SCP admission median approximately 86.8 ms → 1.4 ms; excludes worker and GUI time. |
| Build spatial/render data at intermediate deformation steps and recreate identical Body bases. | Geometry-only native intermediates, compatible topology reuse, one explicit finalization and bounded per-engine base cache. | Geometry microbenchmarks: 1.8 → 0.43 ms at 482 vertices; 20 → 4.2 ms at 4,034; 87 → 16.3 ms at 16,258. Large baseline variance reached 130 ms. |
| Scheduling scanned terminal history and retained captured inputs/closures. | Active job indexes separate from history; retire execution resources, keep compact retry/restart descriptions. | 50,000-row idle tick approximately 33 ms → 0.0013 ms; 5,000-job soak retained no captured snapshots/cancellation objects. |

These changes preserve dispatch-time inputs, complete read validation, coherent undo,
checkpoint blocking, canonical topology and staged visibility. They do not establish
real-time behavior on dense scenes: a large-cage spot check still measured 67 ms edit
commands and 43 ms mean frame interval.
[Qualification](tasks/standalone-optimizations.md) and
[committed measurements](tasks/standalone-optimizations-evidence.json) identify individual
trials and trace retention limits. Raw comparisons are under local
`build/standalone-optimizations/`.

### CH-003 — Batch remaining numerical preparation in C++

- **2026-10-18; 0.1.5; Qualified.** G03, G06, G07, C05, Q01.
  Baseline `7c55151`; qualified runtime `42af2d9`.
- **Before/problem:** Python built influence masks, curve/cage display connectivity,
  cubic query buffers and dispatched native transforms once per selected point.
  Numerical preparation still paid Python loop/boundary overhead.
- **After/why:** native influence and display/query preparation, plus coordinate
  conversion batched by target frame. Preserve order, explicit-empty membership,
  transforms and command semantics while reducing repeated interpreter crossings.
- **Evidence/outcome:** serial ABBA preparation trials produced identical rounded
  output hashes. 1,000-point curve query preparation fell from 1.614–1.641 ms to
  0.571–0.572 ms; 1,000 selected-point conversion from 22.379–22.968 ms to
  1.116–1.165 ms. The latter intercepts publication and is not full gesture latency.
  Python still owns authored records, graph/scheduler policies and serialization.
- [Audit/qualification](tasks/native-boundary-audit.md);
  [committed measurements](tasks/native-boundary-audit-evidence.json).
  Raw snapshots/reports are local under `build/native-boundary-audit/`.

### CH-004 — Surface contacts and invalid warm routes

- **2026-10-19; 0.2.0 correction; Qualified.** C06, Q03.
  Baseline `2e8dc0b`; qualified runtime `7e146a1`.
- **Before/problem:** `solver_test.anthroforge` had a routed curve but an empty
  obstacle set. Selecting its cubes then exposed rejection of unbound surface knots
  and reuse of a straight warm path crossing the cubes.
- **After/why:** native classification recognizes exact surface contacts within the
  numerical floor without creating anatomical bindings. Validate warm seeds for
  solid-interior feasibility; invalid seeds use corridor planning, and failed warm
  solves receive one cold attempt. Explicit owners remain authoritative.
- **Evidence/outcome:** exact fixture paths had no centerline intersections after
  save/reopen; authored points stayed unchanged. Inside/merely-near points remain
  rejected. Existing donor/skull cases passed.
- **Rejected:** full-clearance rejection of every warm seed broke valid skull
  continuation; mere retry-on-failure missed incorrectly accepted crossing seeds.
  Feasibility and recoverable clearance are different conditions.
- [Evidence](tasks/solver-routing.md),
  [warm regression](../tests/test_routing_warm.py),
  [contact regression](../tests/test_routing_surface_pins.py).
  Raw project/captures are local under `build/solver-routing/`.
  Explicit-only obstacle defaults were subsequently replaced by CH-005.

### CH-005 — Automatic obstacles and reusable collision captures

- **2026-10-19; 0.2.1; Qualified.** C06, R01, R04, R08.
  Development baseline `58a28a3`; packaged correction `57e1c53`; qualification in the
  `codex/021-curve-workflows` history.
- **Before/problem:** manual obstacle enumeration could leave solves with no
  obstacles, and every solve rebuilt the same collision capture.
- **After/why:** default AUTO eligibility with optional exclusions and scene-membership
  revisions. Remove only automatic cyclic source-consumer edges; explicit cycles
  remain errors. Cache owned collision worlds by exact handles/transforms/clearance,
  bounded to 64 MiB/eight entries, with leases independent of cache eviction.
- **Evidence/outcome:** scene additions, moving obstacles, exclusions, cycles,
  undo and persistence pass. The 100-cube trial captured once (0.60 ms) over eight
  solves; solve means 72.34 ms versus 72.64 ms uncached establish reuse, **not a
  meaningful whole-solve speedup**. Capture and solve costs remain separately profiled.
- [Implementation/evidence](tasks/021-curve-workflows.md),
  [automatic routing lifecycle](../tests/test_automatic_routing_lifecycle.py),
  [cache tests](../tests/test_routing_scene_cache.py).
  Manual intent and the contact/warm safeguards from CH-004 remain supported.

### CH-006 — One clearance policy for route graph edges

- **2026-10-20; 0.2.2; Qualified.** C06, Q03.
  Baseline `248cc66`; qualified runtime `64fe0ef`.
- **Before/problem:** explicit routing of the user's two snapped points produced
  segments crossing the cube even though sampled points were not interior.
  Graph search bypassed the planner's rejection of a solid-interior chord between
  pins on the same owner; the later broad contact exemption could accept it.
- **After/why:** graph edges call the existing shared `clear` policy. The planner
  cannot introduce a chord disallowed by the same geometric contract.
- **Evidence/outcome:** bound/unbound actual pins at 32/64/128 samples, warm
  continuation and independent whole-segment checks pass. The corrected donor
  bound-box result passes where the original donor result failed; other donor/skull
  cases remain numerically identical. Preserve the intentional parity difference.
- **Rejected:** removing adjacent-edge expansion from `owner_span` caused conversion
  failure and changed four parity cases. Increasing budgets would not fix the bypass.
- [Evidence](tasks/snapped-solver-routing.md),
  [fixture/tests](../tests/test_snapped_routing.py).
  Raw geometry/captures are local under `build/snapped-solver-routing/`.
  The contemporaneous preview/accept UI was later replaced by
  [direct engine selection](tasks/direct-curve-engine.md); that does not change this solver fix.

### CH-007 — Correct Distributed inflation before smoothing

- **2026-10-20; 0.2.2; Qualified.** T03, T05.
  Baseline `dda3af4`; implementation `3a13625`; final packaged runtime `3b69cc9`;
  merged in `a93b514`.
- **Observed problem:** `muscle_test.anthroforge`, Distributed amount **1 m**,
  Height radius 0.2, strength 0.8, maximum change 0.05. The inflated surface already
  crossed itself before smoothing: 356 crossing pairs on the source grid; the old
  refined output had 1,456 proper crossings under independent exact-predicate checking.
  The addon produced bit-identical unsmoothed positions and the same smoothing error.
- **Before:** local normal displacements and a local stability height-reduction
  heuristic produced inconsistent directions and sharp height depressions on the bend.
- **After/why:** construct area-weighted normals on the physical material mesh;
  solve `(M + h²K) d = M n` with mass `M`, cotangent stiffness `K` and `h` equal to
  the authored inflation amount; normalize directions before applying unchanged
  amount/edge/taper settings. Remove the old local height reduction.
  This makes displacement directions coherent across the bend instead of reducing
  requested heights locally. It is a deliberate standalone algorithm change.
- **Preservation/difference:** authored settings, attachments and material identities
  remain; the legacy per-vertex displacement formula intentionally does not.
  Keeping that exact intersecting field and removing its intersections is impossible.
  This does not prove the user's parameter values themselves were impossible.
- **Evidence/outcome:** after this and CH-008–CH-010, the actual final
  4,816-vertex/9,350-triangle mesh has zero independently detected proper nonadjacent
  noncoplanar crossings. Actual packaged shape, undo/redo, edits and save/reopen were
  inspected. Regressions cover 0.02/0.1/1 m, planar height and rigid/scale equivariance.
  This is not a general injectivity guarantee or anatomical fitting; mesh validation
  remains necessary. The unchanged 1 m setting still makes a tall, steep envelope.
- [Full diagnosis/reproduction/qualification](tasks/muscle-height-smoothing.md),
  [compact fixture](../tests/fixtures/tissue/bent_membrane.json),
  [regressions](../tests/test_tissue_inflation_regression.py).
  Donor snapshots remain intact; [corrected snapshots](../tests/fixtures/tissue/distributed_correction.json)
  are labelled regression evidence, not addon parity.

### CH-008 — Refine existing material intervals without slivers

- **2026-10-20; 0.2.2; Qualified.** T01, T11.
  Baseline `dda3af4`; correction `3a13625`.
- **Before/problem:** overlaying a uniform grid on retained source lines produced a
  78×108 refined grid from the actual 56×86 source, including near-coincident lines.
  It amplified bad inflation and made the smoothing system poorly conditioned.
- **After/why:** subdivide each existing interval only when requested density requires
  it. Keep original lines and piecewise-bilinear source geometry; avoid nearly
  duplicate intersections between two independent sampling grids.
- **Evidence/outcome:** this fixture remains 56×86, with unchanged source geometry.
  Denser requested refinement, boundary pins, transforms and accepted-source reuse
  pass. Already saved 78×108 results are still supported; they are not silently
  rewritten on open. Their distinct numerical issue is addressed in CH-010.
- [Evidence](tasks/muscle-height-smoothing.md),
  [refinement/regression checks](../tests/test_tissue_inflation_regression.py).
  No sampling control or Manual-source semantics were removed.

### CH-009 — Validate actual geometry rather than normal rotation

Tissue crossing-rejection policy superseded by CH-016; the diagnostic classifier
and collapsed-face protection remain. Evidence below describes the historical policy.

- **2026-10-20; 0.2.2; Qualified.** Q02, T03, T11, T13.
  Baseline `dda3af4`; correction `3a13625`.
- **Before/problem:** smoothing rejected faces whose normals rotated over 90°.
  That was neither necessary nor sufficient for detecting an unusable deformation:
  a 0.1 m comparison accepted 36 new crossings, while later valid candidates could
  fail the normal test. A shared edge-intersection classifier also misclassified
  coincident Static PBD shell contact as a transverse crossing.
- **After/why:** validate the complete canonical mesh for new crossings/collapses.
  Intersection candidates must strictly straddle both triangle planes to count as
  transverse; touching shell boundaries are distinguished. Report large normal
  rotations as information instead of using them alone as rejection.
- **Evidence/outcome:** independent exact-predicate comparison confirmed the actual
  original folds. Shell pair 24/1127 had zero intersection length, confirming the
  false-positive contact. Genuine crossing, coincident contact, rotation, relaxation
  and actual tissue regressions pass with no tolerance/parameter reduction.
- **Limits:** this is discrete accepted-output validation, not continuous collision
  resolution, coplanar-overlap certification or anatomical approval. Pre-existing
  crossings are reported separately.
- [Diagnosis](tasks/muscle-height-smoothing.md),
  [quality tests](../tests/test_mesh_quality.py),
  [contact fixture](../tests/fixtures/tissue/boundary_contact.json).

### CH-010 — Independently certify iteration-limited height results

- **2026-10-20; 0.2.2; Qualified.** T11, R07.
  Baseline for this change `3a13625`; correction/runtime `3b69cc9`.
- **Before/problem:** settings-only edits legitimately reused the saved old 78×108
  base. At 0.02 m PIQP reached 250 iterations, and the migrated session rejected
  the result before checking whether it already met the application's requirements.
- **After/why:** for the maximum-iteration status only, run the existing independent
  KKT certificate at the unchanged `2e-7` tolerance. A certified candidate still
  goes through exact pin enforcement, certification again and geometry validation.
  Preserve `ITERATION_LIMIT` in the diagnostic ABI and show a warning; other solver
  failures are not reclassified.
- **Evidence/outcome:** actual retained-grid relative stationarity approximately
  `5.07e-9`, primal residual approximately `1.12e-26` before exact pins, relative
  complementarity approximately `8.17e-14`, and valid geometry. The packaged
  settings-only workflow succeeds without rebuilding the base or changing settings.
  The old 12-value ABI remains available; the new diagnostic ABI adds terminal status.
- **Rejected alternatives:** robust linear solving worsened convergence; variable
  normalization/fixed-variable elimination did not resolve this case; augmented
  curvature experiments were not qualified across the required amount range.
  None became production code.
- **Cost/limit:** the old grid can still take about 8.8 seconds. Recorded new-grid
  headless smoothing was 282.8–461.5 ms, inflation 32.9–35.6 ms and base preparation
  about 5.85 ms. These are fixture observations, not a controlled whole-app speedup.
- [Evidence](tasks/muscle-height-smoothing.md),
  [regression](../tests/test_tissue_inflation_regression.py),
  [diagnostic adapter](../src/anthroforge/native/tissue_smoothing.py).
  Combined CH-007–CH-010 qualification passed 1,325 tests, native/style/type checks,
  background GUI and portable checks. Raw Blender files, profiles and project copies
  are local under `build/muscle-height-smoothing/`; compact fixtures/tests are committed.

### Known limitation retained with the tissue correction

The original independent ordinary Curve `bc859526-c885-4d9b-abd9-a4b6b61d3d61`
still correctly rejects routing: its second fixed point is inside the cube,
0.08012986 m from the nearest surface, independent winding number 1. Isolating the
cube still fails; isolating the tissue succeeds. Its independently attached Fiber
and the tissue work. Moving that point or excluding the cube is a change of authored
intent, not a numerical tolerance fix. Neither was done. Keep this distinct from the
resolved inflation/smoothing defect when assessing the fixture.

### CH-011 — Outward surface snapping and consistent numeric editing

- **2026-10-20; 0.2.2; Qualified.** Q01, C05, C06, R02, R06.
  Baseline `a816ee3`; correction/runtime `275ff9d`.
- **Before/problem:** curve dragging and drawing independently applied signed normal
  offsets; negative offsets deliberately placed points inside. Ray calculations used
  doubles but narrowed barycentric coordinates and distance to `igl::Hit` floats.
  Number fields formatted/parsing with dot notation used a system-locale validator:
  the actual `uk_UA` configuration rejects `0.` and `0.25`; comma input passed the
  validator but failed JavaScript `Number`.
- **After/why:** keep ray hits double precision. A native placement helper uses the
  transformed face normal and nonnegative user offset plus two float epsilons times
  the maximum of one metre, coordinate magnitude and transformed bounds extent.
  Round displacement outward with `nextafter`. The small safety margin survives the
  curve adapters' float precision and remains below the routing contact floor.
  Curve edits, Place Points, surface drawing and cursor placement use this policy.
  Exact picking, retained bindings and measurements remain unshifted.
- **Numeric ownership:** one `UiNumberField` accepts dot or comma decimals without
  locale-dependent grouping, with separate integer policy and displayed-unit steps.
  A desktop `NumericEdits` adapter owns the existing begin/commit/cancel transaction.
  Scrubbing publishes ordinary shared operations live and commits one undo action;
  local tool drafts commit their value only on release.
- **Evidence/outcome:** 31 targeted native/history tests pass, including nonuniform
  and mirrored transforms, inside-camera hits, drawing, negative offset clamping,
  preserved measurement coordinates and complete clear routed segments between
  snapped opposite faces. Real QML keyboard/mouse checks pass decimal entry under
  Ukrainian/Romanian/English locales, integer dragging, undo and Escape cancellation.
  Vector editing also exposed NumPy scalars crossing into Qt as nonnumeric variants:
  the model received the edit but displayed values became -1/empty. The shared Qt
  value adapter now converts NumPy scalars to built-in Python values. Real vector
  typing followed immediately by dragging and undo passes; property-projection
  tests exercise float32/float64 without replacing stable curve identities.
  All 1,344 tests, three native CTests, style/type/numerical checks, real offscreen
  gesture checks and minimal-PATH portable checks pass. A hidden GPU render of the
  saved snapped-endpoint fixture shows its route around the cube's exterior.
  Numeric checks also cover rollback on window deactivation and owner destruction.
  Offscreen input and texture rendering do not establish visible-window acceptance.
- **Preserved contracts and limits:** displayed geometry remains the snap source;
  explicit anatomical bindings are unchanged. Face winding defines the exterior,
  including on open meshes; this is not a mesh-normal repair or general inter-object
  collision solver. Ordinary curves do not acquire attachments by snapping. Existing
  deeply interior authored points are not rewritten. The routing solver still checks
  whole paths; outward endpoint placement alone is not proof of clear segments.
- [Task/evidence](tasks/outward-snap-numeric-fields.md),
  [native regression](../tests/test_surface_snapping.py),
  [numeric history](../tests/test_numeric_edits.py),
  [real input acceptance](../tools/numeric_input_acceptance.py).
  Design references: [Qt locale validation](https://doc.qt.io/qt-6/qml-qtquick-doublevalidator.html),
  [PBRT rounding error](https://pbr-book.org/4ed/Shapes/Managing_Rounding_Error).

### CH-012 — Preserve route layout through solver preparation

- **2026-10-20; 0.2.2; Qualified.** C06, Q03.
  Baseline `9cc6c7c`; correction/runtime `3a03092`.
- **Before/problem:** `solver_fail1.anthroforge`, four surface pins on two cubes,
  failed at 24 samples. The planner's 24-point handoff passed collision checks, but
  a second uniform resampling changed per-span counts from 8/10/8 to 7/13/6, cutting
  corners and crossing both cubes. Independent segment checks identified crossings
  at segments 3 and 20. Increasing density hid the defect at 128 samples.
- **After/why:** prepare reference parameters and fixed-knot indices from the
  validated corridor allocation; pass its exact vertices into SQP. Remove the
  second resampling. The user's confirmed preference allows evaluated sampling to
  exceed the requested count when retaining required bends/knots needs more points.
  No authored preferences, points, clearance or iteration budget are rewritten.
- **Related continuation defect:** a zero distance threshold accepted zero-distance
  crossings in warm remaps. Handoff validation now uses the existing positive
  `max(1e-9, 1e-9 * world_length)` centerline tolerance and checks interval endpoint
  containment. Full clearance and recoverable warm feasibility remain distinct;
  invalid warm seeds use the existing cold replan.
- **Evidence/outcome:** exact original settings now solve; complete native segment
  checks pass. 41 routing/layout regressions pass, including all existing addon/skull
  parity cases, bound/unbound pins, cold/warm paths, closed-loop growth and the captured
  rejected seed. API undo/redo, roundtrip, consumer connectivity and topology locks pass.
  All 1,358 tests, three native CTests and the complete development gate pass.
  Real QML checks cover direct engine selection, undo/redo and a preference of four
  growing to 13 samples while retaining authored points. Minimal-PATH portable
  qualification passes; the executable opens, recalculates and saves the original
  case at 24 samples and the adaptive case at 13. Independent reopened-result checks
  confirm clear segments. Hidden GPU renders show the route around both cubes;
  the packaged capture has no warnings. No visible-window acceptance is claimed.
- **Preserved contracts/limits:** generated points remain solver variables, not new
  authored constraints. SCP consumers retain their own mesh density; exact standalone
  surfaces require the additional material work identified in CH-013. Native cancellation
  and the one-million-point bound remain enforced. This fixes sampling and validation;
  it does not establish complete pathfinding for arbitrary geometry or move interior pins.
- [Task/evidence](tasks/solver-fail1.md), [fixture](../tests/fixtures/routing/solver_fail1.json),
  [layout tests](../tests/test_routing_layout.py),
  [lifecycle tests](../tests/test_routing_layout_workflow.py).
  Design reference: [OMPL path interpolation](https://ompl.kavrakilab.org/classompl_1_1geometric_1_1PathGeometric.html)
  retains existing path vertices when adding samples. No new dependency was introduced.

### CH-013 — Exact corners with sampling-independent attachment correspondence

- **2026-10-20; implemented and qualified.** C06, S01–S04, A02–A04.
  Baseline `4be30b4`; comparison `18dfeba`; first implementation checkpoint `2868c05`.
- **Observed:** actual routed Fibers preserve bindings while growing 3 → 4 → 3.
  Exact loft station unions change mesh connectivity; downstream Tissue Base attachment
  resolution rejects old indices. Near-coincident station duplicates also cause degenerate
  tissue frames. The previous BODY-consumer check did not establish exact-surface safety.
- **Compared:** exact-corner geometry with a stable normalized material-coordinate probe,
  versus fixed consumer sampling on identical accepted paths. Numerical preparation is an
  isolated C++ experiment. After the requested visual comparison, the user approved exact corners.
- **Evidence:** exact probe preserves corners and has clear boundary segments. Fixed 32
  matches current uniform surface geometry but deviates 5.984 mm at the bend and crosses
  the cube on both boundaries. Fixed 8 deviates 24.707 mm and also crosses. These are corner
  deviations, not penetration depths. Real uniform-surface Base/Final bindings survive
  motion, undo/redo and reopening.
- **Production change:** preserve normalized arc-length grid axes and merge stations within
  `1e-12` of normalized length. Store source material coordinates on accepted tissue meshes;
  interpolation through crops/envelopes retains source/side provenance. Shared native frame
  resolution maps the captured material location to the current triangle and transports its
  tangent, normal and offset. It never nearest-recaptures or rewrites the saved binding.
  Anchors, dense Fiber fields and target-relative tissue constraints use the same service.
  Unchanged parameter domains retain the existing canonical correspondence implementation.
- **Rejected patch attempt (`9427d13`):** harmonic disk coordinates plus radial boundary
  transport passed finiteness checks but moved an attachment by 0.1173 m when a collinear
  boundary sample was inserted into an unchanged one-metre square. Interior coordinates
  depended on triangulation. Finiteness was insufficient evidence; that approach is removed.
- **Patch replacement:** store projected material positions and normalized boundary arclength.
  Signed mean-value coordinates transport positions using the union of both boundaries'
  stations, including new corners. Linear precision preserves unchanged planar geometry
  despite remeshing. Interior derivatives are analytic; exact edge interpolation uses
  symmetric derivative limits with a `1e-5` normalized-coordinate step. Current material
  triangles supply the actual 3D frame. Boundary queries select compatible material planes
  so a rim attachment cannot resolve onto a sheet face solely because they share an edge.
  All work remains native, cancellable and bounded. Metadata owns no live source handles.
- **Intentional donor difference:** two curved branch fixtures contain two duplicate vertices
  and zero-width strips from floating-point station unions. Tests retain the original donor
  data and compare against its canonical removal of those duplicates; other geometry/seam
  expectations remain exact. See [donor canonicalization](../tests/surface_donor_canonical.py).
- **Evidence so far:** real routed Fibers, exact Membranes, Tissue Base/Final Anchors and
  downstream Fibers survive growth/shrink, undo/redo and reopening with unchanged bindings.
  Native checks cover frames/offsets under nonuniform transforms, closed seams, branches and
  adaptive patches. Additional regression checks explicitly compare every captured position
  and frame across square/concave-patch resampling, resolutions 2/4/7, corners/edges, shell
  rims, rigid motion, scale and metadata restoration. Hidden GPU captures show the surface retaining both obstacle
  bends and returning to its original shape. Runtime `c30211d` passes the full gate: 1,378 tests,
  three CTests and native/Python style/type/numerical checks. Additional targeted tests verify
  target-relative goals and disposal of source handles while coordinate metadata remains
  owned. Unchanged-patch position drift measures at most `4.58e-16` m in the local view.
  A complete profile records 30 material-frame calls averaging 0.409 ms (max 2.099 ms),
  with no lost events or unattributed geometry bytes. This is a small profiled workload,
  not a general responsiveness benchmark. The canonical Windows package passes the complete
  minimal-PATH suite and exact-surface grow/shrink/save/reopen checks with unchanged captures.
  Its hidden GPU renders were inspected. Visible-window/manual editing is not claimed.
- **Preserved limits:** this does not guarantee collision-free interiors of arbitrary lofts.
  Authored topology locks, unsupported domains and cropped-away material remain explicit
  failures. Indexed custom tissue weight fields/selected face masks retain their existing
  topology qualification; they are not automatically resampled by this attachment repair.
  Old captures lacking source material metadata are not guessed from unrelated current meshes.
- [Task and measurements](tasks/routed-fiber-surface-stability.md),
  [reproducible experiment](../tools/experiments/routed_sampling/README.md).
  Design references: [libigl parameterization](https://libigl.github.io/libigl/tutorial/),
  [CGAL mean-value coordinate properties](https://doc.cgal.org/latest/Barycentric_coordinates_2/index.html).
  No new dependency is introduced; the vendored libigl MVC routine is explicitly marked
  broken upstream and is not used.

### CH-014 — Atomic automatic attached construction

- **Inventory:** A02–A05, C07, S01–S04; application orchestration and scheduling.
- **Observed limitation:** Create Tissue required attached construction or opened a
  source modal. There was no complete Surface-to-Membrane operation; issuing independent
  curve conversion commands would create multiple undo steps and partial graphs on failure.
- **Before:** separate explicit Anchor/Fiber captures and Surface creation; only Fiber
  creation had the automatic nearest-SCP default. Baseline `6f72018`.
- **Replacement:** one shared plan copies the required graph, remaps internal sharing once,
  captures new anatomical bindings natively, copies existing Fiber binding intent, and
  evaluates the Membrane using its retained correspondence. One coordinator job reserves
  every new output, captures dispatch-time data, validates reads, and publishes all records
  and owned resources into the initiating history action. Tissue jobs are registered before
  creation is terminal. Input changes replan safely; old histories replay their own captures.
  `anchor.create` also supports the shared nearest-SCP default.
- **Preserved:** original shapes, ordering, per-consumer transforms, canonical sampling,
  internal junction sharing, existing external bindings, cancellation, workspace association,
  one-action undo and complete saves. Numerical algorithms/clearance/collision rules are
  unchanged. No Python numerical fallback or second scheduler is introduced.
- **Evidence:** automatic Point/Curve/Surface workflows, mixed Fiber/Curve surfaces,
  branched seams, retained shape and bindings, bone-following, independence, undo/redo,
  injected capture failure, running cancellation, superseding edits and schema-4 roundtrip
  checks pass. Offscreen direct actions select the primary new object and exit editing.
  The hidden Direct3D render of the automatically converted arch was inspected; no visible
  window or physical input-latency acceptance is claimed. Full final qualification is
  recorded in the [task record](tasks/direct-tissue-stable-inspectors.md). Final runtime
  `be7e506` passes 1,397 tests and relocated portable checks. The complete native/development
  gate passed before the final explicit-role input-validation guard; final Python lint,
  typing and regression checks include that guard.
- **Intentional behavior/limits:** generic sources become independent attached copies.
  New implicit bindings choose ready SCP geometry, not Tissue Base/Final; explicit binding
  operations remain available for other targets. Missing supports fail without partial
  creation. Tissue inflation can still report its normal capability/geometry errors after
  successful attached-source creation. No general performance improvement is claimed.


### CH-015 — Direct branched placement and surface grouping

- **Date / affected IDs:** 2026-10-20; C04, C05, C07, S04.
- **Observed gap / baseline:** `99737ca` supports explicit junction editing and native
  branched surfaces, but placement cannot start at an existing control with a junction.
  Surface creation needs manual branch assignment even when connections determine it.
- **Previous approach:** create independent curves, join points through inspector selectors,
  create a main loft, then add each branch. Regular component picking selects a near-ray
  hit within a radius, which is different from the requested nearest projected control.
- **Replacement / ownership:** native projected-distance selection over cached displayed
  authored coordinates; explicit native first-sample seeding; one shared application
  operation authors the new curve and junction. The source remains canonical and existing
  junctions are reused. The common surface operation infers semantic groups from explicit
  point identities, with a read-only draft for multiple valid groupings. Partitions are
  generated lazily. Up to six branch curves use exhaustive parent
  assignments; larger graphs use exact identity matching and a minimum-two-roots check.
  With more than six children on two outer boundaries, any valid allocation proves at
  least two group partitions. Invalid graphs return reasons, not a grouping prompt.
  Numerical projection remains C++, graph policy remains Python.
- **Preserved contracts:** source geometry and bindings, point identities, workspace
  editability, subsequent placement/snapping controls, one-action undo, cancellation,
  ordinary scheduling and Manual prerequisites, surface sampling/material correspondence,
  native assembly and all-Fiber Membrane substitution. No proximity-based automatic welding.
- **Evidence:** 33 focused creation, placement, grouping, conversion and architecture checks
  pass. Actual offscreen QML right-click/menu, root preview, Shift continuation, completion,
  undo and explicit ambiguous grouping pass. Hidden Direct3D surface and converted Membrane
  images were inspected: continuous T-shaped branch seam and unchanged shape; vertices
  match the existing branch fixture and conversion result within 1e-10 / 1e-12 respectively.
  A 102-curve selection resolves ambiguity without enumerating all partitions. A cached
  10,000-control projection microcheck over 500 queries measured median 0.0271 ms and
  p95 0.039605 ms while native-style checks were running. This includes the Python/native
  call boundary, excludes index preparation and whole input/frame costs, and is not an
  application responsiveness guarantee. Local artifacts live under
  `build/branched-point-placement/`; qualification status is in the
  [task record](tasks/branched-point-placement.md). Final runtime `1490635` passes 1,417
  tests and the relocated portable suite, including branched creation and conversion.
  The full development/native gate passed before the final application-only matching
  correction; final Python, offscreen interaction and hidden GPU checks include it.
- **Rejected during qualification:** a 256-assignment search cap could misclassify an
  exhausted search as ambiguity and suggest duplicate roots. A 30-curve cross-connected
  regression exposed both a missed valid grouping and an invalid graph that prompted.
  Exact unweighted identity matching replaces that cap; 120 small graph cases agree with
  exhaustive assignment feasibility. This is application relationship policy, not numerical
  geometry/optimization, and changes no native evaluator.
- **Limits:** the projected query is a native linear scan of cached controls, not a new
  mesh-query accelerator. Existing open, outer-boundary, nonnested branch constraints
  remain. Generic branches are ordinary curves; attached conversion remains explicit or
  part of Create Tissue. No physical desktop-input or visible-window acceptance is claimed.

### CH-016 — Permit tissue self-intersections without repairing inflation

- **2026-10-21; 0.2.2; implemented.** Q02,
  T03, T11 and T13. Baseline `6918888`; work on `codex/tissue-intersection-policy`.
- **Before/problem:** `tissue_create.anthroforge` at Control Point amount 0.599,
  depth zero, fails before smoothing with 106 newly detected crossings and no collapsed
  faces. The user explicitly accepts these intersections and wants the existing
  inflation/smoothing mathematics retained. This is a product-policy change, not a
  claim that the crossed surface has been repaired.
- **After/why:** the shared native tissue acceptance function checks canonical
  connectivity, finite coordinates and new collapsed faces. Crossing counts remain
  available through the explicit diagnostic API but do not reject inflation,
  smoothing or relaxation. Relaxation invokes this policy in native evaluation so
  headless/direct callers and the application agree. No field, solver, tolerance,
  control-point radius, direction, topology or smoothing constraints change.
- **Evidence:** 29 targeted tests pass, including unchanged addon inflation witnesses,
  smoothing bounds/fixed vertices, crossed Pouch relaxation with exact backing,
  previous valid inflation regressions, cancellation and strict diagnostic checks.
  In-memory evaluation of the unchanged user project at 0.2 then 0.599 now publishes
  ready base/rest/intrinsic/final outputs. No project file was overwritten.
  Full suite at `e922aeb`: 1,421 tests pass; Mypy, focused Ruff and changed-native
  clang-tidy checks pass.
- **Limits:** attachment Boolean cleanup and ambiguous stacking queries are separate
  downstream changes, recorded in CH-017/018 below. The user approved a
  temporary base-backed closure for open tissue and an in-memory Boolean query mesh;
  the test's base and single-sided tissue each have 168 boundary edges. The original
  tissue and material bindings remain authoritative; added closure is not selectable.
  Skin handling remains deferred; no claim of downstream intersection immunity.
- [Regression fixture](../tests/fixtures/tissue/control_point_crossings.json),
  [tests](../tests/test_tissue_intersection_policy.py),
  [active task](tasks/tissue-intersection-policy.md). Raw local evidence is in
  `build/tissue-create-diagnosis/` and `build/tissue-intersection-policy/`.

### CH-017 — Transient exterior queries for confirmed placement

- **2026-10-21; 0.2.2; implemented.** Shared snapping/attachment
  boundary now distinguishes original-mesh preview from confirmed exterior queries.
- **Before:** nearest raw triangle could bind to a buried fold or sealed cavity.
- **After:** CGAL exact intersection arrangement through the pinned libigl adapter,
  followed by ambient-cell extraction, source-face filtering and per-face material
  mapping. Temporary closure uses the base belonging to the accepted final result,
  including Manual provenance. Added closure faces cannot be selected. Reversed
  exposed lobes survive; sealed cavities do not. Originals remain unchanged.
- **Ownership:** one native query service, bounded 64 MiB/64-entry owned cache tracked
  by existing profiler resource collection; attachments capture original triangle and
  barycentric coordinates. Resolution uses the original material surface. Confirmed
  curve edits run as coordinator jobs in the initiating undo step; expensive query
  preparation is never an interactive inline attachment recapture.
- **Evidence:** Windows native build and five query tests pass: nested sealed cavity,
  overlapping shells, open zero-volume sheet, actual compact crossed-tissue fixture,
  cancellation and cache leases. Three authored-placement tests pass for one-action
  undo/redo, cancelled gesture and unrelated later edits. Mypy and function limits
  pass. Subsequent interaction and release evidence appears below.
- **Limits:** exact remeshing observes cancellation between native stages, not within
  the CGAL call. This does not repair displayed geometry or establish safe skinning.
  Drawing/creation use the same confirmed query service, as detailed below.

### CH-018 — Geometric-normal support for ambiguous stacking

- **2026-10-21; 0.2.2; implemented.** The old inverse
  chart query selected minimum absolute distance along the provider's inflation
  field. Control Point inflation can point sideways, so changing that minimum to
  a maximum would not implement the confirmed geometric-normal rule.
- **After:** native area-weighted receiver base normals and the shared watertight
  ray/BVH query identify distinct positive provider hits. Multiple hits select the
  farthest support; coincident triangle-edge hits do not imply ambiguity. Ordinary
  single-hit vector transport, localized PIQP smoothing and exact constraints stay
  intact. Caches include base topology and new policy versions. Same-tissue crossing
  rejection is removed; other-tissue, bone, finite-coordinate and fold checks remain.
- **Evidence:** all 14 donor stacking cases and existing group/complete-geometry
  tests pass. A folded two-level provider chooses its outer roof at all nine receiver
  points, including a tangential inflation direction. Updated-provider/cache tests
  pass. Exact-constraint and inequality residuals remain below 2e-7 in this case.
  This fixture tests multi-valued support; it does not establish arbitrary physical
  contact or anatomical correctness. The actual folded-provider cross-section was
  inspected; complete release evidence appears below.
- **Provenance:** original donor hashes remain in `upstream_sources.json`; the
  maintained `sources.json` includes the three changed headers and new adapter.

CH-017 integration update: completed drawing/placed-point gestures and cursor surface
placement now use the shared confirmed query in coordinator workers. Raw preview stays
interactive. Per-sample native intent preserves unsnapped/plane samples. New snapped
edits supersede obsolete requests; undoing a later edit recovers the original pending
placement. Four authored-snap lifecycle and five creation/placement tests pass.

Final lifecycle qualification also covers target motion and ordinary transform-parent
motion during confirmation. The latter exposed double-applied movement when a saved
preview-world coordinate was reused after a parent update. Confirmed intent now carries
the selected anchor component identity; dispatch resolves its current world position
before applying the exterior correction. This preserves multiselection offsets and
does not add a second undo step. Both new regression cases and the production offscreen
curve-gesture suite pass. Full development gate at `010a948`: 1,439 tests; the subsequent
application-only corrections receive separate final full-suite/package qualification.

The portable mixed-tissue case exposed incorrect resource typing in the query adapter:
a CURVE material base is a retained path, not a missing mesh. Only SURFACE construction
supplies the accepted backing mesh for temporary closure. Radial/swept generated shells
remain queryable without that mesh. The save/reopen/conversion regression passes alongside
the sealed-cavity and original-material tests; no resource or geometry is substituted.

CH-016–018 final qualification: runtime `7438a62` passes the complete relocated Windows
portable suite with minimal PATH, including cavity-safe confirmed placement, mixed-tissue
conversion after reopening, retained material bindings, stacking and hidden rendering.
Final application/numerical suite: 1,442 passed; full native/development gate passed at
`010a948`, with unchanged native code afterward. Actual query/stacking shapes were inspected.
The user source file is unchanged. The native query is visible separately in the existing
profiler (about 0.693 seconds in one local run, not an input-latency measurement).
Bundled CGAL/Boost headers compile offline. See the [current validation record](development_status.md#tissue-queries-stacking-and-readable-controls-022)
for artifact identity, UI checks and evidence limits.

### CH-019 — Isolated PIQP routing-backend comparison; production unchanged

- **2026-10-21; C06; experiment, not adopted.** The user asked whether PIQP improves
  routing performance. The current native banded/active-set candidate solver was
  compared with sparse and dense PIQP 0.6.4, using identical quadratic objectives,
  linearized contacts and pins. Numerical assembly and iteration remain in C++.
- **Preserved:** original planner, exact pins, trust limiter, CCD, sampling,
  acceptance and final validation. Generated benchmark adapters live outside app
  imports. Neither production source nor project inputs were changed.
- **Evidence:** 22 input variants, 1,584 serial complete-route trials, matched inner
  subproblems, another tolerance block, baseline instrumentation-cost comparisons,
  existing runtime-profiler captures and inspected route overlays. Sparse PIQP is
  slower on small problems and most cold anatomical cases, but reduces the heavy
  256-sample attached warm route from 379.37 to 72.76 ms. Identical warm QPs take
  373.82 versus 53.78 ms, with tighter constraint residuals. Dense PIQP is slower.
  These local native-route timings do not establish UI latency or a backend policy.
- **Counterevidence:** one historical skull input fails independent clearance for
  every backend; its first fixed point is about 5.50e-8 inside the cranium. Using
  existing outward snap in a diagnostic copy makes every backend pass. Original
  inputs remain unchanged. The current bounded active-set loop can return unequal
  active/dual list sizes at its cap; such diagnostic stationarity is unavailable.
  This result-consistency risk is recorded, not repaired under a speed comparison.
- **Decision:** retain production routing. Sparse PIQP merits a separately qualified
  adaptive-backend experiment for heavy contact systems; no universal replacement
  or safe sample-count threshold is established. Full development gate: 1,442 tests
  and all three native tests pass. No new packaged backend is claimed.
- **Reproduction and limits:** [comparison record](tasks/routing-piqp-benchmark.md),
  [machine-readable evidence](tasks/routing-piqp-evidence.json),
  [isolated tools](../tools/routing_qp_benchmark/README.md).


### CH-020 — User-selectable ROUTED QP backend and consistent capped active sets

- **2026-10-21; C06; 0.2.3.** The CH-019 benchmark found workload-dependent sparse
  PIQP gains. The user requests an explicit application preference, retaining Custom
  as default and applying changes only to future calculations.
- **Old/new:** fixed Custom candidate solver becomes an owned per-job strategy.
  Sparse PIQP uses identical objective/pin/contact assembly, 1e-9 absolute/relative
  and duality-gap tolerances, max 250 inner iterations. Reuse setup only for matching
  dimensions/sparsity. Selection is captured at dispatch, including preview jobs;
  no ambient global state or silent fallback. Saved diagnostics and profile spans
  retain backend identity. Preferences do not modify projects or schedule work.
- **Required correction:** the Custom loop changed active membership after the last
  capped solve, then returned multipliers belonging to the preceding membership.
  CH-019 measured 34/94 mismatched calls in the heavy warm case. Stop before that final
  membership edit so candidate/active/dual agree; a native cap regression exercises
  this exact condition. This is a consistency fix, not a replacement objective.
- **Preserved:** planner, pins, trust limiting, CCD, outer acceptance, retained corners,
  material bindings, cancellation, result lifetime and failed-result retention. Earlier
  historical points slightly inside surfaces are not moved or excused by this change.
- **Evidence:** final development gate passes 1,498 tests and four native contracts,
  including both backends on 18 compact cold/warm fixtures, independent clearance/pins,
  concurrent invocation, dispatch capture, original ABI and failure retention. Material
  attachment workflows pass under both backends. Actual Preferences QML inspected
  offscreen; selection preserves results and explicit evaluation uses PIQP for Fibers.
- **Performance:** 528 serial production routes over 22 inputs show workload-dependent
  gains: heavy 256-sample warm Fiber medians 325.55 ms Custom / 61.51 ms PIQP; the actual
  24-sample cold fixture is 9.21 / 11.82 ms. Shapes inspected; 21/22 inputs clear for both.
  The known historical skull pin slightly inside Cranium remains unchanged. These are
  route timings, not UI latency or a universal PIQP advantage. CH-019 numbers describe
  its pinned original Custom implementation, before the consistency correction.
- **Qualification:** the canonical 0.2.3 executable passes the complete relocated
  portable suite, saved/profile provenance, Qt-free headless checks and offscreen UI /
  hidden-render acceptance. No interactive desktop acceptance is claimed. See
  [the task record](tasks/preferences-routing-023.md) and
  [release evidence](development_status.md#preferences-and-routed-backends-023).

### CH-021 — Qualify original geometry before confirmed-query cleanup

- **2026-10-21; Q02, G02; 0.2.3.** Every uncached confirmed query previously performed
  exact intersection remeshing, exterior classification and preparation of a new mesh.
  The user requests reuse when the original already satisfies every cleanup requirement.
- **Change:** native qualification checks unique/nondegenerate/manifold input, exact
  intersection predicates, exterior-connected cell exposure and selectable-face
  orientation. The query adapter verifies complete unchanged source correspondence,
  including temporary closure. Qualified queries retain the original allocation/BVH;
  unqualified inputs use the unchanged exact Boolean builder. No intersection-only
  shortcut, tissue mutation, Python geometry loop or new scheduler exists.
- **Preserved:** sealed-cavity exclusion, exposed reversed lobes, nonselectable temporary
  closure, original material bindings, preview behavior, safe cancellation and cached
  revision identity. Mesh/backing changes cannot reuse a previous qualification.
- **Accounting correction:** the old query cache called a draft-only size function on
  prepared meshes and recorded zero bytes. Scoped native accounting now includes full
  prepared storage and deduplicates aliases. Budget eviction releases only cache ownership;
  live query leases remain valid. The existing draft API contract is unchanged.
- **Evidence:** the full development gate passes 1,514 tests and five native contracts. Cases cover
  original allocation reuse, cavities without crossings, reversed orientation, duplicate
  seam vertices, temporary closure, changed geometry/backing, material bindings, byte
  eviction, oversized entries and cancellation. Six serial counterbalanced rounds over
  nine cases preserve every oriented triangle geometry hash against the previous runtime.
  Complete preparation improves 14.895 to 8.697 ms on the actual clean base and 6.014 to
  4.307 ms on radial tissue; small nested cavities add about 1.17 ms before cleanup.
  Dirty outputs still require cleanup; no general UI-latency improvement is claimed.
  Actual shapes inspected. The relocated packaged application passes clean/cavity
  placement, material capture, profiling, persistence and offscreen/hidden-render tests.
  [Release evidence](development_status.md#confirmed-query-reuse-023) records limits and
  [the task record](tasks/confirmed-query-reuse.md) links reproducible measurements.

### CH-022 — Expose tissue authoring policies and proportional profile scaling

- **2026-10-21; T04, T05, K01; 0.2.3.** The addon audit identified missing authoring controls:
  boundary attenuation power, automatic stack families/discovery allowance, full side
  copying and proportional station depths. Existing evaluators already support Boundary
  Power and stack family/allowance; no inflation or stacking objective is replaced.
- **Old/new:** unique families and hardcoded 0.5 discovery allowance become authored
  per-tissue policies passed into the existing native stack domain. Matching named groups
  suppress automatic pairs; explicit overrides remain eligible, matching the donor.
  Membership read signatures and candidate invalidation now include these policies so
  stale jobs cannot publish old plans. Intrinsic geometry remains reusable.
- **Profile:** a native batched parameter adapter scales four depths by a finite
  nonnegative factor, validating all outputs before writing. Desktop Overall depth sets
  the maximum using the same adapter; a frozen gesture baseline preserves proportions
  through zero and back. Peaks/roundness/direction remain unchanged. After committing an
  all-zero profile, a station edit/reset establishes proportions again.
- **Ownership:** side copying remains a shared validated application edit (entire
  inflation/smoothing record, current part/all current parts); source/connector identities
  and inactive historical settings remain untouched. Qt transport snapshots projections
  and converts return arrays without moving numerical work into UI/Python loops.
- **Evidence:** the full development gate passes 1,534 tests and all five native contracts.
  Actual offscreen inspector typing, drag, cancel, undo, copy and preview checks pass.
  Hidden geometry renders inspect proportional raised profiles, copied envelopes and
  grouped stacking; picking agrees. The source CLI batch round-trips new settings.
  The relocated runtime `2287808` passes the full portable suite, including the new authoring
  commands and saved settings. No interactive desktop acceptance or new performance gain
  is claimed. [The task record](tasks/tissue-authoring-controls.md) records reproduction.

### CH-023 — Inspect accepted tissue stages and spatial findings without changing evaluation

- **2026-10-21; Q05, supporting presentation/inspection; 0.2.3.** Stage geometry and
  material provenance already existed, but the desktop lacked stage comparison, clicked
  constraint explanation and locatable detailed geometry findings. This adds read-only
  presentation/diagnostics rather than a new inflation, repair or acceptance algorithm.
- **Approach:** native canonical/sparse material correspondence samples the selected
  reference at target vertices, transforms displacements into world metres, and prepares
  bounded colored render chunks. It does not fit nearest points, mutate sampling or alter
  topology. Incompatible accepted bases fail explicitly; reverse base matching is rejected
  because a base location can have multiple inflated sides. Statistics are vertex-weighted,
  not area/volume integrals. Native point queries sample source flags and the actual
  constrained-region core/feather functions; zero-height evidence uses accepted rest, not
  a relaxed or stacked position. Explanations are not a causal solver-force decomposition.
- **Geometry checks:** reuse qualified BVH/transverse predicates, with strict plane
  straddling to exclude contact. Degenerate faces use relative area tolerance `1e-12`;
  plane straddling uses 64 machine epsilons times coordinate scale. Shared-vertex self
  pairs, coplanar/touching cases, containment and penetration depth are outside this check.
  At 512 findings, scanning stops and reports truncation. Original topology and triangle
  IDs are retained. Self-intersections remain permitted under CH-016.
- **Execution/lifetime:** manual Issue jobs and read-only inspection jobs use existing
  dispatch capture, cancellation and stale publication rejection. Geometry changes mark
  detailed findings stale without rerunning them. Display buffers own their source meshes,
  stay outside project state, and switch with picking at frame boundaries. Profiler memory
  inventory includes these owners. Frozen report replay preserves the selected stage view.
- **Evidence:** real Control Point crossing fixture, cropped one/two-sided correspondence,
  exact backing/region weights, transformed crossings, cancellation, retained revisions,
  resource disposal and buffer-type replacement are exercised by dedicated tests. Actual
  hidden GPU captures were inspected for overlay, displacement, point markers and occluded
  face witnesses; that inspection found and corrected the framing-contract mismatch and
  added labeled x-ray guides. [Task evidence](tasks/tissue-inspection.md) records final gates,
  package qualification and limitations. No new physical-contact guarantee is claimed.
- **Idle projection:** profiler review found repeated native matrix preparation on unchanged
  inspection ticks. Desktop projection now refreshes only when the document, settings, jobs
  or Issues revision changes; an explicit 100-tick test verifies no repeated preparation.
  In the scripted recorded workload matrix calls fell from 862 to 244. This is removal of
  redundant preparation, not a claimed general frame-rate improvement.

### CH-024 — Explain stacking support and paint material fields through native queries

- **2026-10-21; T09, K01, Q05; 0.2.3.** Existing field point
  assignment and stacking configuration did not provide brush strokes or show evaluated
  support. Native support extraction now uses the production material masks, verifies the
  accepted plan and displays its intrinsic frame. Geometric ordering and active support
  are reported separately: excluded pairs can still have an ordering record.
- **Painting:** native screen projection and mesh BVH occlusion are cached by immutable
  geometry, transforms, field correspondence and camera. The cache is bounded to four
  entries/64 MiB, with existing profiler cache/ownership tracking. A stroke uses distance
  to the screen polyline, smoothstep/power falloff and maximum per-domain coverage against
  its starting weights. Event frequency therefore does not accumulate additional strength.
  Visible-only is the default; Paint Through bypasses occlusion. Base samples can influence
  multiple tissue sides; Rest samples retain their own material correspondence.
- **Ownership:** numerical work and colored buffers stay native. The existing read-only
  inspection scheduler captures/revalidates inputs. Preview does not mutate anatomy;
  releasing commits through the shared field command as one undo action. Interrupted or
  obsolete strokes cannot commit. Existing material lookup now exposes its interpolation
  coefficients to painting, retaining the same correspondence rules for attachments.
- **Evidence:** native visibility, external occlusion, event-rate independence,
  single-sample radial fields, Base/Rest commit/undo, cancellation, stale inputs and staged
  desktop colors pass focused tests. Existing material-binding/fiber tests also pass.
  Hidden GPU paint preview and frozen inspection export ran successfully; the generated
  color surface was visually inspected. QML stroke/undo/cancellation, profile and full-gate
  results are included in the qualification follow-up below.

### CH-025 — Section displayed geometry without changing topology

- **2026-10-21; Q01, Q05, supporting presentation; 0.2.3.** A world plane
  now cuts the selected tissue and compared stages, optionally surrounding geometry.
  Native triangle-plane queries produce bounded contour segments. Coplanar patches emit
  boundary edges without their internal triangulation. Reports count coplanar faces and
  flag truncation; no remesh, cap or replacement anatomical surface is generated.
- **Picking/rendering contract:** Qt CustomMaterial discards the hidden half-space;
  native BVH ray traversal rejects hidden candidates and continues to the next visible
  intersection. Returned triangle IDs and barycentric locations remain those of the
  original accepted mesh. Measurement and tissue-point inspection share this boundary.
  Ordinary queries use the existing unclipped path. Authoring geometry remains complete.
- **Execution:** plane movement updates presentation immediately and coalesces contour
  work in the shared inspection scheduler. Stale contours disappear until the current
  plane/revision is ready. Scoped masks are cached for repeated pointer queries. Stage
  comparison uses one world plane, not separately fitted per-stage planes.
- **Evidence:** transformed/coplanar/outside-plane native cases, picking the visible
  far surface, scope changes, comparison stages, read-only history and frozen report
  settings pass focused tests. Hidden GPU tissue-only and whole-scene cutaways were
  inspected. QML controls, camera persistence and frozen replay also pass. This is a geometric
  section view, not a boolean union or tissue repair.

### CH-026 — Optional route snapshots and material constraint-goal witnesses

- **2026-10-21; C06, A04, T09, Q05, R10; 0.2.3.** Ordinary
  routing previously exposed aggregate counters only. Explicit read-only diagnostic jobs
  now capture bounded world-space reference/planner/seed/trial/final paths and native contact
  witnesses from the same Custom/PIQP execution. Normal solves allocate no trace. Complete
  path records are omitted when budgets are exhausted; truncation is explicit. Cancellation
  remains cancellation, while a completed failed solve retains evidence with `success=false`.
- **Shared inputs:** Fiber attachment and junction resolution was extracted into the common
  curve input boundary, used by both ordinary evaluation and diagnostics. Preferences and
  geometry are captured at dispatch; current-read validation rejects superseded evidence.
  A diagnostic never adopts Fiber edit bindings, publishes path geometry or changes undo.
- **Goal witnesses:** native inspection reuses the production source-relative region-goal
  formula and retained target binding resolver, then interpolates through material identity.
  It reports world goals, displayed results and distances. Current target-relative goals
  are explicitly distinguished from historical accepted output; no force decomposition is
  implied. The formula and tissue constraint application are unchanged.
- **Evidence:** Custom/PIQP trace versus normal final coordinates/counters, moved
  Fiber bindings, failure retention, cancellation, capture limits, source offsets and Manual
  target/result divergence pass focused tests. Actual offscreen QML brush strokes, undo,
  Escape, section controls and route action passed. Hidden GPU/profile and complete-gate
  results are recorded below; packaged qualification is recorded with the delivery evidence.

### CH-024–026 qualification follow-up

- Actual offscreen QML and hidden D3D11 tests cover painting release/cancel/undo, stacking
  footprints/displacement, section scopes, routed contacts, failed planning and frozen replay.
  Routes around the cube and the retained failing-route output were inspected. Contact
  markers make near-zero-length contact witnesses visible without exaggerating their gaps.
- An 8,192-point footprint stalled QML activation because geometry crossed reference-sequence
  getters repeatedly. `ViewSnapshot` now copies geometry once per change; status maps contain
  metadata only. A regression walks all points and 100 unchanged reads without another Python
  snapshot call. Both recording-on/off hidden scenes now complete. This fixes presentation
  transport, not stacking mathematics. Footprints show clipped support polygons, not a merged
  outer silhouette; dense triangulation and output truncation are explicit limitations.
- Camera saves exposed overly broad document-revision invalidation. Inspection and brush
  signatures now compare immutable scene records while excluding workspace/camera metadata.
  Scene edits and changed backend preferences still invalidate affected evidence. Regression
  tests preserve live/frozen route steps and active paint across camera saves.
- Scripted profiler captures: native paint preparation 2.599 ms (one call), two strokes
  0.166/0.314 ms using the same preparation; section contours 0.164 ms; support footprint
  8.837 ms; successful cold route diagnosis 11.622 ms. These are inclusive instrumented wall
  durations on small fixtures. Hidden GPU readback runs do not emit real window presentation
  intervals, so no display-latency/FPS guarantee follows. Full gate and relocated executable
  results are recorded in the task/development validation documents.
- The dense 8,192-point support overlay's first Canvas paint took 53.076 ms in the recorded
  scene; copied snapshot activation peaked at 33.498 ms. This is bounded but can cause a
  visible hitch on dense support diagrams. No general frame-rate claim is made. Subsequent
  optimization should target overlay projection/transport, not the stacking solver.

### CH-027 — Editable target-driven Shrinkwrap (2026-10-21)

Previously the application supported only Hook and Lattice deformation; importing
the already wrapped scapula would lose its live rib relationship. The user rejected
that approach. The native nearest-surface adapter now consumes accepted target geometry
through explicit surface roles. Target pose and geometry are separate declared inputs;
existing revision guards, scheduling, undo, resource snapshots and failure retention
remain authoritative. Copies remap internal targets and retain external references.
Source formulas and provenance are in `native/migration/BLENDER_PRIMITIVES.md`.
Evidence: 24 Blender 5.0.1 weighted/transform/offset reference cases and focused
application lifecycle checks passed. Both scapulae now use the raw source plate and
live rib target in the delivered assembly. Their local deviations are documented below;
source and native shapes were inspected separately from API success.

### CH-028 — Segment construction and Boolean material identity (2026-10-21)

The previous body primitive could not express the approved node-group controls.
Segment Chain now constructs circular, capped segments natively from lengths, radii,
bends, spread and an AUTO radius profile. Adjacent-pair bending reproduces the source;
cumulative bending is explicit. Exact exterior union uses the existing CGAL adapter.
G10 is owned by `native/src/segment_chain.cpp`; `test_segment_chain.py` compares
Blender Index/Big_Toe raw output, including zero-length profile behavior.

Union triangle numbers change with parameters. New per-triangle provenance stores
original triangle identity and barycentric coordinates at each output corner,
avoiding ambiguous shared-vertex identity at seams. Attachment frames follow that
material location; a location newly covered by the union fails explicitly rather
than silently selecting another face. SCP bindings now retain their capture resource
alongside Fiber/Anchor bindings. Provenance survives deformation, refinement, shell
construction, saving and normal resource ownership. Numerical work remains native.
Evidence: changed-triangulation, child attachment, round-trip and deformation tests
pass; full checkpoint suite 1,635 passed. Full source migration comparison then
exposed reversed segment side winding relative to the caps, which made exterior
classification discard whole segments. Side winding now follows Blender's
Curve-to-Mesh topology. Directed-edge and positive-volume tests cover the defect;
all ten source final digit surfaces agree within approximately 2e-6 scene units.
Zero radius is permitted only for a disabled zero-length segment. Full-file visual
comparison, retained attachments, independent counterpart edits and undo now pass.

### CH-029 — Explicit subdivision and local displacement (2026-10-21)

The scapula requires Simple subdivision before Shrinkwrap and local-Z displacement
afterward. Baking either into the source would hide approved editable stages.
G11 uses native linear face/edge subdivision and weighted constant local displacement
in the ordered modifier stack, followed by existing thickness. Body bases can also
be refined before their BASE lattice. Topology edits use shared attachment locks;
estimates account for refinement growth. Compact Blender subdivision coordinates,
ordered stage persistence and topology locking pass. The migrated scapulae preserve
the stage sequence; their target differs intentionally at connected rib seams. Native
subdivision is qualified against Blender Simple for the migration's quad stages, not
higher-level nonplanar n-gons. Ilium instead fits its editable cage against captured
Blender pre-bend cap surfaces; earlier coarse/native-n-gon fits were rejected.
The migration also exposed an independent BODY closure error: fixed-length pieces
on closed guides inherited closed body topology. Only whole-guide fitted bodies
close now; a fixed-length piece retains its caps while its path distance can wrap.
The regression checks its spherical (rather than toroidal) mesh topology.


### CH-030 — Dependency-safe pose batches (2026-10-21)

Whole-document evaluation of the 59-SCP migration stalled with 52 queued jobs.
The output graph was acyclic, but a single pose batch waited for geometry whose
controls required a pose from that same batch. Attachment admission now partitions
outputs at intervening non-pose dependency stages, retaining batching of direct
pose chains. The coordinator still owns reservations, dispatch capture, cancellation
and publication; no dependency is ignored. Existing cycle failures remain explicit.
Regression coverage includes simple batch retention, pose/geometry chains and real
cycles. The migrated file now completes full evaluation, shared-hook edits,
independent opposite-side chain edits, undo and save/reopen. Maximum placement
change during binding establishment was 3.4e-7 scene units.

Generated Segment Chain vertex membership changes under its exact union and disabled
segments. Indexed/weighted final-geometry bindings are rejected at document validation;
whole-target deformers and Hook-weighted lattice cages remain available. Material
attachments continue using triangle provenance. This does not enable direct mesh editing.


Migration qualification for CH-027-030: all 59 entries (33 originals, 26 independent
counterparts) complete evaluation. Approved mesh imports and raw pre-deformation sources
are explicit; no rejected native construction falls back to a final mesh. The 20 native
digit chains agree with source surface samples within approximately 2e-6 scene units.
Ilium maximum/mean/p95 deviation is 0.01143/0.000394/0.002249 (source diagonal 4.77),
with the broad rim/underside retained. Rounded spine and connected rib seams are approved
construction differences. Ribs max/mean deviation is 0.12168/0.01210; live scapula target
response max/mean is 0.09459/0.01854. These are two-way vertex-to-surface measurements,
not continuous Hausdorff bounds. The comparison page contains original and opposite-side
front/side images. Startup attachment reevaluation changes geometry by less than 1e-12.

Separate ownership review: typed definitions and relationship policies remain in core;
commands share validation/transactions; native C++ owns geometry, union and material
queries; the existing coordinator owns execution and publication. Lazy worker mesh views
avoid constructing wrappers for unrelated assets per Shrinkwrap call. The desktop value
adapter recursively converts identity-free typed settings while retaining identity-bearing
incremental records; actual visible-field tests caught and fixed missing parameter values.
See the task and development validation records for final gate/package evidence and limits.


### CH-031 — Preserve authored open-loft material correspondence (2026-10-22)

- Affects S01/S02, tissue input preparation; defaults and inflation kernels unchanged.
- Evidence: four randomly selected canonical addon muscles were reconstructed with exact
  saved Free paths on the migrated skeleton. Reassigning correspondence by arclength
  increased mesh density and changed cross-sections. TFL inflation differed by 0.315
  scene units; merely preserving curve positions did not preserve its material loft.
- Change: optional per-source stations belong to SurfaceAlignment and reference stable
  authored point IDs. C++ maps evaluated path parameters to these retained stations,
  preserves evaluated corners and normalizes the accepted material domain. Duplication
  remaps identities, persistence retains definitions, missing points fail explicitly,
  and Realign deliberately resets correspondence. Existing surfaces remain unchanged.
- The one-off migration preserves donor transverse density and selects resolution 3,
  which adds no evaluated refinement to these already denser donor grids. No mesh
  substitute, Python numerical fallback or special-case muscle evaluator is used.
- Observed bilateral parity: FCR, sartorius, pronator teres and TFL inflation meshes
  match within 6.4e-7 scene units, with original vertex counts. Two-sided inflation and
  the material-domain crop are retained. External captures and comparisons are in the
  run linked by [task context](tasks/four-muscle-migration.md).
- Tests: native mapping/reversal, incompatible sampling, edit stability, copy, save,
  reopen, explicit Realign/undo and stale identities. The Windows development gate,
  final 1655-test suite, five native CTests and portable checks pass. The installed
  executable recalculates all 38 migrated construction/tissue targets and renders
  the saved project without a visible window. This is not interactive acceptance.
- Scope: explicit stations require complete open ordinary loft inputs and exact
  sampling. They do not silently apply to closed paths, ranges, or branched layouts.
  CH-033 subsequently extends explicit stations to complete open branched layouts.

### CH-032 — Query usable triangles without changing authored geometry (2026-10-22)

- Affects A01–A03 and shared nearest-surface consumers.
- Observed failure: remaining-muscle migration encountered Boolean exterior slivers
  with squared cross-product area 3.97168e-35. Nearest-point selection could return
  such a triangle, then barycentric capture rejected it. This depended on the target
  and queried point; rebuilding alone did not reliably resolve the failure.
- Before: Surface indexed every triangle and rejected the selected triangle later.
  Now: the transient world-space query index includes only triangles satisfying the
  existing 1e-30 squared-area resolution threshold and maps hits to original face IDs.
  Empty usable sets fail explicitly. No document mesh, topology, binding identity or
  Boolean exterior policy is changed.
- Barycentric coordinates use oriented cross products instead of subtracting nearly
  equal Gram products, avoiding cancellation for thin but resolvable triangles.
  Libigl nearest queries still determine the nearest position; this change does not
  claim exact interior projection for arbitrarily ill-conditioned triangles.
- Targeted evidence: 15 point/field/exterior-query tests pass, including sliver
  exclusion, original-index retention, offset resolution and an all-degenerate target.
  Five native CTests pass. Previously failing migrated scalenus/iliocostalis units
  now reproduce their saved source inflation within 2.3e-7 scene units.
- Ownership: filtering and numerical coordinates belong to the shared C++ spatial
  query; Python migration retains ordinary application capture and transactions.
  The final 1669-test gate and canonical portable suite pass; complete assembly
  qualification is recorded below under CH-036.

### CH-033 — Retain correspondence through branch evaluation (2026-10-22)

- Affects S01/S02 and branched tissue base preparation.
- Observed: the saved deltoid's explicit material stations were absent from the
  standalone branch adapter. Arclength reconstruction yielded 6646 vertices instead
  of 859 and a 0.7468 scene-unit maximum two-way vertex-to-surface discrepancy.
- The shared correspondence operation now accepts all curves of an open branch
  assembly with empty transverse-density overrides. The branch adapter forwards
  each consumer's retained alignment to the existing native path/branch pipeline.
  Native assembly, shared seam identity, connector and inflation algorithms stay unchanged.
- The one-off transfer additionally retains the source composite surface's normal
  direction; ignoring that authored setting inverted deltoid inflation. With both
  correct inputs the 859-vertex output matches within 2.63e-7 scene units.
- 26 correspondence/branch/native parity tests pass, including shared sections after
  deformation, exact seam counts, save/reopen/recompute, and invalid-density rejection.
  Branch addition cannot silently discard an existing ordinary-loft material mapping.
- Scope remains complete open curves with exact evaluated-corner preservation.
  The final 1669-test gate, canonical portable suite and complete assembled
  qualification pass (CH-036); this is not anatomical reapproval.

### CH-034 — Valid initial diagonals for generated quads (2026-10-22)

- Affects G02 and generated surface/tissue mesh preparation. The final migration
  audit added triangle-centroid samples to its two-way vertex-to-surface comparison.
  Matching vertices had hidden 15 incorrect deltoid quad splits (maximum surface
  discrepancy .0289393) and three biceps splits (.000588219). Smaller cases occurred
  in eleven other base/envelope pairs, including two previously migrated families.
- Before: every generated quad used diagonal 0–2, including concave/folded quads
  where those triangles overlap. Initial construction now uses Blender 5.0.1's
  `is_quad_flip_v3_first_third_fast` rule and switches such quads to diagonal 1–3.
  Source paths, hashes and attribution are recorded in the primitive provenance.
- Ownership stays in native mesh preparation. Polygon corners, authored vertices,
  material identities and inflation equations are unchanged. Deformation and
  finalization continue to reuse compatible accepted triangulation; they do not
  retessellate moving geometry. Existing files are not silently rewritten on load.
- A bounded donor-case experiment using that rule reduced deltoid/biceps sampled
  discrepancies to 2.63e-7/2.39e-7. A native regression checks concave coverage,
  picking outside the polygon and preserved connectivity after later deformation.
  The 39 focused geometry/correspondence/branch tests and native CTests pass.
- This migration regenerates its affected pre-delivery result caches through the
  normal coordinator, keeping authored definitions. Full assembly and package
  qualification with the repaired tessellation pass (CH-036).
- The first integrated audit then exposed a second ownership boundary: single-side
  inflation inherited its base's connectivity even before its own first publication.
  Intrinsic finalization now selects initial triangulation for the completed tissue
  surface after relaxation/crop; later results reuse compatible accepted topology.
  The native operation retains vertex/polygon material domains and refuses to discard
  incompatible retained triangle provenance. It does not change the deformation API.
  A regression reproduces the base-to-inflated concavity and checks first coverage,
  source immutability and later connectivity retention. Crop checks also pass.

### CH-035 — Stable Section Profile poles and material crop triangulation (2026-10-22)

- Affects tissue Section Profile directions, stacking direction queries, and material
  cropping. Final migration recomputation exposed round-off-sensitive collapsed poles:
  FCU base changes around 2e-14 changed inflation by .003; the radial FDS pole could
  reverse one entire row of normals and change its envelope by .0194 scene units.
- The qualified profile adapter now applies the existing scale-relative frame-area
  validity threshold before normalization and orientation propagation. Degenerate
  boundary frames contribute zero to smoothing/section averaging, as exact collapsed
  source coordinates did. Positive-height degenerate interior samples still fail.
  Inflation and stacking share the corrected direction function. Pinned addon source
  bytes remain unchanged; profile depths, shape formula and smoothing modes are retained.
- Display quad tessellation and material-domain triangulation are distinct policies.
  Native cropping previously reused display triangles. The adductor magnus base's
  changed display diagonal introduced a .00203 output discrepancy despite unchanged
  vertices. Cropping now ports the addon's dominant-plane projection, convex fans,
  concave ear clipping and nonplanar-quad fallback. Wholly excluded faces are skipped
  before triangulation; material interpolation and source-face identities remain.
- Recomputing the actual FCU, both FDS bellies and adductor magnus with these changes
  matches saved donor surfaces within 4.86e-7 scene units, using vertices and triangle
  centroids in both directions. Evidence: `roundoff-and-material-crop-experiment.json`
  in the all-muscle migration run. Synthetic collapsed-pole and nonplanar material
  quad regressions pass, alongside existing addon inflation/crop fixtures. Full
  assembly, lifecycle and packaged qualification pass (CH-036).

### CH-036 — Declared Fiber deformation supports (2026-10-22)

- Affects A03–A05. Full-assembly bone editing exposed three failed Fiber fields.
  Their explicit endpoint bindings were correct, but dense capture had silently
  used unrelated tissues already present in the document. Subsequent cropping of
  those tissues invalidated material locations absent from the Blender sources.
  Endpoint/crop tolerances were investigated and rejected as the cause.
- Previously creation and editing captured dense influences from all selectable
  anatomical surfaces. The shared application support policy now separates
  endpoint selection from dense deformation candidates. Skeletal fibers use SCP
  candidates; fibers explicitly attached to tissue use their selected parents,
  including an explicitly selected SCP. Any-parent endpoint selection still works.
- This restores the production addon's distinction in
  `core/vcp/fiber_node_attachment.py` and `core/vcp/attachment_surface.py`.
  Native field capture, blending, retained pins and material resolution are unchanged.
  Creation and current-shape editing use the same policy; no numerical Python loop
  or per-feature dependency exception is introduced.
- The migration recaptures 315 new Fiber fields against each donor's recorded
  support set. It preserves the original 139 objects, structural bindings, current
  paths and native capture algorithm. Source per-node weights are not copied
  verbatim. Existing user projects are not silently recaptured on load.
- Focused creation/editing tests pass, including nearby unrelated tissue, explicit
  tissue support, mixed explicit parents, and Any-parent rebinding. The production
  publication-frontier fixture now binds its tissue explicitly, retaining coverage
  of tissue-to-Fiber-to-Membrane dependencies without relying on implicit support.
- Combined acceptance for CH-032–036: **1669 tests**, five native CTests, style,
  typing, numerical-boundary audit, doctor and the canonical portable suite pass.
  All 96 authored units match donor surfaces within 9.56e-7 scene units, including
  bidirectional triangle-centroid checks. Three bone and five Fiber edits pass;
  undo is exact and normal reopen drifts at most 1.76e-12. The installed executable
  recalculates 518 objects with no failed jobs and again passes all source comparisons.
  Actual 96 source/app pairs and three installed viewport views were inspected.
- Evidence is frozen in `review.json`, `qualification.json`, and `checks/` under
  `E:/development/WIP_models/muscle_reconstruction_workflow/runs/2026-10-21-standalone-all-muscle-transfer-958f7969`.
  Original 139 authored objects and 74 source files remain preserved. Six generated
  bone face lists reorder without changing oriented triangles or vertices. Donor
  approval, construction proxies, and whole-body packing limits remain unchanged;
  offscreen evidence is not interactive desktop acceptance.

### CH-037 — Reuse validated snapshot relationships during publication (2026-10-22)

- Large-assembly opening spent about 141 of 149 seconds in result publication.
  Every pending/result change reconstructed relationships and revalidated the entire
  document; non-routed paths also enumerated every tissue surface unnecessarily.
- Snapshot indexes now reuse per-record links when definitions and the cross-record
  parent/type/junction context are unchanged. Registry maps still own current records;
  only validation and consumer relationships are reused for known evaluated fields.
  Unknown/new authored fields invalidate validation by default. Stack plans remain
  relationship inputs. Constructors continue validating every changed record.
- Manual routing discovers anatomical providers only when requested. Tissue pending
  states publish together, with no publication when already pending. Geometry pending
  publication likewise batches SCPs/surfaces and skips empty or unchanged sets. Algorithms,
  geometry tolerances, input revision checks and attachment capture remain unchanged.
- Initial evidence: 26 focused tests cover value/result edits, immutable old snapshots,
  parent frame walks, provider changes, invalid references and batched pending states.
  The first assembly trial fell from 148.95 s to 12.55 s before further scheduling work.
  Frozen baseline versus optimized replay is bit-for-bit equal across 11 snapshots of
  1,456 geometry/path/transform arrays (opening, three bone edits, two fiber edits, undo).
  Final packaged output also matches all 1,456 arrays exactly; see CH-038 for delivery.

### CH-038 — Exact pose provenance and renewable pending work (2026-10-22)

- Startup recomputation changed 55 bone matrices by at most 6.573e-14. These exact
  differences caused a large downstream wave despite no authoring edit. Accepted
  SCP poses now store evaluator version, exact parent pose/offset/geometry, child pose/offset and binding
  settings. Matching receipts retain the accepted pose; any changed input, recapture,
  failure or absent receipt follows normal native evaluation. There is no coordinate
  epsilon, binding reassignment or geometry-kernel change. Older schema-4 files with
  no receipt still perform their normal first startup evaluation.
- Previously repeated requests superseded uncaptured queued jobs, creating thousands
  of obsolete records. Fixed-output evaluators now explicitly declare renewable input
  contracts. Their pending requests share a job/deadline and refresh dependency indexes
  before admission. Once inputs are captured, cancellation/read checks are unchanged.
  Attachment recapture, payload-owning operations and final tissue jobs do not opt in.
  A changed stack plan may require a coupled evaluator with different reservations;
  ownership review found that renewing a single final job could bypass this selection.
  A failing queued-final regression established the loss of restart behavior; restoring
  its original static contract passes the regression and preserves group selection.
  Observation sets
  and dependency graphs form the contract cache key; no input values are cached.
- Focused tests cover exact reopen, tiny parent motion, undo, missing receipts,
  explicit recapture, changed geometry/settings, parent failure, pending input changes,
  refreshed relationship indexes, cancellation and output reservations. The assembly
  now has 34 obsolete rather than 2,968 obsolete requests, with 956 successes in both.
  Full fixture geometry/edit replay is exact (CH-037). Development gate passes with
  five native CTests; final Python checks pass 1,687 tests. Hidden GPU and offscreen
  UI opening/edit/undo/save checks and the canonical 0.2.3 portable suite pass.
- Final serial packaged trials: 17.423, 16.507 and 16.730 s without recording;
  recorder-on opening falls from 155.280 to 26.383 s. Recorded publication time falls
  from 136.672 to 5.485 s. Saved receipt reopen takes 7.842 s with no revision change.
  Profile timing events are retained; bounded resource-reference observations truncate
  in both captures. Background system load is recorded, not controlled. These are
  headless opening/settling trials and offscreen presentation checks, not interactive
  latency measurements. Original project bytes remain untouched. Evidence lives in
  `diagnostics/open-optimization-20261022/` under the CH-032–036 run directory above.

### CH-039 — Prepared tissue inspection presentation (2026-10-22)

- The viewport read a recursively converted full inspection report for every mesh's
  visibility binding. Repeated edits dispatched in 632–650 ms; repeated hidden
  viewport settling took 3.56–3.66 s in the 96-tissue assembly.
- Tissue inspection now owns a persistent PropertyProjection with per-field change
  notifications. Reports are prepared on state changes; property reads do no report
  conversion. Snapshot serialization remains explicit. Deselection clears rows.
- Ten targeted inspection/stacking/view tests pass, including repeated property reads
  and clearing selection. Serial off/on/on/off hidden viewport trials dispatch in
  46.7/57.9/55.1/47.8 ms and settle in 1.208/1.332/1.334/1.218 s. No QML warnings;
  actual captured geometry/selection remains visible. Native algorithms and bindings
  are unchanged. Frame intervals still reach 185 ms: this is not smooth-frame acceptance.
- Local evidence: `build/vcp-performance-024-release/step1/`, including two profiler
  captures, viewport images, trial load observations and timings. Full release checks
  remain pending; offscreen evidence is not interactive acceptance.

### CH-040 — Result metadata and recording-only resource observation (2026-10-22)

- Pending provenance now indexes the declared owner set once, retaining document order,
  all revision inputs and self exclusion. Known local TissueVCP strategy changes reuse
  validated relationships, but still run tissue capability validation against current
  sources. Other records, new fields, source/constraint/relationship changes invalidate
  reuse. Dataclass field discovery is bounded and cached by type.
- Profiler job capture records weak resource-catalogue groups instead of repeatedly
  expanding shared catalogues. Inventory expands live groups at observation boundaries;
  duplicate references no longer exhaust unique-resource limits. Group/job/native limits
  and real truncation remain explicit. No observation is added when recording is off.
- 26 metadata/publication/profiler/architecture tests pass; typing/style pass. Recorded
  ribs-edit resource observation falls from 2,110.9 to 34.7 ms across the same 1,230
  boundary calls, with zero losses versus 360 reference-limit losses. Recorded total
  falls from 7.497 to 4.654 s; three recorder-off trials take 4.234/4.324/4.208 s versus
  4.539/4.570/4.617 s. Single-profile settling remains about 1.02 s, dominated by
  advisory collision queries. Fiber results show no established improvement yet.
- Evidence: `build/vcp-performance-024-release/step2/`; baseline native geometry replay
  frozen in `baseline-replay/` before numerical changes (11 snapshots, 1,456 arrays each).
  Original fixtures remain untouched. Full combined release checks remain pending.

### CH-041 — Incremental native advisory collision evidence (2026-10-22)

- Each check previously copied all collider geometry, rebuilt BVHs/closure metadata,
  and tested every path/surface pair. A first pair-cache experiment exposed the next
  cost: the 71 MB collision scene exceeded the existing 64 MiB routing cache; two
  captures alone took 425 ms. Increasing that cache was not the implemented solution.
- The advisory checker now owns an exclusive native context. It transfers unchanged
  colliders into changed scenes, updates transforms/bounds exactly, and caches pair
  results by immutable path handle, complete frame/contact membership, surface handle,
  surface frame/index and the original global metric tolerance. Path bounds reject
  only provably disjoint surfaces. Numerical contact/collision kernels are unchanged.
- Only current rows/surfaces are retained; evidence metadata is capped at 32 MiB and
  complete retained context at 128 MiB. Jobs retain leases across cache eviction;
  failed/cancelled partial scene captures release ownership safely. Existing issue
  fingerprints, eligibility, unavailable surfaces and stale-publication guards remain.
- Native CTests and 30 focused collision/profiler/architecture checks pass, with an
  additional failed-capture recovery check. Warm reuse, miss-to-hit motion, changed
  contacts, reordered/removed surfaces, changed tolerance and cancellation match a
  fresh full query. Modified native files pass clang-tidy.
- On the assembly, recorded collision calls after a profile edit total about 26 ms
  versus the original 849 ms. Recorder-off profile settling is 221–324 ms versus
  1,023–1,043 ms. Broad ribs-edit end-to-end trials are noisy and slower in this run;
  no improvement is claimed there pending serial counterbalanced qualification.
  Local evidence: `build/vcp-performance-024-release/step3-retained/`. Full geometry
  replay and combined release checks remain pending.

### CH-042 — Exclusive retained stacking sessions and batched obstacle handles (2026-10-22)

- Planning/final jobs created and discarded numerical sessions, losing qualified native
  detection/material/solve caches. Sessions now use exclusive multi-call leases keyed
  by receiver. Concurrent leases never share mutable sessions; failures discard them,
  and cache clears invalidate outstanding returns. Group solving and support inspection
  keep leases until every native call is complete. Full inputs are still recaptured
  and qualified by the existing native signatures on every plan.
- Production planning requests only status/order metadata; the low-level full-result
  path remains available for numerical tests. Bone obstacles cross as mesh handles and
  frames, with transform/copy/preparation in C++; legacy array inputs remain a parity
  oracle. Geometry, settings, providers, constraints and final surface validation remain.
- Idle sessions are bounded to four and a conservative 512 MiB retained budget. Native
  accounting includes owned buffers and the configured allowance for the opaque donor
  vector cache. Profiler reports label this category as an upper bound, not exact RSS.
- 63 existing stacking/inspection/group/geometry checks pass, plus lease exclusivity,
  failed lease disposal, lifecycle clearing, metadata-only reads and transformed obstacle
  parity. Typing/style, native CTests and changed-native clang-tidy pass.
- Serial fresh/warm/warm/fresh 625-vertex fixture trials preserve every output vertex
  exactly. Planning: fresh 18.1–21.4 ms, warm 0.98–1.75 ms. Final: fresh 196.5–241.7 ms,
  warm 5.08–6.07 ms. These are unchanged-input reuse measurements, not claimed gains
  for changed providers. Prior changed-receiver evidence was smaller (CH-040 task analysis).
  Local timings/profile: `build/vcp-performance-024-release/step4/`. Combined release
  qualification and changed-input replay remain pending.

### CH-043 — Reduced height QP with native variable bounds (2026-10-22)

- The original height problem encoded fixed samples as equalities and free sample
  limits as identity inequality rows. A narrow native adapter now eliminates fixed
  variables, adjusts the linear term, and supplies PIQP's direct variable bounds.
  Expanded primal/dual results still pass the original full-problem certification;
  the objective, tolerances, pinning, displacement limits and cancellation stay intact.
- Serial old/new/new/old trials repeated twice in one process on the 13,845-vertex
  assembly base measured 1,768–1,819 ms original versus 1,561–1,601 ms reduced.
  Both used 24 iterations. Maximum vertex difference was 3.94e-13 m; topology was
  exact, stationarity remained ~6.3e-10 and constraint violation ~1.4e-16.
  System busy fractions ranged 17–23%; this is a kernel measurement, not UI latency.
- All 24 smoothing/workflow/architecture checks, five native CTests and modified
  native clang-tidy checks pass. Other inflation/relaxation fixture arrays are exact.
  Local evidence: `build/vcp-performance-024-release/height-comparison.json` and
  `kernel-baseline/`, `kernel-reduced/`. Solver state reuse was not needed for this
  gain; no claim is made for warm-start or symbolic caching in height smoothing.
- References: [PIQP variable bounds](https://predict-epfl.github.io/piqp/interfaces/python/getting_started).

### CH-044 — Immutable tissue preparation and internal envelope drafts (2026-10-22)

- Inflation repeatedly reconstructed material vectors/frames, Section Profile's
  longitudinal coefficients, and Distributed mass/cotangent matrices. Engine-owned
  immutable preparation now retains the geometry-dependent data by accepted native
  base identity and relevant mode/direction. A 64 MiB/64-entry LRU charges source
  retention as well as owned buffers; jobs keep leases through eviction/clearing.
  Profiler inventories count preparation buffers separately from their source meshes.
- Longitudinal coefficients are computed once per column. Ordinary unbranched
  inflation skips unused exterior-boundary assembly. Distributed solves retain the
  same operators/formula but refactor for every changed distance; no stale numerical
  factorization is reused. Concurrent calls have independent solver state.
- Internal two-sided envelope inputs use existing draft meshes and preserve that
  capability through smoothing. The composed accepted result is still fully prepared.
  Single-side results and all publicly accepted stages remain display/query ready;
  no general lazy-mesh framework or changes to attachment availability were introduced.
- On the same 13,845-vertex base, serial old/new/new/old changed-settings trials show
  exact vertices and triangles. Median original/candidate native durations: Section
  Profile 30.3/23.0 ms; Distributed 67.0/39.9 ms; Control Point 24.0/19.8 ms. Background
  load is uncontrolled; ranges and per-trial load are in local
  `build/vcp-performance-024-release/preparation-comparison.json`. These are kernel
  measurements, not whole-app latency. Full combined qualification remains pending.
- Focused parity/lifecycle checks cover branches, all inflation modes, source changes,
  cancellation, concurrent reads, cache limits, incompatible-context rejection, and
  exact composed draft/full equivalence. Modified native clang-tidy and typing pass.
- Reference: [libigl preparation and solve](https://libigl.github.io/tutorial/).

### CH-049 — Typed numerical addressing and restricted native expressions (2026-10-22)

This record was CH-045 on the desktop feature branch. Cloud reconciliation assigns
CH-049 because the integrated pipeline repair already published CH-045.

- E01 is a new standalone computation, not a replacement for any existing anatomy
  algorithm. Qualified parser-default probes found mixed integer/real and exactness
  mismatches. The selected implementation uses a bounded native precedence parser,
  dimensional/type checking and one typed postfix evaluator. Third-party adaptation
  was not claimed impossible; it would require a second typed semantic layer. See
  [the experiment and rationale](research/shortcuts_030/expression_qualification.md).
- Authored properties remain lower-level than shortcut wrappers. Stable object/member
  addresses survive renaming and ordering. Grouped candidate reconstruction validates
  coupled fields together. Native point-handle and cage-resizing operations are reused;
  this does not introduce Python numerical algorithms. Shared mutation guards prevent
  ordinary edits from overwriting active formula components.
- Compiled handles stay outside documents. R09 adds schema-5 storage for definitions
  and accepted formula records while initializing these fields empty when reading 4.
  Neither source project files nor existing curve engines are changed on opening.
- Evidence at this checkpoint: 49 native expression cases and 10 foundation tests
  passed; earlier combined foundation/construction/interleaving run had 38 passes.
  Native Release compilation and scoped native function-size checks passed. Desktop
  shortcut exposure loaded without QML warnings in offscreen captures. Full driver,
  attachment-policy, Parametric, profiler and portable-release acceptance remain pending.

### CH-046 — Formula output dependencies and coordinated publication (2026-10-23)

- E01 now uses distinct property, virtual-input, and formula output ports in the existing
  dependency graph. Geometry consumers observe their driven inputs; reading an unrelated
  authored component does not introduce a spurious geometry dependency. Actual cycles
  retain accepted values for the affected component and its dependents.
- One task-specific admission policy submits batched native expression evaluations to
  the existing coordinator. Owned dispatch snapshots, object writer reservations,
  cancellable execution, complete read validation and accepted-result provenance use
  existing lifecycle mechanisms. Property candidate validation runs before publication;
  independent valid outputs survive failures in other branches.
- A Live consumer may read a Manual formula's accepted property, with pending provenance.
  Publication registers dependent work before becoming terminal. The coordinator now
  distinguishes its currently publishing job from other jobs invalidated by installation,
  so publication cannot cancel its own output transaction.
- Eight new public-API cases and 96 expression/foundation/scheduling/Issues regression
  cases passed. The Manual handoff test initially failed and verified its correction.
  Full coupled-field, policy, GUI, profiler and release qualification remain pending;
  no performance improvement or finished 0.3 workflow is claimed by this checkpoint.
- Follow-up evidence adds coherent valid/invalid tissue-limit publication, independent
  settings on the same tissue, complete result provenance round trips, and target-reference
  removal protection. SCP property writes now install one coherent candidate rather than
  passing through an intermediate primitive publication. The existing geometry algorithms
  remain unchanged. Native point-result scalar boxing preserves numerical values and
  makes the numerical-property catalogue stable after a native edit.

### CH-047 — Shortcut-scoped attachment preparation and retained owner anchors (2026-10-23)

- The addon temporarily captures descendant bindings before changing a shortcut, restores
  its authored attachment runtime afterward, and caches overrides using a one-second timeout.
  Standalone now retains an explicit initiating edit context through gestures, queued work,
  Manual intent, history and saving. Ordinary property edits do not activate wrapper policies.
- Native owner backsolve reuses the retained child anchor index/local fallback and its
  parent-local location, translating by the resulting delta (addon threshold 1e-7). It does
  not invert formulas, rotate the owner or choose a new closest attachment. Existing capture
  and batch attachment propagation kernels evaluate temporary descendant settings.
- Separate shortcut-pose publication avoids making an owner's geometry wait for the
  backsolve that needs that geometry. Object writer reservations, input revisions and
  dependent registration remain with the existing coordinator. Accepted receipts retain
  effective override provenance; authored attachment settings and bindings remain intact.
- Six integrated edit tests and three native anchor cases pass; the combined focused suite
  has 40 passes. Tests include geometry publication, paused gestures/cancel, ordinary edits,
  follow overrides and saved Manual intent. Addon fixture parity, remaining lifecycle,
  profiler and desktop policy acceptance are not yet established. No inflation or smoothing
  algorithm, attachment reassignment policy, or 0.2.4 startup evaluator version changed.

### CH-048 — Native Parametric path generation and accepted conversion (2026-10-23)

- The curve engine boundary now accepts typed XYZ definitions and variables. One batched
  native call uses the existing restricted expression compiler and uniformly samples t;
  open curves include both limits, closed curves omit the duplicate interval-end sample.
  Generated points retain stable identities and metadata by index. Formula failures keep
  accepted output, and ordinary coordinate editing cannot overwrite generated positions.
- Consumer control deformation operates on accepted generated controls without evaluating
  equations again. Direct switching retains inactive definitions; Parametric-to-Fiber uses
  exact accepted samples as independent VECTOR-handle Bezier controls. Binding endpoint
  intent resolves against the dispatch snapshot when queued resolution changes occur.
- Formula-owned junctions drive followers, reject contradictory positions and lock resolution.
  Independent copies remap variable identities. Initial tests cover equations, variables,
  closure, switching, retained failures, shared bodies, junctions, exact Fiber copies and
  attachment movement. Broader lifecycle, deformation, GUI, profiler and release checks
  remain pending; this checkpoint is not a qualified 0.3 release.

- Paused follow-up: generated Parametric coordinate inputs now depend on the accepted path
  output so formula/path feedback enters normal cycle detection. Property-port tokens escape
  names, and indexed cage references prohibit resolution changes while used by formulas.
  Expanded property units distinguish dimensionless boundary samples/taper from lengths.
  Desktop failure placeholders lease separate native geometry and never enter accepted
  resource catalogues. These latest changes still require targeted qualification after resume.

### CH-045 — Owned stacking relationship lookup keys (2026-10-22)

- Ubuntu qualification of `ee98cc9` exposed GCC's dangling-reference error in
  `order_pairs`: two-argument `std::minmax` retained references to temporary
  `uint64_t` casts, then used them for policy and exclusion lookup after destruction.
- Use the existing `relationship_key` helper, returning an owned sorted pair.
  K01's identity normalization, explicit ordering, exclusions, cache policy and
  numerical methods remain unchanged; undefined lifetime behavior is removed.
- The maintained stacking source digest is updated, and the upstream digest stays
  available. The full compiler pass identified this defect without disabling
  warnings-as-errors. At `70f4e62`, the Linux gate passes all 1722 pytest cases,
  five native CTests, 162 authored clang-tidy inputs, the headless workshop and
  Python package validation. The 57 focused stacking/provenance/drawing checks
  also pass. No performance or geometry improvement is claimed.
- See [the pipeline repair task](tasks/fix-ubuntu-pipeline.md) for final validation.

### CH-050 — Copy formula controls with their construction graph (2026-10-22)

- Cloud continuation of `e7d464e` found that geometry copies omitted shortcut and
  driver records. Four public-operation regressions demonstrated the missing copied
  controls. A fifth showed consumer formulas retaining invalid old curve-use addresses.
- Shared copy operations now clone exposed/hidden wrappers, relevant driver outputs,
  internal property/virtual-input references, descendant policies, ordering and accepted
  formula values. Explicit external inputs remain external; copied drivers never acquire
  outputs outside the copied construction. New object/member/formula identities are
  allocated once. Read-provenance property ports remap their escaped member identities.
- Independence also rewrites references to internal members of the existing consumer.
  Tissue construction and related formula state install together through the normal
  authored object boundary, preserving revisions, invalidation and dependent scheduling.
  Guards reserve retained active writers; removed or retargeted writers release their
  former component. Ordinary edits to active driven fields remain rejected.
- Evidence: 35 focused copy, shared-curve, tissue-independence, Fiber and architecture
  cases pass. They include chains, external inputs, output scope, Parametric variable
  identities, branch-part references, policy/order, undo/redo and pending Manual values.
  Ruff/mypy pass. At cloud checkpoint `d89c8bd`, combined portable validation passes
  1,845 pytest cases, five CTests, 170 owned native style inputs, headless workshop
  and wheel checks (packaging resumed after sandbox network denial). Both GitHub core
  platforms pass copy checkpoint `5ce4ca8`. Native expression/geometry algorithms and
  solver tolerances are unchanged. Full desktop release qualification remains pending;
  no release or performance gain is claimed.
- Reference: [Python dataclass replacement](https://docs.python.org/3.12/library/dataclasses.html#dataclasses.replace).

### CH-051 — Preserve typed integers across desktop controls (2026-10-23)

- At `115ffb3`, an actual QML probe displayed authored `9007199254740993` as
  `9007199254740992`. The native evaluator already preserved int64; the shared
  numeric widget and Qt real-valued signals rounded input above JavaScript's
  exact-integer range. Re-selecting Integer on a Parametric variable could also
  overwrite its exact value with the rounded projection.
- Integer driver/list/variable values now travel as text. Shared numeric controls
  keep the existing gesture lifecycle and real-valued signal; an exact-text path
  performs integer offsets and sends a typed display-quantity payload. The desktop
  command adapter converts that payload to an ordinary Python integer before the
  same application command runs. Transport payloads never enter saved documents.
- UI-only Decimal conversion preserves int64 precision through metre/centimetre/
  millimetre display factors and the existing degree convention. Integer angles
  recognize the four-decimal display of a whole canonical radian value; arbitrary
  fractional canonical inputs remain errors. The common numerical validator now
  rejects authored integers outside the native signed-64-bit range, including
  headless driver and variable creation. Native expression evaluation is unchanged.
- Evidence: the 36-case integer/editor/scrub/architecture group and configured
  Ruff/mypy checks pass. The production-QML harness exercises exact driver, list
  and variable text, native formula outputs, repeated type selection, live scrub
  and one undo action. The ordinary unit/editor harness still passes. The expanded
  Parametric value row displays the full integer in the inspected offscreen capture.
  Combined portable validation at `57c93ec` passes 1,880 pytest cases, five native
  CTests, 170 owned native style inputs, headless workflow and wheel checks. Both
  GitHub core platforms passed integer checkpoint `b42a7f1`. No Windows desktop
  release claim is made.

### CH-052 — Resolve addressed properties without enumerating the catalogue (2026-10-23)

- Profiling the headless 0.3 workload at `b42a7f1` showed that resolving one
  Parametric variable walked and labelled all preceding generated point properties.
  One public read on a 256-point curve made 1,170,890 profiled calls, taking about
  250 ms. Point labels repeatedly searched the point collection.
- The owning property catalogue now traverses only the requested semantic path.
  Discovery and direct lookup share dimension/type metadata, descriptor construction,
  labels and Parametric read-only policy. Transform lookup retains its existing
  provider. Excluded state and noncanonical collection aliases remain ineligible.
  No additional cache, document lifetime or native numerical algorithm is introduced.
- The same public probe now makes 585 calls in about 1 ms. The synthetic 12-curve,
  256-point, one-Body workload's unrecorded edit median was 787.49 ms before and
  142.74 ms after. Shared-worker load and a single before/after sequence limit the
  comparison; this is not evidence of overall desktop responsiveness.
- Evidence: 111 focused property, shortcut, driver, Parametric, integer and architecture
  cases pass; configured Ruff/mypy pass. Descriptor equivalence covers five kinds
  of construction, named fields and component addresses. Both production-QML
  acceptance tools pass. The first concurrent full gate caught an intermediate
  function-length violation; after correction, the full settled-code gate at
  `57c93ec` passes all 1,880 pytest cases, five native CTests, 170 owned native style
  inputs, headless workflow and wheel checks. The committed profiling tool also
  passes its numerical checks on that revision.
- [Profiling evidence](research/shortcuts_030/performance_qualification.md) records
  reproducible compilation, packing, native evaluation and application workloads,
  numerical checks, bounded expression-cache occupancy and recorder limits. Raw
  artifacts are ignored/local only. Original-addon parity and Windows release
  qualification remain pending.

### CH-053 — Preserve Parametric symbol identity during authoring edits (2026-10-23)

- Review reproduced renaming a radius variable leaving XYZ equations with an unknown
  old symbol; evaluation failed and retained stale geometry. The earlier lifecycle
  test manually changed equations afterward, so it did not verify the direct UI action.
- The Parametric authoring boundary now rewrites unchanged XYZ and interval expression
  identifiers by stable variable identity, atomically with variable edits. Simultaneous
  renames use one mapping, preventing cascaded substitution. Explicitly supplied changed
  equations retain their supplied meaning. Removal rejects surviving expression references.
  Core symbol validation rejects the native language's reserved names before mutation.
- This is equation-text/reference maintenance, not a Python numerical evaluator. Native
  compilation, uniform sampling, deformation and accepted-result failure semantics are
  unchanged. The existing transaction supplies coherent undo/cancel behavior.
- Evidence: 34 lifecycle/architecture cases pass, including exact geometry preservation,
  one-action undo, interval expressions, overlapping names, simultaneous swaps, explicit
  replacement and native/core reserved-name agreement. Full release checks remain pending.

### CH-054 — Exact signed-minimum literals and located Parametric failures (2026-10-23)

- Review found that parsing the positive token before unary negation rejected the
  valid signed 64-bit minimum. Native prefix parsing now consumes signed literals
  directly when no exponent binds first. Power precedence, exact integer arithmetic,
  overflow rejection and the language's type/unit checks remain intact.
- Parametric runtime failures now identify XYZ expression, sample index and exact
  parameter value; compilation failures identify their equation/interval. The sampling
  algorithm, failure retention and cancellation contracts are unchanged. Diagnostics
  add work only on failure, not per-sample Python callbacks.
- Evidence: 68 expression/Parametric/architecture cases pass, including minimum and
  overflowing integers, exponent precedence and a singularity at Y sample 1, t=0.5.

### CH-055 — Resolve Auto attachment strategy from surface capability (2026-10-23)

- Addon inspection and real Pubis capture confirmed Auto uses Deformation Flow for
  curve-deformed geometry. Standalone treated every Auto binding as Stable Surface.
- Shared core capability policy now recognizes curve-deformed Body construction.
  Capture and batched propagation use the same policy; temporary shortcut capture
  retains the immutable construction needed to make the same decision. No new
  solver, nearest-surface recapture, or per-sample callback is introduced.
- Existing Auto bindings lacking a secondary flow sample still use the native stable
  fallback, preserving loaded poses and startup policy. Imported/other construction
  remains Stable in Auto; explicit Deformation Flow remains available.
- Actual Pubis/Ilium source poses match native propagation within 1.94485e-5 for
  explicit and Auto flow, under the existing 3e-5 tolerance. Cheekbone backsolve matches
  within 7.89165e-8. Synthetic tests verify capture capability, legacy fallback and
  unchanged retained bindings. See [scope and provenance](research/shortcuts_030/windows_review.md).

### CH-056 — Preserve one-element numerical collections (2026-10-23)

- A 1×1×1 lattice's single weight failed through property/shortcut/formula writes:
  component count alone coerced its tuple into a scalar. Descriptors now retain
  vector shape independently of count. Scalar and component edits remain scalar;
  whole collection writes retain their tuple. Formula input selection requires a
  component for vectors, including one-element vectors, through UI and API.
- Evidence: a public creation/resize/weight-edit regression failed before the fix;
  direct, wrapper, Uniform and native formula writes now preserve `(weight,)`.
  This changes candidate packing/validation, not native deformation arithmetic.

### CH-057 — Bound profiler connections by observed model objects (2026-10-23)

- Packaged qualification marked desktop reports incomplete. The full window has
  17,938 QObjects and exceeded the observer's 16,384-object cap, even though most
  objects have no model-related signals. The failure was retained and investigated;
  the report completeness assertion was not weakened.
- Model discovery now uses one application event filter, scoped to registered roots,
  while recording. Only model-signal/keyboard objects retain signal connections.
  New children are still observed after construction through a bounded queued callback.
  The 16,384 observed-object and 4,096 pending-child limits remain; registered roots
  are bounded to 16. Observer-owned objects are excluded. Stopping destroys the
  observer/filter; disabled recording introduces no observer traversal or polling.
- Qt's [application filters](https://doc.qt.io/qt-6/qcoreapplication.html#notify) cover
  main-thread events; [ChildAdded](https://doc.qt.io/qt-6/qchildevent.html) occurs before
  full construction. Native recording support remains GUI-thread scoped, with no
  Python callbacks for native model observation. Broader thread coverage is not claimed.
- The full-window workflow report now reports complete=true, zero dropped events and
  zero skipped model watches. It includes a deliberately created late model's reset
  signal beneath a non-model parent, as well as existing UI/task/native events. This
  establishes discovery/completeness on the failing workload, not a general speedup;
  start/collection overhead remains explicitly measured.

### CH-058 — Preserve generated-point reference meaning on resolution edits (2026-10-23)

- Observed at `bf7ced4`: increasing a Parametric curve from 5 to 9 points reused an
  endpoint identity for an interior sample, silently retargeting a restricted Hook.
  Native sampling itself was correct; retaining index identities across a topology
  change violated authored membership intent. The user selected locking over remapping.
- The existing shared Parametric policy now blocks resolution changes while curve-point
  deformer membership/weights or formula input/target references exist. Disabled
  definitions retain intent and the lock. Whole-curve deformers remain supported without
  a lock; removing the point references unlocks. Engine restoration cannot bypass this
  rule. Property inspection supplies the same reason to the desktop tooltip and shortcut
  fields. Existing junction and incoming-attachment locks remain intact.
- Native equations, sampling and deformation are unchanged. Blocked formula outputs retain
  settings, points and bitwise-identical accepted path samples while reporting failure.
  No automatic remapping or implicit clearing of authored references is introduced.
- Evidence: the formerly expected-failure endpoint Hook regression passes; 26 focused
  tests cover direct/property/wrapper edits, disabled membership, Hook/lattice weights,
  formula targets and inputs, formula failure/recovery, Undo, restoration and existing
  consumer locks. The production-QML editor refuses edits while locked and permits them
  after reference removal. Final qualification passes 1,945 tests with no expected failures,
  five CTests and the complete 0.3.0 portable suite. The shipped executable independently
  rejects locked API/property/shortcut edits, retains the old count and unlocks on removal.
- Reference: Blender's [Hook modifier](https://docs.blender.org/manual/en/latest/modeling/modifiers/deform/hooks.html)
  likewise stores point indices; this supports identifying the membership hazard, not an
  upstream remapping guarantee. Parameter-preserving remapping remains outside 0.3.

### CH-059 — Preserve affine frames during numerical channel edits (2026-10-23)

- G03 / shortcut property writes: migration inspection found that writing a current
  scale value back reconstructed a pure TRS matrix, discarding shear. On the actual
  migrated femur-knee Hook, the maximum matrix-component change was 5.8497012475.
  This would alter deformation despite an unchanged driving value.
- Shared property writes now return the original record for unchanged canonical
  values. Native partial-channel editing retains the existing basis: translation
  replaces translation only, scale changes multiply the existing basis columns,
  and rotation edits apply a rigid delta while retaining the remaining affine shape.
  Matrix creation still uses ordinary TRS. No migration-specific object checks,
  Python numerical implementation or change to stored attachment bindings is added.
- This uses the existing Eigen affine composition conventions; see its
  [geometry documentation](https://eigen.tuxfamily.org/dox/group__TutorialGeometry.html).
  Evidence so far: 17 focused property/shortcut tests and five native CTests pass.
  Tests include unchanged fields, translation, scale, oblique rotation, undo and
  formula publication. Full gate, actual migration edits and portable qualification
  remain pending; this checkpoint is not a qualified runtime delivery.

### CH-060 — Retain tissue base/rest tessellation before downstream work (2026-10-23)

- Skeleton driver migration caused ordinary dependency reevaluation with unchanged
  settings. Flexor carpi ulnaris base/rest and an FDS radial rest surface changed
  four triangle rows each at vertex drift below 5e-14. The latter's cropped output
  changed counts. Intrinsic publication already preserved compatible topology, but
  base refinement and rest assembly had no equivalent stage boundary.
- Base and rest now use the existing native surface finalizer with their own last
  accepted mesh. Compatible vertex count and canonical polygon connectivity retain
  accepted triangles before inflation, relaxation and cropping consume the stage.
  Incompatible topology takes the existing initial tessellation path. Numerical
  inflation, refinement, relaxation and crop formulas are unchanged.
- Two regressions exercise retained alternative diagonals through coordinated source
  reevaluation and inflation edits. 42 focused stage, crop, inflation and workflow
  tests pass. The full real-assembly comparison and combined gate are pending;
  do not infer that the observed cropped-output difference is resolved yet.


### CH-061 - Parametric Bezier construction and scoped shortcut attachment edits

Status: qualified; the final CH-059–064 evidence below supersedes checkpoint-pending notes.
Source: approved skeleton shortcut migration, 2026-10-23. The user authorized both
extensions after observing pelvic shape changes with sampled polyline conversion.

Previous: Parametric always generated vector/polyline knots. Exact sampled positions
did not preserve Bezier tangents, four-knot identities or body seam start. New:
optional Bezier interpolation retains handle modes and offsets while XYZ controls
knot positions. Native authored-path evaluation performs handle resolution and
per-segment sampling; no Python numerical loop. Default remains Polyline. Generated
count and segment resolution are distinct. Existing membership and attachment
topology restrictions remain enforced. Focused exact-path/body tests pass; actual
assembly and GUI qualification pending.

Explicit attachment scope is separate from inferred ownership. A controlled SCP
may anchor a multi-owner driver's temporary policy; presentation remains All.
Context capture, descendant restrictions, undo and copying use the existing service.
No formula inversion or permanent attachment rewrite is introduced.

CH-059 follow-up: one-ULP Radius world-scale noise caused a no-op Ulna driver to
recapture its binding. Shared channel comparison ignores at most eight ULPs, never
an absolute geometry tolerance. Tiny real values and edits above the limit are
tested. The 96-control assembly comparison passes with identical connectivity and
attachment arrays; maximum mesh-coordinate difference 3.746e-12. Existing accepted
path-frame differences are recorded separately and are not claimed identical.


CH-061 qualification update: actual six-guide conversion passed against the
96-control checkpoint (619 records, 1,325 resources; max mesh-coordinate drift
1.041e-12). Geometry connectivity and retained binding arrays are unchanged.
Path frames still differ on some reevaluated fiber samples, separately recorded.
The same eight-ULP equivalence now guards driven transform fields during ordinary
attachment pose publication. Native world volume scale is the signed cube root
of the affine determinant, following Blender 5.0.1 SCALE_AVG, not arithmetic axis
average. This is a read-only formula input; no new write channel is introduced.

### CH-062 — Separate formula batches at evaluated-output barriers (2026-10-23)

- Observed: adding rib/pelvic radius drivers left the assembly queued for over
  600 seconds. A two-driver regression reproduced the stall with an acyclic
  property graph: one batch provided the parent transform while awaiting the
  child's attachment pose, whose queued calculation awaited that same batch.
- The formula scheduling adapter now partitions expressions at intervening pose,
  path and geometry outputs. Direct expression chains can remain batched; coupled
  candidate groups remain coherent. Batch replacement preserves pending members,
  and the existing coordinator still owns reservations, capture, cancellation,
  publication and Manual semantics. Incoherent groups requiring mutually dependent
  evaluated outputs fail explicitly rather than waiting indefinitely.
- Evidence: the new regression failed before this change and passes afterward;
  explicit Manual evaluation across the barrier also finishes. 23 focused formula
  and attachment tests pass. The real assembly's radius stage now finishes, with
  identical connectivity/binding payloads and max mesh drift 3.397e-12 against its
  immutable input. Complete pelvic controls and combined gate remain pending.
- Reference: Python's [dependency-ready scheduling contract](https://docs.python.org/3/library/graphlib.html)
  supports waiting for prerequisite completion; the implementation uses the
  application's existing port graph and coordinator rather than a new scheduler.

### CH-063 — Snapshot formula lookup and scale-specific prerequisites (2026-10-23)

- A 1,740-output pelvic experiment spent repeated Python work reconstructing formula
  maps and scanning accepted results. A ten-second sampling capture observed these
  paths in 57 of 200 samples. Immutable document snapshots now own read-only formula
  indexes, reusing authored maps across result-only publication. This changes lookup,
  not expression values, scheduling ownership or serialization. Snapshot/undo and
  accepted-result reuse tests pass.
- The source Sacrum-width driver exposed a false cycle through its attached child's
  full pose. SCP attachment propagation retains the child's own affine volume scale;
  that read therefore depends on its scale writers, while ordinary parented objects
  continue depending on composed pose. Both the legitimate child-volume-to-parent
  case and actual cyclic scale formulas are covered by regression tests.
- Full 105-control migration now preserves all 619 original records and 1,325
  referenced resources: maximum mesh drift 3.397e-12, unchanged connectivity and
  retained binding arrays. Path-frame changes are separately recorded, not claimed
  identical. These results precede final delivery qualification.
- The point-formula experiment is not the chosen migration design: its Ilium edit
  required 13.20 seconds including publication. A compact mapping using existing
  native Hook-on-lattice evaluation requires only 25 pelvic formulas and completed
  the same edit in 1.18 seconds. Complete shape/relationship comparison is underway;
  this is one controlled workload, not a general application performance claim.

### CH-064 — Include temporary attachment policies in pose batching (2026-10-23)

- The migrated Pubis Arc Angle stalled despite an acyclic authored graph. Its
  temporary Ilium Surface Nearest override needed new Pubis geometry, but the pose
  batch also reserved Pubis/Sacrum poses needed by that geometry's following controls.
  Permanent attachment settings alone did not describe this temporary read.
- Pose batch planning now obtains effective output roles and additional geometry
  prerequisites from the existing shortcut attachment policy adapter. The same
  adapter supplies job contracts. Owner-backsolve retains its separate shortcut-pose
  output; authored bindings and the core permanent dependency graph remain unchanged.
- A four-SCP regression reproduces the timeout before the change and completes after
  it, preserving the authored binding and retained effective Surface Nearest receipt.
  Nine focused shortcut/attachment tests pass. The real assembly's Pubis Arc Angle
  now settles in 5.36 seconds with no scheduler errors; representative edit/undo and
  final combined qualification are still underway.

### CH-059–064 final migration qualification

- The delivered copy has 105 exposed controls, 66 formulas and all 96 authored muscles.
  All baseline results are ready. Original 619 records and 1,325 resources retain exact
  canonical connectivity and attachment payloads; maximum mesh drift is 3.397e-12.
  Only declared guide/consumer changes, six control additions and three Hook bindings
  are allowed. Some reevaluated path frames differ and are recorded separately; they
  are not claimed identical to the original. Source files remain unchanged.
- Compact Hook-on-lattice pelvic mapping matches the dense coordinate-formula
  experiment within 1.954e-13 for the same Ilium edit (587 compared resources).
  Observed end-to-end edit time falls from 13.20 to 1.18 seconds in that controlled
  trial. Blender/native edited shapes were visually inspected and measured, retaining
  the existing skeleton approximation. This is not a general speedup or exact Blender
  mesh-parity claim. Native inflation and relaxation algorithms are unchanged.
- Actual packaged edit/undo/save compares all 625 output records and 1,325 resources
  with zero mesh, path, pose or frame drift. Source QML controls and hidden assembly
  renders were inspected. Final desktop smoke now requires completed document loading,
  jobs and staging; the former fixed-delay loading screenshot is not acceptance evidence.
- The Windows gate passes 1,970 tests, five CTests, style/function limits, typing,
  numerics and Qt-free doctor; the final regression run passes 1,972 tests after the
  two smoke-readiness regressions. The canonical executable passes portable checks.
- Original/candidate Humerus and Radius length edits and Thumb thickness edits produce
  identical retained-material attachment failures at cropped or union-covered tissue
  locations. These pre-existing limits are preserved, not repaired through silent
  nearest reassignment. The [task record](tasks/skeleton-shortcuts-migration.md) identifies
  paired evidence and the delivered artifact. Offscreen evidence is not physical
  interactive acceptance.

### CH-065 — Retain crop material and follow buried union anchors (2026-10-23)

- **Observed:** Humerus/Radius length edits moved live FDS material across a fixed
  spatial crop plane. Actual active endpoint/field locations were removed. Thumb
  thickening covered proximal source patches under the metacarpal; all 708 source
  triangle rows remained identical, ruling out triangulation identity drift.
- **Approved behavior:** crops follow the accepted material region until the plane
  is explicitly edited. A buried Boolean anchor follows the same object's exterior
  while retaining its original stored reference. No other object is a candidate.
- **Change:** accepted tissue provenance owns `crop_base`; current output is clipped
  using that retained base. When source sampling changes, the shared native material
  charts transport new samples into the retained base before clipping; no numerical
  Python loop or resolution lock is introduced. Existing accepted states use their
  own saved base. Native
  Boolean provenance also retains untrimmed source triangle positions and shell-layer
  identity. If the exact material point is covered, a lazily built per-batch chart BVH
  selects the nearest exposed point in construction coordinates. Its current triangle
  transports position and orientation through later deformation; captured offsets
  remain intact. Fully buried source triangles are covered too.
- **Preserved:** original geometry/canonical connectivity, explicit bindings, source
  identity, cancellation, same-object scope, and retained document/history/job ownership.
  Native handles are not serialized. New optional chart data round-trips as owned
  mesh provenance and participates in equivalence and memory accounting. Visible
  material uses the existing exact resolver; source-topology changes still reject.
- **Evidence:** native Thumb tests cover +5%, +72%, and +200% growth, return to
  the original shape, affine downstream deformation, offsets and cancellation. Crop
  tests cover deformation, adaptive sampling, explicit plane edits, undo and reopening.
  Final Windows gate passes 1,983 tests and five CTests. Original 96-muscle assembly
  controls 15/16/21 pass actual +5% edits, undo/redo, save/reopen and reversal without
  changing stored Fiber references. Maximum restored tissue vertex error is 1.8e-12.
  Two-angle saved-shape comparisons were inspected, including FDS cuts and the seven
  affected Thumb Fibers. The canonical executable passes the full portable suite and
  those three actual-assembly control checks, with profiler reports and hidden native
  rendering. This is background-only evidence, not physical interactive acceptance.
  Reproduction tools and local artifact paths are in the
  [task record](tasks/retained-attachment-errors.md).
- **Additional diagnosed scheduling defect:** profiler evidence showed the Ulna's
  queued pose job discarded on `formula_input_changed`. Its formula recomputed the
  same value and did not replace the job; redo later performed that missing update.
  Pose contracts now use the coordinator's existing queued-input renewal and running
  input-change restart contracts. A three-SCP public-API regression fails before this
  change and passes afterward. Temporary shortcut reads remain part of the contract.
- **Evidence correction:** the historical Thumb exercise added 0.05 to 0.07, about
  +71%, despite being described as +5%. A fresh exact +5% edit reproduces the seven
  original failures. Historical raw reports are preserved; the task record corrects
  the label. No geometry-acceptance claim is based solely on absence of exceptions.

### CH-066 — Causal urgency and prerequisite priority inheritance (2026-10-23)

- **Observed / old approach (R02):** following Ribs Top Radius = 3, Ulna's pose job
  was eligible but ranked below Live consumers. The old queue used each job's local
  interactive flag and new instance creation time. It lost urgency through publication
  and retry, and replacement age through FIFO tie breaking. Two headless baseline
  observations measured about 1.55 seconds of unnecessary ready-queue delay.
- **Change:** the coordinator owns causal request urgency separately from execution
  hints. Follow-ups and automatic retries retain the request age/urgency; replacements
  and coalescing also retain logical queue age. Active consumers temporarily donate
  their rank through declared prerequisites. Sorted demand traversal visits each active
  node once, including cycles. Edges use the existing output-port index; no scans of
  every document prerequisite and no second scheduler or numerical Python algorithm.
  Removed consumers withdraw their boost. Destination workspace priority remains local;
  a borrowed boost does not spread to unrelated publication work.
- **Preserved:** geometry kernels, read contracts, explicit update modes, reservations,
  nonpreemptive workers, dispatch capture, inline/debounce budgets, cancellation, stale
  publication checks, transaction/checkpoint ownership and attachment semantics.
- **Rejected refinement:** urgency alone with new-instance FIFO retained the long wait.
  Correcting logical queue age addresses that remaining cause; no permanent pose/formula
  whitelist or global anatomy-before-tissue barrier is used. A first edge-building
  implementation repeatedly scanned large prerequisite closures; indexed reverse lookup
  reduced its measured ranking cost. The profiler records rank, donor and policy duration.
- **Evidence:** 13 new policy regressions pass; full Windows gate passes 1,996 tests
  and five CTests. All 625 geometry/path/pose fingerprints, 914 attachment/reference/field
  fingerprints and 1,347 saved native resource bundles match the baseline exactly.
  Actual edit/undo/redo/save/reopen passes in source and the canonical portable executable.
  Final headless ready wait is 13.6 ms versus 1.56–2.08 s baseline. Final desktop model
  Ulna update is 5.17 s versus 77.92 s with application profiling, and 4.14 s with recording
  off; no failed jobs or QML warnings. Two control-pose jobs and UI refresh still account
  for a roughly 0.65 s desktop ready wait. This is offscreen evidence, not physical
  display latency or a universal speedup. Native rendered shapes were inspected and
  agree with baseline; the full portable suite passes. The desktop traces reject some
  oversized metadata and explicitly report incomplete capture; headless traces have no
  losses. [The task record](tasks/task-priority-propagation.md) gives provenance, cost,
  comparison limits, ownership review and reproducible tools. Source project is unchanged.

### CH-067 — Retain bindings for shortcut-driven transforms (2026-10-24)

- **Observed / old approach (A01/R03):** Humerus length +5% captured a new binding
  after scaling, moving the shoulder anchor by .14825748 world units. The addon
  explicitly supplies an empty recapture set. A retained-binding counterfactual
  reproduces the addon pose, and the user approved the addon result after visual review.
- **Change:** the existing shortcut edit context snapshots effective bindings for SCP
  transform targets before mutation. Both wrappers and transitive driving shortcuts
  use this shared boundary. Ordinary retention is immediately ready; only optional
  backsolve/descendant override preparation needs a calculation. Temporary overrides
  take precedence over retained defaults. Multi-owner drivers retain each controlled
  binding without inventing an SCP-specific policy scope. No new scheduler, schema,
  native solver, geometry algorithm or implicit backsolve option.
- **Preserved:** direct property/transform capture, explicit rebind, original authored
  attachment settings, optional backsolve/overrides, update modes, queued input capture,
  cancellation, history, checkpoints, Manual saves, and geometry resource ownership.
  Non-transform shortcuts do not acquire new attachment evaluation behavior.
- **Evidence:** 22 focused regressions pass, including default retention, paused drags,
  all update modes, Manual round trips, undo/redo, ordinary-edit supersession and
  multi-owner drivers. The actual 96-muscle assembly passes +5% Humerus edit and
  undo/redo with every SCP/Fiber binding unchanged and zero restored tissue vertex
  error. Shoulder anchor movement is 4.44e-16. Humerus response differs from Blender
  by at most 6.55e-7 in source world units; absolute surface distance is 5.78e-6,
  including the pre-existing baseline discrepancy. Radius absolute distance is 1.02e-5
  and Ulna 1.34e-5. Cropped tissue behavior still intentionally differs from the addon
  under CH-065; unrelated Thumb/Ribs causes are not repaired or claimed here.
- **Qualification:** full Windows gate passes 2,007 tests and five CTests. The canonical
  package passes the full portable suite and actual-assembly edit/undo/redo/reopen;
  all 625 geometry/pose/path and 914 attachment fingerprints match corrected source
  exactly. Four focused rendered comparisons and the packaged native render were
  inspected. Hidden desktop opens without QML warnings. This is background-only
  evidence, not physical interactive acceptance. Baseline source `4d24d6e`, runtime
  correction `6d9bae8`; reproducible qualification is
  `tools/qualify_shortcut_owner_binding.py`. Local evidence and final qualification
  are tracked in [the task record](tasks/shortcut-owner-binding.md).

### CH-068 — Shortcut influence and runtime propagation evidence (2026-10-24)

- **Observed need:** existing controls exposed formulas and attachment policies but did
  not explain affected outputs, captured input values, effective bindings or downstream
  completion. A formula finishing is insufficient evidence that anatomy is up to date.
- **Old/new:** shared read-only operations now read the existing dependency graph and
  accepted results. Bounded session-owned evidence observes edit identity, submission,
  coalescing, retry and publication separately from attachment contexts. Active jobs
  bypass repeated whole-influence readiness scans; readiness is resolved when work ends
  or inspection is requested. Numerical inputs are retained with their evaluated expression;
  current values are separately queried. Historical pending-input provenance does not
  imply that a currently ready prerequisite still has a calculation running.
- **Presentation ownership:** optional masks own Qt geometry in a lazily loaded scene,
  sharing native results under existing viewport leases. Reparenting extra mask nodes
  between scenes produced empty masks in the first render experiment and was replaced.
  Native anchor queries run through the existing read-only job service, and markers
  require current displayed frame/result revisions. No anatomical snapshots are retained.
- **Preserved:** geometry, connectivity, poses, bindings, numerical algorithms, scheduler
  priorities/reservations, Manual provenance, undo/save and schema 5. Ribs/Thumb parity
  behavior remains intentionally untouched. Observation does not schedule downstream work.
- **Evidence:** tests cover read-only purity, cycle context, retries, paused update modes,
  cancellation, bounded history and stale input evidence. Numeric field bounds stay fixed
  in the offscreen editor. Actual D3D11 captures verify downstream outlines and anchor pairs.
  Against main `00e7339`, the 96-muscle Ribs Top Radius=3 trial has exact before/after
  geometry and attachment fingerprints. Serial profiled baseline trials: 7.475/7.644 s;
  refined candidate: 7.914 s. The first candidate took 10.190 s; avoiding repeated readiness
  work reduced measured observation settlement to 13.36 ms total over 397 calls. The four
  inspection queries together measured 8.32 ms median. These timings include background
  variability and profiler perturbation and do not establish a speed improvement.
- **Extended evidence:** Humerus length, Radius length and Thumb thickness comparisons
  also preserve every vertex, pose and binding. Thumb triangle enumeration varies, but
  canonical oriented connectivity matches; the other triangle arrays match exactly.
  Current pending readiness uses the captured read roles, distinguishing a pending tissue
  base from an accepted final surface. Historical pending evidence remains separately available.
- **Qualification:** 2,026 final tests, five native CTests, configured typing, style and
  numerics pass. Portable workflows and a relocated compiled-editor QML harness pass;
  screenshots were inspected. The [task record](tasks/shortcut-inspection-031.md) identifies
  local reports and limitations. Native scene inspection is background-only; no physical
  interactive acceptance or measured application speed improvement is claimed.

### CH-069 — Session comparison fingerprints and replay observation (in progress)

- New inspection-only native boundary compares owned accepted mesh/path data. Two
  FNV-1a-derived 64-bit accumulators detect stored-coordinate changes; oriented
  triangles are cyclically normalized and sorted so enumeration alone is not a change.
  This custom pair is not a cryptographic checksum, standardized 128-bit FNV, vertex
  correspondence, or a tolerance-based shape-equivalence test. Archive validation
  must use cryptographic checksums independently.
- Reference: https://www.rfc-editor.org/info/rfc9923 . Hashing and triangle sorting
  execute in C++ through a cancellable read-only coordinator job. Python orchestrates
  object-level records. Geometry offsets are included in displayed frames.
- Baselines own separate resource catalogues without editing document/history. The
  bounded semantic journal observes public shortcut operations and transaction
  boundaries; unrelated authored changes explicitly invalidate replay completeness.
- Preserved: all numerical construction/attachment algorithms, priorities, authored
  revisions, save checkpoints and project schema. No geometry repair or resampling.
- Generic geometry availability now permits control results without a surface asset;
  the 96-muscle comparison exposed that assumption. Snapshot serialization uses a
  cancellable chunked writer without changing the project format or numerical data.
- Evidence: 2,049 tests, five native CTests and configured style/typing/numerics pass.
  Source D3D11 captures, feedback UI, paired-image reports, isolated replay, full portable
  workflows and compiled comparison controls pass background qualification. Four production
  cases preserve coordinates, poses, bindings and oriented connectivity against 0.3.1;
  Thumb differs only in existing triangle enumeration. Capture measured 24–37 ms and
  explicit comparison 431–587 ms. These are workload observations, not controlled overhead
  or speedup claims. See the [task record](tasks/shortcut-comparison-032.md).

### CH-070 — Targeted shortcut observation and incremental priority edges (0.3.3)

- Observed on the 96-muscle assembly: repeated UI property queries on unrelated result
  revisions, 82,096 formula source checks in one Ribs update, duplicate document creation,
  and repeated rebuilding of active priority dependency edges.
- Property metadata subscriptions now follow definitions/relationships rather than global
  result revisions. Invisible numeric fields do not request metadata. Stable shortcut IDs
  use a bounded pure cache; metadata avoids reading numerical values it does not consume.
- Formula candidate lookup uses reverse reads owned by the session. Exact before/after
  source validation remains authoritative; structural changes conservatively inspect all.
- Publication omits the second immutable-document replacement when shortcut context is
  unchanged. The job registry updates producer/consumer edges on add/update/removal;
  temporary urgency donation and queue ordering semantics are preserved.
- No geometry, attachment, formula language, numerical tolerances, schema or save behavior
  changes. Ownership/coupling and performance qualification are tracked in
  [the task record](tasks/shortcut-performance-033.md). The gate passes 2,056 tests, five native
  CTests, typing, configured style and numerics; portable and compiled metadata checks pass.

- Twelve paired production trials preserve coordinates, poses, bindings and oriented
  connectivity. Ribs/Humerus/Radius median headless reductions are 16.9/18.6/20.5%; Thumb's
  2.9% is small. Offscreen bounded editor work falls 29.5% on average; uncached metadata
  calls fall from 6,330 to zero during result updates. These are combined changes, not
  isolated causal estimates for each optimization. Existing Thumb triangle enumeration
  variation remains. See [measurement scope and limitations](shortcuts_033.md).


### CH-071 — Strict source-linked mirror providers (0.3.5, in progress)

- Inventory: G03/G09, role-aware A01–A03 inputs and coordinated output provenance.
- Before: the standalone had no live mirror instances. Surface references identified
  only an authored object and role; inherited addon paths sometimes solved mirrored
  Fibers/tissues independently. That behavior contradicts confirmed strict reflection.
- Now: immutable hierarchy rules and cached source/rule identities resolve required
  construction. Providers reuse the source mesh and compose its frame with the plane
  using the existing native matrix boundary. Surface references retain spatial instance
  identity; mirrored objects have no authored registry/tree nodes or editable properties.
- Plane revisions are explicit dependency inputs. An Anchor regression initially kept
  its old position because the new plane port was not a registered graph leaf. Registering
  that input makes the ordinary binding job follow plane edits without nearest rebinding.
- Geometry/resource reuse, rule history, save/reopen, read-only viewport selection and
  display-mode contracts pass focused tests. Schema 6 reads 4/5/6; no duplicate reflected
  geometry is serialized. Structural mirror findings cannot alter reflected geometry.
- Initial full regression: 2,063 passed, three failures (function-size guard and two
  expectations for the deliberately extended reference/schema). Focused fixes now pass
  26 tests including architecture checks; mypy passes. Full rerun and release qualification
  remain pending. No responsiveness or full anatomical/portable acceptance claimed.
- Existing history contained two CP1252 en-dash bytes; normalized those bytes to UTF-8
  while maintaining this entry, without changing the historical measurement.
- Follow-up work: complete symmetric construction, provider consumers, stacking,
  display/publication lifecycle, UI controls and measured qualification under
  [the task record](tasks/mirroring-035.md).

### CH-072 — Native symmetric source construction (0.3.5, in progress)

- Inventory: C01–C03, G09 and general surface sampling. Source half-path expansion and
  mirrored-row surfaces are source constructions, not independent mirror evaluation.
- Added owned C++ path expansion: preserve every accepted half sample, append the
  reversed reflected interior, retain each seam once and rebuild native presentation
  and picking buffers. Closure parameters retain authored half identities; the reflected
  closing domain is derived and not an extra editable knot list. Tangents/normals and
  tilt are reflected explicitly. Validate seam and one-sided interior before publication.
- Added C++ mirrored-row ordering using evaluated consumer rows, world-axis centroid
  distances and stable ordering, matching the inspected addon convention. Plane rows
  are not duplicated; already-spanning input rows are retained. Layout/material pins
  are persisted/remapped at the consumer boundary and changes use ordinary transactions.
- Provider graph aliases express reflected geometry as source output + source pose +
  plane revision. They are not task producers. Automatic source routing can use reflected
  obstacles with ordinary read validation and cycle filtering; no mirror route is solved.
- Evidence so far: five native CTests pass after build; seven focused symmetric-source
  tests and one automatic mirrored-obstacle routing case pass. Numerical/GUI/parity,
  memory and performance release qualification remain pending. Existing source inflation,
  smoothing and routing objectives are unchanged. See the ongoing task for limitations.

### CH-073 — Reflected stacking providers and SCP spatial attachment parents

- Previous: stacking and SCP propagation assumed authored spatial parents/providers.
- New: query-only reflected accepted-final material domains reuse source resources;
  native parent-first SCP propagation composes a retained spatial reflection with the
  updated parent frame. Geometry and relationship identities remain separate.
- Why: source consumers must be able to use another object's mirror without generating
  independently evaluated mirrored geometry or rebinding on plane edits.
- Preserved: material references, exact constraints, one coordinator, source-only writers,
  final-role failure semantics and native numerical ownership.
- Evidence: 24 focused mirror/symmetric/desktop/stacking tests pass; five native CTests
  pass; mypy passes. Plane edits move the attached original without changing its binding.
  Shifted stacking fixture exposes 23 contradictory fixed points (up to 0.01 m deficit)
  and is intentionally rejected. This is not a guarantee that arbitrary supports are feasible.
- Limits: complete lifecycle, offscreen visuals, profiling and release packaging pending.

### CH-074 — Symmetric source topology and reflection presentation

- Previous: engine closure was assumed identical to the complete Curve/Fiber's closure;
  read-only presentation also implied dimmed context, and Qt's two-sided shading flipped
  normals when reflecting unchanged triangle winding.
- New: typed path_closed distinguishes the editable half's open engine input from its
  complete closed output. Native seam projection translates endpoint handles together.
  Internal field capture supports automatic open support tails, while authored open Fiber
  endpoint validation remains intact. Conflict snapshots retain accepted planes. Desktop
  projection is cached and shares source leases; Qt reverses render-only triangle indices
  for negative-determinant frames and treats read-only/dimmed as separate properties.
- Why: preserve closed single-binding Fiber substitution and strict reflected shape,
  coherent editing, stable references and correct shading without a second anatomy solve.
- Evidence: 32 focused tests pass; five native CTests pass; hidden GPU source/mirror
  snapshots inspected after correcting the observed dark mirror. Picking agrees. Runtime
  profile records plane edits, stacking discovery and frame work without inflation,
  routing or relaxation. Four warm plane edits take 121–128 ms including settling,
  refresh and texture readback; this is not physical display latency. Source arrays
  remain exactly equal. Full release/lifecycle/crowded-assembly qualification remains pending.


### CH-075 — Instance-aware inspection and shared-junction constraints

- Previous: measurement/inspection callers assumed authored SCP identity; symmetric
  seam projection could be bypassed by editing another incident junction member.
- New: shared surface/stage resolution returns source resources and instance frames;
  native goal/witness transforms preserve numerical evidence without a mirrored solve.
  Native batched axis projection constrains all incident seam axes atomically before
  junction expansion. Required junction peers share cached source/rule identities.
- Why: read-only mirrors must remain usable for measurements and inspection, and any
  junction edit must preserve the complete source's plane seam.
- Preserved: retained material references, one-action undo, source numerical algorithms,
  displayed-revision picking and source resource ownership. Excluded stacking intent is
  retained without requiring an unavailable provider; active consumers still block removal.
- Evidence: focused junction, measurement, inspection and relationship tests pass;
  five native CTests pass. Hidden QML has no warnings. Production assembly reflection
  creates zero new source geometry assets. Final full/portable gate remains pending.
- Measurement correction to CH-074: repeated hidden-GPU trials span 121–343 ms with
  eight rendered/readback frames and uncontrolled background load; not input latency.


0.3.5 qualification update (CH-071–075): development gate passes 2,102 Python tests,
five native CTests, typing, configured style and numerics. The canonical executable
passes the full minimal-PATH portable suite; source/mirror shaded captures and the
selected reflected instance were inspected. Source assets remain shared, no mirror
writers/solvers appear in the plane-edit profile, and repeated plane edits allocate
no geometry assets. Hidden-GPU results do not establish physical input latency or
interactive desktop acceptance. See `mirroring_035.md` for evidence and known limits.

### CH-076 — Preferred ROUTED conversion constraints

- Previous: direct ROUTED switches and previews without a point selection retained every
  authored point. Migrated dense Free fibers therefore acquired dozens of hard routing pins.
- New: shared conversion policy uses persistent `routing_conversion_points`: ENDPOINTS
  by default, or ALL_POINTS. Closed curves retain all points; explicit junctions and
  anatomical binding points remain mandatory. Explicit preview selections override the
  preference. Consumer material stations retain surviving identities in the same transaction.
- Why: the SCM case contained unbound interior Spine contacts, rejected before optimization.
  A conversion default should not turn every imported shape sample into an intended hard pin.
- Preserved: native routing algorithm/clearance, actual anatomical bindings, topology locks,
  update modes, existing accepted results, dispatch/lifecycle safeguards, one-action undo,
  closed paths and desktop/headless parity. Preferences do not rewrite existing curves.
- Evidence: focused conversion/preference tests cover both modes, bindings under parent
  motion, closed curves, junctions, material correspondence, history and preference loading.
  Full qualification passes 2,114 Python tests, five native CTests, style/typing/numerics,
  offscreen Preferences and minimal-PATH portable checks. All three actual SCM Fibers
  convert from 73 controls to two with stored bindings unchanged; membrane/tissue publish
  successfully and final shapes were inspected. Details in
  [the task](tasks/routed-conversion-points.md); no anatomical-fit or solver-speed claim.

### CH-077 — Experimental SCM propagation reconstruction; not implemented in runtime

Historical experiment record. Production integration is recorded separately in CH-078.

- Scope: existing parent-driven Fiber deformation, distinct from path engines and tissue
  inflation. Production inventory/algorithms remain unchanged.
- Observed failure: independent support-frame transport creates sharp displacement
  changes and an endpoint cliff after Ribs Top Radius becomes 3. The earlier isolated
  C2 prototype reduces sawtooth but retains 28 base/39 inflated crossing pairs.
- Experiment: native cached differential reconstruction near regional support goals,
  retaining locally transformed rest curvature and exact anatomical pins. One linear
  factorization per bind, direct XYZ solves per update; no routing/planner/iterative
  collision solve. Wider blending alone was tested and increases base crossing pairs.
- Evidence: at tested scale .20, this SCM fixture has zero detected transverse crossings
  in base/rest/final, exact endpoints, neutral/global-rigid error below 7.8e-11, and no
  new contacted bone segments. Original near-Spine contact remains. Three-fiber median
  path cost is 2.40 ms versus 2.02 ms for C2 and 3.87 ms production; prepared-input,
  SCM-only timings exclude scheduler/UI/parent capture. Fourteen balanced serial trials.
- Tradeoffs: weaker peak automatic support response, no clearance guarantee, one fixture
  only. No anatomical acceptance or release qualification. Dormant Polyline handles
  were initially collapsed by the test adapter; corrected before final measurements.
- Sources, objective, ownership review, visual results and reproduction:
  [SCM investigation](tasks/scm-ribs-distortion.md#active-investigation--smoother-cheap-propagation).
  Code is isolated under `tools/experiments/scm_propagation`; artifacts remain local under
  `build/scm-smoothing`. No production integration, source-project edit or package change.

### CH-078 — Selectable Fiber propagation with smooth shape preservation

- Previous: each dense sample follows retained local surface frames and nearest-owner
  blending. With Ribs Top Radius set to 3, the SCM's abrupt support displacement produces
  serrated paths and 222 base / 245 inflated crossing pairs. Inflation is downstream of
  this deformation; changing its solver does not repair the input paths.
- New: **Smooth Shape Preservation** is the default Preferences policy; **Local Surface
  Following** keeps the previous evaluator unchanged. Selection applies only to future
  calculations. Queued jobs capture it at dispatch; running work, accepted results,
  project revisions and undo are not changed by editing Preferences. The same policy
  supplies evaluation, current-shape editing, conversion and inspection/replay.
- Native preparation fits eight regions per support, each using up to 64 incident surface
  vertices. Ridge-regularized affine fits retain rigid rotation. Cubic B-spline interpolation
  and compact C2 filtering over 0.2 rest arc length blend support motion; compact endpoint
  corrections preserve exact anatomical pins. A cached sparse LDLT solve minimizes
  `||q-y||_M² + 0.2⁴ ||D2 q - A D2 p||_M²` in normalized rest arc length. Pins are eliminated,
  not penalized. Solve for correction relative to the candidate to reduce floating-point
  cancellation; preserve each authored handle's transported offset from its path knot.
- Execution: one native factorization per immutable reference, direct XYZ solves per
  update; no planner, nonlinear routing, collision repair, Python numerical loop or
  competing worker pool. Dense compact filtering uses equivalent prefix moments above
  512 samples. Preparation uses the existing bounded cache (64 MiB / 256 entries),
  explicit native ownership, cancellation, profiler native calls/cache evidence and
  dispatch-time method metadata. Degenerate/over-budget failures remain explicit.
- Retained correspondence: group duplicate historical supports for regional fits while
  resolving pins from their original material records. New captures store bind frames;
  legacy captures recover them from saved binding evidence with validated document-frame
  hints. Underdetermined directions retain the hint rather than unstable covariance
  inversion. This cannot uniquely reconstruct arbitrary missing history; incompatible
  captures fail explicitly. Loose mesh vertices and unrelated tissue sides cannot enter
  regional support fits. Topology changes resolve support vertices through material
  correspondence, with absent secondary flow bindings correctly encoded.
- Preserved: attachment targets/roles/records, exact pins, open/closed paths, dormant
  handles, junctions, current-shape edit transactions, path-engine separation, Manual
  inputs, failure retention, scheduler/coordinator rules, undo and saving. Mirrors reuse
  the source result; they acquire no independent propagation.
- Evidence: production SCM paths match the approved CH-077 candidate within 7.5e-11 model
  units. Actual base and inflated renders were inspected from two matched cameras; no
  transverse crossings or degenerates are detected in surface/base/rest/intrinsic/final.
  Fifteen warm counterbalanced trials give median three-fiber costs 2.90 ms new / 2.98 ms
  old, consumers 10.16 / 12.40 ms. These are fixture-specific prepared-work measurements,
  not an application FPS or universal speedup claim.
- Broader evidence: all 326 migrated assembly fibers preserve neutral positions within
  1.13e-10 model units. Full assembly Ribs edit has zero calculation failures; all skeletal
  geometry/poses and authored bindings agree between methods. Undo, redo and reopen
  reproduce accepted results. A single profiled new-method update takes 7.24 seconds;
  uncontrolled background load makes this unsuitable for a speedup claim. Independent
  dense objective tests cover open/closed paths, both sides of the prefix-filter threshold,
  nonuniform sampling and separate parent movement. Offscreen Preferences is verified.
- Limits: no clearance, collision-free anatomy, volume, or anatomical-fit guarantee.
  The SCM's original near-Spine contact remains. The approved tradeoff is smoother shape
  with weaker peak automatic-support response. Production evidence lives in
  `build/fiber-propagation/`; reproduction is
  [production qualification](../tools/experiments/scm_propagation/production_qualification.py).
  Qualification: 2,129 Python tests, five native CTests, typing/style/numerical checks,
  offscreen Preferences and the full minimal-PATH portable suite pass. Both choices are
  exercised in the executable with profile attribution. Detailed evidence and background-
  rendering limits are recorded in [the task](tasks/fiber-propagation-methods.md).


## Preserved 0.3.4 workflow evidence, integrated for 0.3.6

The following entries retain branch-time evidence and pending statements. The old
shoulder decision pause is superseded by the accepted welded-Ribs difference and
[0.3.6 integration](tasks/workflows-036.md). These are historical checkpoints, not
claims that a separate 0.3.4 release shipped. Combined qualification is recorded below.

### CH-079 — explicit display capture and stale disposal (preserved 0.3.4 development)

Display jobs now capture from the dispatch document and reject disappeared/replaced source
inputs as obsolete before native work or publication. This avoids missing-resource errors
and preserves displayed accepted geometry during replacement. Native numerical kernels and
anatomical write contracts are unchanged. Tests cover queued deletion, supersession and
frame-boundary picking; the aggregate suite passes 2136 tests. Production display qualification
again retains exact source geometry, attachment records and undo across 326 Fibers. Final
shoulder parity, corrected assembly delivery and release packaging await the Ribs decision.

### CH-080 — display worker attribution qualification (preserved 0.3.4 development)

Production qualification keeps source geometry/path hashes, document/attachment records
and undo unchanged across all 326 Fiber displays. The first recording contained 326 task
executions but only one native tube span; the library retained a raw ctypes function after
lazy concurrent declaration. Registering display signatures during existing engine setup
restored all 326 spans. The qualifier now rejects incomplete reports or mismatched job/call
counts. Repeated-worker regression covers the boundary. This changes ABI registration, not
a numerical algorithm or profiler retention. Full gate passed at cc15855; subsequent targeted
checks pass and the aggregate suite is being rerun. Single-run native mean/max were 1.31/8.11ms;
collector costs overlap and are not subtracted. These are not GUI-latency or speedup claims.

### CH-081 — world-space Fiber presentation tubes (preserved 0.3.4 development)

Fixed pixel-width centerlines had no independent Fiber thickness. Positive-radius Fiber
display now builds capped 12-sided tubes around transformed accepted paths in native
read-only coordinator work. Transform scale cannot scale the world radius. Prepared render
buffers, bounds and exact picking share one staged mesh. The numerical path, attachment
field and routing clearance are untouched. One accepted mesh per visible Fiber is retained;
current/staging leases and cache ownership appear in profiler reports. Radius is saved
per workspace without anatomical history or geometry invalidation. Tests cover reflected
and nonuniform transforms, closure, persistence, supersession and frame-boundary picking.
Texture-only Windows rendering (no visible window) shows 5/33 pixel widths for .005/.04 m;
the shapes were inspected. Assembly cost, full gate and release qualification are pending.

### CH-082 — atomic surface-click Fiber construction (preserved 0.3.4 development)

Quick creation composes existing confirmed attachment capture and native routing on an
owned worker snapshot. A provisional seed never enters document history; the first accepted
output is already routed. Every point retains its explicitly clicked surface. Capture and
routing estimates compose in one coordinator policy; dispatch snapshots include preferences.
No routing, blending or exterior-placement numerical kernel changed. Headless and desktop
tests verify obstacle avoidance, explicit targets, cancellation, selection and one-action
undo. Full offscreen QML toolbar acceptance passes; interactive shapes remain unqualified.

### CH-083 — reviewed tissue retarget and complete-bundle fan-out (preserved 0.3.4 development)

Tissue source changes now evaluate existing native phases on an owned read-only snapshot.
Capabilities propose explicit incompatible setting/field/region changes; approved results
publish together. Ready bundle fan-out excludes prepared outputs while marking/scheduling
consumers, preserving update modes and the single coordinator. Tests verify that applying
a completed tissue candidate does not recompute its own base/rest/intrinsic/plan/final.
No inflation, relaxation, stacking or confirmed-placement numerical kernel was replaced.

A pending Manual Fiber retarget failed because fixed-parent edits declared every potential
tissue candidate, including an unused consumer. Core support selection is now shared with
capture: fixed searches declare selected supports/parents; actual Any-parent searches
retain the complete candidate read set. Existing accepted supports remain dependencies.
Tests cover the observed false-cycle case, accepted Manual provenance and complete reads
for Any-parent searches. Ordinary Fiber edit/support tests retain geometry behavior.
Headless roundtrip/undo and offscreen source/review workflows pass; assembly, performance
and full release qualification remain pending.

### CH-084 — reviewed imported-source replacement (preserved 0.3.4 development)

Replacement assessment now evaluates owned candidate geometry and proposed captures on a
read-only worker snapshot. A native comparison of canonical polygon indices/offsets,
independent of coordinates/tessellation, determines indexed correspondence. Lost mappings
require explicit review; matching counts alone are not accepted. Existing confirmed
placement/capture kernels prepare SCP, Anchor, Fiber and target-region changes; inflation
and attachment propagation algorithms are unchanged. Fiber pin retention is explicitly
superseded only for approved recapture, keeping original targets and scope preferences.
Prepared records publish together, avoiding a second ordinary edit-preparation pass.
Initial headless cases cover same-source identity/undo, changed topology approval, child
pose, shared control retention, Anchor/Fiber rebinding and stale rejection. Desktop and
broader assembly/lifecycle qualification remain pending.

### CH-085 — explicit preset ownership for tissue resets (preserved 0.3.4 development)

Applying defaults to existing tissue now resets authored inflation/relaxation and only
explicitly preset-owned constraints. Numerical inflation/relaxation kernels are unchanged.
User region edits and rebindings promote provenance to Custom; legacy untagged rows stay
Custom. Custom fields, source, crop and stacking are preserved. Incompatible field-layout
or capability changes reject rather than silently dropping data or selecting a different
algorithm. Preset and custom-weight roundtrip/undo tests and the offscreen inspector
chooser passed; full-release and broad assembly qualification remain pending.

### CH-086 — native connected-guide extraction (preserved 0.3.4 development)

SCP splitting now resolves Bezier handles on the complete source before separating open
segments, preserving positions instead of recomputing endpoint auto handles on truncated
neighbors. Native minimum-twist frame comparison supplies a constant tilt compensation
for each later segment. One shared Hook per joint drives both endpoint triples.
This is authoring segmentation, not mesh baking or imported-geometry fallback. Original
body sampling and deformation kernels are retained. Native guide position/roll tests,
moving-Hook endpoint coincidence and a plot of actual mesh triangles were checked on a
curved box fixture. New segment curves start without copied accepted-result provenance.
Broader assembly/parity and interactive viewport acceptance remain pending.

### CH-087 — active native routing objective and checkpoints (preserved 0.3.4 development)

Routing previously hardcoded length weight .9 and stepped one solver trial per native
checkpoint. Typed settings now configure the length objective and its regularization/
penalty preparation in both Custom and PIQP. Checkpoint trial quantum is independent
of the total accepted-step budget. Defaults and original ABI behavior are preserved.
Inspection retains every trial; production reports checkpoint count in measure 5.
No collision check, pin constraint, publication rule or solver cap was relaxed.
Snapped-cube 128-point Fiber: quantum 1/4 produces identical geometry and counters;
weight 0/.9 changes paths in both backends and retains independently checked clearance.
67 focused routing, parity, warm-start, inspection and architecture tests pass.
No preview, speedup or full-release qualification is inferred from these tests.


### CH-088 — advisory material-pin assessment and cold routing (preserved 0.3.4 development)

Pin repair previously required manual point-by-point recapture. On-demand Issues now
validate retained material records natively in batches; a failed batch isolates invalid
records inside C++, retaining peer results and cancellation. Proposed current-position
rebindings use the existing qualified capture service, without changing authored state.
Approved batches revalidate source fingerprints and commit atomically through existing
curve capture/publication and Issues verification. Tests cover unchanged assessment
state, shape-preserving repair and stale rejection; offscreen modal controls passed.

Warm reuse previously could only be bypassed in read-only inspection. Explicit cold
routing now passes runtime execution intent through ordinary path jobs; normal settings
and accepted output remain intact. A saved use_warm_start setting controls future jobs.
Curve/Fiber tests verify warm/cold inputs and accepted publication. Native routing
objectives/collision checks are unchanged. Profiler spans record cold_start.


### CH-089 — authored material-normal pin edits (preserved 0.3.4 development)

Existing point dragging uses explicit nearest recapture; that is unsuitable for a
Normal Offset edit that must retain material identity. New offset intents update the
record's signed normal component, resolve batched material frames in the worker and
place authored controls/handles through native af_curve_place_points before existing
path evaluation. No nearest reassignment, Python numerical fallback, or UI-thread
material query is introduced. Ordinary point edits supersede pending offset intents.
Tests cover retained reference, immediate path movement, undo, Manual save/open and
Rebind All shape/target preservation. Offscreen desktop control activation passed.
Full profiler/release qualification remains pending.


### CH-090 — retained shortcut owner material anchors (preserved 0.3.4 development)

Previously owner backsolve reread a current face/vertex index; Boolean remeshing can
reuse that index for a different material patch. Pending edit contexts now retain
the reference geometry asset and native material binding. Resolution uses existing
material charts, Boolean provenance and exterior following, then translation only.
Inflation, smoothing and Boolean algorithms are unchanged. Resource ownership retains
the reference through pending contexts and historical saves.

The remeshed Segment Chain regression in tests/test_shortcut_owner_material.py
verifies the material point stays fixed and differs from the old face-index result.
Existing shortcut transaction tests pass. Original Thumb and shoulder parity remain
unqualified. Migration now captures effective legacy Backsolve policy rather than
the raw unset flag; standalone defaults remain off.

### CH-091 — Integrate audited workflows with strict mirrors and propagation (0.3.6)

- Previous branch boundaries predated strict mirror references and selectable Fiber
  propagation. Tube display had no instance projection; repaired pins omitted instance
  identity; generic review validity assumed all output owners were authored objects.
- New: source tube jobs remain read-only and world-space. Mirror rows reuse the exact
  same native handle through the reflection frame; both publish together and native
  picking consumes displayed frames. QML receives list-valued matrices. Saved captures
  await display preparation before staging rather than omitting unfinished tubes.
- Complete surface references survive pin proposals and repair. Generic previews accept
  mirror output aliases but still reject changed planes/revisions. Cold routing and quick
  Fiber creation preserve dispatch-time backend/propagation preferences. No routing,
  inflation, smoothing, attachment objective or source geometry kernel was replaced.
- Evidence: full development gate at the integration checkpoint passes 2,220 tests and
  five native CTests. The final aggregate passes 2,222 tests, including mirror
  repair/review/capture regressions. The full packaged minimal-PATH suite passes;
  qualification is tracked in [the task](tasks/workflows-036.md).
  Actual hidden GPU tubes, radius differences and source/mirror picks were inspected.
- Production assembly geometry hashes before/after Ribs=3 and stored attachments exactly
  match prior smooth-propagation evidence. Both propagation methods pass history/reopen.
  Display profiling accounts for all 326 native tube calls without changing source
  buffers or history. Timings include uncontrolled background load, not an FPS claim.
- Preserved: one coordinator, resource leases, exact material references, read-only
  mirrors, stale rejection, Manual provenance, undo/save policy and welded-Ribs choice.
  No source-project migration or exact shoulder-addon equivalence is claimed.

### CH-092 — periodic committed recovery snapshots (0.3.7; R03/R09)

Previously saving was exclusively explicit; desktop Save can commit an active gesture.
Autosave instead selects the existing scheduler checkpoint and the earlier active-edit
baseline when needed, captures owned resource references at worker dispatch, and writes
an independent atomic recovery package in the existing worker pool. No geometry kernel,
attachment behavior, numerical policy or project schema changes. The job is read-only,
low priority and non-overlapping; cancellation is checked during serialization before
atomic publication. Recovery discovery/retention runs off the UI thread.

Focused tests cover gestures, pending calculations, dispatch capture, cancellation,
non-overlap, file ownership, retention and retry. The 96-muscle assembly reproduces all
12,561 saved payloads exactly. A profiler run measured 1.58 ms preparation, 4.37 seconds
worker execution and 0.09 ms publication; uncontrolled background load and no frame
latency inference. See [release evidence](tasks/usability-037.md).

### CH-093 — skin migration foundations (0.4.0 in progress; R03/R04/R06)

The previous document had no skin definition, accepted stages or reference ownership.
Added immutable settings/stage records and checksummed numeric resources, schema-7
serialization with existing 4–6 readers, resource reachability through history/jobs,
and profiler accounting. Settings use shared commands/transactions; vertical navigation
preserves existing editors and the document-level Skin page across selection changes.
No skin generator or numerical replacement is connected in this checkpoint.

Evidence: 32 targeted foundation/architecture/workbench/legacy-loading tests pass; Ruff,
format and mypy pass. Offscreen navigation, decimal editing and Undo pass. First full
suite yielded 2,256 passes and one obsolete schema expectation (7 was previously invalid),
corrected to 8; rerun passes 2,258 tests. Source baseline separately passes 6 fitting, 21 deformation,
40 topology and 35 skin/gap/tile tests against addon native binaries. These do not qualify
the standalone numerical port, portable package or production anatomy.

Preserve addon algorithms, settings and warning policies; see the
[specification](specification_040.md) and [recovery record](tasks/skin-040.md).

### CH-094 — native skin coarse-field preparation (0.4.0 in progress; R04)

Addon preparation used NumPy raster batches and SciPy distance/label operations. The
standalone adapter batches owned source buffers into C++ rasterization, separable exact
Euclidean distance transforms, 26-connected exterior extraction, six-neighbor dilation
and sixteen-level collagen propagation. Preserve source settings, ties-to-even raster
rounding, float32 seed quantization and field blending. Work has shared cancellation and
the addon's 104-byte-per-cell budget estimate; native result handles have explicit lifetime.
This removes numerical Python preparation without substituting a different skin model.

Evidence: `tools/check_skin_fields.py` compares all four fields against the unmodified
addon modules on twelve deterministic triangle fixtures at resolutions 16/32/48; errors
remain below 1e-12. Five adapter tests cover collagen endpoints, scale, invalid inputs,
cancellation, budget rejection and resource release. Existing five CTests pass. These
are coarse-field checks, not complete skin geometry, production performance or release
qualification. Gap reconstruction and mesh extraction remain unconnected.

### CH-095 — skin gap queries and native MC33 extraction (0.4.0 in progress; R04)

Pin the maintained addon gap/tile kernels with source hashes and private linkage.
The source-aware gap query adapter preserves stricter two-sided settings, winding
independence and single-source disjoint patches. Existing OpenMP directives remain
inactive; numerical calls execute in the coordinator's worker. Native gap query handles
are owned and reject released/unknown references.

Replace the addon's Python-driven calls to compiled scikit-image marching cubes with
a narrow C++17 MC33 adapter over the pinned bioimage-cpp subset. This is the same Lewiner
case selection, not classic marching cubes. Exact vertices/faces match on 6,344 initial
source comparisons; committed `tests/test_skin_meshing.py` covers binary/ternary cubes,
zero degeneracies and full 33-cubed random tiles. Both licenses are retained. Seventeen
focused tests and five CTests pass. Tile stitching, source support, smoothing and final
binding are still pending; no complete envelope or production-shape acceptance claimed.

### CH-096 — native protected envelope assembly (0.4.0 in progress; R04)

Move protected-grid selection, tile iteration, five-decimal lattice stitching, source
component filtering and mesh assembly from addon Python orchestration into C++. Retain
the maintained tile/gap and eight-iteration constrained Taubin kernels, float32 publication
rounding and outward orientation. A scoped native cancellation bridge replaces the addon's
polling worker; each call owns its token lifetime and source-scene access is serialized.

Cube, separated-cubes and overlapping-cubes comparisons against the addon produce exactly
the same positions and connectivity (11,703/23,180; 20,277/40,252; 3,356/6,574 vertices/faces).
`tools/check_skin_envelope.py` reproduces the comparisons. Actual paired renders were
inspected: coarse-grid protrusions are present on both sides. These are preserved source
behavior, not accepted production skin quality. The anatomical finger fixture remains
not qualified: its addon baseline exceeded 45 CPU-minutes and was stopped before the
standalone phase. Tests exercise running cancellation, retry, memory rejection and intact
source queries. Binding/quality bundle publication and application integration are pending.

Native binding now retains the addon's four source-owner/local-triangle references,
barycentric coordinates, weights, normal offsets and support per skin vertex. SkinStage
resources own the corresponding data independently of native handles. Binding invariants,
resource round-trip and checksum corruption checks pass; deformation-reference construction
and production material-update acceptance remain pending.

Native envelope results now carry the maintained mesh-quality, coverage/gap and source
intersection checks alongside geometry. A completion mask separates unavailable checks
from clean results; findings do not silently reject otherwise usable geometry. Cube,
separated-cube and overlapping-cube controls also match all six source-binding arrays
exactly. Eight envelope/architecture tests pass. These checks are worker work; complete
application publication and anatomical qualification remain pending.

### CH-097 — document skin capture and envelope task (0.4.0 in progress; R04)

Replace Blender object capture with role-aware accepted source leases and one batched native
world transform/connectivity assembly. C++ retains source-local triangle ordering, reverses
reflected winding and converts gap ratios using the entire capture bounds. Selection and
workspace display do not determine contributors. Valid consuming tissues suppress their fibers;
each reflected instance remains a distinct source. Per-fiber skin radius is an explicit
physical setting, separate from the app's per-workspace display radius; 1 mm is the initial
implementation assumption pending the user's preference reply. Shared native tube construction
is unchanged, but Blender tube parity remains to be qualified.

The envelope command uses the existing coordinator, dispatch-time owned inputs, complete
read-set validation, retained source/binding buffers and initiating undo history. Low-resolution
build/undo/redo/save/read and failed rebuild retention tests pass. Native transform tests cover
reflection, source ownership, relative gap scaling, invalid frames and cancellation. No claim
of completed skin workflow, anatomical quality or release performance follows from these tests.

Executable dependency probes: Instant Meshes 1.0.0's array API triangulates its generated quads
when reading them back. Retain the addon's file API; the cube probe preserves 246 quad faces.
PyTetWild 0.4.2 returns 2,844 tetrahedra using one thread; isolate its temporary file writes.
These counts qualify callable integration only, not production skin or deformation quality.

### 0.4.0 in progress — bare-Fiber centerline sources

The provisional contributor capture constructed native tubes with an independent 1 mm
skin radius. The user explicitly chose centerlines only. Capture now retains transformed
accepted path positions and segment connectivity. Native rasterization seeds those lines;
a segment AABB supports nearest-source queries and retained bindings distinguish triangle
and segment elements. There is no display-radius input or degenerate-triangle substitute.
Mesh-only field/gap/envelope regression tests continue to pass; focused checks also cover
centerline-only extraction and segment binding. This is an intentional addon difference,
not claimed bevel-mesh parity. Production anatomy and downstream reference/deformation
qualification remain pending as part of the unfinished 0.4.0 delivery.

The centerline AABB stores only its segment endpoints, not a second copy of all scene
mesh vertices. Skin Issues reuse captured diagnostic metadata rather than repeating
geometry computation. The provisional general tube wrapper was removed after the full
regression suite exposed a changed profiler operation name; the established display-only
native operation and attribution are restored, with its regression test passing.

### Skin collagen membership qualification (0.4.0 in progress)

Previously provisional collagen capture accepted any map of matching vertex count.
It now requires the common connectivity/material-domain signature, preserving maps
through position-only deformation while detecting reordered/replaced domains of the
same size. A mismatch retains the addon's scalar fallback plus Issue. Shared fill,
clear and explicit-weight operations own immutable map resources and ordinary undo.
Focused validation covers zero fields, changed connectivity, invalid inputs and saved
resource ownership; no collagen numerical blending formula changed.


### Shared collagen painting (0.4.0 in progress)

SCP collagen now uses the existing native cached visibility/projection and batched
brush (T09) through a distinct material-domain policy. No numerical brush algorithm
changed. Shared read-only inspection jobs own cancellation and stale-result checks;
release commits one field edit. Auto starts at effective collagen; zero-valued painted
fields remain authoritative. Twenty-one focused tests, offscreen controls and inspected
hidden GPU heat rendering pass. Production anatomical skin is not yet qualified.

### Topology FLOW preparation (0.4.0 in progress)

Ported the maintained addon topology field kernel into the standalone native library.
Preserved fourth-order phase representation, transported neighboring directions,
robust constraints and 100+3x60 iteration schedule. Added owned mesh inputs, numerical
validation and cooperative cancellation; no Python optimization. Four direct addon-DLL
controls match exactly, including absent guidance. Geometry remains unchanged. This
qualifies the field adapter only, not complete guided remeshing or production anatomy.
Hierarchical quad-budget warnings now use the addon's nearest-explicit-parent rule;
metadata policy remains Python, while numerical density solving will be native.

### Accepted topology guide capture (0.4.0 in progress)

Addon FLOW capture recomputed muscle inflation and sampled grids in Python. The
standalone adapter resolves accepted uncropped rest material charts and performs
stencil sampling, frame transformation and feature routing in C++. This avoids a
second inflation and respects accepted Manual state. Sampling strides, normals and
empty-interior rejection remain unchanged; explicit Fiber samples retain zero normals.
Reflection, stencil, two-row rejection and pending-kind tests pass. The compact
feature path matches the addon DLL exactly. Full branch/anatomical and remesher
acceptance remain pending; successful guide preparation is not a skin result.

### Remesher execution ownership (0.4.0 in progress)

External topology execution now has a native Windows Job Object boundary with memory,
time and log-growth limits and cooperative cancellation on the existing caller's worker.
Assignment occurs at process creation, preventing startup descendants from escaping
cleanup. Shutdown waits for root termination and child accounting; inherited handles
are restricted. No topology algorithm changed. Eight lifecycle tests pass. A verified
QuadWild 0.0.2 bundle produces the same known abnormal Windows quantizer exit with
parseable cube output; successful geometry must still be validated and that exit
reported as a warning. Backend pipeline integration remains pending.

### Guided remesher exchange (0.4.0 in progress)

Replaced addon subprocess/file orchestration with the owned backend runner and native
mesh import. Native feature-face mapping preserves first-incident-face assignment and
deduplication. Native quad-count calibration retains four attempts, square-root scale
adjustment and 15% tolerance; Python only sequences external stages and selects
returned owned meshes. Sparse-path retry preserves all FLOW direction constraints.
Pinned asset verification uses the original 0.0.2 hashes; setup/package copying adds
no runtime download or Blender dependency. The complete compact cube pipeline
matches addon output exactly (98 vertices, 96 quads). The known abnormal Windows
quantizer exit and unattainable count are explicit warnings. This is backend parity,
not loop/density/symmetry assembly or anatomical skin qualification.

### Native guide assembly and regional density (0.4.0 in progress)

Topology capture now joins source guide arrays in C++, preserving distinct local
regions and remapping path offsets with explicit source provenance. Density arithmetic
previously executed addon NumPy/Python adjacency loops; the standalone native kernel
retains triangle-lumped areas, square-root area/budget lengths, positive-length median
fallback, 0.65/0.35 logarithmic smoothing and eight regional count corrections.
Zero-budget/empty regions remain explicitly unusable, and custom refinement lengths
can enter the same correction stage. Hierarchy and integer reservations remain core
metadata policy. Three direct addon controls agree within 2.7e-16 in target lengths.
Source ownership and complete density-driven remeshing are not yet integrated.

### Skin proxy midpoint smoothing (0.4.0 in progress)

The addon applies Blender Smooth to its decimated proxy, factor 0.42 for ten iterations.
The standalone native adapter preserves that edge-midpoint average, all-axis behavior
and float evaluation instead of substituting a generic Laplacian. It operates on an
owned mesh result and retains connectivity; disabled smoothing preserves full original
precision. Four background Blender 5.0.1 fixtures (one/ten iterations, with/without
isolated vertices) pass within 3e-7. A fixed-camera numerical-mesh comparison was
rendered and inspected at `build/skin-040/ui/proxy-parity.png`. This verifies compact
proxy controls, not anatomical shape acceptance or the pending decimation stage.

### Instance-aware native skin ownership (0.4.0 in progress)

Addon attribution uses vertex/triangle-centroid samples, nearest source followed by nearest
supporting SCP, nearest-SCP fallback, and area-threshold island cleanup (0.0005). These now
run in C++ using the existing libigl spatial hierarchy; discrete density transfer and
owner-to-exclusive-budget mapping are also native. Python resolves anatomical relationships
and packs owned data. The source/rule identity is retained: a diagnostic established that
addon `_scp_trees` overwrites original samples with their mirror, assigning an original-side
tissue beside A to B. The new adapter keeps both instances and shares only the authored
budget identity. It reuses existing mirrored attachment mappings and explicit midline sharing.

Preserved source/support selection and numerical island thresholds. Intentional differences:
zero-radius Fiber centerlines contribute endpoint/midpoint samples; mirrored overwrite is
corrected; equal-distance/island-vote ties use stable native indices instead of incidental
Python set order. No anatomical binding or geometry is edited. Sixteen focused tests pass;
three direct non-mirrored addon controls up to 10,000 vertices have identical ownership.
Local native attribution was about 0.3–11 ms on those small controls; this is not an app
responsiveness measurement. Complete density-driven topology/anatomy remains unqualified.

### Native conforming topology refinement (0.4.0 in progress)

Migrated addon Python quad refinement, repeated density sampling, candidate scoring,
symmetry grouping, boundary-parity checks and budget search to C++. Retained the 1.35
area/density threshold, two passes, eight search trials, opposite/adjacent/four-way
splits and propagated edge closure. Parent region/guide labels survive subdivision.
Proximity retains 1%/5% diagonal smoothstep and maximum 1.5 density multiplier, applied
before eight regional budget corrections. Accepted surface-tissue construction is the
eligibility boundary; semantic classification does not change evaluation. Missing
eligible sources warn and preserve ordinary density. No anatomy or source geometry
is modified. Malformed boundary graphs reject a candidate instead of hanging traversal.

Direct addon comparison covers all 64 masks on six quads, three adaptive budgets
(99/162/300 resulting quads), symmetry and proximity. Coordinates match within 1e-14,
connectivity/provenance match, and proximity weights match exactly. The native small
adaptive controls took roughly 0.2–1.6 ms versus addon 11–53 ms; these are local kernel
measurements, not whole-app performance. Rendered/inspected matching compact geometry
is at `build/skin-040/ui/refinement-parity.png`; full anatomy remains pending.

### Native skin proxy collapse (0.4.0 in progress)

The addon uses Blender Decimate before midpoint smoothing. A native owned adapter now
retains its unweighted face-plane quadrics, boundary weight 100, 1e-8 optimization
threshold, flat-region cost, float positions, interpolated normals and 0.01 face-flip
guard. Existing libigl supplies manifold edge-collapse traversal, with serial callbacks
and cancellation on the coordinator worker. No source geometry or attachment changes.
The caller can inspect achieved triangle count; unsafe collapses never force a target.
Preparation/queue storage is bounded and malformed collapse topology is rejected.

Generic QSlim was tested rather than assumed equivalent: its area/regularization/cost
rules produced larger discrepancies. Six background Blender 5.0.1 captures qualify
the adapted policy. Open-patch geometry agrees within 2.2e-8 diagonal; MC33 cube/gap/
contact envelopes have P95 error below 2e-7 diagonal. Different topology traversal and
equal-cost ordering remain visible on curved symmetric controls (sphere maximum
0.00656 diagonal at 75% reduction); this is recorded, not claimed as exact parity.
Inspected both comparison images under `build/skin-040/decimation`. Local native
envelope times were 21–145 ms including result preparation; not application timings.
Complete remesher/guide integration and anatomical qualification remain pending.

### Native closed topology-guide preparation (0.4.0 in progress)

Moved addon Python/SciPy/BVH loop preparation to a batched C++ boundary: nearest
surface projection, local-gap predicate (twice median edge length), Dijkstra closure,
192 uniform arclength samples, symmetric classification, Hausdorff duplicate threshold
(diagonal/160), and ordered compatible pairing. Pairing retains perimeter ratio
0.2–0.95, planar containment and depth <=0.25 outer radius. The existing maintained
native FLOW route implementation supplies weighted graph paths; no routing solver or
new worker pool is introduced. A shared skin point index serves ownership and loops.

Capture uses accepted closed Fiber paths and source/rule frames, including sources
already represented by tissues. Pending authored closure changes do not reinterpret
accepted Manual paths. Source arrays/attachments remain untouched. Collapsed/unpaired
loops are explicit warnings; duplicate loops remain suppressed. Source fixtures and
the background Blender capture tool are maintained under tests/tools.

Three addon controls match coordinates within 1.85e-7 and match pairing/statuses.
Eight of 576 curved-surface samples select the other incident triangle at a shared
edge; both normals are spatially validated instead of claiming exact normal parity.
Rendered geometry matches in `build/skin-040/ui/loop-parity.png`. This does not yet
qualify annulus construction, seam stitching or anatomical skin.

### Native annular topology patches (0.4.0 in progress)

Ported addon Python annulus generation into owned native patches: direct interpolation,
planar polar reconstruction, radial fallback, five projected rings, 24–96 columns,
whole-patch orientation and inversion-based selection. Planar/radial low-pass fields
retain 8/6 Fourier harmonics through the equivalent bounded direct sum. SciPy's pinned
native assignment kernel retains minimum-cost pairing for ring symmetry; all work is
serial on the coordinator worker. Reflected patch pairs reuse positive-side geometry
and reversed winding while retaining target source identities. Source paths stay intact.

Six addon controls exercise all three candidates on planar and curved proxy geometry.
Coordinates agree within 1.21e-6 fixture units; selected methods, source mappings,
connectivity and inversion counts match. Artificial reordered/coincident rings isolate
fallback paths; they are not full-anatomy acceptance. Reflected-pair, malformed input,
cancellation and owned-lifetime checks pass. Rendered overlays were inspected at
`build/skin-040/ui/annulus-parity.png`; fixed Z limits avoid exaggerating Blender BVH
float noise. Annular patches are not yet stitched into a public topology result.

### Native guide cutting and quad transitions (0.4.0 in progress)

Replaced addon Python/SciPy numerical hole selection, ring alignment/resampling,
balanced zipper assembly, minimum-quality seam selection and staged/centered transition
construction with owned C++ kernels. Retained 1.08 side footprint versus 1.0 centered
footprint, 1.8 radius/0.55 depth bounds, count-difference 12 and ratio 1.5 limits,
P95 aspect 4/max aspect 12 thresholds, symmetry tolerance and exact boundary checks.
Shared ring projection is reused by nested-loop pairing. Native weld preparation
retains rounded-cell coordinates and last-face provenance for the forthcoming assembly.

Twelve captured addon cut masks agree exactly. Eight successful transition controls
agree within 9e-16 in position, with identical quads and diagnostics; two unsupported
pairs reject for the same parity/symmetry reasons. Rendered overlays are inspected at
`build/skin-040/ui/stitch-parity.png`. A libigl triangle predicate supplies local
intersection checks on existing native tessellation; wider coplanar/degenerate BVH
parity and complete anatomical assembly remain qualification work. No algorithmic
repair or silent backend substitution is introduced.

### Complete native skin topology assembly (0.4.0 in progress)

Combined automatic quads, transitions and annuli through native boundary matching,
paired-transition reflection, quantized welding, last-duplicate provenance and outward
orientation. Blender 5.0.1 `bmo_normals.cc` is adapted through owned arrays, without
BMesh. Region labels retain the source contract: automatic 0, transition 1, guide 2.
QuadWild's explicit unstitched quality fallback preserves source/guide geometry;
cancellation remains an error and never becomes that fallback. Instant remains strict.

Assembly comparison exposed a meaningful precision boundary: the addon materializes
annuli into float-coordinate meshes before stitching. Keeping unrounded double points
changed 4–16 tied transition quads on symmetric fixtures. Restoring that boundary,
after native annulus evaluation, produces exact positions, oriented connectivity,
labels and transition diagnostics on five successful captured controls. A sixth
control reproduces parity rejection. Closed disconnected components exercise outward
orientation; rendered side-by-side results were inspected. Source geometries remain
immutable and owned results survive input release. These compact fixtures do not yet
qualify complete anatomical topology, reference deformation, or the release workflow.

### Shared native skin symmetry preparation (0.4.0 in progress)

Moved addon BMesh half cutting and NumPy symmetry assembly into batched C++. Shared
edge intersections preserve connected cut boundaries; convex planar cut quads use
Blender's area/perimeter beauty criterion. Both backends use the same negative-half
policy, 2%-diagonal boundary snap, cut-plane cap exclusion and 1e-6-diagonal welding.
FLOW retains all direction samples and only contiguous negative-side path runs of
at least two points, with the addon 1e-8 exclusion threshold. Original inputs remain
unchanged. No prototype unmatched-hole filling is introduced into production.

Seven captured addon controls match oriented nondegenerate connectivity; positions
are exact except oblique clipping (maximum 1.69e-7). An exact-on-face plane exposes
12 duplicate zero-area triangles in the addon; the new adapter omits those duplicates
while preserving the two valid triangles. Actual comparison renders were inspected.
Cancellation, malformed planes, empty halves and FLOW run/provenance checks pass.
These controls qualify the isolated preparation boundary, not anatomical remeshing.

### Complete topology execution boundary (0.4.0, qualification in progress)

Composed the qualified native symmetry, density, guide, proxy, refinement and assembly stages
under one coordinator-owned job. Instant Meshes runs in an isolated matching-runtime process
with the addon's fixed deterministic/pure-quad options; QuadWild remains the default. Initial
targets, three-times-annulus reservation, half-domain QuadWild target and one Instant count
correction follow the source. Both use bounded cancellation and explicit errors. Root-local
plane transformation and density area aggregation now run in C++; Python orchestrates stages.

Initial public-command tests passed for Instant (full/symmetric) and symmetric QuadWild, with
undo and project round trips. Full-domain QuadWild exposed the user-import/generated-output
tessellation mismatch and, separately, a malformed triangle emitted during calibration.
The evaluated-output import boundary retains the existing generated tessellation rather than
changing remesher coordinates/connectivity. Incorrect polygon arity remains a failure. This
boundary and the complete pipeline are still being qualified; no anatomical acceptance or
deformation/reference behavior is established by these preliminary results.

### Topology diagnostics and isolated proxy preparation (0.4.0 in progress)

Advisory topology analysis now runs in the native worker before publication, preserving
addon degeneracy thresholds, orientation/manifold/valence checks, guide labels, symmetry
and 95th-percentile distance tolerance. Findings carry accepted geometry/revision evidence;
no check repairs output. Self-intersection availability remains null. Captured addon fixtures
cover eight regular and intentionally malformed cases; shared checks agree. Generated
remesher OBJ import uses existing generated-mesh triangulation and preserves source polygons,
while user imports stay strict. Incorrect quad arity remains rejected by both source and port.

The isolated Instant backend matches the source CPython-3.11 fixture in the app's CPython-3.12
runtime. A shared private process adapter now also owns pinned PyTetWild proxy generation,
including process-tree cancellation, timeout/log/memory limits and bounded output loading.
The source numerical settings remain, with one numerical worker thread instead of four to
respect coordinator execution ownership. This is not proof of tetrahedral connectivity parity
or final-skin acceptance. Durable reference and LE/FAST integration are still pending.

### Approved backend execution correction (0.4.0 in progress)

The earlier fixed ten-minute and 4 GiB process limits could reject work that the addon
continues. Production backend requests now leave these limits disabled; explicitly supplied
diagnostic limits remain supported. stdout/stderr use a drained native pipe and a bounded
16 MiB diagnostic tail, plus at most 128 bytes identifying omitted output. Log volume no
longer terminates numerical work. The coordinator still owns the worker and its complete
process tree. Shutdown waits for owned process handles, fixing a race where job accounting
reached zero before a child's termination handle was signalled.

Tetrahedral preparation restores the addon's four-thread setting. This checkpoint does
not yet complete resource-aware admission or establish tetrahedral geometry parity.
Fourteen focused Windows process/proxy tests pass, including output flooding, cancellation,
timeouts explicitly requested by tests, descendant termination, and a real proxy build.
The production algorithms for accepted items 3–6 remain unchanged. Blender BMesh/Decimate
subset isolation is underway in a separate ignored build probe; production topology has
not yet switched, and 0.4.0 remains incomplete.

### Approved Blender BMesh topology replacement (0.4.0 in progress)

The earlier libigl collapse adapter retained metric formulas but not Blender's topology
mutation and tie ordering. The custom half cutter also omitted source degenerate triangles.
Both are now replaced by a pinned Blender 5.0.1 geometry-only BMesh subset. Retained
upstream function bodies are unchanged; original/retained hashes and omitted unreachable
definitions permit reconstruction and audit. No Blender runtime or extra worker pool is
required. Geometry-only custom-data gates reject unsupported attribute access explicitly.

An isolated sphere comparison demonstrated that edge order affects equal-cost collapses.
The adapter now preserves Blender Mesh.from_pydata edge order and carries it through
smoothing/deformation. Source float boundaries, collapse flags, bisect/beauty triangulation
and cut-face multiplicity are retained. Cancellation brackets upstream mutation calls at
safe boundaries; long-call cancellation latency still requires measurement. An optional
explicit diagnostic memory limit remains available, but ordinary Decimate work has no
additional estimated-memory rejection. The addon's tiled-field working budget is unchanged.

Five canonical Blender captures (sphere, ellipsoid, patch, tetrahedron and small nonmanifold
input) match exact coordinates/connectivity through the native application boundary.
Twenty-eight focused topology, symmetry, density and provenance tests pass. Earlier
approximate comparison records remain historical and are superseded by this implementation.
These compact controls do not establish complete anatomical workflow or release acceptance.

### Resource-aware skin admission (0.4.0 in progress)

Replaced worker-count-only admission with a shared resource policy under the same coordinator.
Task schedules now declare numerical thread demand and estimated working storage. Skin
policies use source metadata/BMesh preparation estimates and the unchanged addon tiled-field
budget; no sample arrays are prepared for assessment. Backends controlling their own
parallelism reserve available CPU capacity without altering numerical settings. Estimates
govern concurrent admission only: an isolated job is permitted regardless of its estimate,
and running jobs have no newly imposed cutoff. Uncertain estimates remain heuristics.

Dispatch reassesses before capturing input, and blocked requests retain ordinary queued,
cancellation, coalescing, checkpoint and priority behavior. Profiler lifecycle records include
resource estimates and resource-wait transitions. Bounded inline edits remain available.
Forty focused scheduler, skin lifecycle and architecture tests pass; native CTests pass 5/5.
Broader production-anatomy performance and complete release checks remain pending.

### Blender modifier input-normal parity (0.4.0 in progress)

Real skull preparation exposed a difference missed by the initial compact controls.
The modifier copies regular Mesh vertex normals into BMesh; recomputing BMesh normals
changes low-cost collapse ordering. Supplying captured Mesh normals to the isolated
kernel restored identical topology, identifying the actual conversion defect. The
adapter now preserves Blender's Mesh Newell-face normals, angle-weighted vertex
accumulation and float normalization before the unchanged BMesh collapse kernel.

Source-backed skull (428,230 triangles) and torso (4,481,616 triangles) controls now
match exact coordinates/connectivity after collapse, smoothing and half cutting.
A captured 2,048-triangle skull region distinguishes the old/new conversion: the old
normal boundary changes vertices by up to 0.02504 source units; the new output is exact.
Stage timings and source hashes are retained under build/skin-040/bmesh-anatomy; these
are individual qualification runs, not controlled performance benchmarks. Items 3–6
remain unchanged. This completes the missing Blender conversion boundary, not a new
simplification or smoothing algorithm. Complete skin release acceptance remains open.

Correction qualification: the full Python/native-backed regression rerun passes 2,487
tests; native CTests pass 5/5. The initial run had an outdated launcher-test patch target
and an intermittent inline-scheduling assertion; the latter did not recur in 30 repeats
or the full rerun, so its original cause is not claimed resolved. Added diagnostic context.
Ruff, mypy, changed native-file style and dependency checks pass. No packaged or complete
final-skin deformation acceptance is implied. The centerline deformation-weighting mismatch
was documented for discussion; no new weighting was implemented. The October 27 decision
below resolves it by restoring surface inputs.

### Restored thin Fiber skin surfaces (0.4.0 in progress, October 27)

The centerline-only contributor experiment is superseded by the user's decision to restore
the addon's small-thickness approach. Face-less paths cannot supply the positive-area samples
required by its persistent deformation reference. Native capture now evaluates the same
POLY-curve bevel: twelve vertices per ring, minimum-twist frames, source float arithmetic,
duplicate handling and uncapped open ends. Upstream frame bodies remain unchanged; owned
array adapters replace Blender objects. No new area-weighting algorithm is introduced.

Skin radius is document-owned per-Fiber data (1 mm default), independent of per-workspace
display radius. Its edit invalidates construction without changing paths/bindings. Mirrored
instances share the source mesh and reflect it; accepted tissue consumers still suppress
their Fibers. Admission estimates account for the expanded mesh; preparation stays on the
worker. This adds physical extent and surface area relative to the superseded centerlines.

Six source captures match positions within 1e-8 metres and exact connectivity. The unchanged
addon sampler accepts all six, selects identical sample indices, and matches area exactly
in five cases (closed-loop relative difference 1.2e-7). The initial four-Fiber-only envelope
timing was withdrawn: visual inspection exposed boundary planes in the missing-SCP case,
not representative anatomical skin. A subsequent whole-skeleton attempt exhausted the
benchmark's default 1 GiB assembly budget; it is not a completed comparison. Corrected
trials use the production worker budget and four forearm Fibers with their attachment SCPs.
All-326-Fiber capture alone is approximately 424 ms; captured arrays
are 27.5 MB versus 1.24 MB. This intentionally stresses unsuppressed Fibers and is not full
assembly latency or total resident memory. Raw capture trials and the rejected envelope
experiment are in build/skin-040/fiber-thickness-production. Closed-loop/FLOW guides now
use a separate accepted-path capture boundary; they do not receive the physical bevel.
Complete deformation/release acceptance is pending.

Corrected grid-220 comparison (`build/skin-040/fiber-thickness-forearm`): three serial
counterbalanced profiler-off trials per mode give median 3.380 s centerlines versus
105.773 s tubes through capture/fields/scene/envelope. Output grows from 64,006 to
1,585,630 triangles; tube capture itself takes 3–4 ms for four Fibers. The original
addon's exterior precision routine on these exact surface inputs requests 4.911× linear
refinement (0.0471715 coarse voxel, 0.00960515 fine voxel, 564 qualifying faces). This
supports the inherited protected-gap grid as the dominant cost increase. Algorithms,
tolerances and automatic precision remain unchanged; it is not a claimed optimization.
Both actual envelopes were visually inspected. The four Fibers are deliberately treated
as bare inputs for the comparison. In the unchanged saved 96-muscle assembly, all 326
Fibers are consumed by accepted tissues and remain excluded from separate skin capture.
These measurements exclude publication and persistent deformation; machine background load
was not controlled. Raw trials, a separate profiler report and the addon check are retained.

Final qualification: 2,502 regression tests and all five native CTests pass. Offscreen
radius editing/undo and matched-build hidden GPU source/envelope/isolation views pass;
actual images were inspected. The complete 600-second diagnostic profiler capture has
zero truncated events; profiling-on samples are excluded from the timing medians.
The simple cube/Fiber fixture at grid 24 exposes an unresolved-gap error reproduced
verbatim by the original addon on identical inputs. Grid 64 builds and displays it;
production grid 220 was blocked by the contemporaneous available-memory budget.
No gap rules, tolerances, production resolution or resource policy were changed to
make these checks pass. This retained source limitation and low-memory test restriction
remain explicit; complete 0.4.0 deformation and release qualification are still pending.

Follow-up VCP-context experiment: adding the two consuming tissues to the same three
SCPs removes all five represented Fibers from skin input, so centerline/tube variants
become identical at capture. This 3,328-triangle input hit an added standalone assembly
estimate cutoff, later diagnosed below. Initial follow-up refinement figures of 70.76x
and 100.23x were invalid: that diagnostic supplied relative ratios where the native query
requires resolved absolute gap distances. Corrected original-addon preflight using exact
captured buffers yields 6.72712x (two VCPs) and 6.86490x (28 VCPs). The actual failed
computation had used the correct native capture; this diagnostic error affected its
explanation, not its input. Neither case established a completed skin output. Source
previews, corrected policies and exact evidence are retained in the skin task record.

### Correction: standalone-only envelope assembly rejection (October 27)

The VCP experiment's failure was attributed too broadly to inherited gap refinement.
Inspection after the user's challenge identified an added execution-policy restriction:
the port subtracted all retained field/tile storage, then rejected an estimated mesh size
at 256 bytes/vertex plus 192 bytes/triangle. The addon has no equivalent assembly limit.
An identical small control with an 8 MiB field budget succeeds in the addon and fails in
the old port, distinguishing this policy defect from geometric complexity or actual OOM.

Removed the standalone aggregate and mesh-estimate cutoffs, preserving the original sparse
field working budget, cancellation, numerical stages and genuine allocation errors. Refresh
the working budget at reconstruction entry as the addon does. The corrected native build
completes the same control. All 214 skin tests and five native CTests pass; original-addon
cube comparison has exact positions, connectivity and all binding arrays. The exact failed
two-VCP/three-SCP input now completes at the same field budget, with 827,176 vertices /
1,654,392 triangles. Actual output was rendered and inspected. Diagnostics show one
watertight orientable component and zero source-coverage/protected-gap violations; 54
source-source intersections remain advisory. A single profiled run took 202.93 seconds
including preparation/output saving, not a controlled performance comparison. The trace,
mesh and image are linked by the task record. No geometry algorithm or source file changed.
This restores the previously approved execution policy; it does not relax gap constraints
or introduce a new skin algorithm. Earlier failed anatomy runs are not addon parity evidence.


### Physical skin sources separated from topology guides (October 27)

The user confirmed that construction must not physically contribute to draft/final skin.
Replaced thin-Fiber source capture and failed-tissue fallback with SCP/Tissue-only physical
providers. Kept closed/FLOW Fiber paths as separate construction dependencies. Envelope
settings revisions now include only physical-source fields; guide changes affect topology.
Removed obsolete per-Fiber skin radius controls; known pre-release serialized radius values
are ignored on read and omitted on subsequent save. Numerical envelope/topology kernels,
accepted anatomy, material bindings and source assets are unchanged.

Evidence: 219 skin-selected tests, type checks and offscreen FLOW editing/undo pass.
Regression checks verify no bare/mirrored Fiber physical capture, no failed-tissue fallback,
and unchanged physical mesh/read revisions after FLOW edits while topology reads change.
The source-panel layout was inspected offscreen. Complete deformation/fitting/export,
interactive responsiveness and release qualification remain pending.


### Maintained final-skin deformation boundary (October 27, integration in progress)

Ported the addon's LE/FAST, embeddings and original area-CDF anatomical sampling into the
shared native library. C++ also performs the original normalization/denormalization formerly
in Python. No objective, material constants, iteration counts or convergence tolerance changes.
Owned handles replace the separate legacy DLL ABI. Cancellation uses the coordinator token;
the original whole-job 600-second timeout is removed under the approved execution policy.
FAST retains BBW and its numerical cache format in an owned temporary directory.

Evidence: compact source-DLL fixtures compare eight poses across LE/FAST, including outside
proxy embedding, translations, scale and asymmetric movement. Positions/predictions agree at
1e-9, embeddings at 1e-12, diagnostics at 1e-8; area-CDF indices/mass match. Cancellation does
not poison subsequent solves; released handles fail explicitly. Seven parity/architecture
checks and type/style/build checks pass. These are native-boundary results only: durable
reference, current-anatomy capture, contact integration and end-to-end qualification remain.


### Skin contact boundary and source-capture discrepancy (October 27)

Ported the maintained contact/symmetry kernel into af_native with owned buffers and shared
cancellation. Preserve numerical passes/sweeps/tolerances, source storage limit, advisory
work-limit reporting, and explicit incomplete CCD coverage. Original-DLL identity/crossing/
reopening fixtures match positions and all diagnostics at 1e-10. No complete contact guarantee
or integrated skin workflow is implied. 229 skin-selected tests and five native CTests pass.

Reference inspection found two source behaviors requiring explicit decisions before alteration:
uncropped muscle inflation supplies deformation targets before relaxation/stacking, and
result.faces is used instead of the two-sided result.inflated_faces. On four existing donor
envelope fixtures, the original sampler chooses zero second-side vertices with those capture
faces, versus 19 with complete envelope faces. The latter is an experimental comparison,
not proof of final skin quality. The subsequent explicit user answer approved a preference
with finished/cropped tissue as default and uncropped inflation as an alternative, and
sampling both sides. This supersedes the pending decision; solver objectives stay unchanged.

### Skin support source policy and material sampling (October 27, integration in progress)

New references capture the selected preference; existing references retain it. Draft sources
remain finished tissue. Complete canonical faces supply the original area-CDF sampling,
including both sides. Native code owns transformed area accumulation, weight normalization,
and retained-material target resolution. The application owns source identity/provenance.
No nearest-surface fallback or resampling occurs during updates. Incompatible contributor,
topology or material identities fail explicitly. Full deformation integration/qualification
remain pending; source tests are recorded in the task record when completed.

Reference preparation and position-only updates are now integrated on the feature branch.
Immutable references retain the sampled source assets; updates resolve those addresses through
the existing native material service, then use the unchanged LE/FAST and advisory contact kernels.
Native identity replay uses the donor's model-relative 1e-6 tolerance. Publication owns complete
stages; failed replacements retain their successful topology separately for an explicit retry.
No numerical repair, contributor substitution or automatic retopology was introduced.
Focused tests cover real proxy initialization, persistence, undo/retry and rigid translation.
Full assembly/performance/desktop qualification and prepared-factor reuse remain unfinished.


### Skin fitting port checkpoint — 2026-10-27 (qualification pending)

The maintained addon native/bone_fitting kernel and Dem Bones 1.2.1 are now isolated in the
existing C++ library. Source hashes and adapters are recorded in native/migration/bone_fitting.
Scale Aware bounds, iterations, maximum influences and four-thread policy are preserved.
The approved execution-policy change replaces the old 600-second failure with cooperative
coordinator cancellation. Native batch prediction retains the donor SLERP convention; this
is distinct from actual channel-linear playback, which is not yet integrated. Weight/transform
validation and error statistics move from addon Python into C++ without changed thresholds.
Original DLL fixtures captured; object compilation passes. Numerical parity, actual playback,
representative anatomy and performance remain unqualified. No release or speed claim.


### Skin preparation reuse and isolated fitting samples — 2026-10-27

The default-resolution integration test exposed repeated costly tetrahedral/reference work
(15 tests: 1664.68 s); production per-update preparation was also being reconstructed. Reuse
now keys immutable reference identity and all solver settings, with native solve serialization.
Native retained-byte accounting includes sparse/dense factors and FAST buffers, not allocator
RSS. Two-entry/four-GiB retention limits evict/bypass without restricting valid computation.
Fresh/reused LE output is bit-identical on the fixture. Target samples, objectives, tolerances
and source contact projection are unchanged. Profiling large production updates is pending.

Isolated fitting sessions execute existing shortcut, evaluation and attachment operations on
the outer coordinator worker; they own document state and caches and borrow only immutable
resources. Cancellation propagates into nested native calls without starting a competing
worker pool. A real five-pose translation fixture verifies isolation, fixed topology and
repeatability. Maintained Scale Aware/Single Active kernels match captured DLL results at
1e-8, and channel-linear playback matches Blender 5.0.1 positions at 1e-6, including between
keys/clamping. These fixtures do not establish full anatomical fitting or portable acceptance.

Fitted snapshots now publish through the shared authored-job lifecycle with complete source
and wrapper-definition provenance. Independent playback uses stored channels on the coordinator,
coalesces superseded values, and retains displayed geometry until a complete replacement is
ready. It never invokes anatomical evaluation, changes document revisions or stores drag
intermediates in the document asset catalogue. Source edits mark the snapshot stale; removing
the original skin does not invalidate independent playback. Public API/undo/persistence and
desktop adapter tests pass. No interpolation/objective change accompanies this integration.

Skin OBJ export freezes authored inputs and accepted resources at request time. The explicit
update policy runs existing evaluation/build/deformation operations in a worker-owned isolated
session; accepted export serializes the already completed skin. Neither policy changes live
anatomy or topology algorithms. Canonical polygons, metre coordinates and application axes
are written in bounded chunks, with cancellation and atomic destination replacement. Tests
cover fixed revision, quad preservation, pending Manual source motion and failed-write cleanup.

### Skin qualification boundary fixes — 2026-10-27

Full regression exposed dropped profiler ownership events: repeated per-kind limitations
exceeded the existing 16-KiB event bound. Shared limitations now live once at the snapshot
root; accounting, event budget and numerical work are unchanged. Skin Issues also serializes
stage records before fingerprinting so actual findings reach the provider. The corrected
complete Python suite passes 2562 tests; native/style checks passed separately.

Packaged tetrahedral workers failed during PyTetWild's unconditional PyVista/VTK import, before
native computation. Load and bundle the pinned 0.4.2 array extension and its wheel DLLs directly
using Python's extension loader. No solver settings, threads, inputs, outputs or objective change.
Both paths load the same binary SHA and satisfy boundary/volume checks. Repeated unchanged
package calls already vary in cell count (261 versus 220 vertices on one compact probe), also
varying in a serial experiment; exact tetrahedral index equality is not a supported guarantee.
Six focused tests and mypy pass. Portable and production anatomy qualification remain pending.

### Preserve typed dependencies during skin fitting — 2026-10-27

Production fitting of Ribs Top Radius failed at the baseline sample with changed Thumb support
topology. The graph marked Thumb pose only, but isolated capture discarded output roles and
forced construction of all downstream owners and prerequisites. Its unnecessary Boolean rebuild
changed vertex indices. Capture now dispatches the existing declared output types through the
shared family scheduler and requests pose work separately. Genuine geometry changes still rebuild;
retained-reference validation remains intact. No numerical or attachment policy changed.

Sixteen focused tests pass, including pose-only capture and initiating shortcut policies.
The actual 96-muscle assembly now completes five-sample/four-bone fitting in 239.685 s;
repeatability error 2.38e-12, midpoint stored playback 63 ms. Skin connectivity/reference remain
unchanged during the preceding 34.447-s anatomy update. Hidden rendered output was inspected.
These measurements are single trials, not performance claims. Worker diagnostics now retain
the final 4096 log bytes after cleanup; support errors include the source name/sample value.
The relocated package also passes after direct extension loading; final packaging must include
this dispatch fix. No unapproved geometry repair or remesher setting change accompanies it.

### Restore source skin parallelism and field lifetime — 2026-10-28 (R02, R04)

**Initial source-only checkpoint; superseded by October 28 qualification below.**
Baseline: `7ca3b69` on `codex/skin-040`; no measured performance regression or improvement
is claimed. Static comparison found that CH-095's serial routing include disabled the
addon's OpenMP gap/tile/smoothing/binding/quality loops. The port also retained sparse
voxel fields through validation, whereas addon `core/draft_skin/gap_solver.py:finish`
calls `tiles.release_field()` immediately after the same eight smoothing iterations.

Replace the shared routing compilation boundary with the dedicated `af_skin_kernels`
OpenMP object target. It reuses pinned collision/triangle-query headers and skin kernels
in a private skin namespace; no donor numerical header changes. The source thread cap
remains four, declared in envelope resource admission under the existing coordinator.
Combined construction already reserves all CPUs. Routing's serial guard remains intact;
skin gets a compile-time OpenMP requirement. Batched gap/binding adapters use the same
per-point calculations and source worker threshold, with validation before dispatch and
cancellation reported after parallel work joins. No global thread-count mutation or
separate scheduling queue is introduced.

Call the existing `af_skin_tiles_release_field` after smoothing and before diagnostics,
retaining source geometry, separators, corridor checks and the caller's borrowed Fields.
Release the unfiltered mesh after component filtering. Preserve grid/gap precision,
budgets, meshing/stitching, smoothing iterations, bindings and quality-warning behavior.
This supersedes CH-095's deliberately inactive OpenMP integration; it does not replace
the skin algorithm or optimize the separately identified coarse-field/stitching kernels.

Authored but **not run**: scheduler admission regression and batched-versus-serial gap
and material-binding comparisons. Existing envelope tests and maintained addon parity
tools cover repeatability, geometry, post-release diagnostics, cancellation and reuse.
Source review only; no configure, build, linter, tests, benchmark, app run or package update.
Required after the user resumes: compile/style; source parity including real anatomy;
controlled elapsed-time/peak-memory comparison and existing release gate. Earlier passed
tests and the old portable executable do not qualify this change. See the
[recovery record](tasks/skin-040.md) for the validation hold and next steps.

### Bulk skin stitching and coarse-field execution — 2026-10-28 (R02, R04)

**Initial source-only checkpoint; superseded by October 28 qualification below.** Baseline `68917e0`.
Static inspection found an ordered-map allocation/lookup for each tile vertex, serial
independent EDT lines, fifteen full-grid collagen mask scans even when levels were absent,
and a flood-fill vector reserving/retaining every visited cell. Runtime cost remains an
unmeasured hypothesis until controlled profiling resumes; no speedup is claimed here.

Replace CH-096's map insertion with contiguous tile accumulation and bulk key sorting,
following addon `core/draft_skin/gap_tiles.py::_stitch` and NumPy's sorted unique/first-index
contract. Sort equal keys by original occurrence, preserving the first **unrounded** point.
Keep nearbyint five-decimal lattice keys, lexicographic final IDs, triangle order/winding,
world conversion and final float32 rounding. Release key/source/remap buffers before mesh
preparation. This removes tree nodes, but stores duplicate tile-boundary samples until
stitching: peak-memory improvement is not guaranteed and must be measured, including
vector capacities. Marching cubes, supported-component filtering and smoothing are unchanged.

For CH-094 coarse fields, use the same separable parabolic-envelope distance transform,
with independent lines evaluated by the existing skin OpenMP team (maximum four workers).
Axis barriers preserve the x/y/z order. Preallocate all per-worker hull capacity before
entering OpenMP; each worker owns its scratch and disjoint output cells. Read cancellation
within the loop and throw only after the team joins. Source worker policy remains in the
pinned kernel; no new pool, global thread setting or coordinator bypass. No floating-point
reductions, fast math, numerical approximations or resolution changes are introduced.

Quantization records present collagen levels in its existing pass. Skip absent levels and
allocate a reusable mask only when needed, retaining ascending levels, float32 quantization,
six-neighbor dilation, EDT and smoothstep/min composition. The exterior flood fill retains
FIFO traversal, 26-connectivity and the source corner-label-zero rule; a deque releases
processed entries instead of retaining all visited cell indices. Grid selection, 104-byte
per-cell admission estimate and memory-budget/failure policy remain unchanged.

Authored, **not run**: `native_skin_buffers` checks stitching order, first representative,
rounding collisions, signed zeros, faces and cancellation; small exhaustive nearest-seed
oracles exercise anisotropic/singleton axes, ties, repeated output and empty/full seeds.
Additional cases check diagonal exterior connectivity, blocked-corner behavior, six-neighbor
dilation, sparse collagen rounding and endpoint levels. The private target forces one- and
four-thread execution and substitutes cancellation/mesh-container sinks; it does not qualify
coordinator admission or establish complete mesh acceptance.
Existing `tools/check_skin_fields.py`, `tools/check_skin_envelope.py`, envelope tests and
representative production captures remain mandatory for real fields/geometry/binding parity.
Only source/diff review is permitted now. After the user resumes, build and run the new
CTest plus existing parity/cancellation checks, then measure wall time and peak memory
against `68917e0` in serial, controlled trials before release qualification.

References: [NumPy unique](https://numpy.org/doc/stable/reference/generated/numpy.unique.html),
[OpenMP worksharing](https://www.openmp.org/spec-html/5.0/openmpsu41.html).

### Skin optimization qualification — 2026-10-28 (R02, R04)

The user resumed testing. The combined parallelism, temporary-field lifetime, bulk stitching
and coarse-field changes pass the development gate: 2,570 Python tests, six CTests, native
style, Python checks, numerical imports and native doctor. No production changes were needed
during qualification. Private buffer tests and actual native API/lifecycle tests both ran.

Compare packaged pre-optimization native `13e53b5` (same native sources as `7ca3b69`) against
native candidate `43a2824` on the saved three-SCP/two-tissue capture. Three fresh processes per
build, B/A/A/B/B/A order, fixed resolution 160, budget 364,835,430 bytes, BLAS one worker,
profiling off. Capture/loading/export are excluded; mesh preparation/validation/binding are
included. Median generation **234.902 -> 68.585 s (3.425x)**; range 233.060–235.350 versus
68.542–69.276 s. Median OS peak working set **832.590 -> 720.668 MiB (-13.4%)**, peak commit
**860.422 -> 730.773 MiB (-15.1%)**. Native fields/envelope/binding medians respectively:
0.602/203.698/30.645 -> 0.441/59.387/8.733 s. These combined measurements do not isolate each
optimization's contribution. Other applications remained running; sampled start CPU load
4.4–17.3% and available RAM 1.83–6.02 GiB varied, but trial results stayed consistent.

All six runs preserve exact fields, geometry, all native binding arrays and diagnostics.
The unmodified addon produces exactly the same 827,176 vertices, 1,654,392 triangles and
all six source binding arrays. Production coarse-field differences are at most 2.22e-16;
12 small field controls at most 4.44e-16. Cube/gap/contact envelope/binding comparisons are
also exact. The candidate equals the previously visually reviewed mesh; its existing image
was reinspected without claiming a new GUI/render test. No new anatomical-quality guarantee.

A separate profiler report has no truncated events and records fields 0.445 s, envelope
59.607 s and binding 9.027 s. It is excluded from timed medians and does not profile GUI
publication or attribute internal kernel loops. Raw evidence and full method/limitations
are linked from [the task record](tasks/skin-040.md). The maintained
[benchmark](../tools/skin_optimization_benchmark.py) checks exact source-input round trips;
an initial test-adapter gap-unit error was corrected and that run excluded.
Canonical portable rebuilding/qualification and the companion source archive remain pending;
these results do not qualify the older installed executable or complete the 0.4.0 release.

### Whole-body skin comparison — 2026-10-28 (R02, R04; measurement only)

User requested whole-body addon/app comparison after the small forearm result. No production
algorithm, policy or source geometry changed. Capture all 58 SCP and 96 tissue surfaces from
the saved 96-muscle assembly through production providers, retaining settings/collagen and
accepted revisions. Run those identical world-space surfaces through the real Blender 5.0.1
addon worker runtime and standalone native core. This isolates skin computation rather than
mixing it with known skeletal migration differences. Construction paths do not contribute.

At unchanged default resolution 220 and fixed 3,687,319,552-byte budget, the gap logic chooses
0.029121278 fine spacing from 0.145604908 coarse spacing. Three fresh serial runs per engine,
A/B/B/A/A/B, BLAS one worker, profiler off. Median time: Blender **192.395 s**, app **194.414 s**
(app +1.05%). Median OS resident peak: **1.489 / 1.414 GiB**; peak commit **1.602 / 1.440 GiB**.
These include worker-host overhead, not GUI memory. Setup/export/rendering and later topology
or final-skin stages are excluded. App field/scene/envelope/binding medians are
0.743/0.226/121.461/72.200 s. Model-relative precision prevents linear extrapolation from
source count: the full body has about twice the previous forearm output triangles, not 31x.

Exact positions, connectivity and all six common binding arrays agree: 1,691,842 vertices /
3,384,244 triangles. All trials repeat. Coverage/protected gaps pass; zero unbound vertices.
Both outputs share **18 four-face non-manifold edges**, no open boundary edges and visible
banding. Watertight/orientability flags fail; do not equate parity with clean final geometry.
Five independently rendered camera pairs are pixel-identical and were visually inspected,
including actual input context. No extra mirrored muscles were synthesized.

Evidence: `build/skin-040/whole-body-comparison/review.html`, comparison/precision/topology JSON,
per-trial reports and saved arrays. Maintained capture, benchmark and render tools reproduce
this check. See [task record](tasks/skin-040.md) for provenance and scope. No additional
application rebuild or full development gate was needed for tooling/documentation changes;
portable release qualification remains pending.

### Skin audit restoration — 2026-10-28 (0.4.1; R04)

Observed gaps: deformation initialization tetrahedralized final topology directly instead
of the addon's reduced draft envelope; final solver/contact arrays were retained without
Issues; final intersection/reference and anatomy-clearance checks were missing; density
reported requested budgets without achieved counts; FAST weights expired with each
preparation folder. Inherited gap/Auto collagen fields showed inactive authored values.

Authorized restoration: choose the current draft (fresh output for a combined build),
fall back to topology only without a draft, and use Blender Decimate at 64,000 triangles.
The dedicated reference adapter has the addon's zero lower ratio bound, while topology
keeps its existing 1% bound. Include the envelope in explicit reference-job read sets.
Final topology and anatomical reference identities remain untouched by this preparation.

Final diagnostics retain native iterations/Jacobian/extrapolation/contact-motion values,
source intersection witnesses (256, 50-million-pair cap), reference comparison and the
original sampled clearance formula. Native counts classify achieved quads by majority
SCP ownership before mapping exclusive regions; warn only beyond the source 20% threshold.
None of these diagnostics repairs or rejects an otherwise publishable result.

FAST weights now use an atomic checksummed disk product keyed by owned proxy/tetrahedra,
reference positions and handle count. Invalid/unavailable cache computes normally; no
solver settings or equations change. The original native weight validation remains active.
Metadata/paths/native handles are not added to authored document state. Effective settings
are shared with UI, draft reset uses one transaction, and fitting exposes existing moving
region errors and active bone count without changing fitting.

Evidence: the full gate passes 2,598 Python tests and six CTests. The actual addon worker
reduction of the 4.48-million-triangle torso matches the dedicated reference adapter
exactly (64,000 triangles). 33.931 s app / 35.416 s Blender are single-run reduction timings,
not end-to-end claims. Captured addon intersections/contact/clearance and ownership counts
match native output; persistent FAST restart/corruption checks preserve numerical results.
Blender must use the same eight hash partitions for an exact ordering comparison; four
threads produce another valid collapse order. Whole-body reference initialization preserves
topology/vertices/anatomical bindings exactly; identity update has 3.55e-15 maximum roundoff.
The profiler measures 426 ms of additional diagnostics in a 2.091 s update; these are
observations under concurrent checks, not an isolated performance claim. Existing 4,706
crossing pairs remain advisory. Offscreen controls and hidden GPU inspection pass.
All 31 relocated minimal-PATH portable checks pass. Evidence:
`build/skin-041/reference-parity`, and [task record](tasks/release-041.md).

Whole-body FAST weight reuse: cold 113.638 s / new-process warm 17.257 s, 128 handles,
identical positions/diagnostics/prediction hash. A single pair during packaging establishes
reuse, not a controlled speedup estimate. The unchanged BBW iteration-limit messages on
cold computation remain; caching does not strengthen convergence or geometry guarantees.

### Advisory spatial inspection — 2026-10-28 (0.4.2; Q05, G03, A01–A03)

Previously spatial triangle witnesses were tissue-specific; generic dimensions and section
spans, unified preview/confirmed placement explanation and qualified sample containment had
no shared inspection workflow. Production geometry and placement were not defective here.

Added native world bounds/axes, triangle-edge and scale metrics, and U/V contour spans using
the existing plane-intersection implementation. Added batched placement evidence using the
same preview/confirmed meshes, snapping offset and original-material mapping as production.
Added explicit CGAL closed-volume point classification after existing suitability checks,
with up to 512 deterministic source vertices and nearest distances. Invalid/open/nested/
intersecting volumes remain unavailable; samples do not establish full containment or a
minimum separating translation. No automatic repair, inflation, routing, attachment or skin
algorithm changed. Query cancellation follows the existing coordinator and native checkpoints;
bulk CGAL stages are not instantaneously interruptible.

Shared application surface/witness contracts retain assets, frames and revisions. Read-only
jobs freeze inputs at dispatch and reject stale publication. View-local neighborhood filters
leave workspaces and priorities intact; exports freeze the same evidence and section plane.
Stable measurement views reuse projection; existing replacement guards now expose their own
eligibility to both UI and commands, without a new scheduler or status polling loop.

Evidence: sealed-cavity placement agrees with actual confirmed material capture; bindings
and source vertices remain exact. Transformed/mirrored extents, section spans, closed-volume
samples, open/nested rejection, cancellation, stale inputs and frozen-view restoration are
covered in maintained tests. Offscreen QML images show axes/cutaways and placement witnesses.
A production 58-SCP/96-tissue read-only capture preserved the exact document/history: native
measurements 0.23–0.35 ms, section spans 0.18–0.23 ms, placement 0.11–0.20 ms and sampled volume
classification 6.15 ms. Requests took 9–34 ms including orchestration, with unrelated checks
active. These are observations, not controlled benchmarks or interactive-latency evidence.
The task record contains complete qualification and remaining evidence limits.

### Display projection and reachability reuse — 2026-10-28 (0.4.2; R04–R06, recommendation R11)

Previously each accepted result revisited all construction records, rebuilt unchanged picking
transforms and rescanned retained documents. The change journal now selects affected presentation
records; ordinary transform dependencies remain distinct from anatomical evaluation. One
frame-resolution cache serves each projection pass. Picking reuses only currently displayed
transforms, including separate inspection offsets. Frame notifications are coalesced without
advancing picking ahead of displayed geometry. Reachability reuses immutable-document reference
sets, retaining no discarded history and still sweeping newly orphaned resources.

Hidden Ribs-to-3 captures reduced construction visits from 132,498 to 549 with identical
geometry, resolved poses, attachment metadata and oriented connectivity. Serial BAAB trials
reduce median complete update time from 29.472 s to 23.395 s (20.6%). Background load remains
uncontrolled; inclusive stage timings cannot be summed. Evidence and limits are in
[the task record](tasks/display-cache-042.md). No geometry algorithms, scheduling order or
history policy changed.

### Shared cache allocation budgeting — 2026-10-28 (0.4.2; R04, recommendation R09)

Separate cache byte charges repeatedly included the same meshes; the fiber cache thrashed at 64 MiB,
and the two-entry FAST cache discarded expensive preparations. Cache admission now records native
mesh allocation identities and separates fiber-owned operators from shared fields, paths and parent
meshes. One engine-owned 4 GiB estimated-payload budget bounds the union across caches. Fiber/skin
preparations share that allowance (entry caps 256/64); other local caps remain. Aggregate pressure
uses rebuild wall time per retained byte with aging on eviction/hits, following the GreedyDual-Size
principle; this is a shared-allocation adaptation, not a claim of its original optimality bound.
Missing timing uses a conservative minimal priority. All collection/cache work stays outside
numerical algorithms.

FAST disk products use atomic publication and a process-safe writer lock, at most 2 GiB/256 files,
least-recently-used eviction, and safe bypass under lock/filesystem pressure. Active temporary
writes are excluded. These are disposable cache limits, never calculation-admission or history
limits. Recorder inventory now includes fiber preparations, expressions and painting preparations
and retains bounded 65,536-handle coverage; larger inventories remain explicitly incomplete.
Estimates exclude Python/allocator/GPU overhead and are not a process-RAM cap.

The 24-edit workload produces 211 fiber builds/2,411 hits without rebuild churn (previously 2,547
builds/75 hits). The retained deduplicated fiber payload is 105.42 MiB. Matched eight-edit numerical
comparison preserves bindings and canonical oriented topology, with maximum coordinate delta
4.09e-14 m; raw Thumb triangle enumeration remains nondeterministic. Returning to a retained
whole-body FAST preparation takes 0.087 ms instead of a 21.126 s rebuild, with identical
prediction/diagnostic hashes. This improves reuse, not cold solver speed. Final qualification
passes 2,641 Python tests, six native suites, configured style/type/numerical checks and 32
relocated portable checks. Initial failures, successful reruns and limits are recorded in
[the task record](tasks/display-cache-042.md).

Reference: [Cao and Irani,
GreedyDual-Size](https://www.usenix.org/legacy/publications/library/proceedings/usits97/full_papers/cao/cao_html/node8.html).

### Independent cross-project graph adoption — 2026-10-28 (0.4.2; A01–A03, G03, R01–R06)

Previously within-document copies remapped a subset of construction while opening a package
replaced the document and ran its opening policy. Assembly now pins a source snapshot, reads
selected resources, remaps typed authored and accepted metadata, and prepares external-reference
decisions on the existing coordinator. Full material content, not geometry counts, determines
retained-binding compatibility. Explicit Rebind uses the same exterior/current-shape kernels;
untouched support pins remain retained. No geometric equations, solver, tolerance or sampling
changes were introduced.

Two observed integration defects were corrected at shared boundaries. Accepted-output adoption
initially treated copied formulas as new edits and unnecessarily changed clavicle geometry;
publication now declares retained outputs. Selective loading initially omitted the normal
reader's legacy Fiber frame hints, causing shortcut propagation differences; both readers now
use the same restoration. Mapped numerical inputs are checked against accepted read values;
changed inputs reevaluate through existing Live/On Release/Manual policies, while external
formula outputs stay disabled. Missing prerequisites block only dependent outputs and retain
noncurrent source geometry. Reference repair updates owned resource metadata, with no source
file requirement or blanket evaluation.

Production source: 281 MB / 625 objects / 96 tissues. Qualification copied its skeleton and all
96 tissues in two operations with explicit bone mapping; 492 geometry-bearing records matched
before and after Ribs Top Radius→3, Humerus Length, Radius Length and Thumb Radius edits.
The comparison checks coordinates (absolute tolerance 1e-8 m), poses, every tissue stage,
oriented connectivity and normalized retained-binding records. Thumb Boolean face enumeration
can differ while the native geometry fingerprint and oriented connectivity remain equal, as
previously observed in cache qualification. The source SHA256 is unchanged. Maintained entry:
[assembly qualification](../tools/assembly_qualification.py); raw local artifacts/profile:
`build/assembly-042/production/`. Tested branch checkpoint: `3a525e5` plus subsequent lifecycle fixes.

Recorded inventory took about 2.2 s and all-muscle preparation 22.8 s on workers. Import plus
wait took 1.74 s with profiling enabled, so whole-assembly commit is not claimed to meet a
100 ms interaction target. Source/imported shortcut times are not an overhead comparison:
only the destination recorded. Numerical/native, complete suite, offscreen and portable
qualification status is maintained in [the task record](tasks/assembly-042.md).

Publication profiling exposed two redundant immutable graph/index builds. The worker now
retains the validated merged candidate; publication reuses those indexes through the existing
document replacement contract after complete read-set validation. Incomplete candidates remain
editable findings and are never merged. One matched cProfile import fell from 0.936 s to
0.184 s; adoption accounts for 0.070 s and source snapshot disposal for 0.109 s in the latter.
These include profiler costs and are not frame-time or disabled-profiler guarantees.
The separate ownership review also found an inherited mirror-rule identity being confused with
its excluded source bone; relationship mapping and accepted input rewriting now distinguish
those uses. Focused missing/mapped support and formula regressions preserve that distinction.

The final dependency audit found accepted automatic stacking providers were copied as opaque
metadata. They are now declared references with retained final-surface comparison evidence,
including explicit mirror instances. Missing active support blocks plan/final output and
cannot be silently removed by an explicit recalculation. Negative exclusions and disabled
stacking do not introduce unused prerequisites. Equivalent mapping preserves accepted stages;
changed providers invalidate plan/final only, with normal pending-state scheduling and Manual
behavior. Import returns jobs launched during adoption as well as after it. No stacking,
inflation, attachment or correspondence kernel changes. Regression evidence covers source-free
repair, schema roundtrip, unchanged intrinsic results, mirrors and Manual evaluation; final
combined qualification is recorded in the task rather than inferred from those local checks.

## 2026-10-29 — Whole-skeleton candidate review (in progress)

Affected inventory: project graph preparation, attachment capture/propagation, formula
publication, native geometry inspection and viewport staging. Skeleton updates now prepare
an owned multi-object document through the existing coordinator rather than replacing bones
sequentially in the live document. Existing numerical propagation, routing, inflation,
relaxation and stacking kernels are unchanged. Formula evaluation uses existing coherent
property groups; required construction failures block Apply and dependent failures retain
accepted output for explicit review.

An unchanged production Thumb exposed ordered-connectivity differences when its saved
Boolean output was unnecessarily reconstructed. Candidate reuse now checks saved input
provenance and remapped numerical definitions before retaining that output. Equal counts do
not establish correspondence. Geometry comparisons use native, deterministic bidirectional
vertex-to-surface samples (at most 512 per side), explicitly not a Hausdorff bound; material
displacement is reported separately and only for verified canonical correspondence.
Explicit anchor corrections use existing current-shape editing/capture, expressed in the
replacement bone's old frame before ordinary propagation. No attachment target/role is
silently changed. Paired review scenes retain staged native resources and share a publication
barrier, camera and zoom; mirrored instances reuse source resources.

Focused evidence: changed-topology Anchor review, corrected placement under a translated
bone, role-change rejection and distance/correspondence tests pass. The populated review
window renders actual before/after geometry into a hidden GPU texture without QML warnings.
Full assembly edits, lifecycle, complete gate and portable qualification remain pending;
this entry does not claim release acceptance.

Qualification follow-up: unchanged and Humerus-length replacement of the 96-muscle assembly
matches the ordinary-evaluation reference at 1e-8 m, including retained Fiber bindings.
Subsequent Ribs Top Radius, Humerus Length, Radius Length and Thumb Radius trials match.
Reordered same-count Tibia correctly requires Rebind; only its enumeration and explicitly
reviewed binding records change, while dependent paths/tissue arrays remain equal. Apply
matches the prepared geometry. Inspection is 1.4–1.8 s, preparation 8.0–9.8 s and adoption
0.109–0.112 s in the recorded run; peak working set reaches about 1.93 GiB. Three running
full-scene cancellations finish in 0.088–0.100 s, without live-document edits.

Actual GPU review exposed a separate 37–39 s UI installation pause. Large nested QVariant
report reads were repeated by ordinary QML bindings. The desktop now transfers one compact,
cached JSON review snapshot into ordinary JavaScript data, with separate small status and
selection notifications. Paired RenderModels still stage accepted handles; no anatomy
algorithm changes. A subsequent profiled installation takes about 0.57 s (hidden-render
iteration maximum 0.72 s / p95 41 ms). These timings include profiling and GPU readback and
do not establish physical presentation latency or a disabled-profiler responsiveness guarantee.
Raw reports/captures: `build/skeleton-update-042/{production,gui}`; maintained qualification
tools and the task record identify final gate/portable outcomes.

## 2026-10-29 — Persistent reconstruction contexts (0.4.2; R01–R06, Q05, A01–A03)

Before this change, a project had one editable history and transient replacement candidates;
retaining alternatives required independent project copies. The new context boundary retains
non-recursive authored/result snapshots and scoped editing services within the same Session.
Coordinator reservations, dispatch, callbacks and publication identify their editing context;
one executor, admission policy and inline budget remain shared. Inactive alternatives pause
authored jobs. Save/autosave projects committed context state; snapshot/history/job/view
leases retain shared immutable resources and prune unreferenced runtime contexts.

Promotion and explicit support refresh reuse production candidate evaluation, native material
correspondence and attachment capture. Three-way reconciliation preserves unrelated accepted
edits and requires conflict choices. Prepared output is adopted once, not recalculated during
Apply. No routing, fiber propagation, inflation, relaxation, crop, stacking or skin objective
changed. Read-only formula targets borrowed during refresh have explicit retained-output
authority and complete accepted target reads, distinct from newly evaluated formula output.
This fixed a full-assembly refresh failure without granting ordinary edits access to supports.

Comparison consumes accepted, immutable imported and variant stages. Native queries provide
geometric distance and mesh sections; material displacement additionally verifies construction
lineage and canonical material domains. Region availability retains source identities/assets
and a material-domain signature. Equal counts/connectivity cannot silently transfer a patch
onto unrelated replacement construction. Batched native cached-bound transforms and region
outlines replace repeated desktop per-face calls. Fiber-stage presentation follows required
construction, excluding external support-bone guide curves found during visual qualification.

The 59-SCP/96-muscle SCM trial verifies exact preview/commit geometry and retained bindings,
Undo, save/reopen, support refresh and subsequent Ribs Top Radius=3 equivalence against an
accepted-only control run. Initial create/edit/prepare/Apply: 0.105/0.346/1.152/0.0067s;
refresh: 1.660s; repeated prepare/Apply: 1.003/0.0072s. Peak working set about3.04GB initially
and4.20GB with retained alternatives/checkpoints. These single profiled trials are not a
statistical performance comparison. Existing numerical algorithms remain authoritative.
See [workflow/evidence](reconstruction_042.md) and [recovery record](tasks/reconstruction-042.md)
for gate, hidden-render and portable status. Queue ownership/review decisions never execute
or approve numerical anatomy automatically.

Qualification also exposed an asynchronous project-adoption cache bug: the accepted context
name remained empty while its change journal was replaced. Desktop scene and Issues caches
now track journal identity, so a newly opened document cannot reuse old Hook/lattice rows.
The original primitive workshop opens without warnings after the correction. Profiler task,
command and boundary events carry editing-context identity; recording boundaries enumerate
active jobs across contexts, rather than only the visible variant. Neither change alters
calculation scheduling or accepted geometry.


## 2026-10-29 — Shared mirror attachment inspection (G09)

The live-mirror migration of the 96-muscle assembly exposed 182 false relationship
mismatches. Previously inspection resolved the same material binding on a shared central
bone twice, reflected one frame and compared it to the original-side frame. This tests
whether the original anchor lies on the reflection plane, not whether the mirrored
attachment is valid. No independent opposite-side anchor exists in these records.

The user requested the addon's behavior. Inspection of
`core/visualization/vcp_mirror_runtime.py` (`_copy_fiber_instance`,
`_copy_mirror_transform`) and `core/scp_runtime/mirror_scene.py` confirms bone-attached
fibers and SCPs reflect evaluated source geometry without recapturing central-bone anchors.
The addon's separate muscle-backed instance evaluation is deliberately not transplanted:
the confirmed standalone contract requires strict source reflection for all tissue stages.

Shared attachment inspection now describes source reflection explicitly and marks surface
contact as not checked. It does not run the invalid same-anchor comparison, introduce
another binding, or claim that asymmetric supports necessarily touch the reflected output.
Non-shared counterpart/plane checks, source attachment algorithms, offsets and exact
reflected geometry remain unchanged. The correction belongs in the shared application
inspection policy used by both API and automatic Issues; no new numerical algorithm.

Baseline: `29261706`. Regression evidence covers shared-anchor inspection, retained bindings
through plane edits/save/reopen, and missing counterparts. Full-assembly source geometry,
attachments, shortcut updates and packaged qualification are recorded in the
[task record](tasks/assembly-live-mirroring.md). Local numerical and rendered evidence lives
under ignored `build/assembly-live-mirroring`; it is not part of the source archive.


## 2026-10-29 — Authoring inspection boundaries (0.4.3 qualified)

Baseline `31e9138f`. Desktop-only resolved component preparation moves into shared
application read buffers, preserving current Fiber editing and native transformations.
API pages slice these retained buffers instead of rebuilding or serializing entire meshes.
Existing candidate resources gain independent snapshot leases; numerical inspection and
optional isolated rendering do not apply a candidate or start anatomy calculations.
Canonical polygon and triangle buffers are preserved by native restoration. No attachment,
propagation, routing, inflation or stacking calculation changes.

The development renderer previously always loaded build/dev while headless geometry could
use a qualified alternative DLL. This produced a blank scene despite nonempty canonical
arrays. The unbundled renderer now respects AF_NATIVE_BUILD, consistent with packaging and
qualification tools; bundled runtime selection remains unchanged. A repeat hidden render
shows the candidate geometry. Production profiling, paired desktop/export rendering,
development and relocated-package checks pass; see
[the recovery record](tasks/authoring-fixes-043.md) for measurements and evidence limits.

Production qualification also exposed a pre-existing preview validity error: formulas and
drivers were rejected as missing scene objects despite identical captured revisions. The
shared preview check now uses the existing revision resolver for every dependency-port kind,
retaining missing-input and revision-change rejection. The 96-muscle SCM inflation preview
and a driver-edit staleness regression pass. This changes candidate eligibility, not numerical
evaluation or accepted output. Inspection leases are attributed by the existing recording-only
resource inventory; no additional polling is introduced.

## 2026-10-30 — Shared stroke lifecycle (T09, R01/R02/R06)

Previously tissue inspection owned read-only paint jobs while a Qt timer/controller
owned sample accumulation, release and commit polling. Collagen reused that tissue
inspection state. Headless clients manually paired preview and commit.

Painting now has context-owned application state and explicit tissue-weight/collagen
consumer adapters. The existing coordinator batches interactive previews at 60 ms and
owns finalization. Finish reuses an exactly matching ready candidate or computes the
final sequence, then applies one ordinary transaction. Saves block new input but allow
already-admitted publishing writers to complete. Superseded payloads are retired;
viewport resources retain independent leases. No-op strokes create no authored revision.

Screen-space distance to the stroke polyline, maximum coverage, falloff, scalar
interpolation, visible/through behavior, material mapping and native caches are unchanged.
No resampling, smoothing, new numerical fallback or worker pool was added. The runtime
boundary changed so desktop and authoring can share the same behavior. Legacy commands
and frozen inspection image export delegate to this state.

Focused parity, lifecycle, save and desktop model tests pass. Serial ABBA comparisons
against production `713d963e` produce identical scalar arrays in all 36 dense/96-muscle
preview conditions. Profiled peak unique geometry ownership is unchanged. Investigation
removed duplicate field validation; upfront baseline capture adds a small request cost,
while native calculation counts/results stay unchanged. Warm wall timings do not establish
a speedup. See [measured evidence](painting_system.md#qualification-evidence) for timings,
variance, profiler costs, resource limits and fixture provenance. The
[task record](tasks/painting-system-step1.md) tracks full gate and portable qualification.


### 2026-10-30 — Shared application lifecycle and typed desktop interfaces

Execution boundaries only: feature command tables replace central string-prefix routing and
per-call dictionaries. One executor retains existing guards, transaction ownership, comparison
journals and profiling. Context participants now own service reactions and teardown; desktop
models own project/selection/viewport state behind per-engine typed QML composition. No geometry,
attachment, native painting, skin or tissue algorithms change, and no additional worker pool or
scheduling policy is introduced. Baseline: `db492517`; checkpoints: `004f33ed`, `eef41faf`,
`46f46d74`. Registry/lifecycle and isolated-engine regression tests exercise preserved contracts.
Full qualification and performance evidence: [recovery record](tasks/application-boundaries.md).

## 2026-11-27 — Automatic skin targets and AVBD prefix reuse

Baseline: `277af232`. The previous main branch exposed explicit construction and compatible
final deformation without an exclusive requested target. The imported AVBD boundary came from
`b3b92969` plus the separately maintained runtime worktree's working files; its full numerical
environment cannot be reconstructed from that revision alone.

The skin-domain planner now assesses typed prerequisites, waits for committed upstream output,
and requests the necessary producer through the existing coordinator. Final deformation preserves
Draft/topology when compatible; declared incompatibility permits reconstruction. Failure alone
does not. Pending configuration is separated from last-applied immutable configuration, and
builder policies own source dependencies. FIELD collagen/gap behavior and native solver math
are unchanged. Main accepted anatomy, history, read-revision guards, reservations and resource
ownership remain authoritative. Automatic Draft intentionally becomes non-user-cancelable.

AVBD previously restarted its application run without retained application checkpoints. The owned
adapter now captures complete parent-first SCP prefixes and the complete combined VCP prefix,
including warm material, contacts, obstacles and geometry. It rejects incompatible prefix hashes
and replays the affected suffix. Ordinary files omit checkpoints; extended files keep durable
checkpoints. Worker inputs and temporary paths are owned; checkpoint bytes have independent
checksums and document/history references. A subprocess isolates the configured numerical runtime
from desktop Qt. No experimental solver was copied into the application or substituted for FIELD.

Evidence: three-SCP resumed/fresh output has identical connectivity and coordinates within
1e-10. A 27-SCP fixture with a VCP completed. The initial second-VCP append comparison exposed
missing regional material: connectivity matched, positions differed by up to 0.053. Retaining
validated geometry, regional labels/corners and rest geometry corrected that omission; protocol 3
invalidates older bundles. Corrected append took 12.83 s versus 18.10 s to replay both VCPs from
the same accepted skeleton, with identical connectivity and coordinates within 1e-10. These are
single local trials, not a whole-application speed claim or a whole-body anatomical qualification.

Automated protocol/storage tests cover prefix changes, partial failures, checksum/path validation
and undo. Qt acceptance exercises production FIELD resolution 220, Final/Draft handoff, retained
topology, pending settings, unavailable AVBD/Retry and extended reopening. Hidden GPU captures
show the saved Draft and Final surfaces; the low-cost topology fixture does not establish whole-body
surface quality. Raw captures and timing reports are local-only. The full gate and portable
qualification remain tracked in [the task record](tasks/skin-pipeline.md).

## CH-098 — Camera invalidation, owned preparation and CPU admission (2026-11-27)

Baseline: `60b64ec4`. Camera saves previously scheduled mirror checks, invalidated scene
caches and repeated skin readiness traversal. Semantic workspace deltas, anatomical mirror
inputs, camera-independent cache keys and shared readiness caching remove those paths.
Pose-aware mirror publication validation also rejects late results after geometry edits.

Inspection resource validation/source preparation and captured skin intent/read-revision
assembly now use owned worker payloads. Current-state validation, undo/resource publication
and Qt mutation remain on the session owner. A desktop 2 ms completion admission window
defers later results and rotates contexts; it does not preempt atomic publication. Shutdown
drains cancelled completions without that budget.

The fixed two-worker default becomes a CPU-aware pool capped at four, with one logical CPU
of admission headroom. Per-job native teams and memory estimates still govern concurrency;
Final deformation now reserves its four-thread quality kernel. Native algorithms, global
OpenMP configuration and external runtime thread limits are unchanged. Isolated fitting
retains its existing reserved-worker executor rather than creating a nested pool.

The final audit also found that AVBD inherited FIELD's four-thread Draft claim despite
launching an independently threaded external runtime. DraftBuilder now owns its CPU claim:
four for FIELD and exclusive admission for AVBD. Workload metadata follows the job's captured
builder configuration, independently of pending UI selection. This avoids oversubscription
without changing the external solver's numerical or runtime settings.

Measured on a Ryzen 9 7900X3D: the same 256-cube event-loop probe changed from seven camera
jobs to zero and final maximum ticks from 162.29 to 2.12 ms. Four resolution-220 fields took
4.66/2.64/1.71 s with one/two/four workers, using 3.02/5.73/11.00 effective cores. The actual
rendered probe under four jobs had camera callbacks below 1.86 ms but frame gaps up to
78.30 ms: no claim of 60 FPS or whole-body performance. More worker threads cannot remove
Python GIL contention, atomic publication cost or rendering bottlenecks.

Rejected alternatives: globally parallelizing pinned kernels, blindly creating a worker for
every logical CPU, moving Qt/session mutation off-owner, and dropping validation to meet a
timer budget. Remaining synchronous candidates, full job inventory, evidence limits and
official threading references: [audit](main_thread_cpu_audit.md). Qualification and recovery:
[task record](tasks/viewport-worker-responsiveness.md).

Full regression testing exposed two subscription-contract failures caused by suppressing
notifications along with cache invalidation. The application now retains all notifications;
SkinPanel filters unchanged eligibility before emitting QML signals. An intermediate rendered
probe demonstrated why that presentation filter matters: forwarding every notification pushed
camera callbacks above 25 ms despite cached geometry. Final callbacks returned below 1.86 ms;
the existing lifecycle contracts and a new unchanged-panel regression pass.

## CH-099 — Contiguous anatomy tree presentation (2026-11-27)

The outliner previously filtered breadth-first scene rows, so expanded children followed
their parent's siblings. SceneProjection now derives an iterative depth-first presentation
from the authored anatomy registry and visible parent links. Sibling order is retained;
parents outside the anatomy panel leave tissues as visible roots. The pass takes linear
time and space in the anatomy row count. It leaves document storage, breadth-first index,
render order and geometry evaluation unchanged. Changing the shared index order was
rejected because the defect belongs to presentation. Controller regressions cover nested
order, reparent/undo, selection, controls and tissues; native-window acceptance covers
collapse/reopen and search. No new performance speedup is claimed. See the
[qualification and delivery record](tasks/anatomy-tree-order.md).

## CH-100 — Self-contained packaged AVBD execution (2026-11-27)

Portable 0.4.3 shipped only the checkpoint adapter and failed before generation unless a
developer supplied an external runtime checkout. Packaging now owns a private CPython
image, wheel dependency closure, qualified Python orchestration and native solvers.
The existing native subprocess boundary, job-owned files, solver algorithms, admission,
checkpoint collection and acceptance rules remain unchanged. Source development retains
its explicit override; packaged discovery requires its own complete runtime.

Relative isolated interpreter paths and private/system subprocess PATH remove developer
environment coupling. Runtime manifests fingerprint all copied inputs, so relocation
preserves checkpoint compatibility and changes to dependencies invalidate prefixes.
External-checkout checkpoints rebuild conservatively; accepted saved surfaces remain.
Copying an editable venv was rejected because its launcher and paths are not portable;
compiling a second worker would unnecessarily alter dynamic imports/subprocess entry points.
Release evidence (final `59adb7a4`, baseline `ec2f786b`): the relocated executable generated SCP,
limb and VCP cases with a minimal PATH, retained/reused checkpoints and completed fixed-topology
Final updates. Normal canonical launch plus UI builder selection produced visible, accepted
AVBD skin with 690 finite vertices and 1,376 triangles. Bundle file hashes stayed unchanged
after generation and imported numerical modules resolved exclusively inside the image.
The compiled application rejects an incomplete private image even when build metadata is
missing; it retains the accepted Draft and never falls back to a developer checkout.
Full package/GUI qualification and limitations are tracked in the
[delivery record](tasks/bundled-avbd-runtime.md). No speedup or broader GPU compatibility is claimed.

## CH-101 — Authored initial AVBD root density (2026-11-27)

The native root mesher already accepted a target vertex count, but its orchestration fixed
that input at 402. The AVBD builder now owns a saved `root_vertices` value, captured with
the job and included in the ordered checkpoint identity. An application-owned initial
stage specializes root seed preparation; later Follow/Limb/Region and VCP stages delegate
to the qualified runtime unchanged. Both ordinary and feature-preserving root remeshing
use the same target. Default 402, geometric admission and accepted-result retention remain.
This parameter controls initial edge-length sampling, not an exact mesh size or future cap.
Higher-target cube trials exposed that the existing feature-preserving retry skipped native
clearance-only rejections (no outside or crossing faces). Root orchestration now retries
those explicit hull-admission failures too; self-intersections, degeneracy and unrelated
tool errors still fail, and the retry must pass the same native clearance/admission checks.
Converting it into quad budgets or a silently inferred triangle count was rejected because
those are separate quantities. Editing the independent runtime checkout or using an ambient
environment override was avoided. UI controls now separate Draft initialization from the
document/subtree topology allocation. Evidence and limits: [task record](tasks/skin-count-controls.md).

## CH-102 — Full-active AVBD contact execution (2026-11-28)

The large-mesh contact path previously lost cached GPU refresh when a packed 64-bit key
could not hold all four vertex IDs. Two stable 64-bit radix passes now preserve the full
canonical tuple order, including duplicate contacts, without staging contact records on
the host for each refresh. Candidate capacity prefers eight entries per contact instead
of four and is bounded by the existing shared workspace estimate and 2 GiB ownership
limit. Explicit contact-cache requests that cannot fit still fail. Both sorting and
allocation are linear in the number of contact/candidate entries for fixed key width.

Adaptive initialization remains 0.03 for root construction. Later local SCP additions
start at the measured 0.0065 through a typed radius setting. Existing motion guards,
adaptive updates, convergence, geometric acceptance, contact transfer and fixed 0.012
muscle clearance behavior remain. The smaller search start changes the solve trajectory;
it is not claimed byte-equivalent to the original 0.03 trajectory. GPU sorting/buffer
changes at the same radius reproduce positions, faces, velocities and contacts exactly
on Fibula, Radius and finger inputs. The measured prototype reduced the matched Fibula
solve from 165.62 s to 4.18 s; release replay passed geometry and guard checks in 4.78 s
during concurrent development checks. Complete-document qualification is recorded below.

Vertex elimination, dynamic sleeping and inherited sleeping were rejected after combined
tests showed no net speed gain. No activity masks are introduced. The application still
owns checkpoint lifecycle and validates every required stage; runtime content identities
invalidate incompatible old prefixes. The [release record](tasks/avbd-contact-release.md)
retains the exact source delta, evidence and remaining qualification limits.

The first full packaged model accepted all 58 SCP stages (1,236.24 s) but the first VCP
requiring deformation exposed the unbatched path's separate 32,768-vertex guard. Key-policy
initialization now precedes storage selection, so both paths use the same full tuple order
when compact keys cannot represent the mesh. Signed 32-bit vertex-ID validation remains.
The exact failed VCP fixture completes 63 frames in 12.80 s and passes its native geometric
audit; its fixed radius, existing regional boundary conditions and acceptance rules remain.
Subsequent complete-model qualification is recorded below.

The second full packaged attempt accepted all 58 bones and 190 muscle instances, then
exposed a separate input-reader limit at the deltoid: 70 nearby collider meshes were
rejected by a historical 64-mesh cap. Colliders include previously accepted muscles as
well as bones. Count validation now bounds the declared count against actual file bytes
using the smallest allowed mesh record, retaining positive counts and all existing
per-mesh dimension, finite-coordinate, index and truncation checks. The spatial audit
uses the shared validator and checks combined signed 32-bit index bounds before merging.
This changes input admission, not numerical settings or geometric acceptance. Tests cover
64/65/70/323 meshes and malformed input. The previously accepted large-muscle fixture
remains byte-identical for positions, triangles, velocity and contacts; the 70-collider
fixture now reaches solving but needs the existing fill fallback to pass clearance.
All affected workers compile, including an optional diagnostic feature-guard correction
needed by the legacy containment configuration. The complete native continuation accepts
all 265 muscles: 159 already clear, 63 movement and 43 local fill. Its final mesh contains
103,059 vertices and 206,114 triangles. The fresh packaged run also completed all 58 bones
and 265 muscles, saved the exact same final surface and passed archive/checkpoint validation.
It took 6,189.08 s end to end (1,010.73 s bones; 5,043.03 s muscle stages); early contention
makes this qualification timing, not an isolated speedup benchmark. All 58 bone checkpoints
and all 190 common prior muscle stages match byte for byte. No elimination was introduced.
The saved accepted draft is ready and non-stale. An inherited Ischium pending dependency
still blocks automatic-update readiness; this is recorded separately rather than erased.
The general AVBD quality-panel checks remain unavailable, and the fiber-collision advisory
reports duplicate issue identities. Do not infer a globally clean project from native
solver admission or hide those separate limits. See the release record for GUI and delivery.

Normal GUI reopening confirms the accepted saved mesh is displayed without regeneration.
Visual comparison exposes pronounced torso bulging and long foot extensions; tight anatomical
fit is not qualified by the successful stage audits. These shape defects remain explicitly
unresolved in this performance release. Original authored anatomy and the source file remain
unchanged; the result is delivered as a separate extended project.

## CH-103 — MMP destination stopping for guide curves (2026-12-03)

- **Inventory:** C08; version 0.4.5, exact point-to-point guided paths and history retraces.
- **Observed cause:** `guided_geodesic.cpp::solve` supplied a destination list together
  with an infinite distance floor. The vendored MMP implementation checks the floor first,
  so its destination-coverage condition never ran and each segment traversed the component.
- **Change:** pass zero to enable that existing condition. Keep MMP, face-interior
  endpoints, original mesh topology, supporting triangles, equal-length history preference,
  disconnected-input diagnostics and the shared evaluation/publication lifecycle. Section
  footpoint/window and full-field consumers have different contracts and are unchanged.
- **Evidence:** on the user's closed layer-0 surface (13,009 vertices, 26,014 triangles),
  48 deterministic pairs repeated five times improved from 267.356 ms to 41.376 ms median.
  Short-query medians improved from 265.058 ms to 0.625 ms; very long queries improve only
  from 267.640 ms to 224.455 ms. All 240 path coordinate arrays match the shipped references
  exactly; all 30,240 supporting spans pass triangle containment. The planar near/far
  regression fails on the old DLL and passes on the correction. Four native tests pass;
  18 relevant Python tests pass, with nine additional failures reproduced on both DLLs.
- **Packaged checks:** relocated native loading, four guide curves, persistence/reopen and
  normal desktop startup pass. The original project remains unchanged. The full development
  gate stops at 374 unrelated lint findings; this is not a globally clean-suite claim.
- **Alternatives and limits:** FlipOut can be faster but is locally shortest and changed
  routes in the comparison. The tested VTP reference offers distance fields without the
  required traceback API. Neither replacement is necessary for this defect. Work approaching
  the guide's diameter still visits most of the component, and these measurements cover one
  mesh/machine, not a universal speed guarantee. The public
  [Kirsanov/libigl implementation](https://github.com/libigl/libigl/blob/main/include/igl/exact_geodesic.cpp)
  confirms the distance-floor ordering; the vendored code determines this build's behavior.

See [the correction and release evidence](tasks/mmp-target-stop-045.md) for reproducibility,
baseline failures, packaging scope and delivery status.

## CH-104 — Graph SCP skinning follows each point's anchor; handles slide (2026-12-08)

- **Inventory:** graph SCP editor (0.5.0, [specification](specification_050.md) §5.2 and §6.2),
  `native/src/bone_skin_deform.cpp` and `native/src/bone_graph_slide.cpp`.
- **Observed problem:** in Shape, a control moved far from its rest place left the surface
  behind and could end up outside it. The prototype behaves the same: the port was exact for
  lone moves. Skinning blended each sample's *shift* with Gaussian weights, so a point between
  a moved control and still ones moved only a weighted fraction of its anchor's shift.
- **Change (skinning):** a point keeps its offset from its own anchor (the branch point at its
  anchor arc), turned and scaled by the blended sample frames, and moves exactly with the
  anchor's Hermite-interpolated displacement: x′ = a′ + Σ wₖ · carryₖ(x − a). Rest
  reproduction, weights, frames and the Hermite slopes are unchanged.
- **Change (Graph stage):** 0.5.0's free rest moves are replaced by slides: a handle moves only
  along its branch, stored on raw graph edges; junctions and ends stay. File version 2.
- **Evidence:** lone moves along node-frame axes by 20% of the diagonal on six inventory bones
  (1,500-face surface): nodes ending outside fell from 58–81% to 40–62%, and the mean gap
  roughly halved. A capsule handle moved twice its radius stays inside with its section
  following by more than 85%.
- **Alternatives and limits:** anchor shift without the frame carry overshot; anchoring to keys
  left scapula control 13 moving no surface; blending other branches' anchors gave no benefit.
  Coarse surfaces still tent under extreme moves, and controls with no surface within 3σ move
  nothing. See [the task record](tasks/graph-driven-scps.md), items 18 and 19.

# Multiple guide attachment frames (0.4.6 follow-up)

New guide captures retain one frame per contributing physical SCP instead of choosing
one nearest contributor. The shared CPU/CUDA service combines fixed-reference point
displacements by vector addition using deterministic segmented sums. Canonical guide
topology, strict whole-shell validation, history/publication and old schema-1 bindings
are preserved. New definitions use schema 2 and the numerical interface uses ABI 2.

Nearby indexed-bone-vertex frames with distance falloff were tested separately. They
clear the original and mirrored Toe on the saved fixture through +10% X scale when
added to the original single-bone bindings. Combined with all contributor bindings,
neighboring Tarsal_Front/Ring_Toe conflicts remain. Neither containment nor performance
is inferred from successful arithmetic; the experimental policy stays outside default
capture. See [the experiment and integration record](tasks/multiple-guide-attachments.md).

## Weighted and bone-independent guide capture experiments

The next comparison retains the same numerical executor and fixed-reference sum.
Distance-weighted contributor frames reduce neighboring Toe defects but diminish
the moving Sternum's influence relative to nearer stationary ribs. A separate
capture with one globally closest surface point and nearby vertices from any SCP
passes both whole-skeleton Toe audits through +10% X scale at radius 0.09 and linear
falloff. Sternum penetrations persist; broader radii introduce new penetrations and
self-intersections. All 66 CPU/CUDA replays agree bitwise, with reversal error below
1e-10. No app policy or acceptance rule changed. The [full experiment record](tasks/weighted-guide-attachment-experiments.md)
contains formulas, exhaustive capture checks, failure cases and reproducible inputs.

## Face-center guide attachment experiment

Replacing nearby bone-vertex anchors with triangle centroids was compared at the
same four radii and two distance falloffs, preserving closest-point primary frames
and the unnormalized displacement sum. The best face setting, radius 0.09 with
linear falloff, leaves more Sternum defects and develops original-Toe penetration
at +10% X scale. Over the common scale sweep it has 40 per-case crossed triangles
versus 26 for the vertex control. The 36 CPU/CUDA replay candidates agree bitwise;
the recaptured vertex control and its ten mesh outputs match the preceding study.
No application capture policy changed. See the [face-center experiment record](tasks/face-center-guide-attachment-experiments.md)
for full failure counts, coverage differences, density limits and reproduction.

## Combined vertex and face-center guide attachment experiment

The two retained capture families were combined with their shared primary frame
included once. Radius 0.09 with squared distance falloff matches the linear
vertex-only winner's whole-skeleton audit results through +10% Toe scale, but uses
27,783 frames instead of 17,659. Linear combined falloff introduces original-Toe
penetration at +5% and +10%; neither variant improves the Sternum defect. All 52
CPU/CUDA replay candidates agree bitwise. Independent coordinate sums confirm that
the primary contribution is not duplicated, and all twenty control meshes match
prior outputs. App defaults remain unchanged. See the [combined experiment record](tasks/combined-guide-attachment-experiments.md).

## 0.4.6 retained attachment corrections

The ABI 4 runtime restores material charts for fixed-index SCP edits. Weighted
guides now resolve displacements in the shared rigid frame. The application also
handles a source emerging from inside another source using the same canonical
mesh and a complete enclosure audit on each candidate. The
[regression record](tasks/attachment-regression-fixes-046.md) describes the
numerical rules, migration path, reproduction cases and limits.

### Bone penetration margin during guide updates

The edited-guide audit now allows up to 0.01 model units of exterior bone
penetration. It certifies whole bone triangles and applies the same tolerance
to bone checks on displaced outer guides. The [audit and timing report](tasks/guide-penetration-margin-046.md)
records layer-0 publication, full application settlement and rejected edits independently.

### Layer-0 guide offsets under source scale

A new skeletal guide captures one closest surface point on every physical SCP
listed by its incident faces. Each pair contributes its full displacement once.
The previous default applied distance weights and added nearby indexed vertices.
On the Sternum those weights reduced the influence of the moving bone at two
guide vertices near stationary ribs. The new definition stores the capture pose
of every source and selects the source-affine offset operation.

The numerical pair resolves the current indexed triangle in capture coordinates.
It adds the rotated, captured anchor-to-point offset there and maps the complete
point through the source's relative affine pose. This carries anisotropic object
scale through the offset exactly once. A local mesh edit can still move the anchor
and rotate its frame. The ordinary reduction sums the displacements relative to
the immutable guide, with common rigid motion applied once. The pair descriptor
selects the operation on CPU and CUDA. SCP child placement and shortcut anchors
continue to select rigid offsets.

New builds store guide attachment schema 3. Existing schema 1 and 2 definitions
keep their captured frames, weights and offset rules through edit and reopen.
Explicitly building the skeletal guide replaces its definition. The whole-guide
audit still determines publication. Full contributions can move a shared patch
across a neighboring bone, even when the edited bone remains enclosed.

On the retained 58-SCP fixture the new capture produced 17,310 pairs for
12,199 guide vertices. Source-app property edits on CPU and CUDA matched the
independent unweighted, offset-scaled experiment within 3.8 × 10⁻¹³ model units
per coordinate. Layer 0 accepted Sternum +1% X scale and both Little_Toe edits
(+1% and +10%). It rejected Sternum +10%, where the experimental shell crossed
the spine and intersected itself. The toe acceptances use the existing 0.01
model-unit margin and can include intersections with neighboring foot bones.

### Capture-time visibility of guide contributors

Layer-zero construction collects the physical SCPs named by each vertex's incident
triangles and captures one closest-point frame per candidate. It keeps each frame
whose open segment from guide vertex to anchor clears the guide and every other
physical SCP. The query skips guide triangles incident to the vertex, the target
SCP instance, and intersections within `1e-8` of either endpoint as a fraction
of segment length. Physical instances outside the candidate set still screen frames.
If all candidates are blocked, the closest candidate survives. Stable physical
source order breaks exact distance ties.

The definition stores only the selected rows with unit weight. Source edits resolve
those rows through the existing CPU or CUDA attachment calculation. Projects with
saved definitions adopt the selection rule on the next skeletal guide rebuild.

On the 58-SCP fixture, capture retained 14,824 of 17,310 frames for all 12,199
guide vertices. The closest-frame fallback preserved coverage at 550 vertices.
An independent VTK segment test selected the same vertex–SCP pairs. At +10% X
scale the source app produced six crossed sternum faces and zero crossed spine
faces for the sternum edit. The little-toe edit produced six crossed original
front-tarsal faces and five mirrored ones. Layer zero rejected the sternum update
and accepted the toe update under its existing audit. Motion-direction and
contact-dependent contributor changes belong to the separate edit-time experiment.

### Graph SCP bone reduction in Prepare and Shape

The former budgets of 9,000 working faces and 1,500 surface faces gave small bones
little or no reduction. Each stage now defaults to retaining 15% of its input
triangles. Prepare uses the repaired connected piece and Shape uses the working mesh.
A closed triangular mesh loses two faces per edge collapse. Limiting the number of
collapses keeps at least 300 vertices, or all vertices on smaller inputs. The
relative mode compensates for truncation of the native decimator's single-precision
ratio. Saved absolute budgets continue to use their original rounding.

Across 205 BodyParts3D pieces, both stages met the floor and produced closed
surfaces. The right femur went from 6,497 vertices to 977 and then 300. The 22
inputs below the floor retained every vertex. This check measures topology and
counts. It does not quantify loss of anatomical detail.


### Guide-0 CUDA contact cache selection

The worker previously reserved 2,097,152 contact records for ordinary bone routes
and 2,800,000 for region routes. A BodyParts3D run exhausted its workspace after
191 of 205 contributors. Automatic mode clears that reservation before each worker
launch, allowing the native planner to fit the cache to the available workspace.
The 3,000,000-record streaming page, contact equations, owned-memory cap and
geometric acceptance checks retain their existing behavior.

Preferences > Skeletal guide > CUDA contact cache defaults to Automatic. Custom
capacity accepts 1,024 through 4,194,304 contact records. The authoring command
`guide.layer.build` with `layer="root"` inherits the saved preference. It accepts
`contact_cache_slots=0` for automatic sizing or a valid integer capacity for
that build and its retries. Preference and per-build overrides affect execution
only. Existing compatible enclosure checkpoints remain reusable.

When a stored graph has coincident samples, its zero tangent supplies no rest
orientation for a joint. The control uses the SCP's local coordinate axes at that
sample and still applies its native skinning rotation. This avoids a division by
zero when graph bones such as the axis or fifth lumbar vertebra acquire children.

## CH-105 — Direct enclosure for translated graph SCP controls (0.5.2, 2026-12-12)

CH-104 moved each point with its branch anchor. On the reduced bundled capsule,
no anchor lies between the neighbors of control 5. Moving it two units along +Y
put it 0.98334 units outside, beyond every vertex, even without self-intersections.

The [shared surface binding](../src/anthroforge/application/graph_shape.py) now
supplies triangles to the native evaluator for preview, commit, reopened files,
asset baking and document evaluation. Point-only bindings keep CH-104. Control
values, graph frames, rest data, file format, indexed dependents and undo stay intact.
Existing saved translations can therefore evaluate to a different surface.

For a single translation, project the point prediction onto the drag axis. This
fixes every triangle's perpendicular projection. An axial hit moves by a barycentric
average of its three corner shifts. For a control traveling t and a signed hit gap g,
bound that average below by t − 0.8g on outward crossings ahead and above by t − 0.8g
on inward crossings behind. These bounds preserve positive contributions to winding.
Spread the strongest lower bound over rest edges within 10% of the working diagonal.
Clamp shifts and redistribute conflicting deficits once to unopposed corners.

The endpoint check uses oriented ray counts with a solid-angle sum on ambiguous
rays and a distance tolerance of 10⁻¹⁰ times the rest diagonal. See the
[winding number convention](https://igl.ethz.ch/projects/winding-number/).
Combined poses retain the frame prediction plus the dominant control's weighted
correction described below. Extend the result toward each remaining escaped target
in control order from its interior rest point or the nearest verified control.
Check every protected target after each extension. Pure rotations, section edits
and rest evaluations without translation retain their existing behavior.

The capsule now has 0.14266 units of clearance. Independent signed winding checks
passed all 387 previously failing poses and 10,830 single-node trials on 22 saved
meshes at the earlier absolute budgets, including one-diagonal translations.
Median source preview times on the failure set were 0.35 ms at 1,500 faces and
0.63 ms at 3,000, excluding binding, independent auditing, dependents and rendering.
The [regression tests](../tests/test_graph_surface_translation.py) cover the sparse
handle, a second move, unchanged point skinning, persistence, baking and undo.

Self-intersections are allowed. The check covers initially interior nodes, excluding
complete links and controls already outside at rest. Long moves can stretch edges
severely. Changing direction can switch the triangle that determines the spread.
No universal local feasibility or continuity guarantee is claimed. Contact solving
had convergence failures, rebuilding the mesh invalidated triangle references, and
global expansion could deform the whole asset to rescue a single control.

### Continuing a translation with a second edit

At `3b2290e6` even a minute second edit selected a different surface calculation.
For a first drag of 20% of the working diagonal and a second of one millionth,
the median largest vertex step was 14.9% of the diagonal. Five of 440 pairs with
both movements at 20% failed their endpoint checks.

Now evaluate the largest translation by itself. Add its directional correction
relative to its isolated frame prediction to the full pose. The weight decreases
from one to zero with smoothstep as the next strongest edit reaches the same
magnitude. Compare displacement lengths, rotation angles times working diagonal
and scale deviations from one times that diagonal. This preserves the effects
of other controls and has zero weight at a tie. A single translation still needs
only one frame evaluation.

If simultaneous extensions conflict for pure translations, construct them once
in stable control order from rest, checking each intermediate mesh. Other poses
keep authored rotations and scales. If no candidate passes, report the error
without publishing mismatched geometry and values.

Run [the inventory probe](../tools/graph_translation_probe.py) with the local
[pinned meshes](../tools/graph_inventory.json) and the numerics extras. By default
it checks six signed axes at 5%, 10%, 20% and 100% of the working diagonal. With
`--pairs` it checks 20 pairs per mesh at each of 2.5%, 10% and 20%, including
the first tiny step of the second drag. The random seed is 1805. Current 15%
reduction settings gave 346 initially interior controls out of 356 on 22 meshes.
All 8,304 single drags and 1,320 paired drags passed independent signed winding.
The largest vertex step across all tiny second moves was 0.00000328 diagonals.

### Direction changes under investigation

On the capsule, move control 5 by `2 (0, cos θ, sin θ)` in steps of 0.1°. Between
308.2° and 308.3° the supporting triangle changes from (398, 375, 340) to
(391, 398, 340). A corner with less than 0.4% barycentric weight acquires the
full minimum shift. A vertex moves 0.820 units in one step.

An experiment blended three rest-edge falloffs by barycentric weight, normalized
the result to lift the hit by exactly its deficit and applied weighted upper bounds.
This reduced the capsule's worst step to 0.0152 but lost one stationary scapula
control in the 10,830-case sweep before conflict handling. Even after restoring
hard limits for remaining conflicts, the largest step increased on femur and scapula
in one-degree sweeps at 20% of the diagonal. Keep this experiment out of 0.5.2.

## CH-106 — Combined Qhull extensions (0.5.3, 2026-12-12)

The previous scheduler used the anatomy traversal as its work list. Its
mirror optimization prepared separate child proposals before a shared solve.
That cannot seed one continuous convex patch across the rib cage. The new
[build tree](../src/anthroforge/avbd_runtime/build_tree.py) describes an
ordered series of operations. Each has a required predecessor and one or
two patches referring to ordered physical slots. The worker extends the
current cumulative guide, retaining intervening siblings. Starting again
at the logical parent would drop those siblings. A group's children use
its completion key. Unassigned sources keep legacy pairing, retry and
coincident-source behavior.

A [shared patch](../src/anthroforge/avbd_runtime/hull_patch.py) passes the
concatenated volume vertices to the existing child proposal once. All
physical inputs remain separate for obstacles, validation and bindings.
The maximum effective member density controls remeshing. On the accepted
seed, retained faces inherit parent masks and seams include incident parent
bits. For new triangles, intersect rays from the original hull vertex mean
through the remeshed corners and center with the hull facets. Union the
physical bits of each intersected facet, including shared edge ties and
coincident vertex owners. Reject missing correspondence or changed solver
face order. This reconstructs geometric correspondence after remeshing.
It cannot prove the sequence of edits inside the native remesher. Fully
interior inputs can have no extreme vertices. A broad hull can span
unwanted gaps, so the author chooses siblings explicitly.

[Replay](../tools/check_combined_qhull.py) used detached T-pose surfaces
with synthetic sibling links. The original hierarchy cannot express this
set as one pass. The warm checkpoint followed 12 vertebrae. The patch
contained 12 ribs, their 12 mirrors and three sternum parts. Two clavicles
followed. The 20,296 input points produced exactly the same 916 extreme
points as an independent SciPy convex hull. The accepted chest had 37,530
faces with nonempty support. The native audit reported a closed, valid
surface and zero self-intersections, crossings, outside or degenerate
elements. Front, side and transverse inspection showed a continuous
surface across rib spaces and sternum, with visible lateral ridges.

| Worker run | Seconds | Peak sampled aggregate RSS, bytes | Outcome |
| --- | ---: | ---: | --- |
| Combined | 33.19 | 1,212,211,200 | 14 completed operations |
| Restore before chest | 16.32 | 1,213,935,616 | Identical final files |
| Restore after chest | 7.99 | 1,275,039,744 | Identical final files |
| Separate | 68.27 | 1,660,477,440 | Disconnected or nonzero-genus join after 20 checkpoints |

The 12 files of the chest checkpoint totalled 12,766,794 bytes. Both
restores reproduced all 12 files of the final checkpoint byte for byte,
including material, contacts, velocity and contributor masks. Sampling
the worker process tree every 100 ms can count shared pages more than once
and excludes GPU allocation. One failed control supplies no speedup estimate.
The script reads only user-provided surfaces and writes to a new output
directory. See the [task record](tasks/combined-qhull-053.md) for limitations.

## CH-107 — Batched Follow Geometry and AVBD contact capacity (0.5.4, 2026-12-14)

The serial guide repeatedly remeshed and relaxed an expanding shell. More available
memory alone left contact storage undersized at larger adaptive radii. The revised
[allocator](../tools/avbd-contact-cache.patch) samples at the adaptive ceiling,
adds 25% headroom, bounds owned allocations by 10 GiB and free memory with a
256 MiB reserve, and keeps explicit capacity and paging. The force law and
adaptive radius sequence are unchanged. A free-memory query cannot reserve VRAM
against a competing process. Allocation errors still reject the solve.

[Named batches](../src/anthroforge/application/guide_batch_plan.py) collapse
explicit owner sets subject to external parent dependencies. The [worker](../src/anthroforge/avbd_runtime/batch_enclosure.py)
unions labeled padded hulls by remeshing group and splits connected components.
It voxelizes, smooths, decimates and isotropically remeshes each before joining
the cumulative shell. One checkpoint represents each solve. A terminal batch
uses 18 frames. Intermediate batches stop adaptively. The previous per-SCP
settings remain available for ordinary operations. No default reduction of root
vertices, contact radius or solve budget was justified by the study.

The [attribution pass](../src/anthroforge/avbd_runtime/batch_support.py) projects
corners and centroids of new triangles onto the labeled pre-voxel unions. It
retains inherited face bits and feeds the existing driver and witness checks.
The approximation can change membership at seams. Separate remeshing cannot
guarantee an anatomical gap across overlapping geometry. The existing rejection
and binding recovery rules remain in force.

On the arms-down 120-owner project with 85 mirrors, the six authored batches
used 26, 1, 8, 12, 7 and 56 hulls and ran 4, 4, 5, 3, 5 and 18 frames.
Two cold application runs completed in 51.9 and 52.7 seconds on the RTX 4080,
including publication. Both produced 62,092 vertices, 124,180 faces, six
checkpoints and the same attachment digest. Full checkpoint reuse took 5.1
and 5.5 seconds. A separate continuation after checkpoint four reproduced
all final checkpoint files byte for byte. Seven one-frame replays matched
the reference positions and faces with zero spills. Two 65,536-slot replays
matched with 13 and 19 query pages. These samples do not establish behavior
on every GPU, project or pose.

In the different T-pose fixture the default Hands seed had two intersecting
pairs. The pre-solve audit rejected it. An explicit 4.20 mm Hands edge
completed the worker in 54.4 seconds. No automatic parameter retry was added.
The joint penalty from the retired Limb feature has no batch equivalent.

### 0.5.4 · Batch edits and disappearing mirrors

The batch editor previously used list positions for some selections, and
editing a pass moved it to the end of its list. Updating a model could reset
the displayed name while the next edit still used the old ID. The selectors
now resolve both the display and the command from stable IDs. A remeshing
hull uses the pair of hull ID and mirror rule ID. Pass edits retain order.

Removing a mirror previously left a saved group on a hull that could no
longer be selected. A queued job could also publish the old group after the
tree changed. On a mirror loss, reconcile the authored, applied and migration
records independently. Keep a split pass assignment if another member still
provides that rule. Invalidate affected work so an earlier recipe cannot be
published over the new state. A disabled mirror with a pending 4.20 mm edit
and an applied 4.60 mm edge retained both settings independently through
publication and reopening. An already stale assignment requires explicit
removal. Merely ignoring unknown hulls during capture would hide invalid
recipes, so the existing capture check remains in force.

See the [batch QA record](tasks/guide-batches-054-qa.md) for test cases,
limits and the original failure sequences.


## CH-108 — Muscle Paint on a single guide (0.6.0 development, 14 December 2026)

The earlier boundary tool clips an enclosed guide patch. Its rails cannot
describe an open muscle with independent directions and branch junctions.
The [new brush](../src/anthroforge/application/muscle_paint/brush.py) samples
a directional path and measures both visible sides in world units. Native
triangle projection and open segment tests check 17 transverse samples.
Opposite stroke travel is compatible. Near a crest the incident face can
alternate from one station to the next. Symmetric probes stabilize the
brush normal without changing the traced face of a generated Fiber.

The [fitter](../src/anthroforge/application/muscle_paint/fit.py) uses the sparse
rail idea from the [initial review](muscle_paint_research.md). It rejects free
routing and a smooth temporary surface as final evidence because the actual
geodesics and straight loft spans can depart from either. It starts with
two outer Fibers per part. It inserts a rail near the largest relative error,
tries redistribution and tests control steering for redrawn flow. The larger
normalized error determines the score, with the other error breaking ties.
Automatic search stops at a passing candidate, two unproductive insertions
or the larger of 16 and the structural minimum plus 8. Exact count consumes
the full budget. A local search provides no global optimality guarantee.

Sampling uses 17 transverse fractions during fitting and 32 during the final
check. The end rails occur in both sets. Distances are measured from requested
points to the assembled native surface and from vertices and triangle centers
back to a sampled target. Axial error compares material directions along and
between rails. The initial tolerances are 0.001 m and 10 degrees. These are
engineering defaults pending wider anatomical measurements.

The first real raised-layer replay failed the footprint check. Interior
vertices of a straight loft between curved rails can be off the guide.
[Material correspondence](../src/anthroforge/application/guide_projection.py)
uses the closest captured rail sample to estimate clearance, projects the
corrected Base position to the actual support and supplies those faces to
the existing displacement calculation. Reject a normal disagreement beyond
60 degrees or a correction exceeding half the nearest rail distance plus
0.1 micrometre. This conservative check can reject sparse, sharply folded
sheets. It leaves the physical Tissue, the closed patch mapping and the
native footprint and displacement audits in place.

The [verification record](tasks/muscle-paint-060.md) includes the ridge case,
production solver replay, timings, known limitations and remaining checks.

### Kinetic guide contact memory during pose edits

The five linear transitions from the retained capture used to materialize every
overlap of swept bounding boxes. A translating hand could cross the space
another feature occupied earlier without the two ever meeting. All of those
pairs still acquired incidence and response storage. Automatic AVBD cache
planning and its adaptive radius apply to guide construction. Changing that
preference cannot bound Kinetic transport.

[Candidate search](../native/attachment_math/kinetic_bounds.cpp) now groups
features in packed R-tree order. When two groups have the same strict ordering
on one coordinate at both endpoints, linear interpolation preserves that
ordering across the step. The end boxes include guide correction allowances
plus a test for the maximum separation threshold. A crossing, ambiguous gap
or change of ordering retains the original contact test. The same proof applies
to individual pairs and to verification with no correction allowance.

A fixed allowance of 0.5 mm missed corrections above 21 mm in the BodyParts3D
test. [Replay](../native/attachment_math/kinetic_replay.cpp) starts at 0.5 mm
per guide point and checks the largest coordinate correction over all iterations
on both CPU and CUDA. If any allowance is exceeded, discard that attempt,
increase the affected bounds to twice the observed motion plus 0.5 mm and
restart from the same target. After eight expansions retain all swept candidates
within the same memory budget. Preserve the existing 128 projection iterations,
16 broad-phase rechecks, verification, cancellation and final publication audit.
Only a successful step writes guide points back. Endpoint bone overlap is
reported separately from the solver failure because it can occur later.

The pair count is capped before insertion using a 2 GiB workspace and a
worst-case four guide indices per pair. CUDA additionally limits this to half
the free device memory at step entry, accounting for fixed buffers. This
per-step limit excludes the host spatial index, unrelated jobs and the display.
Concurrent allocations can still fail. An over-budget search reports an error
and retains the accepted guide. No contact list is truncated.

| BodyParts3D, first step | Original pairs | Peak retained pairs | Retries | Result |
| --- | ---: | ---: | ---: | --- |
| Shoulders raised | 34,960,012 | 530,364 | 3 | Projection rejected |
| T-pose with forearm correction | 500,738,467 | 1,184,546 | 3 | Projection rejected |

The saved pose had 69,993 guide vertices and 205 physical sources. Counting
the unfiltered emissions gave 76.78 GiB of requested device buffers without
attempting that allocation. The filtered peak needs about 202 MiB including
the correction buffers. In single RTX 4080 replays, testing individual pairs
took 20.2 s and pruning groups took 3.9 s for the T-pose step. The full guide
still fails at finger contacts. Earlier trials at 1/320 of the motion also
failed there. These measurements cover the first step only.

[CPU and CUDA regressions](../tests/test_guide_kinetic_facade.py) exercise
co-moving planes, crossings, a second obstacle exposed by projection, unchanged
targets on failure and native cancellation. An additional local stress check
used 1,000 coincident triangles per side and triggered the memory guard on
both backends before upload.

### Guide visibility and attachment marker projection (2026-12-13)

The viewport draws joint endpoints only for the selection. The old scene
projection evaluated them for every bone, including after a guide toggle.
Profiling a copy of the 2.64 GB BodyParts3D project found 238 joint frame
requests and 174 cache misses during open. Marker projection took 41.9 s
in that instrumented run. Increasing the cache would retain more decoded
graph data and still pay for every bone on first open.

[Selection projection](../src/anthroforge/desktop/scene_projection.py) now
requests endpoints only for the selected bone with markers enabled. Camera
and skin display settings are independent of cached anatomy rows. The
[guide display](../src/anthroforge/desktop/skin_scene.py) resolves a shared
draft and drawing mesh from the same workspace choice. Attachment math,
worker scheduling, archive validation and saved geometry are unchanged.

In single unprofiled Windows source runs with the installed 0.5.3 native
libraries, opening through the desktop controller until jobs settled took
43.46 s before and 6.07 s after. Show and hide commands including a UI tick
took 33.95 and 34.49 s before, 0.065 and 0.025 s after. Separate GPU
readbacks showed the unchanged draft in both old states and the skeleton,
guide and skeleton in order after the fix. These are local timings excluding
application startup and frame presentation. [Regression tests](../tests/test_guide_visibility.py)
cover the workspace flags and marker scope.

On 2026-12-14 the same project at revision 405 reproduced the problem on
0.6.0 (`9409b315`). The earlier fix was absent from that release. With the
0.6.0 native libraries, single controller runs before and after the port
measured 40.45 s and 5.89 s to open, 31.36 s and 0.055 s to show, and
26.04 s and 0.024 s to hide. These measurements exclude frame presentation.
Four separate offscreen Qt eye clicks took 0.16–0.21 s each. GPU captures
confirmed that the guide appeared and disappeared. See the
[0.6.0 verification record](tasks/guide-main-060.md) for scope and limits.

### Refresh Kinetic contacts during SCP transport (2026-12-13)

A guide triangle and its finger bone can rotate together without crossing.
The former projection required one fixed separating direction to cover the
step. When that test failed, the starting plane could push a safely rotating
guide away from its bone. Smaller steps still failed on the captured finger.
Checking just the final side would miss a crossing followed by a return.

The shared [sweep test](../native/attachment_math/kinetic_sweep.hpp) keeps
the fixed-axis fast path. For linear trajectories the face normal or edge
cross product is quadratic. Dotting it with the relative displacement gives
a cubic signed volume. Following the approach of [Tang et al.](https://doi.org/10.1145/2661229.2661237),
same-sign Bernstein coefficients bound this volume throughout the interval.
We also require a gap scaled by an upper bound on normal length and a floating
point margin. This is an FP64 filter. Ambiguous intervals split to depth 10
in projection and 20 in rounding verification, retaining the initial clearance
floor. Unresolved motion still receives the original contact response or
fails verification. CPU and CUDA share the predicate, with no per-pair
history to invalidate. The memory budget, five milestones, bone trajectory,
guide-only corrections and final audit remain unchanged.

[Lifecycle checks](../tests/test_guide_attachment_lifecycle.py) cover undo,
superseded work and late failures. Accepted contact metadata records the
current thickness, which controls reuse on translation. A legacy capture
uses the previous thickness if recorded. A solver copies its triangle
indices before deriving edges. [Motion tests](../tests/test_kinetic_contact_refresh.py)
cover rotating pairs, guide self-contact, deformation, double crossings,
clearance and repeated edits.

On a detached BodyParts3D finger sample both backends rejected 1/320 and
1/5 of the edit on the previous 0.5.3 build. Both now leave the targets
unchanged. In a CUDA replay the full T-pose passed the first three steps
and failed at step four near the overlapping humerus and scapula. A separate
diagnostic with both arms shifted outward by 5 mm finished all five steps,
but the worst guide edge stretched 71.5 times. No shoulder adjustment or
shape acceptance change is part of this fix.

### Combining contact refresh and guide retries in 0.6.0 (2026-12-14)

The [contact update](tasks/guide-kinetic-facade.md) tracked the failed
builder configuration. The batched guide workflow also needs the operation
and contact cache size when retrying. The [pipeline](../src/anthroforge/application/skin_pipeline.py)
now uses the same captured job intent for the failure comparison and retry.
Editing pending settings preserves that intent. Replacing the applied passes,
losing a mirror or restoring different guide inputs clears obsolete failure
information. A completed job from an earlier epoch cannot replace the result.

On Windows the integration of `d6ab6ebb` and `d6a14f0c` with `3efa0481`
passed 187 focused tests with rebuilt CPU and CUDA attachment libraries,
including the [retry checks](../tests/test_skin_pipeline_edge_cases.py).
An initial desktop replay timed out during graph import. Rerunning the
[same scenario](../tools/muscle_paint_acceptance.py) in isolation rebuilt
the waiting layer with one click, opened the brush and created tissue.
This check used the box fixture. The full T-pose limitation above remains.

## CH-109 — Follow Geometry inputs for guide extensions (0.6.0, 14 December 2026)

After the first bone, the worker passed the material length ratio into
the geometry settings for ordinary guide extensions. The bundled mesher
interpreted any nonempty settings as a limb joint and requested
`parent_point`. A single bone exercised only the initial seed.

The [worker](../src/anthroforge/avbd_runtime/root_seed.py) now passes
empty joint settings for Follow Geometry, including serial extensions,
mirrored pairs and combined hulls. The solver still receives the original
material settings. Supplying a synthetic point would have selected the
wrong geometry algorithm. Root sampling, remesh density, checkpoint
formats and geometry acceptance checks are unchanged.

The installed worker reproduced the missing key on the saved T-pose
sacrum and fifth lumbar vertebra. The same two inputs passed geometric
validation with the fix. A separate run wrote a nondefault ratio of 0.53
for both solver stages. The [worker tests](../tests/test_skin_root_worker.py)
and [combined hull tests](../tests/test_combined_qhull.py) exercise the
three paths. This change addresses guide construction and does not
alter Kinetic transport of an existing guide.

## CH-110 — Continuous Muscle Paint ribbons (0.6.0, 14 December 2026)

The previous brush projected straight transverse offsets. The canvas joined
the projected edges in screen space. Chords could cut through folds and the
preview could cover a nearer surface. Clipping one closed contour per stroke
also proved unreliable on a T-pose fold where the boundary doubled back.

The [brush](../src/anthroforge/application/muscle_paint/brush.py) retains
ordered hits and breaks. [Transverse traces](../src/anthroforge/application/muscle_paint/walk.py)
cross shared triangle edges in section planes and measure arc length on each
side. A [temporary texture](../src/anthroforge/application/muscle_paint/coverage.py)
samples visibility at 17 offsets during drag and 129 on release. The nominal
station spacing changes from one quarter of the width to one eighth. Reject
disjoint obstacle bounds before exact native segment queries.

[Band clipping](../src/anthroforge/application/muscle_paint/patch.py) cuts
parent triangles against shared section planes, interpolates mask edges,
and retains the connected material reached from the stroke. Carry barycentric
weights through each cut and discard collapsed triangles after welding.
The [desktop](../src/anthroforge/desktop/muscle_paint_scene.py) leases transient
non-pickable geometry. Its small depth bias never enters fitting. The
[preview coordinator](../src/anthroforge/application/muscle_paint/preview.py)
coalesces complete drag prefixes, checks gesture and revision, and seals
before the final history operation. The [accepted ribbon](../src/anthroforge/application/muscle_paint/ribbon.py)
supplies surface samples to the fitter and clipped triangles for reverse
shape error. Preserve end constraints, branch choices, clearance, exact count,
shared Fiber protection, ownership checks and project format.

On three T-pose paths, local and complete scans of 144,362 guide triangles
returned identical parent and vertex arrays. The [surface tests](../tests/test_muscle_ribbon.py)
also cover a folded coarse mesh, a close rear sheet, a narrow gap and an
obstruction. The [desktop exercise](../tools/muscle_paint_acceptance.py)
checks a provisional 3D ribbon before release and the accepted snapshot
afterward. At a deep fold four rails missed the sampled 1 mm and 10 degree
tolerances. Preserve those advisories. Sampling cannot certify features
narrower than the mask spacing, and a valid ribbon cannot guarantee that a
fixed rail budget reproduces every crease.

## CH-111 — Sparse Muscle Paint strokes (0.6.0, 14 December 2026)

Sparse hits used to define a straight 3D chord. On a 30 mm drag, points up to
19.7 mm off the Torso guide and 19.4 mm off the T-pose fold exceeded the 6 mm
projection limit. Two fragments survived each drag. Relaxing that limit would
also admit points across real gaps.

[Sample the guide](../src/anthroforge/application/muscle_paint/sampling.py)
along the projected line in the captured view before physical resampling.
Retain input hits and segment boundaries. Space initial targets at most one
eighth of the width apart along each chord. Bisect steps over half a width
up to four times to distinguish steep slopes from depth jumps. Limit added
rays to 4,096 per segment. Split at misses, sheet changes and remaining jumps.
Keep only runs containing an input hit. Preserve downstream clipping, obstacle
checks, preview and final station spacing, undo and viewless input.

With two hits, both production paths now yield one part in preview and on
release. The farthest final station of an 80-hit reference from its nearest
two-hit station was 0.019 mm on the chest and 0.266 mm on the fold. The
Torso diagonal still splits at a depth jump. The gap between the legs stays
open. [Regression tests](../tests/test_muscle_ribbon.py) cover both cameras,
a steep ridge, a slot within one sheet, a rear sheet and obstructions.
Sampling cannot recover unreported pointer turns or guarantee detection of
gaps smaller than the sampling interval.

## CH-112 — Muscle Paint refinements and workspace scope (0.6.0, 14 December 2026)

Every captured brush run used to enter the draft and add its whole guide
footprint to support. A distant Erase could cut into a later extension.
Comparing the rendered outlines alone would miss a clearance edit. Checking
workspace membership on accumulated support also let a prior valid stroke
authorize later runs entirely outside the workspace.

For [perimeter edits](../src/anthroforge/application/muscle_paint/strips.py),
retain only stations where the brush can change a boundary. Preserve the
error for an interior hole. For [clearance](../src/anthroforge/application/muscle_paint/refinements.py),
test compatible normals and brush reach against the clipped material. Retain
the local triangles with the session edit so that the falloff cannot spread
onto a later extension. Move both masks with the rigid guide. A miss returns
the accepted draft unchanged. Only the resulting clipped ribbon can add
support for these edits. Save format, fitting tolerances and history remain
unchanged.

[Preview and final workers](../src/anthroforge/application/muscle_paint/jobs.py)
check each captured run against the initiating workspace before combining
support. A run with known contributors needs at least one member after
resolving mirror sources. Reject the entire gesture on failure. Keep the
existing behavior for unknown contributors and recheck context at publication.
This checks runs, not individual brush pixels. A continuous run may straddle
a boundary.

In the Torso replay all four misses retained 426 faces and two findings.
One real Add increased support to 484 faces. Repeating it preserved history.
Both orders of mixed inside and outside runs failed without committing a
prefix. [Tests](../tests/test_muscle_paint.py) cover partial strokes, later
extensions, workspace previews, rigid motion and Redo. Clearance retains
local mesh data for the lifetime of the edit in session history. Long-session
memory cost has not been measured.

## CH-113 — Muscle Paint turns and closed strokes (0.6.0, 14 December 2026)

Adjacent station bands lie on opposite sides of a shared plane. Distant
bands can overlap when a stroke doubles back. Welding coincident vertices
left those intersections intact. Removing identical triangles would still
leave partial overlaps. On the 60 mm Torso hairpin, preview and release
had 23 and 9 duplicate triangles and 57 and 39 overloaded edges respectively.

Group the [clipped fragments](../src/anthroforge/application/muscle_paint/patch.py)
by source triangle. For faces spanning nonadjacent bands, compare summed
area with the [union](../src/anthroforge/application/muscle_paint/face_union.py)
in two barycentric coordinates using the existing
[Manifold CrossSection](https://manifoldcad.org/docs/html/classmanifold_1_1_cross_section.html).
Scale the unit triangle to reduce rounding error. Retriangulate only where
area overlaps beyond numerical tolerance. Reinsert the cuts on shared guide
edges before triangulation. Without this step a neighboring face could draw
a seam through continuous coverage. Check the resulting area and rebuild
world points from parent triangles. Preserve original centerline order,
sheet support, Fiber sampling, explicit gaps and session ownership.

Check edge incidence, boundary degrees, connectivity and Euler characteristic
before treating a patch as an open strip. A hole in the input coverage stays
open. Show the correction before fitting. This check concerns a single painted
strip. It does not establish that a resulting loft is free of self-intersections.

[Resolve open directions](../src/anthroforge/application/muscle_paint/ribbon.py)
with their original stroke indices. A closed stroke formerly cleared every
part. Keep it in the draft as a highlighted path with editable ends. Block
Generate and Update, including when valid parts are still visible. After an
end correction run the usual connection and root checks again.

Both resolutions of three Torso turn shapes at 10, 30 and 60 mm produced
zero duplicates and zero overloaded edges. The two 60 mm returns enclosed
uncovered areas at final precision, so they remained editable with a
correction. The seven other paths generated four Fibers. See the
[geometry tests](../tests/test_muscle_ribbon.py) for coverage, guide attachment,
seam and hole checks, and the [command tests](../tests/test_muscle_paint.py)
for loop order, preview, reopening, blocked fitting and history.

## CH-114 — Muscle Paint reconnection and protected updates (0.6.0, 14 December 2026)

A 30 mm connecting stroke on the Torso could leave a false branch. The
direction test considered every sample within brush reach, including a bend
18 mm past the tip. The two strokes agreed where their lengths overlapped.
Changing the alignment threshold would also make true crossings easier to
merge. Instead, [stroke assembly](../src/anthroforge/application/muscle_paint/strips.py)
projects each touching sample onto the main path's local tangent and compares
directions only within its longitudinal extent. Use the first such sample
to orient the join. Keep the 0.8 absolute tangent dot threshold, sheet and
depth checks, explicit separation and gap rejection. This local test does
not infer a route across a missed section of the guide.

Both connecting passes produced one part at 2, 8 and 40 input hits per
segment. The shorter two-hit pass generated four Fibers. A disconnected
control still requested a connection. [Command tests](../tests/test_muscle_paint.py)
cover a bend in either travel direction, crossing choices and separate strokes.

Shared-Fiber errors previously enumerated internal references in set order.
Check the affected generated Fibers in painting order and use the same
[message builder](../src/anthroforge/application/muscle_paint/sharing.py)
for a changed rail and a protected junction. Name an available consumer,
summarize remaining uses and mirrors and suggest recovery. The Torso message
for five mirrors shrank from 466 to 72 characters. A refused Update left the
document and history unchanged. A count-only Update from four to three
retained the released rail for five mirrors. A separate unshared fixture
removed its unused rail in the same undo step. Fitting, ownership policy,
persistence and the command schema remain unchanged.

## CH-115 — Raised guides and skeletal cache recovery (0.6.0, 14 December 2026)

### Open loft support

The closest Fiber alone rejected a valid short steep face on the three-Fiber
Torso and rejected two material samples on the four-Fiber mirror by up to
0.0192 mm. The former also had disputed samples inside the mirrored end.
Testing only attachment edges missed interior stations. Increasing the
nearest-rail tolerance globally could admit a different sheet.

Keep the original nearest projection, clearance adjustment and normal and
gap tests. For a disputed sample, [verify its station](../src/anthroforge/application/guide_loft_support.py)
on the transformed Base of an open, unbranched loft. Reconstruct the row
offsets by adding one interval per rail pair to the saved subdivision counts.
Require a unique Base vertex within 0.1 µm and linear interpolation between
the two adjacent rails at that column. Both anchors must lie on the guide
within the same tolerance. Explicitly closed or reflected row layouts,
ambiguous stations and unsupported anchor offsets cannot use this path.

Trace the guide section in the plane of the chord and summed endpoint
normals, for at most twice the span. Require forward progress to the
opposite rail and its face. Every disputed projection must lie on a
traversed face. Check both ends of each face against the interpolated rail
normal at a minimum cosine of 0.5. Limit section deviation to a quarter of
the span, the ordinary half-distance allowance at the midpoint. Preserve the
physical Tissue, captured Fibers and projected points. [Support tests](../tests/test_guide_loft_support.py)
reject disconnected faces, excess depth, duplicates and off-station samples.

### Local folds on a displaced guide

After support was established, the whole-shell check identified 83 and
71 intersecting triangle pairs respectively. Clearance along the original
normals alone had folded the shell near a mirrored end. A second candidate
is eligible only for an otherwise clean, closed skeletal self-intersection
report with complete triangle pairs. Every pair must touch editable support.

[Fair the displacement](../src/anthroforge/application/guide_folds.py) within
four adjacency rings, restricted to the existing dirty and active mask.
The parent guide, authored objects, stored motion fields and other vertices
remain fixed. Use 32 half-steps toward the neighbor mean, rescaling nonzero
vectors to retain at least their initial length. Plain averaging lost coverage.
Sixteen rescaled steps left intersections on both examples. Give the final
motion an outward component of at least a quarter of its pre-adjustment
length. Smaller floors of zero and one tenth left skeletal crossings despite
passing the existing margin policy. These bounds are empirical.

Repeat local native clearance on the affected vertices and run the complete
skeletal and Tissue checks again, including lower layers. Keep peer-overlap
warnings. [Reject a second failure](../tests/test_guide_fold_repair.py).
Record the original pair and editable repair counts in `audit.fold_repair`.
The Torso replays touched 182 and 186 vertices respectively. Both passed
strict skeletal checks with zero pairs and all six Tissue checks. This
recovery does not change the displacement cache or previously accepted guides.

### Automatic skeletal worker recovery

The full T-pose guide exhausted memory while extending a mirrored toe.
[Retry once](../src/anthroforge/application/skin_avbd_memory.py) only when
the failed-node identity and rejected worker receipt agree on an allocation
failure during skeletal extension, automatic cache sizing is active and
cancellation has not been requested. Rebuild the private request from
validated checkpoints. Use the existing 2,097,152-slot streaming cache
without changing preferences, authoring parameters or validation. Retain
the latest accepted checkpoint prefix on failure. Record a successful retry
under `construction.cache_retry`. [Tests](../tests/test_skin_avbd_checkpoints.py)
cover explicit settings, invalid evidence, cancellation and failed restaging.

A replay injected the recorded failure at the worker boundary after 106
accepted checkpoints. The real retry completed 120 checkpoints and retained
owners on 144,604 triangles in 445.06 seconds for the replay. The last solve
reported 2,302,925,892 peak GPU bytes versus 9,503,706,180 in the saved run.
The smaller cache spilled contacts. This measures one resumed workload.
It establishes neither a cold start under memory pressure nor a speedup.

## CH-116 — Connect chains and regional guide fill (15 December 2026)

The older hand experiment used a shared parent, manual order and a straight
axis for each segment chain. The graph builder rejected Fill Region without
compartment inputs. The supplied skeleton has five paths across four distinct
parents in each region. A common immediate parent would omit valid paths.

[Detection](../src/anthroforge/application/guide_chain_detection.py) walks the
selected subtree. The scope search expands across compact supports to a shared
shaft. A shaft spans over twice its next largest extent in principal axes.
A single terminal branch shorter than 35% of the longest outgoing path can
be omitted. Shared stems are trimmed and paths start at the first shaft in the
unshared suffix when possible. Tip spread perpendicular to mean reach gives
the display order. These heuristics can miss short branches or misorder
crossing paths. The editor exposes scope, endpoints, order and gaps. Applying
persists explicit identities, with no further automatic changes on rebuild.

[Stations](../src/anthroforge/application/guide_chain_geometry.py) use captured
graph joint midpoints and evaluated principal-axis ends for free ends or
bones without a graph joint. The percentage follows 3D polyline length.
The [worker](../src/anthroforge/avbd_runtime/chain_bridges.py) clips the last
padded hull at each cut, including edge intersections, and takes the convex
hull of the two selected prefixes. This can span the inside of a bend. A
single hull over the whole group would close disabled gaps. Each enabled
bridge joins the first path's remesh group. Each face supported by a bridge
receives the participating physical source bits. No synthetic collider enters
the solver. Per-instance cuts enter checkpoint identities. The original
colliders, guide audits, accepted guide and explicit rebuild contract remain.

The optimized BodyParts3D project at revision 405 yielded five ordered paths
of 19 bones per region. Each of the 38 bones led back to the same respective
region. Neither sesamoid entered the toe paths. Cold joint
queries took about 6–7 seconds per region on the test machine. Cached queries
took 5–9 ms. A separate packed save reopened with both groups, overrides,
the original accepted layers and all 120 input checkpoints.

With a 1.6 mm pitch, level 0.13, 7.5 intermediate vertices/cm² and 4.6 mm
edges, ten smoothing iterations left 17 hand and 31 foot vertices outside
the isolated seed. Three iterations passed the same audit on both regions
with default cuts and again with a 67% cut and one gap disabled. A 2.3 mm
edge with 30 vertices/cm² also passed locally, but added about 18,000
vertices across both hands. The high-density full-project test slowed at
the tenth rib even with a smaller contact cache. New groups use the lighter
settings with three iterations. Existing batches keep their surface choices.

The four isolated runs produced 4,196 and 4,224 triangles on the hand and
3,346 and 3,332 on the foot (first joint and manual respectively). The
manual test set chain 2 to 67% and disabled gap 3–4 in both groups. The
full run used the same manual settings, with separate mirrored bridges.
It reused 61 verified checkpoints preceding the first group and ran the
remaining 23 steps with the 2,097,152-slot streaming contact cache. All 205
physical inputs matched the receipts. The final closed mesh had 73,152
vertices and 146,300 triangles with zero reported intersections, crossings,
outside vertices or degeneracies. Every triangle carried a contributor mask,
and all 38 physical inputs per group appeared on the finished mesh.

These measurements describe one pose and resolution. The full run used a
resumed solve and does not establish cold performance at default cache size.
A disabled gap does not guarantee separate contours where the padded hulls
already overlap, especially between close toes.

[Tests](../tests/test_guide_chains.py) cover order, spur removal, curved
paths, clipping, contributor masks, saved identities, stale edits, undo and
ordinary and packed storage.

## CH-117 — Fill Region preparation and joint lookup (15 December 2026)

The first Connect chains query previously unpacked the whole embedded source
mesh and its shape for every joint. On the CH-116 hand, 6.34 s of a 6.63 s
profile came from decoding graph files. Enlarging the cache would leave the
first read unchanged. For an immutable asset already verified on import or
[project load](../src/anthroforge/application/resource_storage.py), the
[graph reader](../src/anthroforge/application/graph_scp_file.py) now reads
the working mesh and raw graph arrays needed to prepare the native graph.
The joint calculation still uses the current rules, controls, hooks, mirror
and geometry transform. Full graph import and editing still decode the source
and verify its content hash.

In the same offscreen Qt exercise, opening the hand editor took 7.04 s before
and 0.38 s after. The foot took 6.83 s and 0.33 s. These are first queries in
a loaded project and include the harness settling delay. Both returned exactly
the same paths, stations, projection and outlines. Applying, reopening,
dragging, reordering, restoring and clearing were exercised on both regions.

In separate processes starting from the same saved copy with both manual
overrides, staging an already captured skeleton for rebuilding took 10.38 s
before and 0.20 s after. Deriving the joint cuts accounted for 10.30 s and
0.13 s respectively. The 205 source records, mesh bytes, frame, batch settings
and cuts matched. This measurement excludes file open and solver execution.

The [batch worker](../src/anthroforge/avbd_runtime/batch_enclosure.py)
formerly padded four hulls at a time, remeshed components serially and
matched every coordinate and face through Python tuples. It now prepares
up to eight hulls concurrently and remeshes at most two components when
their estimated grids and remeshing work each fit half the existing budget.
Constructing the resulting solids in worker completion order could change
face order and checkpoint bytes. The caller constructs them in input order.
Exact row matching normalizes signed zero, preserves last-match semantics
and compares unordered triangle vertices. Seed screening overlaps ancestry
and fixture preparation. The solve still waits for the screen to pass.

On an RTX 4080, the CH-116 manual hand and foot batches were replayed three
times each from the same two full-skeleton checkpoints, with Automatic
contact caching before and after. Relative to 2cf0c9d7, median stage times
were 6.58 to 6.09 s for both hands and 11.86 to 11.09 s for both feet.
The median of the paired sums fell from 18.37 to 17.08 s. All 12 checkpoint
files per batch matched byte for byte, including coordinates, triangles,
material, contacts, velocity and contributor masks.

The earlier 63.03 s combined figure used a manually bounded 2,097,152-slot
cache. Both batches spilled to host memory during their first frame. A
single repeat at that limit took 65.10 s with identical checkpoint files.
No speedup was established at that limit. The Automatic replays stayed
resident. The changes preserve cache preferences, recovery capacity,
resolution, motion thresholds and validation.

The worker accepted a separate Automatic replay from checkpoint 61 through
84 in 373.12 s while regression tests ran. That time excludes the first 61
steps. Its timing reporter stopped after acceptance on a missing optional
cache field for a serial step. A second replay from checkpoint 80 verified
the finished closed guide with 146,300 triangles, no intersection pairs and
nonempty contributor masks. All 12 files at each of steps 81–84 matched
the CH-116 reference. These timings describe the supplied pose on this GPU.

[Graph tests](../tests/test_graph_scp_file.py) and
[batch preparation tests](../tests/test_guide_batch_preparation.py) cover
selective reads, invalid data, bounded remeshing, deterministic order,
exact ancestry and rejection before solving.

## Direct Membrane editing and brush coverage (0.6.2)

The viewport previously chose the nearest node without testing for a hit. It now
measures pointer distance to lifted handles and traced segments with a nine-pixel
pick radius. The trace parameter identifies the owning pair of boundary points,
including the closing pair. Whole-tree actions use the visible geodesic shaft.
Using the nearest endpoint could reverse the adjacent tree. Keeping original
guide coordinates separate from marker offsets preserves attachment and undo.

Sparse pointer samples used to push only the ends of a quick Add or Erase stroke.
Long intervals now follow the guide, sampled at one eighth of the brush radius.
The existing perimeter falloff limits the effect near clefts. Lost contact cancels
the stroke and excessive detours across folds are rejected. At 40 mm radius the
old two-sample path left a 17 mm difference at the center versus 32 samples.
The [brush tests](../tests/test_membrane_brush.py) require agreement within 1 mm
on the coarse guide. Tightly folded production sheets still need qualification.

Thickness uses the minimum graph distance to any covered center in each gesture.
The previous last-sample overwrite reduced a +5 mm center to +2.13 mm when a
nearby sample followed. A continuation flag groups samples for save, reopen and
guide reassignment. Existing individual records default to separate gestures.
Later strokes still replace earlier values, including erase. A missed stroke
adds no correction. The minimum remains a final clamp on each side.

[Pointer tests](../tests/test_membrane_picking.py) exercise misses, edge splits,
crossing feedback, raised direction markers and review continuity. The simple
guide cannot establish visibility in every self-occluding camera view.

### Windows save with open snapshots

The same QA session exposed a pre-existing Windows save defect. The fallback used
when a reader holds the previous archive had no explicit UTF-16 terminator. At a
300-byte path length the Windows rename structure had no trailing padding. The
requested file remained at revision 57 while a sibling with extra characters held
revision 85. The fallback now includes a terminating wide character while keeping
the path length in bytes exclusive of it. The primary atomic replacement and the
snapshot sharing policy are unchanged. [Windows tests](../tests/test_project_files.py)
cover four filename alignments, Unicode and a live reader.

## Direct Membrane rest inflation replacement (17 December 2026)

Normal divided distance to the nearest rim by the maximum over the sheet.
Longitudinal scaled the result with four interpolated depths. A wide lobe could
change a distant thin slip, and the stations gave no lateral placement control.
The [replacement](architecture_vcp_inflation.md) offers four explicit per-side laws.
Edge Band sets a physical taper width. Beta multiplies that taper by a normalized
belly on propagated arrow progress. Superellipse uses directed strip coordinates.
Screened Poisson solves for depth over the actual footprint with pinned rims.
The amount sets the upper procedural scale. Renormalizing by the global peak
would reintroduce coupling across regions.

The [offline study](research/vcp_rest_inflation/experiment.md) found 29 of 95
sampled levels lacked a single open crosscut. The initial Superellipse projects
onto the mean plane and requires two monotone banks across a single strip.
It rejects ambiguous sections. The screened solver uses area-weighted mass,
cotangent stiffness and an interior residual check. There is no inferred volume
constraint, animation or change to the downstream skin solver.

The shared path retains smoothing, grouped strokes, erase, the side minimum,
the A field and paired material indexing for FLOW. Native shell construction
receives explicit unit weights so it cannot run the old global taper. Preview
and regular jobs share the resulting positions. [Law tests](../tests/test_membrane_laws.py)
check unit scaling, a hole, asymmetry and orientation. The [workflow tests](../tests/test_membrane_inflation_workflow.py)
compare preview and commit, opposite sides, undo, fields and reopened materials.
The fork example exposed an averaged progress value one double-precision step above
one. Only roundoff-sized endpoint errors are accepted. Actual anatomical fit remains
unmeasured.

The archive reader checks the source and all saved strategies before loading
assets. Retired Direct Membrane IDs fail with a location. Mapping either old law
onto a new one could silently change accepted volume or the user's authored
parameters, so there is no conversion.

### Shared preparation and crossing checks

The first implementation sorted triangle edges separately for the guide graph and
the oriented boundary. It also solved the same linear system twice on a two-sided
sheet with matching screen lengths. The evaluator now builds one edge index per job,
keeps base and guide lengths separate when there is clearance, and shares the raw
screened field by length before applying each side's power. Smoothing reuses inverse
edge weights across iterations. A cancelled or failed solve never populates the cache.
No cache survives the job. Cross-job reuse would need a separate material and revision
identity contract.

The [rest height checks](research/vcp_rest_inflation/qualification.md) found identical
heights across 369,936 samples on five supplied footprints. The comparison also found
crossings on tightly curved material. Retain the on-demand geometry check and preserve
authored depth. Reducing depth alone did not consistently eliminate crossings.

## CH-118 — AVBD collision candidate certificates and retry (18 December 2026)

The resident fixed-bone solver used to walk the bounding volume hierarchy
for every point and edge at every contact refresh. The prototype cached
empty searches in a separate allocation. That saved 3.47 seconds of GPU
search work across the two Humerus scale Z commands in a paired experiment,
but added up to 130 MiB. One run failed at Hands. Free memory observed at
setup cannot guarantee capacity for subsequent work. A later run reproduced
the same budget error under contention without any extra certificate allocation.

### Conservative empty searches

The [candidate traversal](../tools/avbd_candidates/solver.patch) keeps the
smallest box gap among the subtrees pruned during an empty search. Those
subtrees cover every leaf, so the gap bounds the distance to every possible
candidate from below. A reached leaf sets the bound to zero. Let T accumulate
1.733 times the largest absolute component of shell displacement per refresh
plus a small numerical margin. Each box coordinate can move by at most that
component and 1.733 exceeds the square root of three. For a bound L recorded
at i, skip a search at j only when

    L > current_radius + k * (T[j] - T[i]) + 1e-9

Use k = 2 for self-collision and 1 against fixed obstacles. Equality, a
positive result or a depleted margin requires traversal. The original
adaptive radius, refit, narrow phase, multipliers and validation stay in force.
This argument covers the discrete refresh states. It assumes the same tree
membership and query order within one solver instance.

### Storage and restart

The [contact page](../tools/avbd_candidates/candidate_page.cuh) owns the
existing spill allocation. While contacts are resident it lends space for
the motion counter, previous positions and one double per query. The solver
checks the complete byte requirement before use. Small pages and moving
obstacles use the ordinary search. Every page access for contact records
invalidates the bounds before reading or writing the page on the solver
stream. The next eligible search initializes the storage and traverses all
queries. No bounds survive an export, spill or restart. Contact capacity,
the 10 GiB solver limit and the 256 MiB device reserve are unchanged.

The [one automatic retry](../src/anthroforge/application/skin_avbd_memory.py)
now also recognizes the exact owned-storage budget error with matching
failed-node evidence. A retry restores the accepted prefix with 2,097,152
contact slots. Each restored bundle retains its origin within the user
command. A prefix built before the interruption still gets fresh attachments,
even if the open project has an older layer with the same prefix. Explicit
cache sizes, cancellations and geometry errors retain their previous behavior.

### Verification

I compared the 0.6.3 solver with the updated resident solver on the same
right humerus project using an RTX 4080. A fresh build withheld all restart
records. After changing scale Z from 1.0 to 1.1, rebuilding Arms and shoulders
reused Torso and Head. The ordinary configuration used the certificate on
498 fresh and 364 rebuild refreshes. Solver-owned GPU peaks matched the
original at 9,524,762,348 and 9,528,161,004 bytes respectively.

For a controlled failure I used a 10,000-record page and injected the exact
budget error at Pelvis and legs after four validated checkpoints. The
automatic retry used the standard page and spilled twice. It finished in
about 130 seconds including the interrupted attempt. The subsequent small-page
rebuild ran all 364 refreshes without certificates. Geometry, attachments,
Final Skin and binary restart arrays matched the corresponding stock results
byte for byte. All recorded radius rows matched. Final topology checks passed
with zero self-intersections, outside vertices or intersecting bone triangles.
The [CUDA tests](../tools/avbd_candidates/test_candidate_page.cu) also cover
exact capacity, insufficient space, motion, radius changes and overwritten
contact storage.

These checks cover one project, one edit and a discrete contact policy.
GPU contention varied during the runs. The earlier paired timings describe
the prototype and do not establish a fixed speedup for this implementation.
The retry can still fail if the required contact workspace itself cannot fit.
