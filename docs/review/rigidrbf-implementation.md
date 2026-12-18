# RigidRBF implementation design

**Design baseline · 18 December 2026 · AnthroForge 0.6.3 · local main `9e3ea484`**

The [0.6.4 verification record](rigidrbf-validation.md) describes the implementation, measurements and outstanding qualification. The sequence below preserves the original design.

The guide conciliator decides what can run for each checkpoint. The existing skin pipeline schedules it. RigidRBF proposes new positions for one skeletal checkpoint. The existing audit and publication machinery decide whether those positions become visible.

**The central invariant is that only an explicit user request can start Full rebuild.** A stale dependency, missing reference, failed audit, solver error, Retry, preference change or consumer asking for current geometry cannot grant that authority. Test this invariant before adding the solver.

[Pattern and dependency review](2026-12-18-anthroforge-pattern-review.md) · [Task record](../tasks/rigidrbf-design.md) · [Current guide workflow](../skin_workflow.md) · [Confirmed pipeline contract](../specification_skin_pipeline.md) · [Calculate Bones baseline](../tasks/shortcut-fit-release.md)

### What happens to an existing guide

```text
Ordinary edit or dependent request               Explicit Full rebuild on a checkpoint
                  │                                             │
          decide per checkpoint                         verify target and prefix
          ├─ current → reuse                                    │
          ├─ incompatible → stale, explain                 original builder
          ├─ tissue → native displacement                       │
          ├─ legacy → retained transport                 fresh built reference
          └─ Fast → joint RigidRBF proposal                      │
                          │                                      │
                   independent audit                             │
                   ├─ rejected → retain prior result             │
                   └─ accepted ─────────┐                        │
                                  check current intent and input revisions
                                              │
                                   publish or discard as obsolete
```

Every producing route uses the existing validation and publication rules. A later step waits for its actual predecessor. The two request paths never transfer build authorization between them.

## 1. Contract and scope

Use the supplied *RigidRBF Specification*, Draft 0.2, §§2–4 for the numerical method. The following interview decisions take precedence over conflicting draft text and existing automatic skeletal replacement behavior. Names of proposed modules, fields, commands and tests below are implementation choices. Paths under `core/`, `application/`, `native/` and `desktop/` are relative to `src/anthroforge/`.

| Decision | Observable behavior |
|---|---|
| Q1, Q3, Q13 | New projects start in Fast update. Remove the skeletal algorithm selector from Preferences. One project setting controls guide reconciliation. Live, On Release and Manual still control timing. All compatible skeletal construction types use the same eligibility rules. |
| Q2, Q4, Q5, Q10 | Use the current inclusive raw and physical obstacle tolerance, including whole triangles. Stop as soon as the candidate is within tolerance. Preserve independent self-intersection, degeneracy and tissue checks. |
| Q6, Q7, final clarification | Retain the last accepted result on failure. Report the reason. No algorithm substitution and no automatic Full rebuild, even when an earlier built checkpoint is available and no assignments would detach. |
| Q8 | Compare elapsed time with Full rebuild on equivalent work. Show the measured change. No fixed speedup was agreed. |
| Q9, Q14 | Migration is per checkpoint. Earlier retained legacy checkpoints keep their current transport until successfully rebuilt. A fresh checkpoint receives its own constructed reference. Opening a file never converts a legacy attachment. |
| Q11 | A moved, enclosed driver with no contributor faces, direct weight or contact seeds can leave the guide unchanged after a complete audit. Record the new inputs. |
| Q12 | Nonrigid change in intervening tissue invalidates the later skeletal binding even when its indices match. Preserve the last accepted downstream result as stale and report **Full rebuild required**. Verified common rigid carry remains eligible. |

Keep the existing builder, displacement solver, history, scheduler, archive retention policy, Final Skin evaluator, fitted rigs and optimized **Fit to bones** path. No changes to unrelated attachment clients. No training, precomputed shortcut displacements, guide remeshing, AVBD replay or experimental bridge drivers in the transfer.

### Worked example

A previously saved project has **Head → tissue → Arms → Hands**. The user rebuilds Arms. Head's matching built prefix is retained. Arms and Hands acquire RigidRBF references when rebuilt. A finger edit moves five descendants and their mirrors. Resolve the entire pose first. Solve once for each affected skeletal target using that target's own neutral reference. Head stays legacy. Returning to the original finger pose restores the exact reference bytes.

