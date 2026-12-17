# VCP rest inflation architecture

**First implementation · 17 December 2026 · development branch**

[Architecture index](architecture.md) · [Direct Membrane workflow](direct_membranes.md) ·
[Models and processing order](research/vcp_rest_inflation/pipeline.md) ·
[Skin and style](research/vcp_rest_inflation/stylization.md)

## Decision

Keep **one rest evaluator** for preview and committed construction. Make the replaceable
unit **one side's baseline height field on a known membrane**. Let one shared operation
own the order of edits and construction of the paired shell. Keep contact, relaxation,
guide displacement and skin fitting with their current owners.

This boundary lets us change the distribution of muscle mass while keeping material
identity, editing and downstream geometry stable. It covers one occupied interval per
material sample in a specified rest posture. A general implicit volume or a folded
muscle with several occupied intervals needs a different construction contract.

**Direct Membrane has six strategies.** Implicit Lobes and Medial Spokes extend the
first four choices. `NORMAL` and `LONGITUDINAL` remain retired on this source.
Reject the entire project on an unknown, missing, retired or unsupported VCP strategy.
No aliases, conversion, partial load or automatic substitution. Existing projects with
either old Direct Membrane strategy will require an earlier application to open them.
Keep valid Anchor, Fiber and other membrane strategies, including `NORMAL` where supported.

The [authoring API](authoring_api.md) lists the stored parameters and defaults.
Classification does not select the evaluator. Everything here describes one resting posture.

## Release contract

| Source | Allowed inflation IDs | Creation and eligibility |
|---|---|---|
| Direct Membrane | `EDGE_BAND`, `BETA`, `SUPERELLIPSE`, `SCREENED_POISSON`, `IMPLICIT_LOBES`, `MEDIAL_SPOKES` | Default to `EDGE_BAND` on both stored sides for new tissues. It needs no arrows. A drawn membrane alone has no inflation strategy. |
| Anchor | `RADIAL` | Keep the point construction. |
| Fiber | `PROFILE` | Keep the path sweep. |
| Other eligible membranes | `NORMAL` plus `CTRL_POINT` and `DISTRIBUTED` on non-patches, `SECTION_PROFILE` on eligible open lofts | Preserve open-axis, chart and two-sided restrictions. A bare surface still cannot create a VCP. |

One immutable source policy supplies the allowed IDs and their preparation requirements.
Keep the global set of known IDs derived from the policy. A global allowlist alone would
accept `NORMAL` on Direct Membrane. A global denylist would break valid retained surfaces.
Presets, edit commands, project admission and inspector options must agree. Any mismatch
between advertised and executable IDs is a build or test failure.

## Why the boundary goes here

The research branch uses the 0.6.2 baseline. The relevant rest path was also inspected
on local main `7a65ea9f`. The table explains the original coupling and contracts.

| Existing owner | Invariant or coupling that matters |
|---|---|
| [Command declarations](../src/anthroforge/application/command_sets/tissue.py) and [operations](../src/anthroforge/application/tissue_operations.py) | Commands already share guards and history. Mode initialization, side edits, topology checks and installation belong to the edit boundary. |
| [Preview](../src/anthroforge/application/tissue_preview.py) and [phase jobs](../src/anthroforge/application/tissue_tasks.py) | Both reach [tissue_evaluation.rest](../src/anthroforge/application/tissue_evaluation.py). Preview acceptance installs candidate **parts** into the current tissue. The preview mesh stays provisional. |
| [membrane_inflation](../src/anthroforge/application/membrane_inflation.py) | Originally one module handled support, shape, strokes, the shell and authoring. The module now shares the side finishing and assembly order across models. |
| [membrane_field](../src/anthroforge/application/membrane_field.py) and [native shell](../native/src/tissue_normal_shell.cpp) | The native shell supplies topology and initial offsets. Python also performs numerical work including sparse paths, interpolation and smoothing. Keep shared geometry tests separate from changes to height. |
| [FLOW lift](../src/anthroforge/application/membrane_flow.py) | Base triangle corners index the rest point array directly. Equal vertex counts alone cannot guarantee the mapping. |
| [Accepted material](../src/anthroforge/application/tissue_materials.py) | Intrinsic processing uses the base and settings that produced accepted rest, even when the author has pending edits. |
| [Guide contributions](../src/anthroforge/application/guide_contributions.py) | A contribution needs a matching Base and Final material sample map. Peer contributions share one support checkpoint. |

