# AnthroForge — Muscle Paint

**0.6.0 implementation on the 0.5.4 baseline · 14 December 2026.**
See the [implementation and verification record](tasks/muscle-paint-060.md) for
current coverage and the remaining release checks.

Paint a muscle base **on one guide layer**. Follow the guide across spaces between
bones. Use **Fiber clearance** to adjust local height. **Generate Membrane** creates
editable geodesic Fibers and their Membrane. **Create Tissue** is a separate choice.

For example, paint a pectoral across the ribs on layer 0. The guide spans the spaces
between ribs, so one stroke can cross several ribs. Raise part of the base with
clearance, check where the Fibers will start and end, then generate. To add a
covering muscle, create the pectoral Tissue and choose layer 1 when it is current.

## 1. Outcome and existing contracts

| Workflow | Input | Result |
| --- | --- | --- |
| **Muscle Paint** (0.6.0) | Open directional strokes and perimeter refinements on one guide | A named session draft. Generate or Update publishes a Membrane with editable Fibers as its rails. |
| [Paint muscle boundary](../src/anthroforge/application/guide_paint.py) (0.5.3) | Connect a closed boundary, pick its interior and preview the patch | `guide.paint.commit` creates closed boundary Fibers, a clipped patch Membrane and a Tissue together. |
| [Tissue weight painting](../src/anthroforge/application/painting_consumers.py) (0.5.3) | A screen-space brush on an existing Tissue | A scalar field edit through `painting.*`. |

Keep both existing workflows available. Muscle Paint requires neither **Pick interior**
nor a separate Preview/Accept step. An ordinary loft spans its rails. A clipped guide
patch instead reads a boundary and interior. The difference matters on a ridge where
the loft can deviate from the guide between correctly placed rails.

The [guide Fiber contract](tasks/fiber-guide-attachments.md) governs capture and
transport. The [graph SCP rules](specification_052.md) govern the skeleton.
Graph SCPs and their mirrors contribute to the skeletal guide. A
[combined Qhull pass](specification_combined_qhull_passes.md) changes how that guide
is built. It creates no additional drawing layer or attachment target.

A [Fiber](../src/anthroforge/core/fibers.py) uses the `GEODESIC` engine. Every rail
of a [Membrane](../src/anthroforge/core/object_registry.py) must be a Fiber on its
support layer. An AttachedCurve can have free spans but cannot serve as a rail.
Keep the [Tissue source rules](../src/anthroforge/core/tissue_policy.py) intact.

## 2. Painting and fiber direction

Offer Muscle Paint in **Tissue · VCP → Guide surface**. If the selected layer
is waiting, clicking **Muscle Paint** requests the required guide build. Reuse
work already in progress. Open the brush only when the same layer is current.
Show build failures beside the button and allow retry. Cancelling the request
to open the brush leaves the guide calculation running.

Keep the active painting
name, associated Membrane, layer, mode, physical brush width and current action
visible while drawing. Show coverage, flow, end strips and proposed junctions on
the model. The author can orbit and continue the same painting.

- **Directional** adds coverage and establishes local Fiber flow from stroke travel.
  The first directional stroke establishes the main part. Further strokes extend
  it, merge with compatible coverage or propose branches.
- **Perimeter** adds or erases coverage while preserving the established flow.
  There is no need to trace a closed outline. Trimming or widening an end updates
  its proposed strip.

The **Brush** page opens first. Use **Membrane fit** for count, tolerances and
sampled results, and **Paintings** to start, select or discard a session draft.
The viewport readout keeps the painting name, layer, brush mode and width
visible while these pages change.

Measure width in model length units and allow adjustment during painting. The
viewport cursor is a circle centered on the pointer. Its diameter shows the
selected width at the current guide hit, before any clipping by the brush.
Zoom changes the circle's screen size while preserving physical coverage.
A muted circle off the guide uses the camera target depth for orientation.
A miss still breaks the stroke. Weight painting keeps its screen-space radius.

### Live ribbon and refinement

The stroke defines travel, width, edits and branch intent. Keep the ordered hits
and explicit misses. A temporary brush texture records visible coverage in
stroke coordinates. Measure sideways along adjoining guide triangles. Clip the
guide inside consecutive sections of this texture while the pointer moves.
Display the resulting ribbon in the 3D scene, with a translucent fill, side
edges, end strips and direction marks. Turning the view must reveal the
curvature and allow nearer surfaces to hide the ribbon.