Now change the tissue above Head. Run native displacement in dependency order. If its shape changes nonrigidly, keep that accepted tissue result, stop before Arms and show Arms and Hands as stale. No AVBD job starts. After an explicit Full rebuild on Arms, validate and publish the rebuilt results using the existing checkpoint rules. Reused Head remains legacy. A failed transfer never enters this build path.

## 2. Decide once, execute through existing jobs

Follow the existing [pure skin planner](../../src/anthroforge/core/skin_pipeline.py) and [application pipeline](../../src/anthroforge/application/skin_pipeline.py) split. Add a small pure function `core/guide_reconciliation.py::decide(facts) -> Decision`. Call it in dependency order for one addressed step. Preserve [GuideConstructionPlan](../../src/anthroforge/core/guide_construction.py) and its action order. Do not introduce a second scheduler or a second construction graph.

| Responsibility | Proposed owner and boundary |
|---|---|
| Project policy | `core/guiding_surface.py` owns the saved Fast / Full choice. `core/guide_reconciliation.py` owns the decision table, typed reasons and immutable inputs. It reads no document resources, files, Qt, worker state or numerical arrays. |
| Capture and coordination | `application/guide_reconciliation.py` maps the projected applied recipe, checkpoint, request and predecessor facts into the pure decision. Reuse [guide_layers](../../src/anthroforge/application/guide_layers.py), [guiding_surface](../../src/anthroforge/application/guiding_surface.py) and [skin_builder_configuration](../../src/anthroforge/application/skin_builder_configuration.py). Request only the next actionable work. |
| Guide proposal | `application/guide_rigidrbf.py` adapts owned geometry, keys and contributor maps, manages a private plan lease, runs tolerance checks and returns the same accepted-output shape as legacy transport. It never updates the live document. |
| Standalone computation | `native/rigidrbf/` contains a portable Python numerical implementation using NumPy, SciPy and libigl. Its public operations take numeric records. Keep geometry independent of application types, Qt, the benchmark directory and the filesystem. |
| Job lifetime | [skin_job_intents](../../src/anthroforge/application/skin_job_intents.py) captures intent. [skin_jobs](../../src/anthroforge/application/skin_jobs.py) dispatches and publishes. Existing coordinator owns admission, cancellation, ordering and retirement. [authored_jobs](../../src/anthroforge/application/authored_jobs.py) associates results with history. |
| Clients | [command_sets/skin.py](../../src/anthroforge/application/command_sets/skin.py) exposes the project operation to desktop and headless clients. Reuse `guide.inspect` for current route, pending reason and assignment eligibility. The UI chooses wording and presentation. |

**Data crossing the boundary.** Use frozen records or existing equivalents. Keep these concepts separate, without a class per row of the table.

- **Request** carries purpose (ordinary update, initial construction, explicit Full rebuild or isolated fit), target checkpoint ID, project mode, captured configuration, context and epoch. Only an explicit skeletal build command can supply the Full rebuild purpose. Capture it for this request only. Scheduling flags, a default string of `"build"` and the current mode cannot substitute for it.
- **Facts** carry checkpoint identity, construction generation, dependency readiness, applied recipe compatibility, reference kind and validity, source and target correspondence, predecessor change, accepted freshness and whether the current result is approximate. Resolve cheap facts before scheduling. Resolve expensive geometric facts on owned worker inputs. An unknown prerequisite waits or blocks. It never grants build permission.
- **Decision** contains a closed action, target and reason. The supported outcomes are reuse, wait, initial build, explicit Full rebuild, legacy transport, RigidRBF, native tissue evaluation and blocked. Results carry their actual route separately from the requested mode. A blocked decision creates no failed worker or retry loop.

### Decision order

Use this order for the earliest affected checkpoint. Recheck compatibility against the actual worker inputs before solving. A changed fact can stop an operation. It cannot escalate the operation.

