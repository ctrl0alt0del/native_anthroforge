# Representing support with existing guide concepts

[Decision and priorities](README.md) · [Anatomical catalog](anatomy.md) · [Measurements](evidence.md) · [C1–C4 and A1–A5](../../tasks/guide-support-criteria.md)

**Design proposal.** The letters below identify recipes for discussion and
for the [inventory](structures.csv). They do not introduce new document types.
One structure can serve several roles. For instance, a tendon can contribute
volume as a cord, pass through a protected tunnel and slide in a sheath.
The [worked calculations](entities.md) give the parameter fits, numerical
examples and edit rules. Use the [reconciliation algorithm](reconciliation.md)
to turn their results into a checkpoint proposal.

## Choosing a representation

1. Select the checkpoint before an overlying contributor enters the guide.
   Inspect what the enclosure already supplies, including any regional fill.
   An earlier, buried or misplaced target is a reason to revisit placement.
2. If the target needs an earlier **independent obstacle**, use an SCP where
   its enclosure policy fits. Prefer a single aggregate for structures moving
   together when no later operation needs their internal boundaries.
3. If the contribution adds one interval of thickness to a connected patch,
   try the existing Membrane VCP. Use an Anchor or Fiber where an existing point
   or curve source captures the form more simply. A prior muscle is ordinary
   tissue. Check the next layer against its accepted displacement.
4. If the contribution only keeps two layers apart, limits a boundary or
   preserves a passage, try a constraint. A restraint may contribute zero bulk.
   An outside envelope cannot expose a buried internal surface. Require an
   earlier stage or a separate construction for internal consumers.
5. Where the simplest recipe misses the target, allow local overrides, multiple
   ordinary patches or a directly authored SCP. Keep the failure visible when
   none fits. No species recognition or per-species registry is assumed.

## Shape recipes

Coordinates below are in a local material frame. Positive thickness points
toward the chosen consumer. An open sheet needs an explicit side. Segment
lengths, radius and height use one length unit. Coordinates u, v and s are
normalized. Examples describe rest geometry, without force or fluid simulation.

### R. Structural solid or shell

Use a graph SCP for a supplied rigid part if the conversion preserves its
features. With no mesh, loft a small number of cross sections along a curve c.
A section is

$$q(s,\phi)=c(s)+a(s)\cos(\phi)e_1(s)+b(s)\sin(\phi)e_2(s).$$

Use section contours instead of ellipses for lobed shapes. Cap a solid.
For a shell with meaningful inner and outer surfaces, keep an oriented sheet
and its thickness with explicit rims. Check that enclosure preserves the side
needed by subsequent consumers. Exoskeletons often require authoring the
internal layers before exposing an outside shell.

### J. Spacer between two facing surfaces

Choose matching loops on the two parent surfaces and sample corresponding
points $a(u), b(u)$. The rim of a disc can use

$$q(u,v)=(1-v)a(u)+v b(u)+4v(1-v)r(u)e_r(u).$$

Here $e_r$ is the outward radial direction in the disc plane and r controls
bulge. Cap both ends if this is an obstacle. Use two rims for an annulus or
a wedge profile on a limited arc for a meniscus. Treat a buried spacer as detail
unless it changes a needed contour or fixes a reproducible attachment problem.
A spacer follows prescribed parent motion. Inferring joint motion from disc
compression is outside this model.

### S. Span or repeated sheet

Select two rails $a(u),b(u)$ with matched ends. Begin with the ruled patch
$(1-v)a(u)+v b(u)$. Add $4v(1-v)h(u)n(u,v)$ for signed crown or sag. When
all four boundaries matter, use a [Coons patch](https://www.mec.edu.in/mvlc/ppt/l_ra/ppt_cad.pdf#page=58) with compatible
corners. For a row of ribs or segments, share the profile and order while
preserving a separate span for each selected pair. Allow the author to skip
pairs and open windows. A sheet that already lies on guide material can use
a Membrane VCP. A free span or a sheet crossing a guide opening needs an
independent surface or several local supports. A hull may bridge a real gap.

### M. Individual or aggregated deeper muscles

Use a lower VCP for a distinct belly. On a valid patch use the current
inflation models, conceptually $H(p)=A(m)S(p;\theta,m)$. Keep the reference
profile and local corrections with the construction. Evaluate the edited
amplitude and shape on the current patch. A group may share one broad envelope
if only the outer contour matters. Preserve separate bellies when another
structure passes between them, needs separate attachments or has independent
size controls. For folded or disconnected material, split only where the
result still preserves the real openings. Avoid filling several intervals
along a ray with one large height.

### T. Cord, ribbon or bundle

Use the R sweep along a guided curve with unequal section radii for a ribbon.
Pin genuinely constrained turns to author-selected waypoints or pulley sites.
Use [rotation-minimizing frames](https://hub.hku.hk/handle/10722/152386) on regular curves to limit unwanted
twist. Use an authored orientation at joints or for flat bands. A broad
aponeurosis is usually S. A bundle can share a route and keep separate section
offsets. A route requiring a different side of an obstacle after editing needs
review. No per-strand shortest-path solve is assumed.

### P. Local pad or layer

For a surface-bound pad use an Anchor or Membrane field. One possible
compact profile is $H=\sum_j a_j\max(0,1-\rho_j^2)^2$, where
$\rho_j^2=(u/r_{uj})^2+(v/r_{vj})^2$ in each pad's centered material chart.
Use a boundary mask to prevent extension across cuts. Overlapping kernels add
only when double thickness is intended. Fit one field for a shared fat volume.
A free lobe belongs in V. Keep superficial thickness after the muscles when it
only affects the outer contour. Avoid duplicating an existing Final Skin offset.

### V. Chamber, visceral envelope or hydrostatic segment

For a solid core start with an ellipsoid or a stack of R sections. Use an
outer hull of the occupied region only when its internal voids are irrelevant.
For varying closed sections with area $A(s)$ in arc length, use the section
integral $\int A(s)\,ds$ as a volume estimate. Check the closed mesh separately.
For an ideal circular or elliptical segment whose length scales by
$\lambda>0$, multiplying both radii by $\lambda^{-1/2}$ preserves the
straight, uniformly scaled segment volume. This is an optional shape rule
for approximately incompressible contents. A breathing chamber or growing
abdomen needs its own target size law. A curved, branched or clipped volume
needs verification. Never add both the cavity envelope and all its contents
as additive bulk over the same material.

### I. Interface or restraint

Record the pair of material regions, allowed contact side and optional
clearance $\delta(u,v)$. Compare signed separation to the allowed minimum.
A frictionless interface permits tangential slip. A fixed correspondence
between the two surfaces would instead pin them together. For a tether, use
a pair of bound points with an allowed distance interval. Represent a local
thickening separately with P only when measured. A normal bursa can often
be omitted in a static shape model. Do not spend a checkpoint on a zero-volume
label. A signed local distance test alone cannot certify non-intersection.

### X. Protected opening, passage or inner side

Store an opening loop, excluded faces or a swept keep-out tube with optional
radius and clearance. Preserve the specified connection, for example proximal
to distal through a tunnel. Marking a patch with zero inflation does not reopen
a hole already sealed by an earlier enclosure. Select an earlier checkpoint,
split the support, or report that a representation with explicit inner topology
is needed. A local mask is appropriate only while the passage already exists.

### D. Omit or keep as reference

A buried feature that changes neither the exposed surface nor a required
attachment, restraint or passage can remain outside evaluation. Preserve any
source reference separately. Revisit the choice when a later consumer needs
that structure. This is also the default for decorative detail outside the
guide's purpose.
