# From a membrane to a finished rest shape

[Overview](README.md) · [Derivations](geometry.md) · [Evidence](experiment.md) · [Stylization](stylization.md)

**17 December 2026 · design study.** Model one specified resting posture. The goal is an
editable occupied volume with an identifiable deep surface, a superficial surface and a
predictable effect on the enclosing skin. Activation, contraction, flexion, motion, pressure
simulation and force prediction are outside the study.

## Read the result at three stages

| Inspect | Question | First place to edit |
|---|---|---|
| Inflated rest | Is the isolated tissue in the right place with the right shape on both sides? | Support, footprint, direction, distribution, local relief. |
| Finished tissue | Did a constraint, relaxation or eligible crop move or remove that shape? | Intrinsic processing, retained region and accepted provenance. |
| Final skin | Does the visible envelope show the intended planes and separations? | Coverage, regional fit, bridging and protected details. |

The **base** determines where the mass can sit. An **inflation law** allocates thickness
or constructs a volume. **Modifiers** change the distribution or constrain that construction.
A **skin edit** controls what the enclosing surface reveals. Several operations can be
solved together. A linear chain of six inflation models followed by another round of inflation
would count the same mass more than once.

The words *current*, *experiment* and *proposal* below distinguish the 0.6.2 code path,
reproducible observations and candidate behaviour. The [first release design](../../architecture_vcp_inflation.md)
replaces both Direct Membrane modes with Edge Band, Beta, Superellipse and Screened
Poisson. Its production formulas specify the amplitude and boundary rules separately
from the normalized examples below.

## Current path and preserved contracts

Reviewed the research branch based on 0.6.2 and local main `7a65ea9f`. The relevant direct
evaluator, tissue evaluation, relaxation and phase definitions agree at these revisions.
For other source types see the [existing capability table](README.md) and
[policy](../../../src/anthroforge/core/tissue_policy.py).

1. **Support.** Resolve the authored sheet on the chosen guide checkpoint. Preserve its
   connected outline, holes, direction arrows, orientation and clearance. Work in millimetres
   for the examples. Convert to the evaluator's metres at the boundary. Check the deep
   interface before adjusting depth. An 8 mm thick tissue occupying [12,20] mm above
   a guide differs from a shell occupying [0,20] mm by 12 mm of unwanted fill.
2. **Inflated rest.** [Direct Membrane](../../../src/anthroforge/application/membrane_inflation.py)
   evaluates enabled sides independently using [boundary weights](../../../native/src/tissue_shape_fields.cpp)
   and a [normal shell](../../../native/src/tissue_normal_shell.cpp). With base B and oriented
   normal n, outer points are B + a n and opposite points B − b n. The ordinary two-sided
   thickness is a + b. A split between them cannot create a completely detached interval.
3. **Height processing.** The code smooths each baseline, adds resolved signed strokes
   and applies the side minimum. A disabled side returns zero from this step. A separate
   optional INFLATION field then contributes to side A, scaled by its amount. The ordering
   matters when reproducing a stored project. Inspect actual final offsets, including that field.
4. **Intrinsic tissue.** [Phase evaluation](../../../src/anthroforge/application/tissue_evaluation.py)
   consumes accepted inflated rest. When constraints or a relaxation mode require it,
   [relaxation](../../../src/anthroforge/application/tissue_relaxation.py) resolves goals
   and sources on the uncropped mesh. An enabled retained crop uses the selected reference,
   base and evaluated positions. Only eligible grid modes admit a material crop. Direct
   Membrane does not. Surface finalization follows. A viewport cut is a display tool.
5. **Finished tissue.** Final carries accepted intrinsic geometry forward. The
   [layer decision](../../tasks/layer-n-guides-refinement/grilling.md) retired pairwise
   stacking. The [active graph](../../../src/anthroforge/core/tissue_dependencies.py)
   has no stack plan. Give an overlying tissue a later support checkpoint.
