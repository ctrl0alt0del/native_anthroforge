# Calculations for individual structures

[Reconciliation algorithm](reconciliation.md) · [Source inventory](structures.csv) · [Anatomical evidence](anatomy.md) · [Measured edits](measurements.md)

All distances below are in mm. These are candidate rest-shape rules. They
answer what an edit should move. They make no claims about tissue stress or
fluid pressure. An **attached field** contributes to identified guide material.
An **independent surface** supplies geometry to enclosure. A **guard**
checks a relationship without adding height.
The calculations are in [geometry.py](replay/geometry.py) and the
[supplied-geometry examples](replay/anatomy_cases.py).

## External intercostals and other spans

**Inputs.** Two ordered rails on neighboring structures, side, signed crown
and an optional material thickness. For many ribs, select the sequence once,
mark where the spans start and stop, and let an exception skip a gap. With an
intercostal mesh, estimate the crown from the selected broad region. No
segmentation of the serratus rim is required.

**Construction.** Align rail direction using corresponding anatomical ends.
Choose normalized stations $u_j$ on the two rails. Store both parent triangle
bindings for each j. Fix the grid connectivity and local side. For rail
samples $a_j,b_j$, let $m_j=(a_j+b_j)/2$ and

$$n_j=\operatorname{unit}((m_{j+1}-m_{j-1})\times(b_j-a_j)).$$

Use one-sided differences at the ends. Check the side against an outward
hint transported from the parent. For $0\le v\le1$,

$$q_{jv}=(1-v)a_j+v b_j+4v(1-v)c_jn_j.$$

For observed points associated with station j and known transverse parameter
$v_k$, set $z_k=(p_k-[(1-v_k)a_j+v_k b_j])\cdot n_j$ and
$d_k=4v_k(1-v_k)$. Estimate $c_j=\sum w_k d_k z_k/\sum w_k d_k^2$.
With no interior observations the fit is undefined. Use the family crown or
an authored station instead. Keep source-specific overrides as residuals.

**Reconciliation.** Evaluate both rails from their current parents, recompute
the normals, then evaluate all affected grid rows. The cross product must
remain defined and keep its side. Rail endpoints remain exact since the
crown vanishes at both boundaries. A shared profile can scale by current
rail separation divided by reference separation. Keep an absolute crown
fixed when the author wants a millimetre offset. Recompute one neighboring
station on each side of a local change for the centered derivative.

**Measured edit.** On right ribs five and six (FMA8066 and FMA8175), the
example samples seven lateral stations at y from −130 to −70. In a ±0.7
window with x below −70 it maximizes $-z-0.5x$ for the upper rail and
$z-0.5x$ for the lower one. This is a reproducible local selection for this
pose only. Other species need their own chosen rails. For a 1.5 crown and
a translation of the lower rib by $(-6,0,-4)$, the central sample goes from
$(-129.898,-100.471,1225.862)$ to $(-132.774,-100.622,1224.125)$.
The upper edge moves **0**. Carrying all samples rigidly with either parent
would fail the other edge.

**Output.** A free span has its own independent surface. Give a volumetric
span explicit inner and outer boundaries and a closed rim for a solid
enclosure. When a valid region of guide already lies under the span,
store its station and transverse coordinates. Let $H_i=\max(0,(q_i-x_i)
\cdot n_i)$ at covered rows and taper only at the intended join. Check
tangential residual and coverage before treating that scalar as equivalent
to the full span. If the required movement is inward, report overcoverage.
A membrane spanning a real opening cannot be obtained by inflating absent
guide material. This example evaluates the bridge, without constructing
a new application checkpoint.

**Variants.** An interosseous membrane uses two long bones as rails. Protect
its real openings. A retinaculum spans a channel and adds an X guard for the
tendons below. A wing web uses adjacent digit rails with matching seams and
a two-sided surface. If the web has no support, it remains independent. Broad
aponeuroses or myosepta with several folds require several connected spans.

## Intervertebral disc, joint cartilage, meniscus and labrum

**Inputs.** Two facing endplates, a matched pair of loops, a side and an
optional bulge. Fit loop pairs once from sections through a source disc or
from an author-selected center, plane and radii. Store the angular phase
and seam. A nearest-surface query at every pose can exchange ring samples.

**Calculation.** For aligned lower and upper samples $l_j,u_j$ let
$m_j=(l_j+u_j)/2$, and let o be the average of the $m_j$. Compute each
ring's directed area vector by summing successive centered cross products.
Use the normalized sum of the two *unit ring normals* as axis a. Then