Two additional consumers on local main affect the design. At `7a65ea9f`,
`application/mesh_fit/review.py:create` hands reviewed regions to `guide_paint.install`
with membrane-only creation. It supplies an editable source. It should never acquire
a separate inflation algorithm. `application/guide_tissue_boundary.py:paired_panels`
checks paired material connectivity for a welded rim. The research branch has the
earlier rim code and lacks the mesh-fit module. Check both on integration.

The [confirmed layer decision](tasks/layer-n-guides-refinement/grilling.md) retired
pairwise tissue stacking. The current [TissueVCP record](../src/anthroforge/core/tissues.py)
has no stacking field. The [four scheduled phases](../src/anthroforge/core/tissue_revisions.py)
are base, rest, intrinsic and final. Historical stack modules still mention a plan
phase. The active tissue graph has no such phase. For a muscle
lying over another, author the upper one on a later accepted guide. For peers, use the
common displacement step. Never inflate one peer against another's provisional result.

## Component and dependency direction

```text
Desktop or headless client → existing commands and edit guards
    ├─ preview job ───────┐
    └─ regular phase job ─┴─→ tissue_evaluation.rest
                               ├─ other source → tissue_construction
                               └─ Direct Membrane → membrane_inflation.evaluate
                                   1. Prepare support once
                                   2. Bind baseline laws for enabled sides
                                   3. Evaluate and finish A and optional B
                                   4. Apply the A field and assemble the shell
                          → shared rest surface finalization
                               ├─ preview → candidate under its token
                               └─ regular → accepted asset and provenance

Accepted rest → intrinsic → final tissue
              → common guide displacement → later checkpoints → Final Skin
```

The arrows above describe execution and data flow. Source-code dependencies follow
the [project layers](architecture_052.md). Core policy has no dependency on an evaluator,
native library, Qt, file format or session. Application use cases depend on core values
and narrow call signatures. The composition function supplies the numerical implementation.
The native adapter translates owned inputs and engine errors. Geometry code never calls
the document or an editor. Clients render shared state and issue existing operations.

### Implementation map

| Responsibility | Owner |
|---|---|
| IDs, source eligibility and ranges | [Inflation IDs](../src/anthroforge/core/inflation_modes.py), [tissue policy](../src/anthroforge/core/tissue_policy.py) and [settings](../src/anthroforge/core/tissue_settings.py) provide the shared vocabulary and immutable state. |
| Edit and resolve thickness | [Thickness commands and strokes](../src/anthroforge/application/membrane_thickness.py) handle gesture capture and grouped corrections separately from model selection. |
| Prepare the sheet | [Job inputs](../src/anthroforge/application/membrane_preparation.py) share projection, metric and computed inputs across participating sides. [Direction checks](../src/anthroforge/application/membrane_field.py) also serve FLOW. |
| Select and evaluate | [Strategy bindings](../src/anthroforge/application/membrane_strategies.py) supply each [numerical law](../src/anthroforge/native/membrane_laws.py) with its required inputs. [Strip sections](../src/anthroforge/native/membrane_sections.py) own projection and ambiguity checks. |
| Finish and publish | [Rest composition](../src/anthroforge/application/membrane_inflation.py) builds one paired shell. The existing phase and preview jobs own acceptance. |
| Validate archives | [VCP admission](../src/anthroforge/application/vcp_format.py) resolves source identity before asset loading. The same check runs on save. |

## The strategy contract

**Bind once per enabled side, evaluate in bulk.** An immutable request identifies the
accepted base, material ordering, orientation, settings, relevant guide references and
which sides participate. Use the existing captured job inputs. Resolve references against
that snapshot before binding a law. An evaluation-scoped prepared sheet owns or borrows
the relevant mesh leases, material graph and normals. Progress is computed once if any
enabled side requires it. A law receives only the data it uses.