| Condition | Action |
|---|---|
| Cancelled, superseded, invalid or unfinished inputs | Discard obsolete work, report invalid inputs or wait for prerequisites. Preserve the last accepted result. |
| User explicitly invokes Full rebuild for a skeletal target | Build that target and affected successors with the captured recipe. Reuse only a compatible built prefix strictly before the target. |
| Brand-new guide has never been built | Retain initial construction under SKP-04. Distinguish a genuinely new guide from lost data, an omitted checkpoint or an incompatible saved guide. |
| Tissue step due | Reuse a proven common rigid carry where the present tests allow it. Otherwise evaluate the native solver from the first invalid step. Reassess the next skeletal checkpoint after acceptance. |
| Authored recipe, membership, correspondence, target topology or required predecessor is incompatible | Block the affected suffix with Full rebuild required. This test precedes geometry equality. Preserve independent earlier work. |
| Accepted result is current and meets the selected mode | Reuse. A pending explicit request, changed applied recipe or approximation awaiting Full rebuild defeats reuse. |
| Full is selected and stale or approximate skeletal work remains | Expose pending Full rebuild. Wait for the user's build command. |
| Fast and retained legacy checkpoint | Use its compatible legacy transport only. A missing or unusable legacy definition reports the current explicit-build requirement. |
| Fast and migrated checkpoint | Bind or reuse its original compatible reference and solve the joint pose. Regenerate missing derived plans. Missing or invalid authoritative reference data blocks the transfer. |

An isolated Calculate Bones request keeps the [existing sampling contract](../../src/anthroforge/application/skin_fit_capture.py) and compatible legacy evaluation path. Mark the isolated purpose when capture starts, before applying any sample. An incompatible sample fails the fit with its sample value. It cannot request a live build, install a new reference, switch to RigidRBF or substitute differently indexed results.

**Interpretation for implementation.** First creation follows the existing first-build rule. Only a direct Rebuild action authorizes replacing an existing skeletal guide. A saved Full setting requests built quality and suppresses Fast transfers. Selecting or restoring that setting alone never queues a build. A one-shot skeletal Rebuild in Fast leaves Fast selected. A tissue-row Rebuild operates on a current parent. If the parent needs Full rebuild, report that dependency without escalating.

### Close the bypasses

| Observed entry | Change and acceptance check |
|---|---|
| [skin_job_intents.py](../../src/anthroforge/application/skin_job_intents.py) lines 39–50 and [skin_jobs.py](../../src/anthroforge/application/skin_jobs.py) lines 43–54, 135–142 | Replace the automatic-only route choice and implicit build default for skeletal work. Route explicit prerequisites, ordinary edits, symmetry, graphs, shortcuts, Recalculate and retry through the same decision. An explicit Final or envelope request cannot grant a skeletal Full rebuild. |
| [candidate_guides.py](../../src/anthroforge/application/candidate_guides.py) lines 39–49 and [guide_move_candidate.py](../../src/anthroforge/application/guide_move_candidate.py) | Use the same decision and worker operation against private resources. Preserve preview isolation, cancel and reviewed placement. A candidate cannot replace the live reference. |
| [muscle_paint_entry.py](../../src/anthroforge/desktop/muscle_paint_entry.py) lines 22–36 | Opening Paint currently issues `guide.checkpoint.build` on a missing row. Request readiness through the ordinary application path, wait for existing work or show the blocking reason. Only a user's explicit Rebuild click issues the build command. |
| [guide_layers.py](../../src/anthroforge/application/guide_layers.py) lines 175–185 and [skin_avbd_checkpoints.py](../../src/anthroforge/application/skin_avbd_checkpoints.py) lines 17–33 | Carry the actual checkpoint ID through intent and `DraftRequest`. Resolve it to the construction action, then cap reusable bundles before that action. Verify the ID still belongs to the same generation. Never silently retarget to the first or last row. |
| [skin_avbd.py](../../src/anthroforge/application/skin_avbd.py) and [translated_enclosure.py](../../src/anthroforge/application/translated_enclosure.py) | Exclude translated reuse for a forced target. An approximation cannot acquire constructed provenance. Retain the builder's existing internal memory retry inside an authorized build. It cannot initiate a build. |
| [skin_pipeline.py](../../src/anthroforge/application/skin_pipeline.py) and [guiding_surface.py](../../src/anthroforge/application/guiding_surface.py) | Check structural edits, consumer preparation, restoration, pending configuration and retry. Drop stale route decisions on epoch changes. Re-evaluate ordinary work from current facts. Keep automatic work on applied parameters under SKP-17/18. Only a successful explicit build promotes its captured pending settings. |

## 3. Reference, result and job lifetime

**Three different questions need different identities.**

