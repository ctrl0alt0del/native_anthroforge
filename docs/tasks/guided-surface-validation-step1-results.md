# Guided surface updates: step 1 experimental results

Date: 3 December 2026. Status: first experimental study complete; production integration is not approved or enabled. This executes the validation work in the [optimization plan](guided-surface-update-optimization.md#4-step-1-persistent-incremental-validation-and-contact-queries). The [task record](guided-surface-validation-step1.md) tracks continuity; [experiment sources](../../tools/experiments/guided_surface_updates) are in the repository at `tools/experiments/guided_surface_updates/`.

## Decision supported by this study

**Subsequent end-to-end evidence:** the [complete SCP experiment](guided-surface-scp-profile-results.md) reproduced 165.4–167.2 seconds for a real Sternum edit with these muscles. Its two VCP audits totaled only 0.96 seconds. For that workload, prioritize complete-enclosure updates and dependent geodesic work; the audit work below is not the primary optimization. The original integration sequence remains a proposal for the audit subsystem.

Within the audit subsystem, retain source preparation and accepted findings. The largest measured benefit comes from proving that distant, unchanged objects cannot have acquired a new violation. Keeping the external process alive alone gives a small improvement.

On the eligible warm subset, median audit execution fell from **309.5 ms to 84.4 ms**, a **3.67× reduction in elapsed time / 72.7% reduction in latency**. Prototype p95 was **93.0 ms**. On the complete mixed sequence, prototype p95 was **280.6 ms** because cold or incompatible states still require full validation. This is sufficient evidence to develop the integration boundary, but insufficient evidence to enable incremental acceptance in the released application.

These numbers measure auditing. The actual application still took a median **770.5 ms** for upper-layer edits and **7,674.7 ms** for lower-layer edits in this fixture. No integrated application speedup was measured. The proposed 50 ms accepted-update target is not met even by the isolated warm audit.

## Fixture and provenance

The user-provided `E:/development/anthroforge/dist/0.4.5/58-bone skeleton - SCP only.anthroforge` contains 33 authored SCP records representing **58 physical SCP instances**, zero tissues, and a current skeletal guide with **13,009 vertices / 26,014 triangles**. The original file was copied before opening and its SHA-256 was rechecked after the study: `91f421f3bccc2d1174a5d497be4c9471d15584dfe9241fbb190840adde5c1f6c`, unchanged.

Created **16 new synthetic muscles**, using public authoring commands and the supplied guide:

| Construction | Instances | Purpose |
| --- | ---: | --- |
| Thoracic fans | 2 | Broad curved footprints |
| Oblique overlaps | 2 | Same-layer overlapping support regions |
| Pelvic fans | 2 | Spatially separate broad patches |
| Thigh ribbons | 2 | Long, narrow footprints |
| Calf crescents | 2 | Curvature and narrow support |
| Upper-arm patches | 2 | Oblique limb footprints |
| Dorsal fans | 2 | Opposite-facing support and inflation |
| Superficial obliques | 2 | Support on the successor guide layer |

Each muscle uses three curved geodesic rails, a closed boundary, and an asymmetric four-station section profile. Footprints vary in length, width, angle and curvature; peak profile depths range from 0.035 to 0.07 model units. The tissues contain **14,137 vertices / 26,318 triangles** in total, with 588–1,276 vertices per tissue. These are substantial constructed tissue meshes. Their names describe synthetic shapes, not verified anatomical reconstructions.

All creation audits passed. The saved project has the skeletal layer, a guide enclosing 14 first-layer muscles, and a final guide enclosing those plus two upper-layer muscles. The exported front/back overlay was visually inspected. Initial generation attempts correctly failed when nearest-point projection collapsed landmarks and when a patch crossed the inventory's abdominal gap; the generator was corrected to use ray/triangle intersections in supported regions. Application validation was not weakened.

Local deliverables:

- Project: `E:/development/anthroforge/build/guided-surface-update-study/synthetic-muscles.anthroforge` (about 60.6 MiB).
- Geometry preview: `E:/development/anthroforge/build/guided-surface-update-study/synthetic-fixture.png`.
- Input and runtime hashes: `manifest.json` in that directory.
- Raw captures, full reference receipts, variant receipts, timing rounds and lifecycle samples are retained in the same directory. Large generated assets and extracted dependencies are excluded from Git.

Application source baseline is `f7cf75bf282ea8aaa2e99e2b5c8f9cb5760ed950`; the initial study checkout included planning commit `30c5bc67`. The app numerical library and original auditor are the shipped 0.4.5 binaries. The prototype was compiled against the source archive shipped with that runtime, using MSVC 19.29, C++17, `/O2`, `/fp:precise`, CGAL's exact-predicate/inexact-construction kernel and the existing numeric algorithms. Hardware: AMD Ryzen 9 7900X3D, 12 cores / 24 logical processors, approximately 31.1 GiB usable RAM, Windows 11, Python 3.12.12. The audit-grid environment option was unset for comparisons; these experiments use the CPU audit path.

## What was changed experimentally

Application instrumentation replaces `guide_audit.run` only inside an isolated experiment process. It writes the same scene buffers, runs the same shipped auditor, checks the same receipt, and preserves inputs/timings instead of deleting them. Application source, persistence format, installed binaries and acceptance policy are unchanged.

The standalone native prototype implements three modes behind the same frozen-input protocol. It never publishes application geometry.

| Control or variant | Implemented behavior | Limit |
| --- | --- | --- |
| Separate shipped process | Existing `batch-audit` once per scene | Full buffers already captured on disk |
| V1A control: shipped `jobs` | Same executable handles all scenes in one process | Still reconstructs scene/query preparation each time |
| Resident `full` | Retains immutable source meshes and connected-component preparation; runs every acceptance check | Also removes unused density output and duplicate shell-file output, so its gain is not attributable solely to caching |
| V1B: `prepared` | Adds retained CGAL surface connectivity; refreshes vertex positions, rebuilds AABB/distance structures and recreates the side classifier | This is a tree rebuild on retained connectivity, not a claimed true BVH refit |
| V1C/V1D: `incremental` | Adds accepted-receipt reuse gated by complete changed-face bounds | Conservative object-level reuse; no incremental shell self-intersection algorithm and no GPU path |

CGAL documents the AABB tree's static construction/rebuild model and its distance-query preparation. The implementation therefore refreshes acceleration structures when geometry moves and recreates the side classifier, whose bounds must match the current geometry. Retaining a tree or a point-in-solid classifier with stale geometry would invalidate the experiment. [CGAL AABB tree documentation](https://doc.cgal.org/latest/AABB_tree/index.html), [CGAL side-of-mesh classifier](https://doc.cgal.org/latest/Polygon_mesh_processing/classCGAL_1_1Side__of__triangle__mesh.html).

The resident input adapter stores source blobs by SHA-256 and shares immutable prepared source objects. The worker holds its accepted scene and candidate scratch context separately. Source geometry that is no longer retained expires from the cache. The source file store remains an experiment artifact, not a proposed unbounded production cache.

### Conservative reuse rule

1. Compare the actual candidate coordinates to the last numerically accepted scene. Visit every guide triangle incident to any changed vertex; do not infer locality only from the authored muscle footprint.
2. For each changed triangle, form the union of its old and new bounding boxes. This encloses the complete triangle throughout linear vertex interpolation, including movement between the endpoints.
3. Reuse a prior successful bone classification only for an unchanged prepared source whose complete bounds are disjoint from every changed-face swept box. Otherwise rerun the full classification for that bone.
4. Reuse a prior successful tissue receipt only for unchanged source geometry whose bounds, expanded by the larger of its previous full triangle-to-triangle minimum distance and required clearance, plus `1e-8` model-unit padding, are disjoint from every swept box. Otherwise rerun all tissue queries. This stronger rule also protects the reported minimum distance, rather than preserving only pass/fail.
5. Always rerun global shell self-intersection and degeneracy checks. Reused tissue receipts receive the current global self-intersection finding. Preserve all failed candidate findings, but do not advance the accepted certificate state on rejection.
6. Changed topology, vertex count, frame/clearance policy, or the experimental support-group identity disables cross-candidate reuse. A newly introduced or changed source cannot borrow an old source's certificate.

The containment argument is continuity without any possible intervening boundary crossing; endpoint separation alone is insufficient. Complete swept-face boxes provide the conservative exclusion in this prototype. The distance rule uses the full reference triangle audit, not sampled point distances. These arguments still require review before generalizing to arbitrary scales, malformed meshes and application provenance. Conservative continuous exclusion is consistent with the background discussed in the [IPC technical supplement](https://ipc-sim.github.io/file/IPC-supplement-A-technical.pdf); this experiment is not an implementation of IPC.

For a typical warm edit, 170 guide faces changed, 56 of 58 bone checks and 13 of 16 tissue checks were reused. The affected sources were fully rechecked. The prototype scans conservative source bounds directly; a hierarchy is not yet justified by this 74-source fixture.

## Measurements

Replayed **18 real VCP authoring edits**, yielding **22 audit snapshots** because four lower-layer edits each update two guide layers. The sequence includes increases, reductions back to the original profile, repeated cycles, and alternating remote regions. The lower-layer operations were real application updates; the holdout shell deformations below were synthetic audit candidates, not measured SCP reconstruction operations.

Ran three benchmark rounds with rotated mode order. Numerical variants ran sequentially without competing worker benchmarks. Each mode saw the same ordered inputs. The eligible subset consists of 13 compatible warm snapshots per round; the complete sequence also includes initial/cross-layer cold states. The complete sequence and the eligible subset are both reported to avoid hiding fallback cost. This is one fixture on one machine, with 39 eligible observations and 66 total observations per variant; p95 values are descriptive, not population guarantees.

| Mode | Eligible median | Eligible p95 | All-scene median | All-scene p95 |
| --- | ---: | ---: | ---: | ---: |
| Separate shipped process | 309.5 ms | 326.4 ms | 308.4 ms | 325.0 ms |
| Shipped persistent `jobs` | 302.0 ms | 315.5 ms | 299.9 ms | 316.5 ms |
| Resident full checks | 278.3 ms | 289.2 ms | 275.2 ms | 289.8 ms |
| Retained connectivity, full checks | 265.7 ms | 278.1 ms | 265.1 ms | 284.9 ms |
| Incremental conservative reuse | **84.4 ms** | **93.0 ms** | **92.5 ms** | **280.6 ms** |

Separate-process timings include launch and exit. `jobs` and native row timings measure each job inside the retained process. To expose that boundary difference, whole-sequence wall time was also recorded: separate-process rounds took **6.62–7.03 s**, and incremental rounds including process lifetime took **3.43–3.72 s** for all 22 snapshots. This roughly halves total mixed-sequence audit work; the 3.67× figure applies to eligible warm individual audits.

These replay timings exclude application scene capture and content-addressed adapter preparation. In the real app capture, full scene serialization took a median **11.9 ms**, while the owned process call took **407.3 ms**. The experimental adapter's separate preparation took a median **7.4 ms**. Different wrappers and measurement contexts must not be silently combined or subtracted to invent an app result. The current app's 770.5 ms upper-layer median includes tissue evaluation, scheduling, audit and acceptance; it does not measure rendered-frame completion. Four lower-layer updates took 7.54–7.81 s; most of their cost is outside auditing. Profiling the dependent construction work is the next step before assigning that cost to a specific algorithm.

Warm incremental median stages:

| Stage | Median |
| --- | ---: |
| Load scene / reuse source preparation | 1.10 ms |
| Discover changed faces | 0.14 ms |
| Refresh shell query structures | 11.68 ms |
| Full shell self-intersection / degeneracy | 31.97 ms |
| Bone checks and conservative exclusions | 11.08 ms |
| Tissue checks, exclusions and receipts | 27.90 ms |

The global shell check is now the largest measured stage. This gives a concrete next experiment: incremental changed-face versus all-face self-intersection coverage, with unchanged-face findings retained and a complete oracle. It should precede an assumption that CUDA is the best next investment. Source query parallelism and a GPU broad phase remain possible later experiments; neither was needed to establish the current gain.

## Verification

### Automated geometry checks

**415 candidate-to-reference comparisons passed** for the final prototype: 198 benchmark comparisons, 75 adversarial/recovery comparisons, 132 long-run comparisons, two restart comparisons and eight independent-worker comparisons. These are repeated comparisons over a limited corpus, not 415 distinct anatomical cases.

Compared bone/obstacle validity, intersection counts, outside counts and degeneracy, plus every tissue's outside/crossing/clearance/degeneracy/self-intersection findings, required clearance, minimum distance and maximum outside distance. Integer findings must match. Floating findings use `1e-12` absolute / `1e-10` relative comparison tolerance. There were no mismatches.

Elapsed-time fields and `candidate_pairs` are excluded from semantic equality. A reused receipt retains its historical candidate-pair count in this prototype; that field is not a current workload count. Production output must identify reused findings and report actual work separately rather than silently exposing historical work as current diagnostics. No application acceptance consumer relies on this counter today.

The 12 adversarial variants include an outside tissue, a new contact, a folded tissue, an outside bone, a large shell jump, a shell fold, same-count face-order replacement, a clearance-policy change, a near-threshold clearance, a degenerate tissue triangle, tissue removal and tissue addition. Every altered candidate was followed by the original valid scene. Invalid candidates were rejected and recovery matched the full audit; topology/policy/membership changes correctly forced full coverage.

### Resource and worker lifecycle checks

A separate 132-audit run, excluded from performance measurements, peaked at **20.0 MiB RSS / 16.8 MiB private memory**. Late-run RSS ranged from about 13.4 to 20.0 MiB. This establishes a small finite-run footprint, not a leak-free long-session guarantee or a large-project memory ceiling.

Terminated an owned experimental worker after its first completed receipt, then started a fresh worker and verified two outputs against the full reference. Its first restarted job reused zero prior findings. Two independent workers processed shared immutable input files with separate output/context state and produced eight matching outputs. This tests process isolation and restart, not the application's cooperative cancellation, obsolete-job publication or simultaneous jobs inside one service.

### Visual / GUI checks

Inspected the exported synthetic geometry overlay. Opened and authored the fixture through the real headless application session, including save and subsequent replay from the saved project. No desktop interaction, frame pacing, visible latency or user-interface acceptance was measured. Those checks remain required after integration.

### Build / packaging checks

The standalone C++ auditor compiled successfully; Python lint, formatting and the 15-line function limit were checked. Differential tests directly exercise the changed numerical experiment. No application build was produced, so there is no new `dist/<version>` delivery or refreshed application source archive. Existing installed artifacts were left unchanged.

## Integration plan after review

1. **Introduce an owned audit session at `guide_audit.run`.** Keep the existing shipped auditor as the reference strategy. The application captures immutable numeric inputs; the worker owns prepared meshes, query objects and receipts. Start with retained full checks and a versioned protocol. Preserve the full receipt consumed by `guide_audit.receipt` and explicitly classify diagnostic-only outputs.
2. **Replace the experimental identity shortcut.** This study uses source-content files plus a support-count epoch in a single sequential fixture. Production must use document/variant identity, stable layer identity, source/instance identity, accepted geometry/topology revisions, coordinate frame, clearance policy and numerical algorithm version. Same source count is not layer identity. Malformed or stale provenance must fail validation or force a verified full path.
3. **Transport deltas with acknowledgements.** Install immutable source buffers once; send changed source assets and actual changed guide coordinates after correction. First reproduce full checks on identical inputs. Measure capture, hashing, transfer, worker time and receipt processing together. Avoid hashing/serializing all unchanged source geometry merely to rediscover that it is unchanged.
4. **Separate numerical validity from publication.** Candidate queries and receipts are job-owned. The app's existing coordinator checks cancellation, input revisions and output reservations. Only a successful publication acknowledgement may advance the worker's accepted certificate state. A numerically valid obsolete job cannot become the next baseline. Failure, restart, eviction and document close discard runtime state and reconstruct it from accepted geometry.
5. **Enable incremental mode only in shadow qualification.** Run the full reference on every same frozen candidate and compare findings. Keep full global shell checks initially. Define eligible transitions explicitly and make ineligible cases select full checks. Add coverage for actual SCP edits, empty muscle layers/zero tissues, new components, missing/stale keys, orientation changes, folded nearby sheets, support migration, extreme scales and many more muscles. Use a distinct anatomical holdout, not only new edits on this fixture.
6. **Qualify app lifecycle and performance.** Test cooperative cancellation at each stage, undo/redo, close/reopen, rapid superseding edits, worker failure, asset eviction, multiple documents and shared immutable assets. Measure actual accepted and visible latency. Resolve the lower-layer downstream cost separately. Establish a memory ceiling and explain any changed diagnostic fields before approval.
7. **Release only the qualified behavior.** After explicit integration approval and successful shadow evidence, enable the proven class behind the shared audit strategy, retain the verified full path for all other inputs, run headless and GUI acceptance, then package the versioned app and matching source archive under the established delivery workflow. CUDA and provisional previews remain separate later steps.

The first integration candidate should therefore be a retained **full-check** worker with publication-aware ownership. The conservative incremental implementation is a promising shadow candidate. Neither should be promoted solely on the strength of the isolated 84.4 ms number.

## Reproduction and retained evidence

See the [harness README](../../tools/experiments/guided_surface_updates/README.md) for the command order and environment. Use a fresh output root for a new experiment; never delete or rewrite the supplied inventory. The pinned source archive, input files, current source hashes and compiled prototype hash are recorded alongside the output. Raw timings and outputs remain local; the compact [measurement summary](guided-surface-validation-step1-results.json) is committed with this report.

Current limitations are explicit: one skeletal inventory, 16 synthetic muscles, no measured actual SCP rebuild acceleration, no GPU benchmark, no application integration, incomplete production lifecycle coverage, and no evidence of sub-50-ms accepted application updates. These are next qualification tasks, not a reason to discard the measured benefit.