6. **Guide and skin.** Shared contributors on one support read that checkpoint. Their
   accepted displacement feeds downstream construction. Final Skin uses the terminal guide.
   In the [skin workflow](../../skin_workflow.md), Finished is the default tissue choice for
   a new deformation reference. Inflated rest takes the earlier uncropped shape. Existing
   references keep their captured choice until rebuilt. Topology budgets and FLOW control
   construction. The [AVBD controls](../../../src/anthroforge/core/enclosure_parameters.py)
   affect the enclosure. None specifies local artistic groove visibility.

For an ordinary open sheet let D be the shortest mesh-edge distance to the rim, w = S(D/max D)
and S(x) = 3x² − 2x³ on [0,1]. Let m denote minimum thickness and p positive Profile power.

```text
Normal         base = m + (amount − m) w^p
Longitudinal   base = interpolate(depths, u) w^p
side height    max(m, bounded_smooth(base) + correction)
```

Longitudinal requires valid directions and linearly interpolates four depths at 0, ⅓, ⅔, 1.
All tips on a side share the profile. The minimum is an additive baseline in Normal and a
lower clamp in Longitudinal. The [direction and averaging implementation](../../../src/anthroforge/application/membrane_field.py)
operates on the prepared material. A correction stroke uses distance along connected edges,
a linear falloff within its radius and the latest covering stroke, including erase. Preserve
this behaviour for existing strokes. Changing p at fixed amount also changes volume.
At w = 0.5, p = 0.5, 1 and 2 give 70.7%, 50% and 25% of the variable range.

## Choose the base model by the missing freedom

| Family | Natural controls and use | Failure or trade-off |
|---|---|---|
| Existing Normal or Longitudinal | Direct sheet with one rim law and optional four-station amplitude. First baseline for a supported mass. | A large lobe can suppress a thin branch under global distance normalization. |
| Beta or editable stations | Peak position, concentration, end depths, plateau length and individual branch shares. Straps, tapered bellies and wedges. | One beta lobe cannot express two peaks. A zero endpoint is wrong for a finite attachment. |
| Backed superellipse | Cross-section exponent, half-widths, lateral apex and depth. Rounded, broad or angular sections. Can combine with the preceding longitudinal laws. | Requires coherent crosscuts. A broad flat top still needs placement and an edge rule. |
| Torsion or screened Poisson | Solve a scalar field on the real footprint with appropriate boundary values. Useful for fans, holes and irregular sheets. | Depth still depends on local width. A smooth solution can attenuate a deliberately narrow arm. |
| Constrained field | Fit stations, markers or a distributed residual with smoothness and bounds. Can correct a simpler law or define the whole field. | A point adjustment needs an influence scale. A dense fit may cost many controls and overfit. |
| Medial surface and spokes | Separate top and bottom radii and directions from a skeletal sheet. Useful for unequal sides and slanted bulk. | Direction crossings, folds and correspondence require explicit checks. |
| Implicit lobes or multi-region volumes | Combine compact fields or solve labelled ownership for complex overlaps. Useful for branching or changing topology. | Blending can fill clefts and change volume. Remeshing can lose identity. Labels need explicit voids. |

Other starting points remain useful. A point can define an ellipsoid with volume 4πabc/3.
A Fiber can sweep width, depth and twist along a path. Existing grid modes require their
own material coordinates. [Detailed geometry](geometry.md) covers other lofts, templates,
partitions, learned occupancy, elastic fitting, references and curvature corrections.
[Other tissues](anatomy.md) need different boundary conditions. Use finite-ended sections
for a tendon, a bounded thickness or an interface for fascia, a regional layer for fat,
a supported cushion for a pad, and an articular margin for cartilage. Account for dermis
and superficial bulk once. A fold with separated occupied runs calls for another chart
or representation.

## The six strip experiments

**Experiment.** One 160 × 52 mm planar reference rectangle, 96 × 36 cells, 97 × 37 samples.
Compare equal **peak vertical thickness** and equal **integrated volume** separately.
The rectangle is shared. The implicit example narrows its occupied width, and the tilted
example shears its upper and lower points. Neither is a fixed projected outline comparison.
These examples test controls, independently of any fit to a person or a final skin.