| Question | Evidence | Consequence |
|---|---|---|
| Is the accepted output current? | Context, effective requested inputs, predecessor, current pose, mode and published provenance | Reuse or schedule. An old approximation cannot satisfy a request for built quality. |
| Is the constructed reference compatible? | Stable target generation, ordered point identities and topology, applied construction definition, source and mirror keys, correspondence, neutral obstacle data, units, contributor layout and intervening tissue compatibility | Permit one pose evaluation or report why it is blocked. A moving evaluated cut is different from an authored change of depth, connection flags or chain order. |
| Can a solver resume here? | Existing builder version, complete matching prefix, material history and verified restart bundle | Only the original builder may resume. A transferred drawing surface has no new restart history. |

### Persist the original, cache the derived work

1. At [skin_evaluation.constructed](../../src/anthroforge/application/skin_evaluation.py) and [guide_instances.prefix_result / fresh](../../src/anthroforge/application/guide_instances.py), capture the neutral **skeletal** target before dependent tissue displacement. Tag only newly built, validated rows. Preserve the attachment digest and migration state of every reused row. Cover the single root as well as sequences.
2. Reuse immutable [SkinAsset](../../src/anthroforge/application/skin_assets.py) storage. The existing [capture](../../src/anthroforge/application/guide_attachment_capture.py) already owns the ordered mesh, reference frames, indexed raw and physical surfaces and source domains. Retain the legacy arrays for Calculate Bones. Add a versioned RigidRBF reference descriptor to fresh captures with neutral contributor masks and **their original key order**, coordinate conversion, reference generation, recipe identity and algorithm version. Share identical immutable arrays. Never reconstruct the neutral descriptor from the last transferred output.
3. Mark the reference kind on the accepted checkpoint so a missing or damaged migrated capture cannot be mistaken for a legacy row. Use the attachment digest plus generation to identify the exact capture. Put effective route, predecessor, input revisions, reference identity and audit diagnostics in accepted stage data. Keep a tissue stage's own origin and its underlying skeletal provenance. A successful Fast update changes the displayed mesh and latest contacts. Its reference stays immutable.
4. Encode the project choice and checkpoint metadata through [skin_builder_codec](../../src/anthroforge/application/skin_builder_codec.py) and [storage](../../src/anthroforge/application/storage.py). Decode older retained rows as legacy, including Harmonic where applicable. A pre-existing preference can be read for compatibility without remaining an editable selector. Absence of any built guide in a new project uses Fast. Preserve a previously-built marker through ordinary save so a missing reference cannot masquerade as first creation.
5. Keep [archive projection](../../src/anthroforge/application/skin_checkpoint_storage.py) for ordinary files, extended durable history, nested snapshots and live assignments. Both formats retain mode. Ordinary files still omit checkpoints. A previously built guide omitted on save requires explicit Full rebuild after reopening. Where an older file lacks enough information to prove first creation, preserve its existing open behavior and require explicit action to replace a missing guide. Extended files restore accepted geometry and the immutable reference. Keep reference assets reachable through the existing attachment field and verify checksums. Treat incompatible metadata as a schema change. Use the next available paired versions if needed, preserve the existing readers for supported historical inputs and verify refusal by incompatible readers before release.

For recipe comparisons, use the effective applied configuration and authored dependency order for the affected prefix. Include the fields of chains, batches, hull groups, connectivity flags, depth, remeshing, material and passes that affect that target. Exclude transient pose coordinates, moving evaluated cuts, unrelated suffix edits and unapplied numerical settings. Keep [AVBD restart hashes](../../src/anthroforge/application/skin_avbd_identity.py) separate because they also depend on evaluated meshes. An edit that changes only bridge depth must never become a successful zero-motion update.

### Job flow and concurrency