Each entry in `LAWS` is a small function of prepared inputs and immutable settings.
It returns one dimensionless array. The shared `baseline` checks its shape and range,
then maps it to metres once. Per-job lazy properties share rim distances, progress,
sections and matrix operators. The graph and oriented rim share a single edge sort.
Clearance preserves connectivity while changing the edge lengths on the offset base.
With equal screen lengths, the two sides share a read-only solution for this job only.
Independent powers, bounds and strokes are applied afterwards. Numerical functions
receive only arrays and scalar parameters. A new ID must be covered by the
[registration test](../tests/test_membrane_laws.py).

| Boundary | Input and result | Invariants |
|---|---|---|
| Requirements | Source and active side settings → requested data and supported operations | Reject unsupported combinations before evaluation. Recheck actual material, directions and correspondence at capture. Never silently fall back. |
| Bound height law | Its prepared numerical inputs and cancellation → one baseline magnitude per sample | Finite, nonnegative metres, same ordered base identity, exact sample count. No change of axes, connectivity, frame or input buffers. The caller owns strokes, post-edit clamping and publication. |
| Side finish | Baseline plus resolved side edits → bounded height | Execute once. Bypass disabled sides with zeros. Preserve current strokes, including continuation groups and erase. Keep the separate A field outside this contract. |
| Shell construction | Base, oriented normals, A and B, native material template → paired positions and existing connectivity | Preserve front/back order, winding, rim semantics, material IDs, provenance and FLOW. Return through shared finalization. |
| Publication | Existing output plus observed revisions and identity → accepted asset or candidate | The strategy has no authority to install. A cancelled, invalid or stale candidate cannot replace accepted geometry. |

### Six baseline calculations

Set authoring units once. Width, minimum thickness `m`, amount `A` and screen length
are metres in the evaluator. Use finite parameters, `0 ≤ m ≤ A`, positive power `p`,
and a dimensionless factor `f` in [0, 1]. Every enabled side starts with
**h = m + (A − m) f**. Amount bounds the procedural depth. A thin region may never
reach it. Global peak normalization would couple separate lobes. No law silently
changes amount to compensate for a narrow region. Strokes and fields can exceed A.

| ID | Prepared inputs and factor f | Author control and failure |
|---|---|---|
| `EDGE_BAND` | Shortest edge distance D to all rims on the accepted base, including holes. With width b > 0, x = min(D/b, 1) and w = x²(3 − 2x), use wᵖ. | Width sets a physical transition. Power shapes it. Reject an unreachable rim or degenerate metric. No arrows. |
| `BETA` | Same w, plus existing directed progress u in [0, 1]. Multiply wᵖ by (u/c)^(τc) ((1−u)/(1−c))^(τ(1−c)). | Peak fraction 0 < c < 1, concentration τ > 0. Evaluate the normalized profile in log space with zero endpoints. Reversing the arrow mirrors the peak. Reject missing or broken progress. |
| `SUPERELLIPSE` | Projected axial fraction u and signed cross-section coordinate v in [−1, 1]. Use [4u(1−u)]ᵖ (1−tⁿ)^(1/n), where t = (r−v)/(1+r) left of r and (v−r)/(1−r) otherwise. | Apex −1 < r < 1 and exponent n ≥ 1. Power shapes the ends. Require an oriented cross-section at each interior sample. Pin the rim factor to zero. Report ambiguous sections. |
| `SCREENED_POISSON` | For ℓ > 0, solve (M + ℓ²K)q = M1 on free vertices with q = 0 on every rim. Use qᵖ. | Length ℓ controls the spread. Power changes fullness. No arrows. Check factorization, residual, finiteness and bounds. Reject material overshoot beyond roundoff or an unusable solve. |
| `IMPLICIT_LOBES` | Two axial Gaussian densities give an endpoint-compensated level section W. The factor is (W E)ᵖ. | Separation and second weight control the peaks. Arrows supply branched progress when present. |
| `MEDIAL_SPOKES` | Use ([4u(1−u)]^0.55 E)ᵖ for perpendicular height. A separate placement operation splits and leans the spoke. | Split controls opposite depth. Tilt rotates across the long axis using the requested normal depth. |

