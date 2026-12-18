# Mathematical models for editable rest volumes

[Overview](README.md) · [Anatomy](anatomy.md) · [Experiments](experiment.md)

For the six worked strip models, operating order, correction curves and stage checks,
see [Inflation and finishing](pipeline.md). For surface grouping and controlled
comparisons after inflation, see [Stylized anatomy and skin](stylization.md).

The equations below are design proposals and derivations unless explicitly identified as current
behaviour. They describe a single occupied shape. No time variable, activation, changing muscle
length, contraction model or pressure simulation is required.

## 1. Separate support, occupancy and visible shape

Take a guide-bound footprint Ω, base point B after the existing clearance operation, and
oriented unit direction d. A column has the form

```text
X(p,z) = B(p) + z d(p)
I(p)   = [l(p), h(p)]          occupied interval along d
T      = h − l ≥ 0             occupied thickness
c      = (h + l)/2             signed position of the middle
l      = c − T/2              deep interface
h      = c + T/2              superficial interface
```

A one-sided surface on a known backing sets l = 0. The two current nonnegative heights give
l = −b, h = a. Equivalently T = a + b, c = (a − b)/2 and |c| ≤ T/2. Parameterizing a and b
as thickness plus split fraction is only a change of coordinates while that inequality holds.
It cannot represent a detached interval. The adjective “deep” assumes the side was checked.

For a target [12,20] mm relative to B, T is 8 mm. Covering the surface with [0,20] adds 12 mm
of material, or 150% excess on that ray. Setting T to 8 at B restores the amount but misses both
interfaces. Changing clearance uniformly works only if the whole backing can move together and
the direction remains suitable. If the true lower support is available, choose it first.

**Proposed extension only where justified.** A signed lower offset g and nonnegative T can encode
[g,g+T]. Pin g at true contacts and check the whole occupied interval against solids and allowed
layers. The guide remains an attachment reference. This changes the meaning of the backing for
constraints and guide contribution. A gap in the data never by itself authorizes floating tissue.
A target [1,3] ∪ [7,9] mm defeats even that extension. A single interval covering it necessarily
adds 4 mm of absent tissue. Resolve side ambiguity, split the chart, or choose another support.
A miss, a tangent hit and a verified zero-thickness edge are different observations.

### Direction and correspondence

- Use checked base normals for most sheets. An arrow is tangent guidance for progress. Rotating it
  does not necessarily change the through-thickness direction.
- Try diffused directions on high bends with `(M + ℓ²K) D = M N`, then normalize each row.
  This is already used in the older [Distributed path](../../../native/src/tissue_directions.cpp).
  Keep ℓ independent of the requested volume in a new mode so an amplitude edit does not move
  the measurement rays. Test for near-zero vectors and wrong-side folds.
