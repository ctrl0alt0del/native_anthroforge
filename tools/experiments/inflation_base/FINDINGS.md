# Muscle reconstruction findings

The [Membrane specification](../../../docs/specification_membrane_inflation_base.md)
records the decisions after these studies. An indexed footprint and a 3D
displacement per vertex determine the base. The old scalar controls can
generate the displacement, and reconstruction can store all three components
directly. Fill Region can change support before the footprint is drawn or fitted.

This is the working record for the footprint and inflation-base experiment.
The [six-batch study](CHECKPOINTS.md) and [sartorius study](SARTORIUS.md)
contain the comparisons. The [solver notes](README.md) cover equations,
measurements, commands and limits. The original experiments remain available
so that a change in test conditions does not erase an earlier result.

## Design decisions and open questions

- A muscle remains a use of a membrane-based VCP. We need a useful change
  to the guide and a controllable reconstruction. The model does not require
  an anatomically exact identification of the deep surface, a new muscle
  entity or a return to per-fiber shortest paths.
- In the unrestricted fit, A is the clipped footprint at a particular checkpoint. B is the estimated
  inflation base. C is the displaced surface. A, B and C share vertex,
  edge and triangle indices. Construction can estimate lateral motion as well
  as depth. Evaluation on a frozen input uses
  `C[i] = A[i] + delta[i] + gain * thickness[i] * direction[i]`.
  Direction can differ from the guide normal. These extra fields are experimental.
- Preserve the [authoring and computation criteria](../../../docs/tasks/guide-support-criteria.md).
  Construction can spend time fitting and validating. Customization should reuse
  that work in a deterministic pass. A failed validation must remain visible.
  Import should reduce the author's choices. Scratch authoring still needs
  reusable patterns with corrections for individual cases and other species.
- The [support research](../../../docs/research/guide_support/README.md)
  separates deeper muscles, sheets, spacers, interfaces and other structures.
  Model the cumulative effect when individual anatomy is unnecessary. An atlas
  gap alone cannot identify missing tissue. The posterior deltoid gap remains
  anatomically unresolved. Pose mismatch and atlas omissions remain plausible.
  The additional model inspected earlier did not establish an independent
  explanation. Tension, fluid simulation and separate bursae were outside these tests.
- Separate construction from customization. The proposed split keeps the
  reference profile, attachment taper, relative thickness, graph and local
  corrections with the anatomical family.
  Gain, regional fullness and individual proportions can vary per individual.
  Only a global gain has been tested here. The other controls and transport
  to an edited skeleton remain open.
- [Inflation preset search](PRESETS.md) compared discrete profiles and
  bounded continuous fitting at neutral customization. A byte of measured
  thickness per vertex retained the reference detail in all eight primary
  cases. Using a preset plus a byte of correction gave similar accuracy.
  The benefit of a preset for subsequent shape edits remains untested.
- [Separated sources and simplification](SHAPE.md) accounted for every
  cleaned face in the local muscle catalogue. On the eight primary cases,
  reducing the anatomical target to about 5% of its triangles left all
  eight winning presets unchanged on fixed bases. Individual measurements
  can still jump across gaps when a ray gains or loses an intersection.
- [Rerunning with different ray measurements](RAYS.md) reduced the count
  of changes over 2 mm from 32 to 12 by summing occupied intervals.
  Median preset error remained 3.37 mm. The synchronized 3D viewer shows
  the uncorrected presets and full-resolution reference components.

## What the studies establish

| Question | Observation | Limit |
| --- | --- | --- |
| Must A already lie on the deep surface? | On the original posterior deltoid, moving from A to B reduced shell p95 from 17.41 to 0.86 mm with the same outer C. Median base motion was 14.21 mm. | This recovers a shape, without identifying the contents of the gap. |
| Can a highly indented outline work? | Serratus anterior transferred to a single torso footprint had 0.88 mm shell p95 and nine tested rib-tip landmarks within 0.59 mm. | Original hands-down preview yielded five regions. Sampled tips do not certify all notches. |
| Does checkpoint order matter? | The same serratus on G1 yielded one disk. Adding arms and shoulders on G2 produced three regions and increased the surface over 1 mm inside from 8.66% to 38.33%. | G1 lacks support for the shoulder itself. Acromial deltoid needed G2 to obtain a usable outline. |
| Are disconnected regions the only cause? | Rectus abdominis stayed connected but gained a hole at G4. Some single disks fail the projection test. | The present solver requires both disk topology and one valid projection. |
| Does an earlier failure identify the wrong shape model? | The latissimus reference retained 61.33% of the imported faces. Its posed component had 15,854 detected triangle intersections. Its saved G2 footprint still gave 11.41 mm shell p95. | This is inconclusive about the need for multiple depth intervals. |
| Is replay fast and safe? | With the original 18 passing placements, median per-case replay time was 0.061 ms for the NumPy update. All 20 fitted cases had zero detected replay crossings at gains 0, 0.5, 1 and 1.5. | The guide update can clamp or reduce motion. It only maps coincident original guide vertices directly. Edited skeletons, intermediate states and later layers have no guarantee. |

