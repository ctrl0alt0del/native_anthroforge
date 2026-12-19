# Replaying support edits on the supplied geometry

[Structure equations](entities.md) · [Reconciliation](reconciliation.md) · [Earlier gap survey](evidence.md) · [Study overview](README.md)

**The distinction that matters is whether the lower surface stays attached.**
An attached height field can follow an edited guide in one pass. A separate
structure can come into contact with different vertices, even when every
vertex and triangle retains its ID. The tests below use both interpretations
of exactly the same three lower meshes. They answer different design questions.

## What reached the next Membrane?

I evaluated a lower contribution on the complete saved guide. I then moved
each sample of the upper footprint with its original guide triangle. This
uses two actual checkpoints and three fitted footprints from the
[56-group example](evidence.md#coverage-audit). No project state was changed.

| Lower → upper, right side | Valid upper samples | Mean initial gap | Mean gap remaining | Mean past entry | Mean absolute error with 15% more height |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vastus intermedius → rectus femoris | 711 / 770 | 11.785 | 1.610 | 0.004 | 2.691 |
| Gluteus minimus → gluteus medius | 679 / 803 | 5.305 | 0.992 | 0.013 | 1.384 |
| External intercostals → serratus anterior | 1,441 / 1,916 | 1.135 | 0.927 | 0.002 | 0.913 |

All errors are area-weighted distances in **mm**. The middle two columns
use the original height. Add them for the corresponding mean absolute error.
The last column deliberately enlarges only the lower layer while holding
the reference anatomy fixed. It tests sensitivity to a size control.

For example, increasing the vastus intermedius peak from 25.417 to 29.230 mm
reduces the remaining gap to 1.385 mm but raises the overshoot to 1.306 mm.
The mean absolute error increases from 1.614 to 2.691 mm. Optimizing only
the remaining gap would reward a worse fit. For serratus, even the supplied
intercostal geometry only resolves about 0.21 mm of the initial mean gap.
This gives little reason to model every intervening structure by default.

**How the metric works.** For original upper sample j find the closest point
on its original guide, require a distance at most $10^{-6}$ mm and save its
face weights $B_{ji}$. For each valid line through the upper mesh use the
[prior first forward interval rule](evidence.md#which-structures-occupy-a-measured-gap)
to get entry distance $g_j$. Include zero gaps. Keep the original unit ray
$n_j$ and normalized area weight $a_j$ fixed. For lower guide proposal
$\widehat G$ and input G, compute

$$h_j=n_j\cdot\sum_i B_{ji}(\widehat G_i-G_i),\qquad
R=\sum_j a_j\max(g_j-h_j,0),\qquad
E=\sum_j a_j\max(h_j-g_j,0).$$

R is remaining separation and E is advance past the reference entry.
$R+E=\sum_j a_j|g_j-h_j|$. This is a projected placement diagnostic over the
same valid samples. It excludes unsupported upper rays and ignores tangential
displacement. It does not measure complete surface error, muscle thickness,
volume overlap or success of a final reinflation. Blank upper columns indicate
an edit without a matching fixed target. The moving upper samples should
acquire fresh normals when evaluating their own VCP.

## One construction, two meanings

At construction, read the lower STL and weld identical positions. Build a
[libigl AABB tree](https://libigl.github.io/dox/classigl_1_1AABB.html).
For guide vertices inside its bounding box cast along the outward guide
normal. For an oriented closed solid starting around the vertex, forward
crossings alternate, start with an exit and have odd count. Save the first
exit as a face and weights. Exclude vertices starting outside, even if a
distant interval exists. This intentionally limits the reconstruction to
the part that can be raised from the existing guide.

Flag grazing, near-coincident, near-origin and inconsistent crossings.
The reference uses absolute incidence above $10^{-6}$, depths at least
$10^{-5}$ mm and separation at least $10^{-4}$ mm. These are experimental
thresholds for these inputs. All 21 fresh casts in the comparison had zero
flagged rows. This is a local ray test, with no proof that a supplied mesh is
globally watertight or that every first exit is anatomically appropriate.

### Attached thickness

[Calculation](replay/attached.py) · [15 measured results](replay/attached.csv)

Given the captured exit $y_i$, set $t_i=(y_i-G_i)\cdot n_i$,
$A=\max_i t_i$ and $S_i=t_i/A$. Save the affected vertex IDs, A and S.
For current guide $G'$ and size multiplier m, propose

$$\widehat G_i=G_i'+m A S_i n_i'.$$

Uncovered vertices copy $G_i'$. Recompute normals from the current input.
No further donor query is needed. This commits to a fixed footprint and
an intrinsic sampled profile. It requires the material domain to survive.
It does not establish a beta fit or demonstrate a new production VCP type.

The three rest fields used 426, 184 and 727 rows respectively. The test used
rest, a 1.15 size multiplier, widening, twisting and return to rest.
Thickness stayed fixed in mm during widening and twisting. All 15 endpoint
screens passed. Return reproduced the initial metrics. Whether those edited
heights suit the intended animal requires a separate reference or author review.

### Independent obstacle

[Fixed association](replay/body.py) · [21 results](replay/fixed.csv) · [Reconciliation with contact queries](replay/recover.py) · [21 results](replay/adaptive.csv)

Keep the lower geometry independent and ask for the current outward exit.
Compare blindly moving the old triangle hits with the [query appropriate to
the edit](reconciliation.md#independent-closed-support). The control rebuilds
the tree and casts again on the current mesh. Measure differences between
**vectors** on the union of active guide rows, using zero for a missing row.
Tangential slip is the magnitude of the component perpendicular to the ray.

| Lower mesh | Original rows | Gained / lost after 2 mm slide | Current rows | Worst fixed error, slide | Worst fixed error, widening | Worst fixed error, twist |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Vastus intermedius | 426 | 21 / 25 | 422 | 18.144 | 2.998 | 0.567 |
| Gluteus minimus | 184 | 3 / 12 | 175 | 18.402 | 2.153 | 0.223 |
| External intercostals | 727 | 549 / 513 | 763 | 3.765 | 0.174 | 0.089 |

All errors are in mm. A 2 mm change can lose a row with a much longer
outward exit. The selected contribution can therefore change by more than
the translation. That discontinuity is a limitation of this contact rule.
All three stale slide proposals had an inward component and were rejected.
Widening kept the same active IDs and passed the endpoint screens, yet
the old hit positions missed the new rays. Checking only for intersections
would have missed that error.

The adaptive route chose the old binding for common translations and
uniform scaling, transformed the rays into the saved tree for widening
and relative sliding, and rebuilt the tree for nonlinear deformation.
Every adaptive result had the same active IDs as the fresh query and
zero maximum difference rounded to seven decimal places. All 21 passed
the endpoint screen. Both paths share the ray classifier. The nonlinear
path repeats the full calculation, so its agreement is a consistency check.
The tests do not establish continuous motion, a universal contact rule
or readiness for publication by the application.

## What did the individual operations cost?

These are observed milliseconds on an AMD Ryzen 9 7900X3D with Python 3.12.12,
NumPy 1.26.4 and libigl 2.6.3. Values below use the rest case unless an edit
is named. Each measurement is local to one operation on in-memory inputs.

| Operation, ms | Vastus intermedius | Gluteus minimus | External intercostals |
| --- | ---: | ---: | ---: |
| Capture a fresh index and query | 69.29 | 64.95 | 987.50 |
| Evaluate attached heights and vectors | 0.011 | 0.008 | 0.014 |
| Compose that field into a full guide copy | 0.254 | 0.238 | 0.078 |
| Screen that full candidate | 99.38 | 99.54 | 41.06 |
| Gather old face positions into independent displacements | 0.050 | 0.035 | 0.065 |
| Resolve a slide by querying the stored tree | 8.38 | 4.42 | 19.71 |
| Resolve a twist by indexing the current mesh | 64.90 | 63.93 | 976.68 |

- Attached field, composition and screen timings are medians of 31, 11 and
  three calls respectively. The input normals are ready before timing.
- The fixed comparison uses three fresh captures, 31 gathers and one
  proposal with a screen. Early failures skip the rest of that check.
- The adaptive comparison times five calls including dispatch and the
  selected association operation. Reusing a binding returns it directly.
  Gathering the resulting field, independent reference calculation and
  acceptance checks are outside that measurement.
- Input deformation, loading, normals, upper measurements, graph scheduling,
  production corrections and downstream updates are outside these timings.
  Each guide screen checks finite coordinates, collapse, face turns and
  nonlocal endpoint intersections. It cannot establish complete enclosure,
  continuous collision freedom or valid anatomy between vertices.

**Design consequence.** Prefer a material field when that is the intended
physical relationship. A changing obstacle can make a query much more costly.
The full endpoint screen also costs far more than the attached field.
Neither is an estimate of *incremental* application latency. Measure the
accepted edit with and without the support under [C1–C4](../../tasks/guide-support-criteria.md)
before setting a budget or accepting a new evaluator.

## Reproduce the calculations

The inputs below are the supplied local data, in mm except for the original
graph rest array in metres. The graph reader converts once. No downloaded
anatomy, project edits or output meshes are involved. The scripts emit
tables or JSON on standard output. Timings vary between runs.

| Guide | Vertices / faces | Lower STL → upper STL | Fitted upper |
| --- | ---: | --- | --- |
| g4 | 56,594 / 113,184 | FMA38934 → FMA38928 | 38-0 |
| g4 | 56,594 / 113,184 | FMA22332 → FMA22330 | 36-0 |
| g1, before the scapula | 21,733 / 43,462 | FMA9756 → FMA13398 | 02-0 |

Guide files are in `membranes-56`, footprints in `membranes-56/fitted`
and STLs in `surface-muscles/stl`. For scale, widen and twist the pivot is
the mean of the welded lower vertices. Common move translates both inputs
by $(2,-1,3)$ mm. Common scale is 1.05. Widen multiplies x by 1.08 and,
for g1, y by 1.04. Slide moves only the lower mesh by $(2,0,0)$ mm.
Twist rotates both around z by 0.04 degrees per mm of local z. These are
controlled numerical perturbations. Every case starts from the original
capture, including return. The replay does not simulate the application
undo stack or accumulated edits.

The [other three measured cases](replay/cases.json) use the supplied ribs,
lumbar endplates and Intestinal-envelope graph. Their selections, edits and
coordinate calculations are given [with the equations](entities.md).
The [unit cases](replay/test_reconcile.py) also exercise cancellation by
revision, changed domains, cleared rows, competing peers, stacked layers,
reversed rails, a blocked passage and self-intersection.

```powershell
$root = "E:/development/bodyparts3d"
$replay = "docs/research/guide_support/replay"
.venv/Scripts/python.exe -B "$replay/test_reconcile.py"
.venv/Scripts/python.exe -B "$replay/anatomy_cases.py" $root
.venv/Scripts/python.exe -B "$replay/attached.py" $root
.venv/Scripts/python.exe -B "$replay/body.py" $root
.venv/Scripts/python.exe -B "$replay/recover.py" $root
```

Geometry-derived measurements credit BodyParts3D, © Database Center for
Life Science, under the [supplied archive license](https://creativecommons.org/licenses/by-sa/2.1/jp/).
The calculations and tables are adaptations. No source mesh is redistributed.
