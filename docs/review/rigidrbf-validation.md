# RigidRBF source verification for 0.6.4

Windows development run on 18 December 2026. The [implementation contract](rigidrbf-implementation.md)
covers skeletal guide updates and their callers. The reference branch point is
`439e1c2c`. Local main `9e3ea484` also has AVBD memory recovery changes.
The source tests and replays used the local CPython 3.12 environment and
the 0.6.3 native runtime. This record covers the candidate before release
qualification.

## Measured edit through publication

A new session used the graph box with 802 initial root vertices. Initial
construction took 3.650 s. Move the same SCP alternately by +0.002 and
−0.002 model units on X and wait for accepted work at each edit. On the
last three edits issue a separate Full rebuild at that pose and wait.
Confirm RigidRBF in the accepted audit, stable generation on Fast and a
new generation on each successful Full rebuild.

| Path | Observed seconds | Median seconds |
| --- | --- | ---: |
| Fast update | 0.101, 0.068, 0.078, 0.089, 0.077 | 0.078 |
| Explicit Full rebuild | 3.597, 3.570, 3.428 | 3.570 |

The timing includes command dispatch and publication. Other tests were
running. The sample is small, the starting references change after each
Full rebuild and this box does not represent a whole skeleton. With the
default 402 setting the AVBD worker also reported no sharp seed edges on
this fixture. Failed builds are excluded from the comparison.

## Large checkpoint replay

The [case measurements](rigidrbf-cases.csv) use the supplied
`transport-reduction/fixed.anthroforgex` checkpoint at zero-based index 5.
Read its validated positions, faces, contributor labels, source identities
and paired raw and physical surfaces. Use scratch copies for output. No
benchmark geometry is included in the repository.

| Reference | Value |
| --- | --- |
| Vertices and triangles | 62,455 and 124,906 |
| Physical instances and labelled instances | 206 and 197 |
| Nonzero weights | 245,471 |
| Neutral XYZ SHA-256, little-endian float64 | `04a7a99d49b0368f5f95d41fabf0c45bca5aa7ac1383b46864c7e61282ab38da` |
| Triangle SHA-256, little-endian int32 | `f8a58221ef17f639371c615f49211d0bb30b83c563b9448a87f7b6e021980b3c` |

The first 20 inputs use ten field-data targets at indices 3, 7, …, 39,
four elbow-node edits and six joint-safe pelvis variants. The nine
unlabelled tests translate each corresponding obstacle pair independently
by 0.0001 along X. Five hand poses come from the connected-chain study.
The final depth row is a construction control. The source coordinates are
identical to neutral, but a changed chain depth requires Full rebuild.

Run the production pose adapter, binding, joint solve and native
`af_skeletal_audit --guide-margin` for each candidate. All 34 passed both
obstacle checks on the first audit. No shell self-intersections, degenerate
faces or turned faces were reported. The inactive coordinates matched
neutral byte for byte. Returning to neutral reproduced the original bytes.
A second replay reproduced all 34 coordinate arrays exactly. The CSV records
SHA-256 of each Boolean active mask and float64 coordinate array in row order.

**Tolerance matters.** Only `z3` passed both strict checks. The remaining
cases had strict crossings. The raw and physical counts are separate in
the CSV. The inclusive 0.01 model-unit whole-triangle margin permits
shallow obstacle penetration. It never permits shell self-intersection.
The endpoint audit gives no swept-motion guarantee. These cases exercise
zero lifts. The [correction tests](../../tests/test_rigidrbf_contacts.py)
separately exercise active-face witnesses, first passing iteration, failed
certificates and the 32-lift limit.

Cold setup took 2.519 and 2.604 s. In the second replay the model's estimated
retained size at the end was 166,042,516 bytes. This is a cache estimate,
not a peak process measurement.

| Second replay of 34 poses | Median seconds | P95 seconds | Maximum seconds |
| --- | ---: | ---: | ---: |
| Proposal | 0.173 | 0.488 | 0.522 |
| Candidate write, independent process and receipt | 0.544 | 0.624 | 0.643 |
| Pose preparation, staging, solve and audit together | 0.765 | 1.080 | 1.135 |

These times exclude application geometry capture, UI and accepted resource
publication. Each row is one observation per pose. The larger replay has
no paired end-to-end Full rebuild timing.

## Comparison with saved Full rebuilds

For each available reference, sample triangle centroids in both directions,
weight by triangle area within each direction and measure nearest-surface
distances. The arm region uses absolute X above 0.155 and Z above 1.14.
The hand uses absolute X above 0.71 and Z above 1.2. The pelvis uses
absolute X below 0.165 and Z between 0.74 and 0.99. The CSV reports RMS,
95th percentile and sampled peak in millimetres. Blank cells have no
comparison. The depth control compares the unchanged neutral shell with
its rebuilt shape.

