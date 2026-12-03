# Guided VCP implementation and qualification

Development takes place on `codex/guided-vcp-044` in the application checkout that supplied the 0.4.3 release. Before editing, 2,414 application, native, tool and test files matched the shipped source archive. The main project contains the approved design in `docs/tasks/guided-vcp-architecture.md`.

## Verified so far

- Built the Windows native library and ran exact surface geodesics between arbitrary face points. Covered crossing the diagonal of a coplanar quad, per-use placement and disconnected components.
- Ran the packaged 0.4.3 CLI and the development 0.4.4 CLI through import, wait and save on the same cube. The old envelope and new SCP guide both have 459 vertices and 914 triangles. The stored vertex arrays have SHA-256 `9a9a9bd5617030dcbb94935de0fb60e434c59ce4766c47ac9111590800612434`. The triangle arrays have SHA-256 `c79636d4a8624c26967c7e5653130b893dbc0700045e6df596f6ff4c60cc2c49`. The bone-only VCP guide shares the SCP result.
- Verified point and curve tissue generation using the ordinary Authoring create command. Moving the radial center onto a guide exposed a host-ray endpoint being treated as an obstruction. Excluding endpoint contacts inside floating-point tolerance restored CLOSED_BULK evaluation on the fixture. Guided paths supply endpoint tangents to the existing profile sweeper.
- Verified connected patch clipping across triangles and an excluded hole. Each corner reconstructs from its recorded guide face and barycentric weights. The measured material area matches the analytic area. A witness on the cut returns a diagnostic.

- Published the complete, audited VCP guide through ordinary Authoring. Two independently authored overlapping point tissues on the 459-vertex cube fixture changed 12 vertices on addition and 25 on a move. Deletion restored the first accepted contour exactly. On the 58-bone frozen external-oblique SECTION case the direct field and correction changed 731 of 13,385 guide vertices. The production whole-output auditor reported zero tissue and bone crossings and zero self-intersections. Minimum tissue clearance was 0.06825318 against 0.06324186 required.
- Moved pending/applied enclosure settings and portable checkpoints onto the document guide. Worker protocol 6 transports physical SCP contributor bitsets from the existing Qhull/remeshing old-face and old-vertex maps. A parent-crossing face carries both sides of the join. A new hull uses a bounded, oriented native nearest-point query restricted to the saved contributors. Tests distinguish two near-coincident sheets and recover through a triangle subdivision. A painted patch on a translated SCP recovered on revision 2 with unchanged authored coordinates.
- Previewed a three-stroke surface in public Authoring, rejected the unconnected version, clipped a 96-triangle patch, and generated an audited surface VCP. Canonical coordinates on parent triangle edges avoid spurious CDT slivers. A coincident rim with identical material addresses is welded in the physical collision adapter. Tissue authoring preserves its sampled two-sided layout.
- Bounded Windows Desktop smoke launched the source build with the saved cube project. The final smoke run reported no QML warnings. This is separate from portable, normal-launch release qualification.
- Final Skin public Authoring replay used Instant Meshes at 1,000 target quads, a 12-resolution tetrahedral proxy and the existing deformation/contact stages. Addition moved 428 Final vertices. Creation, movement and removal kept the topology asset, reference digest and triangle buffer unchanged. Maximum vertex error after removal was 1.11e-16 model units.
- Raw mixed-archive inventory and selected-skeleton prerequisite traversal now precede unsupported-VCP decoding. Both public import and Desktop accept an explicit guide-settings strategy. Selected roots keep remapped per-bone enclosure options. The focused suite currently has 12 passing cases, including mixed archives, retained legacy snapshots, geodesic geometry, recovery, patches and Authoring.

## Anatomical replay and engineering evidence

The bones-only extraction of `skeleton_all_reconstructed_muscles_v001` imported 33 authored bones. Their physical instances produced a 58-bone skeleton. Starting from this skeleton took 213.28 s to publish both guides. Its accepted SCP mesh has 13,009 vertices and 26,014 triangles. The bilateral test authored two external obliques from separate geodesic outlines and five rails per side, using the project's Y mirror plane.

