# Constrained field and rest volume experiments

## Using pins

For a Direct Membrane Tissue, choose **Shape → Inflation → Constrained field**.
Click inside the membrane to add a numbered pin. Pick a pin in the inspector to
edit **Lift (%)** and **Spread (mm)**. In the Field pins toolbar use Move to drag
a pin, or Remove to delete it. Finish editing to see the tissue. The inspector
can still adjust or remove a pin. Hide the enclosing guide if it covers the tissue.
Manual evaluation retains the last accepted geometry until Recalculate.

All six baseline choices support the field. Each enabled side has its own pins.
A new pin starts at +25% and 12 mm. Negative lift makes a depression. A lift
of −75% leaves a quarter of the local height above minimum at peak influence.
The spread is a screening length along the surface, with a smooth tail. This
is a soft adjustment. A pin does not prescribe an absolute depth at a point.

## What changed

Earlier rest evaluation smoothed a baseline and applied signed thickness paint.
Paint has a finite brush radius and the last stroke wins. It cannot express an
editable relative change that follows the baseline. The [new modifier](../../../src/anthroforge/application/membrane_pins.py)
acts once after smoothing and before paint. Each pin stores a guide landmark,
a stable ID, lift and spread. No pin stores a tessellation index. Reproject the
resolved hit onto the material sheet and use its barycentric weights as a point
load. Reject a missed sheet or a pin with no interior support. Moving or removing
a pin is one ordinary undoable tissue edit. The side copy operation copies
inflation and smoothing while retaining the destination's paint and pins.