Take u = i/96, v = 2j/36 − 1, x = 160u, E(v) = √(1 − v²), F(u) = 4u(1 − u).
T = gain × f is total vertical thickness. All examples pin the outer sample rim to zero.
Width factor W = 1 except in the last case. Before any tilt, y = 26 W v in mm.

| Display name | Raw shape f and initial controls | What the control changes |
|---|---|---|
| Beta profile | u^(τm) (1−u)^(τ(1−m)) E, m = 0.34, τ = 4 | m moves the belly, τ concentrates it. This multiplies height. It represents an area profile only for fixed section shape and width. |
| Superellipse | F^0.7 (1−t^n)^(1/n), n = 3.8, ridge r = 0.25. Use t = (r−v)/(1+r) on the left and (v−r)/(1−r) on the right. | Increasing n broadens the face. Moving r redistributes left and right widths. With constant n the continuous integral across v stays fixed. |
| Screened Poisson | Solve (I − ℓ²Δ)q = 1 on the interior with q = 0 on the rim, ℓ = 9 mm. f = max(q,0)^0.5. | Shorter lengths give a wider plateau relative to a fixed strip. The height exponent modifies the flanks. |
| Pinned field | Let G = (I − ℓ²Δ)^−2 δₖ with ℓ = 12 mm. f = F E max(0, 1 − 0.75 G/Gₖ). Pin k is the nearest grid node to 56% along and 58% across. | Two successive screened solves spread a relative depression. A positive coefficient raises it. The pin acts before global gain, so its absolute height can change. |
| Medial spokes | f = F^0.55 E. Set top z = 0.62T and bottom z = −0.38T, then y ← y + z tan(23°). | The split moves material below the strip. Constant shear preserves volume, and the oblique segment is longer than T. This example has parallel directions. |
| Implicit lobes | Two axial Gaussian bumps with centre spacing 0.44 and second weight 0.80. Use the width law below and f = W E. | Lobe separation and balance change occupied width and height together. This analytic level section cannot demonstrate general 3D branching or an overhang. |

For the last example, c = (1 − spacing)/2, b(u) = exp(−3.25 ((u−c)/c)²),
ρ(u) = b(u) + 0.80 b(1−u), and q(u) = log[ρ(u)/((1−u)ρ(0)+uρ(1))].
Then W = √max(0, q/max q). This endpoint compensation gives a vanishing rim at both ends.

### Measured outputs from the initial settings

| Model | Volume at 24 mm peak, cm³ | Midpoint area at that peak, mm² | Peak at 82 cm³, mm | Midpoint area at that volume, mm² |
|---|---:|---:|---:|---:|
| Beta | 79.580 | 791.96 | 24.730 | 816.04 |
| Superellipse | 132.579 | 1134.27 | 14.844 | 701.55 |
| Screened Poisson | 155.765 | 1036.49 | 12.634 | 545.64 |
| Pinned field | 106.320 | 800.60 | 18.510 | 617.47 |
| Medial spokes | 120.160 | 975.38 | 16.378 | 665.62 |
| Implicit lobes | 112.701 | 571.05 | 17.462 | 415.49 |

**Reproduction.** The values above come from the initial comparison equations evaluated
on the stated grid. Use the five-point Laplacian with physical spacing, a unit nodal impulse
for the pin and round its two indices independently. Let Δx = 160/96, Δy = 52/36 and
sᵢ = Σⱼ fᵢⱼ over interior transverse samples. With zero rim, compute

```text
raw cm³ = Δx Δy / 6000 × Σᵢ [sᵢ(2Wᵢ + Wᵢ₊₁) + sᵢ₊₁(Wᵢ + 2Wᵢ₊₁)]
gain    = 24 / max(f)       or       82 / raw cm³
areaᵢ   = gain Δy Wᵢ sᵢ       in mm², midpoint i = 48
```

