# Complete SCP update: measured bottlenecks

Date: 3 December 2026. Status: diagnostic experiment complete; no production algorithm changed. This result supersedes the earlier recommendation to prioritize audit integration for the reported 150+ second SCP update. The [audit experiment](guided-surface-validation-step1-results.md) remains valid for its narrower workload.

## Result

A **0.5% Sternum scale edit took 165.4 seconds with detailed profiling and 167.2 seconds with detailed profiling disabled**, using the supplied 58-SCP skeleton plus 16 synthetic muscles on two support layers. Every resulting guide layer was current and every newly scheduled job succeeded. The two downstream VCP audits together took **0.96 seconds** in the detailed run. Optimizing those audits cannot materially solve this delay.

The dominant problem is the scope of recomputation: rebuilding the skeletal enclosure through an ordered construction chain, then regenerating its dependent geodesic constructions. CUDA already executes the main enclosure solver in a resident process. Moving that solver to CUDA is therefore not a new shortcut.

| Actual edit | Complete accepted update | Sources restored / replayed | Physical solver stages |
| --- | ---: | ---: | ---: |
| Sternum +0.5%, supplied SCP-only project | 132.3 s | 0 / 58 | 33 |
| Sternum back to original, same open session | 133.8 s | 2 / 56 | 32 |
| Little_Toe +0.5%, after the preceding edits | 28.5 s | 51 / 7 | 4 |
| Sternum +0.5%, 16-muscle saved fixture | **165.4 s** | 0 / 58 | 33 |
| Same muscle-fixture edit, detailed profiling disabled | **167.2 s** | 0 / 58 | 33 |

These are five individual observations, not medians or tail estimates. The toe case changes a different dependency suffix; its shorter time is evidence of the existing checkpoint mechanism, **not a measured improvement from new code**. No optimized end-to-end candidate was implemented in this diagnostic experiment.

## What was executed and measured

The harness opened private copies through the real application `Session`, waited for current guides, and issued the public `property.set` command on the local-X scale component. It measured with a monotonic clock from immediately before that command until `session.wait()` returned with the scheduler idle, then verified guide states and all newly scheduled job outcomes. Initial project loading, fixture creation, the intermediate save, and profiler export are outside the interval. This measures application command-to-complete-acceptance latency; it does not measure the next rendered frame.

The first three edits form one sequential experiment. The muscle case and its control start independently from the same accepted saved fixture. The control disables both the built-in application profiler and detailed child instrumentation. It retains a few app-boundary timers and worker artifacts, so it is not a completely uninstrumented desktop run. Its 167.2 seconds versus 165.4 seconds rules out detailed profiling as the explanation for the two-minute delay; one pair cannot establish an exact overhead or variance estimate.

