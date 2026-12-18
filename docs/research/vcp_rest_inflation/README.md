# Redesigning VCP inflation for resting tissue

**Research and prototype recommendation · 16–17 December 2026 · AnthroForge 0.6.2**

**First release decision.** Replace Normal and Longitudinal on Direct Membrane with
Edge Band, Beta, Superellipse and Screened Poisson. Reject unsupported strategies on
open. Preserve valid strategies on other sources. The [architecture](../../architecture_vcp_inflation.md)
defines the target. The [implementation checks](qualification.md) compare the four new
laws, performance and crossings. The 0.6.2 measurements below describe the previous implementation.

**Follow-up implementation.** [Constrained Field, Implicit Lobes and Medial Spokes](field_and_volume_probes.md)
extend the initial choices. Pins work with all six baselines. Crossings remain
inspection findings and do not restrict inflation settings.

**Start with a supported thickness field.** Establish where the deep surface belongs, then
control how much space the tissue occupies and where it is fullest. For a Direct Membrane, keep
the guide-bound outline, optional arrows, separate sides and signed paint. The first comparison
should use the existing profile power, an editable belly station, a local edge width and independent
slip controls. Reserve another representation for a demonstrable failure such as a folded surface
with two separated occupied intervals on one line.

The most consequential error can occur before inflation. On the saved sartorius footprint,
the original study found a median gap of 29 mm between guide and tissue. A shell extending
from the guide to cover the observed tissue would also fill that gap. The estimated excess
alone was **4.75 times the sampled tissue volume** under a simple column approximation.
A better taper cannot remove that bridge.

On the deep finger flexor, fitting the existing profile power in a four-station approximation
brought mean absolute thickness error from **2.85 to 1.39 mm**. An additional local correction
field reached **0.95 mm**. This test withheld 12 mm blocks on the stored footprint. Application
accuracy on complete 3D shells remains unmeasured.

**Treat mass and visible definition as independent choices.** On a 160 × 52 mm strip
the six example shapes used about 80–156 cm³ at the same 24 mm peak. At the same
82 cm³ their peaks varied from 12.6 to 24.7 mm. In a separate paired section, changing
only the enclosing surface reduced a 13.0 mm groove to 1.2 mm while preserving the
1711 mm² muscle area. These are synthetic controls. The footprint errors above answer
a different question about fitting supplied geometry.

| Read or try | What it answers |
|---|---|
| [First release architecture](../../architecture_vcp_inflation.md) | Strategy boundary, shared lifecycle, SOLID review, project rejection and release tests. |
| [Base models and complete processing order](pipeline.md) | Current evaluator, six strip equations and results, edge laws, protected planes, feature curves, paint, smoothing, volume, crop and guide transfer. |
| [Stylized anatomy and skin](stylization.md) | Male and female studies, measured silhouette changes, regional recipes, surface fitting, closing, line protection and diagnosis. |
| [Illustrated comparison and section test](style-study.html) | Compare front and back lineups and ten character studies. Vary tissue and visible skin separately. Publisher-hosted previews need internet access. The test works locally. |
| [Interactive examples](explorer.html) | Open the local HTML file in a browser. Move an area peak without changing volume, widen a section, change a gap, or widen another lobe. |
| [Anatomy and measurement evidence](anatomy.md) | What varies at rest, what the MRI and dissection numbers mean, which tissues need distinct geometry and which biological quantities should stay out of the solver. |
| [Mathematical models and alternatives](geometry.md) | Derivations for area, sections, fields, branches, curvature and a target-volume edit. Includes limits of sweeps, medial models, implicit volumes, statistical fitting and constrained equilibrium. |
| [Five-footprint experiment](experiment.md) · [scores](scores.csv) · [script](probe.py) | Two measurements separate support error from interpolation error. Thirteen variants, five footprints and two block sizes with traceable local inputs. |

## What the app actually computes

The inspected release is `f1ce68f8`. The relevant direct inflation and field kernels were also
checked against local main `99f2551e`. Its additional continuation work concerns downstream
guide boundaries. The separate mesh-to-VCP worktree provided historical measurements. Its
earlier proposed fit of Section Profile on a temporary chart is not the direct 0.6.2 evaluator.

