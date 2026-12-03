# Guided surface update optimization experiments and integration plan

**Status:** Proposed experiments and integration criteria for approval.

**Date:** 3 December 2026, Europe/Bucharest.

**Measured priority update:** the [complete SCP experiment](guided-surface-scp-profile-results.md) reproduced 165.4–167.2-second accepted updates. Ordered enclosure reconstruction and dependent geodesics dominate; downstream VCP auditing totals under one second. For this workload, run step 3's complete-enclosure update experiment before further step 1 integration. The numbered workstreams below retain their original identifiers.

**Application baseline inspected:** `f7cf75bf282ea8aaa2e99e2b5c8f9cb5760ed950`, the main branch after the 0.4.5 release merge.

Contents: [Existing behavior](#2-existing-behavior-and-evidence) · [Shared protocol](#3-shared-experiment-protocol) · [Step 1 Validation](#4-step-1-persistent-incremental-validation-and-contact-queries) · [Step 2 Material mappings](#5-step-2-reusable-vcp-material-mappings-and-contributor-indexes) · [Step 3 SCP updates](#6-step-3-scp-deformation-followed-by-correction) · [Step 4 GPU](#7-step-4-persistent-gpu-execution) · [Step 5 Previews](#8-step-5-optional-immediate-previews) · [Approval and integration](#9-approval-and-integration-sequence).

## 1 Purpose and proposed sequence

Make consecutive edits to already-built SCP and VCP guiding surfaces fast by retaining the expensive relationships established during the first build. Recompute the changed material and its interactions, with explicit escalation when an edit invalidates those relationships. The scope includes all cumulative guide layers and their consumers, rather than only the original two-guide model.

The five workstreams are ordered by their expected usefulness and dependencies. Their benefits must be measured independently before combining them.

| Step | Proposed change | Main question | Result needed before integration |
| --- | --- | --- | --- |
| 1 | Persistent validation and contact queries with incremental checks | Can an edit avoid inspecting unchanged relationships while retaining the current acceptance contract? | Matching acceptance decisions, complete change coverage and lower accepted-result latency |
| 2 | Reusable VCP material mappings and contributor indexes | Can changed tissue geometry be mapped to its support without rediscovering correspondence or recomposing unrelated contributions? | Matching geometry and material identity, including removal and overlap changes |
| 3 | SCP deformation followed by correction | Can the complete accepted enclosure respond to a bone edit without replaying its construction suffix? | Qualified geometry, material recovery and long-sequence behavior, plus approval of any changed shape policy |
| 4 | Persistent GPU execution for the remaining workload | Which measured operations become faster when data and preparation stay on the device? | End-to-end gains over the improved CPU path with precision, memory and device failures handled |
| 5 | Optional immediate visual previews | Can dragging remain responsive while accepted geometry finishes in the background? | Useful visual feedback without stale publication or changes to authoring, save and undo contracts |

Approval of this plan would authorize the agreed experiments. Approval of an experiment result would authorize its stated integration scope. Neither approval implies acceptance of a new enclosure shape, relaxed geometric tolerances, changed layer semantics, or preview-based authoring. Those decisions require concrete comparison evidence. This request delivers the plan; it does not execute the experiments or alter the application.

A successful early release can contain steps 1 and 2 without waiting for the SCP or GPU work. Step 3 is a distinct numerical investigation. Step 4 follows measurement of the improved pipeline; step 5 is an optional interaction feature and can use either CPU or GPU predictors.

## 2 Existing behavior and evidence

### 2.1 Current contracts

The [layer decisions](layer-n-guides-refinement/grilling.md) govern the current product. Layer 0 encloses the skeleton. A VCP on layer N contributes to layer N+1, and Final Skin consumes the highest layer. A complete VCP and its guided constructions belong to one support layer. Accepted lower layers remain usable while descendants are pending or failed.

Same-layer tissue overlap is advisory when the successor guide passes enclosure checks. Penetration of an upper tissue into a lower tissue beyond tolerance blocks that raised guide. An optimization must preserve this distinction. The current [mirror qualification](evidence/layer-n-045/mirrored-pair-release.md) uses reflected landmarks projected onto their original support, regenerated geodesics and corrected chart orientation. Earlier exact-reflection rejection behavior is not the intended baseline for this plan.

Other preserved contracts are material correspondence, ambiguous-location repair, supported holes and parts, current shortest-path behavior, atomic publication of geometry and provenance, obsolete-result rejection, variant isolation, manual evaluation, command transactions, cancellation, undo/redo and existing save/recovery policies. Surface-hit operations wait for a current addressed guide. Numeric edits that need no hit remain available. Compatible Final topology and deformation references remain reusable.

### 2.2 Measured evidence and its limits

| Evidence | Observation | Consequence for the experiments |
| --- | --- | --- |
| [0.4.5 performance comparison](layer-n-guides-045-implementation.md#performance) | Three interleaved trials of a 264-peer-muscle fixture measured median cold guide rebuilds of 7.499 s and warm three-muscle edits of 4.070 s. Both compared versions changed 32 guide vertices and produced identical arrays in the three paired outputs. | Use the saved workload as a starting fixture, then remeasure the pinned baseline. A small changed vertex count alone does not identify the time-consuming stage. |
| [0.4.5 layered oblique case](layer-n-guides-045-implementation.md#geometry-and-final-skin) | A lower-profile edit and removal took 10.81 s and 10.51 s during other qualification work. Two raised layers and their consumers were involved. | Measure layer depth separately from peer count. These observations are not a controlled estimate of a particular substage. |
| [Mirrored SCP checkpoint replay](evidence/layer-n-045/mirrored-pair-release.md) | A seven-input fresh build took 12.4 s; warm replay after a small edit took 7.3 s. Recorded geometry, ancestry and solver-state buffers matched. | Compare a new SCP update against both checkpoint replay and fresh reconstruction, not only a cold build. |
| [Original guide design](guided-vcp-architecture.md#building-and-editing-the-vcp-guide) | Tissue-only edits already use old/new support unions, include overlapping contributors and preserve untouched vertices. | Extend this mechanism; do not claim local updates or field caching as entirely new capabilities. |

The earlier local-only sleeping experiment at `E:/development/anthroforge/docs/tasks/avbd-elimination-with-contact-fixes-20261128.md` found no net speedup even with many inherited sleepers. It still performed global contact generation and residual checks. That finding motivates measuring all remaining global work. The file and its raw experiments are not present in the inspected integration revision; reproducing them requires the original local evidence. This plan does not treat that experiment as a reproducible CI fixture.

The release has recorded regression limitations. Consult the [0.4.5 regression inventory](evidence/layer-n-045/regressions.md) and [mirror regression inventory](evidence/layer-n-045/mirrored-pair-regressions.md). Reproduce relevant failures on the chosen baseline and classify them before attributing a failure to an experiment. A reference implementation is an equivalence oracle for its supported behavior, not proof that it is geometrically infallible.

### 2.3 Responsibilities already present in the code

| Boundary | Current implementation | Proposed responsibility |
| --- | --- | --- |
| Full validation | [guide_audit.py](../../src/anthroforge/application/guide_audit.py) writes mesh files and launches an external auditor for each job. | Retained audit scene and interchangeable full/incremental validation, without changing publication ownership |
| Contribution preparation and composition | [guide_contributions.py](../../src/anthroforge/application/guide_contributions.py), [outer_guide.py](../../src/anthroforge/application/outer_guide.py), [guide_edit_region.py](../../src/anthroforge/application/guide_edit_region.py) | Prepared material maps, affected-contributor queries and sparse recomposition |
| Numerical mapping and clearance | [guided_displacement.cpp](../../native/src/guided_displacement.cpp), [guided_clearance.cpp](../../native/src/guided_clearance.cpp) | Retained native preparation and batched evaluation; existing local bounding volume hierarchy (BVH) refitting should be reused |
| Skeletal builder | [skin_avbd.py](../../src/anthroforge/application/skin_avbd.py), [skin_avbd_checkpoints.py](../../src/anthroforge/application/skin_avbd_checkpoints.py), [enclosures.py](../../src/anthroforge/avbd_runtime/enclosures.py) | A qualified update strategy behind the [builder registry](../../src/anthroforge/application/skin_builder_registry.py), preserving the reconstruction strategy |
| Whole-skeleton translation | [translated_enclosure.py](../../src/anthroforge/application/translated_enclosure.py) | Existing exact-reuse control case; generalized rigid reuse requires separate eligibility checks |
| Ordering and publication | [guide_layers.py](../../src/anthroforge/application/guide_layers.py), [skin_pipeline.py](../../src/anthroforge/application/skin_pipeline.py), [coordinator.py](../../src/anthroforge/application/coordinator.py) | Continue to own sequencing, reservations, current-read checks and publication |
| Final consumer | [skin_guide_deformation.py](../../src/anthroforge/application/skin_guide_deformation.py) | Preserve compatible topology/reference reuse and existing repair behavior after incompatible remeshing |

## 3 Shared experiment protocol

### 3.1 Freeze the comparison before changing the algorithm

Create a baseline manifest containing the source commit and local diff digest, native/runtime binary hashes, algorithm versions, compiler settings, worker protocol, project/asset hashes, effective settings, units, normalization, random seeds, hardware, driver and runtime versions. Record whether each input began from a freshly built guide, a saved accepted guide or an in-process retained context.

Use the public Authoring operations to create and replay edits whenever possible. A frozen numerical harness is useful for isolating a stage, but it cannot establish command-to-publication or Desktop latency. Keep the numerical and public-application comparisons separate.

All experimental scripts, binaries, logs and intermediate datasets belong in one ignored directory, `build/guided-surface-update-study/`, with one subdirectory per step and variant. This is a proposed location, not an existing harness. Retain small source fixtures and replay definitions needed for accepted changes in tests/tools; retain concise measured findings in this task record or the appropriate existing computation record. Move required evidence to a durable approved location before cleaning the disposable directory. Do not commit production anatomy assets, large meshes or generated environments.

### 3.2 Fixtures and edit sequences

| Fixture | Required edits | What it distinguishes |
| --- | --- | --- |
| Small synthetic guides with 0, 1 and several tissues | No-op, depth change, creation, deletion, move away and back, crop and undo | Basic reuse, removal correctness, zero-tissue pass-through and startup overhead |
| Overlapping peers on one layer | Change the exposed contributor, remove it, permute input order, edit two overlapping tissues together | Recomposition of retained contributors, deterministic ties and advisory overlaps |
| Layered external/underlying obliques | Edit and delete the lower tissue, restore it, change the upper tissue, repeat bilaterally | Material transport, dependency ordering, upper/lower clearance and mirrored orientation |
| Saved 58-bone/264-peer-muscle workload | One edit, the recorded three-muscle batch, spatially separate batches and overlapping batches | Representative width, capture cost, global audit cost and batching |
| Synthetic layer depths 1, 2, 4 and 8 | Edit the bottom, middle and top layer | Critical-path growth and cross-layer invalidation; report total geometry as well as depth |
| SCP chains with early and late edited bones | Small translation/rotation/shape changes, reverse edits, large changes, changes to enclosure policy | Prefix replay cost, complete-enclosure reuse and eligibility boundaries |
| Close sheets and newly approaching body parts | Move an arm toward a torso, narrow a gap, cross a material seam, introduce a distant new neighbor | Contacts outside the old support, thin passages and invalid nearest-sheet reuse |
| Lifecycle sequences | Supersede, cancel, undo/redo, switch document/variant, close/reopen, save during work, worker failure | Ownership, revision guards and recovery |

Use deterministic replay scripts, not only hand-edited end states. Include both monotonic edits and alternating edits. For drift, run a 100-edit out-and-back sequence and a 1,000-edit retained-session stress sequence on bounded fixtures. Compare repeated end states with the initial state and with reconstruction from the same authored inputs. Keep a separate holdout anatomy/parameter set that was not used to tune thresholds.

### 3.3 Timing and resource measurements

Measure from the same events in baseline and candidate: command received, input snapshot captured, job admitted, preparation finished, numerical solve finished, validation finished, accepted publication finished, and first frame displaying that accepted revision. Separately record any provisional frame. Report time to the first guide and time to the terminal guide/Final Skin; a fast intermediate layer does not establish a fast complete update.

Record capture and UI-thread blocking; contributor evaluation; mapping/composition; spatial-index work; correction; auditing; process/file transfers; publication and render upload. Stage durations may overlap. Use the critical-path wall time for end-to-end claims and do not add overlapping durations or independent speedup percentages.

For attribution, use bounded profiling and native counters. For final latency comparisons, disable heavyweight recording and use a monotonic clock. CUDA measurements must include completion events and synchronization at the declared timing boundary; timing host submission alone is invalid. Exclude setup only in explicitly labeled warm results, and report the excluded setup separately.

Start with five interleaved baseline/candidate sequences to establish variance and warm-up. For inexpensive workloads, collect at least 30 independent sequence repetitions and at least 100 warm edits per representative sequence. Report median, p95 (the 95th percentile), maximum, failures and sample counts. Consecutive edits are correlated: compare paired sequence summaries or bootstrap complete sequences, rather than treating every frame as an independent trial. For expensive whole-skeleton cases, start with ten paired replays and expand the sample if the uncertainty could reverse the decision. State that a tail estimate is exploratory when the sample is small.

Record peak process memory, retained native bytes, device memory, host/device transfer bytes, temporary disk bytes, process launches, allocations, candidate/contact counts, spatial-index rebuild/refit counts, touched triangles, affected contributors, solver iterations and invalidation reasons. Test repeated document close/open and memory-pressure eviction; a warm gain that causes unbounded growth is not acceptable.

### 3.4 Correctness categories and proposed decision criteria

| Category | Required comparison |
| --- | --- |
| Reuse with unchanged numerical operations | Identical acceptance decisions, topology, material/provenance and untouched coordinates; seek byte identity for changed output when operation order is unchanged |
| Reordered floating-point evaluation or GPU backend | Same accepted/rejected behavior away from numerical boundary cases; geometric differences within existing scale-aware tolerances; ambiguous threshold cases take the qualified precise path |
| New SCP deformation model | Full validity checks plus explicit approval of measured shape, material and history-dependence differences |
| Preview | Its approximation never becomes accepted state; compare visual error and reconciliation with the eventual accepted result |

Do not increase existing clearance, repair or solver tolerances to obtain parity. Distinguish sampled distance measurements from certified continuous bounds. Compare normals, feature contours, connected components, passages, self-intersections, source enclosure, material side, geodesic routes and downstream footprints where relevant. Use the full production audit on every experimental candidate, alongside targeted independent/adversarial checks.

The following are proposed engineering decision rules, to freeze before timing candidate variants: a performance change should reduce median end-to-end latency by at least 20% on its declared target workload with a paired uncertainty interval supporting a gain. Investigate any p95 regression above 10% on another eligible workload. If the baseline is already below the agreed interaction budget, additional code must have a concrete benefit beyond a tiny relative improvement. Report all rejected and fallback cases in the same denominator; never benchmark only successful fast-path hits.

Useful end-state targets to discuss are p95 accepted warm local VCP updates below 50 ms, UI-thread work below 4 ms per interaction frame, and a 16.7 ms total display-frame budget for a 60 Hz preview. These are proposed targets, not current performance or guaranteed outcomes. Step 1 can qualify a substantial intermediate gain without meeting the final 50 ms target. Hardware class, eligible edit sizes, memory ceilings and numerical shape limits must accompany any accepted target. Generic SCP edits have no fixed latency promise at this stage.

## 4 Step 1 Persistent incremental validation and contact queries

### 4.1 Hypothesis and retained state

Much of the current work concerns unchanged geometry or reconstructs query preparation that could survive successive edits. Test persistence separately from locality so the source of a gain is clear. Reusing a process alone may help startup and serialization while leaving the numerical bottleneck unchanged.

Prepare immutable scene geometry, per-object spatial indexes, a hierarchy of object bounds, topology/adjacency exclusions, accepted audit findings and their input signatures. Use stable physical instance identities and stable primitive identity within a topology revision. Include document/variant, layer, coordinates/frame, geometry, topology, clearance policy and auditor version in compatibility checks. A triangle number from a replaced mesh is not a reusable identity.

Keep an accepted scene and a job-owned candidate delta. Immutable indexes can be shared; mutable refit buffers, contact state and scratch storage require exclusive leases. Cancellation discards the candidate. Only successful current publication advances the accepted validation state. An obsolete completion cannot update the cache that a newer job will treat as accepted evidence.

### 4.2 Experiment variants

| Variant | Change from its control | Measurement and question |
| --- | --- | --- |
| V1A | Run the existing full audit through a retained native service or persistent worker with equivalent inputs | Remove repeated process/file preparation; retain every existing numerical check. How much cost is lifecycle overhead? |
| V1B | Reuse unchanged indexes and refit changed geometry, still auditing the complete result | How much preparation can be eliminated without reducing check coverage? |
| V1C | Validate only invalidated relationships, while the old full audit runs as a comparison oracle on every candidate | Does conservative change discovery reproduce complete-audit decisions and findings? |
| V1D | Add conservative separation bounds to skip provably distant pairs | Is bound maintenance cheaper than the queries it avoids? |

Each variant starts from the same authored inputs and accepted predecessor as its control. Benchmark candidate-only operation separately after the shadow comparison has established correctness; do not report an unmeasured subtraction of full-audit time as production performance.

### 4.3 How incremental coverage works

Build the changed set from both authored changes and the actual geometry produced by mapping/correction. Include the union of old and new tissue supports, transition regions, moved guide triangles, added/removed geometry, and policy changes. A solver can move a triangle outside the original predicted region; its actual motion must extend invalidation.

Query old/new or swept bounding volumes, expanded by clearance and numerical conservatism, against the complete scene hierarchy. Recheck changed-guide versus unchanged-guide, changed-guide versus changed-guide, changed-guide versus any nearby tissue/bone, and changed-tissue versus the guide including unchanged regions. Re-evaluate peer-overlap and upper/lower relationships using their different policies. Update adjacency exclusions after topology changes.

Do not store an all-pairs cache. Retain nearby interactions and hierarchical disjointness evidence with a bounded memory policy. Broad-phase bounds may safely include extra candidates; they must not omit a potentially interacting pair. A degraded refitted hierarchy can be rebuilt when query cost justifies it without changing the acceptance rule.

For a prior conservative minimum separation `d`, complete-primitive movement bounds `a` and `b` give the lower bound `d - a - b`. Skip a clearance query only when that lower bound exceeds the required clearance plus numerical margin. Bounds are measured from the state that produced `d`, or conservatively accumulated since it; applying only the latest small displacement to an old certificate is invalid. A sampled minimum distance is not a certified minimum and cannot support this skip.

Containment needs its own argument. For unchanged closed topology, a previously enclosed object remains inside during a continuous deformation with no boundary crossing. Use conservative continuous checks if relying on that argument. An endpoint intersection test alone cannot rule out a component passing through and ending outside. After topology change, new components, uncertain orientation or missing witnesses, rerun the necessary full containment checks. Closedness is reusable only while connectivity remains unchanged; degeneracy depends on positions and must be checked for changed incident faces. Conservative advancement is relevant background, not a substitute for implementing these coverage rules. [IPC technical supplement](https://ipc-sim.github.io/file/IPC-supplement-A-technical.pdf)

### 4.4 Verification and failure tests

Run the fixture matrix with the full auditor and incremental auditor observing the same frozen candidate. Compare admissibility, responsible objects, failure categories and retained findings. Investigate differing raw counts even if pass/fail agrees; ensure differences do not lose diagnostics or change a consumer contract.

Deliberately test a new contact outside the previous footprint; a distant source moving into the patch; a folded surface whose nearby sheet has different material identity; a changed clearance setting; deletion; zero tissues; component creation; topology replacement reusing vertex counts; and a large jump that crosses a shell. Include geometry near predicate tolerances and malformed stale-cache keys. Verify the qualified full path is selected when equivalence cannot be established.

Inject cancellation, worker failure, eviction and document close between candidate creation and publication. Reopen saved accepted geometry with an empty runtime cache and reconstruct the same findings. Repeat with simultaneous jobs sharing immutable source assets but separate mutable contexts.

### 4.5 Decision and application integration

Accept V1A/V1B independently if they preserve behavior and meet their performance criterion. V1C/V1D require zero missed rejection cases in the qualification corpus, an explicit review of change coverage, and complete-audit agreement on the holdout sequences. Differential success is necessary evidence; it is not a mathematical proof over all meshes.

Integrate an auditor strategy at the existing audit boundary. The application captures immutable inputs and requests a result; the native service owns geometry preparation and numerical checks. The coordinator retains output reservations, read validation, cancellation and publication. Use the same path for Desktop, Authoring, import/recovery-triggered evaluation and Final prerequisites. Keep the full auditor available for ineligible edits and diagnostics. A cache miss performs qualified work; it never converts a failed validation into success.

First enable the candidate in opt-in qualification builds with a full shadow audit. After approval, enable it for the proven eligibility class. Production shadow audits can be sampled for diagnosis, but every published candidate still needs the complete required assurance from either the incremental or full path. Version the preparation and audit-result schema, bound retained memory, and prove disposal on session close before release.

## 5 Step 2 Reusable VCP material mappings and contributor indexes

### 5.1 Hypothesis and validity boundaries

When a support and tissue Base remain compatible, many interpolation and material-query relationships remain unchanged as tissue Final geometry moves. Prepare these relationships once and evaluate changed values through them. Also retrieve affected contributors directly instead of scanning and composing every tissue.

For a fixed compatible mapping, the linear portion can be expressed as `displacement_i = W_i * (Final_i - Base_i)`. This notation covers interpolation, not the complete guide algorithm. Current deposition winners, sign tests, transition radius, exposure selection and clearance correction are nonlinear or piecewise-defined. Preserve those decisions. In particular, the current transition band depends on maximum displacement: changing depth can change the affected support even when the tissue Base is unchanged.

OpenSubdiv's precomputed stencils demonstrate the general reuse principle for fixed topology. They do not directly implement AnthroForge's guided mapping. [OpenSubdiv stencil tables](https://www.opensubdiv.org/docs/far_overview.html)

### 5.2 What to prepare and index

For each tissue physical instance, retain base-material addresses, interpolation primitive/weights where valid, branch/part/side, accepted support vertices/faces, transition preparation and its validity range, and the signature of the evaluated geometry. Keep the last accepted contribution until a replacement publishes, including after deletion or superseding edits.

For each guide, retain adjacency, metric-dependent weights/normals and sparse region-to-contributor lists. An overlap index stores actual support incidence; avoid a dense guide-vertex by tissue matrix or unconditional pairwise comparisons. Capture unchanged tissue geometry through immutable assets and frames. If the capture path still copies every unchanged tissue before discovering cache hits, the end-to-end benefit remains limited.

Topology sameness alone is insufficient for metric-dependent preparation. Changed edge lengths, normals, tissue sampling, crop, mirrored projection, chart orientation or support layer can invalidate different parts. Separate identity/topology, material mapping, geometric coefficients and current values. Cache keys must state which parts they depend on. A new parent-guide asset can carry a verified change map; absent that evidence, use the conservative invalidation path.

### 5.3 Experiment variants and execution

| Variant | Controlled change | Expected evidence |
| --- | --- | --- |
| V2A | Retain support adjacency, compatible weights, query preparation and base interpolation; keep composition unchanged | Same per-tissue field, fewer queries and lower preparation time |
| V2B | Add sparse contributor lookup and update only the old/new support closure | Same whole guide and unchanged outside region, work scaling with affected overlap rather than unrelated tissue count |
| V2C | Cache compatible parameter-response directions for repeated profile edits | Predictor or exact subexpression validity is explicit; reprepare when the piecewise regime changes |
| V2D | Preserve verified local equivalence across parent-guide revisions | Fewer unnecessary downstream field preparations without skipping affected material or shortest-path work |

Implement V2A separately for point, curve and surface bases. Their correspondence and deposition rules differ, so a single matrix shortcut cannot be assumed valid for all three. For V2B, seed the region from old and new supports and expand through intersecting material supports and the correction neighborhood until the existing closure rule is satisfied. Recompose that region from the accepted supporting guide and all current contributors there. Recompute exposure with stable ordering/tie behavior. Deleting the exposed muscle reveals the retained underlying contributions rather than subtracting the removed field from the final mesh.

Reuse a previous correction state only as an initial guess for the current problem. Reapply current clearance constraints and stopping checks. Never accumulate displacement onto an already displaced baseline on each edit. If local boundary constraints prevent a valid correction, enlarge the region or use the qualified full calculation with an explicit reason.

V2C is an optional extension after V2A/V2B. A factorization is reusable only when its numerical matrix remains valid; a constant sparsity pattern may justify symbolic reuse while still requiring numeric factorization. A response direction can be used as a predictor until contacts, exposure, band width or coefficients change. Do not advertise a globally linear tissue/guide model.

V2D must distinguish material transport from geodesic optimality. A shortest path can change because geometry away from the old path creates a shorter alternative. Preserve the exact path solver unless a separate sufficient certificate justifies reuse. Heat-method distances are approximate and must not silently replace the current accepted path contract. [Geometry Central distance methods](https://geometry-central.net/surface/algorithms/geodesic_distance/)

### 5.4 Verification and scaling tests

Compare per-tissue fields, support masks, final guide positions, topology, material metadata and full-audit outcomes with a clean recomposition. Verify untouched vertices bit for bit for eligible tissue-only edits. Test increasing and decreasing depth across a transition-band threshold, a footprint moving between triangles, exposure switching between two peers, deletion, crop-to-empty, two-sided geometry, mirrored reprojection, input-order permutations and batches accumulated before publication.

Run the same edit alone and after 100 out-and-back changes; the final authored state must produce the same accepted result within the declared equivalence category. Undo/redo must restore the expected accepted assets, with no ghost contribution left in the index. Empty layers retain identity and pass-through behavior.

For scaling, hold the edited tissue and nearby overlap group constant while adding unrelated distant tissues. Separately increase overlap density around that edit. Record prepared-map nonzeros, index bytes, touched supports, candidate contacts and total latency. The first experiment should demonstrate the elimination of unrelated repeated work; the second must reveal the real worst case when overlap closure becomes large. Report index-build cost and the number of edits required to amortize it.

### 5.5 Decision and application integration

Approve each base type and reuse class independently. Require clean-recomposition parity, complete audit agreement, deterministic ordering within the supported numerical contract, and measurable improvement after capture/publication costs. A useful optimization on surface VCPs need not wait for a valid point/curve shortcut; unsupported cases keep the existing evaluator.

Keep contribution ownership at the current guide/contribution boundary. Native code owns repeated geometry queries and mapping evaluation; the application supplies versioned immutable inputs and selects compatible preparation. Extend the existing edit-region mechanism and resource ownership, without introducing another scheduler or document writer. Publish the mesh, support index and preparation references coherently under the existing epoch/read guards.

Initially keep derived preparation disposable and rebuild it on reopen. If later persistence materially improves opening, introduce a versioned optional cache payload with strict compatibility checks; accepted geometry must remain usable when it is absent. Update guide-layer and Final consumer tests so a local speedup does not force unnecessary Final topology/reference reconstruction. Apply the approved change through the shared application operations used by every client.

## 6 Step 3 SCP deformation followed by correction

### 6.1 Hypothesis and the behavior decision

A small bone edit may be handled by deforming the complete accepted skeletal enclosure and correcting the resulting errors. This would avoid rebuilding a potentially long suffix of the enclosure-construction sequence. Existing construction-prefix checkpoints remain a control and a qualified recovery path.

Separate two questions. First, can a transported solution accelerate the same mathematical problem with the same rest material, constraints and convergence criteria? Second, would a new deformation model produce a more useful interactive result while satisfying the anatomical requirements? The second question is a behavior change. A valid closed enclosure can still have an unacceptable contour, bridge a passage or shift muscle material.

Preserve authored SCP state, guide material/rest state and the previous accepted solution as distinct records. A previous solution is a warm starting point, not a new rest shape. Likewise, velocities/contact multipliers inherited from an earlier solve must remain compatible with the new geometry and editing interpretation; authoring updates must not acquire unintended physical momentum. If the current construction process is history-dependent and has no equivalent complete-enclosure objective, record that finding before proposing equivalence.

### 6.2 Classify edits before selecting a strategy

| Edit class | First candidate | Eligibility and escalation |
| --- | --- | --- |
| Common translation of all physical inputs | Existing translated-enclosure reuse | Preserve its current configuration, normalization and source-equivalence guards |
| Common rigid rotation/translation | Transform guide and compatible material/query state | Qualify only when world-dependent settings, mirror planes, fields and all relevant constraints transform consistently |
| Small pose change of one SCP or subtree | Transport bindings and correct the current enclosure | Re-evaluate contacts with unchanged anatomy; a limb close to the torso is not independent |
| Small SCP shape change with stable correspondence | Interpolate through SCP material bindings, then correct | Check parameterization, contributor identity, local quality and newly active constraints |
| Large edit, missing correspondence or changed enclosure policy | Existing reconstruction, optionally after a bounded predictor trial | Do not stretch a local approximation beyond its qualified domain |
| New/deleted SCP or change in topology/passages | Rebuild the affected construction scope and emit transfer evidence | Ambiguous material remains a repair case |

### 6.3 Controlled experiment ladder

| Variant | Proposed calculation | Comparison |
| --- | --- | --- |
| V3A | Whole-input rigid reuse where eligible | Exact transform of the accepted guide and the current reconstruction behavior; verify equivariance rather than assuming it |
| V3B | Transport the accepted guide, then run a complete correction using the same defined objective | Current prefix replay and fresh reconstruction from the same authored inputs |
| V3C | Use the V3B predictor with adaptive local correction and complete validation | The complete-correction V3B result, isolating the cost and shape effect of locality |
| V3D | Optional reduced deformation or ARAP/cage model with prepared operators | V3B and reconstruction, explicitly as a different numerical model |

Start with V3B before V3C. Otherwise predictor quality, objective change and regional freezing become confounded. Keep remeshing disabled only within a declared eligible class where mesh-quality criteria remain satisfied; disabling required remeshing is not a performance improvement.

At initial construction, retain physical SCP contributor sets and material witnesses for guide regions. Use those witnesses to build a predictor: directly transport regions associated with one rigid SCP and blend qualified influence at joins. For deforming SCPs, compare their own stable surface/material coordinates with a coarse cage or sparse deformation graph. Contributor membership is evidence of influence, not a complete set of deformation weights; fit and validate the predictor rather than inventing nearest-bone ownership at a join.

Mean value coordinates provide an established cage-deformation option. Their preparation and potentially broad influence must be measured; a global dense weight matrix may undermine locality and memory goals. As-rigid-as-possible (ARAP) methods offer constrained surface deformation with reusable preparation under compatible control sets and weights. Neither provides bone enclosure, passage preservation or material semantics automatically. [Mean value coordinates](https://www.cse.wustl.edu/~taoju/research/meanvalue.pdf) · [CGAL surface deformation](https://doc.cgal.org/latest/Surface_mesh_deformation/index.html)

For V3C, start from changed contributor regions plus a connected transition and spatial contact neighborhood. Solve with the current far field as boundary data. Check contact, quality and boundary residuals, then enlarge the region and import new neighbors when required. A low residual only inside the region does not prove the far field has no response. Compare regional solutions against V3B and monitor boundary reactions and global residual information needed by the chosen objective. If repeated expansion approaches whole-mesh cost, use the complete correction rather than repeatedly restarting small solves.

Define a finite escalation policy before timing: bounded regional expansion, then complete correction, then qualified reconstruction where needed. Record the reason, attempts and total elapsed time. A stall, impossible configuration or ambiguous transfer remains visible; fallback cannot silently return an unqualified candidate. Escalation is application policy at the builder boundary, not a hidden numerical success flag.

### 6.4 Shape and sequence qualification

Use early-root, mid-chain and late-bone edits; isolated and joint regions; asymmetric anatomy; mirrored pairs; Follow Geometry, Fill Region and limb policies. Begin with small changes such as the recorded 0.2% SCP edit, then use a scale-relative sweep up to values that force escalation. Choose rotations and translations in model-scaled units; report actual displacement and bone extent instead of treating a single angular or distance threshold as universal.

For matching connectivity, compare coordinate error, normals, area/volume change, edge distortion and local feature locations. For different connectivity, use bidirectional surface-distance sampling with recorded sampling density and a separately identified conservative bound if one is computed. Report median, p95 and maximum errors; a small average must not hide a large crest or thin-gap error. Record all required enclosure and intersection checks independently.

Measure material behavior as carefully as contour. Track landmark guide addresses, physical contributor/side, geodesic changes, painted interiors/holes, mirrored orientation and upper-layer VCP bases. Rebuild representative downstream tissues and Final Skin. A fast root update that forces all descendants to repair or rebuild loses its intended benefit. A remesh must provide valid transfer where known and retain existing repair behavior where it is ambiguous.

Run out-and-back and alternate-order edits: A then B versus B then A, both ending at the same authored state. Compare each with fresh reconstruction and the original accepted state where applicable. Distinguish existing construction history effects from new drift. Run the long sequence with constant rest material, and inspect whether correction, contact state or predictor refresh causes accumulated shrinkage, bulging or material migration.

Use calibrated before/after sections and matching views of the pelvis/ilium, shoulder/axilla, ribs and close limb/torso passages. Review the actual meshes, not only a heat map or solver residual. The author/anatomy reviewer should judge silhouette, local contour and preserved openings using blinded baseline/candidate labels where practical. Capture explicit accepted or rejected shape differences and their location.

### 6.5 Decision and application integration

V3A can qualify as an equivalence-preserving extension only for its proven transformations. V3B/V3C need a stated objective, quality/clearance limits, material guarantees, sequence-drift limits, eligible edit range and fallback frequency. If their result differs from reconstruction, present those differences for approval even when every validity check passes. V3D always requires approval of the changed model and its limits. Set anatomical error thresholds before choosing the winning variant, with model scale and feature importance included.

Integrate the approved strategy through the existing skeletal builder composition point. The builder receives owned accepted geometry, immutable source states, the change description and compatible preparation. It returns a complete candidate, ancestry/material transfer, diagnostics and any versioned preparation. It does not schedule descendants or mutate the document. The coordinator accepts the SCP guide, recovers dependent constructions, evaluates tissues and advances subsequent layers in the established order.

Version builder behavior and derived caches. Keep old projects' accepted assets inspectable; invalidate incompatible preparation without rewriting authored coordinates. Where a new material/reference representation must be saved, add an explicit versioned codec and round-trip tests. Preserve current paired-SCP checkpoint boundaries in the reconstruction fallback. Verify Final's topology/reference compatibility logic after both fixed-connectivity updates and remeshing.

Ship the qualified eligibility subset first. Report latency including failed attempts, correction, validation and descendant updates. An opt-in solver policy belongs in development qualification until its product behavior is approved; avoid adding permanent user controls merely to expose experimental implementation variants.

## 7 Step 4 Persistent GPU execution

### 7.1 Choose workloads after the earlier experiments

Reprofile after steps 1 and 2, and after the chosen SCP strategy if step 3 is included. The SCP enclosure already has CUDA execution. The new question is which remaining mapping, spatial-query, correction and validation operations benefit from a persistent device representation. Compare against the improved CPU implementation, not the old full-scene path.

Prioritize many independent material samples, batched broad/narrow-phase queries, bounded contact reductions and solver sweeps with substantial parallel work. Small local edits may remain faster on the CPU. Keep CPU and GPU behind the same numerical contract and choose an execution policy using measured workload sizes and residency, rather than a fixed preference for the GPU.

### 7.2 Device ownership and execution graph

Retain compatible topology, material maps, sparse contributor data, positions, BVHs and solver buffers on the device. Upload changed parameters or geometry ranges, evaluate the candidate and return the data required for publication. Preserve the immutable accepted snapshot while an exclusively leased candidate is running. A single mutable context cannot be shared by simultaneous jobs for different documents or revisions.

Make synchronization explicit through completion events and leases. Cancellation marks work obsolete and stops at safe boundaries; it must not free memory still accessed by queued kernels. Reject obsolete results before publication. Device loss or allocation failure releases the candidate and invokes the existing failure/retry policy, or a previously qualified CPU fallback for that exact operation. No precision or validation downgrade is permitted as a recovery shortcut.

NVIDIA recommends minimizing host/device transfers; graph execution separates reusable workflow definition from repeated submission. Use those mechanisms only where profiling confirms a benefit. CUDA Graphs reduce submission overhead, not the number of contact pairs or the cost of an overlarge affected region. [CUDA best practices](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html) · [CUDA Graphs](https://docs.nvidia.com/cuda/cuda-programming-guide/04-special-topics/cuda-graphs.html)

### 7.3 Experiment variants

| Variant | Change | Required control |
| --- | --- | --- |
| V4A | Port one selected kernel with explicit transfers and synchronization | Identical inputs and the qualified CPU operation |
| V4B | Retain its preparation and buffers across the same edit sequence | V4A, separating residency gains from kernel throughput |
| V4C | Keep a complete mapping/query/correction subpipeline resident | V4B, including publication transfers and CPU-side orchestration |
| V4D | Replay a compatible CUDA Graph or batch independent regions | V4C, including graph construction/update and dynamic-contact cases |
| V4E | Optional display-buffer interoperability | V4C/V4D with ordinary upload, including Qt/render-thread synchronization and device ownership |

V4E is justified only if display transfer remains material; it is not a prerequisite for GPU numerical work. Saving, diagnostics and accepted CPU consumers may still require data copies, whose costs must be reported.

Use the current C++/CUDA stack first. Before adding a spatial-query or solver dependency, make a separate small compatibility trial for the repository's Windows compiler, CUDA toolkit/driver, required precision, deterministic ordering, license and portable packaging. A library's API or a successful Linux example does not establish AnthroForge compatibility. A dependency trial must not silently replace geometry predicates or tolerance behavior.

### 7.4 Parallelism and its boundaries

| Work | Parallel unit | Required coordination |
| --- | --- | --- |
| Independent VCP evaluations | Tissue or sample blocks | Same-layer semantics and actual construction dependencies |
| Mapping and contribution fields | Samples or contributors | Stable exposure/tie reduction and sparse assembly |
| Contact discovery | Spatial-query batches | Conservative coverage, duplicate handling and complete overflow handling |
| Independent correction regions | Region plus contact neighborhood | Merge regions that share constraints or can interact; reconcile seams |
| Iterative solver | Qualified independent vertex groups or parallel linear algebra | Convergence, update ordering and reduction precision |
| Guide layers | Independent work within a current layer | The successor consumes accepted/current predecessor geometry |

Do not parallelize ordered enclosure additions or consecutive dependent guide layers by applying independent mutations to copies and merging them afterward. Such a change requires its own defined algorithm and equivalence/shape study. A later regional wave through layers is possible only when region dependencies and material equivalence are sufficiently established; begin with the existing per-layer publication boundary.

CPU pools and native/GPU workers share the coordinator's resource budget. Measure oversubscription and rendering contention. GPU concurrency can improve throughput while increasing the latency of the user's active edit, so report both and prioritize the intended interaction.

### 7.5 Precision and performance qualification

Sweep changed vertices, sample counts, candidate pairs, overlap density and layer depth over small, representative and stress cases. Measure first use, warm use, eviction and reupload. Derive a CPU/GPU crossover including transfer, graph-update, synchronization and publication costs. A policy should not oscillate between devices on successive nearly identical edits; test residency-aware hysteresis as an explicit policy if needed.

Match the CPU result and current tolerances. Avoid nondeterministic last-writer-wins atomics for exposed contributors. Test stable IDs, tie ordering, duplicate contacts and reduction order. If lower precision is proposed, qualify it separately across scene scales and near-degenerate predicates; it is not an incidental implementation detail. Robust CPU checks for uncertain GPU predicates are acceptable when conservative, explicit and measured.

Exercise large contact counts, buffer overflow, small device budgets, concurrent view rendering, repeated open/close, cancellation, driver/device failure where testable, and supported CPU-only operation. Capacity overflow must expand, process in bounded chunks or take a qualified path; it must never silently drop candidates. Record peak VRAM with room for rendering and other app resources under the approved budget.

### 7.6 Decision and application integration

Approve only the workload/backend combinations that meet geometry equivalence and end-to-end performance criteria. Keep the CPU path for small or unsupported workloads. A faster kernel with slower accepted publication does not qualify. Record setup amortization, crossover sizes, device/driver coverage and the fallback rate.

Expose GPU evaluation through existing native adapters with a versioned preparation handle and explicit disposal. The session/resource lifecycle owns persistent contexts; the coordinator owns admission and publication. Keep backend selection independent from domain semantics. Application operations, tests and CLI/Authoring must exercise the same behavior without initializing Qt for headless numerical use.

Qualify the packaged application with the intended runtime dependencies and no development environment overrides. GPU and CPU paths need separate recorded outcomes. Ship only supported combinations, with diagnostics identifying an unavailable device or failed operation rather than an unexplained different shape.

## 8 Step 5 Optional immediate previews

### 8.1 Purpose and state boundary

A preview provides prompt visual feedback while the accepted result is still computing. It does not reduce the correctness work required for acceptance, and its latency must be reported separately. Introduce it only after the user approves the interaction and representative approximation/reconciliation behavior.

Use the prepared VCP mapping or SCP predictor from earlier steps. Prefer a cheap update whose invalidity can be recognized. If the predictor is ineligible, the last accepted shape remains visible while ordinary evaluation continues. Preview quality can vary with edit type, but its state must never masquerade as a current accepted guide.

Each preview carries document/variant identity, edit transaction/gesture identity, support-layer identity and revision, immutable source references and a monotonic request epoch. Store it in provisional presentation state. It cannot update accepted geometry, audit receipts, persistent material, topology references or the authoring history. Any approximate geodesic in a preview remains distinct from the accepted path result.

### 8.2 Experiment variants and scheduling

| Variant | Proposed feedback | What to establish |
| --- | --- | --- |
| V5A | Map a tissue depth/profile change through retained preparation | Visual latency, silhouette error and whether a useful preview is possible without a correction solve |
| V5B | Add a strictly budgeted correction or reduced SCP predictor | Improved appearance versus extra latency and the chance of misleading contact |
| V5C | Coalesce rapid requests and reconcile with the newest accepted result | Bounded queue, correct epochs, cancellation and absence of stale flashes |

Treat a continuous drag as the existing authored transaction/gesture model. Coalesce superseded evaluation requests to the latest requested parameters; do not discard semantically distinct commands or undo entries. Bound preview and exact-job work through the existing coordinator rather than starting an independent queue.

Begin with the existing drag/release scheduling policy. If exact evaluations are proposed during dragging, measure their effect on preview latency, rendering and accepted-result lag, then approve that scheduling change explicitly. On release, request the latest accepted calculation with its required audit. Cancellation restores the appropriate committed presentation. An exact completion from an earlier position cannot replace a newer preview or accepted result.

Dependent surface-hit operations continue to require a current addressed guide. A preview must not become a snapping/painting/import-placement surface. Operations that need no surface hit retain their existing availability. Save/recovery/exports use the established committed and accepted-state policy; provisional geometry is not serialized as an accepted guide. A whole-VCP move retains its existing Place/Confirm/Cancel behavior, which this performance work does not redesign.

### 8.3 User-visible verification

Use actual Desktop gestures on small, full-size and layered fixtures. Replay input at different rates, including bursts faster than solver throughput, reversals, large jumps and releases while old jobs are still active. Capture request-to-preview frame latency, displayed epoch, preview-to-accepted lag, frame p95/max and the fraction of frames meeting the agreed budget. An offscreen screenshot can establish appearance but cannot establish physical input-to-display latency; label those measurements separately.

Compare preview and accepted meshes using matched views and sections. Inspect feature movement, visible contact, holes/passages, mirrored sides and reconciliation jumps. Report geometric error in model units and visual error at stated camera/viewport settings. A large correction after release may make a low-latency preview misleading; include user review of that behavior in the decision.

Test failed exact evaluation, undo while pending, redo, repeated cancellation, document/variant switch, active-layer changes, saved snapshots, close/reopen and switching Final update modes. Accepted lower layers must remain available under existing rules. Verify the preview cannot leak into exported files, inspection reports that claim accepted state, attachment capture, subsequent tissue evaluation or undo snapshots.

### 8.4 Decision and application integration

Approve preview eligibility classes and the visual indication of provisional state based on concrete demonstrations. No additional accept button is proposed for ordinary edits. The final accepted result publishes automatically through the existing rules; failure preserves the last accepted result and identifies the reason. A preview that becomes unreliable should be suppressed rather than shown as if it were a valid contact solution.

Integrate a narrow provisional geometry channel into the existing presentation/resource model. Keep numerical prediction in native/application services and Qt responsible for display and gestures. Reuse the shared command transaction, cancellation and revision mechanisms. Dispose obsolete preview resources promptly and retain the accepted geometry needed for cancellation or failure.

Ship this as an independently reversible feature. Turning previews off must leave the accepted geometry, evaluation, saving and undo behavior identical. A preview success does not qualify the accepted-result performance target or compensate for a regression in exact evaluation.

## 9 Approval and integration sequence

### 9.1 Evidence required at each decision

| Gate | Reviewable deliverable | Decision |
| --- | --- | --- |
| Baseline and experiment scope | Pinned manifest, reproducible sequences, measured stage breakdown, known baseline failures, proposed targets and resource ceilings | Approve the bounded experiments and freeze comparison criteria |
| Persistent audit reuse | V1A/V1B geometry/diagnostic parity, lifecycle results, paired timing and retained-memory accounting | Integrate independently if useful |
| Incremental validation | Coverage argument, adversarial corpus, full-audit comparisons, failure receipts and conservative escalation policy | Approve supported eligibility classes for publication |
| Material-map reuse | Per-base parity, sparse-index scaling, overlap/removal/undo behavior and cache invalidation matrix | Integrate qualified classes through the shared guide evaluator |
| SCP update behavior | Matched shapes/sections, material and downstream effects, sequence drift, warm/fresh comparisons and escalation costs | Approve equivalent reuse or explicitly approve the changed numerical model |
| GPU execution | CPU parity, device precision/capacity/failure tests, crossover curve and packaged runtime results | Enable the measured workload/device combinations |
| Immediate previews | Real gesture recordings, displayed revision checks, error/reconciliation comparisons and persistence isolation | Approve interaction and eligible preview types |
| Release | Combined diff/design review, required automated results, GUI evidence, package/source archive verification and rollback path | Promote the approved implementation |

The decision can be accept, revise, restrict eligibility or reject. Record rejected approaches and why they failed, including a small speedup overwhelmed by maintenance or memory cost. Do not choose a variant solely because it is the fastest on one fixture. Shape, dependency and publication contracts have priority over a performance target.

### 9.2 How approved results become application changes

1. Reconcile with the current integration branch and reread the authoritative layer/mirror/save contracts. Port the accepted experiment as a minimal production change; leave unrelated experimental branches and trial code out.
2. Put variable policy at its current owner: validation strategy, contribution preparation, skeletal builder strategy, backend selection or preview presentation. Keep resource lifetime, command semantics, scheduling and publication in their existing shared mechanisms.
3. Add the necessary native contracts and resource leases, then migrate one representative caller end to end. Reuse existing registries and adapters. Every new or modified function must remain within 15 physical lines with meaningful responsibilities.
4. Cover all applicable callers: Desktop edits, public Authoring, batches, layer moves, mirrored instances, variants, imports/support refresh, undo/redo, reopening/recovery and Final Skin prerequisites. A fast path used only by a benchmark is not integrated.
5. Version changed numerical behavior, compatibility keys and payloads. Preserve authored values and accepted assets. Derived caches are optional unless a separately approved persisted material model requires them.
6. Update the [computation inventory and history](../computation_history.md) and affected workflow/API documentation in the same change. Record old/new approaches, reasons, eligibility, preserved contracts, measured results, rejected variants and limits. This planning document itself changes no computation entry.
7. Qualify the combined implementation, including new upstream changes. Keep a selectable qualified reconstruction/full-audit/CPU path as appropriate. Rollback disables the candidate strategy without changing authored state or claiming invalid assets are current.
8. Deliver the completed portable build at `E:/development/anthroforge/dist/<version>/AnthroForge.dist` and refresh `dist/AnthroForge-<version>-source.zip`. Preserve other versions. A worktree or temporary build is not the delivered application. Verify the promoted files before reporting delivery.

### 9.3 Automated verification

Use the repository's current development gate, including `tools/check.ps1` for the Windows development workflow. Start with focused contract groups such as guided batches, patches, paths/recovery, layer lifecycle/boundaries, mirror projection/orientation, SCP checkpoint replay, skin job lifecycle and publication. Add behavioral cases for the new boundaries, rather than tests that merely repeat the implementation. Rerun the complete required gate on the integrated result.

Reproduce relevant known failures on both baseline and candidate. Report unchanged baseline failures explicitly; do not count them as passing or silently exempt a required release check. New failures or new false acceptance block the affected integration. A complete-suite failure with no relation to the change still needs the repository's release decision rather than an invented waiver.

### 9.4 GUI verification

Inspect actual guided geometry, cross-sections, mirrored material orientation, layer transitions, failed/stale displays and Final deformation. For previews, use real gestures and verify the displayed epoch. Record viewport, camera and display conditions. Distinguish offscreen rendering, Desktop smoke launch and interactive acceptance; none stands in for all the others.

### 9.5 Packaging verification

Test normal startup with no arguments and with application environment overrides cleared. Run packaged Authoring through representative edits, audit, save and reopen. Exercise supported GPU and CPU paths, runtime discovery, missing/incompatible device diagnostics and worker failure. Check complete distribution contents and source-archive integrity. Record version, build/runtime hashes and the exact delivered path.

### 9.6 Result record for every experiment

Use a compact result table with these fields: variant and hypothesis; baseline/candidate revisions and binary hashes; fixture/replay hashes; effective settings; eligibility and invalidation rules; timing boundary; hardware/driver; repetition counts; cold/warm median and p95; uncertainty; failure/fallback count; memory and transfer peaks; geometry/diagnostic comparison; GUI observations; known limits; decision and approved scope; integration owner and rollback behavior.

Attach the smallest counterexample to every failed correctness assumption. Keep successful sequence manifests and enough small source fixtures to reproduce the decision. Preserve actual commands and inputs after the harness exists; the variant names in this plan are experimental identifiers, not claims that runnable tools already exist.

## 10 Immediate next actions after approval

1. Freeze the representative accepted projects and public edit sequences, record the manifest, and remeasure the pinned baseline. Resolve unavailable local assets by creating equivalent reproducible synthetic fixtures, clearly labeling any workload change.
2. Instrument the current capture, mapping, correction, audit and publication boundaries. Quantify how much time is spent in file/process work, spatial preparation, repeated full checks and downstream evaluation.
3. Run V1A and V1B with unchanged acceptance checks. In parallel only where ordinary independent execution is useful, prepare the V2A mapping captures; avoid competing performance measurements on the same CPU/GPU.
4. Review the evidence and freeze the next experiment scope. Pursue incremental validation and sparse recomposition if their remaining costs justify them. Keep the SCP numerical experiment and preview interaction decisions separate.

Research or prototype work can run independently across components when explicitly delegated, but hardware timing runs remain controlled and one writer owns each task branch. This document does not request or authorize extra agents.

## Task continuity

Step 1's first execution uses the supplied 58-SCP inventory and 16 newly authored synthetic muscles. See the [measured results and integration limits](guided-surface-validation-step1-results.md) and [execution record](guided-surface-validation-step1.md). The prototypes remain isolated from application publication; later steps have not been implemented by this study.

- Task branch: `codex/guided-surface-update-plan`; integration branch: `main`.
- Starting revision: `f7cf75bf282ea8aaa2e99e2b5c8f9cb5760ed950`.
- Active writer: this Codex chat; documentation only.
- Current state: complete documentation for all five experiment plans, the common measurement/verification protocol and the approval/integration sequence.
- Document verification: reviewed claims against the named code and qualification records; reviewed each step for hypothesis, controlled variants, correctness/performance checks, eligibility, failure handling and integration. All 32 local file/heading links passed verification; seven external primary-source links are included. Diff whitespace checks passed.
- Application verification: no numerical experiments, automated application tests, GUI checks or packaging builds were run for this documentation-only change. Proposed latency targets and decision thresholds remain proposals.
- Next action: review and approve the intended experiment scope and criteria, then execute the baseline manifest and measurement work in section 10. No implementation is pending within this document-writing request.
- Repository delivery: the completed document is committed and pushed on the named task branch. The integration checkout acquired another writer's unpushed commit during this task, so this documentation branch remains separate; no unrelated commit was published or checkout switched. Reconcile with current main when integrating the document. Unrelated work in the main project directory is preserved.