For sparse input, trace the visible guide between consecutive pointer hits in
the captured view. Preserve the stroke order in both camera modes, including
across steep folds. Stop at explicit misses, sheet changes, occlusion and
unresolved depth jumps. A surface seen only inside a gap must not acquire a
new stroke. Preview and release follow the same reconstructed path.

A fast drag can show a coarser edge or lag behind the pointer. Keep one
read-only preview running and retain the latest complete input for the next
preview. On release, seal the gesture, disregard late previews and refine all
segments at final precision. Keep the last preview visible during that work.
Ignore presses during refinement. Generate and Update require a finished
stroke. The next stroke starts on a fresh press.

Commit a changed gesture as one undo step. A failure or cancellation restores
the accepted ribbon. A disconnected or ambiguous branch remains editable with
a correction. Use the same accepted surface for drawing, inspection and
sampling Fiber targets. Retain the unoffset guide geometry when showing
clearance. Generating a Membrane does not require a second extraction step.
Coverage textures, previews and draft surfaces are session-only.

### Turns within a stroke

When several sections cover the same point of a guide triangle, display that
material once. Preserve the ordered centerline, the exposed parts of the end
strips and the shared cuts on neighboring triangles. Leave unpainted areas
open. A turn that encloses a hole cannot form a single open loft. Keep the
ribbon visible and ask the author to widen the turn or reduce the width
before Generate or Update.

### Combining strokes

Merge touching or overlapping strokes only
on the same physical sheet with compatible local directions. A→B and B→A agree.
Crossing directions stay distinct. Screen overlap alone never merges strokes.
**Keep Separate** overrides merging. Each original stroke remains undoable.

Allow redrawing a selected stroke's direction while retaining perimeter refinements.
Changing interior flow preserves both end strips. The author relocates ends explicitly.

## 3. Branches and closed paths

Determine whether strokes can join by comparing directions where they touch
along a shared length of the same guide sheet. A bend past the end of a
stroke may fall within the brush radius. Exclude that bend from the direction
check. Preserve the main stroke's orientation, including for reverse travel.
Keep separate strokes independent when requested. A gap along the direction
of travel still needs a connecting stroke.

A directional stroke can propose a branch by entering or leaving the main area.
The author need not hit an exact boundary point. If the stroke
crosses the entire main area or has several possible roots, highlight the choices
in the viewport and require a choice before generation. Place each numbered
button at its corresponding guide edge. Keep it aligned through zoom, orbit
and viewport resize. Undoing a choice restores the unresolved stroke and its
available roots.

A single stroke can describe a whole strip. For a branch, fit enough rails to
meet the existing [surface branch rules](../src/anthroforge/core/surface_branches.py).

- The open main loft has at least two Fibers. Each branch has at least two Fibers
  rooted on the first or last main Fiber. Each Fiber belongs to one group.
- Each branch Fiber shares an explicit junction at one end with a distinct interior
  control of that outer main Fiber. Order the roots along that boundary as used by the loft.
  Intervals on the same boundary cannot overlap or share endpoints.
- A junction has one position and one clearance. The outgoing paths meet there
  even after height edits. Branches retain their own tangents beyond the junction.

Block **Generate** and **Update** for disconnected strokes, unresolved roots,
nested branches or closed Muscle Paint paths, including unbranched loops. Identify
the stroke and how to correct it, for example “Open the highlighted stroke.”
Keep the draft. Show each closed path in orange with its ends marked in yellow.
Keep the open strokes visible with their original numbers. Let the author select
the stroke and use **Move start** or **Move end** to open it. Recheck connection
and branch rules after the edit. Never drop strokes or silently split them into
separate Membranes.
Ordinary closed Curves and the closed-boundary painting tool remain supported.

## 4. Guide placement, gaps and clearance

### Choose one current layer

Use the existing [Drawing surface](../src/anthroforge/desktop/qml/GuideLayersSurface.qml)
selector. **Skeleton** (layer 0) encloses the bones. [Higher layers](skin_workflow.md)
include underlying Tissue contributions. Bind each painting to the stable layer ID
and show its current number. All strokes, strips, junctions and generated Fibers
share that layer. Choosing another layer cannot retarget a painting.

Apply the existing [layer readiness](../src/anthroforge/application/guide_layers.py)
and [guide hit](../src/anthroforge/application/guide_landmarks.py) checks. The selected
layer and its predecessors must be current. While any is missing, stale, rebuilding
or failed, block new hits and publication. Name the layer and show the next action.
Keep the last accepted surface available for inspection. A higher layer rebuilding
independently does not block painting on a current lower one.