The original project has 33 authored SCP records / 58 physical instances and an accepted root guide of 13,009 vertices / 26,014 faces. Its `.anthroforge` format intentionally omits construction checkpoints. The existing `.anthroforgex` format can retain them; this is already supported behavior, not a proposed new cache. See [project checkpoint persistence](../skin_workflow.md#save-and-export). In-session checkpoints were present for the reversal and toe edits.

The [synthetic fixture](guided-surface-validation-step1-results.md#fixture-and-provenance) contains 16 curved, asymmetric muscles, 14 on the root and two on its successor, with 14,137 vertices / 26,318 faces altogether. It includes broad fans, narrow ribbons, overlapping peers, bilateral and dorsal regions. Its two expected same-layer overlap advisories remained advisory; no acceptance check was weakened.

Instrumentation preserves external-worker folders that the app normally deletes. The detailed child wrapper records preparation, solver and validation boundaries around the same functions and counts subprocess launches. Numerical arguments, algorithms, tolerances, publication logic and installed binaries are unchanged. Before selecting instrumentation, the experiment reviewed [NVIDIA Nsight Systems documentation](https://docs.nvidia.com/nsight-systems/UserGuide/index.html). `nsys` was unavailable locally; no installation or kernel-profiler claim is implied. GPU numbers below are existing solver telemetry, not a complete CUDA timeline.

## Where the 165.4 seconds went

The following partition uses nonoverlapping worker boundaries in the detailed muscle run. Their interval union equals their summed duration; nested timers are excluded from the partition.

| Work | Wall time | Interpretation |
| --- | ---: | --- |
| Prepare/reconstruct enclosure patches | **54.9 s** | 44.75 s of mirror-pair preparation plus 10.16 s of serial physical-stage preparation |
| Execute enclosure solver calls | **64.8 s** | 33 sequential stage calls to the resident numerical worker |
| Validate those SCP stages | **4.7 s** | 33 checks; includes 4.63 s in bone-group auditing |
| Other root-builder work | **6.1 s** | Remainder of the 130.47 s root-builder boundary, including capture, worker orchestration, output and checkpoint collection |
| Work outside the root-builder boundary | **34.9 s** | Mostly dependent constructions and raised guides, plus command/scheduling/acceptance work |
| **Total** | **165.4 s** | Command through scheduler idle and current guides |

Within the 64.8-second solver boundary, existing CUDA frame telemetry totals **37.0 seconds over 71 frames**. This is a subset, not an additional cost. The difference includes work outside that frame timer; the present evidence does not attribute it all to transfers, synchronization or allocation. Even eliminating those 37 seconds entirely would leave roughly 128 seconds if everything else stayed fixed. This is an arithmetic bound, not a realistic performance prediction.

After the skeletal guide changed, the app executed **64 geodesic construction jobs**. Their execution intervals cover **31.41 seconds of wall time**; summed overlapping task durations are 114.11 seconds. Reporting the latter as elapsed time would be incorrect. The paths already run concurrently, at about 3.6 aggregate execution-seconds per covered wall second. Two raised-guide jobs cover another 1.81 seconds, including the two VCP audits totaling 0.96 seconds. These downstream categories can overlap with other tasks and must not be summed into a second partition.

The profiler records task execution separately from `Job.describe()` elapsed values, which include slightly different lifecycle boundaries. The compact results retain both with explicit names. Trace activation also means the first recorded task is not necessarily the command start; timeline offsets use the first recorded task as their origin. The command-to-idle stopwatch is the end-to-end authority.

## Why a small edit triggers a large rebuild

The input mesh comparison used per-mesh content hashes from the captured `bones.bin` files, not merely authored-object dirtiness. Source order, recipe settings and coordinate-frame bytes were unchanged across the three skeletal captures:

| Consecutive captured inputs | Physical source meshes that changed | Sources replayed by the second update |
| --- | --- | ---: |
| Edited Sternum → original Sternum | Sternum and its two attached Clavicles: **3** | **56** |
| Original Sternum → edited Little_Toe | Little_Toe and its mirrored instance: **2** | **7** |

[`skin_avbd_identity.prefixes`](../../src/anthroforge/application/skin_avbd_identity.py) hashes each stage together with the previous prefix. [`skin_avbd_checkpoints.prepare`](../../src/anthroforge/application/skin_avbd_checkpoints.py) restores the latest matching prefix checkpoint. [`enclosures.run`](../../src/anthroforge/avbd_runtime/enclosures.py) then reconstructs the remaining sources against the evolving parent enclosure.

Consequently, changing an early source invalidates almost the entire later chain even when most source meshes are byte-identical. The warm reversal still costs 133.8 seconds because its unchanged initial prefix contains only two sources. Retaining checkpoints across saves helps eligible later edits, but does not solve this early-source case. A retained accepted shape is not currently used as a general update state for a deformed SCP.

This is an algorithmic dependency, not just an overly broad dirty flag that can safely be removed. Later stage outputs were constructed against the old parent. Reusing them after the parent changes requires a justified geometry/material update method and renewed validation.

## Existing parallelism and process work

The detailed worker launched **530 subprocesses**: one `af_instant_solver_resident`, 61 `af_frame_relax`, one `af_frame_panel_prepare`, 33 `af_vcp_clearance_geometry`, 59 `af_frame_uv_prepare`, 158 `af_quality_mesh`, 79 `af_quality_geogram`, 79 `af_instant_join`, and 59 `af_parent_refine`.

The observed `Popen` constructor durations sum to 3.33 seconds. That does not measure the entire process startup/runtime overhead, and removing process creation does not imply saving all 54.9 seconds of preparation. The repeated preparation computations, inputs and ownership boundaries require separate measurement before designing a retained service.

Mirror-pair preparation already uses a two-thread pool in [`joint_enclosure.prepare_pair`](../../src/anthroforge/avbd_runtime/joint_enclosure.py). Its nested `refined_seed` durations sum to 92.93 seconds because branches overlap; that is not additional elapsed time. The main CUDA solver starts once and serves the 33 stages. It is resident within this rebuild, which does not establish that all device state persists efficiently across edits.

The stages consume successive accepted parents. Launching all 58 source solves independently would change their input problem. Further parallelism must concern independent preparation against an immutable parent, or a different complete-enclosure correction formulation. Downstream geodesics also have some concurrency already. [`guided_geodesic.cpp`](../../native/src/guided_geodesic.cpp) retains mesh/component acceleration for a mesh owner but constructs an exact propagation solver per segment; measurement here does not isolate preparation from propagation within each path.

## Revised experiment order and integration gates

The original [five-step plan](guided-surface-update-optimization.md) is retained, but this evidence moves its SCP update work ahead of incremental auditing for the reported workload.

1. **Update the complete accepted SCP enclosure.** Build an isolated deformation-and-correction candidate from the last accepted guide, material correspondence and changed SCP meshes. Compare it to the captured reconstruction path for the same Sternum and toe edits. Record actual changed guide vertices, correction region, contacts, iterations and any escalation. The hypothesis is to remove repeated insertion/remeshing of unchanged sources; no speedup is claimed until this candidate is measured.
2. **Keep dependent constructions reusable where provable.** Measure path preparation and exact propagation separately, preserving the current shortest-path contract. Explore retained topology/material correspondence and batched queries against owned immutable guide state. A remote changed face can create a shorter route: unchanged landmarks or an unchanged old path alone do not prove exact-path reuse. Treat transported paths as experimental candidates until equivalence or a sufficient exclusion certificate is established.
3. **Optimize remaining preparation and solve work.** If the first candidate still spends seconds here, compare retained native preparation and fewer file/process boundaries, followed by measured GPU residency/batching work. Reuse existing mirror concurrency and CUDA infrastructure. Do not extrapolate a helper microbenchmark to application latency.
4. **Apply incremental validation after the dominant work shrinks.** Keep full validation in the first SCP candidate so geometry errors are exposed. The prior audit prototype becomes useful once its fraction of accepted-update time warrants it. Its receipt-equivalence results are not certification of new SCP geometry.

For the SCP candidate, the next meaningful performance comparison is **the same entire edit to all accepted guide layers**, with baseline and candidate interleaved on this inventory plus the 16 muscles. Start with reversal, repeated cycles and alternating distant edits; extend to large edits, new contacts, topology changes and a distinct holdout before enabling reuse. Use the plan's repeated-sequence protocol for any reported speedup; these five diagnostic observations do not replace that qualification.

Verify enclosure, clearance, degeneracy, self-intersections, material ancestry, attachment recovery and dependent constructions. Compare reconstructed geometry and candidate geometry explicitly: a different equilibrium or remeshing history may produce a different valid shape, and acceptance of that shape policy requires review. Test out-and-back drift, long sequences, undo/redo, cancellation, stale publication, worker restart and save/reopen. Preserve reconstruction as the numerical reference and explicit/structural operation; report attachment/correction failures without silently rebuilding.

**Architectural correction confirmed after this experiment:** the user requires SCP-tree changes to reconstruct the guide and existing-SCP edits to resolve attachments automatically. These are disjoint triggers in the common dependency/attachment lifecycle, not a compatibility-based choice inside AVBD. See the revised [integration contract](guided-surface-update-optimization.md#62-separate-construction-triggers-from-attachment-resolution) and [system-wide refactor scope](guided-surface-update-optimization.md#66-refactor-scope-and-architectural-verification). The builder remains responsible for construction; attachment resolution and optional correction integrate with all other attachment consumers. The existing coordinator retains publication ownership. Numerical behavior, retained state, GUI and packaging still require qualification. This correction changes the proposed integration architecture, not any measured result or production code.

An additional narrow shortcut worth measuring is bounded content-addressed reuse of a previously accepted complete state when an edit returns to exactly the same inputs. It could serve reversal/undo but cannot accelerate novel shapes. Eligibility must include frame, settings, all source identities, topology, runtime/material version and document ownership; it must not bypass current revision checks.

## Verification and evidence

### Automated

All five command-driven trials completed with current guide layers and no unsuccessful newly scheduled jobs. The muscle runs accepted all three layers. Current source hashes were compared across the skeletal sequence. Historical stage rows restored from checkpoints were excluded from current-work timings, and shared mirror stages were counted once. The selected preparation/solver/validation spans were checked for overlap. Summary arithmetic and interval union behavior were checked against the raw captures. Python lint, formatting and the 15-physical-line function limit were checked for all eight experiment modules.

### GUI and packaging

No new GUI latency or visual comparison was performed in this profiling experiment. The fixture overlay was inspected in the preceding fixture study. No application build or production integration was made; there is no new packaged version. The original inventory and shipped native library/source archive hashes still match the prior manifest.

### Provenance and retained artifacts

Application source remains at the same `f7cf75bf282ea8aaa2e99e2b5c8f9cb5760ed950` baseline used by the previous study; subsequent branch commits add experiment and planning files. Runs used Python 3.12.12, Windows 11, Ryzen 9 7900X3D (12 cores / 24 threads), approximately 31.1 GiB RAM and an RTX 4080. Trials ran sequentially without another experimental compute workload, while normal desktop applications remained open.

- Original inventory SHA-256: `91f421f3bccc2d1174a5d497be4c9471d15584dfe9241fbb190840adde5c1f6c`.
- Native library SHA-256: `fcaa98805289ba8946b177ef69bf810ce91e3e25ec2680aec78f8daeee7bcabf`.
- Committed [measurements and provenance](guided-surface-scp-profile-results.json) contain full-precision times, counts, input hashes and the final harness-source hashes. Final harness cleanup adds fail-fast reporting and analysis helpers after the runs; source hashes identify the reproducible final harness, not a claim that every trial ran byte-identical instrumentation.
- Raw evidence: `E:/development/anthroforge/build/guided-surface-update-study/{scp-end-to-end,scp-with-tissues,scp-control}/`. Each trial retains `result.json`, the worker recipe/mesh inputs, stage receipts and native telemetry. Profiled trials retain `app-profile.zip`; the detailed muscle worker also retains `worker-trace.json`.
- [Harness and reproduction commands](../../tools/experiments/guided_surface_updates/README.md#complete-scp-update-experiment).

The evidence is sufficient to prioritize complete-enclosure update and downstream construction reuse. It establishes neither a new performance gain nor a subsecond update target. Those remain outcomes for the next numerical experiment.
