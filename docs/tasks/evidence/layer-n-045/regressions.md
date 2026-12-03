# Regression results for layered guides

The [December 2 mirror-pair qualification](mirrored-pair-release.md) and [rerun of the 106 historical checks](mirrored-pair-regressions.md) supersede the status below.

The development sweep recorded 2,744 passes, 266 failures and 23 errors. Fixtures and implementation changed during qualification. Two earlier file-level reruns were stopped after identifying a repeat-scheduling bug. Both previously stalled cases later completed successfully.

Of 155 earlier outstanding test names, 153 still existed when individually rerun. That run reproduced 121 failures. The later public-contract suite passed all 59 tests, including the new layer-aware replacements for two superseded assertions. The following 106 failures from the broader run have no later passing result. These figures describe distinct runs.

The 0.4.4 comparison uses exact test identifiers in the [previous qualification record](../../guided-vcp-044-implementation.md). Some older fixtures still call the removed stacking operations before reaching their other assertions. Those scenarios remain unverified under the layer model.

### December 2 follow-up

The mesh replacement mirror-plane case listed in the historical 0.4.4 group now passes. The old review expires on a plane edit and a fresh review remains applicable when the background skeletal guide publishes. The comparison below retains the original run counts. A separate [58-bone bilateral oblique check](../../layer-n-guides-045-implementation.md#bilateral-oblique-edit-on-the-58-bone-skeleton) reproduced a guide failure on the reflected side.

The original failure trace showed that the fresh review's only changed revisions were the downstream envelope and skeletal guide. Replacement jobs now observe their geometric inputs and mirror rules. The two replacement test modules passed 24 checks with the bounded guide fixture. They include an independent guide publication, a retarget that reads the republished guide, and a parent pose change during attachment rebind review. The portable authoring check moves the plane, requests a fresh review, explicitly rebuilds the guide and applies the same fresh token.

## Mirroring and dependency checks using stacking fixtures (4)

- `tests/test_assembly_stack_lifecycle.py::test_guided_mirrored_provider_maps_to_its_explicit_surface_instance`
- `tests/test_assembly_stack_lifecycle.py::test_inactive_stack_intent_does_not_block_unaffected_output`
- `tests/test_mirror_stacking.py::test_original_can_stack_against_another_tissues_mirrored_final_surface`
- `tests/test_mirror_stacking.py::test_unresolved_mirrored_layers_settle_and_retain_the_last_guide`

## Also recorded in 0.4.4 (56)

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
- `tests/test_tissue_target_regions.py::test_target_motion_updates_only_intrinsic_and_preserves_sources`
- `tests/test_tissue_target_regions.py::test_target_offset_uses_captured_surface_normal`
- `tests/test_view_framing.py::test_empty_group_frames_only_visible_descendant_geometry`

## Exercises removed pairwise stacking APIs or fixtures (46)

- `tests/test_assembly_stack_lifecycle.py::test_changed_provider_preserves_manual_stage_until_requested`
- `tests/test_assembly_stack_lifecycle.py::test_missing_provider_cannot_disappear_when_plan_is_explicitly_recalculated`
- `tests/test_assembly_stacking.py::test_changed_provider_recalculates_stack_without_rebuilding_intrinsic`
- `tests/test_assembly_stacking.py::test_missing_automatic_provider_blocks_only_final_and_repairs_without_source`
- `tests/test_assembly_stacking.py::test_same_provider_retains_accepted_stages_and_remaps_order_evidence`
- `tests/test_mirror_inspection.py::test_mirror_footprint_is_reflected_source_evidence`
- `tests/test_mirror_inspection.py::test_mirrored_geometry_findings_are_explicit_and_revision_qualified`
- `tests/test_mirror_inspection.py::test_mirrored_stage_comparison_and_point_evidence_do_not_change_anatomy`
- `tests/test_mirror_lifecycle.py::test_manual_tissue_mirror_uses_accepted_result_until_source_explicitly_evaluates`
- `tests/test_mirror_measurements.py::test_mirrored_tissue_stage_and_construction_measurements_roundtrip`
- `tests/test_mirror_stacking.py::test_every_tissue_stage_is_exact_reflection_and_shares_its_mesh`
- `tests/test_mirror_stacking.py::test_excluded_provider_intent_allows_rule_removal_and_survives_reactivation`
- `tests/test_mirror_stacking.py::test_mirror_domains_reflect_geometry_and_directions_and_exclude_own_instance`
- `tests/test_mirror_stacking.py::test_mirror_instances_never_become_task_writers`
- `tests/test_mirror_stacking.py::test_shifted_provider_does_not_override_incompatible_fixed_boundaries`
- `tests/test_snapshot_publication.py::test_derived_stacking_providers_are_relationship_changes`
- `tests/test_stacking_inspection.py::test_changed_provider_marks_footprint_stale`
- `tests/test_stacking_inspection.py::test_excluded_pair_has_no_effective_support_footprint`
- `tests/test_stacking_inspection.py::test_pending_order_does_not_claim_new_settings_as_accepted_effect`
- `tests/test_stacking_inspection.py::test_support_footprint_is_read_only_and_identifies_provider`
- `tests/test_stacking_inspection_view.py::test_frozen_stacking_report_keeps_order_and_material_footprint`
- `tests/test_stacking_inspection_view.py::test_stacking_evidence_displays_receiver_and_provider_with_matching_picks`
- `tests/test_stacking_leases.py::test_changed_stacking_inputs_match_fresh_native_sessions[provider]`
- `tests/test_stacking_leases.py::test_changed_stacking_inputs_match_fresh_native_sessions[receiver]`
- `tests/test_tissue_authoring_controls.py::test_discovery_allowance_invalidates_observed_scope_and_preserves_intrinsic`
- `tests/test_tissue_authoring_controls.py::test_explicit_pair_remains_available_within_group`
- `tests/test_tissue_authoring_controls.py::test_invalid_group_is_rejected_without_partial_edits[changes0]`
- `tests/test_tissue_authoring_controls.py::test_invalid_group_is_rejected_without_partial_edits[changes1]`
- `tests/test_tissue_authoring_controls.py::test_invalid_group_is_rejected_without_partial_edits[changes2]`
- `tests/test_tissue_authoring_controls.py::test_stacking_group_refreshes_pair_plan_without_rebuilding_inflation`
- `tests/test_tissue_dependencies.py::test_stacking_settings_invalidate_plan_and_inflation_preserves_base`
- `tests/test_tissue_region_editing.py::test_cancel_and_stale_draft_preserve_authored_relationships`
- `tests/test_tissue_region_editing.py::test_headless_rejects_unavailable_material_faces_and_stale_topology[regions0-]`
- `tests/test_tissue_region_editing.py::test_headless_rejects_unavailable_material_faces_and_stale_topology[regions1-]`
- `tests/test_tissue_region_editing.py::test_headless_rejects_unavailable_material_faces_and_stale_topology[regions2-old]`
- `tests/test_tissue_region_editing.py::test_native_region_side_lookup_excludes_generated_rims`
- `tests/test_tissue_region_editing.py::test_region_hover_pick_cancel_and_accept_are_coherent`
- `tests/test_tissue_relationship_integrity.py::test_failed_surface_is_skipped_automatically_and_rejected_explicitly[failed]`
- `tests/test_tissue_relationship_integrity.py::test_failed_surface_is_skipped_automatically_and_rejected_explicitly[pending]`
- `tests/test_tissue_relationship_integrity.py::test_independence_remaps_self_and_external_selected_region_references`
- `tests/test_tissue_stack_workflow.py::test_disabled_inflation_and_empty_crop_publish_own_output`
- `tests/test_tissue_stack_workflow.py::test_exclusion_roundtrip_and_reapplying_order_restore_the_guided_stack`
- `tests/test_tissue_stack_workflow.py::test_failed_stacking_displays_current_intrinsic_and_blocks_final_surface`
- `tests/test_tissue_stack_workflow.py::test_guided_stacking_creates_provider_first_dependencies`
- `tests/test_tissue_stack_workflow.py::test_manual_provider_keeps_accepted_output_until_explicit_evaluation`
- `tests/test_tissue_stack_workflow.py::test_stacking_only_change_keeps_intrinsic_and_reuses_unchanged_final`