This integrates the product of linearly interpolated width and transverse sum. At the
same peak, the screened example occupies almost twice the volume of the beta example.
At fixed volume it needs about half the peak. Parameter choices differ across examples.
This comparison cannot rank accuracy. The [five-footprint experiment](experiment.md)
tested conditional thickness with different variants. Fitting the existing exponent
improved the four-station baseline on all five cases at both holdout sizes. Screened
Poisson did not win consistently. A local residual helped with extra information.

## Proposed processing of the inflated rest shape

The following is a design sequence for new work. Preserve the current path above for
unchanged inputs. Every optional step needs an identity setting. A user should be able
to inspect the result before and after each shape-changing stage.

### 1. Assign the support and distribute mass

Mark free edges, finite attachments, continuation cuts, holes, shared stems and intended
clefts. Choose the direction of growth and the allowed sides. A support gap, a missing lobe
and a thickness error need different edits. Compare both interfaces in section. Resolve
the support first if a normal ray includes an unwanted bridge to the guide.

For a strip choose peak or area stations and a section. If a target area is given, divide
it by the integral of the **current** unit-height section including width. A change in width,
shape or aspect otherwise changes amount unintentionally. For a fan normalize branch
weights only among compatible regions. Give one owner to the shared stem. Preserve an
explicit cleft and test that editing a wide branch leaves a distant narrow one unchanged.

### 2. Set the edge and plane profile

Use a physical roll-off width b along the rim when global normalization fails.
A taper can use w = S(clamp(D/b,0,1))^p and interpolate between the prescribed edge
height and interior height. A narrow b gives a tight bevel. A wider b consumes more of
the interior. At a hard corner test both adjacent bands. Blend compatible widths smoothly
and preserve a deliberate corner. Define which distance and surface the width refers to.

A plateau controls curvature. A tilted face also needs a target slope. Locally, for
target plane N·X = k, the ray height is (k − N·B)/(N·d). Blend toward this candidate
inside an author mask, preserving the rim and rejecting nearly parallel rays, negative
side depths and incompatible contacts. A chosen change of plane can be made by two
targets joined across a bevel. Use this on tissue for a persistent isolated shape,
or on the skin for one plane spanning several muscles.

**Composition rule.** A projected section with its own taper can replace the original
rim law. Avoid multiplying several complete tapers by default. For a PDE, encode edges,
pins and selected slopes as boundary or interior constraints when feasible. For a spoke,
apply changes to a chosen radius and recheck both endpoints. For an implicit field,
calibrate the field change against actual interface distance. Field values need not
have distance units. The three stylization ideas discussed earlier therefore serve
different roles. Superellipse defines a section, falloff defines its edge behaviour
and feature curves supply local constraints.

### 3. Smooth, correct and protect

