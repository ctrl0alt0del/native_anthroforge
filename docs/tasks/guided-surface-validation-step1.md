# Guided surface validation experiment step 1

- Status: baseline and fixture preparation in progress; experiment execution authorized on 3 December 2026.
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

Captured full audit inputs, receipts and separate serialization/process timings. A replay of actual accepted VCP edits is underway; its initial upper-layer updates take approximately 0.75–0.81 s, including a roughly 0.4 s audit. These are preliminary timings, not qualified performance claims. Native retained-validation variants and adversarial comparisons are not yet implemented.

Next: inspect exported fixture geometry, finish the real-edit replay, compare the shipped per-process and `jobs` controls, then implement retained full checks and conservative incremental shadow checks. All experiment sources must keep functions within 15 physical lines. Generated projects, captures and extracted pinned runtime sources remain outside Git.
