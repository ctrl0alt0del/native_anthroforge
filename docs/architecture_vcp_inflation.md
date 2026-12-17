# VCP rest inflation architecture

**Proposed design · 17 December 2026 · no runtime or project format changes**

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

Start with Direct Membrane. Preserve Anchor, Fiber and retained grid construction.
Muscle, fat and tendon labels may select initial settings. Geometry eligibility continues
to follow the source and its available coordinates. No contraction or time evolution.

## Why the boundary goes here

The research branch uses the 0.6.2 baseline. The relevant rest path was also inspected
on local main `7a65ea9f`. The following observations describe existing code.

| Existing owner | Invariant or coupling that matters |
|---|---|
| [Command declarations](../src/anthroforge/application/command_sets/tissue.py) and [operations](../src/anthroforge/application/tissue_operations.py) | Commands already share guards and history. Mode initialization, side edits, topology checks and installation belong to the edit boundary. |
| [Preview](../src/anthroforge/application/tissue_preview.py) and [phase jobs](../src/anthroforge/application/tissue_tasks.py) | Both reach [tissue_evaluation.rest](../src/anthroforge/application/tissue_evaluation.py). Preview acceptance installs candidate **parts** into the current tissue. The preview mesh stays provisional. |
| [membrane_inflation](../src/anthroforge/application/membrane_inflation.py) | One module currently prepares support, selects the envelope, evaluates heights, resolves paint, constructs a shell, validates arrows and authors strokes. A new model would otherwise spread mode checks across those concerns. |
| [membrane_field](../src/anthroforge/application/membrane_field.py) and [native shell](../native/src/tissue_normal_shell.cpp) | The native shell supplies topology and initial offsets. Python also performs numerical work including sparse paths, interpolation and smoothing. Changing the owner and the algorithm together would obscure parity failures. |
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

### Minimal implementation map

Paths below are relative to `src/anthroforge/`. Names in the proposed column are
suggestions. Keep the existing public entry points during migration.

| Responsibility | Existing location | Proposed change |
|---|---|---|
| Values, mode eligibility, stage compatibility | `core/tissue_settings.py`, `core/tissue_policy.py` | Keep immutable records and source policy. Expose direct requirements from one pure policy shared by edit validation, preparation and client reads. |
| Author a thickness stroke | `application/membrane_inflation.py:paint`, `samples` | Move gesture validation, picking and landmark capture to `application/membrane_thickness.py`. Retain the `tissue.thickness` command and install path. No evaluator mutates a session. |
| Resolve the material sheet | `application/membrane_inflation.py:context`, `membrane_field.py`, `membrane_directions.py` | Extract shared preparation into `application/membrane_preparation.py`. Reuse the current sheet and direction helpers. Painting can request projection without computing a belly profile. |
| Bind a baseline | `application/membrane_inflation.py:envelope`, `height` | Make `application/membrane_laws.py` the explicit binding site for existing Normal and Longitudinal. Pass only each law's prepared inputs. |
| Orchestrate rest | `application/membrane_inflation.py:evaluate` | Retain this entry point. Finish sides in one fixed sequence. Return the existing [TissueOutput](../src/anthroforge/application/tissue_output.py) to the shared phase boundary. |
| Numerical kernels and lifetime | `native/tissue_shapes.py`, `native/src/tissue_normal_shell.cpp` at repository root for C++ | Wrap existing routines first. Put new heavy numerical loops in native code. Move existing Python math separately with differential tests. |
| Persist, schedule and publish | Existing codecs, phase jobs, dependency and result modules | Preserve one implementation of each. No new job graph, session service, cache or mutable plugin registry for the extraction. |

Move arrow validity checks to a source-owned pure helper used by editing, support
preparation and FLOW. Keep geometry-dependent checks in preparation. Drawing, painting
and FLOW need not import the choice of inflation strategy. Retain public forwarding
functions only while callers are migrated. Keep new functions cohesive and at most 15 lines.