$$r_j=\operatorname{unit}((I-aa^T)(m_j-o)),\qquad
q_{jv}=(1-v)l_j+v u_j+4v(1-v)b_j r_j.$$

Re-evaluate both rings, axis and radial vectors after each edit. Reject a
reversed ring or $(u_j-l_j)\cdot a\le0$. Recheck the triangles too. Using the
line between the two centers as the axis caused a spurious vertical component
under shear in the first calculation. Ring normals fixed that failure.

**Measured edit.** For FMA16035 use the source bounding-box center and
16 samples on an XY ellipse with radii 16 and 12. Cast upward to L3
(FMA13074) and downward to L4 (FMA13075). Bind both intersections. A
$+2$ lateral, $-1$ vertical translation of L3 moves the first mid-rim point
from $(16.448,-97.571,985.014)$ to $(17.448,-97.571,984.514)$ with the
1 mm bulge retained. Both end rims match their owners. The minimum sampled
vertical separation is 4.587. This verifies parameter behavior, not a
subject-specific disc fit.

**Output.** A visible disc is a capped independent obstacle. If only the bearing
separation matters, use a guard and omit the geometry. For a meniscus take
the intended angular interval and two radial limits, with thickness
$h(\rho)=h_{\rm inner}+(h_{\rm outer}-h_{\rm inner})\rho$. Preserve the
central opening. For articular cartilage use a bounded normal offset on
each participating bone and count each thickness once. A labrum is a
swept rim attached to one socket. Do not connect the rim to the moving
head of the joint.

## Abdomen, visceral mass, hollow chambers and muscular hydrostats

**Inputs.** A closed envelope or authored sections, lower and upper controls,
and a choice of size behavior. An abdomen can use the pelvis and the lower
thorax. Use a compact cage for a shared core. Separate an organ when a later
attachment, opening or independent size edit requires it.

**Construction.** In an eight-corner cage use the three reference coordinates
$(u,v,w)$ in $[0,1]^3$. For corner $a,b,c\in\{0,1\}$ set

$$W_{abc}=f_a(u)f_b(v)f_c(w),\qquad f_0(t)=1-t,\quad f_1(t)=t.$$

Compute the weights once. Store the reference signed volume, outward triangles,
the cage parents and the permitted correction direction. A non-box cage needs
a valid embedding. A point outside the chosen domain needs a different cage.

**Reconciliation.** Move the lower and upper control rings from their parents.
Evaluate $q_i=\sum_{abc}W_{i,abc}C'_{abc}$. If the author wants size to
follow the cage, stop there. If a target closed volume is prescribed, compute

$$V(q)=\frac16\sum_{(i,j,k)\in F} q_i\cdot(q_j\times q_k).$$

For free geometry an isotropic factor $(V_*/V)^{1/3}$ about a chosen center
works. It moves the ends. To keep both ends attached choose a single lateral
axis e and let $d_i=4w_i(1-w_i)[(q_i-\bar q)\cdot e]e$. Then

$$\alpha=\frac{V_*-V(q)}{V(q+d)-V(q)},\qquad q_i^*=q_i+\alpha d_i.$$

**Why this is a direct calculation.** Every correction vector is parallel
to e, so a determinant term with two corrected columns vanishes. The signed
volume is affine in $\alpha$. This uses two volume evaluations and one
correction, with a separate check. It works for fixed connectivity, consistent
winding and a nonzero denominator. It fixes the end controls because $d=0$
there. It does not fix arbitrary points in the middle. Reject a collapsed
mode, sign change, self-intersection or incompatible contact. No pressure
solver is involved.

**Measured edit.** The supplied Intestinal-envelope graph has 677 rest
vertices. Rotate the bottom control plane 6° about its local x axis and widen
the top by 8% in x. The uncorrected volume moves from 3606.887 to 3752.072
cm³. Choosing constant volume gives $\alpha=-0.050231$ and 3606.887 cm³,
with zero displacement from the correction at both ends. Maximum movement
from rest is 4.236 mm. The corrected envelope passed the endpoint screen.
This is an illustrative geometric policy. In the saved project the actual
graph has one L3 parent. These two control planes are a proposed extension.