- Build the project operation beside `guide.checkpoint.build`, for example `guide.reconciliation.set`. Use the same operation from QML and headless clients. Put the project choice in [Guiding Surface](../../src/anthroforge/desktop/qml/GuidingSurfacePane.qml), remove the algorithm control from [Preferences](../../src/anthroforge/desktop/qml/PreferencesDialog.qml) and retire its setter. Leave timing controls in place. `Recalculate` asks for ordinary eligible updates. It cannot force Full rebuild.
- Extend the [captured reads](../../src/anthroforge/application/skin_inputs.py) for the target with the reference, relevant predecessors and mode. Include target and request purpose in work equivalence so a user build cannot coalesce into an ordinary update. A change of mode invalidates an in-flight request even with identical coordinates. Keep intent-only checks separate from geometry freshness so selecting Fast after a successful build can reuse it.
- Freeze the effective minimum thickness, coordinate scale, mapping and numerical policy with the owned request. Existing changes to pending settings keep their current timing. Resolve all source instances once for the requested pose. Recheck both raw and physical geometry even when only a mirror or obstacle changed.
- Adapt [guide_pose.transport_sequence](../../src/anthroforge/application/guide_pose.py) to dispatch per checkpoint. Stop at the first unresolved tissue dependency. Never transport a later enclosure across a pending native displacement. Preserve earlier accepted rows. Do not stamp later untouched rows with current read revisions. Guard [guide_instances.installed](../../src/anthroforge/application/guide_instances.py), which currently refreshes reads on reused enclosures. Resume from the next eligible step only after its predecessor is accepted.
- Keep the [native displacement path](../../src/anthroforge/application/guide_displacement_pose.py) and proof of common rigid motion for support, tissue and base samples. A fresh tissue identity breaks the old predecessor link even at equal coordinates. Never promote a transferred shell through [guide_continuation](../../src/anthroforge/application/guide_continuation.py).
- Each worker owns its temporary scene, masks, contact index, mutable rotations and solver scratch. Release native resources in `finally`. Store bounded derived plans in the editing context like [guide_follow_plans.Plans](../../src/anthroforge/application/guide_follow_plans.py). Key by immutable reference and policy, then exact active mask and contact domain. Evict by memory as well as the prototype limit of eight masks per binding. Lease mutable solver handles exclusively. Keep isolated fit, candidate and live caches independent. Account for dense factors in [skin_workloads](../../src/anthroforge/application/skin_workloads.py). Release on context close after active leases end.
- Return a validated `ComputedStage` or a typed failure. Recheck epoch, context, purpose, target, reference, predecessor, effective configuration and pose reads at publication. Install accepted mesh, data, unchanged neutral reference, provenance and dependent invalidations together through `skin_jobs.publish`. Keep provisional diagnostics private on cancellation or supersession. Merge only into the initiating undo entry and compatible history. Normal replay and Retry recheck eligibility. No implicit new authoring command.
- Preserve complete bindings for live results. Update current contact positions and frame as a matched pair, refresh scene bindings and retain material origins, contributor mapping and target generation. Keep legacy-only temporary binding elision restricted to its current isolated fitting conditions. Invalidate stale Fiber, paint, placement and downstream derived results on their actual dependencies. Pending or stale surfaces stay visible and cannot receive new hits. Unaffected current supports remain usable.

## 4. Numerical implementation

The portable prototype supplies sign alignment and reduced-rank control handling. The timed guide path supplies continuous permissions, taper, collider data and whole-guide checks. The implementation must combine them. A Boolean permission mask alone loses the graded attenuation. Do not import the benchmark runners, their writable folders or their process-wide function replacements.

### Operations and ownership

| Proposed operation | Input | Output and invariant |
|---|---|---|
| `bind(reference, parameters)` | Owned neutral mesh, stable vertex IDs, keyed neutral source meshes, optional contributor sets and explicit metres per unit | Immutable binding. Reject malformed shapes, indices, nonfinite data, uncovered components and empty weight rows. An open generic mesh is valid with a suitable policy. |
| `propose(binding, pose, seeds, cancel)` | Keyed final raw geometry, changed raw **or physical** keys, additional contact seeds, cancellation probe | Candidate in input units, ordered identity, active mask, reference ID and diagnostics. No publication. Empty motion returns original input bytes. |
| `correct(candidate, hit_faces, plan)` | Posed contact witnesses, current candidate and leased local system | One smoothed lift within the active region. The caller owns iteration and acceptance. |
| `audit(candidate, obstacles, cancel)` | Exact candidate, complete raw and physical geometry and existing tolerance policy | Structured receipt including obstacle groups, shell integrity and correction eligibility. A measurement failure never counts as a pass. |

The application owns the small callable contracts for proposing geometry and validating a guide. Wire production functions at [context service attachment](../../src/anthroforge/application/context_services.py) through `skin_pipeline.attach`. Share the same executor construction with private candidate evaluation, carrying only worker-safe callables and owned inputs into a job. Tests inject deterministic proposal, audit and builder spies at the same boundary. Use the existing stage registry for real builds. No global adapter lookup in the pure decision or solver.

