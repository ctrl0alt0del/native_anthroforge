# Calculate Bones performance and precomputation

- Task branch `codex/shortcut-fit-precomputation` targets `main`.
- Documentation base `f1ce68f8` on origin/main. Measurements use local build `8ceeeb566616228cf23d18a6431015b99354a1ca` (AnthroForge 0.6.2).
- Updated 2026-12-18, Europe/Bucharest. Desktop investigation of shortcut fitting.

## Outcome and acceptance

Keep a recoverable record of the optimization experiments and identify reusable work.
Preserve the [fitting contract](../skin_workflow.md#fit-a-shortcut-to-bones), direct
geometry, training and validation roles, replay, diagnostics and publication checks.
This document reports experiments against 0.6.2. See the
[0.6.3 implementation and measurements](shortcut-fit-release.md) for the shipped subset.

The [guide certificate study](shortcut-fit-methods.md) recorded a 167.22 s fit
with the three optimizations below and two guide certificates. The follow-up
[guide transport study](shortcut-guide-transport.md) retains all five changes,
measures two further reductions and tests a low-rank guide approximation.
Every timed fit kept the full elastic solver.

**Recommendation.** Build compact guide plans lazily during the first fit. Preserve a
complete validated pose batch when comparing bone budgets. The earlier compact
fit took 232.86 s. A further four-bone compilation from the same samples took a
median 1.87 s. See the [earlier timings and measurements](evidence/shortcut-fit-precomputation.json).

## Current state and evidence

The right humerus Z scale case spans 0.7 to 1.5 with four fitted bones, nine samples,
8,798 vertices and 8,796 quads. Tests used Windows, a Ryzen 9 7900X3D with 32 GB RAM,
the release sources, packaged native runtime and Python 3.12. These are single complete
command timings in seconds, excluding opening, the separate 159.57 s skin build and saving.

| Work | Shipped | Serial experiment |
| --- | ---: | ---: |
| Nine unique poses | 632.34 | 244.46 |
| Fresh return from 1.5 to 0.7 | 123.64 | 28.60 |
| Fitting, quality, publication and other overhead | 2.24 | 2.25 |
| Total | 758.22 | 275.32 |

Preparing poses took 99.7% of the original run. The combined serial experiment saved
482.90 s (63.7%). The three changes overlap. Do not add their individual savings.

1. **Avoid forced re-evaluation of a fresh Final Skin.** In
   [sample](../../src/anthroforge/application/skin_fit_capture.py), the first settle
   already evaluated live Final Skin. The explicit [evaluate command](../../src/anthroforge/application/skin_pipeline.py)
   forced another update. At 0.7 the two solves took 24.22 and 24.11 s. Reuse only
   a newly published revision for this pose in FINAL mode with current inputs, valid
   reference and ready stages. Preserve first-motion diagnostics. Keep the explicit path
   otherwise. Propagate failure and cancellation. Retain the eligibility and topology checks.
2. **Reject provably separated triangle pairs before expensive contact tests.** For
   linear motion, require one fixed axis with all vertex pairs strictly ordered the same
   way at both ends. Every projected gap then stays positive throughout the interval.
   The prototype used ten solver tolerances plus a floating-point allowance and sent
   ambiguous pairs to the original [contact code](../../native/migration/deformation/contact.hpp).
   In a separate 0.7 profile, 985,260 of 985,452 pair visits avoided detailed tests,
   cutting one captured call from 23.86 to 0.093 s. Keep symmetry, contact order, motion
   checks, diagnostics and limits. See [VolCCD](https://gamma-web.iacs.umd.edu/volccd/paper.pdf#page=6).
3. **Reuse reference neighbors.** In [guide bone following](../../src/anthroforge/application/guide_bone_following.py),
   build the search plan once per affected guide layer. A humerus edit affected four
   cumulative layers out of six. Four initial builds and 36 cache hits used 252 MiB of
   arrays. Bone following took 19.22 s on the first pose and 3.75 s on the next.
   The serial experiment still spent 266.90 s in guide updates, including 133.92 s
   in correction and 55.39 s in prediction. Final contact totaled 0.95 s across ten poses.

### Decisions and failure cases

- **Keep the intermediate poses.** Five training values (0.7, 0.9, 1.1, 1.3, 1.5)
  determine the fit. Four values (0.8, 1.0, 1.2, 1.4) test it independently. On those
  same four validation poses, pooled vertex RMS errors were 0.368 mm with five training
  poses, 0.955 mm with three and 2.179 mm using only endpoints. The last experiment
  used the native fitter directly. The UI requires at least five total samples.
- **Exclude the three-worker guide experiment.** One run took 124.76 s. Two others
  stopped in guide processing, including a Windows access violation. The failing
  instruction remains unknown. Preserve ordered samples and correction milestones.
  Investigate native resource lifetimes, thread safety, memory, GPU contention and
  scheduler capacity before considering concurrency again.
- **Freeze the comparison reference.** Rebuilding the internal tetrahedra changed a
  coordinate by 0.414 mm in a diagnostic run. The full comparison restored the original
  volume and checked 229 reference arrays byte for byte.

## Verification

All nine direct surfaces matched byte for byte. The replay error stayed at 6.66 × 10⁻¹⁶ m.
Across 81 fitted preview values, the maximum vertex difference was 3.19 × 10⁻⁹ mm,
within the 2.05–5.42 × 10⁻⁹ mm range from three stock refits of identical inputs.
Reopening the experimental full-history copy preserved endpoint connectivity.
The ten captured motions and ten corresponding duplicate calls matched stock contact
coordinates and all eight statistics. Filter-on and filter-off outputs agreed for
640 synthetic motions. Cancellation, memory rejection and scheduling guard stubs passed.
The reference retains its 58 self-intersection warnings. This evidence does not certify
all meshes, the 60-second cap, live editing or a production implementation.

## What to precompute

### First fit and new poses

The [elastic solver](../../src/anthroforge/native/skin_deformation.py) already caches
its preparation by reference identity and settings. The original profile showed 0.189 s
to prepare, roughly 14 µs on a cache hit and about 9 ms to solve. The fixed topology,
tetrahedral volume and embeddings already survive from pose to pose.

The compact serial experiment replaced the dense neighbor cache above. It kept the
guarded single Final evaluation and contact filter unchanged. No direct pose was reused
as a substitute for evaluating another pose.

1. For each affected layer, take its captured guide vertices, ordered reference points,
   raw bone part ranges and allowed-contributor mask. Build a global tree over raw
   bone points, plus one tree per part. Use an exact [SciPy nearest-neighbor query](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.cKDTree.query.html)
   to find the global nearest distance d for every guide vertex.
2. The nearest part is either allowed or strictly closer than every allowed part. Thus
   the minimum used for blending is d, even when the nearest part is disallowed.
   If a part's box misses the cube of radius d + 3 × BLEND around the point, that
   part cannot affect this blend. Expand for rounding, retain ties and run the original
   owner and distance comparisons on the candidates. An omitted allowed part farther
   than the cutoff cannot exclude a nearer candidate.
3. Keep guide row IDs, the original nearest point indices (up to 16 per part) and
   normalized blend weights only for participating rows. Preserve part order and double
   precision. Check index bounds before narrowing to 32 bits. Discard dense workspaces.
4. For each new pose, recompute the affine fit for a part whenever its current
   coordinates in the guide frame change. The probe hashes their exact bytes and holds
   at most one prior weighted contribution per part. Reuse only with the same reference
   plan and unchanged coordinates. Sum contributions in the original order. Continue
   the full correction, raw and physical audits, Final contact and topology checks.

At 0.7, building all four plans took 1.51 s within 4.71 s of bone following. At 0.8,
370 of 556 contributing parts across layers were unchanged and following took 0.77 s.
The retained numeric data comprised 14.76 MiB of plans plus 4.68 MiB for the previous
contributions and digests. These figures exclude Python objects, trees and temporary
arrays. The cold path still allocates dense distances. Budget peak workspace separately.
Creating plans lazily inside a fit captures most of the gain. Eager construction would
move the initial 1.51 s elsewhere and could waste work on unused layers.

**End-to-end result.** The compact run took 232.86 s (3 min 53 s), saving 42.45 s
versus the earlier serial experiment and 525.35 s versus the shipped command.
Only the combined change supports the 69.3% reduction. Bone following fell from
53.18 to 11.68 s across the ten evaluations. All nine direct meshes matched the
original byte for byte. The repeatability error was unchanged. All ten contact
geometry inputs, outputs and diagnostics matched the earlier serial run. The
maximum fitted vertex difference from stock over 81 values was 2.32 × 10⁻⁹ mm.
The reopened endpoint meshes retained connectivity. All 240 synthetic prediction
comparisons matched the original function exactly, covering ties, changes to masks,
new motion, repeated poses and different scales. Validate more projects and stress
large coordinates and near-threshold cases before shipping the box test.

Start with fit-owned, bounded RAM. For later cross-fit sharing, key plans by the captured
geometry and order, ranges, masks, settings and implementation version. Invalidate on
recapture, changed material correspondence, reordered inputs or changed search rules.
The previous contributions belong to the current worker. Keep them out of saved projects.
If a safe plan cannot fit, run the unchanged calculation. Preserve all reported errors.

### Trying a different bone budget on the same captured anatomy

[Collect](../../src/anthroforge/application/skin_fit_capture.py) produces all direct XYZ
targets, ordered keys, training mask, topology and the fresh replay result.
[Compile](../../src/anthroforge/application/skin_fit_evaluation.py) consumes the bone
budget later. The current saved fit keeps weights, transforms and playback data. It
does not retain the complete direct target set. Never use fitted playback as the target.

The nine double-precision position arrays took 1,900,368 bytes (1.81 MiB). The
uncompressed test archive including topology, duplicate convenience arrays, grid,
mask and replay error took 3,169,916 bytes (3.02 MiB). Metadata for a production
cache would add to this. The following medians cover a grid and quad check plus
the maintained compiler, including prediction, quality and playback channel generation.
They exclude loading, pose generation, a new replay, publication and saving.
Each row uses three runs on the same validated batch. Errors are measured on
the same four held-out poses across all vertices.

| Bone budget and actual count | Median seconds | RMS error (mm) | Largest error (mm) |
| --- | ---: | ---: | ---: |
| 4 | 1.87 | 0.368 | 2.627 |
| 6 | 2.23 | 0.377 | 1.859 |
| 8 | 2.37 | 0.390 | 1.936 |

Four bones gave the lowest RMS error here. Six gave the smallest maximum error.
Keep budget selection separate from cache policy. The probe rejected changed
ranges, counts, masks and reversed quad order. It did not implement persistent
dependency tracking or exercise invalidation through the GUI.

The safest first use is to compare multiple bone budgets from **one successful capture**
inside an isolated operation. Recompute predictions and held-out errors for each budget.
Continue to do a fresh end-to-start replay on every new capture. A future refit from an
existing capture should identify that provenance and retain the original replay receipt.
Reusing a receipt does not perform a new repeatability test.

For reuse across commands, start with [job input revisions and definitions](../../src/anthroforge/application/skin_fit_jobs.py)
and [fit freshness](../../src/anthroforge/application/skin_fit_results.py). Also bind the
batch to shortcut identity and dependencies, starting state, attachments, ordered source
and topology identity, guide and Final references, exact ordered sample values and mask,
solver settings, numerical backend, preferences affecting evaluation and algorithm version.
A changed range, grid, anatomy or reference requires fresh sampling. Reject partial,
cancelled, stale or failed batches. Never substitute an old pose for a failed evaluation.
Recheck before publication and preserve undo. Moving a sample across different ordered
grids may change its incoming motion and diagnostics. Avoid per-value cross-grid reuse.

### Rejected shortcut approximation for the humerus

Could a single precomputed displacement per vertex replace sampling over 0.7–1.5?
For each of the 8,798 vertices, fit XYZ as `a + b × (scale − 1)` by least squares
on the five original training poses. Compare against direct skin positions at
0.8, 1.0, 1.2 and 1.4. Errors below are Euclidean distances pooled over those
four poses and all vertices, in millimetres.

| Model | RMS | Maximum |
| --- | ---: | ---: |
| Existing four-bone playback | 0.368 | 2.627 |
| Per-vertex affine fit on five training poses | 0.909 | 4.925 |
| Straight interpolation of the two endpoint meshes | 2.151 | 10.029 |

Even fitting the affine model directly on the four check poses yields 0.683 mm
RMS on those same poses. This is the least-squares lower bound for this model
on these data. It rules out matching the existing RMS by tuning its coefficients.

At scale 1.0 the endpoint prediction is 0.625 times the 0.7 mesh plus 0.375 times
the 1.5 mesh. It missed 1,474 vertices by over 1 mm. The largest miss at vertex
index 0 was 10.029 mm both before and after Final contact, rounded to 0.001 mm.
The discrepancy already exists upstream. These data do not identify the cause
or rule out precomputing individual solver components. The test used saved
positions from the compact run and required no new simulation.

### Remaining cost before the guide certificates

In [guide correction](../../native/attachment_math/kinetic_bounds.cpp), moving flags,
swept boxes and correction allowances depend on the actual transition and solver pass.
The [ordered obstacle sections](../../src/anthroforge/application/guide_contact_surfaces.py)
also depend on whether raw and physical surfaces coincide at both endpoints. Static
connectivity and unique edge lists are candidates for later reuse after verifying the
exact combined face list and vertex ordering. A cached set of contact pairs or a cached
audit cannot certify a changed motion. Retain all five sequential milestones, deterministic
pair order, cancellation checks, budgets and final audits.

The compact run spent 224.24 s in guide updates, including 132.73 s in guide
correction (119.57 s inside the replay), 36.93 s publishing guide results and
17.45 s auditing geometry. These are nested wall times. Reusing fixed connectivity
alone cannot eliminate motion-dependent correction. The [follow-up experiment](shortcut-fit-methods.md)
measured the native search and tested reuse within a single converged milestone.

## Reproduction and next steps

The local development probes use Python 3.12, NumPy 1.26.4, SciPy 1.15.3 and
the matched native runtime. The project-specific archive is named
`Humerus-Z-precomputation.zip`. The release and reference inputs must be supplied
separately. The evidence JSON omits private geometry and is sufficient for reviewing
the reported totals and variation. With the probes and prepared inputs in scratch,
run the following in separate interpreter processes.

```text
python -u compact.py compact 1 once
python compact_check.py
python plan_tests.py tests 1
python refits.py
```

For implementation, start with a worker-owned compact plan and tests against the
original guide predictor. Then evaluate budget comparisons within one validated
capture. Qualify cache invalidation, undo, failed solves, interrupted jobs,
cancellation, stale publication, GPU memory and contact limits before release.
This investigation changed only documentation and evidence. No application build
or GUI qualification was performed.