**Output.** Reconcile the V core as a single upstream enclosure. Apply
the abdominal wall and external layers afterwards. Do not add bowel volume
again inside the accepted envelope. For lungs, bladders or air sacs use
an explicit filling parameter $V_*$ or let the cage set volume. Preserve
the cavity boundary that later geometry actually uses. For a straight
incompressible muscular segment of length ratio $\lambda$, scale both
section radii by $1/\sqrt{\lambda}$ before checking the mesh. If length
grows by 21%, both radii divide by 1.1. There is no need for an invented
fluid core inside a solid muscular hydrostat.

## Deeper muscles, rotator cuff and grouped muscle beds

**Construction.** Select a lower checkpoint and a footprint per independent
belly. Give each sample a longitudinal coordinate $u\in[0,1]$, a signed
transverse coordinate $w\in[-1,1]$ and a material ID. Use the existing VCP
strategies for the actual tissue. One explicit illustrative profile is

$$u_*=a/(a+b),\quad
S_i=(u_i/u_*)^a((1-u_i)/(1-u_*))^b(1-w_i^2),\quad
H_i=A S_i(1+r_i).$$

Require $a,b>0$ and $A\ge0$. For measured tissue thicknesses $t_i$ and
reliable weights $k_i$, an initial amplitude at fixed exponents is
$A=\max(0,\sum k_i S_i t_i/\sum k_i S_i^2)$. Skip unreliable intervals.
Fit a bounded residual $r_i$ only where $AS_i$ is appreciable. Never divide
by zero at the rim. With no observations use an authored peak and profile.
Use the material support of the lower tissue to fit its thickness. Distance
to the outermost surface across an unfilled interval overestimates it.

**Reconciliation.** Keep exponents, material coordinates and residuals
unless the author edits them. Choose absolute amplitude, a proportional
scale, or an explicit size multiplier. Recompute normals on the corrected
current guide and evaluate H. At $(u,w)=(0.5,0)$, $a=b=2$, $A=12$ and
$r=-0.25$ the height is 9 mm. Changing A to 16 gives 12 mm. A moving
attachment can alter the evaluated placement without changing H.

**Output.** Use an attached field in a lower VCP for vastus intermedius
before rectus femoris and gluteus minimus before medius. The prior surface
determines the next membrane coordinates. For serratus choose the stage
before scapular enclosure. For deltoid first place the aligned cuff bellies,
tendon continuations and any relevant arch. A reference for infraspinatus
does not supply its volume. Where an independently registered lower solid is
available, use it as a research control. The [measured examples](measurements.md)
isolate its contribution without fitting the beta profile.

## Costal cartilage, axial struts, tendons and bundles

