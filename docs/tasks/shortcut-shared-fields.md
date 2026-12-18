# Can several shortcuts share one set of fields?

18 December 2026 · Right humerus X and Z scale · AnthroForge 0.6.2

**Use a shared response for a fixed anatomical region and reference.** Drive
it with measured motion from the upstream bone surfaces. The
[single-slider model](shortcut-field-rom.md) only takes Z scale. A shared
model can respond to both X and Z and their combinations without knowing
which shortcut changed the geometry. This experiment covers two controls
of one bone. It gives no global error guarantee for arbitrary shortcuts.

## Why sharing requires more than adding two poses

The new X control was exposed on an isolated copy of the same project.
At X = 1.12 and Z = 1, even the least-squares projection of the actual skin
onto the six Z fields left 1.72 mm RMS and 7.38 mm peak error. The old
basis lacks the required motion regardless of the scalar weighting function.

At X = 1.12 and Z = 0.8, adding the individual direct X displacement to the
Z preview produced a 1.96 mm peak skin error. Fitting a quadratic X response
at 0.8, 1 and 1.2 and adding one mixed field from (1.2, 1.5) reduced this
to 0.885 mm. Two of four corrected guide layers still failed the margin
audit with either interpolation. Adding fields after contact can create
self-intersections.

## Shared model

Stack training displacements of the incoming raw and physical obstacle
surfaces of the fourth affected guide layer, in its retained reference
frame, as rows of $D$. Compute a thin SVD $D=U\Sigma V^T$. Q-DEIM selects
six coordinate indices $I$ by column-pivoted QR of $V_6^T$. For any output
with training displacement rows $Y$, store six response fields

$$
B_Y=(V_6^T[:,I])^{-1}\Sigma_6^{-1}U_6^T Y,
\qquad \widehat y=y_0+d_I B_Y .
$$

Here $d_I$ is a row of six displacement components in metres. The same
six measurements drive the skin, all four guide predictions before contact,
and local obstacle positions. Each output has its own response fields.
This is a truncated linear map from actual anatomical motion to geometry.
It does not require linearity in slider values. The existing guide predictor
includes local rotations and scales. Changing contacts add further nonlinearity.

Use the eight non-neutral Z training values and the neutral reference, X at
0.8 and 1.2 with Z neutral, and one joint extreme (1.2, 1.5). The second
model adds the three remaining corners of the X and Z rectangle. Refit the
six coordinates, response fields and local contact neighborhoods. The
neighborhood for each layer includes triangles incident to participants
in observed nonzero contact responses. Search and replay those patches at
each query. Use the full direct solver for every comparison.

The first three test cases used X = 1.12. They informed the choice of six
components. Five new cases at X = 0.88 and 1.06 tested that choice. The
extra corner study revisits these eight cases after observing failures.
The eight cases include three X-only and five combined poses. See the
[per-pose results](evidence/shortcut-shared-fields.json) for details.

| Warm computation after the six inputs are known | Initial model | All corners |
| --- | ---: | ---: |
| Skin median | 0.0303 ms | 0.0308 ms |
| Skin and four uncorrected guide layers median | 1.18 ms | 1.28 ms |
| Skin and locally corrected guides median | 86.9 ms | 94.2 ms |
| Skin and locally corrected guides p95 | 126.1 ms | 136.0 ms |
| Peak skin error | 0.00360 mm | 0.00136 mm |
| Peak guide error before contact | 0.0433 mm | 0.0314 mm |
| Peak guide error after local contact | 0.689 mm | 0.220 mm |
| Layer endpoints passing the shipped guide audit | 29/32 | 31/32 |

These are CPU measurements on the same machine as the single-slider study.
The benchmark cycled the eight poses for 400 skin, 120 uncorrected and 24
locally corrected calls after warmup. The six inputs were read from captured
incoming geometry. Obtaining them live, evaluating the skeleton, global
auditing, accepted publication and drawing are excluded. No predicted or
corrected guide or skin coordinates were used as sensor inputs.

## Failure and recovery

At (1.12, 0.8), layer three in transport order had four intersection pairs
even after adding all corners. Replaying the full contact solver for that
layer with its predicted pre-contact guide and actual obstacles cleared the
intersections in 2.63 s, but changed the peak error to 0.410 mm. Replaying
the same layer with the direct pre-contact target reproduced its vertices
exactly in 2.11 s. Both are individual replay measurements from captured
inputs. Their timing difference is inconclusive.

A passing endpoint audit cannot certify fidelity or the path. For a preview,
share regional fields across controls and keep contact local where tested.
Keep full prediction, correction and validation for accepted work. A new
direction or combination can be invisible at all six sample coordinates.
Independent checks on additional incoming coordinates and expansion of the
basis when they fail are promising next steps. This experiment implements
no automatic detection of out-of-domain motion.

## Bone fitting

The field models output coordinates. The existing
[bone fitter](../../src/anthroforge/application/skin_fit_evaluation.py)
can consume them in a separate experiment. Regenerate the nine Z target
meshes with the same grid and training mask and run the four-bone compiler.
Only the original single-control Z models were used for this test.

| Input to fitter | Compile and generate targets | Peak versus 14 direct skins | Peak versus original rig playback |
| --- | ---: | ---: | ---: |
| Five-field Z preview | 2.09 s | 2.996 mm | 0.000121 mm |
| Six-field Z preview | 2.26 s | 2.996 mm | 1.825 mm |

Both produced weights for 8,798 vertices, four bases and nine keys with four
transform channels per key. Reloading the arrays reproduced the measurements.
Almost identical target positions can still lead to different fitted
animations. The cause of the second rig's difference was not isolated.
The times exclude field preparation. The direct targets used for evaluation
remain independent. No rig was published to the user's document. A reusable
multi-control rig would need separate fitting and combination tests.
