# Reducing guide transport during Calculate Bones

18 December 2026 · Right humerus Z scale 0.7–1.5 · AnthroForge 0.6.2

**The two combined runs averaged 128.97 s, saving 38.24 s (22.9%) against the
earlier 167.22 s measurement.** Most of the gain came from dropping unused guide
bindings in the isolated fit. The direct skin and corrected guide geometry matched
the control. A low-rank reconstruction missed local motion and was excluded.

The [displacement field study](shortcut-field-rom.md) follows up on that
failure. It predicts the smooth motion before contact and solves small local
contact problems for interactive preview. It also measures a skin-only model
that takes the shortcut value as its sole input.

Every timed run included the [three original optimizations](shortcut-fit-precomputation.md)
and [both guide certificates](shortcut-fit-methods.md), the same four-bone budget,
nine direct samples and a fresh return from 1.5 to 0.7. All ten poses used the full
elastic solver. Training used 0.7, 0.9, 1.1, 1.3 and 1.5. Independent checks used
0.8, 1.0, 1.2 and 1.4. See the [recorded measurements](evidence/shortcut-guide-transport.json).

## Complete fits in execution order

| Configuration | Binding calls (s) | Guide correction (s) | Guide transport (s) | Calculate Bones (s) |
| --- | ---: | ---: | ---: | ---: |
| Five prior optimizations | 36.61 | 70.41 | 163.81 | 172.45 |
| Add temporary state projection | 0 | 67.26 | 122.41 | 130.79 |
| Add active contact equations too | 0 | 64.55 | 119.84 | 128.13 |
| Repeat both reductions | 0 | 65.27 | 121.11 | 129.81 |
| Repeat five prior optimizations | 36.75 | 68.41 | 161.98 | 170.42 |

The two fresh controls averaged 171.44 s. Against these controls the combined
reduction saved **42.46 s (24.8%)**. Use around 40 s as the observed gain on
this shortcut. Differences use unrounded values. Two runs per endpoint cannot
establish a general speedup or a reliable variance estimate.

The columns are nested wall times. The command timer covers evaluation, audits,
replay, fitting and publication. Opening, building the retained reference, saving,
reopening and independent verification are separate. Against the original 758.22 s
command the combined mean saves 629.24 s (83.0%).

Across the 40 intermediate layer outputs the projection eliminated 1,901,040
vertex binding queries. The extra active-equation step saved an observed 1.81 s
on average against the single projection-only run. This small difference is close
to the 1.68 s spread between the two combined runs. Treat it as tentative.

In each combined run the baseline loop would have visited 187,571,877 projection
equations over the same iterations. The reduced solver evaluated 48,774,431 on
initial iterations and 946,278 on subsequent iterations, skipping 137,851,168
(73.5%). Candidate search alone still took 41.84 and 42.37 s. The counter records
the loop size before the new test and the number that passed it.

## What was reduced

### 1. Project the temporary guide state onto the data used by the fit

The worker [samples and replays](../../src/anthroforge/application/skin_fit_capture.py)
the real shortcut in a disposable document. In this case all six guide checkpoints
are enclosures with no material edit. Four respond at each evaluation. Each
[publication](../../src/anthroforge/application/guide_attachment_transport.py)
normally rebuilds the guide-to-source bindings at every vertex. The query looks up
several nearest owners, tests visibility and records weights and coordinates.

Write $u$ for the state needed by the next step, $b$ for the seven binding arrays,
and $s$ for the scale. The proposed exact reduction requires the following structure.

$$
T_s(u,b)=(F_s(u),B_s(F_s(u))),\qquad
P(u,b)=u,\qquad PT_s=F_sP.
$$