### Algorithm and failure points

1. **Canonicalize.** Key instances including mirrors through `skin_avbd_capture.identity`. Use [guide_contact_surfaces](../../src/anthroforge/application/guide_contact_surfaces.py) for corresponding raw and minimum-thickness meshes. Preserve triangle-local indexing and omit unused control vertices from contact constraints. Check [attachment domains](../../src/anthroforge/native/attachment_domains.py), ordered point identity, source key set, face order, ranges and frame. Require a producer correspondence guarantee where a point permutation can evade a connectivity hash. Fail closed if proof is lost. Map contributor bits using [guide_correspondence.sources](../../src/anthroforge/application/guide_correspondence.py), independent of sorted driver order.
2. **Bind.** Compute distances to raw neutral triangles. With reproduction radius `h = 0.035 m`, evaluate the compact kernel `φ(r) = max(1−r,0)⁴(1+4r)` on each excess distance over the nearest source divided by h. Project raw driver vertices to target triangle corners. Compute multi-source shortest paths over neutral edge lengths. For path g and closest path m, use `u = clamp((g−max(0,m−h))/h−1,0,1)`. Multiply by `(1−u)²(1+2u)` before row normalization. Store sparse weights and reverse lookup. Reject a component without projections or a zero row. Report zero-support drivers and retain them as obstacles.
3. **Select.** Compare the requested pose against the immutable reference, separately from checking whether the display is stale. Union contributor-face vertices for changed instances. For each unlabelled instance use its positive-weight vertices. Include neutral triangles hit at the final pose by any changed raw or physical collider. Grow three adjacency rings. Include every incident triangle and stationary drivers with positive weight. A zero direct weight grants no hard positional lock.
4. **Decompose.** Use proper-rotation SVD with reflection correction per raw source. Retain the residual in the common output frame. Interpolate only the nonrigid residual with the same compact kernel, diagonal regularization `10⁻⁷` and centered affine term in the independent control span. Reuse the neutral factorization. Draft reproduction tolerances are `10⁻¹² m` for change detection and `10⁻¹¹ m` for skipping negligible residuals. Keep both separate from the collision margin.
5. **Blend.** Align dual quaternion signs to the highest-weight source with stable instance-key tie breaking. Normalize or reject a degenerate blend. Apply the residual once. Taper displacement and rotation by smoothstep of edge distance to the fixed boundary divided by four. The three inner rings get 0.15625, 0.5 and 0.84375. Use full strength where no fixed vertex is reachable.
6. **Regularize.** Form the triangle gradient G on neutral positions in millimetres. Use sign-aligned face rotations and identity at fixed corners. Solve the active system `(I + λ G_AᵀG_A)u_A = (Ỹ−X)_A + λ G_AᵀH` with `H_f = (GX)_f(Q_fᵀ−I)` and `λ = 3 mm²`. Keep displacement in metres. Cache the factorization by exact mask. Scatter active values into a copy of the original input array after unit conversion. Compare inactive bytes after conversion. Never round-trip inactive coordinates through metres.
7. **Validate and correct.** Follow the loop below. Preserve ordered corners, offsets, triangles, polygons and vertex domain. Report maximum and percentile stretch, collapsed edges and normal turns using [guide_shape_quality](../../src/anthroforge/application/guide_shape_quality.py). Large turns and doubled edges remain diagnostics. No new shape rejection threshold is assumed.

### Stop at the application's current tolerance

[The current receipt](../../src/anthroforge/application/guide_attachment_audit.py) retains strict counts and uses the [native whole-triangle margin](../../native/attachment_math/penetration_margin.hpp). Delegate the inclusive 0.01 **model-unit** tolerance to that code. Do not reinterpret it as an RBF radius, compare only outside vertices, require zero raw crossings, or use sampled depth alone.