**Rigid or compliant structure.** For a structural part attached to one
parent, save its local coordinates. Use the current oriented parent triad
$(o,p,q)$ to form F as in [anchor transport](reconciliation.md#3-resolve-anchor-coordinates).
Then $x'=o+F D x_{\rm local}$. With origin $(10,20,30)$, axes $(+y,-x,+z)$,
unit scales and local point $(2,1,3)$ the result is $(9,22,33)$.
This is the one-owner case for an ossicle, shell plate, tooth, hard cartilage
or cuticular insertion. Enclose the part if it changes the outer boundary.

**Two endpoints.** A costal bar joining a rib to sternum needs two anchor
frames. Set end tangents $t_0,t_1$ in those frames and a reference tangent
scale proportional to the current chord length. With current endpoints a,b
use a cubic Hermite centerline

$$c(u)=(2u^3-3u^2+1)a+(u^3-2u^2+u)t_0+
(-2u^3+3u^2)b+(u^3-u^2)t_1.$$

Evaluate at saved stations. Recompute tangents from the edited endpoints.
A straight default is $t_0=t_1=b-a$. Use a fixed or proportional section
radius, as specified by the family. Close the ends for an independent obstacle.
A shell requiring an inside surface must also retain its inner side.

**Route with turns.** For a tendon, ligament, nerve bundle or large vessel
select end insertions and any required pulley sites. Store the section
dimensions and orientation. Fit a centerline from source sections once or
interpolate smooth spans between those controls. At each edit move the
waypoints, then update tangents $T_j$. Project the parent's orientation
hint onto the first normal plane and normalize to get $e_0$.

For consecutive unit tangents a,b use $v=a\times b$ and transport e by

$$e'=e+v\times e+\frac{v\times(v\times e)}{1+a\cdot b}.$$

Project back into the plane normal to b, normalize, and set $f'=b\times e'$.
Generate the section
$q_{jk}=c_j+A_j\cos\phi_k\,e_j+B_j\sin\phi_k\,f_j$.
For a 90° turn from x to y, an initial section axis z stays z. The other
section axis changes from −y to x. A reversal is ambiguous. Reject collapsed
sections, a route on the wrong side of its obstacle or self-contact that
invalidates the shape. A waypoint edit is explicit. This procedure has no
iterated shortest-path solve.

**Output.** A tendon ridge already on a guide can use a Fiber source. A free
cord needs an independent sweep. A thin ligament that only limits
separation is a guard. A broad tendon or fascia becomes an S span. Bundle
offsets share frames. A visible vessel can use a T ridge, while the lumen,
if needed, belongs to X. Thin vessels with no downstream effect are D.

## Fat compartments, pads and glandular lobes

**Construction.** Pick a center and axes in a material chart. Store two
positive widths, a maximum height and a mask. For the elliptical coordinate
$\rho_i^2=((u_i-u_0)/a)^2+((v_i-v_0)/b)^2$ use
$K_i=\max(0,1-\rho_i^2)^2$. Fit height $A$ by the same one-parameter
least squares as M with $K_i$ in place of $S_i$. Lock masks at physically
separate compartments. The low-dimensional surface field is sufficient
only if one interval per material sample describes the contribution.

**Reconciliation.** Use the edited center and widths to evaluate
$H_i=A K_i$ over the current material patch. An 8 mm pad gives 4.5 mm at
half a radius and zero at its rim. For fixed physical width, recompute
distances in the current tangent chart. For proportional width, keep
normalized coordinates. For an optional thin-layer target volume use
$A=V_*/\sum_i A_i' K_i$ with current dual areas $A_i'$. This is a column
estimate for a thin layer. Thick or folded lobes need a closed V control.

**Output.** Use an attached P field for heel, palmar and articular fat pads or a bounded
layer of blubber. Place fat between the intended layers. Do not put the
entire subcutis under the muscle. A separate mobile breast, cheek or glandular
lobe can require V attached to its support with I restraints. A changing
radius invalidates the union of old and new masks. Do not count the same
thickness again in Final Skin.

## Bursae, tendon sheaths, fascia, capsules and tethers

**Default.** A bursa whose only role is allowing sliding has geometry state
$(P,Q,\delta)$, two permitted material regions and a minimum separation.
There is no fluid mesh, guide action or positive height when it has no
shape effect. The regions are optional unless some operation consumes this
constraint. A measured thickening is a separate P or V question.

**Reconciliation as a guard.** Transport the lower witness p with its surface.
Find the closest current point q on the allowed opposing patch, with a
compatible side and valid projection. Use $g=(q-p)\cdot n_p$.
Require $g\ge\delta$ within the application's contact tolerance. Keep
tangential slip free. Two points 1 mm apart normally can slide sideways
without stretching a tether. A demanded 1.1 mm clearance fails. An edge hit,
a switch between folds or a lost patch needs better correspondence or review.
[The witness example](replay/reconcile.py) conservatively rejects hits on
triangle edges. It is a local check, not a full contact solver.

For a true attachment or ligament, store both material points and a permitted
length range. Evaluate $\ell=\|q'-p'\|$ and require
$\ell_{\min}\le\ell\le\ell_{\max}$. A failed guard returns a constraint
conflict to the owning operation. It does not create bulk or silently move a
prescribed bone. Model a broad load-bearing fascial span with S if its shape
itself supports another layer.

## Openings, tunnels and omitted detail

Define X by two intended openings, a path through them and the required
radius. Transport the portal and path samples. For adjacent samples a,b
with Euclidean distances $d_a,d_b$ to the current obstructing surface,
a conservative clearance along the segment is
$\min(d_a,d_b)-\|b-a\|/2$. This follows from the distance function's
1-Lipschitz property. If it exceeds the radius, the complete segment clears
that surface. Otherwise refine or report unresolved. For example, points
2 and 3 mm above a plane, 1 mm apart, certify at least 1.5 mm. Two endpoints
on opposite sides of a wall do not establish passage.

Also validate both portal identities, intended side and connection to the
outside. A distance-only test could otherwise accept a tube buried entirely
inside a solid. An already sealed opening needs earlier layer selection or
new topology. It cannot be fixed by adding positive height. For D, emit no
rows and incur no geometry update. If an explicit instance is removed,
recompose its previous rows so it leaves no residual.