## The strategy contract

**Bind once per enabled side, evaluate in bulk.** An immutable request identifies the
accepted base, material ordering, orientation, settings, relevant guide references and
which sides participate. Use the existing captured job inputs. Resolve references against
that snapshot before binding a law. An evaluation-scoped prepared sheet owns or borrows
the relevant mesh leases, material graph and normals. Progress is computed once if any
enabled side requires it. A law receives only the data it uses.

The following Python signatures illustrate the proposed seam. They are a design sketch.
`HeightField` denotes an owned numerical vector with a base identity. `Cancel` denotes
the existing job cancellation capability. These names add no public API.

```python
from typing import Protocol


class BoundHeightLaw(Protocol):
    def __call__(self, cancel: "Cancel") -> "HeightField": ...


def finish_side(law: BoundHeightLaw, edits: "SideEdits", ops: "SideOps", cancel: "Cancel"):
    baseline = law(cancel)
    ops.check_layout(baseline)
    smooth = ops.smooth(baseline, edits.smoothing, cancel)
    corrected = ops.apply_strokes(smooth, edits.strokes, cancel)
    return ops.lower_bound(corrected, edits.minimum)
```

Here `SideOps` is the small set of shared numerical functions used by the finisher.
It has no policy lookup or publication method. Bind them at construction. A simple
function or partial satisfies the callable contract. Use a [structural protocol](https://typing.python.org/en/latest/reference/protocols.html)
when multiple implementations need a named contract. Keep one-off operations as functions.

| Boundary | Input and result | Invariants |
|---|---|---|
| Requirements | Source and active side settings → requested data and supported operations | Reject unsupported combinations before evaluation. Recheck actual material, directions and correspondence at capture. Never silently fall back. |
| Bound height law | Its prepared numerical inputs and cancellation → one baseline magnitude per sample | Finite, nonnegative metres, same ordered base identity, exact sample count. No change of axes, connectivity, frame or input buffers. The caller owns strokes, post-edit clamping and publication. |
| Side finish | Baseline plus resolved side edits → bounded height | Execute once. Bypass disabled sides with zeros. Preserve current strokes, including continuation groups and erase. Keep the separate A field outside this contract. |
| Shell construction | Base, oriented normals, A and B, native material template → paired positions and existing connectivity | Preserve front/back order, winding, rim semantics, material IDs, provenance and FLOW. Return through shared finalization. |
| Publication | Existing output plus observed revisions and identity → accepted asset or candidate | The strategy has no authority to install. A cancelled, invalid or stale candidate cannot replace accepted geometry. |

### Exact compatibility path

1. Keep the accepted base and reconstructed guide sheet distinct. Native boundary
   weights use the base. Direction seeds, stroke distances and bounded smoothing use
   the connected reconstructed sheet. Preserve orientation and clearance. Use metres
   internally and convert existing millimetre stroke values once.
2. Preserve the existing native template for side A even when its baseline is disabled.
   Initially adapt its sampled offsets instead of replacing the native weighting formula.
   Retain the side B evaluation convention and the existing choice of template and winding.
3. Normal uses the existing baseline `m + (amount − m) w^p`. Longitudinal obtains unit
   offsets with amount 1 and minimum 0, then applies the interpolated four depths.
   In both cases the finisher applies the lower bound after smoothing and corrections.
   Computing the Normal pedestal once and clamping later are distinct operations.
4. Only enabled Longitudinal sides request progress during evaluation. Selecting that
   mode explicitly still performs the current arrow guard. A missing or broken direction
   invalidates that request. An eligible Normal calculation needs no arrows.
5. Apply the permitted BASE-domain INFLATION field to side A **after** side finishing,
   scaled by A's amount. The current field add occurs outside the enabled-side check.
   Characterize this edge case before changing anything. Preserve field eligibility and
   the current order. Do not insert a second clamp. Reject invalid numerical output.
6. Assemble `B + a n` and `B − b n` with the oriented normal. Return through
   `tissue_evaluation.rest`. Keep accepted material capture, content reuse and
   topology finalization in their existing callers. A mesh accepted for display
   can still be unsuitable for measuring enclosed volume.

## Extension rules

The six research examples have different responsibilities. Putting all six behind
one interchangeable mesh producer would hide incompatible preconditions and outputs.

| Requested variation | Appropriate extension | What would disqualify it |
|---|---|---|
| Beta or more longitudinal stations | Amplitude along prepared progress. Combine with an eligible transverse shape. | No valid direction or ambiguous assignment to a branch. |
| Superellipse or physical edge band | Transverse section or rim factor. Replace the corresponding factor once. | A superellipse needs valid crosscuts. A rim band only needs identified boundaries and distances. |
| Screened Poisson | Alternative baseline law on the prepared sheet with its own boundary constraints. | A proposal that ignores holes or changes the sheet layout fails this contract. |
| Pinned field or tissue feature curve | A resolved correction, or a constraint consumed by a compatible solver. Assign one owner per constraint. | Applying the same adjustment in the solve and again as a displacement doubles it. |
| Medial spokes | A parallel split along the current normal may fit two heights. Oblique independent directions require a separate placement and shell contract. | Misaligned columns change backing, guide displacement and FLOW correspondence. |
| Implicit lobes | A sampled single interval can qualify only with verified correspondence and compatible support. | General isosurface extraction, detached intervals or multiple occupied runs require a new representation and topology review. |

**First new behaviour to test after parity.** Use an opt-in physical edge width on
Direct Membrane. Derive a local rim factor from connected boundary distance in metres.
Use it with Normal or Longitudinal. Keep the original global normalization for an absent
setting. Where possible use the existing [normal weight input](../src/anthroforge/native/tissue_shapes.py)
with **unpowered** weights so the native shell applies Profile power exactly once.
Validate the distance domain on a curved sheet and a fork. Avoid repurposing a retained
grid setting merely because it already has a similar name. The final choice of physical
distance domain and serialized option is open until that test.

**Modifiers need semantic order.** Preserve the legacy sequence above. For a new
feature, decide whether it constrains the baseline, adjusts the finished rest height,
or affects the enclosing surface. Use named slots only when the operation exists.
Test a procedural ridge before signed paint so artists can still correct it. If a
constraint must survive smoothing, enforce it inside that solve or mark it protected.
The initial proposal has no arbitrary reorderable modifier list.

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
| Interface segregation | Normal consumes base offsets. Longitudinal also consumes progress. Projection, shell assembly, volume measurement and skin fit are separate capabilities. | Every law must implement remeshing, painting, volume solving or access to the whole session. |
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
| Parts, per-side shape, strokes, reverse, two-sided selection or tissue fields | Rest under [tissue revisions](../src/anthroforge/core/tissue_revisions.py). Preserve separate topology guards. A switch across the current Normal signature still requires the existing check. |
| Relaxation, constraints or crop | Intrinsic. Material cropping is currently limited to eligible grid modes. Direct Membrane stays ineligible. |
| Change of supporting checkpoint or peer contribution | Use the existing guide move and displacement dependencies. Rebuild affected descendants without adding pairwise dependencies between peers. |
| Classification alone | Preserve the classification-only edit contract. Changing the label alone cannot reshape the tissue. |
| New curve or fit input that reads another object | Declare actual [dependencies](../src/anthroforge/core/tissue_dependencies.py) for preview and commit, including candidate-only reads. Reject cycles before work. |
| New editable skin masks | Skin-owned invalidation and binding checks. A tissue change may invalidate a dependent mask, while the reverse dependency is forbidden. |

Keep dependency collection explicit. Preview currently observes the target's rest
dependencies. A future edit that introduces an external curve cannot rely solely on
the old committed graph. Compute the proposal's reads, qualify them against the
captured document and recheck the same inputs at acceptance. Keep stable references
in the accepted settings. A numerical cache is unnecessary for the first extraction.

The first refactor must round-trip existing data with no new fields or defaults.
Keep archive admission in [storage](../src/anthroforge/application/storage.py) separate
from [record admission](../src/anthroforge/application/vcp_format.py). On this baseline,
the reader accepts container versions 16 through 25. The tissue record kind is
`layered_vcp_3`. An accepted container cannot grant permission to reinterpret an older
VCP kind, including one in a retained snapshot. [Contract tests](../tests/test_tissue_contracts.py)
exercise these decisions separately.

For later controls prefer a small typed value under the appropriate side or inflation
record. Persist just the authored values and references. Keep the shared
[tissue codec](../src/anthroforge/application/tissue_codec.py) and
[accepted material codec](../src/anthroforge/application/tissue_material_codec.py)
consistent. Audit schema admission, unknown values, presets, reset, inactive settings,
undo, save/reopen and the property catalogue. When an edit extends beyond parts,
extend preview acceptance deliberately. Never replace the full live tissue with a
captured draft.

Persistent curve anchors additionally need [resource reachability](../src/anthroforge/application/resources.py),
[guide moves](../src/anthroforge/application/guide_layer_edits.py), mirror orientation,
retargeting and remesh recovery. A triangle index plus barycentric coordinates is only
valid under the corresponding material mapping. Surface distance defines influence
width and does not require the artist's path itself to be geodesic.

## Migration and acceptance

Each step can be reviewed independently. The first two change no user-facing behaviour.

| Step | Work | Evidence before moving on |
|---|---|---|
| 0. Characterize | Capture existing Direct Membrane results and errors before extraction. | Compare both enabled sides, disabled A with optional field, B-only progression, reversal, nonzero minimum, smoothing, overlapping strokes and erase. Include a hole, a fork and broken arrows. |
| 1. Extract | Separate stroke authoring and shared preparation. Bind the two current laws. Preserve native template generation and the existing arithmetic. | Same positions, order, topology, fields, errors and accepted provenance. Preview, direct edit and save/reopen agree. No new mode, schema, job or required extra click. |
| 2. Prove extension | Prototype a physical rim width in the existing fixed-layout path. Compare global and local normalization. | An unchanged distant branch stays stable. Measure mid-section depth, placement, area, volume and edit time. Reject invalid bands. Keep defaults unchanged. |
| 3. Extend by evidence | Test peak and asymmetry, then one protected feature curve, then explicit volume setting. | One change per comparison with matched peak and matched volume. Require measurable improvement or less authoring work. Test failures and impossible targets. |
| 4. Separate surface work | Prototype skin grouping and feature visibility on frozen accepted anatomy. | Same rest and finished geometry across skin variants. Verify clearance and inspect silhouette, section and crease changes. |

If a future implementation moves numerical loops to C++, first compare the new adapter
against the original on identical inputs. Measure cold and warm runs, memory, cancellation
latency and error distributions. Do not claim a speedup or relax parity from a synthetic
shape alone. Use user-supplied geometry for reconstruction tests.

### Test entry points

- [Direct Membrane](../tests/test_direct_membrane.py) and [brush](../tests/test_membrane_brush.py)
  cover the current workflow. Add law contract tests for dimensions, finite output,
  unchanged inputs, cancellation and deterministic failure. Use a spy to prove Normal
  does not request progress and two enabled Longitudinal sides prepare it once.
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
  interface checks and small fake laws for composition, plus real native parity fixtures
  for geometry.

**First review decision.** Confirm the same-material, scalar-height boundary for Direct
Membrane. The proposed first implementation captures and separates existing behaviour.
New settings, non-normal growth, remeshing and final skin controls remain separate
decisions. The [measurement work](research/vcp_rest_inflation/experiment.md) supports
testing local shape controls first. It provides no evidence for replacing every tissue
construction with a global solve.
