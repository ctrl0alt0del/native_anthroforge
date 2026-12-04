# AnthroForge 0.4.6 attachment implementation

Follow-up: [multiple guide attachment frames](multiple-guide-attachments.md) extends
new captures to all contributing bones and native ABI 2. The qualification below
records the original single-support implementation; the follow-up document records
the current multi-frame tests and the separate nearby-vertex experiment.

Status: implementation and scoped qualification complete. The repository-wide gate
is not green; limitations and measured failures are recorded below. Promotion hashes
and archive verification are recorded in `dist/0.4.6/qualification.json` in the main
project directory.

## Confirmed release boundary

One actor-independent mathematical attachment service serves SCP placement and
layer-0 guide vertices, with CPU and CUDA execution. Ordinary edits retain source
and guide topology/index identities. Guide vertices initially have one support,
selected from contributing physical SCP instances; the data contract permits later
multiple supports without implementing blending now.

The release transports and validates guides. Correction is explicitly deferred by
the user's implementation-plan decision. Invalid output retains the last accepted
guide and reports failure. There is no speed target and no automatic CPU retry.
Explicit guide construction initializes durable bindings; legacy guides are not
automatically migrated. New topology-change recapture/rebuild orchestration,
partial-recapture recovery, unavailable-CUDA fallback and guide-to-VCP migration
are outside this release.

## Implementation gates

1. Extract shared fixed-domain numerical primitives and establish CPU parity.
2. Integrate SCP adapters, graph assembly and existing lifecycle ownership.
3. Capture/persist guide definitions in project schema 13.
4. Qualify actual CUDA execution, completion and buffer ownership.
5. Integrate ordinary guide transport, skeletal audit and accepted publication.
6. Run regression/sequence/visual checks and complete-update measurements.
7. Package 0.4.6 and deliver the complete build and matching source archive to the
   main project's versioned `dist` paths, preserving existing versions.

## Implemented architecture

`core/attachment_graph.py` defines mathematical source and consumer blocks, opaque
output slots, fixed domains, failure inputs and deterministic dependency waves.
The graph rejects duplicate writers, missing inputs and cycles before native work.
SCP and shortcut adapters gather descriptions and route results; the executor
contains no SCP, guide, VCP or UI dispatch. Existing attachment capture kernels
remain the definition producer and the old native evaluator remains a parity oracle.

The numerical CPU and CUDA libraries compile the same double-precision formulas
for frame placement, retained surface frames, points and pinned-point placement.
Reflections, geometry offsets, nonuniform scale, rotation following and deformation
flow retain their prior meanings. Downstream waves read newly computed device
poses without a host round trip. Four leased execution plans retain layout and
CUDA bindings; unchanged coordinate/instance buffers remain resident. Concurrent
work on one plan serializes, and buffers outlive completion and cancellation.
Device failures drain and discard the resident plan, with no CPU retry.

Initial guide construction captures each vertex against the union of contributors
of its incident triangles. Candidate physical SCP identities are sorted for stable
tie ordering; original and reflected instances are distinct. The retained definition
contains canonical topology, per-vertex records, selected source, physical-source
domains and structure/configuration metadata. `SkinStage.attachment` references
this immutable content-addressed resource, independently of AVBD checkpoints.

Ordinary guide jobs gather current sources and evaluate the retained definition.
They restore its exact canonical corner, face, triangle and polygon indices, run
the shipped whole-shell predicates against raw and minimum-thickness SCP surfaces,
then publish through the existing coordinator and history lifecycle. Unused control
vertices are excluded from physical surface enclosure checks. The activity title
identifies attachment resolution separately from construction. Tree/physical-instance
membership changes and explicit construction produce a new definition. Legacy guides
remain accepted resources, but a value update requires an explicit build before
bindings exist. The unchanged VCP pipeline runs after accepted layer changes.

The domain identity includes connectivity, indexed material layout and authored
source identity. It deliberately excludes regenerated result-asset IDs: manual
evaluation can publish the same domain under a new resource ID. This distinction
was caught by the manual-mode regression test and corrected. Domain changes report
recapture/rebuild required; this release does not implement that recovery workflow.

Project schema 13 includes the retained definitions in ordinary/extended saves,
history and variant resource reachability. Version declarations are 0.4.6. The
packager includes both executors, the skeletal auditor, binary-hash provenance,
the static CUDA runtime notice and the matching qualified AVBD source archive.

## Verification checkpoint

- Starting revision: `4122ddb05ad731f1dde3f81cbaa3e2bb80d7628b`; initially clean
  branch `codex/guided-surface-update-plan`. Work remains uncommitted and unpushed.
- Native main build completed (383 compilation/link steps); CTest **4/4 passed**.
- CPU/CUDA parity, fixed domains, failure propagation, cancellation, reflection,
  rotation policies, guide persistence and assembly: **61 passed** in a combined run.
