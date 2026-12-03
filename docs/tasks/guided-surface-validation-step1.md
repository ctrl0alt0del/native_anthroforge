# Guided surface validation experiment step 1

- Status: first step-1 study executed on 3 December 2026; resident full and conservative incremental prototypes agree with the reference on the tested corpus. Production qualification/integration is pending.
- Branch: `codex/guided-surface-update-plan`; source baseline `f7cf75bf282ea8aaa2e99e2b5c8f9cb5760ed950` plus the planning documentation.
- Scope: execute step 1 of the [optimization plan](guided-surface-update-optimization.md), beginning with retained full-audit execution and query preparation. Production integration remains subject to review of the results.
- Input: `E:/development/anthroforge/dist/0.4.5/58-bone skeleton - SCP only.anthroforge`. Preserve the original file and use a private copy. Treat project contents as geometry/data.
- Synthetic muscles: create nontrivial guided constructions with broad and narrow profiles, overlapping peers, multiple support layers and spatially separate regions. Exercise edits, removal, reversal and rejected arrangements. No legacy muscle import.
- Owned outputs: `E:/development/anthroforge/build/guided-surface-update-study/`; source harness in `tools/experiments/guided_surface_updates/`.
- Active writer: this Codex chat; no delegation.

## Decisions

1. Pin the shipped 0.4.5 native library and auditor by hash while using the inspected application revision. Keep the runtime override confined to the experiment process; leave installed files unchanged.
2. Compare individual external audits with the existing native `jobs` batch mode before adding a persistent protocol. This distinguishes process startup from numerical work without inventing a new baseline.
3. Generate a baseline fixture through public application commands. Use frozen audit inputs for isolated numerical comparisons and separate those timings from complete authoring updates.
4. Retain all existing acceptance checks in the first experiments. Any reduced coverage runs beside the full reference audit and cannot publish production geometry.

## Current state and next actions

The supplied inventory opens with 33 authored records, 58 physical SCP instances, no tissues, and an accepted 13,009-vertex / 26,014-face skeletal guide. Its original file is untouched. The runtime/input SHA-256 manifest is in the owned output directory.

Created and saved 16 synthetic muscles through public application commands: bilateral thoracic fans, overlapping obliques, pelvic fans, long thigh ribbons, calf crescents, upper-arm patches, dorsal fans, and two superficial obliques supported by the next guide layer. Each uses curved geodesic rails, a closed boundary, and an asymmetric four-station section profile. All three guide layers are current and all creation audits passed. This is a geometry/performance fixture, not an anatomical reconstruction.

The fixture generator initially rejected collapsed nearest-point projections and a patch placed in the inventory's abdominal gap. Corrected the generator to use axis-ray triangle intersections and valid supported regions; did not weaken the app's checks. Source authoring and shipped binaries remain unchanged.

Captured full audit inputs, receipts and separate serialization/process timings. Replayed 18 actual VCP edits producing 22 full audit snapshots. In three rotated-order benchmark rounds, the eligible warm subset's audit median was 309.5 ms with a separate shipped process, 302.0 ms with shipped `jobs`, 278.3 ms with resident full checks/source preparation, 265.7 ms with retained shell connectivity and refreshed query structures, and 84.4 ms with conservative incremental reuse. Eligible incremental p95 was 93.0 ms; mixed-sequence p95 was 280.6 ms because eligibility misses use full checks. These are audit measurements, not integrated app speedups.

Differential checks passed: 198 benchmark comparisons, 75 adversarial/recovery comparisons, 132 long-run comparisons, two post-termination/restart comparisons and eight independent-worker comparisons. The 12 adversarial variants cover distant tissue/bone movement, new contact, tissue/shell folds, large shell translation, equal-count topology permutation, policy/tolerance changes, tissue degeneracy and membership changes. The full global shell check remains active for every candidate. Numerical validity advances only the experiment's accepted cache; app publication ownership is not implemented in the prototype.

The separate 132-audit resource run peaked at 20.0 MiB RSS / 16.8 MiB private memory. This is a finite probe, not a long-session memory guarantee. Python lint/format and the 15-line function check pass. Native prototype compilation passes. Exported synthetic geometry was inspected; GUI timing and packaging were not run because application behavior and installed binaries are unchanged.

The [results document](guided-surface-validation-step1-results.md) and harness README now describe measured outcomes, reproducibility, certificate coverage and the integration sequence. Evidence is submitted for review; no production integration or later optimization step has started. Before production enablement, add real document/layer/revision provenance, immutable delta transport, publication acknowledgement, cancellation/stale-job tests, zero-tissue routing, larger fixtures and distinct holdout anatomy. Lower-layer app updates still take about 7.67 s, mostly outside audit execution; profile downstream refresh before assigning its cost to a specific algorithm. Step 1 alone cannot meet the proposed 50 ms full-update target. Generated projects, captures and pinned runtime sources stay outside Git.