| Authored construction | Present geometry | Where the model runs out of freedom |
|---|---|---|
| Anchor | [Radial](../../../native/src/tissue_radial.cpp) scales an oriented unit sphere into an ellipsoid. | Centre and axes cannot describe a flattened backing, directional shoulders or a hanging fold. |
| Fiber | [Profile sweep](../../../native/src/tissue_profile_sweep.cpp) uses a backed `(1−x²)^p` section, half-width, height and one open-end taper proportional to a power of sine over sample index. Cyclic paths omit the taper. | Width and height share the taper. The two ends cannot have independent areas. Uneven sampling can move a feature. |
| Direct Membrane | [Normal or longitudinal shell](../../../src/anthroforge/application/membrane_inflation.py) linked to one editable guide footprint. The two sides can be controlled independently. | Both grow from the base along its normals. Four depths are shared across tips on a side. No independent transverse peak, signed gap, physical edge width or measured volume target in this path. |
| Other retained surfaces | [Capability policy](../../../src/anthroforge/core/tissue_policy.py) and [grid modes](../../../native/src/tissue_inflation.cpp) include Control Point and Distributed for eligible non-patches and Section Profile for eligible open lofts. | The grid modes expect material grids. Porting a grid formula alone would not supply the missing coordinates on a forked direct patch. |

### Direct Membrane equations

For a point on the base B, let D be the shortest distance along mesh edges to any boundary.
The [native boundary field](../../../native/src/tissue_shape_fields.cpp) uses x = D/max(D) and
w = x²(3−2x) on an ordinary open sheet. For a side with minimum m, amount A, power p and
longitudinal progress u, the [shell](../../../native/src/tissue_normal_shell.cpp) and direct
evaluator give the following ordinary enabled case.

```text
Normal baseline         m + (A − m) wᵖ
Longitudinal baseline   wᵖ · linear_interpolate(depths, u)     knots 0, 1/3, 2/3, 1
Side height             max(m, smooth(baseline) + signed_correction)
Shell vertices          B + n a     and     B − n b
```

The side minimum acts differently in the two modes. Disabled sides contribute zero through
the side-height function. A separate optional `INFLATION` field, if present, is added on side A
after that function. The signed thickness brush resolves guide contacts and applies the most
recent covering stroke, preserving erase and millimetre offsets. It does not sum every stroke.
For an ordinary unpainted shell the occupied interval contains zero. Uniform membrane clearance
moves the whole base before this calculation.

- [Arrow progress](../../../src/anthroforge/application/membrane_directions.py) uses the longest
  remaining path at a fork, then spends the remaining fraction along each arm. Reversal maps
  u to 1−u. [Sheet propagation](../../../src/anthroforge/application/membrane_field.py) extends
  those values with nearest seeded mesh-edge paths and four inverse-edge averaging passes with
  pinned seeds. Direct height smoothing also uses edge averaging with a bounded change. The grid
  height QP is a separate path.
- [Rest evaluation](../../../src/anthroforge/application/tissue_evaluation.py) precedes intrinsic
  constraints, any static relaxation, eligible retained cropping and downstream guide displacement. Changing an
  accepted surface after fitting can change its measured volume. Record the stage. A static
  reference already affected by gravity should not acquire an extra sag pass by default.
- Earlier [Distributed work, CH-007](../../computation_history.md) replaced local height
  reduction with diffused directions on a bent grid. The observed improvement in its regression
  case is reason to test direction coherence on a bend. It supplies no universal collision or
  fit guarantee for arbitrary sheets. CH-016 permits tissue self-intersections. Keep strict
  crossing diagnostics and distinguish an accepted drawing from a trustworthy enclosed volume.

## Which model should the author use?