The smaller left underlying muscle exposed a stacking projection error. Its maximum physical displacement was 0.05544 model units, but the old projected correspondence requested up to 1.7868 units on the cover. Seven triangles inverted. An area constraint on those triangles failed. Guided pairs now intersect their footprints on shared SCP triangles, transfer the provider's actual Base-to-Final vector and check signed clearance in material coordinates. A second check still examines transverse intersections of the complete physical surfaces. The biharmonic stiffness is integrated on the authored chart. Contact, inertia and published geometry use the clipped physical mesh. The footprint refiner splits long edges to match the requested resolution. Uniform subdivision had produced 25,313 vertices and exceeded the stacking budget after 364 s.

| Public Authoring operation on the 58-bone skeleton | Observed result |
| --- | --- |
| Set left external oblique above the smaller underlying oblique | All three muscle Final outputs and VCP guide revision 4 ready in 5.04 s |
| Increase underlying profile depths by 25% | 4.95 s including stacking and the whole-output audit. Exactly 12,662 of 13,009 vertices retained their coordinates. |
| Compare incremental result with a clean recomposition and audit | Maximum coordinate discrepancy 0.0 |
| Delete underlying tissue and undo | Removal took 1.24 s and changed 346 vertices. Undo took 0.034 s and restored every coordinate exactly. |
| Reverse order so the smaller tissue covers the larger | Blocked on a fixed attachment of covering face 38. The last accepted guide stayed available. |

The following sections come from the accepted three-tissue model. The cross-sections show the actual bone, muscle and envelope meshes. They contain the skeletal guide and three muscles only.

![Accepted three-muscle guide with two pelvic cross-sections](evidence/guided-vcp-044/layered-crest.png)

The fixed, single-muscle SECTION and SMOOTH replay compared the 0.4.4 candidate with the packaged 0.4.3 growth path on the same machine. Three runs per profile, including each geometry audit, gave 1.58–1.67 s for SECTION versus 18.42–30.98 s, and 1.57–1.63 s for SMOOTH versus 18.00–18.58 s. All six candidate outputs passed the outer audit. These timings exclude the initial SCP build and tissue creation. They do not establish a full-project performance result.

## Release qualification

The 0.4.4 desktop candidate launched with no arguments, a system-only PATH and no application environment variables. It displayed the Untitled window and exited normally. A separate clean-environment packaged Authoring run built SCP revision 1 and VCP revision 2, saved the project, and reopened it in the desktop smoke run.

The packaged example authors two overlapping SECTION_PROFILE surface muscles, a GEODESIC rim and a point-based bulk. All four Finals and the VCP guide pass. A second fixture authors two overlapping DISTRIBUTED surface muscles with zero requested clearance. For transverse intersections the solver now adds clearance inequalities for the complete intersecting face pair and repeats the physical check. The default-clearance case passes with the final collision and KKT checks enabled. A genuinely inadmissible mirrored extension leaves the last accepted guide intact.

Synthetic muscles supplied every new tissue record in the release tests. Legacy muscle documents are intentionally unsupported. Bones-only import was exercised using the original reconstructed skeleton.

### Batched updates

| Workload | Observation |
| --- | --- |
| Edit a surface muscle, edit a point muscle and delete a rim in one Authoring transaction | One VCP guide publication, revision 5 to 6. Batched 0.866 s, sequential 1.451 s. Both matched a clean rebuild exactly. Undo restored the original vertices. |
| Create eight independent guided muscles on the 58-bone skeleton | SCP revision stayed at 1. VCP guide revision advanced from 1 to 2. Only 96 of 13,009 guide vertices changed. Public Authoring took 2.264 s and agreed exactly with a clean solve. Packaged Authoring saved and reopened all eight muscle Finals. The test disables mirror inheritance on the eight independently placed muscles. |
| Create two point muscles in Final mode | One VCP guide job followed by one Final deformation job. The accepted topology, triangle buffer and deformation reference were preserved. The final skin moved at 455 vertices. |
| Edit three muscles in a 264-muscle numerical replay | 1.924 s batched, 5.616 s for three individually audited updates on the shipping native library. A preceding build measured 1.821 s and 5.828 s. All 264 tissues participated in each outer audit. One batch retained 13,308 of 13,385 original vertices and produced exactly the same coordinates as sequential and clean recomposition. |