- If supplied inner and outer surfaces are both trustworthy, solve Δφ = 0 between them with
  values 0 and 1, and insulating sidewalls where appropriate. Trace normalized gradient lines
  between surfaces to measure thickness and correspondence. This borrows from
  [Laplace thickness mapping](https://pmc.ncbi.nlm.nih.gov/articles/PMC6872107/) and
  [Eulerian thickness measurement](https://iacl.ece.jhu.edu/~prince/pubs/2003-TMI-Yezzi-Thickness.pdf).
  Check critical points, ambiguous termini and mesh dependence. A single outline does not supply
  the missing second boundary.
- With a reference mesh, collect **all** ordered entry/exit pairs on the candidate line. Deduplicate
  shared-edge hits, inspect grazing incidence and qualify winding/orientation. A distance to the
  closest vertex does not identify a side. [Fast winding numbers](https://www.dgp.toronto.edu/projects/fast-winding-numbers/fast-winding-numbers-for-soups-and-clouds-siggraph-2018-barill-et-al.pdf)
  offer an independent occupancy check. Near holes or thin features, compare against direct
  intersection tests and refine. Report unrepresented area and censored hits.

## 2. Specify amount separately from distribution

### Longitudinal area

For parallel slices at physical locations s and length L, V = ∫ A(s) ds. With u = s/L and
a nonnegative area shape f, use `A(u) = (V/L) f(u) / ∫₀¹ f(v)dv`. Multiplying f by a constant
cannot change V. For samples at unequal spacing use their actual Δs. Two approximations are

```text
Vtrap = Σ Δs (Aᵢ + Aᵢ₊₁) / 2
Vfrus = Σ Δs (Aᵢ + √(Aᵢ Aᵢ₊₁) + Aᵢ₊₁) / 3
```

The first assumes linear area, the second a linear size change of similar sections. Avoid
bridging a missing head with either interpolant. Sparse area estimates,
[including frustum estimates](https://pmc.ncbi.nlm.nih.gov/articles/PMC11933715/), require
independent checks of thin ends and changing outline.

| Area family f(u) | How to edit it | Limit |
|---|---|---|
| Constant or piecewise plateau with end ramps | Specify two terminal areas, two transition lengths and an optional flat middle. | Good for straps and bands. A split belly needs more structure. |
| `4u(1−u)` | Ellipsoidal reference. Peak at ½, fullness 2/3. | Forced symmetry and fixed fullness. |
| `u^α (1−u)^β` with α,β positive | Set α = τm, β = τ(1−m). Peak m and concentration τ. Integral B(α+1,β+1). | Zero at both ends and only one peak. Endpoint slopes may be singular. |
| `Ares(u) + C f(u)` | Keep nonzero endpoints or tendon area in a separate baseline. Solve C for only the remaining volume. | If the baseline already exceeds the target, the request is infeasible. |
| Nonnegative weighted sum of lobes | Separate peaks, widths and shares. Normalize each to unit integral before allocating shares. | A second longitudinal peak does not create a transverse cleft. |
| Stations with physical or normalized positions | Start piecewise-linear. Test [shape-preserving cubic interpolation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html) for smooth shoulder edits or nonnegative B-spline control weights for fitting. | Exact knot interpolation, monotonicity and smooth global control are separate properties. Reintegrate after editing. |

For a useful two-parameter synthetic reference, let `r = u/m` left of the peak and
`r = (1−u)/(1−m)` right of it. Set `f = 1 − (1−r)^q` for q > 1. Both pieces meet
with zero slope. The integral is `q/(q+1)`, independent of m. Thus moving the peak preserves
area integral exactly. This family cannot achieve fullness ≤ 1/2 with a smooth peak. For
arbitrary 0 < k < 1 use `f = [r(2−r)]^p`. Its integral is `B(1/2,p+1)/2`,
decreasing continuously from 1 to 0 as p increases. Invert by bisection. These analytic
families illustrate controls. They are not fits to the cited cohorts.

**Worked example.** With V = 120 cm³ and L = 240 mm, mean area is 500 mm². If k = 0.60
the peak is 833.33 mm². An ellipse 40 mm wide then requires full depth 26.53 mm. At 60 mm
width it requires only 17.68 mm. Medial position, tilt and support are still undetermined.

### Transverse sections and sweep frames

For a curve with an available normal frame e₁,e₂ and arc length s, sweep a planar section
about C(s). A [rotation-minimizing frame](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/12/Computation-of-rotation-minimizing-frames.pdf)
reduces accidental roll near inflections. Apply deliberate twist separately, align the initial
frame with the support and check closure on loops. A section tilted out of the normal plane
needs a fresh Jacobian. Keep endpoint orientation, support and any fixed backing explicit.

- **Ellipse or superellipse.** For `|x/a|ⁿ + |y/b|ⁿ ≤ 1`, area is
  `4ab Γ(1 + 1/n)² / Γ(1 + 2/n)`. At n = 2 this is πab. Larger n gives fuller shoulders.
  Use area and aspect to solve for both semiaxes, or prescribe width 2a and solve for b.
  Use n > 1 for a smooth convex profile. [Area formula](https://mathworld.wolfram.com/Superellipse.html).
- **Asymmetric backed section.** Split total width W at the intended ridge. Let ξ run from
  zero at that ridge to one at either boundary, each side normalized by its own width.
  The half-profile `y = H (1−ξ²)^p`, p > 0, has total area
  `W H B(1/2,p+1)/2` for the same p on both sides. At p = 1/2 this is a half ellipse,
  at p = 1 a parabola. Shifting the ridge changes the centroid while preserving the area.
  Separate powers allow different shoulders. Add a specified rim before solving H. A
  square-root edge has a vertical tangent, so a flat backing can still form a corner.
- **Higher detail.** A positive radius `r(θ)=exp(c₀+Σⱼ (aⱼ cos jθ + bⱼ sin jθ))`
  fits star-shaped contours. Normalize by `A = ½∫r² dθ` and subtract the actual centroid
  if required. Concavities hidden from the chosen centre need a closed spline, multiple
  patches or explicit contours. Establish corresponding landmarks before lofting. Sampling
  contours independently by perimeter can introduce artificial twist.
- **Bends.** In an orthogonal moving frame let κ be the curvature vector and μ the section
  centroid relative to C. The local volume per unit length is `A (1 − κ·μ)` while the
  map is injective with positive determinant. It follows from the axial derivative
  `1 − κ·(x,y)`. This explains when ∫A ds remains exact on a curved axis. Offset backed
  sections usually have μ ≠ 0. [Generalized centroid theorem](https://matthew-mcmillan.com/research-content/McMillan2014_GenofPappusCentroidTheorem_.pdf).
  Rejecting foldovers requires global tests as well as local radius-of-curvature checks.

For an Anchor ellipsoid `V = 4πabc/3`. A scale change by a factor s multiplies V by s³.
For a sweep at fixed path length and unchanged aspect, doubling A multiplies both transverse
dimensions by √2. For a flat sheet at fixed footprint, doubling T doubles V. A common “volume”
control therefore needs different inverse calculations depending on which dimensions are held.

## 3. Direct Membrane on an arbitrary footprint

### Boundary laws

Let D be distance within connected material to the relevant boundary. Current normalization
divides D by the largest distance anywhere on the sheet. With a wide lobe of inradius 20 mm
and a narrow arm of inradius 4 mm, the latter's middle sees `x=0.2` and `w=0.104`. If both
share a 12 mm longitudinal amplitude, power one gives 1.25 mm there. Power ¼ gives 6.81 mm.
The change is useful when fitting. It still couples the narrow arm to the largest lobe.

| Method | Control and consequence |
|---|---|
| Existing global smoothstep power | One exponent already spans pointed and broad profiles. Near a regular boundary wᵖ scales like D²ᵖ. Power ¼ gives square-root onset. It does not remove the nonlocal width dependence. |
| Physical edge band | Set x = min(D/b, 1), with b a distance in mm, optionally varying along an identified edge. A thick plateau can survive independently of distant lobes. The closest-edge switch can form a ridge where two bands meet. |
| Local transverse normalization | On an unambiguous strip normalize each side by its local ridge-to-edge distance. Use the backed-section equation above. It can place a ridge off centre. Verify the coordinate does not fold at a fork, hole or pinched neck. |
| Torsion function | On Ω solve −Δq = 1 with q = 0 on the tapering rim. Use √q times an amplitude. A disk of radius R gives q = (R²−r²)/4 and a long strip of half-width b gives q = (b²−y²)/2. This produces rounded sections without an explicit medial-axis crease but also ties depth to width. [Baran and Lehtinen](https://alecjacobson.com/weblog/media/notes-on-inflating-curves-2009-baran.pdf) used a different constant scale on planar regions. |
| Screened Poisson field | Solve q − ℓ²Δq = 1 with q = 0 on the tapering rim and take √q. On a straight strip q = 1 − cosh(y/ℓ)/cosh(b/ℓ). The interior tends to one in wide regions and approximately follows torsion in narrow ones. It still suppresses thin arms. |
| Prescribed boundary heights | Distinguish a tapered side, a finite attachment band, a free continuation cut, a hole and a region transition. Pin measured values, preserve assigned slopes or impose an explicit continuation rule. A hole must stay a hole. A later display cut has no effect on inflation. |

A normalized transverse coordinate needs two sides and sensible crosscuts. A single harmonic
map from an arbitrary multi-tip footprint to a rectangle can collapse arms or erase holes.
Use the sheet's true topology. Retain edge-graph distances for the baseline. If triangle
orientation biases the result, compare with [heat-based distance](https://geometry-central.net/surface/algorithms/geodesic_distance/)
and check convergence across remeshing. Use distances on the unoffset guide material for
authored correspondences and be explicit about the surface used to define physical widths.

### Branches and local control

Retain the current arrow progress convention. Extend it with regional control only when one
shared profile cannot reproduce the intended shape. Use the fork itself and user-marked sections
as stations. Link the common stem to each branch by sharing the value at the split. Let each arm
have its own terminal width, depth, taper length and optionally ridge. Width edits on a direct
Membrane should move a boundary through the existing editor, not stretch its accepted footprint
silently. The profile can change the occupied width inside the footprint.

A minimal weighted design is

```text
T₀(p) = Tedge(p) + Σⱼ bⱼ(p) Hⱼ(uⱼ(p)) Fⱼ(p)
bⱼ ≥ 0,   Σⱼ bⱼ = 1,   Hⱼ ≥ 0,   Fⱼ ≥ 0
```

Each H is a longitudinal amplitude, F a normalized edge/section law, and b a regional influence.
The sum of weights prevents a fake doubled ridge from two equal values on the same material.
Separate overlapping anatomical layers need their own occupancy. Influences do not conserve
volume automatically. Propagate them through connected triangles with prescribed shaft and tip
values. Test cheap harmonic weights, then bounded biharmonic weights if the first derivative is
visibly discontinuous. Enforce bounds and partition of unity in the solve where needed.
[Bounded biharmonic weights](https://homes.cs.washington.edu/~jovan/papers/jacobson-2011-bbw.pdf)
provide a precedent. Constrain influences outside the intended branch neighbourhood. Neither
harmonic nor biharmonic weights have inherently compact support. Preserve a measured groove with
a low-height curve or split interface. An internal fascicle boundary does not require a groove.

### Area-normalized strips and arbitrary progress

For a simple section of width W, desired area A, rim contribution A₀ and transverse shape F,
`H = (A − A₀) / ∫ F dx`. The denominator integrates over actual section width. A zero
denominator with positive requested area is infeasible. On a general sheet, sorting vertices by
u and treating the result as physical section area is unsafe. The [coarea formula](https://www.math.uci.edu/~mooneycr/MinimalSurfaces_Notes.pdf#page=8) gives, on a
regular patch for the flat approximation,

```text
∫Ω T dA = ∫₀¹ [∫{u=t} T / |∇Ω u| ds] dt
```

The bracket has units of volume per normalized progress. A fork can produce several contours at
the same t. Use material area weights inside named bands for the discrete counterpart and sum
each triangle only once. At flat progress plateaus avoid division by zero. Work with bins of
material measure there. Use actual cut planes to compare with MRI ACSA.

### Fitting and stored corrections

1. Establish B, the anatomical side and d before fitting. Estimate per-sample confidence from
   interface visibility, incidence angle, reach, alignment and source resolution. Preserve a
   missing-data mask. Fit both interfaces where available rather than their difference alone.
2. For fixed directions, chart and basis exponents, fit a small nonnegative linear basis
   with area weights. A robust loss can downweight annotation outliers. It must not hide a
   systematic wrong-side region. Compare a power sweep with added stations at similar edit cost.
3. Fit a residual only to explain supported detail. One proposal for offsets r in mm is

```text
minimize  Σᵢ mᵢ wᵢ (T₀ᵢ + rᵢ − tᵢ)² + ℓ² rᵀ K r + β ℓ⁴ rᵀ K M⁻¹ K r
subject to thickness bounds, prescribed contacts and any justified linear constraints
```

Here m is lumped vertex area, w is confidence, K is positive semidefinite stiffness, ℓ is a
physical length and β is dimensionless. All terms have the same units. For β = 0 this yields
the screened fit in the [probe](experiment.md) before any clamp. For a sheet with unsampled
components the nullspace needs an explicit prior or a reported lack of support. Curvature
smoothing can distort free boundaries. Compare the cost and boundary behaviour of
[Hessian energy on curved surfaces](https://odedstein.com/projects/curved-hessian/)
before increasing the smoothing order.

4. Keep any imported fit residual distinct from user paint. Store controls or residual samples
   on stable material records with provenance. Do not key them only to raw vertex order, or
   smooth through space across adjacent fingers. Resolve via existing guide correspondence.
   Keep later signed edits in mm and retain the original baseline if the correction is erased.
5. Fit with multiple resolutions or refine only where withheld error warrants it. A coarse
   correction can smear a true cleft. Assess the number of authored controls, stored values,
   dependence on remeshing and held-out error together. If the mismatch is topological, stop
   fitting depth.

## 4. Volume, curvature and feasibility

For a flat one-to-one column mapping, `V = ∫Ω T dA`. The signed direction matters on a
curved backing. Let d be the surface normal and define principal curvatures κ₁,κ₂ as
eigenvalues of its tangential derivative **dn**, positive for an outward sphere. With
H = (κ₁+κ₂)/2 and G = κ₁κ₂, the normal-offset area factor and volume are

```text
J(z) = (1 + κ₁ z)(1 + κ₂ z)
V = ∫Ω [(h−l) + H(h²−l²) + G(h³−l³)/3] dA
```

This follows by differentiating B + zn in principal directions and integrating J over z.
The formula assumes a regular injective mapping over the occupied interval. Example, a sphere
of radius 40 mm with 10 mm external depth gives the exact factor
`1 + 10/40 + 10²/(3·40²) = 1.27083` relative to base area times depth. The simple proxy
understates the exact amount by 21.3% of the exact volume. A symmetric ±5 mm shell cancels
the mean-curvature term. With arbitrary d use the full triple product
`[(Bᵤ+z dᵤ) × (Bᵥ+z dᵥ)] · d` in parameter space. Do not substitute the normal formula after
direction diffusion. [Offset singularities](https://web.mit.edu/hyperbook/Patrikalakis-Maekawa-Cho/node225.html)
can arise locally. Distant parts can intersect before any local singularity.

**Measure the actual output.** For a consistently oriented closed triangular boundary the
signed volume is `Σ (a−o)·[(b−o)×(c−o)] / 6`, with o a nearby fixed origin. Include backing,
rims, holes and oriented cavities. Check closure, orientation, collapsed faces, manifoldness
and intersections before interpreting it as occupied volume. A folded surface can have
canceling contributions. Overlapping pieces require an explicitly defined union or separate
accounting. Compare against independent slices or converged occupancy where possible.
[CGAL mesh processing](https://doc.cgal.org/6.1.1/Polygon_mesh_processing/index.html).

### An optional target-volume edit

Choose which controls can move. Lock contacts, attachment widths, side signs, intentional zeros
and protected edits. A simple case has `T = Tfixed + λ Tfree` with Tfree nonnegative.
For flat columns solve `λ = (Vtarget − Vfixed)/Vfree`. Expose zero free volume or a negative
scale as an infeasible request. For per-sample thickness bounds, sums of allowed minima and
maxima give a first flat-domain feasibility check. With variable placement and asymmetry
an equality on T alone cannot ensure contact.

For a curved shell, evaluate actual closed volume over a bracket of admissible λ. Use bisection
only on a continuous, verified monotone interval. Stop the bracket when geometry fails.
For fixed topology and vertices affine in λ the triangle expression gives a cubic, so derivative
roots can identify nonmonotone intervals. Clamps and contact changes break that assumption.
Return the closest feasible result as a labelled proposal and expose remaining error. A solver
must never certify an intersecting shell by its signed volume alone. Preserve the current
application's policy on accepting self-intersections separately from any volume guarantee.

Decide explicitly which edit owns volume. Recommended first experiment, make setting a rest
volume a single optional solve with achieved volume and error. Leave ordinary thickness paint
local. A permanent lock would redistribute material elsewhere on every stroke and needs separate
evidence that the author wants that behaviour. Rest volume, post-constraint volume and the union
contributing to a downstream guide should be reported independently.

## 5. When a single sheet is insufficient

| Representation | Relevant precedent | VCP judgment |
|---|---|---|
| Multiple labelled charts or connected patch assembly | Existing branch, seam and connector work in [the computation history](../../computation_history.md) | First escalation for true clefts, changing supports and overhangs. Share one interface where joined. Preserve source identities and avoid counting overlapping lobes twice. Direct sheets do not inherit the old loft seam implementation automatically. |
| Medial sheet with spokes | [Pizer's skeletal representations](https://pmc.ncbi.nlm.nih.gov/articles/PMC10488910/) and [continuous medial representation](https://pubmed.ncbi.nlm.nih.gov/17167991/) | Independent directions and lengths on the two sides plus a crest handle round rims and oblique boundaries. A smooth skeletal sheet has different constraints from a guide patch. Exact medial inversion requires compatibility conditions. Branched skeletons, folded spokes and guide binding remain hard. |
| Parametric spline surfaces or contour lofts | [Aponeurosis surfaces](https://pubmed.ncbi.nlm.nih.gov/17900745/) | Good when boundary features correspond. Reparameterization and patch transitions dominate cost for varying topology. Use the spline to generate a field or fit reference, preserving the editable Membrane. |
| Implicit union of swept sections | [Fascicle-level sets](https://pubmed.ncbi.nlm.nih.gov/22406468/) and [Lee, chapter 5](https://www.cs.toronto.edu/pub/reports/na/Lee_Dongwoon_PhDThesis.pdf#page=62) | Flexible for multi-head masses. Blending may create excess at junctions or web adjacent slips. Explicit field ownership and resolution studies are necessary. Extraction can change vertex identity. |
| Multi-label volume partition | [Abdrashitov et al.](https://www.dgp.toronto.edu/projects/modeling-musculoskeletal-anatomy/) diffuse tissue influences and extract interfaces between winning labels. | Strong candidate for packing many neighbouring tissues in a known enclosing domain. Pointwise ownership avoids double occupancy. It requires exterior and void labels, positive evidence for contacts, and separate constraints on volumes and connectedness. It changes the scope of a local edit. |
| Prescribed-volume partition | [Semi-discrete transport](https://www.numdam.org/item/10.1051/m2an/2015055.pdf) adjusts power cell weights for prescribed masses. | Useful theoretical comparator when disjoint regions must fill a known compartment. Euclidean cells with one site each cannot encode complex wrapping. A prescribed volume alone gives no anatomical entheses. |
| Template fitting and statistical shape spaces | [Static template fitting by plastic strains](https://arxiv.org/abs/2008.00579), [calf shape statistics](https://pmc.ncbi.nlm.nih.gov/articles/PMC11978459/) | Sparse boundaries can be completed from an appropriate template. Need supplied geometry, registered anatomy, held-out subjects and an inverse map to editable controls. A poor template imports systematic errors. |
| Learned tissue occupancy | [HIT](https://openaccess.thecvf.com/content/CVPR2024/papers/Keller_HIT_Estimating_Internal_Human_Implicit_Tissues_from_the_Body_Surface_CVPR_2024_paper.pdf) predicts subcutaneous fat, lean tissue and long bones. | Useful evidence on what exterior shape constrains. Aggregate lean tissue cannot give a named muscle's two interfaces. Avoid a training dependency for the initial redesign. |
| Static elastic or constrained equilibrium | The existing [geometric and static relaxation paths](../../computation_history.md) and the template fitting study above serve different roles. | Optionally reconcile known rest geometry, gravity, attachments and contacts after construction. A fit from one image cannot identify all rest geometry, constitutive parameters and loads. A pressure-only dome lacks the required control of width, clefts and deep contact. |

The practical escalation order is driven by the failed invariant. Change the section law for
incorrect fullness, the support for incorrect backing, the direction for misaligned columns, and
the representation for genuinely multiple intervals. Apply a global partition only when adjacent
tissues must be solved jointly. None of these methods justifies replacing the user's geometry.