The [profile kernels](../src/anthroforge/native/membrane_profiles.py) use an
elliptical rim transition E = √(x(2−x)) with x = min(D/b, 1). See the
[production equations and limits](research/vcp_rest_inflation/field_and_volume_probes.md#production-model-checks).

Beta reuses arrow progress including branch length and reversal. At the endpoints,
weighted averaging produced 1.0000000000000002 on the fork example. Treat up to
32 double-precision epsilons outside [0, 1] as endpoint roundoff. Reject larger
errors and nonfinite values. The endpoints have zero profile weight.

**Initial Superellipse scope.** The [offline check](research/vcp_rest_inflation/experiment.md)
found 66 of 95 sampled levels formed a single open chain. The provisional progress
field cannot reliably assign a lateral coordinate on every branch. This implementation
uses one unbranched arrow on a single-loop strip. Project the arrow endpoint chord
and vertices into the sheet's area-weighted mean plane. Measure u over the full axial
extent, grouping positions to eight decimal places in normalized units. Split the
oriented boundary by axial direction. Each bank must cover [0, 1] exactly once.
Interpolate each bank at the sample station and map transverse distance between
them linearly onto [−1, 1]. Reject overlapping intervals, folds, gaps and degenerate
widths. The rim has zero factor. Reversing the arrow also reverses the lateral axis.
This approximation does not follow a curved centerline. Intrinsic sections and
branch assignment remain future work.

For Poisson, M is the diagonal barycentric mass and K the positive semidefinite
stiffness. The [existing native diffusion](../native/src/tissue_directions.cpp)
uses libigl's opposite sign for K. The new scalar solve uses NumPy and the
existing SciPy dependency on the triangular base. Eliminate boundary unknowns,
retain their contribution to the diagonal and solve the interior system with
`spsolve`. Reject relative residual above 10⁻⁸ or values more than 10⁻⁸ outside
[0, 1]. Check cancellation on both sides of the solve, during smoothing and between
stroke groups. A sparse factorization cannot be interrupted mid-call. The native shell
and publication paths retain job cancellation checks. The earlier strip comparison
normalized peak or volume for display.
Here the stored amplitude has the same meaning across all six choices.

### Shared processing and capability rules

1. Keep the accepted base and reconstructed guide sheet distinct. Use the base metric
   for the rim and scalar solve. Use the connected reconstructed sheet for arrow
   projection, section coordinates, stroke distance and bounded smoothing. Check material
   order between them. Compute each shared input once per job.
2. Select the law explicitly. Disabled sides contribute zero through the side step.
   Beta requires progress. Implicit Lobes shares it when arrows exist.
   Superellipse uses the arrow chord. FLOW
   retains its own arrow requirement. A missing input never selects another strategy.
3. Smooth the baseline, apply the side's [constrained field](research/vcp_rest_inflation/field_and_volume_probes.md),
   apply resolved signed strokes with continuation and erase, then apply the side
   minimum. Convert millimetres once. Apply the separate BASE
   `INFLATION` field to A after this step, scaled by A's amount. Preserve the existing
   ordering even with A disabled. Validate the result without a second clamp.
4. Keep the paired template, ordering, rim, winding and orientation even when A is
   disabled. [Panel placement](../src/anthroforge/application/membrane_placement.py)
   builds `B + a n` and `B − b n` for ordinary offsets and distributes signed
   contributions across panels for spokes. Share the native topology primitive
   without invoking the retired global weight calculation or applying power twice.
   Return through `tissue_evaluation.rest` and existing provenance and finalization.
5. Base eligibility for two sides, smoothing, relaxation, backing and boundary masks,
   and BASE fields on actual shell capabilities. Keep eligible Direct Membrane
   operations consistent across all six laws. Preserve crop restrictions in
   [retarget reviews](../src/anthroforge/application/tissue_retarget_policy.py) too.
   Explicitly reviewed source changes are separate from project opening.

## Extension rules

The six baselines share the scalar contract. Spoke placement and field edits
have independent responsibilities.

| Requested variation | Appropriate extension | What would disqualify it |
|---|---|---|
| Constrained field | Each side owns guide-bound pins. Apply a twice-screened relative correction after smoothing. | Baking pins into paint would apply the same correction twice and break independent editing. |
| Tissue feature curve | A resolved correction, or a constraint consumed by a compatible solver. Assign one owner per constraint. | Applying the same adjustment in the solve and again as a displacement doubles it. |
| Medial spokes | Each side splits an oblique vector between two material panels. Both sides keep their own tilt. | Misaligned columns change backing, guide displacement and FLOW correspondence. |
| Implicit lobes | Evaluate one positive level section over each supported material sample. Keep the same footprint. | General isosurface extraction, detached intervals or multiple occupied runs require a new representation and topology review. |

**Modifiers need semantic order.** A future feature may constrain the baseline,
adjust the finished rest height or affect the enclosing surface. Use named slots only
when the operation exists. Test a procedural ridge before signed paint so artists can
still correct it. If a constraint must survive smoothing, enforce it inside that solve
or mark it protected. The initial design has no arbitrary reorderable modifier list.

**Volume is an explicit edit.** Measurement reads a named result stage. A future
set-volume operation should vary only free parameters, call the same rest evaluator
for each candidate, honour contacts and locks, report residual or infeasibility and
accept one authored edit. No hidden redistribution during ordinary painting. Never
submit a nested job per iteration or publish its intermediate meshes.

**Skin owns visibility.** Tissue curves alter isolated geometry. A skin curve controls
how the final envelope crosses one or more contributors. Bridging, crease protection,
regional filtering and skin planes belong after guide construction. They may reference
tissue landmarks through an explicit read dependency. A skin-only edit cannot invalidate
rest or feed back into its own supporting guide.

## SOLID as review criteria

| Principle | Design decision | Change that would violate it |
|---|---|---|
| Single responsibility | A law computes baseline shape. Authoring captures intent. The finisher orders shared edits. Phase owners publish. | A Poisson solver resolves a Qt selection, writes a project or starts a guide job. |
| Open/closed | Bind supported laws explicitly in one composition function. New laws extend the set of eligible inputs and their own adapters. | Adding a law requires a new scheduler branch, separate preview algorithm or special case in every downstream stage. |
| Liskov substitution | All bound laws satisfy the same sample, unit, ownership, cancellation and failure contract. Different requirements are checked before binding. | A strategy returns reordered vertices, substitutes a different law on failure or expects hidden direction data at evaluation time. |
| Interface segregation | Edge Band consumes distances. Beta adds progress. Only Superellipse needs crosscuts. Only Poisson requires a linear system for the baseline. Field pins request their own solve. | Every law must implement remeshing, painting, volume solving or access to the whole session. |
| Dependency inversion | High-level rest processing calls a supplied numerical capability. Concrete wrappers own engine calls and native buffers. | Core records import SciPy, Qt or native handles, or each strategy finds a global session. |

Use **Strategy** for interchangeable calculations, **composition** for compatible
profile and rim choices, **Adapter** at the numerical boundary and the existing
**Command** and snapshot mechanisms for edits. The existing [application boundaries](tasks/application-boundaries.md)
and [ports and adapters approach](https://alistair.cockburn.us/hexagonal-architecture)
support this split. New public parameters still require deliberate policy, codec, UI
and test changes. Open/closed protects shared execution from an ever-growing mode switch.
An explicit set of built-ins is sufficient. Dynamic discovery, a dependency injection
container and a subclass per combination add no demonstrated capability here.

## Editing, jobs and persistence

Treat the following as separate ownership domains throughout an edit.

| State | Owner and lifetime |
|---|---|
| Authored settings | Frozen tissue parts, sides, profiles and guide-bound landmarks. Updated by shared operations and history. Retain inactive settings, presets, side copy, formulas and unit conversion. |
| Prepared data | Job-owned snapshot and leases. Resolve the guide, graph, side selections, normals and optional progress once per evaluation. Borrow only read-only buffers while their owner is live. Release temporary shells and scratch buffers on success, failure, cancellation and stale publication. |
| Provisional result | Current preview token, candidate settings, observed revisions and mesh. Inspection can read a candidate. Saving or cancelling it cannot mutate authored state. |
| Accepted result | Existing phase asset, observations and material snapshot. Intrinsic and downstream consumers read accepted inputs. Manual pending edits cannot reinterpret an old result. |
| Presentation | Selections, screenshots, draft sliders and overlay visibility stay outside numerical inputs, revisions and persistence. |

### Example of a side edit

1. A client requests `tissue.preview` with a change to an existing part and side.
   Share the same candidate construction, [profile initialization](../src/anthroforge/application/tissue_part_operations.py),
   source policy and topology guard with `tissue.inflation`. A direct edit keeps
   its existing one-step path. Preview remains optional.
2. The current preview job captures its document, resource snapshot, proposed item
   and observed revisions. Bind the law inside that job. Geometry receives owned or
   leased inputs, the engine adapter and cancellation. It cannot read live UI state.
3. The preview checks its token and observations before publication and acceptance.
   A changed support, replaced preview, context switch or invalid correspondence must
   follow the existing stale or cancellation policy. Never install the old candidate.
4. `tissue.preview.accept` installs the candidate parts through `install_inflation`.
   Shared history records one edit. The regular scheduler observes the change under
   Live, On Release or Manual settings. Committed jobs recheck revisions before publish.
5. If the same edit arrives via a [property write](../src/anthroforge/application/property_writes.py),
   [formula](../src/anthroforge/application/formula_candidates.py), [preset](../src/anthroforge/application/tissue_preset_operations.py)
   or side copy, preserve the same eligibility and topology rules plus that caller's
   specific guards. Preset field-layout checks and grouped minimum/amount validation
   cannot be lost by routing everything through a permissive setter.

### Invalidation and storage rules

| Change | First affected output or obligation |
|---|---|
| Source geometry, accepted support, resolution or pose | Existing source/base dependencies. Do not cache by tissue ID alone. |
| Parts, per-side shape, strokes, reverse, two-sided selection or tissue fields | Rest under [tissue revisions](../src/anthroforge/core/tissue_revisions.py). All six laws share the same shell layout. Check topology by actual layout, including existing protections for other sources, resolution and side count. |
| Relaxation, constraints or crop | Intrinsic. Material cropping is currently limited to eligible grid modes. Direct Membrane stays ineligible. |
| Change of supporting checkpoint or peer contribution | Use the existing guide move and displacement dependencies. Rebuild affected descendants without adding pairwise dependencies between peers. |
| Classification alone | Preserve the classification-only edit contract. Changing the label alone cannot reshape the tissue. |
| New curve or fit input that reads another object | Declare actual [dependencies](../src/anthroforge/core/tissue_dependencies.py) for preview and commit, including candidate-only reads. Reject cycles before work. |
| New editable skin masks | Skin-owned invalidation and binding checks. A tissue change may invalidate a dependent mask, while the reverse dependency is forbidden. |

Keep dependency collection explicit. Preview currently observes the target's rest
dependencies. A future edit that introduces an external curve cannot rely solely on
the old committed graph. Compute the proposal's reads, qualify them against the
captured document and recheck the same inputs at acceptance. Keep stable references
in the accepted settings. A numerical cache is unnecessary for the first release.

### Reject unsupported projects before adoption

**Before the replacement.** The [format guard](../src/anthroforge/application/vcp_format.py)
checked record kinds recursively. [Decoding](../src/anthroforge/application/tissue_codec.py)
could supply `DISTRIBUTED` when a mode is missing. [Registry validation](../src/anthroforge/core/object_registry.py)
checked authored modes through [tissue policy](../src/anthroforge/core/tissue_policy.py)
and skipped B on one-sided tissues. [Accepted material decoding](../src/anthroforge/application/tissue_material_codec.py)
constructed the same nested settings without that source check. On a serialized Direct
Membrane fixture, an unknown ID failed with a generic error. A stored `RADIAL` or
missing mode failed on authored A but passed on inactive B and in each accepted
material slot. The admission guard now checks all these slots.

**Required behaviour.** The following sequence applies to ordinary and packed projects.

1. Keep [archive version checks](../src/anthroforge/application/storage.py) and VCP kind
   checks. The reader accepts containers 16–25. Tissues without pins retain kind
   `layered_vcp_3`. Authored or retained pins require `layered_vcp_4` so earlier
   readers reject the file before losing pin data.
   Strategy support is an independent condition. Projects without affected VCPs remain
   eligible. Never infer a strategy from a container version, label or cached mesh.
2. At `vcp_format.require`, scan each scene and every retained reconstruction snapshot
   before resource reads. Build a scene-local source lookup by stable ID, independent
   of object order. Resolve `state.source` in that scope. Reject ambiguous or missing
   references. Keep kind checks for [single-record decoding](../src/anthroforge/application/object_codec.py)
   separate. A single tissue record lacks the source lookup required for full validation.
3. Check every authored part and both stored sides, including inactive parts and disabled
   sides. Check every present `rest_material`, `intrinsic_material` and `final_material`
   independently. Require an explicit, nonempty string at `inflation.mode`. Missing
   parts, sides and inflation records cannot synthesize a strategy. A null optional
   accepted result makes no assertion. Keep authored and accepted parameter values
   independent. A supported pending edit may differ from the last accepted settings.
4. Validate IDs through the same source policy used for authoring. Retain typed
   document checks for relationships, side combinations and open-axis restrictions.
   Reject malformed or unrecognized parameter records before loading geometry assets.
   Separate unsupported settings from a supported model whose guide needs repair.
   Broken arrows after a geometry edit must remain repairable. Rebuilding that model
   reports the failed prerequisite and preserves the last accepted geometry.
5. Stop on the first failure in a deterministic traversal. Include scope, VCP name and
   ID, authored or accepted slot, part, side, source and offending ID or missing field.
   Propagate the same diagnosis through [project open](../src/anthroforge/application/projects.py),
   CLI and [assembly inspection](../src/anthroforge/application/assembly_source.py).
   The [desktop open job](../src/anthroforge/desktop/project_actions.py)
   surfaces the specific error directly and retains the detail in Activity.
6. Skip adoption, synchronization, recent-file updates and history replacement. Release
   the attempted file's temporary lock, preserve any current lock, and clear the busy
   state. Keep the current document, resources, path and undo history. Desktop queuing
   currently cancels jobs and changes visible context before reading. Test that path
   separately and do not promise uninterrupted background work.

The desktop check produced this message for the retired mode in an active record.

> Cannot open project. VCP in main, Biceps (v42), Direct Membrane, authored, part main, side A has unsupported inflation strategy 'NORMAL'.

### New authoring and storage

Use the existing immutable side and inflation records. Keep common amount, minimum,
power and enabled settings. Add typed Direct Membrane values for edge width, peak,
concentration, apex, section exponent, screen length, lobe separation, balance,
spoke split and tilt. Give these quantities
explicit units and bounds. Keep inactive **supported** values across a mode edit.
Do not reinterpret the existing grid `boundary_band` or the four-station profile.
The editor starts from a 10 mm band, centred peak and apex, concentration 4,
section exponent 2 and a 9 mm screen. These are authoring defaults. No anatomical
calibration is implied.

Initialize both stored sides through [preset creation](../src/anthroforge/core/tissue_presets.py).
Retain compatible constraints for Layer and Pouch. Remove the old four-station reset
from Direct Membrane and keep it on eligible retained grids. Expose the six options
and relevant controls through the shared property catalogue, [inspector](../src/anthroforge/desktop/qml/TissueInspector.qml)
and [selection summary](../src/anthroforge/desktop/qml/SelectionEssentials.qml).
The inspector uses the source identity from tissue projection. The
[model controls](../src/anthroforge/desktop/qml/DirectInflation.qml) edit the
same settings through the existing preview and direct commands.

Persist authored values and accepted snapshots through the same codecs. Check the
writer against the admission policy so a saved project can be opened again. Repeat
the checks after side copy, formula edits, undo, retargeting and snapshot capture.
A preset's creation default is never a read fallback. Keep accepted inputs independent
until a successful evaluation replaces them.

Future curve anchors additionally need [resource reachability](../src/anthroforge/application/resources.py),
[guide moves](../src/anthroforge/application/guide_layer_edits.py), mirror orientation,
retargeting and remesh recovery. A triangle index plus barycentric coordinates is only
valid under the corresponding material mapping. Surface distance defines influence
width and does not require the artist's path itself to be geodesic.

## Implementation and release gates

**Release together.** The development branch includes the writer, strict reader,
commands, six laws, defaults and controls. Keep
legacy comparisons in tests or offline reports only. A partial release could write
projects that the same application refuses to open.

| Order | Work | Evidence required |
|---|---|---|
| 1. Specify admission | Start with failing manifest and session tests for the scope table. Add shared source policy, explicit decoding and the open error path. | Exercise retired, unknown, malformed, missing and wrong-source IDs, inactive B, inactive parts, three accepted slots, reversed object order, nested snapshots, ordinary and history packages. Verify no resource reads for unsupported IDs. Validate clean lock release, current document and undo, desktop message, CLI and assembly. Include valid retained `NORMAL`, Anchor, Fiber and a project without VCPs. |
| 2. Prove the difficult geometry | Implement cross-section preparation and the screened operator against frozen sheets. | Compare a straight and bent strip, fork, hole, tied progress, reverse and mirror. Check width, orientation, missing data, convergence, irregular triangles, cancellation and no silent substitutions. |
| 3. Bind the baselines | Extract shared preparation and side finishing. Replace both old Direct Membrane branches and any implicit default path. Keep retained construction separate. | Check the equations, units, holes, two-sided mixed laws, disabled A with a field, signed paint and erase, nonzero minimum, profile power, order, topology, FLOW and material identities. Characterize shared behaviour independently of changed depths. |
| 4. Connect all authors | Change creation, presets, inspector, commands, preview, reset, property and formula edits, retarget reviews, side copy, codecs and fixtures. | Draw without arrows. Create each preset. Exercise each law through preview and direct edit. Verify undo, a stale job, manual pending edits, accepted snapshots, save and reopen. Check the reader accepts every project the writer emits. |
| 5. Qualify one release | Remove obsolete Direct Membrane strategy paths and update authoring docs. | Compare matched peak and matched volume with the [study](research/vcp_rest_inflation/pipeline.md). Inspect representative supplied geometry and desktop errors. Check downstream guide displacement, skin and main-only integrations. Document observed numerical and performance limits. |

The [implementation checks](research/vcp_rest_inflation/qualification.md) record
strip measurements, field agreement, timing, allocation peaks, cancellation latency
and crossing counts on five saved footprints. The [field and volume study](research/vcp_rest_inflation/field_and_volume_probes.md)
covers pins, lobes and spokes on a serratus sheet. Skin editing, volume targeting
and new topology remain separate work.

### Test entry points

- [Direct Membrane](../tests/test_direct_membrane.py) and [brush](../tests/test_membrane_brush.py)
  cover the current workflow. Add law contract tests for dimensions, finite output,
  unchanged inputs, cancellation and deterministic failure. Prove Edge Band and
  Screened Poisson skip progress and two Beta sides share it.
- [Tissue contracts](../tests/test_tissue_contracts.py), [retained snapshots](../tests/test_guided_authoring.py)
  and [assembly](../tests/test_guided_assembly.py) currently protect record kinds.
  Add the source-aware mode matrix and rejection-before-adoption tests alongside them.
- [Preview](../tests/test_tissue_preview.py), [dependencies](../tests/test_tissue_dependencies.py)
  and [material state](../tests/test_tissue_material_state.py) cover token freshness,
  one-step undo, manual edits and accepted settings. Add a stale candidate-only dependency
  case before enabling external feature references.
- [Field editing](../tests/test_tissue_field_editing.py), [presets](../tests/test_tissue_preset_application.py)
  and [intersection policy](../tests/test_tissue_intersection_policy.py) anchor compatibility.
  Include side copy, formulas, guide moves, mirror, FLOW, [peer barriers](../tests/test_guide_construction_queue.py) and terminal skin checks
  in integration. Test a protected topology change that must still be rejected.
- [Architecture tests](../tests/test_architecture.py) enforce the current Python line
  limit and editor boundary. Extend checks only for concrete regressions. Use static
  interface checks and small fake laws for composition, plus real native fixtures
  for geometry.