- Before any lift, run the independent whole-shell check on the candidate against both posed obstacle groups. Extract a structured read of the existing reports so the RigidRBF adapter can distinguish a correctable excess from an invalid shell, inconclusive certificate, cancelled process or tool error. Keep existing exceptions for legacy callers.
- A pass on both groups with a valid shell ends correction immediately. The passing receipt is the final independent audit only for those exact coordinates and inputs. A subsequent coordinate change invalidates it. Tissue clearance remains separate. Self-intersections and degenerate faces cannot pass under the margin.
- For a correctable obstacle excess, find active incident faces hit by the offending obstacles. Use indexed intersection pairs for seeds and witnesses, never for acceptance. Average the scalar hit mask twice. Lift by 0.55 mm along rotated, twice-averaged neutral normals, filter through the same local system and update active vertices only. Recheck the **whole** candidate after each step. Reject an unresolved excess, missing actionable witness, no progress or a failed final check after at most 32 lifts. A failure returns to the caller without invoking another transport or builder.
- Start with the existing independent native auditor. Measure repeated process and I/O costs separately. If those dominate, retain the same predicates behind a request-local worker that reuses obstacle data and checks each new candidate. Require agreement with [the current boundary fixtures](../../tests/test_guide_penetration_margin.py) before enabling any optimization. Endpoint acceptance supplies no swept-motion guarantee.

**Dependency feasibility.** [Project pins](../../pyproject.toml) match the inspected Windows environment, CPython 3.12.12, NumPy 1.26.4, SciPy 1.15.3 and libigl 2.6.3. A small standalone probe exercised AABB distances, triangle intersection pairs, graph distances, gradients, sparse LU and Cholesky. Check `igl.predicates` and the requisite DLLs in the portable app separately. [Packaging](../../tools/package_release.py) explicitly names `igl.pyigl_core` and the [Harmonic bundle](../../tools/harmonic_bundle.py) has its own runtime. An import in the development environment proves neither packaging nor acceptable runtime cost.

## 5. Test-first implementation sequence

Each row is a small, independently reviewable change. Write the failing example first. Make the narrowest behavior change that passes it, then remove duplication with the tests green. Split behavior-preserving moves from policy changes. Keep every new or modified function within **15 physical lines**, including tests. Use [test_architecture.py](../../tests/test_architecture.py) and review multiline signatures, nested helpers and non-Python changes explicitly.

| Order | First observable check | Change once the check exists |
|---|---|---|
| 1. Characterize | Record a legacy pose update, a mixed prefix, one native tissue update and an isolated fit. Verify current IDs, builder call count, audit and sample reuse. | Introduce recording callables at the existing execution boundary. Keep current outputs. |
| 2. Prevent implicit builds | In proposed `tests/test_guide_reconciliation.py`, a changed bridge depth with unchanged bones returns blocked. A rejected transfer calls the builder and legacy solver zero times. An explicit request for Arms calls the builder once with Arms' ID. | Implement the pure decision table and shared dispatch. Remove generic skeletal fall-through from live jobs, candidates and Paint. Cover first build, retry, Manual, mode changes and one-shot target scope. |
| 3. Capture and retain | Round-trip an extended legacy Head and rebuilt Arms. Reopen after a transferred pose. Evict all plans, edit and return to neutral. Compare original bytes and identities. | Add versioned reference data, compatibility checks, archive handling, selective prefix reuse and cache lifetime. Keep the new route internal until it executes end to end. |
| 4. Solve one pose | In proposed `tests/test_rigidrbf.py`, verify rigid translation, large opposing rotations, planar controls, nonrigid scale, reordered keys, unit conversion, neutral return and fixed bytes. | Port the numerical operations. Add disconnected and folded targets, zero rows, hidden point permutations, unlabelled sources and an unweighted obstacle. Compare the combined algorithm to the stored runs. |
| 5. Enforce tolerance | In proposed `tests/test_rigidrbf_contacts.py`, assert zero lifts for a tolerated crossing. Check first passing iteration, a failing physical-only mirror, interior triangle crossing, invalid shell, inconclusive receipt, cancellation and correction cap. | Adapt the independent audit, active-face witnesses and correction. Keep legacy callers passing. |
| 6. Integrate by checkpoint | In proposed `tests/test_guide_rigidrbf.py`, instrument one call per affected target for a multi-source edit. Include unchanged buried source, stale suffix, nonrigid tissue change, verified rigid carry and independent earlier checkpoints. | Wire the numerical path, common accepted result and invalidations. Assert no partial Fast sequence leaks on rejection and no fabricated fresh reads on unprocessed rows. |
| 7. Expose the project choice | Desktop and CLI report the same route and reason. Open Paint or request Final with a blocked guide. Neither triggers AVBD. | Remove the selector, expose the project mode and preserve a single user action for Full rebuild. Enable Fast for new projects with migration by checkpoint. |
| 8. Stress and qualify | Hold work before publication, then edit, switch modes, undo, close, cancel or replace the project. Confirm stale work changes neither accepted geometry nor errors. Refit only the bone budget. | Check cache isolation, snapshot retention, fit reuse, frozen export, runtime packaging and the measurement protocol below. |

