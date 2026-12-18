# Calculate Bones in 0.6.3

18 December 2026. The release includes the committed work through `8ceeeb56` on
main and the following changes to [shortcut fitting](../skin_workflow.md#fit-a-shortcut-to-bones).

## Changes and limits

1. After a real edit settles, reuse Final Skin only when a new FINAL revision
   has current inputs, ready sources, a ready draft and a compatible reference.
   Otherwise explicitly evaluate it. Check eligibility and connectivity for every pose.
2. Before the detailed skin contact tests, try a fixed separating axis. Strict
   separation beyond the solver reach and rounding allowance, with the same
   order at both ends, implies separation throughout the linear step. Send
   ambiguous pairs through the existing detailed tests.
3. For guide prediction, keep the reference neighbours, blend weights and last
   weighted affine contributions. The nearest source bounds the blend support,
   even when the nearest captured owner is farther away. Recompute a changed
   source. Invalidate the plan on changes to the guide, reference, source
   slices, contributor mask or prediction parameters. A pipeline retains up to
   64 MiB of numeric arrays, with exclusive access during evaluation.
4. After contact converges, recheck features incident to changed endpoints or
   allowances. Unchanged pairs already had zero response. Fall back to the full
   pass if the local test cannot certify stability within its pair budget.
5. Bound the swept region of all affected features, including their stationary
   corners. Discard disjoint features before constructing the collision index.
   Keep the original contact order, correction, retries and audits.
6. Omit unused binding buffers only on disposable Kinetic Facade checkpoints in
   isolated enclosure-only fits with no tissue consumers, retained guide origins,
   unchanged attachment identity and no guide edits. Keep all bindings for live
   authoring, ordinary guide transport and other fit cases.

The session also retains one immutable successful batch of at most 32 MiB of
numeric arrays. Reuse requires matching document content apart from revision and
independent fits, resource identities, preferences, shortcut, settings apart
from bone budget, sample positions and training mask. Unsupported resource
identities prevent reuse. A fresh capture repeats the first pose from the final
pose. A refit from that batch carries the original repeatability error and
`sample_revision`, sets `reused_samples` and runs the fitter and quality checks
again. Only successful publication installs the batch. The project saves the
report and fitted rig. The batch lives only in memory.

The full elastic solve and Kinetic Facade remain in use. The
[skin and guide models](shortcut-field-rom.md) and
[shared fields](shortcut-shared-fields.md) remain preview experiments.
Their measurements cover specific controls and do not certify arbitrary
guide trajectories. The [active-equation experiment](shortcut-guide-transport.md)
saved about 1.8 s, comparable to run variation, so the CUDA projection loop
stays unchanged. See also the [original three changes](shortcut-fit-precomputation.md)
and [guide certificates](shortcut-fit-methods.md).

## Humerus verification

On the same Windows workstation and an isolated copy of the prepared project,
run `skin.fit` for Humerus scale Z from 0.7 to 1.5 with nine samples and four
bones. After successful publication repeat with six bones. Time from command
submission through completion. Exclude opening, initial skin construction,
saving, and separate playback checks.

| Operation | Wall time |
| --- | ---: |
| Original four-bone fit on 0.6.2 | 758.22 s |
| Integrated four-bone fit with first capture | 146.64 s |
| Six-bone refit using those validated poses | 4.01 s |

The first fit saved 611.58 s (80.7%). These are individual measurements on
one model. The second timing depends on a cache hit and a different bone
budget. It does not estimate a cold six-bone fit.

All nine direct surfaces matched the original coordinates byte for byte.
The 40 corrected checkpoint hashes matched the guide study. The return to
0.7 preserved the original 6.66 × 10⁻¹⁶ m error. The fitted coefficients
differed slightly. Across 81 uniformly spaced slider values the largest
absolute playback coordinate difference was 2.37 × 10⁻⁹ mm or less. Both
fits reopened as current with their separate provenance.

A differential check against the installed 0.6.2 CUDA library compared 300
mixed motions in solve and verification modes (random seed 20261218).
All 600 cases matched on output bytes, errors, peak pairs and retries,
including 274 rejections and 148 cases with retries. This is finite evidence
on the tested trajectories. The original numerical checks still decide
acceptance on other geometry.

The same 12 fit tests failed before fitting on the original and optimized
trees. The smooth graph box needed the existing 802-vertex guide fixture.
Two driver tests also supplied a triangular graph surface where the fit
requires quads. They now share the quad cube fixture with the other fit tests.
Production defaults and the quad requirement are unchanged. The focused
suite passed all 105 cases, including desktop, undo, cancellation, recalculation
and preview checks. All five native CTest cases passed.