| Observed shape or failure | First choice | Move beyond it when… |
|---|---|---|
| Long strap, ribbon or free tendon | A supported sweep with station width, depth, twist and separate end bands. | It becomes a wide fan or splits into several anatomical paths. |
| Fusiform belly, clear backing | Current direct sheet plus longitudinal amplitude and profile power. Add movable peak and plateau if needed. | A displaced ridge or two peaks across one section survive an otherwise good fit. |
| Broad flat layer, fascia or fat | Baseline thickness, a local edge band, finite attachment widths and regional corrections. No arrow required. | A separate boundary is visible within the layer or support changes across it. |
| Fan, several heads or digitations | One compatible sheet with shared stem and individually weighted regions. Preserve clefts in the outline. | Disconnected footprints, incompatible supports or real overhang require separate charts or tissues. |
| Compact pad or soft bulk | Oriented ellipsoid for rough size, backed dome for a known contact footprint. | The underside or silhouette folds over the footprint. Consider a spoke model or another patch. |
| Correct outer contour, wrong underside | Check coverage, side and underlying guide. Fit the lower interface separately. | A genuine supported gap remains after selecting the best existing layer. Test an explicit signed offset under contact constraints. |
| Two occupied runs with air between | Inspect projection, winding, anatomical side and guide resolution. | If real, split supports or use a true multi-region representation. Never fit through the void. |

**Minimal authoring proposal.** An unmeasured tissue starts with the ordinary guide, outline and
depth. Offer a local edge width and the existing power. A direction reveals editable stations.
Select a particular slip only to override the common profile. An optional volume entry should
perform one explicit constrained edit with measured feedback. Signed local paint remains local.
No mandatory reference mesh, anatomical classification, pressure or volumetric simulation.

## Original research sequence

These experiments motivate the four selected models. They do not prescribe release
order or retain retired IDs. The old modes remain useful as offline comparisons.

1. **Instrument the current evaluator.** Use the exact retained base, normals, material IDs,
   direction field, outer and deep interfaces, contact masks and thickness strokes. Measure
   quality and stage-specific volume independently. Separate misses, multiple intervals,
   ambiguous rays, censored samples, bone conflicts and genuine gaps. Repeat after selecting a
   more suitable underlying layer. Keep a fixed-base comparison for every shape-law trial.
2. **Establish the cheap baseline.** Compare current Normal and Longitudinal, a power fit, a
   physical edge band and adjustable peak position at matched authoring cost. The saved probes
   support testing power first. Use the existing signed brush as a human correction baseline.
   Do not prescribe the experimental quarter power or a 3 mm screen as a universal default.
3. **Isolate regional control.** Compare shared stations against one extra control per arm and
   a compact material-space residual. Measure the remainder after each step. Only adopt another
   solve if it improves held-out interfaces, branch isolation or authoring effort beyond the
   simpler options. A screened Poisson shape did not win consistently in the saved probes.
4. **Add volume as a measured quantity.** Start read-only on a well-formed closed rest shell.
   Then test solving for free amplitude with pinned contacts. Show infeasible constraints and
   distinguish achieved volume from requested volume. Do not redistribute unrelated paint to
   obey a hidden global lock.
5. **Escalate only for demonstrated representation failures.** A signed placement field
   requires a decision about unsupported backing and downstream contact. A direction field or
   spoke model needs Jacobian and crossing checks. A global tissue partition requires ownership
   and void semantics. None is implicitly approved by this study.

### Integration boundaries

Keep the current [Direct Membrane](../../direct_membranes.md) and [authoring operations](../../authoring_api.md).
Drawing and any future mesh-derived loops should share preparation and installation. A supplied
reference is provisional fitting evidence. Reopen and edit without it. Never install a fitted
triangle mesh as an alternative editable base. Respect one connected sheet per supported region.

Place a new scalar field operation behind the rest evaluator. Native geometry owns numerical
operators, material correspondence and diagnostics. Application code owns revisions, operations
and publication. Mode capability, settings validation and persistence stay in shared policy.
No separate desktop formula. Keep one side's procedural controls, a fitted correction, manual
paint and evaluated output distinguishable.