The larger replay uses 58 physical bones, a frozen 13,385-vertex SCP shell and 264 synthetic lenticular muscle meshes. With matched geometry, the 0.4.3 worker spent 1,120.668 s across its accepted muscle stages. The baseline resumed once from a checkpoint after the temporary disk filled. The shipping 0.4.4 native library took 2.871 s for cold composition and 2.279 s for the independent whole-output audit. A preceding build took 3.028 s and 2.298 s. These timings exclude construction of the skeletal guide and creation of muscle material. The eight-muscle test above exercises the complete public Authoring and storage path.

### Release regressions

Manual skeleton transfer, fitted-shortcut invalidation, variant support refresh, retained repair inputs and native stacking diagnostics have dedicated regression coverage. Combined repair now records the guide revision used to generate Final geometry. A mirrored stacking failure remains terminal until an input changes. Guide-only publication preserves the existing topology and reference.

Surface layout is captured with its accepted guided footprint. Pending Manual edits preserve that chart for dependent tissue evaluation. Retargeting retains the chart and uses a checked surface role when existing bindings must be recaptured. Guided points support explicit creation through `construction.point.create` with `guided=true`. At a shared vertex, a translated guide retains the original material face when its three transformed corners and contributor proof still match.

### Qualification limits

The mixed NORMAL-shell and two-sided stacking regression fixtures still have rejected arrangements. On the AVBD cube they include a new-fold rejection and intersecting material bases. On a planar guide the corresponding tests also reproduced coincident bases or failed clearance. Giving the two sides opposite explicit orders exposed a conflict with a fixed cover attachment on both guide shapes. Such a rejection preserves the previous accepted guide. Branched, two-sided height smoothing initially failed the independent KKT check. A retry with cost scaling, iterative refinement and tighter internal solve tolerances now passes the original certificate. The checked-in smoothing and native stacking selection passed all 19 cases. The mixed-shell and opposite-side fixtures above remain open.

## Delivered 0.4.4 package and full-size public Authoring run

The executable in `dist/0.4.4/AnthroForge.dist` launched normally with a system-only PATH and all application overrides removed. The desktop opened the delivered eight-muscle project and exposed its project title in the accessibility tree. Packaged Authoring reopened the same project with all eight Finals and its accepted VCP guide. The packaged tissues example also completed with four accepted Finals.

The larger Authoring project used 58 physical bones and 264 newly authored curve VCPs. Each GEODESIC rail has two landmarks on the actual 13,009-vertex SCP guide. Sites are spatially distributed across the skeleton, with independent mirror settings. Eleven public transactions created 24 muscles each. Every group was saved, reopened and checked. Each transaction advanced the VCP guide once, from revision 1 through 12, and left the SCP guide at revision 1. All 264 muscle Finals are ready in `dist/0.4.4/58-bone-264-muscles.anthroforge`. The last batch was replayed from the saved 240-muscle checkpoint after a temporary write reported insufficient space. These intentionally sparse muscles exercise scale and persistence. The layered surface fixtures above exercise contact.

Starting from the saved 264-muscle project, the packaged app changed width and inflation depth on three existing muscles. The batched run retained revision 12 until commit and published revision 13. Publishing after each edit produced revisions 13, 14 and 15. Both paths and an independent clean recomposition produced identical vertices and triangle indices. Exactly 32 of 13009 guide vertices moved. End-to-end elapsed time including process launch, open, all three edits, auditing and saving was 19.000 s batched and 27.125 s sequential, one run each. In a separate control, changing the sectional profile depths on these curve VCPs left the accepted guide geometry and revision unchanged.

The packaged two-muscle Final-mode replay retained the topology asset, complete triangle index buffer, SCP revision and deformation reference. It moved 97 Final vertices by more than 1e-12 model units. Normal startup, saved-project UI opening, public Authoring, numerical geometry checks and archive CRC verification were performed separately.