### Distinguish two kinds of gap

| What the brush encounters | Required behavior in both modes |
| --- | --- |
| A space between bones spanned by visible, continuous guide material | Continue along the guide, including its curvature. No contact with individual bones is required. |
| The guide leaves view, is occluded, or has no valid continuation | End the segment at its last valid hit. Show the break. A later hit starts a separate segment. Let the author rotate and paint the missing connection. |

Check the full footprint. Keep paint on the visible side of the intended sheet,
including near folds and thin features. A hidden back face, a nearby fold, a bone
visible through a gap or a different guide layer must never receive stray coverage.
Do not interpolate a free-space bridge or silently snap a miss to a distant face.

### Local height

Start at zero clearance. Adjust local height as a signed distance along the guide
normal. Show the affected region, direction and value. Keep unaffected portions
fixed. One continuous adjustment is one undo action. A draft adjustment changes
the requested shape until Generate or Update transfers it to Fiber controls.

Use the existing [Fiber clearance calculation](../src/anthroforge/application/fiber_trace.py).
It smoothly interpolates control values over the captured span and offsets the
published path. The material trace stays on the guide. Changing only clearance on
an existing Fiber preserves its landmarks, support layer and geodesic capture.
If the direction is undefined, identify the location and explain why adjustment
is unavailable.

## 5. End strips and Fiber attachment

Start and end strips describe where the fitted rails begin and end on the guide.
Distribute endpoints across each strip. A strip can span several underlying bones
or lie on a raised layer. Show the proposed positions and allow adjustment. Highlight
an unsupported end and explain the correction in the viewport readout, for example
“Move the highlighted end onto layer 1.” Branch roots use the junctions in §3.

Each editable control carries a [guide landmark](../src/anthroforge/core/guide_landmarks.py).
Capture the **whole unoffset geodesic**, including crossings between controls, on
the actual traced faces. Solver samples do not become extra editable controls.
Bone contributor identities help recover a landmark. They never become per-end
bone bindings.

After generation, ordinary [Fiber evaluation](../src/anthroforge/application/guide_fibers.py)
owns propagation, even after the draft ends.

- With unchanged authored shape, guide construction generation and indexed mesh
  domain, transport the retained material path and frames with the guide.
- Moving a control recalculates and captures each affected Fiber in full. A guide
  reconstruction requires [landmark recovery](../src/anthroforge/application/guide_correspondence.py)
  and a new capture, even if face counts match. Preserve the intended side.
- A missing or ambiguous match requires repair. Keep the last accepted result
  identifiable and prevent an invalid capture from reaching dependent construction.

## 6. Generate, update and undo

Use only icon buttons in the active [workbench tool row](workbench_interaction.md).
The first button is the primary action. It generates or updates the Membrane
and changes to **Cancel work** while a job runs. Show action names on hover
and keyboard focus. Separate **Exit** from the construction actions and keep
it visible. Show corrections in the viewport readout and highlight their
locations on the model. Return focus to the entry point on exit.

| Action | Effect | Undo |
| --- | --- | --- |
| Stroke, redraw, perimeter or clearance gesture | Edit only the active draft. | Reverse that gesture, including its effect on merged coverage. |
| **Generate Membrane** | Publish the fitted Fibers, junctions and one editable Membrane together. Select the Membrane and offer **Create Tissue**. | Remove only construction introduced by Generate. Return to the draft with its stroke history. |
| **Update Membrane** | Apply the edited draft to the associated Membrane in place. Preserve valid dependencies and respect shared sources and topology locks. | Restore the preceding construction. Keep the edited painting. |
| **Create Tissue** | Use the generated Membrane as the existing source. End its painting on successful creation. | Reverse Tissue creation through ordinary history. Keep the Membrane. |

Update must protect shared Fibers, including indirect changes through a junction.
When blocking a change, identify the first affected Fiber in painting order,
name an available consumer and count other uses and mirrors. Offer a recovery
action appropriate to the edit. Keep internal object paths out of the message.
Recheck ownership and references when the job publishes. Automatically remove
unused Fibers that this painting generated and still owns exclusively. Preserve
externally used Fibers, including followers and shortcut targets. The requested count describes
the Membrane's sources. Cleanup and the new layout share one undo step.

Use one shared undo history with one step per changed action. Strokes never rebuild
the authored Membrane on release. Generate and Update leave the guide stack unchanged.
Publish all construction in one transaction. A failed or cancelled operation leaves
the draft and last valid construction available without partial rails or duplicate
output. Previews and unchanged gestures add no undo step.

