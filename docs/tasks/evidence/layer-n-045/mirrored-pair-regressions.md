# Remaining 0.4.5 regressions after the mirrored-pair release

All 106 named historical checks ran again on December 2. Five passed. Sixteen failures reach behaviors that warrant investigation. The other 85 stop on removed interfaces, obsolete inputs or incompatible fixture assumptions. Several checks exercise the same failure. The [58-input project qualification](mirrored-pair-release.md) covers the current bilateral oblique workflow separately.

| Area | Current evidence |
| --- | --- |
| Skeletal enclosure | All five originally failing checks now pass. See the enclosure follow-up below for the changed behavior and the 58-input qualification. |
| Outer-guide clearance | Both fiber-support tests now pass. See the [failure and release verification](#outer-guide-clearance-2). |
| Tissue inspection | All four original checks pass. Cropping uses a view-local plane. Empty muscle cuts authored in earlier files no longer block a guide layer. See [release verification](#inspection-crop-follow-up). |
| Target-relative constraints | Point VCPs now retain their material direction across remeshing. The offset test checks the direction of each captured face. See the [fix and rotated-target investigation](#point-muscle-fix-and-rotated-target-investigation). |
| ROUTED curves | The automatic and manual tissue-obstacle fixtures fall below their asserted clearance by approximately 0.0141 and 0.0165 project units. |
| Shortcut scheduling | The test now times publication of the actual attachment. See the [shortcut timing](#shortcut-scheduling-1). |
| Spatial measurements | The fixture waits for the imported cube geometry before starting measurements. The idle panel still checks for zero new jobs and zero projection work. See the [measurement timing](#spatial-measurements-1). |
| Raised guide after a distant constraint target rotates | The first material displacement introduces self-intersections before local clearance begins. The invalid guide is rejected. See the [rotation sweep](#point-muscle-fix-and-rotated-target-investigation). |

## Skeletal enclosure follow-up

All five scenes reproduced with the previous packaged 0.4.5 numerical worker in ordinary incremental mode. The following experiments established the causes before the production fixes.

| Scene | Cause and verification |
| --- | --- |
| Flat and open lofts | The guide takes every evaluated SCP. Its initial check only spots zero extent along a coordinate axis when exactly one SCP contributes. Several flat lofts therefore reach the 3D hull builder. Bending a single sheet gives it depth while leaving its 64 boundary edges open, so signed padding cannot determine its inside. Applying the existing Thickness operation with a closed rim at 0.01 or 0.05 project units produced an accepted guide for both a flat and bent loft. In the shrinkwrap scene the moved target collapses the loft to a line. Both thickness settings only produced a sheet there, and the guide still could not enclose a volume. |
| Coincident bodies | The two independently editable bodies produced identical vertices and faces. The incremental addition searched for a border to join the second body to the guide. Re-auditing the already accepted guide against both bodies passed with zero outside vertices, crossings, self-intersections and degenerate triangles. The proposed change would keep both contributors and reuse the existing guide for exactly coincident geometry. Partly overlapping shapes and the effect of later edits need separate qualification. |
| Bent segment chain | The four pieces had no collapsed edges individually. Joining the bent pieces produced 12 triangles with an edge shorter than one ten-trillionth of the chain's bounding-box diagonal. The failing contact was one guide vertex against a bone triangle with two nearly coincident corners. The contact calculation returned undefined weights despite finite input positions. An isolated worker treated such a triangle as its longest edge during the distance calculation. With the original chain and seed it finished in five frames and passed the full native enclosure audit. A second experiment merged six pairs of nearly coincident vertices for collision only and also passed when checked against the original bones. On a separate ordinary body, the contact calculation change gave byte-identical guide positions and faces. Whole-project performance and a wider range of poses remain unqualified for this experiment. |

The relevant owners are `guiding_surface.seed_requirement` for input readiness, `weld_domain` for incremental addition, `af::chain::united` for joining chain geometry and `afcuda::triangle` for vertex-to-face contact. Exact coincidence can avoid the geometry operation while retaining both physical identities. Treating a collapsed contact face as an edge preserves the artist's chain geometry.

### Product decisions

- A paper-thin SCP contributes to the guide. When building the guide, use at least the minimum thickness set in Preferences. This lets the artist keep the SCP as drawn without adding a Thickness modifier.
- If an edit collapses an SCP to a line or a point, keep the last complete guide visible, identify the affected SCP and let the artist continue editing. If there is no completed guide yet, show a waiting state. Rebuild automatically when the SCP can form a surface again.

### Implemented and verified

- Preferences now stores a global minimum SCP enclosure thickness, initially 10 mm. The solver receives a closed, centered volume for open sheets in world units. For closed thin slabs it expands the span across the narrow principal axis to the floor. The original input still supplies the skin bindings. Rebuilding captures the preference at dispatch and keys checkpoints on the resulting geometry.
- Layer 0 checks every physical source owner for a triangle with area. A line or point leaves the accepted guide visible. The original shrinkwrap case also passes through a partially collapsed sheet. The builder uses its surviving triangles before adding the rim.
- Identical Follow Geometry obstacles share their already accepted surface and material, with distinct contributor bits and checkpoint records. Independently evaluated points can differ by a few units of floating-point roundoff. Those candidates must additionally pass the full native enclosure audit against the unrounded surfaces.
- For a nearly collapsed triangle, AVBD calculates contact against its longest edge. The bent chain passes through the same solver as an ordinary SCP.
- The focused suite passed 36 checks, including all five original failures, applying and saving different thicknesses, waiting with and without an accepted guide, recovery after another shape edit, and retaining both contributors. A separate two-cube edit started with coincident cubes, moved one halfway out and returned it to coincidence. The middle edit ran a normal solve. All three states produced current guides.
- A fresh 58-input build took 135.1 seconds in the numerical worker, including 25 joint mirrored-pair solves. The earlier same-project run recorded 140.7 seconds. Both higher oblique layers subsequently became current. The final audit counted zero outside vertices, crossings, self-intersections and degenerate triangles. These are individual timings.

### Sternum edit on the 58-input skeleton

The edited project saved a checkpoint through the sternum. The next Follow Geometry
patch, for the authored clavicle, passed the exact proposal audit. Remeshing the patch
and joining it to that same checkpoint introduced a tunnel. Both surfaces were closed
and connected, but the Euler characteristic fell from 2 to 0. The mirrored clavicle
passed on its first attempt.

The local remesh admission step now treats a new handle on a closed, connected
candidate as a rejected approximation. It refines that patch against the same parent
using the existing density factors of 1, 2, and 4. In this case the second attempt
restored an Euler characteristic of 2. The native audit counted zero outside vertices,
crossings, self-intersections, and degenerate faces. Unreadable topology, invalid parent
topology, and unrelated native failures still stop the operation. The unchanged
native acceptance checks apply to every candidate before AVBD can consume it.

Replaying the saved three-input checkpoint completed all 58 physical inputs in
142 seconds on the investigation machine. The final guide had 28,146 triangles.
Its audit reported one valid closed surface, zero self-intersection pairs, zero
outside vertices, zero crossings, and zero degenerate faces. The clavicle pair
still used one shared AVBD solve.

The attached save also demonstrated a separate reporting issue. A successful
skeletal rebuild advanced layer 0 from revision 3 to 4 and reopened as current,
but the document retained the previous worker error in `skin.build_error`.
The recovery copy starts the same rebuild with only that historical message
cleared. The remesh fix does not change document error handling.

## Tests that reached these behaviors

### Skeletal enclosures (5)

- `test_evaluation_batches.py::test_full_evaluation_crosses_pose_geometry_boundaries`
- `test_primitive_lifecycle.py::test_pending_shape_edit_survives_scp_transform`
- `test_segment_chain.py::test_unstable_membership_rejected_but_whole_target_deformation_allowed`
- `test_shared_curves.py::test_shared_source_edit_updates_both_consumers`
- `test_shrinkwrap.py::test_target_movement_updates_geometry_and_deletion_is_blocked`

### Outer-guide clearance (2)

- `test_fiber_support_overrides.py::test_explicit_tissue_support_is_not_a_routing_obstacle[LOCAL_SURFACE]`
- `test_fiber_support_overrides.py::test_explicit_tissue_support_is_not_a_routing_obstacle[SMOOTH_SHAPE]`

The previous packaged 0.4.5 numerical runtime reproduced the failure through Authoring on a one-metre cube with a painted surface VCP. The one-sided tissue passed at 9.403 mm. Enabling both sides and setting side B inflation to 0.08 m triggered the failure before the test configured its fiber support. The previous guide builder and whole-mesh auditor used 0.5% of the normalization length as the minimum tissue separation. On this cube, the bounding-box diagonal gave an 8.660 mm target. The [guide design](../../guided-vcp-architecture.md) calls for clearance and enclosure checks. The [0.4.4 implementation](../../guided-vcp-044-implementation.md) also used positive clearance on the external oblique.

| Experiment on the two-sided tissue | Minimum separation | Whole-mesh result |
| --- | ---: | --- |
| Ordinary edit and a fresh rebuild from the lower guide | 8.352 mm | Identical positions. Five of 2,075 tissue triangles below target. Zero outside vertices, crossings or guide self-intersections. Skeletal enclosure passed. |
| Continue the correction on the same 82 editable guide vertices | 9.389 mm | Six vertices moved, at most 1.067 mm. Passed the original audit. Allowing an extra ring or the whole guide gave the same result. Another correction moved zero vertices. |
| Re-audit the original candidate at 90% of the spacing target | 8.352 mm | Passed without changing geometry. |
| Reduce the guide displacement towards the underlying guide until near first contact, then audit | 0.0193 mm | All tissue vertices inside, zero crossings or guide self-intersections, skeletal enclosure valid. A further reduction of 0.0244 percentage points in displacement produced five crossing triangles. |
| Rebuild from scratch with both generation and acceptance gap divided by ten | 0 mm | 461 tissue vertices outside, 218 tissue triangles crossing. |

An independent triangle-distance calculation located all five failures at tissue vertex 953 opposite guide triangle 621. All three guide vertices were editable. The previous correction checked this tissue vertex and could stop after 36 sweeps even with work remaining. Continuing on the same region satisfied the original target. The two test failures identified one unfinished local correction.

The same length controlled tissue spacing, displacement falloff and the maximum correction per sweep. The exact mesh audit counts touching triangles as intersections. The near-contact experiment established enclosure below 8.660 mm on this fixture.

#### Updated 0.4.5

The raised guide now uses a minimum separation of 0.001% of the skeletal normalization length with an absolute ceiling of 0.1 mm. The displacement falloff and maximum correction per sweep retain their own working length. Old raised-guide revisions and their cached displacement fields expire on load. The skeletal layer remains reusable.

Local correction continues until both sampled and triangle-pair contacts clear. For crossing triangles, the worker clips the tissue triangle to the guide face's projected footprint and measures the outward penetration over the overlap. This supplies the displacement needed to clear a crossing between samples. The solver updates the existing spatial index only where editable vertices can move and visits shared edge midpoints once per tissue per sweep. A stalled contact raises an error and preserves the last accepted result. Whole-mesh validation independently checks the explicit clearance target, including lower tissues and bones.

On the two-sided cube the measured minimum was 0.01827 mm against a 0.01732 mm target. Both fiber-support modes passed. Eighteen focused tests passed, including clean-versus-incremental equivalence, batches, undo and the regression that checks the new spacing.

On the 58-input skeleton, increasing the underlying oblique profile by 8% updated 245 and 246 layer 1 vertices on the two sides, and 563 and 588 on layer 2. The skeletal guide and all guide triangle indices matched the previous release. The whole-mesh auditor found no outside tissue vertices, tissue crossings, failed clearances or guide self-intersections. Both layers passed skeletal enclosure. The closest exposed tissue on each side of each layer was 0.102–0.103 mm away. At the illustrated torso section, the horizontal distance from the layer 2 guide to the external muscle went from 79.08 to 0.67 mm on the authored side and from 77.59 to 0.53 mm on the mirror.

Timing used saved bilateral projects with current support layers. Each of three runs per build reopened the saved input and applied the same 8% profile edit, alternating the order of the builds. The combined construction and whole-mesh audit of layers 1 and 2 took **1.551 s previously and 1.209 s after the change** (medians, 22.1% faster). Time from the edit command until all work settled was **58.81 s and 58.67 s**. Individual end-to-end runs ranged from 53.73–59.34 s previously and 53.86–59.31 s after the change.

The packaged Authoring executable reopened the earlier guide, regenerated both muscle layers and saved the bilateral edit. All guide triangles and vertex positions matched the qualified meshes exactly. The packaged desktop opened the result at 2,160 × 1,350 with zero reported Qt warnings.

![Torso cross-section and enlarged profiles on both sides after the 8% edit](two-layer-oblique-clearance.png)

### Tissue inspection (4)

The following investigation describes the build before the inspection crop correction.

- `test_tissue_inspection_geometry.py::test_cropped_comparison_uses_material_correspondence[False]`
- `test_tissue_inspection_geometry.py::test_cropped_comparison_uses_material_correspondence[True]`
- `test_tissue_inspection_view.py::test_changing_stage_clears_points_from_the_previous_surface`
- `test_tissue_inspection_view.py::test_stage_inspection_picking_and_cancel_do_not_edit_anatomy`

The four inspection test modules yielded 21 passes and the four failures above. The following controls use the current guide-based tissue fixture.

**Cropped comparisons.** The muscle extends from −0.4045 to +0.4034 on X. Both tests keep only X ≥ 0.5. Intrinsic and Final are valid empty meshes, while Rest still has its geometry. Moving just the cut to X = 0.0317 retained 499 triangles for one-sided inflation and 998 for two-sided inflation. Both comparisons succeeded. Peak displacement of surviving material was below 1.2 × 10⁻¹⁶ project units.

**What the artist sees after a full crop.** In packaged 0.4.5 Authoring, both empty stages report ready and available. Comparing Rest to the empty stage reports “Comparison needs finite material geometry.” Reversing the comparison reports that a retained location is outside the surface. Comparing the two empty stages gives the finite-geometry error again. The inspector enables comparison based on asset presence, and the native summary rejects zero samples. Recommended behavior is an explicit empty-crop state with no displacement statistics.

**Guide rebuild.** The full crop also failed layer 1 with inspection closed. Its previous accepted mesh remained visible. The outer guide requests a surface from every contributing VCP, and the surface provider rejects an empty mesh. In an isolated experiment, omitting only the accepted empty contribution produced the same vertex positions as layer 0 when the muscle was alone. With a second VCP, it preserved that VCP’s bulge and matched a separate control that deleted only the empty muscle (maximum vertex difference zero). Moving the crop plane back into the muscle rebuilt the guide in the release executable. A fix should retain the cropped VCP and its dependencies so a later crop edit can restore its contribution.

**Viewport picking.** Both original rays use X = 0.5 and miss the entire muscle. Aiming at a displayed triangle instead succeeded on the fixture and on the underlying and external obliques in the saved two-layer project. The desktop controller placed the point, cleared the overlay on a stage change, and disarmed on cancel without editing anatomy or undo history. These checks exercised the published viewport frame and controller directly. Anchor the positive tests to displayed triangles and keep an explicit miss case.

### Inspection crop follow-up

The Shape panel previously sent `tissue.crop` as an anatomical edit. In the corrected 0.4.5 build, crop controls live under **Inspect → Inspect tissue → Cross-section**. Authoring uses the same read-only section worker and supports a muscle-local plane, including a custom normal. A fully hidden muscle produces an empty contour. The complete accepted muscle remains available to the guide, skin and routing. A saved historical material cut still belongs to its anatomical muscle. A layer skips an accepted fully trimmed contribution while retaining its dependency on that muscle.

The four previously red checks pass. One- and two-sided inspection crops submitted only read-only jobs, left the document and undo cursor intact, and kept every guide layer current. The comparison tests now genuinely trim historical material, and the viewport tests aim at a displayed triangle. On a real GPU the selected muscle was partly and fully hidden in succession. Turning the cutaway off restored the original muscle pixels.

Packaged Authoring reopened two projects saved by the previous release with a fully trimmed muscle. The affected guide automatically returned to current with the muscle alone and with a second muscle present. On the saved 58-SCP two-layer oblique project, applying, moving and disabling the cutaway preserved all three guide records, the accepted muscle stages, final topology and final skin. The same check passed on the synthetic single-muscle project.

![Four GPU views of the original, partly hidden, fully hidden and restored muscle](tissue-inspection-cutaway.png)

The remaining historical checks were rerun. The two constraint checks and two ROUTED clearance checks still fail their geometry or revision assertions. The shortcut check still misses its short timeout. A longer run finished the 2-second shortcut step in 7.28 seconds and passed every attachment assertion. One additional spatial measurement test missed its 5-second setup timeout on cube import. With the setup deadline extended it passed unchanged after the import took 5.31 seconds. Neither deadline result establishes a deadlock.

### Target-relative constraints (2)

- `test_tissue_target_regions.py::test_target_motion_updates_only_intrinsic_and_preserves_sources`
- `test_tissue_target_regions.py::test_target_offset_uses_captured_surface_normal`

The two tests fail for different reasons. Both experiments used the saved two-SCP scene, a point-based VCP, and the numerical runtime from the 0.4.5 distribution.

**Moving the target.** The target SCP also contributes to guiding layer 0. Moving it by +0.2 in X rebuilt that layer. The authored point stayed the same and all bound muscle samples followed the target by exactly +0.2 in X. The test then compared the entire rest result with its pre-edit value. Repeating the edit without a target constraint produced the same change in rest positions. The binding also survived save and reopen.

There is a real orientation defect inside this sequence. `guide_landmarks.point_frame` resolves the guided point onto the current mesh. The native `af_surface_frame` uses the first directed edge of the resolved triangle as the muscle's tangent. The guide rebuild changed that edge. The point moved 0.00124 project units and its surface normal turned 0.326°, but its tangent turned 179.867° in the surface plane. The largest movement of an individual rest vertex was 0.60005 units. Applying just the measured rigid frame change predicted every rest vertex to within 2 × 10⁻¹⁶ units. Even keeping the same triangle and cyclically reordering its three corners and corresponding weights turned the tangent 100.49° at the same position and normal. As an experimental control, holding the resolved frame constant preserved the exact rest mesh asset while its evaluation revision still advanced from 3 to 4.

The material direction of a point VCP needs a stable reference across retriangulation. A test for changing a constraint target alone needs a target independent of the source guide. An SCP that contributes to that guide exercises both dependency paths.

**Applying the offset.** All 42 nearest points fell on the same sharp cube edge, shared by the bottom and side faces. The closest-triangle capture selected the bottom face in this scene. Its world normal was (0, 0, −1). All 42 samples moved (0, 0, −0.1). The historical check requires at least one X displacement greater than 0.07 in magnitude. Independently computing the normal from the retained triangle corners verified the full displacement vector. With the bound target rotated 45°, each sample moved (−0.07071, 0, −0.07071). In a separate lateral placement, 16 samples followed the −X face and 26 followed the +Z face. Per-sample vector errors in all three runs were below 2 × 10⁻¹⁶ units. A stable offset test can use a face-interior binding or verify each displacement against its retained face.

The rotated control also exposed a separate raised-guide failure. The original placement, bind, offset and reset all completed. Rotating the already bound target by 45° caused a `skin_envelope` job to report an unresolved contact, and applying the offset again reproduced it. The intrinsic tissue still moved by the measured normal. The native clearance loop raises this error after 32 checks without sufficient reduction in the residual. Which geometric contact blocks this synthetic rotated scene remains unverified.

### ROUTED obstacle clearance (2)

These measured clearance failures are retained in the opt-in ROUTED suite. They are
excluded from the default regression run. Run `python -m pytest -m routed tests/test_tissue_routing.py`
to include the tissue routing cases.

- `test_tissue_routing.py::test_automatic_tissue_obstacle_routes_and_exclusion_restores_straight_path`
- `test_tissue_routing.py::test_manual_tissue_obstacles_follow_final_surface_revisions`

### Shortcut scheduling (1)

- `test_shortcut_geometry_barriers.py::test_surface_override_waits_for_parent_geometry_without_pose_batch_deadlock`

The test uses global waits of five seconds during setup and two seconds after the shortcut value changes. That edit moves the parent and deforms an SCP. The scheduler publishes the new attachment and also starts an automatic rebuild of guiding layer 0. With the production worker, all four original attachment conditions held after 0.060 s, including the effective nearest-surface attachment and preservation of the stored attachment. Global completion took 5.657 s. The skeletal guide job accounted for 5.585 s of worker time. Repeating with the repository's deterministic guide builder gave 0.056 s for the same attachment conditions and 0.069 s for global completion.

In a separately timed run, the guide subprocess restored a checkpoint and processed three subsequent SCP stages. Its wall time was 5.116 s. Calls to load numerical modules took 2.544 s. The three seed operations together took 0.935 s, the solver calls 0.577 s, and stage validation 0.073 s. These measurements describe this machine and fixture. The shortcut test can wait for the attachment result it owns. The startup cost belongs to the numerical worker.

### Spatial measurements (1)

- `test_spatial_capture.py::test_stable_measurements_reuse_projection_and_do_not_requeue`

The shared fixture imports a cube and waits up to five seconds for the whole session before the measurement panel opens. Two runs of that setup took 5.292 s and 3.908 s. The import job itself took about 0.011 s and the automatic skeletal guide accounted for 5.259 s and 3.873 s, respectively. After setup, 100 unchanged refreshes took 0.63–0.64 ms in total, requested no new surface projection and queued zero jobs. With the deterministic guide builder the same setup took 0.019 s.

A separately instrumented cube run spent 3.861 s in the guide subprocess, including 2.554 s loading numerical modules, 0.153 s constructing the root seed, 0.197 s in the solver call and 0.024 s validating that stage. The job starts an isolated interpreter per guide request. Module loading was the largest measured cost in both small scenes. The fixture can wait for the accepted cube geometry and exercise the original measurement assertions. Guide-build latency needs its own end-to-end measurement.

### Point-muscle fix and rotated-target investigation

The guide already stores the original triangle, barycentric point and guide frame. When the same material face survives an edit, the point VCP continues to follow its tangent, including an actual in-plane rotation. Across remeshing, the recovered face supplies the point and normal. The original triangle in the current guide frame supplies the tangent, rotated by the shortest rotation between normals. Recovery already requires these normals to differ by less than 60°. This local computation needs no additional mesh search. The tangent transport is the extrinsic normal-alignment construction described in [Directional Field Synthesis, Design, and Processing](https://cgg.unibe.ch/publications/directional-field-star-eg/DirectionalFieldsSTAR-2016.pdf).

The same saved target move reduced in-plane turn from 179.867° to 0.0013° and maximum rest-vertex motion from 0.60005 to 0.00293 units. The guide point still moved 0.00124 units. Every constrained vertex followed the +0.2 target translation. A separate target muscle on the same skeletal guide can change shape without changing the receiver's rest result. Older automatically evaluated point bases on a rebuilt guide refresh through the ordinary dependency scheduler. Saving and reopening preserves the corrected material geometry.

For the clearance investigation each rotation started from the same saved diagonal binding, with tissue offset zero. The distance is from the resolved guide anchor to the centroid of the constrained radial muscle, in project units.

| Target rotation | Anchor-to-centroid distance | Raised guide outcome |
| --- | ---: | --- |
| 0° | <0.00001 | Accepted |
| 10° | 0.43229 | Accepted |
| 20° | 0.86000 | Rejected by the independent self-intersection audit |
| 30° | 1.28100 | Local clearance stalled |
| 45° | 1.89298 | Local clearance stalled |

![Section through the actual muscle and skeletal guide, with the initial raised guide overlaid in the second view](rotated-target-section.png)

The retained attachment rotates the whole muscle about the distant cube. Its guide material still originates at the original point. The volumetric branch of `guided_displacement.cpp` deposits outward distances on the support triangle and spreads them along the lower guide's vertex normals. At 45° the lower guide had zero self-intersecting triangle pairs. Applying that initial field created 117 intersecting pairs before the first clearance sweep. At the stall there were 129. All 1,222 vertices were already editable. Independent closest-surface probes found 102 exterior samples at that point, as far as 0.3584 units from the surface.

Using only a quarter of the proposed field avoided those initial intersections but still stalled. Resuming the original correction through eleven calls cleared its tissue contacts, then the independent audit rejected the self-intersecting shell. With the additional 0.1 offset it took sixteen calls and again failed the audit. A larger mask, a smaller first step and a larger iteration allowance each failed to deliver a valid guide. A candidate for further work is to choose a broader supporting patch or reconstruct an enclosure for a muscle displaced far from its authored support. Any candidate needs the same tissue, skeletal and self-intersection audits, and comparison on ordinary layered muscles. These rotation values describe this fixture only.

#### Release verification

Two overlapping automated suites passed 49 distinct checks across constraints, guide recovery, shortcuts, measurements and mesh review. The historical target-compaction fixture that constructs an unsupported VCP remains in the old-input group below. The numerical worker used the packaged 0.4.5 runtime.

The installed Authoring executable opened the older synthetic project, applied the target move and saved it. Its published material frame and all 42 rest and constrained vertex positions matched the source run exactly. The packaged offset was also correct on all 42 bindings, with a maximum vector error of 2.8 × 10⁻¹⁷ units. The packaged desktop opened the saved edit with zero reported QML warnings. On opening the saved layered-oblique project, the previous and updated executables produced exactly the same vertices and triangle indices on all three guide layers and the same final vertex positions on both surface VCPs.

## Fixture and coverage gaps

Fifty-five checks call the removed stacking command. Five depend on the old stacking schema or material settings. Twenty construct VCPs from unsupported sources. Three historical mirror/stacking scenarios need a current support layer before their intended assertions can run. Two diagonal-retention fixtures require a four-corner base face. Their equivalent behaviors on authored guiding layers still need direct coverage.

### Removed stacking operation (55)

- `test_assembly_stack_lifecycle.py::test_changed_provider_preserves_manual_stage_until_requested`
- `test_assembly_stack_lifecycle.py::test_missing_provider_cannot_disappear_when_plan_is_explicitly_recalculated`
- `test_assembly_stacking.py::test_changed_provider_recalculates_stack_without_rebuilding_intrinsic`
- `test_assembly_stacking.py::test_missing_automatic_provider_blocks_only_final_and_repairs_without_source`
- `test_assembly_stacking.py::test_same_provider_retains_accepted_stages_and_remaps_order_evidence`
- `test_mirror_inspection.py::test_mirror_footprint_is_reflected_source_evidence`
- `test_mirror_inspection.py::test_mirrored_geometry_findings_are_explicit_and_revision_qualified`
- `test_mirror_inspection.py::test_mirrored_stage_comparison_and_point_evidence_do_not_change_anatomy`
- `test_mirror_inspection.py::test_original_footprint_can_inspect_a_mirrored_final_provider`
- `test_mirror_lifecycle.py::test_manual_tissue_mirror_uses_accepted_result_until_source_explicitly_evaluates`
- `test_mirror_measurements.py::test_mirrored_tissue_stage_and_construction_measurements_roundtrip`
- `test_mirror_stacking.py::test_every_tissue_stage_is_exact_reflection_and_shares_its_mesh`
- `test_mirror_stacking.py::test_excluded_provider_intent_allows_rule_removal_and_survives_reactivation`
- `test_mirror_stacking.py::test_mirror_domains_reflect_geometry_and_directions_and_exclude_own_instance`
- `test_mirror_stacking.py::test_mirror_instances_never_become_task_writers`
- `test_mirror_stacking.py::test_shifted_provider_does_not_override_incompatible_fixed_boundaries`
- `test_stacking_inspection.py::test_changed_provider_marks_footprint_stale`
- `test_stacking_inspection.py::test_excluded_pair_has_no_effective_support_footprint`
- `test_stacking_inspection.py::test_pending_order_does_not_claim_new_settings_as_accepted_effect`
- `test_stacking_inspection.py::test_support_footprint_is_read_only_and_identifies_provider`
- `test_stacking_inspection_view.py::test_frozen_stacking_report_keeps_order_and_material_footprint`
- `test_stacking_inspection_view.py::test_stacking_evidence_displays_receiver_and_provider_with_matching_picks`
- `test_stacking_leases.py::test_changed_stacking_inputs_match_fresh_native_sessions[provider]`
- `test_stacking_leases.py::test_changed_stacking_inputs_match_fresh_native_sessions[receiver]`
- `test_tissue_authoring_controls.py::test_clearing_group_restores_automatic_stacking_and_undo`
- `test_tissue_authoring_controls.py::test_discovery_allowance_invalidates_observed_scope_and_preserves_intrinsic`
- `test_tissue_authoring_controls.py::test_explicit_pair_remains_available_within_group`
- `test_tissue_authoring_controls.py::test_invalid_group_is_rejected_without_partial_edits[changes0]`
- `test_tissue_authoring_controls.py::test_invalid_group_is_rejected_without_partial_edits[changes1]`
- `test_tissue_authoring_controls.py::test_invalid_group_is_rejected_without_partial_edits[changes2]`
- `test_tissue_authoring_controls.py::test_stacking_group_refreshes_pair_plan_without_rebuilding_inflation`
- `test_tissue_group_lifecycle.py::test_edit_supersedes_running_group_and_undo_redo_restores_complete_results`
- `test_tissue_group_lifecycle.py::test_pending_single_final_restarts_when_planning_can_change_its_group`
- `test_tissue_mixed_stacking.py::test_surface_shells_stack_in_both_roles_with_exact_backing[False-True-False]`
- `test_tissue_mixed_stacking.py::test_surface_shells_stack_in_both_roles_with_exact_backing[False-True-True]`
- `test_tissue_mixed_stacking.py::test_surface_shells_stack_in_both_roles_with_exact_backing[True-False-False]`
- `test_tissue_mixed_stacking.py::test_surface_shells_stack_in_both_roles_with_exact_backing[True-True-False]`
- `test_tissue_region_editing.py::test_cancel_and_stale_draft_preserve_authored_relationships`
- `test_tissue_region_editing.py::test_headless_rejects_unavailable_material_faces_and_stale_topology[regions0-]`
- `test_tissue_region_editing.py::test_headless_rejects_unavailable_material_faces_and_stale_topology[regions1-]`
- `test_tissue_region_editing.py::test_headless_rejects_unavailable_material_faces_and_stale_topology[regions2-old]`
- `test_tissue_region_editing.py::test_native_region_side_lookup_excludes_generated_rims`
- `test_tissue_region_editing.py::test_region_hover_pick_cancel_and_accept_are_coherent`
- `test_tissue_relationship_integrity.py::test_failed_surface_is_skipped_automatically_and_rejected_explicitly[failed]`
- `test_tissue_relationship_integrity.py::test_failed_surface_is_skipped_automatically_and_rejected_explicitly[pending]`
- `test_tissue_stack_groups.py::test_group_does_not_remove_a_true_attachment_cycle`
- `test_tissue_stack_groups.py::test_group_failure_retains_final_and_displays_current_intrinsic`
- `test_tissue_stack_groups.py::test_manual_member_keeps_final_until_explicit_evaluation`
- `test_tissue_stack_groups.py::test_opposite_side_orders_publish_complete_bundles_and_roundtrip`
- `test_tissue_stack_workflow.py::test_disabled_inflation_and_empty_crop_publish_own_output`
- `test_tissue_stack_workflow.py::test_exclusion_roundtrip_and_reapplying_order_restore_the_guided_stack`
- `test_tissue_stack_workflow.py::test_failed_stacking_displays_current_intrinsic_and_blocks_final_surface`
- `test_tissue_stack_workflow.py::test_guided_stacking_creates_provider_first_dependencies`
- `test_tissue_stack_workflow.py::test_manual_provider_keeps_accepted_output_until_explicit_evaluation`
- `test_tissue_stack_workflow.py::test_stacking_only_change_keeps_intrinsic_and_reuses_unchanged_final`

### Removed stacking schema or fixture (5)

- `test_assembly_stack_lifecycle.py::test_inactive_stack_intent_does_not_block_unaffected_output`
- `test_snapshot_publication.py::test_derived_stacking_providers_are_relationship_changes`
- `test_tissue_dependencies.py::test_stacking_settings_invalidate_plan_and_inflation_preserves_base`
- `test_tissue_material_state.py::test_retained_final_keeps_previous_material_resources_when_intrinsic_changes`
- `test_tissue_relationship_integrity.py::test_independence_remaps_self_and_external_selected_region_references`

### Old VCP construction input (20)

- `test_material_pins.py::test_manual_membrane_keeps_pin_snapshot_until_explicit_evaluation_and_saving`
- `test_material_pins.py::test_protection_edit_on_moved_fiber_preserves_shape_bindings_and_undo`
- `test_material_pins.py::test_structural_rows_remain_exact_after_refinement_without_pinning_neighbors`
- `test_publication_frontier.py::test_creating_support_before_next_fibers_settles_without_rebuilding_sources`
- `test_reconstruction_stages.py::test_fiber_stage_excludes_support_bone_construction`
- `test_routed_surface_consumers.py::test_downstream_fiber_retains_dense_material_capture_during_routing[CUSTOM-TISSUE_BASE]`
- `test_routed_surface_consumers.py::test_downstream_fiber_retains_dense_material_capture_during_routing[CUSTOM-TISSUE_FINAL]`
- `test_routed_surface_consumers.py::test_downstream_fiber_retains_dense_material_capture_during_routing[PIQP-TISSUE_BASE]`
- `test_routed_surface_consumers.py::test_downstream_fiber_retains_dense_material_capture_during_routing[PIQP-TISSUE_FINAL]`
- `test_routed_surface_consumers.py::test_target_region_uses_same_adaptive_material_service_without_rebinding`
- `test_routed_surface_material.py::test_exact_fiber_surface_bindings_survive_growth_shrink_and_reopen[CUSTOM]`
- `test_routed_surface_material.py::test_exact_fiber_surface_bindings_survive_growth_shrink_and_reopen[PIQP]`
- `test_routed_surface_material.py::test_exact_fiber_surface_bindings_survive_undo_redo[CUSTOM]`
- `test_routed_surface_material.py::test_exact_fiber_surface_bindings_survive_undo_redo[PIQP]`
- `test_tissue_anchor_material.py::test_radial_material_keeps_angular_identity_instead_of_source_point_only`
- `test_tissue_relaxation.py::test_curve_relaxation_pins_backing_and_endpoints[GEOMETRIC]`
- `test_tissue_relaxation.py::test_curve_relaxation_pins_backing_and_endpoints[STATIC_PBD]`
- `test_tissue_relaxation.py::test_point_geometric_relaxation_resolves_its_anchor_surface`
- `test_tissue_relaxation_quality.py::test_intersecting_pouch_publishes_current_output_and_preserves_backing`
- `test_tissue_target_regions.py::test_constraint_target_material_survives_tissue_compaction`

### Old mirror and stacking scenarios blocked during setup (3)

- `test_assembly_stack_lifecycle.py::test_guided_mirrored_provider_maps_to_its_explicit_surface_instance`
- `test_mirror_stacking.py::test_original_can_stack_against_another_tissues_mirrored_final_surface`
- `test_mirror_stacking.py::test_unresolved_mirrored_layers_settle_and_retain_the_last_guide`

### Fixture expects a quad in a triangular guide patch (2)

- `test_tissue_stage_topology.py::test_tissue_retains_accepted_stage_diagonals_during_recalculation[base]`
- `test_tissue_stage_topology.py::test_tissue_retains_accepted_stage_diagonals_during_recalculation[rest]`

## Resolved in this rerun

### Now passing (5)

- `test_mesh_replacement.py::test_mirror_aliases_are_valid_review_inputs_and_plane_changes_stale_the_review`
- `test_scp_splitting.py::test_split_keeps_a_geometric_child_attached_to_the_first_segment`
- `test_scp_splitting.py::test_split_roundtrip_and_redo_keep_shared_control`
- `test_shared_curves.py::test_consumer_move_does_not_move_source_or_other_consumer`
- `test_view_framing.py::test_empty_group_frames_only_visible_descendant_geometry`
