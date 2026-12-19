# Authoring and evaluating support

[Decision and priorities](README.md) · [Anatomy](anatomy.md) · [Shape equations](patterns.md) · [Evidence](evidence.md)

The [criteria](../../tasks/guide-support-criteria.md) apply to each use of a pattern.
These are proposed inputs, update rules and cost estimates for design review.
They do not assert that every recipe has an editor or a production evaluator.
See [reconciliation](reconciliation.md) for the calculation from an edited
parent to a dependent VCP, and [timed replays](measurements.md) for the
cost of evaluating the field, resolving contact and checking the result.

## What the author has to do

**A1–A3.** Capture intent once per family and reuse the selection or profile
when it repeats. The table lists independent decisions in a typical case.
Finding a matching donor, placing it in the correct pose and resolving
ambiguity are part of the work. A supplied mesh can eliminate the need to
draw a profile while still requiring those decisions.

| Pattern | From scratch | With supplied data | Knowledge and recurring work |
| --- | --- | --- | --- |
| R · structural | Choose parent, axis and end sections or draw a shell boundary | Fit the existing graph where appropriate, inspect holes and side | Shape and rigid parent. Reuse a section, place each distinct part |
| J · spacer | Select two facing surfaces and choose disc, rim or wedge | Fit matching loops to the two surfaces, inspect rotation and thickness | Identify the articulation. Repeat along an ordered chain with skips |
| S · span | Select rails or an ordered row, choose side and one shared crown | Fit boundary rails and a residual profile from the sheet or neighboring shapes | Know which intervals are closed and which stay open. Only exceptions need new profiles |
| M · deeper muscle | Choose lower checkpoint, footprint and inflation profile | Use an imported reference to estimate a footprint and thickness, inspect its deep side and shell | Know stacking order and attachment regions. Separate independently variable bellies |
| T · cord | Pick ends, required turns and section size | Fit center curve and sections. Confirm branch junctions or turns | Identify routing side. Share a route in a bundle |
| P · pad | Pick region or centers, extent and peak | Fit low-order height kernels from the excess thickness over an accepted base | Identify compartment limits. Mirror or repeat where appropriate |
| V · core | Pick bounding structures, section sizes and volume behavior | Reuse a closed donor graph or fit the outer envelope of supplied contents | Identify which lobes share a space. One core may serve many later VCPs |
| I · interface | Choose two regions and contact, slip or tether behavior | Estimate separations after alignment. Confirm the allowed motion | Know whether there is actual attachment. Usually omit a sliding label in rest shape |
| X · passage | Mark protected openings, connect them or identify the inner side | Recover boundary loops or a lumen and confirm connectivity | Identify intended holes. Preserve openings in repeats |
| D · omit | No extra geometry | Retain a reference if useful | Revisit when a consumer changes |

**A4–A5.** Store an edit to an instance in the local coordinates of the part
that owns it. Changing a shared profile should retain a corrected rib span,
a missing segment, a pad mask or an extra tendon waypoint. When a replacement
destroys that correspondence, flag the affected instance for recapture.
Do not silently snap it to the nearest structure. Measure first setup, a
repeat, one exception and one later body edit separately. Record corrections,
failures and active author time. A family that repeatedly requires manual
repair has failed its purpose even if generation is fast.

## Where computation belongs

