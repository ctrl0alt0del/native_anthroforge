# Precomputed displacement fields for the humerus shortcut

18 December 2026 · AnthroForge 0.6.2 · Right humerus Z scale from 0.7 to 1.5

**For interactive Final Skin, use five fields from five direct poses and the
authored neutral mesh.** On this project a fresh run took 61.72 s to create
the model. A subsequent slider query took 0.0292 ms at the median. The largest
vertex error across 42 off-grid scales was 0.000144 mm rounded up. If all nine
direct poses are already available, six fields cost only 0.0055 ms more per
query and reduce that peak to $1.06\times10^{-8}$ mm.

For the four affected guide meshes, predict the motion **before contact** and
solve the remaining local contacts separately. The guide and skin previews can
run independently on this unedited guide setup. Together they took 3.86 ms at
the median and 10.25 ms at the 95th percentile. A table of contact displacements
alone missed a local correction by 1.19 mm.

These are isolated preview experiments. They do not produce an accepted rig,
exportable bone animation or a certified guide trajectory. The
[previous measured command](shortcut-guide-transport.md) still averages
128.97 s for a complete optimized Calculate Bones run. The 61.72 s preview
stops at the skin fields. Subtracting these times would mix different outputs.

## Experiment

The [measurements](evidence/shortcut-field-rom.json) cover one saved reference
from revision `8ceeeb56` on a Ryzen 9 7900X3D with 32 GB RAM and an RTX 4080.
The isolated full evaluations kept the [three original optimizations and both
guide certificates](shortcut-fit-methods.md), the fit-specific projection of
unused binding data and the active contact equations. The source project and
the application are unchanged.

- Fit the main models at nine scales from 0.7 through 1.5 in steps of 0.1.
  This includes the old rig's four validation poses. Compare both methods on
  new scales. The shipped four-bone representation was originally trained on
  five poses and has different storage and export constraints.
- Use eight midpoints and eight irregular values to develop the models. The
  latter exposed a missing contact at 1.488 and count as development data.
- Freeze the six-field skin and guide models before evaluating 14 new scales.
  Then test ten further scales and two difficult contacts identified by a
  separate dense search. The resulting 42 off-grid values include development
  data. The 14-pose set is the main independent comparison.
- Compute Euclidean vertex distances in millimetres against each direct mesh
  in its original order. RMS pools squared distances over vertices and poses.
  Peak means the largest single distance. These measure numerical agreement
  with this solver. They do not measure anatomical accuracy.

## How the slider drives the fields

For scale $s$, flatten the vertex positions to $x(s)$. Form a matrix with rows
$x(s_i)-x(1)$ and compute its singular value decomposition $U\Sigma V^T$.
The first $k$ columns of $V$ give the proper orthogonal decomposition (POD)
displacement fields. The matching columns of $U\Sigma$ contain their sampled
weights. A new pose needs only $s$.

$$
\widehat{x}(s)=x(1)+\sum_{j=1}^k v_j\bigl(r_j(t(s))-r_j(t(1))\bigr),
\qquad
r_j(t)=\frac{\sum_{\ell=0}^{m-2}p_{\ell j}T_\ell(t)}{q_0+q_1t}.
$$

Here $m$ counts input geometries including neutral. The $T_\ell$ are Chebyshev
polynomials. Rescale $1/s$ for skin, or $(s-1)/(s+0.3)$ for guides, affinely
to $[-1,1]$. These coordinates were chosen empirically. The subtraction fixes
neutral exactly. All modes share one denominator.

