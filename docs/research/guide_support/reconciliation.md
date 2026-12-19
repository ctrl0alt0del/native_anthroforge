# From edited anatomy to the next checkpoint

[Worked structures](entities.md) · [Measured replays](measurements.md) · [Executable calculation](replay/reconcile.py) · [Prior study](README.md)

This is a proposed calculation with an executable reference. The equations
use millimetres and column vectors. The application uses metres at the geometry
boundary. Convert lengths once on entry and once on exit. The experiment
does not install a new guide action, write a project or grant acceptance.

## Two contracts an author can actually choose

**Attached material follows the surface.** A patch of underlying muscle, a fat
pad or an attached tendon has a particular footprint. Save that material
identity. Evaluate the shape over the same material after a pose change.
A new normal ray hitting something else is irrelevant to that identity.

**An independent structure can change its contact with the guide.** A rib
bridge, a disc with two parents or a compartment boundary has its own
geometry. Its coverage of the guide can change. Preserve the structure's
own bindings. Re-evaluate which guide samples it affects when relative
motion invalidates the old association.

Only a genuine anatomical attachment should lock these two materials together.
A lubricated interface is a good example of why the distinction matters.

## 1. Store the construction result

For each support keep its authored settings separate from these derived data.

| Data | Required content | Why it matters |
| --- | --- | --- |
| Author intent | Owners and side, attachment or independent movement, input checkpoint, section/profile parameters, masks, exceptions, size rule | Changing a section radius differs from replacing a parent |
| Attachment domain | Physical instance including mirror, owner output port, ordered triangles, vertex identity and orientation, revision at capture | The same vertex count is insufficient. An index permutation or replacement can change the referenced material |
| Parent samples | Triangle vertex IDs, barycentric weights, reference edges, outward side, optional reference offset | Multiple parents can move independently. Store each sample with its own owner |
| Support geometry | Local coordinates or section stations, fixed connectivity, shared family parameters, per-instance corrections | Recompute from reference data. Never accumulate changes on the last preview |
| Guide association | For attached material, clipped rows and masks. For independent geometry, candidate faces, affected rows, source hits and acceleration data. Store previous affected rows for removal | Existing contacts can disappear and previously unaffected points can enter |
| Dependencies | Ordered parents, input instance and accepted revision, versions of profiles and policy, all downstream consumers | A geometry change dirties descendants even if their own settings stayed fixed |

Use a physical instance key for each mirror. Reversing a frame by reflection
also reverses handedness. Restore face order and the intended side before
forming normals. A stored offset expressed in world XYZ will otherwise drift
under rotation.

## 2. Decide what to reconcile

The replacement decision and the guide calculation are separate. On local
main revision **9e3ea484** these paths live under
`src/anthroforge/application/`.

| Change | Existing application boundary | Proposed support behavior |
| --- | --- | --- |
| Parent is replaced | `reconciliation.py` and `dependent_strategies.py` assess dependent bindings and reviewed recapture | Compare parent domains. Keep compatible samples, flag changed identities for explicit recapture and invalidate affected outputs |
| Structure, order or attachment domain changes | `skin_job_intents.capture` and `guide_attachment_transport.operation` select the guide work. Domain checks can still refuse transport | Recompile affected supports after review. Restart at the last compatible predecessor. Clear old contributions when removing or reordering a support |
| Same domain, edited parent or parameters | `guide_attachment_transport.result` resolves retained guide attachments using the selected Kinetic or Harmonic path | Wait for the corrected current parent and rebuild current anchors. Evaluate the material field or query the independent shape. Unchanged bindings do not imply unchanged field values |
| Guide displacement | `guide_displacement_pose.transported` requires shared rigid motion and compatible inputs. Otherwise `outer_guide.raised_surface` uses the displacement path | Common uniform scale in this experiment is a sampling identity, not permission to skip application checks or treat scaling as rigid |
| Stale result, canceled work or invalid geometry | Existing worker and checkpoint publication lifecycle | Discard the candidate, retain the last accepted output and do not feed failed geometry downstream |

The reference schedule in [reconcile.py](replay/reconcile.py) operates on
already resolved parent stamps. For an added node return BUILD. For a changed
dependency list return BUILD. For a changed material domain return REBIND.
For a change of geometry revision or parameters return FOLLOW. Propagate the
strongest outstanding need in topological order. A stale candidate is DISCARD.
A deletion requires the owner to remove that field and invalidate the previous
consumers. Cycles require an authored ordering or decomposition.

**Example.** Three consecutive ribs carry spans 1–2 and 2–3. Moving rib 1
directly changes span 1–2. Span 2–3 retains its local surface if its own
parents stay fixed. If both read a newly changed guide, both guide associations
need evaluation. A serratus authored on their output waits for the new
checkpoint. A changed SCP topology cannot be recovered by interpreting the
old triangle number on the new surface.

## 3. Resolve anchor coordinates