| Change under test | Consumers and obligations |
|---|---|
| New height law, same vertices | [Settings](../../../src/anthroforge/core/tissue_settings.py), [edits](../../../src/anthroforge/application/tissue_operations.py), [inspector](../../../src/anthroforge/desktop/qml/TissueInspector.qml) and [preview](../../../src/anthroforge/application/tissue_preview.py) must agree. Replace both Direct Membrane modes together. Preserve side copy, reversal, smoothing order and erase semantics. |
| New placement or direction | Recheck [guide contributions](../../../src/anthroforge/application/guide_contributions.py), backing constraints, both sides, mirror, applicable cropping and [flow lift](../../../src/anthroforge/application/membrane_flow.py). Automatic guidance samples corresponding outer vertices. Any operation that assumes normal displacement or a fixed backing needs explicit review. |
| Different topology or component count | Preserve landmark provenance, retained references, field domains, picking, seams, mirror identities and downstream guide footprints. Define versioning or explicit unsupported-format behaviour before writing new data. |
| Expensive fit or remesh | Workers consume owned inputs and a revision. Cancellation, superseded work, invalid arrows or failed geometry leave accepted results and undo history intact. A successful accepted change is one undo action. Never feed a tissue back into its own supporting guide. |

Existing [libigl operators](https://libigl.github.io/tutorial/) and Eigen are already used by
[direction diffusion](../../../native/src/tissue_directions.cpp). In that code the cotangent
matrix has the opposite sign to K in the report. [PIQP](https://predict-epfl.github.io/piqp/)
is already used in [bounded smoothing](../../../native/src/smoothing_core.cpp). Reuse the
operators where appropriate. The direct patch lacks the old grid contract. The local
[CGAL build](../../../native/boolean/CMakeLists.txt) identifies 6.1.1. Verify module-level
availability and build cost before adding new exact diagnostics. SciPy serves the offline
comparison. No package addition or native integration was tested.

## Verification plan for the eventual change

| Challenge | Independent evidence and failure cases |
|---|---|
| Analytic control | Plane, ellipse, constant-depth slab, spherical shell and curved strip. Verify volume, scalar units, cut areas, orientation, scale equivariance and convergence. Include impossible volume, nonzero rim, zero free material and self-intersecting examples. |
| Locality | Alter only the widest lobe of a fork. Check central depth in a distant thin slip. Swap long and short arm order, reverse arrows and vary triangulation. Preserve a deliberate hole and cleft. Edge Band and Screened Poisson work without a direction. |
| Supplied references | Start with the digital extensor and deep flexor on reviewed supports. Use sartorius to test layer choice and serratus for hidden support and folded coverage. Include the project's oblique over the ilium for broad layers. The five saved cases are development cases. Reserve new supplied surfaces for final tests. |
| Geometry | Compare both interfaces in both directions with area-weighted mean, p95 and worst region. Measure section area, centroid, width, depth, tilt, peak station, tip coverage, voids, overlaps, contact and disconnected parts. Report absolute mm and error relative to local scale. |
| Visible result | Inspect matched views and actual cuts at attachments, belly, every fork, overhang and taper. Inspect guide displacement with neighbours present. Move and remove the top tissue, retaining the underlying contribution and checking unaffected material. |
| Lifecycle and cost | Test preview versus commit, save/reopen without reference, undo/redo, side copy, remesh recovery, failed and cancelled jobs, mirrors and downstream updates. Record cold preparation, warm edit, worst case, memory and serialized correction size separately. |

Use independent slice integration or refined occupancy as a check on the closed mesh. Report
surface errors alongside overlap and volume. Dice can conceal thin local defects.
[Metrics Reloaded](https://www.nature.com/articles/s41592-023-02151-z) and its
[metric pitfalls analysis](https://www.nature.com/articles/s41592-023-02150-0) support selecting
measures for the failure being tested. Set tolerances from sampling, local thickness and the
requested visual purpose. Neither one aggregate percentage nor five development cases can
establish an acceptance threshold.

## Scope and evidence limits

This is a directed literature and engineering review through 17 December 2026. Searches covered
human resting morphology, MRI volume and area profiles, posture, 3D ultrasound, dissection,
connective and adipose layers, geometric reconstruction, offset geometry, PDEs, shape statistics,
implicit tissue partitioning, numerical tools, stylized character modelling and validation.
Peer-reviewed measurements and primary methods were preferred. Some study details were available only in indexed abstracts
or article excerpts. References are linked at the claims they support. No systematic screening,
pooled meta-analysis or universal coverage claim is made. No outside anatomical geometry entered
the experiment.

The report concerns one specified resting posture. It excludes activation, contraction,
flexing, time integration and force prediction. It proposes a design for testing. No application
behaviour, saved projects, release files or existing user assets were changed.