Use the [existing source operation](../src/anthroforge/application/tissue_operations.py)
for **Create Tissue**. Pass the generated Membrane ID as `source` to `tissue.create`.
This reuses the Membrane, ensures a successor layer and schedules evaluation. Rejected
creation leaves the painting available. Once the Tissue is authored, report subsequent
Tissue or raised-guide evaluation failures on those outputs. Do not repeat creation.

## 7. Temporary paintings and their lifetime

Keep a named **Paintings** list in the tool, separate from scene objects. Include
unfinished paintings and those whose generation was undone. Switching paintings
or selecting an associated Membrane can resume its draft on its original layer.
Only one painting is active per editing context.

Store paintings, unapplied changes and stroke history only in the session. A paint-only
edit leaves a clean project clean. Normal saves, extended saves and recovery retain
ordinary generated construction and its captures. Reopening restores no painting.
Use the usual unsaved-project behavior without an extra paint-loss warning.

Apply the original discard rules to the part of the guide that received paint.
For example, an edit to a rib can reshape that area on layer 0. An edit to an
underlying muscle can do the same on layer 1. A new guide revision invalidates
pending results. Discard the draft only when the change affects its support.

| Event | Draft behavior |
| --- | --- |
| Camera, visibility, name, color or unrelated edit that leaves the painted support unchanged | Preserve completed strokes. Visibility affects subsequent hits. |
| Switch drawing layer or painting during a gesture | Cancel the unfinished gesture and its provisional work. Keep completed drafts associated with their own layer. |
| Supporting guide becomes pending or fails | Suspend dependent work. A pending or rejected candidate alone does not discard a draft. |
| Common rigid motion of the complete painted support | Move the painting coherently, preserving physical width and signed clearance. |
| An accepted edit changes the shape, topology or relative positions of the painted support | Discard the affected painting. Retained Fibers still follow §5. |
| Support layer removed or associated construction rebound to another layer | End the affected painting. Retain the ordinary review and rebind rules for generated construction. |
| Ordinary geometry, construction or binding edit to the generated Fibers or Membrane, including manual clearance editing | Keep the ordinary edit and discard its painting. |
| Ordinary deletion of the Membrane | Discard its painting. Follow normal source deletion rules. Undo Generate instead preserves the painting. |
| Successful Tissue creation, explicit discard, document close or document switch | End the corresponding temporary painting. |

Discarding a painting leaves retained construction and its propagation intact.
Undoing a source change, manual edit or deletion that discarded a painting restores
its associated temporary state within the same document session. Redo reapplies the
transition. Never revive state from a closed document or a different variant.

## 8. Approximation quality and findings

Choose a manageable Fiber count automatically. An explicit count sets the exact total
across the entire Membrane. Reserve at least two distinct Fibers for the main sheet
and two for each branch. Reject an impossible count and keep the draft. Allocate the
remaining Fibers where the measured shape and direction errors need them most.
Compare candidates by the larger of distance divided by distance tolerance and axial
angle divided by angular tolerance. Break ties with the lower remaining ratio. Fit the painted coverage, guide curvature, clearance-adjusted shape,
axial flow, narrow extensions, end strips and branch seams. Smooth hand jitter only
within the requested accuracy. Keep spatial tolerance in app length units separate
from angular direction tolerance. A small Fiber budget cannot relax either target.

Evaluate the assembled Membrane between rails as well as along them. Compare the
published shape with the requested height and the underlying trace with the intended
guide footprint. Reversing a stroke must not introduce a 180° direction error.

| Finding | Generate and Update |
| --- | --- |
| Missing support, invalid trace, mixed layers, disconnected or closed paths, unresolved junctions or unsupported topology | Block publication. Identify the affected layer, strip or stroke and a correction. |
| Valid construction misses a spatial or angular target | Publish it. Show each missed target with measured error, requested tolerance and affected area. Label sampled estimates as sampled. |
| Bone penetration | Allow publication and report an advisory Issue. |

A tolerance miss cannot excuse invalid construction. Keep guide audits, Tissue
validation and collision reporting independent. Introduce no automatic repair,
implicit routing or blanket Tissue self-intersection rejection.

## 9. Superseded proposals