For a clicked point on triangle $(a,b,c)$, store $w=(1-u-v,u,v)$ such that
$x=a+u(b-a)+v(c-a)$. For an imported point first identify a permitted face
and its closest point. If rival folds or different parent surfaces are
indistinguishable, require side or region selection. Preserve the author
choice. At the edited pose,

$$x'=w_0a'+w_1b'+w_2c'.$$

Define $e_1=\operatorname{unit}(b-a)$,
$e_3=\operatorname{unit}((b-a)\times(c-a))$,
$e_2=e_3\times e_1$ and $F=[e_1,e_2,e_3]$. Save $r=F^T(q-x)$.
For an offset held in millimetres use $q'=x'+F'r$. For a proportional
offset choose an explicit diagonal scale $D$ and use $q'=x'+F'Dr$.
An offset following material stretch can instead use

$$L=[b'-a',c'-a',s_n e_3'] [b-a,c-a,e_3]^{-1},\qquad q'=x'+L(q-x).$$

Choose $s_n=1$ for fixed thickness, a specified size multiplier for edited
thickness or $A/A'$ for a locally volume-preserving prism with unchanged
mass. This last rule is inappropriate near collapsed triangles. Reject
degenerate or ill-conditioned frames. The attachment transport used by
existing SCPs remains authoritative for their outputs. These local formulas
define the proposed generated support samples.

**Numbers.** Let $a=(0,0,0)$, $b=(10,0,0)$, $c=(0,10,0)$, weights
$(0.2,0.3,0.5)$ and offset $(0,0,2)$ mm. The point is $(3,5,2)$.
Moving only b to $(12,0,0)$ gives $(3.6,5,2)$ at fixed thickness.
With the prism rule it becomes $(3.6,5,1.667)$. The author selects a
physical scaling rule once for the family.

## 4. Convert the resolved support to a guide contribution

Let $x_i$ be a vertex of the **current input** checkpoint and $n_i$ its
outward normal. Derive the normal by normalizing the sum of the incident
oriented face cross products. Do not carry a normal through a nonuniform
scale as if it were a position.

### Attached material

Evaluate $h_j$ at the stored material samples on the current patch. A direct
sample at guide vertex i proposes $\Delta_i=h_i n_i$. For a dense patch with
samples inside guide triangles, retain the triangle weights $B_{ji}$ and
patch area weights $a_j$. One proposed approximation for a **shared field** is

$$h_i=\frac{\sum_j a_j B_{ji} h_j}{\sum_j a_j B_{ji}}.$$

Use zero for an untouched row, explicit rim constraints at the join and
check the resulting shape at held-out samples. This mass-lumped projection
can smooth peaks. It is not an inverse of clipping. The production VCP
path already maps its tissue shell via `guide_displacement.motion`.
Use that path for existing VCPs. The equation above is an optional alternative
for evaluating an aggregate field. The numerical examples use direct rows.

A correction belongs in material coordinates. If the author changes a
shared amplitude, evaluate the stored relative correction against the new
amplitude. Store an absolute correction separately when fixed millimetres
are intended. A zero-thickness rim remains zero under scaling.

### Independent closed support

For a fitted proxy, its geometry is the closed support. For a donor used
only during reconstruction, fit the chosen primitive first and retain that
primitive or a bounded local field. Do not make a project depend on a missing
donor file. [The replay](replay/body.py) deliberately uses supplied meshes
as independent obstacles to isolate correspondence error.

At construction, for each possible guide vertex cast
$r_i(t)=x_i+t n_i$, $t>0$. In the restricted test use an outward-oriented
closed surface and take its first exit only when the origin starts inside.
Save the exit triangle and weights. If a ray starts outside and enters later,
that interval is separated. Do not fill the space to it automatically. Flag a
meaningful unsupported layer for another predecessor or independent enclosure.
Reject ambiguous crossings. This rule does not extract the deep side of a
closed muscle.

At reconciliation choose the first applicable case.

1. **Common similarity.** Both surfaces underwent exactly the same
   orientation-preserving similarity $x'=sRx+t$, $s>0$. The ray transforms
   to the same line in the new frame. The old exit's barycentric weights are
   exact. Evaluate $y_i'=\sum_k w_{ik}v'_{ik}$ and propose
   $\Delta_i=y_i'-x_i'$. The proof follows from affinity of barycentric
   combinations and $n_i'=Rn_i$. The geometry still needs checks. This is
   also valid for a common translation.
2. **Independent affine movement.** The source is $v'=Lv+t$ for a known
   nonsingular, orientation-preserving $L$. The guide can have changed
   independently. Query the existing reference acceleration tree with
   $p=L^{-1}(x_i'-t)$ and $d=\operatorname{unit}(L^{-1}n_i')$. A reference
   hit at parameter $\tau$ has world distance
   $\tau/\|L^{-1}n_i'\|$. Resolve the resulting weights on the edited source.
   Test **all possible rows** in the inverse-transformed source bounds,
   including rows absent in the last result. The old inside set is insufficient.
   If $L$ is nonuniform, normals follow the inverse transpose while positions
   follow $L$. Even deforming both surfaces by the same $L$ can change the hit.
3. **Non-affine source.** Update or rebuild the acceleration tree on the
   actual deformed triangles. Re-evaluate coverage in the changed region and
   retain unaffected values only when their independence is established.
   The reference rebuilds the whole source index. A local refit is a proposed
   optimization. Never treat a distance threshold or a small parameter delta
   as proof that no new ray entered.
4. **Domain loss, singular map, ambiguity or invalid shape.** Refuse the
   candidate, retain the last accepted checkpoint, and return the specific
   binding or geometric failure. Reconstruct when the attachment domain or
   support structure changed. A bigger height is not a repair for a lost layer.

A sharp change in incidence or a nearly tangent face can amplify a small
relative movement. A fixed list of parent triangles and a fast matrix multiply
are sufficient to transport attached samples while their material domain is
valid. Independent geometry can change which vertices it covers.
[Measured counterexamples](measurements.md) quantify this.

For ordinary independent SCPs prefer the existing enclosure machinery. This
restricted exit calculation is a research candidate for a cheap local field.
It cannot replace enclosure for buried, free, overhanging or multi-layer
geometry. Open membranes use material coordinates or a surface with side
and boundary ownership. Odd/even occupancy is undefined on an open sheet.

## 5. Compose peers and pass the result on

At vertex i let $P_i$ be the contributions in **one** action. For each,
compute its proposed vector and the scalar advance
$s_{ik}=\Delta_{ik}\cdot n_i$. In stable contributor order choose the first
maximum. Write the complete winning vector, including its tangential component.
If no contributor applies, copy the input vertex. Never use a partially updated
neighbor as the next peer's base.

$$\widehat{G}_i=G_i+\Delta_{i,k^*},\quad k^*=\arg\max_{k\in P_i}s_{ik}.$$

This matches the preferred-field selection in `outer_guide.compose`.
The research evaluator additionally refuses inward proposals. With incremental
reuse recompute the union of old and new affected rows, including unchanged
peers that could become winners. Reset removed rows to the **current input**.
Enlarge by the support of any smoothing or collision correction. The reference
recomputes the complete candidate from the input, avoiding stale contributions.

**Numerical check.** For $G_i=(0,0,0)$ and normal $+z$, peers with heights
2 and 3 produce $z=3$. Removing the 3 restores $z=2$. If the second tissue
is instead on the first accepted checkpoint, evaluate its anchor and normal
there. In this flat example the two actions give $z=2+3=5$.

For a dependent Membrane sample on guide face $(i,j,k)$, store its guide
weights $\lambda$. After acceptance evaluate
$x_{\rm child}'=\lambda_iG_i'+\lambda_jG_j'+\lambda_kG_k'$.
Recompute the dependent patch normals and evaluate its own intrinsic profile.
An upper layer should not be added as another peer if it needs that new base.

## 6. Acceptance and failure

One deterministic pass computes a **proposal**. One-to-one indexing cannot
prove that two disjoint patches will not meet. In production retain all
existing clearance, correction, enclosure, warning and audit rules. In
particular, `outer_guide.displaced` can correct editable rows and
`outer_guide.checked` can attempt fold repair. Do not silently replace
them with this experiment.

[The endpoint screen](replay/reconcile.py) checks finite coordinates, the
original topology, face collapse, a conservative local turn test against the
current input, and nonlocal intersections through libigl/CGAL. The turn test
can reject a legal bend past 90°. Guard checks can also reject a blocked
passage or lost interface. The screen does not certify containment of all
contributors, clearance to unrelated layers or the swept trajectory. It
cannot authorize production publication. Keep the application's existing
movement and endpoint checks. Commit the accepted mesh, bindings and receipts
together only for the still-current revision. On cancellation or failure leave
the previous accepted state untouched.

## Cost model and dispatch

- **Construction** can fit parameters, build connectivity, record material
  rows and construct spatial indices. Store a shared template once. A row
  bound to a triangle needs three indices and two independent weights plus
  its output index, owner and provenance.
- **Attached material** costs one pass over affected material rows and their
  influences. Evaluate shared section samples once. Recompute a transported
  frame chain from the first changed station to the end unless explicitly
  reset by another orientation anchor.
- **Independent geometry** under a common similarity needs one gather per active
  row. The affine branch scans possible guide points and queries a cached
  tree. A new shape requires updated bounds and possibly a new tree. In the
  worst case every ray may visit every triangle. A uniform cost per vertex
  cannot be promised. If contact queries dominate edits, use an attached proxy
  only when it matches the intended anatomical relationship and passes shape
  comparison.
- **Acceptance** can cost more than any of those kernels. Measure the complete
  accepted update with all descendants, per [C1–C4](../../tasks/guide-support-criteria.md).
  An observed local speedup never determines the total overhead.