For lumped mass M and stiffness K, form a positive diffusion stencil K+ by
setting negative cotangent edge conductances to zero and rebuilding the diagonal.
This applies only to the [pin solver](../../../src/anthroforge/native/membrane_pins.py).
The unmodified cotangent stencil produced weak opposite-sign responses on the
serratus sheet (minimum normalized response −0.000375 for a 12 mm spread).
The adjustment trades some directional accuracy on obtuse triangles for a
one-sign response. The standard mesh operator background is in the
[libigl tutorial](https://libigl.github.io/tutorial/).

For each pin with spread s in metres, restrict A = M + s² K+ to interior
vertices, solve A u = b and A g = M u, then extend g by zero on every rim.
Reuse one factorization per spread per side. Check residuals and cancellation
between solves. Normalize g by its positive maximum. This bounds each pin's
influence on irregular triangles, where the peak may be offset from the hit.
The strip demonstration used one grid vertex and divided by its response there.

With smoothed height h, minimum m and lift fractions pᵢ, use

    corrected = h + (h − m) max(−1, Σ pᵢ gᵢ / max(gᵢ))

Overlaps add before the floor. Equal opposing pins cancel. Positive lift can
exceed the nominal baseline depth. Neither total volume nor bone clearance is
guaranteed. Ordinary paint and the existing minimum follow, then the separate
side A INFLATION field. Sides without pins skip the solver. The shared shell topology,
FLOW indexing, guide witnesses, mirror remapping and material snapshots remain
in the existing pipeline. Authored and accepted pinned records use
`layered_vcp_4`. Earlier readers reject that kind instead of dropping pins.
Unpinned records continue to use `layered_vcp_3`.

### Sampling check

On a 120 mm square with a centred 12 mm pin, the normalized response 12 mm
from the centre was 0.563, 0.584 and 0.595 at grid resolutions 21, 41 and 81
per side. At 24 mm it was 0.258, 0.270 and 0.275. The differences decreased
with refinement. These observations do not guarantee invariance on irregular
or very coarse sheets.

### Validation scope

[Pin tests](../../../tests/test_membrane_pins.py) cover all four baselines, both sides,
paint ordering, mixed edits, invalid input, undo, pending materials, preview,
retention, cancellation and refinement. [Editor tests](../../../tests/test_membrane_picking.py)
exercise the same numbered handles used by the viewport. In the Windows desktop
app, a mouse-driven strip check added two pins, switched pins, adjusted lift and
spread, moved and removed pins, and checked the isolated rest surface. The saved
+65%, 25 mm pin reopened with those values. The earlier main reader at
`7dc493c1` rejected the same archive with an unsupported VCP format message.

An additional 13 tests in the older material-state, preset and preview suites
failed on main and on the branch before reaching the inflation assertions. Their
box fixture failed to produce a current guide. Forcing the fixture's bounded
guide builder reached a retired curve-to-surface command. The Direct Membrane
coverage above uses current authoring operations. No production validation was
relaxed to accommodate the older fixture.

## Serratus control

Used an isolated copy of the supplied serratus project with a Direct Membrane
Tissue. The measured sheet has 1,898 vertices including 711 rim vertices.
Use Screened Poisson with a 3 mm amount, 0.1 mm minimum, 9 mm screen length,
unit power and one active side. The original maximum was 2.9903 mm.
One −75% pin with 12 mm spread at that maximum gave 0.8226 mm at the hit.
282 vertices changed by more than 0.1 mm. Minimum stayed 0.1 mm. No vertex
increased. Rest and final checks found no degeneracies or transverse crossings.
The next displacement checkpoint rebuilt and was current, including the mirrored
contribution. Later checkpoints and terminal skin were outside this check.

## Lobe and spoke comparison

Run [the read-only probe](../../../tools/vcp_rest_probes.py) with the project's
Python environment and native runtime, with `src` on PYTHONPATH. Supply a current
Direct Membrane base and guide. The probe synthesizes the above control on that
base independently of stored pin, paint or inflation settings.

    python tools/vcp_rest_probes.py <project.anthroforgex> [--target <tissue-id>]

For the separate downstream test, a temporary harness substituted each candidate
shell during rest assembly on disposable copies. A neutral pin triggered evaluation.
The harness checked that the published rest vertices matched the candidate exactly
and rebuilt the displacement guide. The mirror had 1,900 base vertices. Reusing
the 1,898-vertex source mesh on that side failed material-domain validation.
Recomputing the candidate on each side's own prepared sheet retained correspondence.

### Two lobes

Choose high control vertices near 28% and 72% along the longest principal axis.
Their separation by shortest mesh edge path was 106.21 mm. Use relative Gaussian
weights 1 and 0.8. The surface variant multiplies height above minimum by the
normalized sum of the two kernels using mesh edge distances. It preserves the
footprint. The 3D experiment places each Gaussian centre 1.5 mm along its local
normal with axial standard deviation 1.5 mm and the listed tangential deviation.
Sample the summed density at threshold exp(−0.5) every 0.1 mm over ±40 mm on each
normal. A detached run misses the supporting point at zero.

| Spread | Surface peak | Surface crossings | Empty columns in 3D | One detached run | Multiple runs | Occupied rim columns |
|---|---:|---:|---:|---:|---:|---:|
| 37.17 mm | 2.959 mm | 0 | 1,614 | 273 | 0 | 4 |
| 58.42 mm | 2.990 mm | 0 | 1,197 | 670 | 1 | 75 |

The narrower surface blend also passed rest and final inspection and the
displacement rebuild. Neither 3D sample touched the scan limits. A sampled
column can miss sub-step features. These are two choices of shape and threshold,
not a general impossibility result. This probe does not extract an isosurface.

**Decision.** Use the fixed footprint with optional direction branches. The
implemented level section below follows the strip study and preserves the
user's outline. The probe uses
automatic centres only for reproducibility. An unrestricted implicit shape would
need a new decision about detached volumes, gaps and multiple occupied intervals.
[Gourmel et al.](https://webhome.cs.uvic.ca/~blob/publications/TOG_gradient-blend-final.pdf)
describe ways of limiting unwanted blending.

### Medial spokes

Split total normal height h by fraction f on the backing side. With t the
normalized tangent projection of the principal axis, set d = h (n + tan(θ) t).
The two surfaces are X + (1 − f) d and X − f d. Tilt preserves projected
height, increasing actual spoke length. This is a controlled shear experiment.
Independent medial directions as in [Pizer et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC3697155/)
would require additional correspondence and fold checks.

| Backing fraction | 0° | +23° | −23° |
|---|---:|---:|---:|
| 0% | 0 | 0 | 0 |
| 10% | 949 | 954 | 964 |
| 38% | 1,265 | 1,275 | 1,264 |
| 50% | 1,317 | 1,311 | 1,329 |

Counts are transverse triangle crossing findings with right ribs 2–7. The
4,096-finding cap was never reached. No self-crossings or degenerate faces
were reported. Zero findings does not exclude contact, containment or folds.
These counts measure neither penetration depth nor the number of distinct
contact regions. The one-sided +23° candidate also passed rest and final
checks and the displacement rebuild.

**Decision.** Crossing counts are inspection results. The models allow the
requested split and tilt, including inward placement. The initial experiment
above established the consequences on one sheet. It does not impose a clearance
test, a different default, or an automatic reduction in depth.

## Production model checks

Both models are Direct Membrane choices in **Shape → Inflation**. The four
earlier choices remain available. Constrained Field is a modifier on all six.
The [height laws](../../../src/anthroforge/application/membrane_strategies.py)
feed the same smoothing, pin, paint, field and publication operations. The
[placement operation](../../../src/anthroforge/application/membrane_placement.py)
uses the existing paired material samples and native shell template.

### Shape controls

With no arrows, the [profile kernels](../../../src/anthroforge/native/membrane_profiles.py)
derive the principal axis from the area moments of the material triangles. A
locally refined patch therefore gets no extra weight from its vertex count.
The first well-separated outer landmark orients the axis, including within a
tied principal space. Project onto that axis and map the extrema to u = 0 and 1.
A change in outline can change the automatic axis. Draw a direction for more
control. Both models use E = √(x(2−x)), with x the distance to the closest rim
divided by Rim width and limited to one.

**Implicit Lobes** follows the [strip level section](pipeline.md#the-six-strip-experiments).
For separation d, set c = (1−d)/2 and g(u) = exp(−3.25 ((u−c)/c)²).
Let ρ(u) = g(u) + balance × g(1−u) and q(u) = log(ρ(u) / ((1−u)ρ(0) + uρ(1))).
The factor is (E √max(0, q/peak)) raised to Profile power. Estimate peak on
2,049 uniform stations plus both centres. Bound the result to the unit interval.
This keeps the reference shape independent of which stations the mesh samples.
Separation 0 merges the peaks. The default is 0.44 with a second weight of 0.8.
With arrows, the same progress field as Beta supplies u along every branch.
The lobe envelope varies thickness over the fixed material sheet. It leaves the
outline intact and cannot generate detached components or overhangs.

**Medial Spokes** uses ([4u(1−u)]^0.55 E) raised to Profile power. When arrows
exist, the chord from the first arrow's root to its farthest node orients the
axis. Reversing it reverses the lean. The transverse unit tangent t follows the
cross product of the local normal and the length axis, with handedness from
the ordered outline. The script reports a degenerate axis instead of using an
unrelated direction.

For side i, its fully edited perpendicular height hᵢ produces vector
dᵢ = hᵢ (n + tan(θᵢ) t). Fraction sᵢ goes to the opposite panel. Ordinary
models have θᵢ = sᵢ = 0. From the base sample X, place

    front = X + (1 − sA) dA + sB dB
    back  = X − sA dA − (1 − sB) dB

Disabling the second side sets dB to zero. A split on A still moves the back
panel. The projected thickness is hA + hB regardless of split or tilt. The
actual segment can be longer. The starting split is 0.38 with tilt 23°.
The inspector displays degrees and the API uses radians. The earlier probe
leaned along the length axis. The shipped control leans across it as in the
strip. Each side has its own angle. This construction makes no volume or
collision guarantee.

### Verification on the supplied geometry

On isolated copies of the same 1,898-vertex serratus sheet, start each model
at 3 mm depth and 0.1 mm minimum with no arrows. Add a −35% field pin with
12 mm spread at the original Poisson maximum. Both saved projects reopened
with their model, pin and rest positions intact. Rest and final results were
ready. The next displacement checkpoint rebuilt successfully for each model.

| Measurement | Implicit Lobes | Medial Spokes |
|---|---:|---:|
| Peak normal depth before pin | 3.000 mm | 3.000 mm |
| Longest segment before pin | 3.000 mm | 3.259 mm |
| Peak normal depth after pin | 3.000 mm | 2.992 mm |
| Rest and final crossing findings per stage | 0 | 512, report limit reached |

The [profile tests](../../../tests/test_membrane_profiles.py) exercise analytic
values, reflections, parameter ranges, split endpoints, arrow reversal, mixed
sides, preview, undo and saving. In the Windows desktop, both choices were
selected and edited on the same strip. Opposite tilt signs changed the visible
lean. These results cover a static rest construction. No terminal skin or
dynamic simulation was qualified.
