# Membrane inflation base and regional fill

**Design specification · 21 December 2026 · Experimental**

**An author defines one footprint. Each vertex can move by an arbitrary
3D vector to form the inflation base.** Existing elevation controls can
generate these vectors. Reconstruction can store them directly.
When a surface is missing, Fill Region first
constructs support for the footprint. The author never has to model a
second base mesh. Drawing and reconstruction produce the same editable
Membrane. An inflation edit on unchanged support reuses its base.
For topology, optional attachment pairs describe which regions connect.
Their architecture generates a field of local axes on the same material.

[Evidence and limits](../tools/experiments/inflation_base/FINDINGS.md) ·
[Direction calculation](../tools/experiments/inflation_base/DIRECTIONS.md) ·
[Evaluation criteria](tasks/guide-support-criteria.md) ·
[Architecture review](review/2026-12-20-anthroforge-pattern-review.md)

~~~text
Accepted guide G ── optional Fill Region ──► effective support S
                                                       │
Drawing or approved mesh outline ────────► clip on S ──► footprint A
                                                       │
                       per-vertex displacement Δ ──────► base B
                                                       │
                         existing inflation strategy ──► panels and shell
                                                       │
                          compose on S and validate ──► next guide G′
~~~

Start with [authoring](#what-the-author-does), [attachment pairs](#attachment-pairs-and-architecture),
[placement math](#elevation-field),
[fill construction](#fill-region), [integration](#integration-and-ownership),
the [guided reconstruction](#guided-reconstruction), the
[guide transition](#guide-transition) or [acceptance tests](#acceptance-and-qualification).

## Decisions and scope

| Status | Meaning |
| --- | --- |
| Agreed direction | Use a Direct Membrane and a VCP with no relaxation for the muscle workflow. Keep one cumulative guide. Allow a single membrane to follow the guide and span away from it in different regions. Offer Fill Region inside membrane authoring. |
| Agreed direction | For the abdomen, establish an envelope between rib cage and pelvis. Let authors shape it without tracing the linea alba in empty space or supplying an organ mesh. Keep the existing hand and foot authoring workflow. |
| Placement contract | A and B share indexed topology. Store or generate one displacement vector per footprint vertex. The old scalar elevation controls remain available. |
| Composition contract | Each VCP consumes a named incoming guide and produces an audited candidate for the next checkpoint. The transition may extend beyond the footprint. Retain clearance correction and reject unsafe results. |
| Agreed direction | Elevation can vary across one footprint. When the underlying region scales uniformly, its elevation scales in the same proportion. |
| Agreed direction | A Direct Membrane can define attachment regions, their pairings and a reusable architecture to propose local fascicle directions for topology. Several pairs may occupy one continuous footprint. Keep the existing arrow workflow available. |
| Proposed implementation | Solve a field at construction, store tangents in material coordinates and transport them during customization. The solver, sample density, inference policy and topology response need qualification. |
| Proposed implementation | Membrane-owned fill recipe, ordered inputs, optional cross-sections and editing of stored vectors with existing controls. UI labels, control defaults and binary storage layout are provisional. |
| Open research | Automatic support and section inference, curved projection validity, representation of multiple occupied intervals, support transport after skeleton changes and end-to-end performance. |

The specification covers static shape. Keep Anchor, Fiber, rail-based
Membrane, relaxation and existing VCP eligibility rules intact. No muscle,
bridge, bursa or linea alba entity is required. Physical tension, fluid
simulation, contraction and per-fiber obstacle routing are outside scope.

Prioritize coherent silhouette, belly placement, attachment neighborhoods,
thickness distribution and a usable outer guide. The reference can admit
several reasonable deep surfaces. A fit cannot identify missing anatomy
from empty space. Preserve a landmark, opening or layer when a downstream
operation needs it. Prefer existing deeper VCPs for distinct muscles and
model the cumulative support of omitted tissue only where it affects shape.

## What the author does

### Draw from scratch

1. Select the earliest suitable drawing checkpoint with all required
   supports. Use one preceding a later obstruction when possible. Start
   **Draw Membrane**. Ordinary drawing requires no additional setup.
2. If a needed surface is absent, open **Fill Region**. Choose the regions
   to connect, inspect the proposed extent in 3D and adjust only where
   needed. Show the source guide, replacement area and proposed outer
   surface separately. Return to drawing on the resolved preview.
3. Trace the boundary and pick the interior with the ordinary tools.
   Retain intended holes. An outline may cross from an unchanged part
   of the guide onto the new span and back.
4. Use the footprint directly, or add contact regions and a global lift.
   Optional **Elevation** handles change local base position. Start with
   normal motion only. The wheel changes signed elevation along the local
   normal and the numeric control shows the same value. Explicitly unlock
   full movement in the UI to move the handle along the two tangent axes
   with the mouse. The wheel still controls the normal component.
   Relocking preserves lateral displacement. Display placement independently
   from thickness. Changing modes retains handles.
5. When topology guidance is wanted, select or draw the two ends of a
   [pair](#attachment-pairs-and-architecture). Inspect the proposed field.
   Add another pair only where a different connection is needed.
6. Accept the Membrane. Use the existing VCP creation and inflation tools.
   Reopening the Membrane restores the fill and elevation settings.
   No independent fill object or intermediate checkpoint needs approval.

### Reconstruct from supplied geometry

1. Use the existing mesh import, units, axis, component and repair review.
   Start at the finest named subdivision supplied by the dataset. Keep
   each side and named portion separate. Retain the provenance of every
   connected piece, including islands exposed by seam separation. Leave
   unnamed pieces unclassified. Several may belong to one anatomical part.
   Preserve the supplied reference separately from the working component.
   Respect the closed component requirement for MCS preparation.
2. Select the checkpoint and place the working mesh. Record graph preparation
   order, dock the MCS controls and apply their weighted deformation before
   proposing a footprint. Changing the effective support invalidates docking
   and all dependent proposals. Fixed pose is a diagnostic control.
3. Show proposed regions, components excluded by preparation, openings,
   attachment candidates, coverage, inward-only hits and ambiguous or
   missing spans. Graph leaves can suggest contacts. Require evidence or
   correction before treating them as attachments. Never silently discard
   small regions, fill a hole or keep the largest component as a repair.
4. Where support is missing, use the same Fill Region editor. Recompute on
   the revised support. Fit base positions and thickness separately. Store
   the displacement from each footprint vertex to its fitted position.
   **Fit elevations** can explicitly approximate that result with sparse
   controls. Preview any loss before replacement. A full refit is an explicit edit.
   Compare the regenerated result with both the docked target and the
   supplied reference in documented frames. Show pose drift separately.
5. For direction guidance, inspect the proposed attachment extents and
   partners on the posed target and A. Correct the pairing or architecture
   and preview the resulting axes before accepting. Use the same operation
   as drawing. Unresolved suggestions stay in the draft.
6. Approve chosen regions together through ordinary Membrane creation.
   Each connected approved region remains independently editable. Check
   disjointness and mirror availability. Preserve the option to create a
   Membrane alone. Reopening an accepted result needs no imported mesh.

The mesh workflow supplies settings and indexed vectors through ordinary
Membrane creation. It cannot install an unrelated mesh with independent
topology. Missing correspondence or invalid geometry returns a visible
reason and the affected region. Offer correction of support, outline,
contacts or displacement.
Leave the current accepted result intact when the proposal fails.

### Guided reconstruction

The [experimental editor](../tools/experiments/inflation_base/editor/README.md)
exercises a single component on one of the six existing guide checkpoints.
The design below also applies to future native integration. Keep the proof
of concept separate from accepted project data.

| Decision | Evidence presented to the author | Result owned by the operation |
| --- | --- | --- |
| Select a mesh | Named source or uploaded mesh, length unit, up axis, piece counts, removed faces and repair choice | Original geometry and component provenance |
| Place on a checkpoint | Guide, reference, MCS graph, pose and docking controls | A posed full target and a working rig with the same control displacement |
| Review footprint | Proposed regions, warnings, original coverage and editable inclusion marks | One explicitly chosen material region on that support |
| Place the base | Compare footprint, raw fit and smoothed B. Report missing rays, multi-interval samples and rim movement | Stable local vectors and indexed inflation directions |
| Choose inflation | Compare eligible construction presets, thickness, falloff, optional detail and the original mesh | One neutral construction recipe |
| Review directions when enabled | Overlay paired regions, compartments, uncertain areas, fascicle axes and both quad axes separately | An editable construction definition and a verified field on neutral material |
| Customize | Adjust individual proportions without a new fit and restore the neutral result | Morphology values separate from construction |
| Validate and export | Compare original and displaced guide, shell error, volume, clearance and rejected geometry | Only a successful audit can produce an accepted guide export |

Changes upstream invalidate the dependent preview and audit. Preserve the
last accepted result independently. A failed operation must leave the last
usable draft editable with a reason and a route back to its inputs. Cancelled
or superseded jobs cannot replace the current preview. The editor may use a
read-only project session and export an independent versioned recipe. Bind
the recipe to the exact support. Opening it without its source must reproduce
the neutral shell and allow new morphology and validation.

**Experimental scope.** Selecting a named mesh may suggest a previously
studied pose and checkpoint. An uploaded mesh needs an exact source match
before using these suggestions. Placement and MCS docking are separate
choices. Measure the extra displacement from docking. A saved project
footprint is an explicit alternative to automatic clipping only on its
original support. Never substitute it silently after a failed clip.

The direction review above is a proposed part of construction. It does
not add a mandatory step to the current seven-step Studio workflow.
The first editor evaluates one disk and one VCP at a time. The live slider
preview can update just C. A checked shell includes the rim and B. Acceptance
also requires valid guide composition, clearance correction and a complete
audit. Report geometric fit separately from guide safety. No automatic
anatomical accuracy threshold has been established. The remaining sections
include future work on fill, coordinated regions and native project storage.
See the [prototype decisions and checks](../tools/experiments/inflation_base/editor/README.md#verification).

## Geometry contract

| Symbol | Meaning and ownership |
| --- | --- |
| G | Immutable accepted input guide with checkpoint identity, generation, frame and contributor material. |
| S | Effective support. S equals G without a fill. Otherwise construct and validate S from G and the fill recipe. S is internal to this evaluation. |
| A | Footprint obtained by tracing, clipping and refining on S. Retain ordered faces F, rim loops, material parent triangles and barycentric weights. |
| B | Inflation base evaluated as A + Δ. Exactly the vertices in A's order, with the same indices, edges, F, seams and rim identities. |
| C | An inflated panel sampled at B's indices. The shell may add the opposite panel and rim faces according to the current VCP convention. |
| G′ | One accepted cumulative checkpoint after composing and auditing the contributions. Later operations consume G′. |

**Keep three regions distinct.** The contact region constrains placement.
The footprint is the material domain to inflate. The fill may replace a
larger recessed part of the incoming guide. Its boundary need not coincide
with either of the others. A point reassigned from a recess near the spine
does not become a muscle insertion on the spine.

One-to-one indexing starts **after** support construction and clipping.
There is no general bijection from G to S after remeshing, or from all
guide vertices to the clipped footprint. A new clipped vertex may lie
inside a parent face. A generated fill face may have no parent triangle
on G. Retain fill contributor identities and its own material domain there.
Never substitute a nearby bone triangle to make a binding appear valid.

### Elevation field

For N footprint vertices, Δ is an N × 3 array of finite displacements.
Express A and B in the same material frame and length unit. Examples use
mm. Convert to metres once at the application geometry boundary.

~~~text
Capture    local[i] = inverse(F_ref[i]) (B_fit[i] − A_ref[i])
Replay     B[i] = A[i] + F[i] local[i]
~~~

Choose one stable, incident oriented triangle per footprint vertex at capture.
Keep its index and corner order. Form F from its first edge tangent, the
in-plane perpendicular and oriented normal, scaled by the square root of
triangle area. Reject degenerate frames. Replay uses the same triangle on
the current support. Store inflation directions in the corresponding
orthonormal frame and renormalize after transport. Fixed support may cache
world-space values. Never apply an extra length multiplier to a scaled frame.

Any B with the same indexed topology can be represented this way, including
lateral motion, overhangs and inward offsets. Representability alone says
nothing about folds, clearance, attachment validity or collisions. Run the
same checks for every source of Δ. Computing B from Δ requires no projection
rays. A particular fitting or inflation algorithm can still require them.

Use one authoritative placement source per Membrane. For a fitted base,
persist Δ directly, including any clearance already present. B is derived.
For procedural placement, persist the controls and regenerate Δ. A computed
array may be cached. Never add the control field to a total vector twice.

### Regional elevation and scale

Each vertex has its own reference displacement. If a support region
rotates by R and scales uniformly by s, use `Δ′[i] = s R Δ[i]` and
`B′[i] = A′[i] + Δ′[i]` there. Translation is already in A′. A 20% increase
turns 5 mm and 15 mm of elevation into 6 mm and 18 mm on the same sheet.
An on-surface attachment stays on the surface. Apply scale once from the
reference, including when the triangle basis already carries scale.
The rule for unequal stretch along different axes remains open.

**Proposed MCS controls.** The app currently uses MCS to suggest direction
arrows. An author could select a branch or a span along an accepted arrow
to edit elevation, with smooth influence on nearby footprint vertices.
Allow local handles to differentiate the two sides of a broad branch.
Keep contacts fixed. The graph identifies where to edit. The author or
the fitted base supplies the displacement. Preserve per-vertex variation
when several vertices share the same branch and progress. A footprint
without arrows can still use handles or a fitted field.

### Existing elevation controls

Let n be the oriented unit normal of A, u the old lift direction derived
from S, c the signed uniform clearance and e the scalar handle field.
The existing controls generate the special case `Δ[i] = c n[i] + e[i] u[i]`.

| Placement | Stored inputs | Result |
| --- | --- | --- |
| Footprint only | Existing boundary, interior and clearance | e = 0. At zero clearance B equals A. |
| Contacts and lift | Above plus contact centres, radii and global lift L | Smooth arch between contacts. |
| Contacts and handles | Above plus local centres, radii and absolute lift targets | Blend handle targets with the arch. |
| Direct displacement | Footprint binding and total Δ per vertex | B can leave the original lift rays without requiring a second authored mesh. |

In the old controls a contact locks the **extra lift** to zero. A true on-surface attachment
also requires zero clearance. Keep uniform clearance, elevation handles and
inflation pins separate. A pin changes thickness. A lift handle moves B.
A contact constrains neither the outer thickness nor the taper by itself.

Use the earlier placement experiment as the compatibility reference. Set
`r(t) = x²(3 − 2x)` with `x = clamp(t, 0, 1)`. Distances are shortest
edge distances on A. A handle has centre j, radius R and target h. For
each connected sheet evaluate

~~~text
gap[i]  = min over contacts k of (distance(i,k) − radius[k])
reach   = max(8 mm, sortedFiniteGaps[floor(0.88 × count)])
arch[i] = L r(gap[i] / reach)
fade[i] = r(gap[i] / 6 mm)
w[i,j]  = (R[j] / max(0.001 mm, distance(i,j)) − 1)² inside R[j], else 0
e[i]    = (arch[i] + fade[i] Σ_j w[i,j] h[j]) / (1 + Σ_j w[i,j])
~~~

With no reachable contact use zero arch and full handle fade. Inside
contacts the arch and fade vanish. With handles disabled both sums vanish.
Use finite nonnegative lifts, positive radii, validated material locations
and distinct control identities. Keep distances independent of current
lift. Cache them while the support metric and centres stay valid.

For compatibility the lab starts with guide vertex normals, diffuses them
32 times using `unit(n + unit(adjacency × n))` and normalizes interpolated
directions. On a refined footprint use S face bindings. Reject undefined
directions. Version the field and direction rules. The constants reproduce
one experiment and need scale testing before use as defaults across species.
Legacy clearance-only projects bypass this calculation entirely.

**Example.** On a flat footprint take a point outside the contact fade
with arch height 6 mm. A 10 mm handle at half its radius has weight 1.
The resulting elevation is 8 mm. With zero clearance, aligned outward
directions and 4 mm thickness, B is 8 mm and C is 12 mm above A. Changing
thickness to 7 mm moves C to 15 mm. B stays at 8 mm. At a contact centre
the extra lift is zero regardless of the handle.

### Fitting and inflation

When the fitter produces a valid indexed target T, retain `Δ = T − A`.
Verify the positions reconstructed from the stored field before scoring
the result. Storing Δ does not infer the target T or its correspondence.
Only when fitting the scalar controls, set `P = A + c n`. The best
independent outward lift is `max(0, dot(T − P, u))`. Show the remaining
position residual. With contacts and sparse handles the
fit may be worse. Start with contact suggestions and fit the global arch.
Use spatially separated residual peaks to propose handles. Recompute B
from the actual stored controls. Check every candidate for coverage,
attachment drift, signed depth errors, folds and crossings. More handles
can lower mean error while introducing inversions.

For the common one-sided case with unit inflation direction d, the
editable shape can be expressed as

~~~text
H[i] = amplitude(m) × shape(i, intrinsic, m)
C[i] = B[i] + H[i] d[i]
~~~

Keep the existing height strategy, smoothing, inflation pins, corrections,
minimum, field adjustments, reverse, spoke split and paired-side placement
rules with the rest evaluator. The equation illustrates the simple case.
The old lab used d = u. Production laws can use normals of B or their own
supported placement. Never apply clearance or lift again during inflation.
Resolve arrows, fields, FLOW and material samples through the same indices.

### Inflation construction and customization

Keep two parameter sets. **Construction** establishes a neutral reference.
**Customization** changes an individual relative to that reference. Hold
every customization control at identity during reconstruction. A reference
belly length and an editable length multiplier can coexist. The allocation
of individual controls and their response curves still need testing.

The proposed construction search compares compatible model presets on
the same B, inflation directions and measurements. For parameter selection
use a shape-preserving decimated copy of each posed anatomical component.
Keep A, B, topology, placement and ray identity fixed during this step.
Compare the final shell to the full-resolution reference. A preset can describe
longitudinal shape, taper, transverse asymmetry and relative thickness.
Resolve dimensions in the current material coordinates. Record the chosen
model, concrete construction values, reference depth and version so a
library edit cannot change an accepted reconstruction. Keep graph directions
and optional measured detail with the reference. Evaluating a candidate
must leave the project, relaxation and the user's sliders untouched.

Check manifoldness, topology, intersections, bidirectional surface error
and volume drift before using a reduction. Check ray coverage and interval
changes separately. A small surface error can move the first entry or last
exit across a gap. Flag inconsistent measurements before accepting detail.
If simplification fails, report the affected component and retain its source.
The [component and decimation study](../tools/experiments/inflation_base/SHAPE.md)
uses provisional thresholds. Preserve the original evidence for attachments
and microfeatures. Changing the inflation fitting resolution does not
authorize silently reconstructing another base.

The [preset study](../tools/experiments/inflation_base/PRESETS.md)
supports retaining measured thickness when the procedural profile misses
the shape. Store one authoritative neutral field, either directly or as
the profile plus a correction. Do not add both. Verify the reconstructed
shell against the target and recheck safety before acceptance. A low
profile error alone cannot certify a fit.

Customization may vary size, fullness, length, peak, definition and regional prominence
around the reference. It must never rerun the preset search. At identity
recover the accepted neutral field. For global gain multiply the complete
neutral thickness, including its detail, once. Zero gain helps inspect B.
Authors need no zero-gain workflow.

#### Definition and regional hypertrophy

**Definition** is a generic morphology parameter for any reconstructed
VCP in the experimental editor. At zero, reproduce the result of the other
controls exactly. At positive values, accentuate existing local relief on
the neutral outer surface along the inflation rays. Keep the rim at its
pre-definition positions and preserve the signed volume of the closed
shell evaluated with all other edits. A flat plate stays flat. This
control neither identifies tendons nor creates missing anatomical folds.

**Regional hypertrophy** allows multiple independent edits with signed
strength. A band uses normalized longitudinal position and width. A spot
uses a tapped outer vertex, its corresponding material vertex on A and
a radius along the footprint in mm. Preserve each region independently
through selection, editing, removal, undo and recipe replay. Combine the
contributions before applying definition. A spot must stay anchored when
the author changes size or definition. The trial uses material coordinates.
Assignment to MCS branches remains open.

Keep neutral thickness, stored relief and the authored parameters separate.
Derive the relief once at construction. Store it with new recipes and
support previously saved single regions. The live preview, checked shell,
guide validation and recipe replay must use the same morphology evaluation.
Comparing to neutral must leave edits intact. The volume constraint applies
to the shell before guide clearance. The [Studio trial](../tools/experiments/inflation_base/editor/README.md#definition-and-regions)
records the experimental settings, measured outcomes and limits.

### Base and thickness smoothing

**Correct the fitted rim during construction.** Keep the unmodified fit
available. Look for sharp turns introduced between A and B and inspect
the reference along the incident edges. For a single missed ray between
reliable observations, try interpolating depth on its original line. For
a measured jump between occupied intervals, try projecting a point on the
neighboring chord onto the full posed reference. Recompute the projection
direction if the point changes lines. Preserve vertices, edges, faces and
material parents. Leave ambiguous runs and unsupported changes alone.

Require smoother local turns and lower sampled mean and p95 edge distance
to the source with no increase in sampled maximum distance. Reject invalid
projections, reversals, collapsed triangles, boundary crossings and
self-intersection. An approved candidate becomes the input to the pinned
interior filter. Apply authored handles afterwards. Do not repeat fitting
or correction during customization or recipe replay. The normal shell
checks and guide audit still apply. See the [experimental rules and results](../tools/experiments/inflation_base/editor/README.md#selective-rim-correction).

Use [the base experiment](../tools/experiments/inflation_base/SMOOTHING.md)
as a comparison. Start with one median projected edge of Hessian smoothing
on fitted depth, holding the chosen rim fixed. Also offer the raw fit. Recompute
the required height from the moved base to the measured outer hit.
The input footprint, topology and projection lines stay fixed during this
filter. An authored lateral move requires fresh measurement on its new line.

Use area-weighted thickness error to shortlist compatible presets. Evaluate
the actual closed candidate against the full posed mesh in both directions.
Report signed volume drift and outer bending alongside error. Keep the
selection policy visible. A single scalar score cannot certify anatomy.
Optional detail must come from measured samples and remain separate from
authored elevation. A preview interval with no observation supplies no
evidence for a local correction.

Use the [falloff study](../tools/experiments/inflation_base/FALLOFF.md)
to compare the raw profile with constrained smoothing inside a boundary
band. Keep its endpoints fixed. A half-radius band with a smoothing length
of half a median projected edge is a trial setting. Record the selected
rim thickness, band and filter. Recheck volume and outer shape. The study
values of 0.1 mm and 2 mm are experimental choices. Neither is a universal
anatomical thickness.

### Guide transition

The rim closes the two tissue panels. The guide returns to unchanged
material at the outer limit of its affected region. For a direct shared
boundary with a stationary guide, require Δ + H d = 0 there and compatible
edge subdivisions. Zero H alone leaves the elevation intact.

Keep the guide topology for ordinary composition. Scatter material motion
onto the support, extend it into a transition band, resolve clearance and
audit the complete guide against skeletal sources and participating tissues.
The fitted detail field and guide clearance solve have independent purposes.
The latter stays mandatory until a verified replacement exists. All ten
experimental G2 proposals failed before clearance and passed after it.
The one-pass objective applies to cached geometry evaluation. Safe one-pass
checkpoint publication remains an open performance goal.

### Editing stored elevation

A normal edit preserves both tangential components. Unlocked pointer
motion preserves the normal component. Use the local footprint normal
for this control. The earlier scalar lab's smoothed lift direction and
nonnegative lift limits are specific to that compatibility mode.

**Proposed editing rule.** Freeze the accepted field Δ₀ and the
control contribution E₀ at gesture start. Preview `Δ = Δ₀ + (E − E₀)`
from that snapshot for every change to clearance or lift. Commit the
resulting total field and control settings together. Cancel restores both.
Moving a hard attachment requires explicit constraint validation. Do not
flatten an existing fitted region just because a handle was selected.

## Fill Region

The [experimental Studio](../tools/experiments/inflation_base/editor/README.md#extended-fill-region)
implements group inputs, clipping planes, intermediate sections, protected
sight lines and rebinding on the effective guide. Its
[latissimus trial](../tools/experiments/inflation_base/editor/README.md#right-latissimus-dorsi-study)
covers a single mixed footprint and records the remaining projection,
clearance and coverage limits. Native integration below remains proposed.

**Reuse the existing editor and keep the hand path intact.** Its current
chain is an ordered parent-to-child path of SCPs, with an extent at the
first joint or a fraction of path length. Adjacent enabled paths contribute
clipped padded hull prefixes. The individual hull, common batch, disjoint
path and matching mirror rules remain in force for saved skeletal chains.

The proposed extension lets the editor list different inputs in order.
Reuse **Fill between**, ordering, extent handles, preview and **Clear fill**.
The geometry for each row can come from different sources.

| Input | What the author chooses | Geometry available to the fill |
| --- | --- | --- |
| Chain | Existing base, tip and extent | Existing prefix including continuous cut intersections. |
| Group | Several already available SCPs and optionally a clipping plane | Selected parts of evaluated physical hulls, including the chosen mirror instances. No fabricated parent-child links. |
| Guide region | A supported portion of the current checkpoint | Bounded surface samples with a validated join to the current guide. An open patch alone cannot serve as a closed solid. |
| Intermediate section | Optional section inside an enabled gap | Ordered spatial outline. Start from a slice of the initial hull and edit position, width or depth in its local frame. |

The first proposed extension needs groups and an intermediate section.
The guide-region input is a later candidate for mixed spans. Whether the
editor should present every chain as a list of groups remains open. Preserve
the distinction between a skeletal path, whose order determines a cut,
and a set of contributors, whose enumeration must not change the result.

### Construction

1. Resolve explicit source identities and instances from the selected
   checkpoint and its predecessors. Freeze evaluated positions, frames,
   clipping settings and revisions. Reject missing, ambiguous or future
   inputs and dependency cycles. A membrane fill reads earlier sources
   without moving them into a new skeletal batch.
2. For an enabled pair of support point sets U and L, start with the
   convex hull of their union. To preserve a narrower section W, construct
   `hull(U ∪ W) ∪ hull(W ∪ L)`. Extend pairwise across ordered sections.
   Two hulls must join without a gap or double wall. A single convex hull
   discards interior points and cannot express an inward waist.
3. Use the existing enclosure worker where applicable. Distinguish
   contributor Qhull passes from the bridge solid operation. At the
   inspected revision the worker builds bridge solids with Manifold from
   clipped padded geometry. Union enabled fills with the appropriate
   guide geometry, remesh and run the required enclosure checks. Keep
   original physical colliders and contributor provenance. A fill seed
   neither adds a physical organ nor counts as extra muscle thickness.
4. Validate the exterior, protected openings and joins before drawing or
   fitting on S. A disabled link omits its bridge. Closely padded neighboring
   hulls can still touch. If an intended opening closes, flag it for repair.
   Reject a disconnected, folded, degenerate or self-intersecting result.
   Limit effects to the intended region and its verified transition.
5. Bind A to S. Build a transfer from footprint material to the guide
   update, including clipped boundary samples. Use the existing material
   correspondence and guide composition boundary. An identity scatter
   is valid only for verified matching guide indices. A new fill requires
   a new binding before incremental replay can begin.

### Cases that distinguish the behavior

- **Hand and foot.** Keep the existing cut, order, enabled gaps and mirrored
  instances. Test first-joint cuts and the saved manual example with chain
  2 at 67% and gap 3–4 disabled. Preserve the contributor mask and original
  audit. Extra controls are optional.
- **Abdomen.** In the six-batch study use G4 or later for the hips. In a
  comparison copy omit the intestinal envelope from the initial build.
  Choose lower ribs and xiphoid, then both hip bones. Adjust a waist
  section if needed. Replace the recess under the wall. The earlier guide
  stays intact in history. Retain one exterior without a buried duplicate.
  The shared midline can be located on the resulting support. Do not
  require a spatial linea alba path or add the organ volume again.
- **Latissimus dorsi.** Preserve existing support over the back. Limit the
  span near the arm and preserve the externally accessible axilla. A
  convex hull of the entire torso and humerus is inappropriate. Confirm
  source completeness, pose and both attachments first. If the available
  hulls cannot preserve the opening, expose the failure. There is no
  verified automatic construction for this case.

## Attachment pairs and architecture

**Design contract for Direct Membranes.** The author specifies which
regions exchange force and how they connect. The application proposes
a smooth local axis through the intervening material. The primary use
is skin topology. The field describes a plausible *projected* fascicle
arrangement on a static sheet. Its definition belongs to the Membrane.
No muscle database, individual fiber objects or surface striations are
required. A VCP consuming the Membrane supplies the neutral panel and
any thickness-dependent inputs to its own evaluated field.

### What is authored

| Record | Meaning |
| --- | --- |
| Attachment region | Stable ID, material side and an ordered rim arc, a path along a sheet or a bounded patch. Retain A face provenance and barycentric samples, loop or region orientation and any explicit reference to a contributing structure and instance. A tendon or aponeurosis can be drawn as a region without its own mesh. |
| Attachment pair | Stable ID, origin region ID, insertion region ID and the connected material area assigned to this connection. The whole connected sheet is the default for a single pair. A region can participate in several pairs. Reversing a pair swaps its roles and reverses its oriented flow. |
| Architecture | Versioned family with its resolved pair memberships, partitions and any shared tendon bands. Store the actual choices, including the support for the solve, thickness policy, any additional evidence and its units. A library change cannot reinterpret an accepted definition. |
| Direction source | Keep existing arrows or choose pair guidance for topology. Preserve the source and scope of any explicit local override. Show which source is active. Retain the authored alternatives when switching. |

Attachment labels describe **connectivity**. Placement contacts still
constrain elevation. Fill inputs still establish support. Reuse a contact
as the basis for a region only by explicit selection. Neither an origin nor
an insertion forces zero lift, zero inflation, a pin or a gap closure.
An internal tendon band need not touch the guide. A thickness band, MCS
terminal or coincident piece of bone alone establishes no connection.

### Architecture choices

| Family | Minimum information | Construction rule |
| --- | --- | --- |
| Parallel | Two opposing extents across one strip | Distribute flow over both ends. Allow the axis to turn with the strip. |
| Convergent or fan | A broad region paired with a shorter one | Conserve total flow between unequal extents. Preserve the breadth of the fan instead of collapsing an extent to a point. |
| Unipennate | Opposed attachment bands, one along a tendon, and the occupied side | Solve on that side between the bands. Keep any measured out-of-plane inclination separate. |
| Bipennate | One shared tendon band and two opposite compartments | Pair each outer region with its own side of the band. Solve the compartments independently. |
| Multipennate | Several bands with explicit adjacent pairings | Resolve each occupied interval separately. A neighboring band is a separator unless named as an endpoint. |
| Segmented | A set of pairs with their material partitions | Apply each partition's chosen family. Keep the footprint and outer surface continuous across internal boundaries. |
| Circular | Closed inner and outer boundaries of an annulus | Treat the loops as radial limits. Use the tangent to levels between them. No artificial origin, insertion or longitudinal seam is required. |

These families specify arrangements of regions and constraints. Selecting
a different family with identical constraints cannot reveal hidden anatomy.
For example, a serratus-like sheet can have several rib regions paired with
different parts of the same scapular border. One region may be subdivided
to express two destinations. The operation must preserve the pairings.
Pooling every origin and insertion in one solve permits unintended links.
Do not split the Membrane or create separate VCPs solely to express them.

### Proposals and corrections

1. Start with explicitly supplied attachment labels and the selected
   checkpoint. In reconstruction, transport source annotations through
   docking and retain their provenance. Use nearby contributing surfaces,
   connected contact extents, outline shape and graph terminals as evidence
   for candidate regions. Exclude unsupported or obstructed matches.
2. Suggest compatible pairs and families. Show endpoints, extent, assigned
   area, supporting evidence, unknown partners and competing matches.
   Missing deep anatomy remains unknown. The author can draw an internal
   band or choose a different pairing without supplying an extra mesh.
3. Let the author extend, trim, split, swap or reassign a region on A,
   B or the displayed panel. Map hits back to A. Support selecting a
   whole existing arc in one action. Keep unaffected regions and IDs.
   Flag a stale or ambiguous binding for repair. Never silently repartner.
4. Compare the proposed axes with the reference and inspect coverage.
   Permit a local arrow for a deliberate exception. One curve may guide
   a broad region. Sample density belongs to the evaluator. Avoid asking
   for duplicate parallel strokes. Unassigned material is shown explicitly.

Each enabled connection needs positive, disjoint endpoint extents on its
assigned material and a valid route within that material. Two connections
can share boundary vertices. Require an explicit partition or separate
layer for conflicting area claims. An unsupported layered crossing must
be reported. Do not average crossing axes into a third direction. Keep
ordinary holes, gaps and intended unassigned material intact.

### From attachment pairs to FLOW

Use the [calculation and evidence](../tools/experiments/inflation_base/DIRECTIONS.md)
as the initial experiment. Construct on a neutral material sheet and
record per-face tangent coordinates, coverage, pair identity and diagnostics.
The reference can be A or B. Bind the result to the exact ordered material.
If neutral thickness participates, evaluate it first with the existing
inflation strategy. Pair generation cannot read its own output via inflation.

Keep the following four quantities separate.

| Quantity | Contract |
| --- | --- |
| Inflation direction d | Moves B to C. Attachment edits leave d, Δ, thickness, clearance and the accepted guide unchanged. |
| Longitudinal progress | Ordered coordinate used by existing inflation laws. Preserve valid arrows, strip checks, branch order and the current hole rules. A potential or a circular axis alone cannot replace a required arrow. |
| Fascicle direction | Tangent line with 180° symmetry. Keep the oriented origin-to-insertion sign where applicable. A 90° difference here is significant. |
| Topology orientation | Tangent cross with 90° symmetry. Derive after transport onto the selected accepted Rest panel. Explicitly routed paths remain a separate authoring decision. |

In pair mode, provide orientation samples over the covered material through
the existing topology guide boundary. Preserve explicit paths and their
validation. Do not turn visualization traces, pair boundaries or MCS edges
into mandatory edge chains. Replace overlapping generated guidance within
an explicit override's scope. Prevent samples leaking across nearby folds,
other layers or omitted faces. Keep the generated field ineligible for
publication if the consuming adapter cannot preserve its material domain.
Report FLOW availability independently of guide and shell acceptance.

## Integration and ownership

Source landmarks below refer to the inspected local `main` at `9e3ea484`.
The research branch predates some of these modules. These are proposed
responsibilities for implementation on the delivery checkout.

| Owner | Contract |
| --- | --- |
| Core material and source policy | Extend the existing Direct Membrane with optional placement and fill settings. Keep source references, contact bindings and handle parameters immutable and versioned. Validate units, eligibility and local invariants. Preserve existing inflation IDs and defaults. |
| Application commands and drafts | Draw, mesh import, API, edit, preview and commit use the same preparation and installation operations. Keep `guide_paint.prepare` and `install` as the shared boundary. Extend the input with a resolved support revision and placement. The mesh adapter supplies loops, interior, protected samples and settings. |
| Support preparation | Resolve G and the optional fill to S with a revision, material provenance and diagnostics. The existing chain resolver retains its rules. Group selection and section construction are independent policies. Use one validation and publication lifecycle. |
| Membrane geometry | Use one operation to resolve procedural or stored Δ and apply it to A in preview and reevaluation. Return A bindings and B geometry together. Preserve winding, loop and triangle identity. Material lookup stays on S. |
| Direction construction | Core owns region identity, pairing and family invariants. The application resolves immutable compartment inputs for a shared construction operation. Geometry workers return fields and located failures. Keep family-specific constraints outside the common solver, lifecycle and UI. |
| Topology capture | Extend the Direct Membrane branch of `skin_topology_capture` and `membrane_flow` to consume the selected guidance. Leave explicit arrow validation in `membrane_field`, `membrane_preparation` and `tissue_operations` intact for existing consumers. Select geometry adapters at the application composition boundary. |
| Tissue evaluation | `membrane_preparation` consumes the matching accepted B. `membrane_strategies` owns the baseline per side. `membrane_inflation` and `membrane_placement` retain the common finish and panel assembly. A fill is independent of inflation law selection. |
| Guide and skin pipeline | `guide_contributions` resolves material against S, including fill-generated faces. `outer_guide` composes motions for the same support and the existing auditor validates the whole candidate. Keep accepted Base, Rest, Final and downstream material revisions coherent. |
| Desktop, headless and storage adapters | Map the same inputs and diagnostics to the existing editor, API and project codecs. UI controls submit intent. Preserve the current Session history, coordinator and automatic versus manual evaluation semantics. |

At the composition boundary provide the existing geometry worker and
enclosure builder to the application. Keep native handles, file layouts
and Qt state outside the material rules. Use owned immutable snapshots
and return geometry plus provenance or a typed failure. Reuse existing
registries and command dispatch. No muscle-name dispatch, new scheduler
or second rest evaluator. The [review](review/2026-12-20-anthroforge-pattern-review.md)
identifies the concrete integration risks and tests.

Keep new and changed functions within 15 physical lines, with one
meaningful responsibility each. Share the placement calculation between
preview, accepted evaluation and reconstruction scoring. Keep scenario
names, study constants and fixed atlas coordinates out of production
dispatch. Test the core field on small synthetic patches, the adapters
on real saved material and the workflow through both UI and API.

### Support identity and material coordinates

The current application resolves a Direct Membrane against the guide at
`support_layer`. A filled membrane must also resolve the **effective
support generation**. A matching vertex or face count cannot prove that
two supports share material. Carry S's identity, topology and revision
with the binding. Keep the support-to-base mapping available to the
following operations, even when no fill is present.

| Operation | Coordinates to use |
| --- | --- |
| Draw, edit, snap, dock and cut | S for the surface query. Attach the resulting controls to material samples on A. Reject hits on the wrong side of a fold. |
| Placement handles and lift distances | A, before clearance or elevation. A drag on a displayed panel maps through its material triangle and weights. |
| Direction, longitudinal progress and FLOW | Locate on the support sheet. Transfer through matching triangle corners into the accepted rest geometry. Preserve each strategy's existing domain. |
| Physical rim distance, surface operators and panel normals | B for rules that depend on placed geometry. Extend the existing clearance check for rim distance to any nonzero displacement. |
| Compose guide and validate | Resolve accepted Base-to-Final material against S. Carry unaffected guide material through the fill join. Include all later consumers in the same invalidation chain. |

### Lifetime and publication

- The Membrane owns its fill recipe even when created without a VCP. The
  application retains its internal support for editing. Only an evaluated
  contributing VCP publishes an outer guide. For peers, compose only if
  the effective support and correspondence agree. Deduplicate identical
  fills on the same input. If peers require incompatible supports, report
  the conflict and let the author order the contributions. Avoid implicit
  reordering or independent updates to incompatible vertex arrays.
- Drafts own provisional placement, repairs, fit evidence, reference meshes
  and candidate arrays. Capture the input revision at dispatch. Discard
  stale or cancelled worker output and release temporary geometry. Accept
  only a candidate matching all revisions and checks. Keep the last valid
  checkpoint visible with a pending or failure indicator.
- Applying fill in the editor changes the draft. Cancel restores the prior
  draft. Clearing a fill rebinds to G only after successful validation.
  Keep one undo step for approval of the complete selection. Undo restores
  the editable import, redo consumes it again. Never install a partially
  accepted selection after one member fails.
- Save persistent source identities, checkpoint bindings, paths, region
  selection, section frames, correspondence version and field controls.
  For explicit displacement, record the field, its frame, units, precision
  and binding to the ordered footprint topology and reference generation.
  Validate dimensions, finite values and correspondence before use.
  A rigid frame change rotates or reflects vectors without translating them.
  Verify mirror winding separately. A nonrigid edit needs a tested transport
  rule or a rebind. Never blindly reuse world vectors on a changed support.
  Keep accepted material and derived caches keyed by their actual input
  generations. Never rely on raw clipped vertex IDs across remeshing.
  Project save and recovery omit provisional imports. Older projects with
  no optional fields keep their original behavior. Reject unsupported
  versions, broken references and unknown strategies explicitly.
- Changing extent, support or topology invalidates dependent bindings.
  Rebind using verified provenance and material coordinates. Preserve IDs
  of surviving edits. Mark lost contacts, handles, arrows, paired regions and mirrored
  supports for repair. Transfer explicit vectors only through verified
  material correspondence. Preserve the previous accepted field when
  transfer fails. Do not silently drop or snap controls across a fold.
- Save the accepted direction definition, reference identity, partition
  bindings and selected source with the Membrane. Key a prepared field by
  definition, solver and material revisions, plus the neutral inputs it
  actually reads. Share only identical inputs. Rebuild a missing derived
  cache from accepted data without requiring the anatomy mesh. Version
  recipe extensions. Old projects and Studio recipes retain their behavior
  without synthesized pairs. Unknown families, dangling IDs and incompatible
  versions fail explicitly. Commit a direction edit in one undo step.

### Construction and customization

The existing workflow selector retains its role. The proposal separates
the work that can be reused from the conditions that invalidate it.

| Change | Required work |
| --- | --- |
| Add, remove or change fill sources, extent, gap or section | Reconstruct affected support, rebind the footprint and invalidate dependent outputs. No changes to earlier checkpoints. |
| Edit outline or interior | Reclip on the same valid support, recover controls, rebuild material transfer and replay dependents. |
| Edit displacement, contact or elevation handle | Reuse S and A where valid. Update affected distances and vectors, recompute B and dependent tissue. Recheck joins and clearance. |
| Edit attachments, partitions, architecture or its neutral inputs | Rebuild affected fields and invalidate dependent topology guidance. A direction-only edit never rebuilds support or refits inflation. Check shared region dependencies and both mirrored instances. |
| Customize on verified matching material | Reuse reference tangent coordinates and lift into the current panel when FLOW is requested. No pair inference, field solve, tracing or path optimization during customization. Preserve ordinary downstream validation and topology scheduling. |
| Change thickness or profile on fixed support | Reuse S, A, B and bindings. Reevaluate the chosen height law and apply indexed displacement once. No support construction, AVBD enclosure solve, docking, ray fitting or reclip for this VCP. |
| Change pelvis angle, rib volume or an earlier VCP | Reevaluate dependencies. Reuse verified material transport when applicable. Revalidate the changed support and descendants. Report rebuilds or ambiguous binding. Inflation-only timing cannot predict this cost. |

For the fast path cache support and geometry-dependent operators at
construction. The one-pass target concerns applying a prepared displacement.
Measure law evaluation, validation, recovery, peer composition and all later
checkpoints too. A law requiring a field solve needs separate timing.
A matching cache key includes support and source revisions, physical
instances, geometry and topology, fill recipe, construction policy and
material generation. Include the placement source and its revision in the
base key. Inflation controls stay out of the base key.

## Evidence and decisions to test

The [study record](../tools/experiments/inflation_base/FINDINGS.md)
distinguishes observations from proposed explanations. Its [solver
notes](../tools/experiments/inflation_base/README.md) define the screens.
All numbers below refer to supplied geometry. No case is a built-in rule.

| Evidence | Consequence |
| --- | --- |
| [Placement replay](../tools/experiments/inflation_base/FINDINGS.md#footprint-and-elevation) reproduced 14 settings exactly. Adding handles reduced latissimus mean lift error from 8.80 to 5.50 mm while turned faces rose from 0 to 291. | Exact replay is testable. Enforce orientation and coverage independently of residual error. |
| [Vector replay](../tools/experiments/inflation_base/FINDINGS.md#direct-vector-replay) reproduced 20 bases on their original footprints within 0.0000042 mm with float32 vectors and float64 addition. | Retain fitted vectors directly. The 11.59 mm median p95 from the scalar comparison measures loss from imposing fixed lift rays. |
| The unrestricted posterior deltoid comparison lowered shell p95 from 17.41 to 0.86 mm with C held fixed. The best outward scalar encoding of that same B on its original footprint still had 19.81 mm indexed residual p95. | Indexed position and shell errors measure different quantities. The posterior gap, registration and missing tissue remain unresolved. |
| [Six-batch comparison](../tools/experiments/inflation_base/CHECKPOINTS.md) produced 11 passes in 61 automatic fixed-pose cases and five in eight controls. Serratus had one disk on G1 and split at G2. | Compare before and after obstructions. Fixed pose isolates checkpoint effects. Repeated controls and unsuitable stages preclude an import success rate. |
| The external oblique opening depended on a local ray gap limit. An infraspinatus fragment depended on inward-only hits, graph preparation and docking. | Trace cut decisions. Never globally discard inward hits or close all holes. Check the deformed target against its original. |
| [Sartorius](../tools/experiments/inflation_base/SARTORIUS.md) gained connectivity from support. All 20 automatic footprints failed the global ray family. Both halves passed separately in the five docked G4 cases. | Separate lower-layer support, footprint selection and projection feasibility. The saved outline was viable. Joining the halves still needs testing. |
| Latissimus retained 61.33% of the source faces, with 15,854 intersections after posing. The saved G2 outline gave 11.41 mm shell p95. | The mixed span is a design case. This trial cannot establish the cause of failure. |
| [Shoulder subtraction](../tools/experiments/inflation_base/FINDINGS.md#what-the-shoulder-gap-can-establish) left 80.36 cm³ of 137.87 cm³ unassigned after mapped structures were removed. | Treat the remainder as uncertainty in the model. Its size provides no anatomical label or default lift. |
| [Abdominal hulls](../tools/experiments/inflation_base/FINDINGS.md#abdominal-fill-experiment) measured 266.9 mm and 213.5 mm at the same height. The second used a manually narrowed section. | Pairwise hulls can preserve a waist. Automatic placement, downstream guide validity and speed remain unverified. |

### Projection and safety

The unrestricted fitter tests one parallel or diverging projection on a
disk. It requires positive signed projected face areas, a simple projected
rim and sufficient distance from the projection centre. The reasoning
uses the boundary conditions in [Lipman’s bijective mapping work](https://arxiv.org/abs/1310.0955).
Those conditions concern the projected sheet. They do not certify an
arbitrary elevation field, adjoining patches or the surrounding guide.

Investigate smoothly varying directions along MCS and overlapping local
projections on the same frozen support and target. Preserve a unique
position and inflation vector on each shared vertex, continuity along
edges, orientation through transitions and a valid boundary. Test remote
self-intersections and the joined inflated shell. A diagnostic cut at a
fixed project height must never become an anatomical rule. Retain the
global solver as a control. Mark unsupported domains explicitly without
weakening ordinary Membrane support for holes.

A paired panel models one occupied interval per material sample. Detect
separated layers and report the enclosed gaps. When approximation would
bury an opening or consume a later attachment, require another domain,
separate approved regions or a different construction. A representative
outer contour can suffice when enclosed material has no later use.

### Acceptance and qualification

| ID | Check and pass condition |
| --- | --- |
| BASE-1 | Without explicit vectors or lift reproduce the legacy patch and signed clearance in both orientations. With zero Δ require A = B. Check every face, rim, parent and material sample. |
| BASE-2 | Use the 8 mm example, contact-only, overlapping contacts and a component without contacts. Verify zero extra lift on contact, independent thickness edits, inactive handle restoration and replay without a source mesh. Invalid radii, missing centres, nonfinite fields or unknown versions must fail visibly. |
| BASE-3 | Change support connectivity while retaining face count. Reject stale bindings. With elevation and zero clearance, verify rim distance uses B, handles use A and FLOW lands on the intended panel. Repeat on a mirrored filled face. |
| BASE-4 | Save and reopen lateral, normal and mixed displacements without the source or a stored B. Recover positions to the declared precision. Verify clearance is applied once, lift edits retain lateral components and thickness edits leave Δ unchanged. Reject stale, nonfinite and mis-sized fields. Test rigid transport, reflection, failed rebind and undo. |
| BASE-5 | On one footprint use a zero-offset attachment and elevations of 5 and 15 mm at the same branch progress. Rotate, translate and uniformly scale the support by 1.2. Verify 0, 6 and 18 mm, rotated lateral displacement with the same scale, and exact restoration within stored precision on return to the reference. Repeat without arrows. |
| BASE-6 | Start locked. Verify wheel and numeric edits agree, mouse movement cannot change lateral coordinates and inflation stays unchanged. Unlock, drag in both tangent axes, adjust the normal with the wheel, then relock. Retain all three components through undo, redo and reopening. |
| FIT-1 | Feed identical loops, interiors, support and settings through draw, API and import. Compare material correspondence, B and downstream placement. Reopen the accepted project without the reference. Check multi-region approval, mirroring, undo and redo. |
| FIT-2 | Use withheld samples for both shell distance directions and base distance. Report coverage, excluded components, landmarks, separated ray intervals, attachment error, silhouette and drift. A lateral-only shift on a flat patch must replay through Δ. The scalar approximation must report the lost shift. |
| FIT-3 | Recover a known preset on a synthetic sheet. Reject missing evidence, report incompatible models, and compare the neutral shell on fresh samples. Edit gain and restore identity. Verify construction settings, base, accepted detail and family selection survive save, reopen and removal of the source. Check that customization invoked no search. |
| FIT-4 | Account for every cleaned source face exactly once across connected pieces and keep the same atlas identity. Compare original and reduced targets on identical rays. Reject a crossing reduction even with small surface drift. Detect a lost interval and a new one across a gap. Verify full-resolution scoring and unchanged A and B. |
| DIR-1 | Draw and import the same pairs. Compare partitions, field, ID stability and diagnostics. Test one strip, unequal ends, one-sided and shared tendon bands, repeated compartments, segmented pairing and a ring. Reversing an ordinary pair reverses flow while preserving its axis. |
| DIR-2 | Reject zero extent, overlapping ends, wrong side, unpaired components, a broken ring, unsupported crossings and stale bindings. Keep gaps and holes. Report ambiguous or stationary samples. Verify shared endpoints never permit cross-compartment flow. |
| DIR-3 | Compare transported axes after rotation, scaling, shear, mirroring, fill edits, collapse and restoration. Verify neutral replay, save without source, undo, cancellation and legacy arrow-only projects. Count zero field solves for fixed-material customization. |
| DIR-4 | Confirm a pair-only edit leaves inflation, guide and arrow eligibility unchanged. Check the captured sample domain, explicit routes and override precedence. Measure 180° axis error separately from 90° quad error. Inspect final connected rows, folds, crossings and geometry at matched topology budgets. |
| FILL-1 | Rebuild saved hand and foot controls and the disabled-gap case. Verify gap intent, contour, contributor IDs and mirrors. Compare no-fill, single hull and two-hull abdominal variants on the same no-organ input. Inspect anterior, lateral and posterior sections and ensure no duplicate buried wall. |
| FILL-2 | Exercise a mixed supported span and an intentionally open axilla. Reject a future contributor, a cycle, mismatched mirrors and incompatible peer supports. Verify no duplicate fill when several outputs share the same support. |
| SAFE-1 | Reject collapsed or reversed triangles, boundary crossings, self-intersections, invalid shell joins, unintended closure, failed clearance and lost material. Audit the full resulting checkpoint on each accepted change. Preserve the previous accepted result on failure. |
| SAFE-2 | Reproduce the four diagnostic gains 0, 0.5, 1 and 1.5. At zero inspect B alone and the guide. Include intermediate gains and a return to the original parameters. Sampled passes give no guarantee over a continuum. |
| LIFE-1 | Change the checkpoint or draft during a job, cancel, clear fill, delete and undo. Stale work never publishes. Verify cache invalidation on rebind, save and reopen, no changes to earlier stages and no dependence on provisional assets. |
| COST-1 | Instrument fixed-support edits. Require zero fill rebuilds for local inflation changes. Measure add/remove, full construction, inflation, pelvis and rib edits separately on matched hardware and geometry. Record preview, total accepted latency, failure counts, downstream rebuilds and repeated-run spread. |

Apply [C1–C4 and A1–A5](tasks/guide-support-criteria.md) to both workflows.
Measure setup choices, references needed, corrections, exceptions and repairs
after edits. Preserve responsiveness. The percentage bands in the criteria
remain discussion ranges. The experimental 0.061 ms median indexed update
excluded validation and downstream work. The earlier 2 mm p95 and 5% gap
screens remain study diagnostics. Product tolerances require separate
qualification against the accepted shape and guide criteria.

### Implementation order

1. Establish footprint-only parity, direct vector replay and the existing
   scalar controls on the Direct Membrane path. Include the failure cases.
2. Test fill on the hand controls and an abdomen without organ support.
   Establish a valid mapping from S to the cumulative guide before enabling
   changed topology. Verify partial spans independently.
3. Capture fitted vectors in the import preview and compare reopened
   results with the fits. Investigate curved projection where needed.
4. Qualify attachment bindings, compartment solves and panel transport
   independently. Compare output against known fascicle observations and
   the final skin topology before enabling generated FLOW by default.
5. Qualify downstream correspondence, mirroring, history, skeleton edits,
   customization costs and cross-species authoring before release.
