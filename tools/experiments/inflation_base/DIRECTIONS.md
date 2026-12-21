# From attachment pairs to muscle directions

[Membrane design contract](../../../docs/specification_membrane_inflation_base.md#attachment-pairs-and-architecture)
· [Reference calculation](attachment_flow.py) · [Checks](attachment_checks.py)

**Experimental, 21 December 2026.** Predict the local axis of a fascicle
bundle on a static material sheet. Use this as one source of topology
guidance. The calculation neither moves the guide nor produces an anatomical
dissection. The lab implements the scalar solves and material transport.
Region inference, editor integration, native FLOW sampling and acceptance
against final quads remain proposals.

## What determines a direction

A shape restricts plausible paths. Attachment extent tells us where paths
may start and end. Pairing tells us which destinations belong together.
A tendon can extend into the belly. Connecting two bone landmarks directly
may miss most of the fiber attachments.

| Evidence | Consequence for this calculation |
| --- | --- |
| [Sunadome et al.](https://www.nature.com/articles/s41467-023-38647-7) manipulated attachment forces and skeletal growth during development in zebrafish and mice. | Use the geometry of the attachment regions as a directional cue. This developmental result does not prescribe the adult field or require tension simulation. |
| A [muscle growth model](https://link.springer.com/article/10.1007/s10237-021-01492-y) separates belly length and width from fascicle length and rotation. [Dynamic gearing work](https://academic.oup.com/icb/article/58/2/207/5034471) describes bulging in thickness or width during shortening. | A thick region does not identify pennation or direction. Population growth, activation and a customization slider are different changes. No constant-volume constraint follows for morphological edits. |
| [Pectoralis major dissections](https://pubmed.ncbi.nlm.nih.gov/19291757/) found several sternal segments and a layered tendon. [Serratus dissections](https://eprints.soton.ac.uk/401887/1/A%2520novel%2520cadaveric%2520study%2520of%2520the%2520serratus.pdf#page=9) found three attachment groups, with the second rib contributing to two. | Label broad bands and allow multiple pairings. Preserve an externally continuous sheet where appropriate. A branch count cannot determine the connection graph. |
| [Choi and Blemker](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0077576) balanced flux on attachment surfaces in a volume. [Handsfield et al.](https://pubmed.ncbi.nlm.nih.gov/28577041/) compared predictions with diffusion imaging in eight medial gastrocnemius muscles using aponeurosis locations and geometric guidance. | Solve a smooth potential per connection. The surface approximation below still needs independent validation. Agreement in mean length or angle cannot certify local flow. |
| [Varvik et al.](https://pubmed.ncbi.nlm.nih.gov/34411442/) examined specified inflow directions and different flow models. [Ranjan et al.](https://link.springer.com/article/10.1007/s10237-025-01989-w) reconstructed an internal aponeurosis and fitted flux conditions to diffusion data. | Expose the assumed boundary locations. Try calibrated boundary profiles only when measurements support them. Preserve disagreement with observations as a diagnostic. |

**Geometric check for pennate candidates.** For a straight fascicle of
length L between locally parallel tendon sheets separated by perpendicular
distance h, the angle β measured from their plane obeys

~~~text
h = L sin β                   0 ≤ h ≤ L
projected reach = L cos β = √(L² − h²)
~~~

The lab's `straight_span` returns β in radians and the reach for independently
supplied L and h in the same unit. It does not participate in a default solve.
With supplied lengths and sheet geometry, compare measured h to L sin β
and in-plane separation to the projected reach in the same frame. Reject
an impossible straight-span hypothesis outside measurement uncertainty.
For instance, L = 40 mm and h = 20 mm imply β = 30° and a projected reach
of about 34.6 mm. The plane still admits many headings. If the fascicles
curve, or the two sheets cannot be located, leave this check unresolved.
Do not substitute inflation height H for h. A nearly normal fiber has an
unstable projected direction. Flag it instead of picking an arbitrary axis.

## Construction

### 1. Resolve a connection on material

Use the selected checkpoint, accepted material and the posed component.
Resolve supplied binding data first. For reconstruction proposals, group
contiguous nearby compatible contributor samples on the correct material
side. End the group at gaps, holes or a contributor change. Preserve the
span of contact. A nearest point, MCS leaf, thickness valley or endpoint
of a painted stroke is weak evidence on its own. Retain alternative matches.
With no supplied anatomy, start directly from the author's regions.

Propose opposing spans for a strip, unequal spans for a fan and internal
band hypotheses only where a tendon is indicated. Proximity is insufficient
to decide which regions connect. Discard assignments crossing excluded
material. Compare the remaining candidates first by agreement with known
partners and coverage, then by independent evidence such as fascicle angles,
lengths or ordered surface strokes. Report ties and missing evidence.
Keep expert annotations as constraints. Never use the target quad layout
as evidence of anatomical accuracy. These proposal rules are unimplemented.

Partition the triangle set by the accepted connections. An internal band
becomes a boundary of each adjacent compartment in the solve. Share its
material positions while giving each side independent scalar unknowns.
For a multipennate sequence O₁–I₁–O₂–I₂–O₃, solve O₁→I₁, O₂→I₁,
O₂→I₂ and O₃→I₂ on the four strips. Do not diffuse across I₁ or O₂.
A segmented fan can share the same insertion region through disjoint
subarcs. Use explicit layers for genuinely overlapping territories.

The lab takes a vertex sequence for each resolved boundary arc and an
explicit face subset per pair. Arbitrary curves must be bound upstream.
A bounded attachment patch needs an explicit active border where fibers
enter the compartment. Preserve its area in the authoring data. If the
connection actually terminates throughout the patch interior, this boundary
approximation is insufficient. Report that limitation and use a volumetric
model or explicit directions. Never silently shrink a patch to one vertex.

### 2. Solve the scalar field

Choose the neutral support R once. Use B for a placed sheet or A to model
flow following the support. Record the decision. On one connected compartment
Ω let o and i denote the origin and insertion arcs. With outward co-normal ν,
define a tangent flux q and solve

~~~text
q = k ∇R φ                    divR q = 0 inside Ω
q · ν = −1 / length(o)        on o
q · ν = +1 / length(i)        on i
q · ν = 0                     on remaining boundaries, including holes
~~~

One unit enters and one leaves. This sets a relative strength per unit
length over each arc. The narrower end receives the same total flow.
Tangency along free sides, varying width and the curvature of R then
shape the field. The boundary flux specifies the normal component only.
It does not prescribe all terminal angles. This is a geometric prior.
The conserved quantity is mathematical flux, with no physiological units.

Start with k = 1. For an exploratory thin-sheet model take k proportional
to mean neutral H per triangle, divided by the compartment mean. This
corresponds to integrating in-plane flux over depth when through-thickness
variation is negligible. It can be a poor approximation near a thick belly,
a folded tendon or a zero-height rim. A zero vertex on a rim is acceptable
if each conducting triangle has positive mean. Reject disconnected or
zero-conductance triangles. Never silently switch policies. Keep H fixed
at construction to avoid solving a feedback loop with inflation.

Use the piecewise-linear [triangle gradient operator](https://libigl.github.io/libigl/tutorial/)
G and the diagonal area and conductivity weights W. Assemble K = GᵀWG.
An edge of length ℓ contributes ±ℓ/(2 × arc length) at each endpoint.
Solve Kφ = b with one potential fixed per independent compartment. Check
the original balance including the fixed row. The face tangent is
normalize(Gφ) wherever the gradient has a reliable magnitude. A stagnant
face retains its pair ID and has no valid direction. If the entire
compartment is stationary the solve fails. Neither trace count nor vector
magnitude represents fiber count. Holes and saddles can complicate even
a smooth field. Check for stagnation, leakage and wrong exits before
accepting a path interpretation.

**Circular exception.** On a connected annulus solve for constant levels
0 and 1 on its two loops, then use normalize(n × ∇R φ). A scalar gradient
alone cannot circulate around the hole. Exchanging loops reverses the
orientation and preserves the line. Reject a disk or an extra opening.
No arbitrary seam is needed.

### 3. Transport the result during customization

For each active reference triangle use the ordered edge matrix E₀ with
columns p₁ − p₀ and p₂ − p₀. Given a unit reference tangent t₀, store the
two coefficients a that solve E₀a = t₀ in least squares. For each current
triangle of the chosen Rest panel, transport by

~~~text
t = normalize(Ecurrent a)
~~~

This is the push-forward of a material line. It follows shear as well as
rotation and scale. It is independent of translation. Evaluate directly
from the reference every time. No integration, graph traversal or solve
is needed to lift those coefficients. A current deformation transports
the authored pattern. It does not predict how a living muscle reorganizes.

Verify material identity, side, winding, topology, mirror transform and
geometry before use. The lab checks ordered indices and degeneracy only.
The caller owns provenance and the full guide audit. Matching index counts
or even identical F alone cannot establish physical identity. Never reuse
world-space vectors after rebind. Refuse an invalid lift and keep the old
accepted result.

### 4. Offer topology guidance

At topology capture, sample by material area and angular variation on the
accepted panel. Use a deterministic sampling order and domain-aware
influence. An endpoint, a compartment boundary and a display streamline
have no implicit routing semantics. Preserve explicit path intent.
Existing FLOW sampling may change with density or leak across neighboring
surfaces. Test its receiving domain before enabling a generated source.

Express projected tangent angle θ in a common tangent frame. For comparison
or blending, represent the line by (cos 2θ, sin 2θ) and the quad cross by
(cos 4θ, sin 4θ). Transport to a shared frame before averaging. Check
agreement before normalizing. Opposing arrows have the same line. Axes
90° apart can give perfect quad agreement while disagreeing completely
as fascicle directions. Keep the oriented pair and line available for
diagnosis. A local topology override changes only the selected area.

## How this builds on decomposition work

[Kohout and Kukačka](https://doi.org/10.1111/cgf.12354) and
[Modenese and Kohout](https://link.springer.com/article/10.1007/s10439-020-02490-4)
map fiber templates through harmonic sections. [VIPER §8.1](https://media.contentapi.ea.com/content/dam/ea/seed/presentations/viper-volume-invariant-position-based-elastic-rods.pdf#page=8)
uses annotated sources and sinks, samples level sets and matches points
into rods. [Hoang](https://naos-be.zcu.cz/server/api/core/bitstreams/a9021701-8707-4e1a-92d0-e22b4b01776b/content)
combines the approaches. [Kohout and Cholt](https://pubmed.ncbi.nlm.nih.gov/28859831/)
start from sampled superficial fibers. Retain templates, attachment
annotations and optional observations. Stop at the tangent field for
topology. This avoids fitting individual mechanical rods or routing
threads around obstacles. It also leaves deep pennation unresolved.

## Reproduction and limits

From the repository root with the [lab dependencies](README.md#try-a-single-pair), run

~~~powershell
.venv/Scripts/python.exe tools/experiments/inflation_base/attachment_checks.py -v
~~~

[The tests](attachment_checks.py) show how to build a Pair from ordered
vertex IDs and face rows, combine pairs into a shared or repeated tendon
arrangement, use a Ring and transport a prepared field. Unclaimed faces
have no owner. Zero vectors on inactive faces must be excluded. The
relative gradient cutoff and solver residual checks in the lab are numerical
diagnostics only. No performance or clinical accuracy threshold is established.

**Local pectoral sensitivity check.** The earlier study compared one right
sternocostal capture against four artist wireframes at 16,460 matched
frontal samples each. The prototype reproduced all 12 combinations of
two supports, two conductivity policies and three origin arcs on the
1,936-face capture. The comparison uses the previous frontal polar rotation
and the nearer equivalent quad axis. It does not use 3D fascicle error.

| Field | Mean difference from artist quad orientation |
| --- | ---: |
| Previous perimeter tangent diffusion on B | 20.00° |
| Straight orientation | 12.76° |
| Uniform B with lower, broad or upper origin | 19.69°, 12.73°, 23.19° |
| Thickness-weighted B with broad origin | 12.63° |
| Thickness-weighted A with broad origin | 11.41° |
| Earlier chest-specific curved rows | 8.76° |

The insertion stayed fixed. Restricting the broad origin to either half
changed the uniform B field by 16.46° or 18.29° relative to the broad
field. The broader arc beat both partial arcs on the four-wireframe mean
under eight registrations for every support and weight choice. It did
not beat the chest-specific preset, selected after viewing those examples.
Treat these as sensitivity results on one case. The captures and private
wireframes remain local and are unnecessary for the synthetic checks.

Next compare full, partial and incorrect pairings against independent
fascicle data. [Bolsterlee's example](https://github.com/bartbols/muscle_architecture_DTI)
illustrates the distinction between a surface with tracts and a surface
with a separate internal aponeurosis. Use authorized geometry for any
such test. Report 3D line error, missing coverage, partner assignment and
regional length and inclination separately from final skin row continuity,
intersections and quad error. Time construction and customization separately
under [C1–C4 and A1–A5](../../../docs/tasks/guide-support-criteria.md).
