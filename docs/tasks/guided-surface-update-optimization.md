# Guided surface update optimization experiments and integration plan

**Status:** Proposed experiments and integration criteria for approval.

**Date:** 3 December 2026, Europe/Bucharest.

**Measured priority update:** the [complete SCP experiment](guided-surface-scp-profile-results.md) reproduced 165.4–167.2-second accepted updates. Ordered enclosure reconstruction and dependent geodesics dominate; downstream VCP auditing totals under one second. For this workload, run step 3's complete-enclosure update experiment before further step 1 integration. The numbered workstreams below retain their original identifiers.

**Confirmed architectural direction, 3 December 2026:** automatic SCP-tree changes reconstruct the guide and establish its bindings; fixed-domain edits to an existing SCP resolve attachments through the common dependency lifecycle. The later topology/indexing clarification below also routes attachment-domain changes into full recapture/rebuild. These are mutually exclusive construction and resolution triggers, not strategies selected by a guide-builder compatibility test. Sections 6.2 and 6.5–6.6 supersede the earlier proposal of a compatibility-gated fast path inside AVBD.

**Additional architecture proposal:** section 6.7 assesses consumer-independent propagation assembled from parent/child mathematical DTOs. The inspected functionality presents constraints on that contract, but no identified requirement for the numerical core to know actor types. The proposed DTO layout and execution boundaries still need implementation qualification.

**Confirmed first-refactor boundary:** guide-to-VCP attachment integration is deferred. Existing VCP support, path/patch construction, layer evaluation and mirrored reconstruction remain on their current paths. Section 6.8 narrows the first refactor to the shared attachment core, existing SCP attachment behavior and the contract needed for SCP-to-guide propagation. The VCP cases in section 6.7 remain future integration requirements.

**Confirmed SCP attachment-domain contract:** ordinary attached-SCP edits preserve topology, indexing and element identity. A domain change requires full affected recapture/rebuild, even with an unchanged SCP tree. This supersedes the earlier requirement to preserve SCP remesh recovery in ordinary propagation. The [Boolean usage audit](scp-boolean-usage-audit.md) records existing producers, consumers and incomplete enforcement; no Boolean code has been removed.