### Regression suite status

The shipping release selection passed 178 of 178 tests. The repository-wide verification started before the last fixes and recorded 2,949 passes and 81 failures. All 81 failure cases were checked again on the shipping implementation, including the updated guided-surface independence case. Twenty passed and 61 failed. Twenty of the remaining failures explicitly request a VCP from a construction that the new format rejects. The remainder include two-sided and mixed-shell stacking, wait timeouts, flat Qhull fixtures and inspection or workflow expectations. No legacy VCP conversion was introduced. Full-suite qualification remains open.

<details><summary>Cases still failing in the shipping recheck</summary>

- `tests/test_evaluation_batches.py::test_full_evaluation_crosses_pose_geometry_boundaries`
- `tests/test_fiber_support_overrides.py::test_explicit_tissue_support_is_not_a_routing_obstacle[LOCAL_SURFACE]`
- `tests/test_fiber_support_overrides.py::test_explicit_tissue_support_is_not_a_routing_obstacle[SMOOTH_SHAPE]`
- `tests/test_material_pins.py::test_manual_membrane_keeps_pin_snapshot_until_explicit_evaluation_and_saving`
- `tests/test_material_pins.py::test_protection_edit_on_moved_fiber_preserves_shape_bindings_and_undo`
- `tests/test_material_pins.py::test_structural_rows_remain_exact_after_refinement_without_pinning_neighbors`
- `tests/test_mesh_replacement.py::test_mirror_aliases_are_valid_review_inputs_and_plane_changes_stale_the_review`
- `tests/test_mirror_inspection.py::test_original_footprint_can_inspect_a_mirrored_final_provider`
- `tests/test_primitive_lifecycle.py::test_pending_shape_edit_survives_scp_transform`
- `tests/test_publication_frontier.py::test_creating_support_before_next_fibers_settles_without_rebuilding_sources`
- `tests/test_reconstruction_stages.py::test_fiber_stage_excludes_support_bone_construction`
- `tests/test_routed_surface_consumers.py::test_downstream_fiber_retains_dense_material_capture_during_routing[CUSTOM-TISSUE_BASE]`
- `tests/test_routed_surface_consumers.py::test_downstream_fiber_retains_dense_material_capture_during_routing[CUSTOM-TISSUE_FINAL]`
- `tests/test_routed_surface_consumers.py::test_downstream_fiber_retains_dense_material_capture_during_routing[PIQP-TISSUE_BASE]`
- `tests/test_routed_surface_consumers.py::test_downstream_fiber_retains_dense_material_capture_during_routing[PIQP-TISSUE_FINAL]`
- `tests/test_routed_surface_consumers.py::test_target_region_uses_same_adaptive_material_service_without_rebinding`
- `tests/test_routed_surface_material.py::test_exact_fiber_surface_bindings_survive_growth_shrink_and_reopen[CUSTOM]`
- `tests/test_routed_surface_material.py::test_exact_fiber_surface_bindings_survive_growth_shrink_and_reopen[PIQP]`
- `tests/test_routed_surface_material.py::test_exact_fiber_surface_bindings_survive_undo_redo[CUSTOM]`
- `tests/test_routed_surface_material.py::test_exact_fiber_surface_bindings_survive_undo_redo[PIQP]`
- `tests/test_scp_splitting.py::test_split_keeps_a_geometric_child_attached_to_the_first_segment`
- `tests/test_scp_splitting.py::test_split_roundtrip_and_redo_keep_shared_control`
- `tests/test_segment_chain.py::test_unstable_membership_rejected_but_whole_target_deformation_allowed`
- `tests/test_shared_curves.py::test_consumer_move_does_not_move_source_or_other_consumer`
- `tests/test_shared_curves.py::test_shared_source_edit_updates_both_consumers`
- `tests/test_shortcut_geometry_barriers.py::test_surface_override_waits_for_parent_geometry_without_pose_batch_deadlock`
- `tests/test_shrinkwrap.py::test_target_movement_updates_geometry_and_deletion_is_blocked`
- `tests/test_skin_job_lifecycle.py::test_cancellation_and_undo_do_not_publish_half_a_skin_build`
- `tests/test_skin_job_lifecycle.py::test_superseded_skin_job_and_history_use_their_own_captured_settings`
- `tests/test_skin_job_lifecycle.py::test_undo_during_skin_build_requires_explicit_redo_to_restart`
- `tests/test_skin_jobs.py::test_envelope_findings_are_advisory_and_owned_by_accepted_revision`
- `tests/test_tissue_anchor_material.py::test_radial_material_keeps_angular_identity_instead_of_source_point_only`
- `tests/test_tissue_authoring_controls.py::test_clearing_group_restores_automatic_stacking_and_undo`
- `tests/test_tissue_group_lifecycle.py::test_edit_supersedes_running_group_and_undo_redo_restores_complete_results`
- `tests/test_tissue_group_lifecycle.py::test_pending_single_final_restarts_when_planning_can_change_its_group`
- `tests/test_tissue_inspection_geometry.py::test_cropped_comparison_uses_material_correspondence[False]`
- `tests/test_tissue_inspection_geometry.py::test_cropped_comparison_uses_material_correspondence[True]`
- `tests/test_tissue_inspection_view.py::test_changing_stage_clears_points_from_the_previous_surface`
- `tests/test_tissue_inspection_view.py::test_stage_inspection_picking_and_cancel_do_not_edit_anatomy`
- `tests/test_tissue_material_state.py::test_retained_final_keeps_previous_material_resources_when_intrinsic_changes`
- `tests/test_tissue_mixed_stacking.py::test_surface_shells_stack_in_both_roles_with_exact_backing[False-True-False]`
- `tests/test_tissue_mixed_stacking.py::test_surface_shells_stack_in_both_roles_with_exact_backing[False-True-True]`
- `tests/test_tissue_mixed_stacking.py::test_surface_shells_stack_in_both_roles_with_exact_backing[True-False-False]`
- `tests/test_tissue_mixed_stacking.py::test_surface_shells_stack_in_both_roles_with_exact_backing[True-True-False]`
- `tests/test_tissue_relaxation.py::test_curve_relaxation_pins_backing_and_endpoints[GEOMETRIC]`
- `tests/test_tissue_relaxation.py::test_curve_relaxation_pins_backing_and_endpoints[STATIC_PBD]`
- `tests/test_tissue_relaxation.py::test_point_geometric_relaxation_resolves_its_anchor_surface`
- `tests/test_tissue_relaxation_quality.py::test_intersecting_pouch_publishes_current_output_and_preserves_backing`
- `tests/test_tissue_routing.py::test_automatic_tissue_obstacle_routes_and_exclusion_restores_straight_path`
- `tests/test_tissue_routing.py::test_manual_tissue_obstacles_follow_final_surface_revisions`
- `tests/test_tissue_stack_groups.py::test_group_does_not_remove_a_true_attachment_cycle`
- `tests/test_tissue_stack_groups.py::test_group_failure_retains_final_and_displays_current_intrinsic`
- `tests/test_tissue_stack_groups.py::test_manual_member_keeps_final_until_explicit_evaluation`
- `tests/test_tissue_stack_groups.py::test_opposite_side_orders_publish_complete_bundles_and_roundtrip`
- `tests/test_tissue_stage_topology.py::test_tissue_retains_accepted_stage_diagonals_during_recalculation[base]`
- `tests/test_tissue_stage_topology.py::test_tissue_retains_accepted_stage_diagonals_during_recalculation[rest]`
- `tests/test_tissue_target_regions.py::test_constraint_target_material_survives_tissue_compaction`
- `tests/test_tissue_target_regions.py::test_historical_binding_captures_its_own_parent_pose`
- `tests/test_tissue_target_regions.py::test_target_motion_updates_only_intrinsic_and_preserves_sources`
- `tests/test_tissue_target_regions.py::test_target_offset_uses_captured_surface_normal`
- `tests/test_view_framing.py::test_empty_group_frames_only_visible_descendant_geometry`

</details>