The largest regional RMS was 1.672 mm for the elbow. The largest sampled
peak was 15.263 mm for that same case. The thumb peak was 11.368 mm and the
depth control reached 9.775 mm. The largest edge length ratio was 1.896.
The first 20 cases also compare corresponding vertices with the saved
feathered prototype. The largest deviation was 7.414 mm. Stopping on the
first passing tolerance check can produce a different surface from a
prototype that continues lifting. These comparisons do not establish
shape equivalence or independently requalify each archived reference.

## Source test results

The final source checkpoint `2274f523` and local main `9e3ea484` produced
a clean integration tree `56ee2652` with `git merge-tree --write-tree`.
Running from a private export of that tree left both branches unchanged.
The focused run passed **288 tests** in 173.48 seconds, with no errors or
skips and 27 warnings. The desktop checks emitted Qt deprecation warnings.
The release check verified the predicate module in the compiler options.
No portable binary was compiled.

<details>
<summary>Focused selection for pytest on Windows</summary>

Run in the development environment with the native libraries, AVBD
runtime and offscreen Qt configured.

```powershell
python -m pytest -q `
  tests/test_rigidrbf.py tests/test_rigidrbf_contacts.py `
  tests/test_guide_reconciliation.py tests/test_guide_attachment_lifecycle.py `
  tests/test_skin_automatic_pipeline.py tests/test_skin_fit_reuse.py `
  tests/test_guide_penetration_margin.py tests/test_skin_checkpoint_storage.py `
  tests/test_guide_attachment_transport.py tests/test_skin_pipeline_interleavings.py `
  tests/test_guide_multiple_attachments.py tests/test_harmonic_guide.py `
  tests/test_checkpoint_lifecycle.py tests/test_checkpoint_edits.py `
  tests/test_skin_avbd_checkpoints.py tests/test_guide_batches.py `
  tests/test_guide_chains.py tests/test_combined_qhull.py `
  tests/test_skin_jobs.py tests/test_skin_pipeline_repair.py `
  tests/test_skin_pipeline_edge_cases.py tests/test_skin_fit_capture.py `
  tests/test_guide_layer_lifecycle.py tests/test_guide_batch_edits.py `
  tests/test_guide_batch_preparation.py tests/test_guide_kinetic_facade.py `
  tests/test_guide_tissue_constraints.py tests/test_skin_fit_attachment_capture.py `
  tests/test_skin_fit_desktop.py tests/test_skin_fit_jobs.py `
  tests/test_skin_fit_lifecycle.py tests/test_skin_fit_native.py `
  tests/test_skin_fit_playback.py tests/test_skin_fit_preview.py `
  tests/test_skin_guide_batch.py tests/test_guide_candidates.py `
  tests/test_release_candidate.py::test_portable_build_includes_rigidrbf_contact_predicates
```

</details>

## Workflow and delivery limits

The [workflow tests](../../tests/test_guide_reconciliation.py) cover the
project setting, command routing, blocked Paint and export, failure
retention, ordinary and extended saves, Manual and retry. A separate
[mixed checkpoint test](../../tests/test_checkpoint_edits.py) exercises
legacy prefix preservation and a fresh suffix. A Windows offscreen QML
session showed Fast update, a RigidRBF result, the visible Full rebuild
reason after switching modes and the checkpoint action. Choosing Rebuild
created a new generation and produced a current checkpoint. Undo restored the exact previous
instance, mesh identity and waiting status. A second Undo restored Fast.
The old preferences selector was absent. No QML warnings appeared.

The metre-scale box and capsule driver fixture exposed a guide vertex
with no permitted local driver. The live RigidRBF operation rejected the
pose and retained the prior guide. Keeping the specified zero-row rule
avoids transferring motion from an unrelated surface. The legacy edit
and isolated Calculate Bones sample agreed within 1.7 × 10⁻¹⁶ on that
fixture. The parity test compares those two indexed paths. It does not
claim equivalent motion between RigidRBF and legacy transport.

The earlier repository-wide run stopped at 65% after loading an older
candidate during development. It had numerous failures. On unmodified
local main, five selected failures reproduced, including a nested-child
guide case and the repository-wide 15-line check. Three export tests also
failed on local main during default box setup. Repeating with the 802
fixture gave the same 0.00056922 maximum export coordinate discrepancy on
both revisions. Other failures have not all been classified.

Portable loading of the libigl predicates module, real viewport interaction,
peak memory under concurrent sessions, larger end-to-end timings, extreme
poses, additional projects and the complete release matrix remain unverified.
The [release procedure](../release_candidate.md) takes its version from
published main. Do not overwrite the current installation or claim a
0.6.4 release from source-only checks.