To fit it, let $H_{i\ell}=T_\ell(t_i)$ through degree $m-1$ and $A$ contain
the sampled weights. Choose a unit vector $q$ minimizing the squared norm of
the final row of $H^{-1}\operatorname{diag}(q_0+q_1t_i)A$. This is a two-column
singular vector problem. The first $m-1$ rows give the numerators. Reject
denominators with poles in or close to the range. The rank-one fit triggered
this rejection. The construction draws on
[vector-valued rational interpolation](https://asidi.cswp.cs.technion.ac.il/wp-content/uploads/sites/142/2023/03/P085_JAT.vect_.rat_.interp.pdf).
The particular coordinate maps and fitting rule are experimental.

The earlier [POD and Q-DEIM experiment](shortcut-fit-methods.md) measured
three live anatomical coordinates before blending the fields. Here the
weights themselves are functions of the slider. This removes the live
anatomical evaluation for the skin. Q-DEIM also works with interpolated
coordinates selected by pivoted QR, but gave no accuracy advantage over
directly fitting the POD weights at the selected rank.

### Skin results on the same 14 new poses

| Prediction | RMS (mm) | Peak (mm) |
| --- | ---: | ---: |
| Existing four-bone playback | 0.252 | 2.996 |
| Linear interpolation | 0.0388 | 0.384 |
| Thin-plate radial basis functions | 0.0328 | 0.385 |
| Shape-preserving cubic on POD weights | 0.00523 | 0.0397 |
| Cubic spline | 0.00101 | 0.0124 |
| Degree-eight polynomial in scale | 0.0000148 | 0.000163 |
| Two fields with rational weights | 0.00829 | 0.0513 |
| Three fields with rational weights | $6.99\times10^{-6}$ | 0.000114 |
| Four fields with rational weights | $1.24\times10^{-7}$ | $2.32\times10^{-6}$ |
| Six Q-DEIM coordinates with rational weights | $1.28\times10^{-9}$ | $1.08\times10^{-8}$ |
| Six POD fields, packaged evaluator | $1.17\times10^{-9}$ | $1.06\times10^{-8}$ |

The interpolation baselines use all eight nontrivial modes. The rank sweep
precedes the explicit neutral correction, which slightly changes the last
digits. Seven and eight modes improved the raw peak by less than
$3\times10^{-10}$ mm over six. The development search included Akima
interpolation, eleven scale maps and denominators of degrees zero through four.

### How many expensive solves are necessary?

Start with the existing neutral mesh and vary the direct captures. The table
uses the same 26 later scales, comprising the 14 independent values and the
12 extra checks. The comparison changes both sample placement and mode count.
It is a sensitivity experiment, with no claim of an optimal sampling grid.

| Direct captures | Fields | Peak (mm) |
| --- | ---: | ---: |
| 0.7, 1.5 | 2 | 11.31 |
| 0.7, 1.1, 1.5 | 3 | 0.125 |
| 0.7, 0.9, 1.3, 1.5 | 4 | 0.00535 |
| 0.7, 0.9, 1.1, 1.3, 1.5 | 5 | 0.000143 |
| Add 0.8 to the preceding five | 6 | $3.22\times10^{-6}$ |
| All non-neutral tenths | 6 | $1.06\times10^{-8}$ |

A separate timed run acquired the five poses again in an isolated document.
The 61.72 s includes isolation, eligibility, direct evaluations and writing
the 1,268,392-byte model. The field fit and write took 7.93 ms. Opening the
project, loading Python, verification and any rig compilation are excluded.
Across all 42 off-grid poses the fresh model had RMS 0.0000221 mm and peak
0.0001433 mm. Even the two-pose trial preserved the intersection witnesses,
illustrating why geometry errors must be checked separately.

## Why the guides need a different formulation

For a guide layer write $b(s)$ for the target before kinetic correction and
$c(s)=x(s)-b(s)$ for its contact displacement. At the eight development
midpoints the outer layer's smooth target could be predicted to
$1.22\times10^{-7}$ mm. Omitting $c$ across the four layers produced a peak
error of 4.30 mm and failed 9 of 32 endpoint checks. Splining the corrected
positions failed 6 checks. Linearly interpolating $c$ failed 4. These errors
come from changing contacts that a global field blends across scales.

The selected representation uses the separation between global motion and
local effects also explored in [Subspace Integration with Local Deformations](https://cs.nyu.edu/~dzorin/papers/harmon2013sil.pdf).
Here the local equations come from the project's own kinetic solver.

1. Fit eight POD fields per pre-contact layer on its moving vertices.
   Only 46,650 of 190,104 guide vertices move in the training data.
   Fit additional eight-mode targets for the small guide and obstacle patches.
2. Record nonzero contact responses by replaying the nine training poses.
   The instrumented replay reproduced all 36 training layers exactly.
   Separate shortening and lengthening because different features touch.
3. Below neutral, tabulate sparse corrections on 1,021 intervals using only
   the reduced patch. Store 1,385 corrected guide vertices across the layers.
   Connect contact equations that share a movable vertex. If a neighboring
   second difference in a group's correction exceeds $10^{-6}$ mm, solve
   that group again at the requested scale. Otherwise interpolate its
   corrections. The threshold is a heuristic.
4. Above neutral, include every triangle touching a training contact vertex
   and its edges. Search this one-ring neighborhood at each query. The four
   patches have 87, 121, 161 and 171 vertices including obstacles. Local
   solves retain the five motion stages, allowance retries and attempted
   coordinate snapping. At neutral, copy the reference.

**Rejected shortcuts.** A table alone with 257 intervals missed by 0.207 mm
on the eight midpoints. With 1,021 intervals the miss fell to 0.0295 mm there,
then rose to 0.274 mm on the 14 new values and 1.19 mm in the extra tests.
At 1.488 even exact motion inputs missed a contact when neighboring triangles
were absent. Enlarging the search resolved that development failure.

A fixed union of pairs from 2,049 reduced probes above neutral and the
positive training scales took 2.01 ms at the median. It matched the first
39 poses. Checking 2,048 intervening scales against the broader local search
exposed two misses. New full evaluations confirmed 0.17590 mm error at
1.4932861328125 and 0.01136 mm at 1.4415283203125. Expanding the original
training pairs by shared vertex pairs also missed contacts. Retain the live
neighborhood search. Neither approach guarantees coverage of new contacts
outside the selected patches.

## Validation and time

| Full direct comparisons | Guide checks passed | Guide peak (mm) | Six-field skin peak (mm) |
| --- | ---: | ---: | ---: |
| 16 development poses | 64 of 64 | $6.68\times10^{-7}$ | $1.05\times10^{-8}$ |
| 14 new poses | 56 of 56 | $9.16\times10^{-7}$ | $1.06\times10^{-8}$ |
| 12 extra poses | 48 of 48 | $6.75\times10^{-7}$ | $5.87\times10^{-9}$ |

All 168 predicted layer endpoints passed the shipped guide margin audit
against the raw bones and physical obstacles from the corresponding direct
evaluation. Connectivity matched, with zero reported guide intersection
pairs. These checks used complete meshes offline. The six-field skin and the
direct skin agreed on topology diagnostics and exactly which 58 triangle
pairs self-intersected at all 51 scales including training. The five-field
variant also matched the witnesses on the 42 off-grid values. The preview
inherits those defects. Input checks rejected nonfinite and out-of-range
scales and repeated queries returned identical coordinates.

| Warm coordinate generation, 501 shuffled scales | Median (ms) | 95th percentile (ms) |
| --- | ---: | ---: |
| Existing four-bone playback | 0.1284 | 0.1556 |
| Five-field skin | 0.0292 | 0.0320 |
| Six-field skin | 0.0347 | 0.0384 |
| Four guides and skin, tables alone | 1.38 | 1.73 |
| Four guides and skin, selected method | 3.86 | 10.25 |
| Same method, repeat | 3.88 | 10.45 |

The full preview uses four CPU workers and NumPy. Times include allocating
the returned arrays. They exclude rendering, global audits and project
updates. The first full set of 501 queries peaked at 12.55 ms. Initial model
loading took 158 ms in a process with dependencies already imported. The
14 instrumented full direct evaluations took a median of 12.21 seconds each
and did additional work including audits and recording their inputs.

The complete preview model occupies 33,702,702 bytes before compression,
including 1,479,728 bytes for the six-field skin. The nine original pose
times sum to 111.66 s. A separate contact trace took 53.34 s. Rebuilding
the selected fields and tables took 42.42 s and reproduced every saved
array. **About 207 s** is the sum of these measured stages across runs,
excluding compilation, loading and validation. A separate exploratory
two-sided table build took 44.43 s and is excluded from that sum.

## Scope of reuse

The [shared field experiment](shortcut-shared-fields.md) tests two controls
and their combinations, a common set of anatomical inputs and separate
compilation of the single-slider predictions into a four-bone rig.

The offline package evaluates this one slider on one unchanged project.
A different rest geometry, guide edit, topology, coupled parameter, obstacle
or solver setting needs fresh training and validation. New contact patterns
can escape the local approximation. Keep direct targets, full audits, replay
and diagnostics for accepted work. A production implementation also needs
revision-based invalidation, cancellation, memory limits and tests on other
projects. No UI, project format or accepted solver behavior changed.