The [initial 27 trials](evidence/results.csv) mixed hands-down, docked and
transfer cases. Eighteen passed the geometric screen. All docked and transfer
cases in that round used G1, including the shoulder cases. Their errors are
unsuitable for judging shoulder placement. The [61 automatic trials and eight
controls](evidence/checkpoints.csv) on the six-batch project kept the pose fixed
to isolate checkpoint effects. Only 11 automatic trials and five controls passed.
This count includes intentionally unsuitable guides and repeated references.
Neither count estimates automatic import reliability.

## What the shoulder gap can establish

The hands-down experiment used `BodyParts3D-anatomical-tree-mirror-fixed.anthroforgex`,
revision 424, Guide 0. It fitted three right deltoid parts near inferred
attachments. The gap was bounded by the saved guide, fitted muscle and
the chosen closure at open sides. This was a different project and pose
from the six-batch study.

The archived `deltoid-gap/subtraction/Results` comparison started at
137.8660 cm³. Four cuff muscles accounted for 29.0414 cm³, other muscles
for 27.1961 cm³ and all mapped solids together for 57.5024 cm³. That
left 80.3636 cm³ unassigned. These are incremental Boolean cuts in one
order. The original unseated deltoid intersected 9.0209 cm³ of the
remainder. Counting it again as another structure would double count
the muscle. Open sheets do not supply a measured thickness.