Keep baseline noise removal separate from intent. Bounded smoothing can reduce
triangulation artefacts before an authored correction. Protect attachments, corners
and branch boundaries. Strong smoothing after a ridge can erase it. If fairing after
editing is required, pin selected values or slopes and limit movement. A smoothing
pass can shrink volume, even with good-looking normals. See
[Taubin on surface filtering](https://www.cs.jhu.edu/~misha/Fall07/Papers/Taubin95.pdf).

A **feature curve** specifies where a ridge, depression or slope transition belongs.
The artist can draw a surface spline, a projected stroke or a chain of geodesic segments.
A [geodesic path](https://geometry-central.net/surface/algorithms/geodesic_paths/)
is one path construction. [Surface distance](https://geometry-central.net/surface/algorithms/geodesic_distance/)
from the curve defines an influence band independently of how it was drawn.
[FiberMesh](https://igl.ethz.ch/projects/FiberMesh/) is a precedent for editable
smooth and sharp surface constraints.

For a sample p let s be the nearest position along the curve C and r the surface
distance to C. A possible height increment is

```text
Δh(p) = M(p) A(s) exp(−(r / b_side(s))^q)       b_side > 0, q > 0
```

- M is a region and endpoint mask. A is signed height in mm. A positive value raises
  the designated side. A negative value cuts back toward its minimum. Protect contact.
- b is the distance at which the unmasked amplitude falls to 1/e. Independent left
  and right widths require a consistent tangent and surface orientation. Reverse the
  curve and swap the widths to preserve the shape. Mirror the side convention too.
- q = 2 gives a rounded ridge. A larger q gives a flatter crown and steeper shoulders.
  q = 1 has a cusp at the centre. Prefer a bounded slope transition or a specified
  normal change for a crease. A narrow positive bump alone can look like a tube.
- Project picks from the visible surface back to persistent membrane material.
  Store side, region, references or supported landmarks, curve samples and parameters.
  Barycentric coordinates identify a point only while the corresponding faces remain
  valid. Rebind through supported correspondence after remeshing and flag ambiguity.
- Define whether width follows the base or is recomputed on a frozen inflated surface.
  Recomputing on the changing result can create feedback. Prevent shortcuts through
  adjacent disconnected lobes. Resolve ties, self-crossings and conflicts explicitly.
- Keep existing latest-stroke paint semantics. For new overlapping constraints expose
  conflicts or define their combination. Never silently add a second copy of a ridge
  as both a tissue displacement and a skin displacement.

### 4. Reconcile volume and validate the rest shell

Measure after shape edits. A fixed-volume comparison is useful for judging form.
For authoring, offer an explicit **set rest volume** operation that scales only free
material. At fixed flat support, T = Tfixed + λTfree gives
λ = (Vtarget − Vfixed)/Vfree. Preserve painted locks, terminal areas, active bounds,
contact and intentional zeros. Report infeasibility for zero free mass with a mismatch,
negative scale, conflicting constraints or invalid geometry. A global adjustment on
every brush stroke would move distant unedited regions.

On curved surfaces integrate the closed oriented shell and check against independent
slices or refined occupancy. A scalar bracket is meaningful only on a valid monotone
interval. Record requested and achieved volumes, free set, residual and stage.
[Curvature and feasibility](geometry.md) covers the Jacobian, signs and nonmonotone
cases. Check facing, seam closure, minimum depth, inverted elements, crossing rays,
self-intersections, obstacle penetration, missing coverage and voids. The application's
ability to retain an intersecting tissue does not certify its physical volume.

### 5. Process neighbours, then transfer visible form

Run intrinsic and final evaluation against accepted inputs. Check the shared guide
contribution and recalculate diagnostics. Keep separate values for isolated rest, finished
tissue and union contribution. A sum of closed volumes double-counts overlaps.
Relaxation or an eligible crop can invalidate an earlier target. Report the discrepancy before
attempting any additional constrained fit. Avoid applying gravity twice when the
reference already contains its effect.

Inspect the cumulative guide before the final envelope. A disappeared ridge may have
been lost in relaxation, contact, an eligible crop or a guide solve. The [skin treatment and recipes](stylization.md)
describe regional cover, selective bridging, feature protection, plane fitting, filtering,
topology and checks once underlying forms are correct.

## Suggested test order

1. Compare archived Normal and Longitudinal results with all four replacement models
   on identical supports. Vary one control at a time. Use matched peak
   and matched volume trials. Compare application output with analytic sections.
2. Add one asymmetric section, one protected line and one independent slip. Test
   reversals, mirrors, extreme radii, changing triangulation, a hole and a fork.
3. Evaluate constrained edits only where simpler controls leave a measured defect.
   Escalate to another support, spokes or multi-region representations if a real fold
   or a second occupied interval remains. More height cannot fix that failure.
4. At every stage inspect the same cuts and cameras. Measure both interfaces, actual
   volume, section centroid, peak location, width, local slope, crease depth and
   changes outside the edited region. Include infeasible and cancelled edits.
5. Keep proposed work separate from accepted state, honour undo/redo, save/reopen
   without the reference and preserve compatible downstream identities. Recheck
   the [integration and validation plan](README.md) before implementation.