When the fit output and every required decision depend only on $u$, the identity
holds along the full sequence by induction. This is elimination of unobserved state.
It is related to [observability in model reduction](https://web.mat.upc.edu/carles.batlle/model_order_reduction.pdf).
Here the condition follows from the data each operation needs on this path. No linear
dynamics or basis learned from prior fits are assumed.

The probe omits owners, triangles, barycentric coordinates, weights, offsets, support
and kinds from the temporary binding payload, including prior values. Mesh triangles
and source triangles remain intact. It preserves source geometry, contact positions,
frames, vertex origins, face contributors, the original attachment resolution, guide
prediction, kinetic replay, both enclosure audits and shape measurements. The
[material transfer](../../src/anthroforge/application/guide_material_transfer.py)
uses origins, contributors and the edit fingerprint. With unchanged edits it returns
the direct proposal. The full guide still has to pass validation for every pose.

This is limited to the isolated fitting worker. Never persist the reduced guide or
hand it to a consumer of the missing data. Keep the original path for other modes,
older captures, tissue edits and unknown dependencies until separately proven safe.
The probe cannot surface an error confined to constructing a discarded binding,
such as a nonfinite weight. Production use requires making the temporary output
contract explicit, retaining required input and failure checks, and testing a
fallback to full binding when a consumer needs it.

### 2. Restrict contact projection to the active equations

Within one [iterative correction](../../native/attachment_math/kinetic_cuda.cu)
the pair list, start points and prescribed obstacles stay fixed. For pair $p$, let
$V_p$ denote its four vertices and $r_p^k$ its projection status in iteration $k$.
Let $D_k$ include every vertex receiving a correction contribution, even if its
net displacement cancels. Evaluate the full set on iteration zero, then use

$$
A_{k+1}=\{p:r_p^k\ne 0\ \lor\ V_p\cap D_k\ne\varnothing\}.
$$

Outside this set the previous response was zero and every input is identical.
The cached zero remains valid. Recompute every active response with the original
kernel. Preserve the full ordered sum at each vertex, the stopping test, retries
and memory budget. Restart the active set for each solver call, including retries
and local rechecks. No decision crosses a milestone. The prototype accounts for
an extra byte per guide vertex and an eight-byte counter, slightly reducing pair
capacity near the GPU memory limit.

The counter measures full evaluations of the contact projection formula. Pair
discovery, flag tests, memory transfers, kernel launches and ordered sums still
cost time. A reduction in equation count need not produce a proportional time saving.

### 3. Test a low-rank guide approximation separately

For each layer, subtract the immutable captured coordinates from each audited
guide. Use proper orthogonal decomposition (POD) to compute an orthonormal basis
$U_r$ for that layer from the five training scales.
For each held-out displacement $d$, evaluate the best least-squares reconstruction

$$
\widehat d=U_r U_r^\top d.
$$

This uses the actual withheld guide to choose the best coefficients. It is an
optimistic lower bound on RMS error for that basis, independent of how the slider
would predict those coefficients. The reported maximum is the largest error of
that same least-squares reconstruction. Pool vertices across all four layers and
all four held-out scales. The replay is excluded from training and validation.
No approximate guide enters a timed fit.

| Modes per layer | Pooled RMS (mm) | Worst vertex (mm) |
| ---: | ---: | ---: |
| 1 | 0.776474 | 5.278558 |
| 2 | 0.012735 | 1.331041 |
| 3 | 0.005548 | 0.929115 |
| 4 | 0.003573 | 0.770024 |
| 5 | 0.003327 | 0.749432 |

The neutral held-out pose has zero displacement. The largest error with five
modes occurs at 1.4. Small pooled errors can hide a large local discrepancy.
These results reject replacing the direct guide with this basis under an
unchanged-geometry requirement. They do not exclude every possible basis.

### Independent enclosure check

The [shipped auditor](../../native/attachment_math/skeletal_audit.cpp) ran on
the four affected layers at all four held-out poses, with identical triangles,
raw bones and physical volumes. All 16 direct guides reproduced their original
audit reports. Both the three-mode and five-mode reconstructions failed 3 of
16 checks, all at 0.8. These are static checks. They cannot certify the motion
between poses.

| Affected layer in transport order at 0.8 | Direct self-intersection pairs | Three modes | Five modes |
| --- | ---: | ---: | ---: |
| First | 0 | 0 | 0 |
| Second | 0 | 7 | 9 |
| Third | 0 | 2 | 2 |
| Fourth | 0 | 2 | 2 |

At 0.8 the largest five-mode error was only 0.187 mm, yet three layers failed.
The larger 0.749 mm discrepancy at 1.4 passed these endpoint checks. A global
vertex error threshold alone cannot justify omitting contact correction here.

## Checks and limits

- Both combined fits matched all 220 guide steps from the original contact solver
  on this shortcut, including coordinate hashes, peak pair counts and 28 retries.
  The original kernel reproduced all 40 rounding decisions, including 14 rejections.
- For all 40 transported layers the mesh coordinates, connectivity, retained
  arrays, frame, shape metrics and raw and physical audit reports matched the
  five-optimization control. The seven omitted arrays were excluded explicitly.
  Shape diagnostics still counted up to 41 turned faces in a single layer,
  exactly as in the controls.
- All nine direct Final Skin meshes matched the original byte for byte. All ten
  contact calls matched on geometric inputs, output geometry and statistics. Replay error
  stayed at $6.66\times10^{-16}$ m. The held-out rig error remained 0.368298 mm
  RMS and 2.627263 mm maximum. Neither reduction improves the original rig error.
- Compilation has small floating-point variation. Across 81 preview values the
  largest displacement from shipped playback was below $6.4\times10^{-9}$ mm in
  both combined fits. Reopening both saved projects preserved endpoint topology.
  All five saved projects preserved the original six-layer guide definition.
  All 192 associated mesh, attachment and data entries matched byte for byte.
- The guide suite passed 51 tests. The CUDA variant matched all 600 synthetic
  comparisons against the original, including 274 rejections and 148 cases with
  retries. These tests exercise contact. They do not qualify worker publication.

This was a single retained reference from revision `8ceeeb56` on Windows, a
Ryzen 9 7900X3D, 32 GB RAM and an RTX 4080. The original skin's 58 self-intersection
warnings and incomplete contact coverage remain. The first control overlapped
the start of compiling the CUDA probe for a few seconds. The two combined runs
captured guide coordinates for offline analysis. The last control retained
audit buffers. The measurements include that instrumentation.

The probes run in separate processes with a disposable project. They leave the
application unchanged. Resolve the existing C++ runtime linker warning and
qualify cancellation, tight memory, failure propagation and more projects
before integrating either change. Prioritize the fit-specific binding reduction
and benchmark the active equations separately before taking on the CUDA change.
