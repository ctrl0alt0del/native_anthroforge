# AVBD default and whole-body material selection

2026-11-29. **Unreleased work in progress. Whole-body DF is not qualified.**
No application package was promoted; `dist/0.4.3` and its source archive are unchanged.

## Confirmed contract and source changes

AVBD is the only active draft builder. The Skin panel owns the StVK/Directional fairing
selector; Preferences has no material selector. StVK is the default material. One material
must apply from the root through every bone and muscle. Mixing materials by body region
or silently falling back to StVK is forbidden.

Changing the material is an authored, undoable, persisted edit. Rebuild envelope applies
it. Automatic anatomy updates retain the last accepted configuration while edits remain
pending. Material identity participates in every SCP/VCP checkpoint prefix; switching
models invalidates reuse from the root. Worker receipts are checked for the selected
material across both phases. Builder/checkpoint schema revision is 4.

The FIELD builder, distance/gap/collagen controls and painting entry points are retired.
Legacy settings, accepted provenance and paint resources remain readable and retained
through save/reopen. Old selected FIELD projects select AVBD for future construction;
their saved geometry is not relabeled as AVBD or automatically rebuilt on open.

## Why the numerical attempt failed

The preserved torso candidate minimizes triangle area plus longitudinal radial fairing,
`A + alpha/2 integral r_zz^2 dz dtheta`. It uses a radial chart, fixed height/angle samples,
fixed end rings, positive radial obstacle bounds and coupled sparse Newton updates with
projected-gradient convergence. It does not use StVK material energy.

The attempted whole-body generalization replaced those coordinates and that energy with
source-derived surface directions and directional hinge-curvature bending on unrestricted
3D vertices. Local AVBD updates and motion-based stopping also replaced the original
solver/convergence contract. This is a different model, not an equivalent port.

At coefficient 0.005, the fresh nine-stage root/trunk sequence passed geometric admission
but visibly retained the spine-clinging waist. A 63-frame pelvis replay moved vertices up
to 1.16692 project units beyond the early result (p95 0.50304) and took 35.4503 s. The
motion threshold did not demonstrate convergence. At coefficient 1, the waist still
failed visually, tips became distorted, Sternum reached 63 frames and Pubis failed remesh
enclosure after three attempts. No validation was weakened.

The original-order whole-body attempt accepted 11 bones before being stopped for failed
shape and performance gates. It did **not** finish all 58. For the first ten identical
bones, DF took 156.2213 s / 47 frames; a fresh StVK control took 17.1952 s / 22 frames:
**9.085 times slower**. These are accepted-stage wall times, excluding startup, and are
single runs, not a statistical benchmark. No muscle phase was run.

Earlier frozen directional-Hessian variants also failed the waist or remesh admission.
Their unused CSR implementation was removed from the current runtime source. Rejected
trial code and raw evidence are under the disposable `build/avbd-model-preferences-20261129`
directory of the main workspace. The original radial candidate remains untouched in
the main workspace's `tools/experiments/directional_fairing` directory.

## Validation and remaining work

- 452 skin/painting tests passed. Numerical lifecycle tests use explicit bounded worker
  fixtures; these do not qualify DF geometry.
- The actual SkinPane rendered without QML warnings. Selection and undo were exercised;
  an initialization issue that left the new selector blank was corrected.
- Native hinge gradient, cylinder-nullspace and rigid-transform checks passed. These
  establish the implemented hinge formula, not equivalence to radial DF.
- VCP source wiring uses the selected material and suppresses the legacy rest-curvature
  correction for DF. Muscles and whole-body DF direction continuity remain unqualified.

The required next numerical work is an extension of the original directional coordinates,
energy and convergence behavior to branches, joints and caps, with compatible obstacle
handling. No such extension is established by these trials. The current hinge implementation
must not be released as the working radial DF model. Packaging and full 58-bone qualification
remain unfinished. All task work is uncommitted and unpushed.