The existing [guided VCP model](../../tasks/guiding-surface-vcps.md) supplies
the entity vocabulary. The implementation checks in [the baseline](evidence.md#implementation-baseline)
distinguish the current checkpoint behavior from these proposals.

**Construction.** Choose an input checkpoint and the intended side. Bind
anchors to owners and material coordinates. Fit any reference once. Cache
normalized parameters, neighborhood weights, masks and local corrections.
Resolve order as dependencies. Keep a shared support upstream of all consumers
that use it. Do not infer a layer merely from a pair of overlapping footprints.
If two parts require each other first, partition the region, aggregate the
parts or ask the author which relationship is intended.

**Customization.** For a triangle-bound sample, transport the anchor by
$x=\sum_{j=1}^3 w_j x_j$ with fixed barycentric weights. Evaluate offsets in
a fresh orthonormal material frame built from the same ordered anchors.
For a broader deformation, consider a sparse cage with weights fitted at
construction, following the precomputation principle of [bounded biharmonic
weights](https://igl.ethz.ch/projects/bbw/). Large frame rotations, inverted elements and collapsed
frames require checks. A local frame alone cannot prevent folding.

For each pattern below, n counts affected samples, k the maximum influences
per sample, and b the active spans or curve stations. Work estimates refer to
**evaluating geometry from saved bindings**. They exclude enclosure, collision
queries, repairs, downstream invalidation, rendering and validation. They
are not estimates of application latency.

| Pattern | Construction and stored data | Customization when bindings stay valid | Failure that changes the decision |
| --- | --- | --- | --- |
| R | Fit or import graph, choose closure and support side, bind rigid frame or sections | Transform each sample once, O(n), or use k-weight deformation, O(nk) | Shell seals an intended cavity or enclosure thickens it too much. Use X or separate stages |
| J | Match loops once with consistent rotation, register both owners, store wedge or bulge | Evaluate paired points and recompute local radial frame, O(n) | Crossing rails or insufficient joint space. Review parent pose before adding bulk |
| S | Sort selected pairs, sample matching rail coordinates, store exceptions and span masks | Reevaluate only affected rails, normals and interior samples, O(b+n) on a fixed grid | Rail order swaps, a triangle turns over or a gap closes. Split or recapture that span |
| M | Create guided source, fit normalized profile and editable modifiers, accept the earlier displacement | Reevaluate touched material rows, O(n) for a fixed profile or O(nk) for k local lobes | Multiple intervals, a buried layer or intersections. Revisit support and partitioning. A model requiring a new solve needs separate costing |
| T | Author route, fit sections and establish frame orientation at constraints | Rebuild frames along affected route and evaluate rings, O(b+n) | Route crosses an obstacle or collapses. A new turn is an authoring change |
| P | Fit centers, masks and local weights, store boundaries | Evaluate active kernels, O(nk). Reuse the local correction field | Contributions double count fat or spill into a neighboring compartment. Change mask or order |
| V | Fit sections or cage, store reference size, controls and any volume target | Update section areas and transforms, then samples, O(b+nk). Check achieved volume | A lobe crosses a hard boundary, changes topology or needs free fluid motion. Split or escalate |
| I | Identify region pair, contact side, slip bounds and local witnesses | Reevaluate bound witnesses, O(n). Sliding may require new proximity queries | Witness loses validity. Refresh locally and validate both surfaces, or omit the interface if immaterial |
| X | Record loops, paths and masks before enclosure. Verify required openings | Move bound loops or tubes, O(b+n). Recheck connectivity and clearance separately | A tunnel closes or support side changes. Reconstruct the affected stage |
| D | Keep the omission decision in the design record | No new geometry work | A required consumer or visible contour appears |

**C3.** Cache the dependency of each instance on its parents, checkpoint and
attachment domain. A moved rib affects its neighboring spans and consumers.
A changed row count or a remesh that invalidates indexing requires construction.
A change to the size of an existing lobe should reuse correspondence. Do not
persist a second independently editable copy of a generated result.

**C4.** Apply each displacement to the immutable input for that pass.
Contributors at the same checkpoint are peers. A consumer needing their new
surface belongs on the accepted next checkpoint. Check finite coordinates,
triangle quality, orientation relative to the transported frame, joins to the
unchanged rim, nonlocal self-intersections, excluded openings and conflicts with
prior contributors. Test final geometry against unchanged regions too.
If the path itself must be collision-free, use a swept collision test such as
those provided by [IPC Toolkit](https://github.com/ipc-sim/ipc-toolkit/blob/main/README.md?plain=1). Identical indices only establish
correspondence. Two remote patches can cross while each local triangle remains
well shaped.

The one-pass goal applies to the proposed displacement. Preserve existing
acceptance rules. Keep the last valid checkpoint when a candidate fails,
report what failed and count recovery against the edit. An unsafe result
cannot qualify by being fast.

## Comparison before implementation

Compare omission, the proposed pattern and a hand-authored reference in the
same pose and checkpoint order. Also compare an existing lower VCP when it
can express the same volume. Use the same sampling and validation settings.

- **Shape.** Compare both directions of distance between complete reconstructed
  and supplied surfaces, high-percentile and maximum error, closed volume
  where meaningful, attachment placement and protected openings. Hold out
  spatial regions when fitting. For a scratch case, use the author's reference
  sections and silhouette. Record failures to find a valid shape.
- **C1.** Time complete accepted edits to pelvis angle and rib cage size,
  plus a repeated local edit and a return to reference. Include the first edit
  and warmed repeats, report median and tail latency and any fallback solves.
  Measure complete-model overhead against the same baseline. A fast field
  evaluation cannot establish C1.
- **C2.** Time insertion and removal near the beginning and end of the same
  chain. Report the affected checkpoint wait, the remaining sequence and a cold
  construction. Compare repeating one pattern with adding separate entities.
- **A1–A5.** Give one trial the matching meshes and another no support mesh.
  Repeat on an unfamiliar arrangement with one missing or asymmetric segment.
  Count decisions, corrections, data preparation, support-specific expertise
  and later repairs. No timing thresholds or human study results are claimed.