**Confirmed Boolean boundary:** retain Boolean construction for the first refactor. Geometry producers report topology/indexing replacement before admitting dependent attachment updates; the shared lifecycle performs recapture/rebuild. The numerical attachment core has no Boolean-specific recovery responsibility. The [producer/publication pseudocode](attachment-propagation-pseudocode.md#11-trigger-routing-and-performance-boundaries) makes this boundary explicit.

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
| Skeletal construction and attachment resolution | [skin_avbd.py](../../src/anthroforge/application/skin_avbd.py), [skin_avbd_checkpoints.py](../../src/anthroforge/application/skin_avbd_checkpoints.py), [enclosures.py](../../src/anthroforge/avbd_runtime/enclosures.py) | Keep reconstruction at the builder boundary; route existing-SCP edits through the shared attachment dependency lifecycle, followed by qualified correction |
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

An existing SCP edit resolves the complete skeletal enclosure's retained attachments and corrects the resulting errors. The numerical experiment must establish the supported shape behavior and cost of this operation. Its lifecycle avoids rebuilding a potentially long suffix of the enclosure-construction sequence. Existing construction-prefix checkpoints remain a comparison control and part of explicit construction; they are not an automatic fallback from attachment resolution.

Separate two questions. First, can a transported solution accelerate the same mathematical problem with the same rest material, constraints and convergence criteria? Second, would a new deformation model produce a more useful interactive result while satisfying the anatomical requirements? The second question is a behavior change. A valid closed enclosure can still have an unacceptable contour, bridge a passage or shift muscle material.

Preserve authored SCP state, guide material/rest state and the previous accepted solution as distinct records. A previous solution is a warm starting point, not a new rest shape. Likewise, velocities/contact multipliers inherited from an earlier solve must remain compatible with the new geometry and editing interpretation; authoring updates must not acquire unintended physical momentum. If the current construction process is history-dependent and has no equivalent complete-enclosure objective, record that finding before proposing equivalence.

### 6.2 Separate construction triggers from attachment resolution

The user confirmed a lifecycle contract: a change to SCP-tree structure reconstructs the guide; an ordinary fixed-domain change to an existing SCP automatically resolves its dependents' attachments. The later clarification also classifies attached-SCP topology/indexing changes as recapture/rebuild operations. The distinction belongs in the shared change/dependency model. A guide-update worker must not decide whether it has a compatible guide and then choose reconstruction or deformation.

| Cause | Scheduled operation | Result |
| --- | --- | --- |
| Initial construction or SCP-tree change, including addition, removal, reparenting or physical-instance membership | Construct the guide from the evaluated skeleton and capture its bindings | Publish the guide, binding definition and source revisions as one accepted structural generation |
| Pose, scale or shape edit of an existing SCP preserving its attachment topology/indexing domain | Evaluate affected SCP geometry/poses, then resolve dependent attachments | Publish corrected and validated guide geometry using the existing binding definition |
| Change to attached SCP topology, indexing or element identity | Full affected recapture/rebuild through the shared construction lifecycle | Establish a new binding/guide generation; no propagation using old indexed bindings |
| Tree and value edits in one transaction | One structural construction from the final evaluated transaction state | Its captured inputs already include those values; no separate resolution of the superseded guide |
| Explicit rebuild or change of construction definition | Explicit construction lifecycle | Establish a new guide/binding generation; do not classify ordinary SCP deformation this way |

Separate the persistent binding definition from its evaluated geometry. Construction reads the current SCP geometry to establish that definition, but those capture-time reads do not make every later geometry edit a reconstruction trigger. Live geometry/pose dependencies belong to attachment resolution. The construction job still observes its numerical input revisions for safe publication.

Structural construction supersedes work for the previous generation. All hierarchy propagation needed by that construction is a prerequisite; it must not independently schedule resolution of the old guide. A later value edit uses the resulting binding generation. Authoring/geometry publication must enforce the fixed attachment domain, including equal-count reindexing and unexpected topology changes caused by a generated Boolean result; such changes enter recapture/rebuild before ordinary attachment evaluation. The existing coordinator coalesces work and rejects stale results; no competing guide-specific event loop is introduced. This structural/value separation has precedent in [OpenUSD change notices](https://openusd.org/release/api/class_usd_notice_1_1_objects_changed.html), where a structural resync subsumes the affected value notices; AnthroForge should use its own dependency system rather than import USD.

The binding definition is a required input to a resolution job. Initial construction, file migration and recovery establish that state before resolution can run. Missing/corrupt state or a material location that cannot resolve is an initialization or attachment failure, not a reason to silently invoke the enclosure builder. Preserve shared repair/error semantics. Numerical validation and stale-revision checks remain required; they establish correctness, not which automatic trigger fired.

### 6.3 Controlled experiment ladder

| Variant | Proposed calculation | Comparison |
| --- | --- | --- |
| V3A | Whole-input rigid reuse where eligible | Exact transform of the accepted guide and the current reconstruction behavior; verify equivariance rather than assuming it |
| V3B | Transport the accepted guide, then run a complete correction using the same defined objective | Current prefix replay and fresh reconstruction from the same authored inputs |
| V3C | Use the V3B predictor with adaptive local correction and complete validation | The complete-correction V3B result, isolating the cost and shape effect of locality |
| V3D | Optional reduced deformation or ARAP/cage model with prepared operators | V3B and reconstruction, explicitly as a different numerical model |

Start with V3B before V3C. Otherwise predictor quality, objective change and regional freezing become confounded. Split V3B into attachment-only and attachment plus 1, 3 and 10 complete-envelope correction frames. Preserve guide connectivity in this first experiment and report every edit that fails quality or acceptance; failure must not be hidden by remeshing or automatic reconstruction.

At initial construction, retain physical SCP contributor sets and material witnesses for guide regions. Use those witnesses to build a predictor: directly transport regions associated with one rigid SCP and blend qualified influence at joins. For deforming SCPs, compare their own stable surface/material coordinates with a coarse cage or sparse deformation graph. Contributor membership is evidence of influence, not a complete set of deformation weights; fit and validate the predictor rather than inventing nearest-bone ownership at a join.

Mean value coordinates provide an established cage-deformation option. Their preparation and potentially broad influence must be measured; a global dense weight matrix may undermine locality and memory goals. As-rigid-as-possible (ARAP) methods offer constrained surface deformation with reusable preparation under compatible control sets and weights. Neither provides bone enclosure, passage preservation or material semantics automatically. [Mean value coordinates](https://www.cse.wustl.edu/~taoju/research/meanvalue.pdf) · [CGAL surface deformation](https://doc.cgal.org/latest/Surface_mesh_deformation/index.html)

For V3C, start from changed contributor regions plus a connected transition and spatial contact neighborhood. Solve with the current far field as boundary data. Check contact, quality and boundary residuals, then enlarge the region and import new neighbors when required. A low residual only inside the region does not prove the far field has no response. Compare regional solutions against V3B and monitor boundary reactions and global residual information needed by the chosen objective. If repeated expansion approaches whole-mesh cost, use the complete correction rather than repeatedly restarting small solves.

Define finite correction effort before timing: bounded regional expansion, if studied, followed by complete correction. Record the reason, attempts and total elapsed time. A stall, impossible configuration or ambiguous transfer remains a visible attachment/correction failure while the previous accepted guide is retained. Reconstruction is the structural or explicit construction operation from section 6.2; it is not the last rung of an automatic deformation fallback chain.

### 6.4 Shape and sequence qualification

Use early-root, mid-chain and late-bone edits; isolated and joint regions; asymmetric anatomy; mirrored pairs; Follow Geometry, Fill Region and limb policies. Begin with small changes such as the recorded 0.2% SCP edit, then use a scale-relative sweep up to values that force escalation. Choose rotations and translations in model-scaled units; report actual displacement and bone extent instead of treating a single angular or distance threshold as universal.

For matching connectivity, compare coordinate error, normals, area/volume change, edge distortion and local feature locations. For different connectivity, use bidirectional surface-distance sampling with recorded sampling density and a separately identified conservative bound if one is computed. Report median, p95 and maximum errors; a small average must not hide a large crest or thin-gap error. Record all required enclosure and intersection checks independently.

Measure material behavior as carefully as contour. Track landmark guide addresses, physical contributor/side, geodesic changes, painted interiors/holes, mirrored orientation and upper-layer VCP bases. Rebuild representative downstream tissues and Final Skin. A fast root update that forces all descendants to repair or rebuild loses its intended benefit. Later guide/VCP remeshing retains its existing transfer/repair contract; attached SCP domain replacement instead requires recapture/rebuild and is not an ordinary-update experiment.

Run out-and-back and alternate-order edits: A then B versus B then A, both ending at the same authored state. Compare each with fresh reconstruction and the original accepted state where applicable. Distinguish existing construction history effects from new drift. Run the long sequence with constant rest material, and inspect whether correction, contact state or predictor refresh causes accumulated shrinkage, bulging or material migration.

Use calibrated before/after sections and matching views of the pelvis/ilium, shoulder/axilla, ribs and close limb/torso passages. Review the actual meshes, not only a heat map or solver residual. The author/anatomy reviewer should judge silhouette, local contour and preserved openings using blinded baseline/candidate labels where practical. Capture explicit accepted or rejected shape differences and their location.

### 6.5 Decision and application integration

V3A is an exact-motion control for proven transformations. V3B/V3C need a stated objective, quality/clearance limits, material guarantees, sequence-drift limits, supported edit range and failure frequency. If their result differs from reconstruction, present those differences for approval even when every validity check passes. V3D requires approval of its changed model and limits. Set anatomical error thresholds before choosing a numerical variant. The confirmed trigger architecture does not by itself prove that attachment transport or a short correction produces acceptable geometry.

Integrate guide attachments at the system-wide attachment lifecycle. SCP parenting, anchors, attached curves, tissue constraints, shortcut bindings and guide material attachments must declare their sources, retained reference data and produced outputs through the same lifecycle contract. Preserve their distinct policies for orientation, material correspondence, blending and recovery. Reuse the existing numerical attachment records/kernels where their semantics match. Common lifecycle does not mean forcing every binding domain into the fiber field, one numerical algorithm, one giant task or a new event bus.

The skeletal builder constructs and binds a new guide generation. The shared dependency mechanism schedules existing-SCP attachment resolution; the guide consumer transports vertex positions and invokes the qualified AVBD correction as its domain-specific computation. Both operations use the existing coordinator's owned snapshots, prerequisites, reservations, cancellation and publication. Only an accepted current guide wakes downstream material/path/tissue consumers. AVBD does not choose whether the change was structural.

Each consumer declares its complete computation inputs, not just the surfaces carrying its bindings. For the guide, correction and enclosure validation also depend on current SCP obstacles: an SCP with no directly attached guide vertices can still move into the envelope. Those changes belong to the resolution/correction dependency path and must not be missed by an index of attachment owners alone.

Retain binding definitions, source reference assets, guide material/rest data and accepted evaluations with explicit document/history ownership. Version the representation and codecs; preserve ordinary/extended save contracts and make migration establish required binding state. A disposed or restarted runtime can recreate device/query preparation from these resources. Binding definitions needed to interpret future updates are not merely optional transient caches. Do not recapture them from the latest corrected shape on each edit. Preserve current paired-SCP checkpoint boundaries for structural construction and verify Final correspondence after both resolution and reconstruction.

Qualification builds may compare numerical variants, but production integration must implement the approved trigger contract. Measure every attempted edit, correction failure and downstream update. No ordinary existing-SCP edit should enter the enclosure-construction path because a cache, binding check or numerical attempt failed.

### 6.6 Refactor scope and architectural verification

The current implementation already has reusable numerical kernels, but the dependency/lifecycle model still collapses construction and resolution:

| Current responsibility | Evidence | Required change |
| --- | --- | --- |
| Structural indexing | [document_index.py](../../src/anthroforge/core/document_index.py) reuses relationship indexes across value edits | Derive a dedicated SCP-tree/physical-membership identity. Do not use the entire document structure identity, which also changes for unrelated controls, tissues and guide layers. |
| Guide dependency edges | [guide_dependencies.py](../../src/anthroforge/core/guide_dependencies.py) connects every SCP geometry/pose to the same root-guide output | Model guide construction/binding definition separately from its evaluated attached surface. Value changes reach resolution, not construction. |
| Guide currentness and scheduling | [guiding_surface.py](../../src/anthroforge/application/guiding_surface.py) mixes configuration/tree and source reads; [skin_stages.py](../../src/anthroforge/application/skin_stages.py) maps that work to a build | Split structural provenance, captured bind references and live evaluation provenance; remove the all-purpose rebuild route from ordinary SCP propagation. |
| Attachment participation | [attachment_references.py](../../src/anthroforge/core/attachment_references.py) covers some consumers while SCP parenting, guide landmarks and other bindings declare relationships elsewhere | Establish common dependency declarations and binding lifecycle operations across attachment consumers, retaining each consumer's placement/material policy. |
| Numerical binding operations | [point_attachments.py](../../src/anthroforge/native/point_attachments.py) and [material_bindings.py](../../src/anthroforge/native/material_bindings.py) already handle generic capture/resolution | Reuse these behind the common lifecycle. Adapt data ownership and consumer contracts instead of creating guide-only attachment mathematics. |

Implementation increments must cover complete responsibilities: first structural/value change semantics and binding provenance; then the shared attachment core and its existing SCP callers, including their dependency/publication paths; then guide construction plus automatic attachment resolution and correction. Guide-to-VCP support integration follows separately under section 6.8's scope boundary. Existing users of shared kernels must retain their behavior throughout these increments, even when their adapters are not being migrated. A fiber-only helper extraction does not establish the required architecture. This is a broader refactor than adding an AVBD fast path, even though it should reuse the native mathematics and current coordinator.

Architectural acceptance tests must observe scheduled work as well as geometry:

- Editing an existing SCP's pose or shape schedules **zero guide-construction jobs** and resolves the affected attachment outputs, including propagated children and mirrored instances.
- A tree edit creates one new guide/binding generation from the evaluated skeleton and schedules no resolution against the superseded generation. A mixed transaction follows this same rule without duplicate automatic triggers.
- Numerical failure, worker restart, missing runtime preparation and cancellation do not turn resolution into reconstruction. Invalid outputs remain unpublished; runtime preparation can be regenerated without redefining bindings.
- Editing while construction is pending, undo/redo, save/reopen, legacy migration and document/variant switching preserve generation ownership and stale-result rejection.
- Existing SCP, anchor, curve, tissue-constraint, shortcut and guide-landmark behaviors retain their placement, correspondence and dependency contracts. Guide vertices join this system without synthetic scene objects per vertex.

Large fixed-domain edits must retain the established frame rules. SCP topology/indexing replacement requires full affected recapture/rebuild through a declared lifecycle operation. Test that stale bindings cannot be evaluated and that equal-count reindexing is detected. A failed fixed-domain frame calculation must not quietly become a guide-builder selection policy. Existing generated Boolean changes and remesh-preservation tests conflict with the clarified contract and need deliberate revision, as documented in the [usage audit](scp-boolean-usage-audit.md).

### 6.7 Consumer-independent propagation assembled from actor DTOs

The proposed propagation service queries attachment participants through adapters against one immutable document snapshot, assembles their numerical descriptions into a common graph, computes propagation, and routes accepted results back through the coordinator. Actors supply their meaning at capture and publication boundaries. The numerical core handles surfaces, material coordinates, frames, point arrays, weights, constraints and explicit operation inputs/outputs. It must not inspect whether a consumer is an SCP, guide, VCP, anchor or curve.

There is a concrete starting point: [native/attachments.py](../../src/anthroforge/native/attachments.py) already packs SCP inputs into arrays, calls native propagation and unpacks the results. Its adapter still accepts SCP objects and emits SCP objects. The migrated [attachment wave kernel](../../native/migration/attachment_wave_reference.hpp) also has numerical operations and wave offsets, but separates SCP and fiber operation types; the active `af_propagate_spatial` route is an ordered SCP traversal. This is evidence to reuse and generalize the existing numerical operations, not evidence that the proposed complete service already exists.

The proposed contract has five data boundaries. Names below describe responsibilities, not a commitment to five new classes:

| Data boundary | Required content | Ownership |
| --- | --- | --- |
| Parent geometry description | Stable output identity/revision, owned current/reference geometry, topology and material domain, coordinate transform, instance/reflection data | Producer adapter captures accepted geometry or declares a dependency on a pending producer output |
| Consumer response description | Output slots, retained local points/frames and rest/reference state, numeric response rules, editable degrees of freedom and constraints | Consumer adapter describes its required calculation; it supplies no live actor callback to the numerical worker |
| Attachment relation | Binding identity, source output/material address, destination slot/range, local offset, influences/weights and orientation/transport rule | The retained binding is authoritative; parent capabilities and consumer requirements are checked when assembling it, not independently recaptured by both sides |
| Propagation graph | Read/write slots, operation kinds, array ranges, dependencies, independent waves and required construction/acceptance boundaries | Shared assembler compiles the affected dependency closure; reusable structure is retained across value edits |
| Result and provenance | Slot values, per-operation outcome, material provenance, input revisions and structural generation | Worker-owned candidate; an external routing table maps opaque slots to actors only after coordinator acceptance |

An actor can be both producer and consumer. A guide consumes SCP surfaces and produces a surface used by VCP construction; an attached SCP can produce the frame and geometry consumed by further attachments. The representation is a dependency graph with multiple inputs, not a single-parent tree. Many per-vertex bindings are array ranges, not individual scene entities or jobs. Output addresses remain explicit and traceable; consumer independence must not erase identity needed for debugging or ownership.

Compile mathematical operations such as material-location resolution, frame placement, weighted point transport and constraint-goal evaluation. A new actor combining existing operations should require only an adapter. A genuinely new mathematical response can require a new numerical operation and its tests; generalization does not make all response models equivalent. For comparison, [UsdSkelSkinningQuery](https://openusd.org/release/api/class_usd_skel_skinning_query.html) exposes point/normal and transform evaluation over numerical transforms and influences, but its transform operation cannot represent nonconstant point influences. AnthroForge should likewise distinguish mathematical output contracts without actor-type switches or a new USD dependency.

**Deferred integration boundary: layered VCP execution.** Today a guide change can affect material landmarks, exact geodesics, guided patches/charts, VCP Base, Rest, Intrinsic and Final, and then the next guide. When VCP support integration is undertaken, the common propagation service must cover that chain's attachment relationships. It must not silently replace its construction semantics with deformation of a previously generated mesh. This chain is not a first-refactor acceptance requirement; its existing evaluation remains in place.

The ordered chain is: current layer N → resolve support attachments → required path/patch construction → VCP base/rest/intrinsic/final evaluation → layer N+1 composition/correction → next attachment wave. Actor adapters describe these dependencies and produced numerical data. Existing geometry evaluators can initially remain coordinated producers between propagation waves. Alternatively, an evaluator can become an explicit numerical operation in the common graph after its contract is extracted. Either way, the engine sees an input/output dependency and mathematical operation, rather than an `if VCP` branch.

One common data representation does not require one uninterrupted solve from a frozen set of parent meshes. New parent geometry may be produced partway through the chain. The executor must respect those readiness and acceptance boundaries. It must also preserve the current behavior that an accepted lower guide remains usable if a later layer fails; a single all-scene commit would change that contract. The existing coordinator owns queues, cancellation, read validation and publication, while the propagation service owns attachment assembly and computation. Notifications to actors occur through accepted publication rather than worker-side mutation or callbacks that independently reschedule the same work.

Critical cases found in the inspected implementation:

| Case | Why a minimal points-and-triangles DTO is insufficient | Required representation or boundary |
| --- | --- | --- |
| Guide/VCP material correspondence after remeshing, deferred | [guide_correspondence.py](../../src/anthroforge/application/guide_correspondence.py) uses layer identity, original geometry, contributor ancestry, normals and ambiguity-aware recovery | Retain those contracts for later guide-to-VCP integration. Ordinary attached-SCP propagation has a fixed domain; SCP domain changes trigger recapture/rebuild instead. |
| VCP shape semantics | [tissue_sources.py](../../src/anthroforge/application/tissue_sources.py), [guided_tissue_charts.py](../../src/anthroforge/application/guided_tissue_charts.py) and [tissue_evaluation.py](../../src/anthroforge/application/tissue_evaluation.py) distinguish guided point/curve/surface bases, charts, profiles, relaxation and cropping | Transport material supports through the shared service, then run required numerical construction operations. Transporting old vertices is a separate shape-policy experiment if it changes these results. |
| Shortest paths | [guided_geodesic.cpp](../../native/src/guided_geodesic.cpp) performs exact propagation between material landmarks | Moving landmarks or old path samples does not establish a new shortest path. Retain an exact-path operation, prove reuse, or explicitly qualify a changed path contract. |
| Layer ordering and geometry feedback | [guide_dependencies.py](../../src/anthroforge/core/guide_dependencies.py) and [guide_layers.py](../../src/anthroforge/application/guide_layers.py) require accepted preceding guides and current tissue contributions | Represent the staged DAG explicitly; prevent a VCP from consuming the successor guide to which it contributes. Inputs may refer to produced geometry slots, not only initial meshes. |
| Mirrored counterparts | [vcp_mirror_construction.py](../../src/anthroforge/application/vcp_mirror_construction.py) reflects landmarks, projects onto the actual support, reconstructs paths/patches and corrects chart winding | Preserve reflection, physical instance identity, projection and handedness operations. Reflecting a final mesh alone is not the current behavior on an asymmetric guide. |
| Shortcut back-solving | [shortcut_attachment_evaluation.py](../../src/anthroforge/application/shortcut_attachment_evaluation.py) keeps temporary bindings and preserves owner anchors while solving placement | Compile the existing inverse-placement constraint and its evaluation order. Do not assume every relationship is simple forward following or add unrestricted reverse dependency edges. |
| Different frame responses | The attachment kernel distinguishes anchor origin/offset, follow-rotation, deformation flow and retained scale | Express those as mathematical response rules. A full frame, a translation and a weighted point field are distinct outputs; do not reduce them all to a position delta. |
| Nonattachment interactions | Guide correction and tissue relaxation see obstacles and constraints beyond the direct binding owners | Declare those inputs explicitly, including an SCP with zero directly attached guide vertices. Keep solver/rest/contact state separate from bind definitions and authored parameters. |
| Asynchronous lifetime | Jobs and the coordinator own snapshots, leases, revisions and accepted output boundaries | DTOs must reference owned immutable buffers or leased resources. Reject stale results before routing them to actors; preserve undo, manual evaluation, variants, cancellation and save/reopen semantics. |

None of these cases currently establishes a fundamental blocker to consumer-independent propagation. They do prevent a narrower implementation that assumes one generic point transform, static parent geometry for the entire update, or unconditional immediate mutation of every child. This assessment is based on source inspection; it is not a passing implementation or behavioral qualification.

Performance and traceability requirements:

- Retain compiled relationships and shared immutable geometry; update the affected buffers and dependency closure. A common representation does not justify repacking/copying the entire scene on each edit.
- Preserve stable operation IDs, source/output slots, binding IDs, input revisions, status and timings. A failing numerical case should be exportable as owned DTO data plus a routing/provenance manifest, so it can be replayed without the application actors.
- Test the same mathematical DTOs through different synthetic actor adapters and require equal results. Trace that fixed-domain SCP edits still schedule zero guide-construction operations and that structural/domain construction replaces the binding generation once.
- Differentially qualify current fixed-domain SCP/anchor/constraint/shortcut behavior and asymmetric mirrors. Qualify topology/index changes through recapture/rebuild under the confirmed contract. Layer ordering, guide/VCP material recovery and VCP shape/path contracts remain later consumer-integration checks.

The later VCP integration prototype should exercise the complete SCP → layer-0 guide → guided VCP → successor-guide chain, including one intermediate geometry-production boundary and asymmetric mirrored support. The first refactor instead follows the narrower acceptance scope below. Both preserve the previously confirmed separation of structural construction and ordinary attachment resolution.

### 6.8 Initial refactor boundary and remaining decisions

The detailed [DTO and propagation pseudocode](attachment-propagation-pseudocode.md) defines parent/child contracts, retained bindings, graph assembly, traversal, calculation and coordinated distribution for this scope. Its [CUDA execution contract](attachment-propagation-pseudocode.md#13-cuda-execution-contract) requires a packed numerical backend and an early device-execution proof, with material-resolution and AVBD process boundaries represented explicitly.

The user explicitly deferred guide-to-VCP attachment integration on 3 December. This narrows implementation scope, not the consumer-independent numerical contract. Existing VCP behavior remains operational through its current evaluator; this refactor does not promise to remove the measured downstream geodesic cost. A VCP-related caller of a shared kernel remains a regression responsibility if that kernel changes, without requiring migration of its complete support lifecycle.

The numbered concerns from the architecture discussion resolve as follows:

| Concern | First-refactor disposition | Concrete design and verification |
| --- | --- | --- |
| 1. Dependency ordering and staged execution | Still required, with a smaller initial graph | Assemble explicit numerical input/output slots for the affected attachment closure. Evaluate parent frames before dependent placements and independent operations in the same ready wave. A child can become a parent through its output slot. Geometry that must be regenerated remains an explicit coordinated producer. Verify a multilevel SCP chain and an attached point batch, including a case that needs newly produced geometry. |
| 2. VCP response includes construction, not just transport | Deferred | Preserve current guided point/curve/surface, path/patch and Base/Rest/Intrinsic/Final evaluation. Do not implement a substitute VCP deformation policy as part of the core refactor. |
| 3. Attachment domain identity | Simplified by the confirmed fixed-topology/indexing contract | Preserve indexed addresses and captured frame data during ordinary edits. Source topology/index changes require full affected recapture/rebuild. Enforce this at authoring/geometry publication, not through a guide-worker compatibility selector. No general SCP remesh recovery is required in the ordinary CUDA path. |
| 4. Mirroring and shortcut back-solving | Partly deferred with 2 | Mirrored VCP projection/path/patch reconstruction waits. Existing SCP mirrored-parent attachment and shortcut anchor back-solving remain in scope. Represent reflection/instance data and inverse-placement constraints numerically, preserving evaluation order and existing rotation/flow/scale behavior. |
| 5. Ownership, revisions and publication | Still required; use the existing coordinator | Capture DTOs from a coordinated document snapshot, retain immutable geometry leases, calculate into owned result buffers and publish through existing read validation. Verify cancellation, an intervening edit, undo and structural replacement while work is pending. Stale-result rejection protects publication; it does not choose between guide reconstruction and attachment resolution. |

For concern 1, distinguish a changed output frame from a newly constructed mesh. A frame output can feed the next attachment operation directly inside a numerical wave graph. A geometry producer that has not completed cannot be represented by the previous mesh plus a new frame unless that is its actual established behavior. The existing coordinator supplies that producer boundary; the attachment service does not need a second scheduler or an actor-aware evaluator switch.

For concern 3, preserve the existing fixed-domain frame mathematics and retained capture data. Current SCP propagation also supports changed Boolean triangulation, but the user's clarification supersedes that behavior for ordinary updates. The [Boolean usage audit](scp-boolean-usage-audit.md) identifies the producer and test changes needed to enforce recapture/rebuild. Guide-layer contributor recovery remains deferred with VCP integration and should not be confused with this SCP contract.

For concern 4, [scp_surface_parents.py](../../src/anthroforge/application/scp_surface_parents.py) and the native attachment adapter already support reflected SCP parent frames independently of VCPs. [shortcut_attachment_evaluation.py](../../src/anthroforge/application/shortcut_attachment_evaluation.py) applies temporary bindings, back-solves an owner anchor and restores authored attachment settings. These require explicit operations and ownership but do not require actor names in the numerical core.

For concern 5, reuse the `prepare` → `execute` → `publish` lifecycle in [jobs.py](../../src/anthroforge/core/jobs.py). Keep opaque slot-to-actor routing outside the worker. Each existing publication unit validates its read set before routing accepted values; do not introduce a whole-scene transaction that changes existing partial acceptance behavior. Binding definitions belong to structural construction or an explicit authored rebind. Ordinary evaluation updates resolved values without recapturing those definitions, preserving reversal and avoiding accumulated drift.

The first architectural proof has two consumer adapters: existing SCP placement and a batched point/frame consumer representing guide vertices. Feed equivalent mathematical inputs through differently named synthetic actors and require identical outputs, demonstrating that the engine cannot distinguish actor types. Cover parent-to-child-to-grandchild propagation, branch independence, fixed-domain indexed frames, topology/indexing lifecycle enforcement, reflected parent frames, shortcut back-solving and stale publication. This proves the core contract; a synthetic point batch does not qualify guide enclosure quality or speed.

Then integrate layer-0 guide bindings and qualify the attachment-plus-correction experiment from sections 6.3–6.5. Assert zero guide constructions for ordinary SCP edits and exactly one new guide/binding generation for a structural edit. Preserve the existing VCP pipeline downstream and measure the complete accepted update, so any remaining VCP/geodesic time stays visible. Only a later integration increment adopts guide-to-VCP attachments and qualifies the full layered chain described in section 6.7.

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
2. Put variable policy at its current owner: validation, contribution preparation, attachment resolution/correction, backend selection or preview presentation. For SCP guides, implement sections 6.2 and 6.5–6.6 across dependency semantics and attachment consumers; construction remains the structural/explicit operation. Keep resource lifetime, command semantics, scheduling and publication in their shared mechanisms.
3. Add the necessary native contracts and resource leases, then migrate one representative caller end to end. Reuse existing registries and adapters. Every new or modified function must remain within 15 physical lines with meaningful responsibilities.
4. Cover all applicable callers: Desktop edits, public Authoring, batches, layer moves, mirrored instances, variants, imports/support refresh, undo/redo, reopening/recovery and Final Skin prerequisites. A fast path used only by a benchmark is not integrated.
5. Version changed numerical behavior, compatibility keys and payloads. Preserve authored values and accepted assets. Derived caches are optional unless a separately approved persisted material model requires them.
6. Update the [computation inventory and history](../computation_history.md) and affected workflow/API documentation in the same change. Record old/new approaches, reasons, eligibility, preserved contracts, measured results, rejected variants and limits. This planning document itself changes no computation entry.
7. Qualify the combined implementation, including new upstream changes. Retain explicit reconstruction and qualified full-audit/CPU operations as appropriate; they are not interchangeable automatic triggers. A deliberate release rollback preserves authored state and accepted assets without claiming invalid outputs are current.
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

1. Use the completed audit and full-SCP measurements as the baseline evidence. The supplied inventory and 16-muscle fixture already exist; keep their recorded hashes and public edit sequences.
2. Refactor and qualify the consumer-independent attachment contract for existing SCP behavior and a batched guide-vertex consumer, following section 6.8. Preserve existing shared-kernel callers; defer guide-to-VCP support integration. Establish the disjoint structural/value trigger contract and verify its construction/resolution counts when the guide adapter is integrated.
3. Qualify one retained SCP attachment per guide vertex using the existing shared kernels, then compare attachment-only with 1, 3 and 10 complete-envelope correction frames. Measure the full accepted update and all failure cases.
4. Integrate the qualified numerical behavior through that lifecycle, preserving current downstream VCP evaluation, then measure the complete accepted update, downstream geodesics and remaining validation costs. Guide-to-VCP attachment integration is a later increment with its own behavioral qualification. Keep preview interaction decisions separate.

Research or prototype work can run independently across components when explicitly delegated, but hardware timing runs remain controlled and one writer owns each task branch. This document does not request or authorize extra agents.

## Task continuity

Step 1 used the supplied 58-SCP inventory and 16 synthetic muscles. See the [audit results](guided-surface-validation-step1-results.md) and [complete SCP profile](guided-surface-scp-profile-results.md). The numerical prototypes remain isolated from application publication. On 3 December the user confirmed the system-wide attachment lifecycle and disjoint structural/value triggers in section 6, replacing the proposed builder-level strategy selector. This latest revision records that design direction; it does not implement the production refactor.

- Task branch: `codex/guided-surface-update-plan`; integration branch: `main`.
- Starting revision: `f7cf75bf282ea8aaa2e99e2b5c8f9cb5760ed950`.
- Active writer: this Codex chat; documentation only.
- Current state: completed baseline measurements; revised architectural contract, scope and verification criteria for the shared attachment refactor and guide integration.
- Concrete design: [attachment propagation pseudocode](attachment-propagation-pseudocode.md) specifies DTOs, dependency waves, numerical placement, failures, accepted result routing and CUDA execution/residency requirements. It remains a proposed API; no production implementation or new performance result accompanies it.
- Additional design assessment: section 6.7 records the proposed parent/consumer DTO graph and existing numerical batching. Section 6.8 excludes guide-to-VCP integration from the first refactor and uses the clarified fixed SCP topology/indexing domain, with recapture/rebuild on domain changes. Mirrored parents, shortcuts and coordinated publication remain in scope. The Boolean audit records current non-fiber consumers and conflicting legacy behavior; no runtime code has changed.
- Document verification: current dependency and attachment call sites inspected; local links and diff whitespace reviewed. Historical measurements remain unchanged.
- Application verification: no new experiments, automated application tests, GUI checks or packaging builds apply to this latest documentation revision. Existing measurements are linked above; numerical correction quality and performance remain unproven.
- Next action: follow section 10's attachment lifecycle and trigger work, then numerical qualification. A compatibility-gated fast path inside the existing builder is no longer the proposed architecture.
- Repository delivery: the completed document is committed and pushed on the named task branch. The integration checkout acquired another writer's unpushed commit during this task, so this documentation branch remains separate; no unrelated commit was published or checkout switched. Reconcile with current main when integrating the document. Unrelated work in the main project directory is preserved.