### Regression anchors

- **Routing and publication.** Extend [automatic pipeline](../../tests/test_skin_automatic_pipeline.py), [interleavings](../../tests/test_skin_pipeline_interleavings.py), [edge cases](../../tests/test_skin_pipeline_edge_cases.py) and [transport lifecycle](../../tests/test_guide_attachment_lifecycle.py). Separate cases that currently expect automatic replacement after a structural change from tests that protect initial creation and transport. Change only the expectation superseded by explicit Full rebuild.
- **Identity and storage.** Extend [checkpoint edits](../../tests/test_checkpoint_edits.py), [checkpoint lifecycle](../../tests/test_checkpoint_lifecycle.py), [storage](../../tests/test_skin_checkpoint_storage.py) and [AVBD checkpoints](../../tests/test_skin_avbd_checkpoints.py). Reopen old ordinary and extended files, an interrupted save and a snapshot with live assignments. Test missing plans, corrupt references, original binding retention, repeated poses, undo and redo.
- **Other consumers.** Retain [legacy transport](../../tests/test_guide_attachment_transport.py), [Harmonic](../../tests/test_harmonic_guide.py), [fit capture](../../tests/test_skin_fit_capture.py), [sample reuse](../../tests/test_skin_fit_reuse.py) and [frozen export](../../tests/test_skin_export.py). A newly accepted Fast guide may reach existing live Final evaluation only through its existing compatibility checks. Exercise a fresh isolated fit after a live Fast update. Compare against the current independent fit path, including topology, first-pose replay and fitted results.
- **Architecture checks.** Assert the new decision module imports neither native code nor application, UI, storage or solver modules. Assert the portable numerical package has no application or UI imports. Use explicit test doubles only in test wiring. Run the focused tests before the full suite and the repository's static checks.

### Evidence required before claiming success

Use the supplied geometry and retained evidence. Preserve original files and run reproductions in a separate scratch copy. Reproduce the 20 entry sequence, six connected-hand cases, mixed construction controls and tissue counterexamples. Include a direct edit of every one of the nine originally unlabelled instances, physical-only motion, isolated Fill Region, additional eligible projects and densities, extreme poses and interleaved changes. Exercise the same input through direct editing, graph edits, symmetry and shortcuts.

**Geometric evidence.** Record reference, topology, active-set and coordinate hashes. Check stable ordering, exact inactive bytes and return to neutral. Log both raw and physical tolerance decisions, strict counts separately, guide self-contact, tissue clearance, stretch and normal turns. Compare regional two-way RMS, P95 and peak distances with valid Full rebuilds. Keep failed comparison surfaces flagged. Explain intentional differences from the prototype when stopping earlier at tolerance. The original depth edit moved zero sources and changed the rebuilt hand by up to 9.775 mm. That case must report Full rebuild required. Earlier aggressive label-only weighting produced poor rotations, and the untapered contributor region doubled five edges. Retain those cases as controls.

**Performance evidence.** Use the same machine, starting project, applied recipe and target edits. Time edit through accepted publication, with separate cold binding, warm calculation, contact, validation, resource and publication costs. Record repeated medians, tails, peak memory, cancelled work and failed or blocked counts. Pair eligible transfers with separately requested Full rebuilds. A blocked edit earns no speedup. Report any explicitly required rebuilds in a separate end-to-end sequence. Confirm the 0.6.3 fit workflow keeps its sample reuse and timing. The draft's roughly 40× cached benchmark excluded capture and UI. It is historical context, never a release claim.

**GUI and packaging.** Inspect the project control, absent algorithm selector, visible stale guide, reason and explicit action, Manual behavior and undo. When a build is requested, use the repository's [branch build procedure](../release_candidate.md) and verify the portable binary in isolation. A test pass alone cannot establish those results.

## 6. First handoff

Start with the route tests in steps 1–2. The smallest useful vertical case is one accepted skeletal checkpoint, one eligible edit, a rejected proposal, zero implicit builds, then one explicit targeted Full rebuild. Verify the last accepted mesh stays visible, the new generation appears only on success and undo restores the original generation. The same trace should pass through the shared headless and desktop operation before broadening numerical coverage.
