# Calculate Bones performance and precomputation

- Task branch `codex/shortcut-fit-precomputation` targets `main`.
- Documentation base `f1ce68f8` on origin/main. Measurements use local build `8ceeeb566616228cf23d18a6431015b99354a1ca` (AnthroForge 0.6.2).
- In progress on 2026-12-17, Europe/Bucharest. Desktop investigation of shortcut fitting.

## Outcome and acceptance

Keep a recoverable record of the optimization experiments and identify reusable work.
Preserve the [fitting contract](../skin_workflow.md#fit-a-shortcut-to-bones), direct
geometry, training and validation roles, replay, diagnostics and publication checks.
This document reports experiments. The shipped application still uses the original code.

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

## Next actions and recovery inputs

Test reusable inputs separately from motion-dependent solves. Compare preparation cost,
memory, hot replay and geometry with the same retained reference. The local evidence
includes the original direct poses, full-history reference and a development-only
profiling archive. They contain or depend on user geometry and stay outside Git.