The roughly 19 mm posterior probe could not be assigned reliably to a
tissue. Registration differences were comparable to the distance being
explained. The [Visible Korean surface models](https://doi.org/10.3346/jkms.2012.27.8.849)
provided a different donor with a single right deltoid mesh. Cross-donor
alignment could not establish what occupied this subject's gap. The
additional downloaded model did not establish an independent control
and the original matching scan was not verified.

For support selection, distinguish deeper muscles, [articular spacers,
spanning sheets, cords, pads, envelopes and interfaces](../../../docs/research/guide_support/patterns.md).
Model a distinct lower muscle when its shape or edits matter. Use a
shared envelope for aggregate volume, and retain a separate interface
only when its clearance, sliding or thickness changes a required result.
The observed gap gives no rationale for adding a fluid model or assigning
all unexplained volume to bursae. Preserve passages and test support
patterns across species before treating an atlas preset as automatic.

## Docking changes the question

For normal import, prepare the graph, position the mesh on the chosen guide,
dock the controls at their clearances, deform the working mesh and then compute
the outline. The graph displacement contribution at a vertex is the weighted
sum of control movements. During the six-batch comparison we set docked nodes
equal to the posed graph nodes. This made the displacement contribution zero.
That comparison describes a **fixed reference**. It cannot substitute for a
test of the complete docked workflow.

When comparing alternatives, report which geometry serves as the target.
Low error against the docked working mesh can coexist with substantial
deformation away from the imported mesh. Shell error here is the larger
directional point-to-triangle distance at p95. The [screen](README.md#interpreting-the-numbers)
also considers base distance and rays that enclose separated layers.
It does not certify placement or perfect input geometry.

## External oblique · FMA13336

The automatic fixed outline had one connected region on every checkpoint.
It contained one hole on G0–G3 and three on G4–G5. A hole violates the current
disk precondition before any inflation is attempted.

On G1, the main opening was centered near (−60, −191, 1129) mm. We reproduced
the saved automatic vertices and faces exactly. The production cut scores a
guide sample using the distance to its nearest enabled MCS segment. Its local
limit in millimetres is `clamp(12 + 0.45 * distance, 12, 45)`. A ray whose
gap exceeds that limit receives a negative score before the minimum cut.

All 196 refined samples in the opening intersected the working mesh. Of those,
190 exceeded the local limit. Median gap was 22.43 mm, median permitted
distance 21.77 mm, and the median paired excess was 0.46 mm. On the original
high-resolution component, 189 samples still exceeded the limit.

| G1 condition | Target | Result |
| --- | --- | --- |
| Fixed automatic | Original primary component | Rejected for the internal loop |
| Same outer outline with only the inner loop omitted | Original primary component | 0.53 mm shell p95, 0.42 mm base p95 on fresh samples |
| Saved project footprint | Original primary component | 1.01 mm shell p95 |
| Ordinary docking in the initial run | Deformed working mesh | 0.53 mm initial shell p95 and 0.54 mm on fresh samples |

The modified outline passed the four replay settings. The ordinary docked
target itself had 2,001 detected triangle intersections. The two values near
0.53 mm describe different targets. There is no evidence for automatically
filling every hole or raising the threshold globally.

![Fixed and saved external oblique footprints at 1129.1 mm](evidence/oblique-section.png)

## Infraspinatus · FMA32547

G2 already contains the scapula and humerus. Both attachment bones are
expected for [infraspinatus](https://www.ncbi.nlm.nih.gov/sites/books/NBK534821/).
The automatic footprint had a main region and a disconnected region on a
differently facing part of the guide. The cut uses absolute distances along
a line, so inward hits can support a region.

| G2 workflow | Regions | Fresh shell p95 |
| --- | ---: | ---: |
| Fixed T-pose approximation | 2 | Rejected |
| Graph built before posing, then five controls docked | 2 | Rejected |
| Same five-control dock, explicitly select main region only | 1 | 0.87 mm against working mesh |
| Graph rebuilt from posed mesh, then seven controls docked | 1 | 0.88 mm against working mesh |
| Original supplied mesh imported and docked directly | 1 | 0.94 mm against working mesh |
| Saved footprint and fixed T-pose target | 1 | 1.23 mm against full component |

Before docking, the smaller region measured 7.15 cm². All 660 of its refined
samples hit only inward. After docking the original graph, that region measured
2.53 cm² and all 246 remaining samples still hit only inward. Their median
hit distance was 38.0 mm, with a 45.0 mm median limit. The median distance
to the graph was 78.1 mm. A more distant graph allows a larger ray gap.

At those same 246 positions, substituting the rebuilt graph's limits while
holding the old hit distances fixed changed the number within the limit from
246 to zero. The reverse combination left 218 within the old limit. Rebuilding
the graph also changed deformation, so control count alone is an insufficient
explanation. The seven-control target had two detected self-intersections.
The T-pose itself is an approximation. Inward hits are useful in parts of the
main footprint too. A global ban or automatic deletion of small components
could remove real geometry.

![Same inward ray after the two preparation orders](evidence/infraspinatus-ray.png)

## Sartorius and the next experiment

[The sartorius study](SARTORIUS.md) separates lower-layer support from graph
docking and projection. Adding the deeper muscles first is worth testing.
On G4, adductor longus alone closed the break in the fixed footprint and
reduced the median gap there from 28.50 to 10.43 mm. All nine supports
reduced it to 4.45 mm. These were approximations to the underlying volume.
Neither G4 nor G5 in the project contains an actual stack of inflated thigh
muscles. G5 adds the feet.

Ordinary MCS docking already produced one connected disk on bare G4.
Every automatic variant still failed the projection test. The saved outline
passed on bare G4 and with all nine supports (1.50 and 1.51 mm shell p95).
The choice of footprint changes the outcome even with the same supports.

### Open question about projection rays

**Can we preserve every triangle's orientation across the entire footprint
without requiring one family of parallel or diverging rays?** The current
[solver](README.md#how-fitting-works) requires positive signed area for
every projected face and a simple projected boundary on a disk. It can then
keep the projected coordinates fixed as inflation changes. A one-to-one
index map alone gives no protection against a fold or an overlap.

For [all 20 automatic sartorius cases](SARTORIUS.md#why-the-automatic-fit-still-fails),
the face constraints are incompatible within that ray family. Splitting each
docked G4 footprint at 650 mm let both halves pass independently. This was a
diagnostic cut in project coordinates. We have yet to join or inflate them.

1. Hold the docked footprint, target and supports fixed. Compare the current
   projection with a direction field varying smoothly along the MCS graph
   and with overlapping local projections. Keep the saved outline as a control.
2. Require one base position and one inflation vector per shared vertex.
   Check orientation through the transitions, continuity across shared edges
   and intersections between distant parts of the strip. Two locally valid
   projections can still send different vertices to the same place.
3. Check the assembled sheets, shell and updated guide at the existing replay
   gains of 0, 0.5, 1 and 1.5. At zero gain check B alone and the guide.
   Record coverage and shell error alongside crossings. Guarantees between
   samples and after skeleton edits remain open.

## Draft hypothesis for latissimus dorsi and internal oblique

**Decision after the comparison.** A membrane can follow the guide in one
region and span away from it in another. Treat filling as an optional part
of membrane authoring. Keep the pre-inflation result internal. The anatomy
examples motivate this capability. Their individual reconstruction remains
unverified.

**A bridge could create the guide surface it needs between attachment
regions, then inflate that surface.** The distinguishing question is whether
the incoming checkpoint supplies a usable continuous strip between the
attachments. Attaching to two bones alone cannot answer it. Latissimus dorsi
and internal oblique are proposed examples. The six-batch study tested only
the former. The [external oblique result](#external-oblique--fma13336)
concerns a different muscle.

In the [fixed latissimus trials](evidence/checkpoints.csv), G1 lacked the
arm and yielded one region with a hole. G2 added the arms and shoulders
and yielded three regions with one hole in total. The saved G2 disk gave
11.41 mm shell p95. Only 61.33% of the imported faces were in the retained
component, with 15,854 detected intersections after posing. The split
describes the automatic selection. A usable strip could still exist on the
guide outside that selection. Check placement and coverage before attributing
the failure to missing connectivity.

### Where a bridge might fit in a VCP

Try one authored membrane VCP with two internal steps and one published
checkpoint. First form a span between attachment regions. Then apply the
thickness profile to the span. The feasibility depends on what “create”
means for the input guide. A better projection can help when a strip wraps
around a bend. It cannot supply absent faces.

| What is available at the input checkpoint? | Consequence for one-pass customization |
| --- | --- |
| A connected strip A exists but follows a deep recess. | Test moving its existing vertices to span B, then inflating B to C. Construction could store the correspondence and both displacements. Check how the moved strip rejoins the surrounding guide. |
| Only disconnected contact patches are available for the intended span. | Moving those vertices cannot create the missing edges and faces. Investigate whether guide construction can supply a connected strip and establish correspondence before replay. How that strip joins the guide and who owns it remain open. |
| A required attachment enters in a later batch. | Identify the first checkpoint with all required supports and check intervening obstructions. An earlier VCP cannot read a future checkpoint. |

There is a limited precedent in `main` at `9e3ea484`. In
`src/anthroforge/application/guide_loft_support.py`, an open loft can span
between rails, but its material must still resolve to existing guide faces.
This gives us a control for the first case. It does not create connectivity.

**Next comparison.** Verify the latissimus source and dock its attachments
on a checkpoint containing the intended supports. Hold those contacts and
the target fixed while comparing ordinary inflation, a displaced existing
strip and a constructed span. Check attachment drift, coverage, shell error,
guide validity and [construction versus customization costs](../../../docs/tasks/guide-support-criteria.md).
For scratch authoring, test how much the two attachment regions determine
without a reference mesh and record any extra author input.

**Authoring assumption for all muscles.** We expect authors to work at
positive inflation. Zero gain remains useful in the experiment to inspect
the base displacement in isolation. Whether a span survives at zero gain
has no bearing on where bridging belongs in the VCP design.

The selected workflow publishes the resulting outer surface to later VCPs.
There is no separate authoring step to publish the bare span.

### Internal oblique with the intestinal envelope removed

**Design case proposed by the author.** Removing the organ SCP lets the
guide draw in toward the spine. Where the abdominal wall spans this recess,
the next checkpoint should expose one outer wall. The earlier checkpoint
keeps its original shape. Carrying its recessed surface into the next guide
as an internal wall would leave redundant geometry for later layers.

Distinguish **where the muscle attaches** from **which guide faces it
replaces**. The latter can include the entire recess under the span, even
where the muscle has no contact with the spine. Moving the base out to the
wall accounts for the depth of the recess. Inflation adds only the thickness
of the internal oblique. Leave the enclosed abdominal volume implicit.

Try reusing the recessed patch first. The [current guide update](../../../src/anthroforge/application/outer_guide.py)
already moves vertices while retaining their indices. At construction, map
the patch interior onto a wall defined by its rim and cross-sectional shape.
Test projection rays on that wall. The old recess may be unsuitable for a
single projection even when the new wall admits one. Validate the mapping,
the join to the surrounding guide and the complete inflated checkpoint.
If the shorter wall crowds too many vertices together, compare replacing
the patch at construction and retaining the resulting indices during edits.

The [six-batch project](../../../docs/research/guide_support/evidence.md#coverage-audit)
includes the intestinal envelope from G0. This case needs a separate run
with that SCP omitted. Inspect transverse sections for a residual recess,
buried faces and intersections. Compare triangle quality, active vertex
count and customization time at matched wall shape. No savings have been
measured. The chosen first trial builds a common abdominal envelope between
rib cage and pelvis. A separate authored linea alba is unnecessary for that
trial. The geometry experiment below stops before full guide integration.

## Footprint and elevation

### What the old controls can reproduce

The local placement experiment (`tools/vcp_placement_lab`) predates the 3D
fit. It evaluated one scalar per material sample with contact discs, an arch
and optional lift handles. Its labels B and C meant two control variants.
Here **A, B and C always denote surfaces**. See the [field definition](../../../docs/specification_membrane_inflation_base.md#elevation-field).

The nine placement tests passed. A separate settings round trip used the
authored example and six inferred settings in both contact-only and
contact-plus-handle modes. Each test serialized settings to JSON, parsed
and validated them, rebuilt the footprint domain on the same prepared guide
and reevaluated without the source mesh. All [14 comparisons](evidence/elevation-replay.csv)
reproduced every base scalar, shell position and triangle index exactly.
Changing depth by 1 mm changed thickness, left base scalars identical and
retained zero lift at contact centres.
Stored handles are inactive in the `pins` rows. This is a browser-lab settings
round trip. Application persistence and guide replacement need separate tests.

| Working reference | Mean absolute lift error, contacts → handles (mm) | Turned faces, contacts → handles |
| --- | ---: | ---: |
| Rectus abdominis | 13.48 → 4.81 | 215 → 247 |
| Pectoralis minor | 2.23 → 2.11 | 0 → 0 |
| Pectoralis major | 12.31 → 11.29 | 244 → 612 |
| Serratus anterior | 1.58 → 1.42 | 0 → 0 |
| External oblique | 25.34 → 14.55 | 677 → 944 |
| Latissimus dorsi | 8.80 → 5.50 | 0 → 291 |

The lab measured matched vertices on the retained working patch. It dropped
4,131 buried serratus rays. A face counted once if either panel failed the
orientation check against its first corner's smoothed direction. This local
diagnostic cannot certify a shell. Lower fit error sometimes accompanied
more reversals. Replaying a bad fit exactly is still a bad fit.

### Direct vector replay

The earlier specification conflated a UI control with the representation.
The scalar comparison below is relevant only when converting to those
controls. The fit itself supplies the displacement. No scalar refit is
needed to preserve an indexed base.

For each of the [20 fitted cases](evidence/vector-replay.csv), verify that
the captured footprint A and its ordered faces exactly equal the fitter's
inputs. Write only `Δ = B − A` to a temporary array file, reopen it and
reconstruct `B′ = A + Δ`. Use float64 for A and for arithmetic. Repeat
with float64 and float32 storage of Δ. Compare maximum Euclidean vertex
errors over 22,654 indexed samples. Also compare the panel positions using
the original directions and thickness at gains 0, 0.5, 1 and 1.5.

| Stored Δ | Maximum base error | Maximum panel error |
| --- | ---: | ---: |
| Three float64 components | 3.56 × 10⁻¹⁵ mm or less | 3.56 × 10⁻¹⁵ mm or less |
| Three float32 components | 4.14 × 10⁻⁶ mm or less | 4.14 × 10⁻⁶ mm or less |

These are storage and arithmetic errors on unchanged footprints. They
say nothing about the anatomical error of the fit. The two cases marked
for review remain in review. This test covers neither the application
codec nor transfer to an edited skeleton or a remeshed domain.

### Loss from converting 3D fits to scalar lift

For each of the [20 saved bases](evidence/elevation-comparison.csv) from the
[27 trials](evidence/results.csv), hold footprint A and the experimental
target B fixed. Use `measured/<case>.npz` and its corresponding capture
from [the local study](README.md#reproduce-the-local-study). Confirm exact A
and face arrays. On the original full guide compute libigl vertex normals,
then 32 rounds of `n = unit(n + unit(adjacency @ n))`. Barycentrically
interpolate those directions at the closest guide triangles to A and
renormalize to get u. The maximum point-to-guide residual was below
5 × 10⁻¹³ mm. This applies the old direction rule to refined footprints
instead of requiring the old lab's midpoint subdivision.

With zero clearance, set `v = B − A`. The best independent signed scalar
is `s = dot(v,u)`. The best outward scalar is `max(0,s)`. Measure the
length of `v − s u` for each choice. This grants each vertex its own lift
and removes the handle budget, contact and smoothness restrictions.

| Case | Signed residual p95 | Outward residual p95 |
| --- | ---: | ---: |
| Original posterior deltoid | 19.81 mm | 19.81 mm |
| Transfer serratus | 3.48 mm | 4.37 mm |
| Docked external oblique | 11.03 mm | 11.17 mm |

Among the 18 fits that passed the earlier geometric screen, the median
of the outward residual p95 values was 11.59 mm. These are **indexed
position differences** from an unrestricted solution. They bound the
error of encoding those same positions with those fixed directions.
They give no lower bound on shell error after changing support, selecting
a better footprint or fitting thickness again. A successful import must
be measured after regenerating the editable result.

## Abdominal fill experiment

The supplied BodyParts3D pair of internal obliques (13892, 13893) includes
thin sheets reaching the central connective seam, the linea alba (11336).
The transverse distances between their medial edges were 15.2 mm at
Z = 1000 mm and 8.4 mm at Z = 875 mm. These widths span the seam. They
do not measure empty space. The transversus pair (22344, 22345) passes
behind rectus (13377, 13378) in the first anterior section and in front in
the second. The meshes overlap locally. The pattern agrees with the
[rectus sheath anatomy](https://pmc.ncbi.nlm.nih.gov/articles/PMC10604332/).

![Two cross-sections of the supplied abdominal wall](evidence/abdominal-wall.png)

The paired layers around rectus are a concrete case where one occupied
interval can lose information. An outer guide may still be useful. Check
whether any later operation needs the enclosed detail before simplifying.
Likewise, the [posterior axillary fold](https://www.kenhub.com/en/library/anatomy/latissimus-dorsi-muscle)
motivates testing a partial span with a preserved opening. Neither example
justifies filling all concavities.

### Geometry and controls

In a private session from the [six-batch project](CHECKPOINTS.md), resolve
the evaluated SCP surfaces and physical mirrors in project coordinates.
Take the vertices of ribs 7–12 on both sides and the xiphoid as U, and
both hip bones as L. U is available at G0. L first appears at G4.
Exclude the intestinal envelope from these point sets. The saved checkpoints
themselves still contain it. The spine is shown for orientation only.

1. Form the convex hull of U and L together. Slice its triangles at project
   Z = 1000 mm, take the planar convex outline and scale its X coordinates
   about X = 0 by a factor from 0.70 to 1.00 in steps of 0.01. Keep Y and Z.
2. Add that ring to the single hull's inputs. At 0.80 the enclosed volume
   stays unchanged to numerical precision. Interior samples cannot create
   a waist in one convex hull.
3. Hull U with the ring, hull L with the ring and take the solid union
   using Manifold. All 31 unions reported one connected component, genus
   zero and no library error. At 1.00 the volume matches the original hull.
   The single-hull volume also agrees with SciPy ConvexHull.

![Comparison of two abdominal fill strategies](evidence/hulls.png)

Full left-to-right widths at that height were 266.9 mm for one hull,
213.5 mm for two hulls at a manually chosen 80%, 209.0 mm for transversus
and 236.3 mm for external oblique. The last two are outer spans of atlas
meshes. Neither is a target for the inner guide. The two-hull result still
differs in depth and posterior coverage. The experiment demonstrates
control of width. It omits padding, union with a no-organ guide, remeshing,
AVBD, tissue inflation, validation of later checkpoints and skeleton edits.
The choice of section, its scale and its axis were manual. Automatic
placement for other skeletons remains an experiment.

## Reading a future failure

1. Record project, checkpoint, active supports, imported component coverage
   and source crossings. Compare the supplied pose with the skeleton.
2. Record when the MCS graph was generated and how docking changes the mesh.
   Test fixed placement as a control and normal docking as the author workflow.
3. Inspect both sides of the ray test, internal loops, excluded regions and
   anatomical coverage. Compare a saved footprint on the same guide if available.
4. Test whether the footprint can be projected before fitting thickness.
   Report shell and base error separately from placement and shape drift.
5. Reopen the fit, check one-to-one correspondence, sample again and test
   checkpoint replay. Preserve failures in the record.

Sections and illustrations derive from BodyParts3D © The Database Center for
Life Science. Posed geometry and figures use
[CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/).