The original interview through Q45 (29 October 2026) and the 6 December workbench
review established the interaction and publication rules. The 12 December guide
decision resolves the [earlier conflict over VCP eligibility](tasks/guided-vcp-refinement/README.md#q-037).

| Earlier assumption | Current requirement |
| --- | --- |
| Paint on visible or selected SCPs and bind each endpoint to a bone | Paint on one selected guide. End strips constrain layout. The complete geodesic follows that layer. |
| Track a background bone depth threshold with a modifier override | Use visible, continuous guide hits across the brush. No bone-depth threshold or override is needed. |
| Bridge unsupported spans in free space with a separate depth handle per gap | Follow the guide across bone gaps. Reconnect missing guide hits explicitly. Use Fiber clearance for height. |
| Fit free authored curves and optionally switch those Fibers to ROUTED | Fit geodesic Fibers with guide landmarks and retained captures. |
| Accept closed Muscle Paint loops or split disconnected coverage into several outputs | Keep the draft for correction and block both actions. |
| Rebuild on stroke release, save drafts, or keep repainting after Tissue creation | Explicit Generate or Update, session-only history and separate Tissue creation that ends the painting. |
| Block on a missed tolerance or bone penetration | Publish structurally valid construction with the corresponding advisory findings. |

## 10. Research and implementation acceptance

The [original method review](muscle_paint_research.md) inventoried the addon sparse
Fiber planner and smooth-base fitter against 0.4.3. Reassess those ideas against
actual geodesic rails, clearance and the [current surface evaluator](../src/anthroforge/application/surface_evaluation.py).
The [fitter](../src/anthroforge/application/muscle_paint/fit.py) measures actual native lofts.
Sampling and numerical defaults still need broader anatomical qualification.

Follow the [engineering guidelines](engineering_guidelines.md). Share availability,
draft edits, generation, validation, findings and history between desktop and headless
Authoring. Use native numerical work and the existing coordinator. Give workers owned
snapshots, independent of the UI. The [original painting lifecycle](painting_system.md) supplies
patterns for capture, cancellation and ownership. Physical-width directional effects use
[session history](../src/anthroforge/application/history.py) and the shared
[authoring operations](authoring_api.md#muscle-paint-in-060). Project files retain
ordinary construction without a new painting record.

Check the support of each continuous run in the focused workspace. If all
known contributors to a run are outside, reject the whole gesture and restore
the accepted preview. Earlier strokes cannot authorize a new run. Preserve
the existing rule for support with no known contributors.

Apply perimeter edits at the affected stations of the current ribbon and
clearance on the covered guide triangles at the time of the edit. Extending the
ribbon later must not activate a missed region. An ineffective edit preserves
the current result, fit findings, support, draft revision and Undo/Redo position.

Capture the editing context, draft revision, stable layer ID, accepted guide asset
and revision, and all output dependencies. Enforce workspace and read-only mirror
rules. Recheck inputs, permissions and the initiating undo step before publication.
Release resources from obsolete or cancelled jobs. Their results cannot overwrite
later edits, revive an undone result or mutate another context.

| Check | Evidence required before release |
| --- | --- |
| First use and tool separation | Paint two named pectorals, correct a highlighted end, Generate, Update and find Create Tissue. Repeat the existing closed-boundary and weight workflows unchanged. |
| Placement | Paint across rib gaps on layer 0, including a combined pass with mirrors, then over an underlying Tissue on a raised layer. Check folds, occlusion, missed hits, reconnection, camera rotation, zoom and brush edges in both modes. |
| Direction and topology | Exercise opposite and crossing strokes, Keep Separate, perimeter trim, redraw, narrow tips and real branches. Reject closed paths, disconnected areas, mixed layers, ambiguous roots, nested and overlapping branches. |
| Attachment and height | Check every trace crossing, positive and negative clearance, fixed landmarks, shared junction position and one undo per gesture. Verify material transport, full recapture on reconstruction and visible repair on ambiguous recovery. |
| Fit and findings | Compare actual loft interiors, seams and end strips with independent holdout samples and multiple views. Force separate spatial and angular misses, penetration and a structural failure. Check the published result in each case. |
| Lifetime and ordering | Exercise every §7 transition. Undo Generate, then undo clearance and individual strokes, redo and reopen. Try failed Update, rejected Tissue creation and a failed successor build. Verify saved construction without drafts. |
| Publication and parity | Change layers, rebuild support, edit the draft, undo, cancel and close during pending work. Verify no stale or partial output, read-only mirror and workspace protection, and matching desktop and headless results. |

Profile capture, projection, fitting, validation, publication and retained resources
separately on representative geometry. Inspect actual shapes and interactive behavior.
The [existing Fiber tests](../tests/test_guide_fiber_workflow.py) and
[transport tests](../tests/test_guide_fiber_transport.py) cover prerequisites only.