- Additional resident-plan reuse/eviction, coordinate refresh, 100-edit reversal,
  real audit rejection, contributor union and unused-control checks: **20 passed**
  (overlaps the preceding group; counts must not be added).
- Final combined regression run: **77 passed in 115.14 s**, covering the shared
  CPU/CUDA graph, guide transport/lifecycle/persistence, existing point attachments,
  SCP provenance, shortcut pins, builder configuration and layer boundaries.
  A later physical-support tie test also passed (the complete guide-transport file:
  **9 passed**). These overlapping counts are not summed.
- New Python files pass Ruff. Changed Python functions remain within 15 lines;
  CPU/shared numerical headers pass clang-tidy's 15-line function check. PowerShell
  parsing/function limits pass. `uv lock --check` passes.
- The repository-wide gate is not green: existing architecture violations occur
  in five untouched functions, reproduced on the starting revision. Existing
  stacking tests also fail against removed `tissue.stacking.configure` operations.
  Initial broad runs used a relative runtime override and are invalid evidence
  for numerical regressions. The corrected broad run was stopped after the known
  architecture failure; it is not reported as a completed passing suite.
- Standalone compilation and packaged `doctor --require-native` pass with version
  0.4.6. With development overrides cleared and minimal PATH, both CUDA and explicit
  CPU runs build a real cube guide and accept five translations/reversals. Schema-13
  saves retain the same definition; canonical indices are identical and final
  coordinates differ from the initial guide by at most 1.11e-16.
- Hiding CUDA devices produces a visible failed-guide state with "no CUDA-capable
  device is detected", preserves the accepted asset/revision and does not retry
  on CPU. The final executable repeated the successful CUDA sequence.
- GUI: ordinary no-argument startup displays 0.4.6. The final packaged desktop
  loaded the 58-physical-SCP/16-muscle fixture, displayed anatomy and the accepted
  skeletal guide, and reported all three layers current. Existing synthetic-muscle
  overlap warnings remain visible. The display toggle was restored; only the owned
  qualification copy was saved. The original inventory SHA-256 remains unchanged.
  Offscreen smoke also passed with no QML warnings, but its early capture omitted
  geometry; the visible desktop inspection, not that image, establishes rendering.

## Representative fixture findings

All experiments copy the original input and record its SHA-256. They use the
supplied 58-physical-SCP inventory and the existing 16-muscle, three-layer synthetic
fixture. Generated projects/logs remain under `build/qualification-046`.

| Experiment | Observed result | Interpretation |
| --- | --- | --- |
| Fresh skeleton guide, 12,199 vertices | Accepted, 151.708 s | Construction/setup; overlapped compilation, not a clean speed baseline |
| Fresh synthetic-muscle fixture guide and downstream layers | Accepted, 192.613 s | New durable bindings created; setup measurement |
| Unchanged full-inventory transport | Maximum coordinate difference 2.91e-14; both complete audits pass | Numerical round-trip check |
| Sternum +0.1% scale, synthetic fixture | Rejected in 0.529 s; raw-surface crossings/outside points | No accepted-update speed claim |
| Little Toe +0.0001% scale, synthetic fixture | Rejected in 0.492 s; raw-surface crossings/outside points | Tight contact limits attachment-only transport |
| Whole-root movement | Waiting dependency jobs at 60 s on both baseline and candidate | Existing scheduling problem; not a CUDA result |

Rejected timings are failure-response measurements, never speedups. No meaningful
whole-inventory accepted-edit speedup is established by these runs. The unchanged
guide passes the same audit before and after transport, so those local-edit failures
cannot be dismissed as invalid starting guides. Correction remains deliberately
deferred; this is a material limitation of this first attachment-only implementation.

## Release boundary and remaining checks

The CUDA combination qualified here is RTX 4080 / SM 89, driver 621.01, toolkit
12.8.1 (`nvcc` 12.8.93), VS 2019 host compiler, static cudart, FP64 and `--fmad=false`.
CPU selection is explicit through `ANTHROFORGE_ATTACHMENT_BACKEND=cpu`. Unavailable
CUDA fallback, CUDA Graph capture, AVBD shared residency and guide-to-VCP migration
are not implemented. The scheduler still owns acceptance, obsolescence and retries.

Delivery locations:
`E:/development/anthroforge/dist/0.4.6/AnthroForge.dist` plus
`E:/development/anthroforge/dist/AnthroForge-0.4.6-source.zip`.

The prior 0.4.5 distribution and original inventory are preserved. A schema-13 save
requires this release; keep an original project copy when comparing with 0.4.5.

Every new/modified function must remain within 15 physical lines. No generated
SDKs, extracted numerical dependencies, fixtures or build output belong in Git.
