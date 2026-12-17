# VCP rest inflation · manual QA

## Six models and Constrained Field · 17 December 2026

### Retest of findings 11 to 14

**All four reproductions passed on Windows.** The retest used isolated copies
of the saved serratus and two-sided strip. The original observations follow
for comparison. These checks address the attached state before failure. They
do not restore work already saved as detached.

1. **Full Recalculate.** Updating the minimum on Medial Spokes and running
   Recalculate kept the first two support checkpoints current and brought
   Tissue displacement to Current. The saved copy retained the active support,
   seven guide rows, no detached work and ready base, rest, intrinsic and final
   results. A separate Screened Poisson command replay also passed. Republishing
   unchanged skeletal meshes had advanced input revisions under the guide.
   Whole-project refresh now checks accepted geometry against its authored and
   input revisions. Pending edits and explicit targets still rebuild.
   The wider retest also reproduced repeated guide builds on a hooked skeleton
   in both the task branch and the previous main. Only the last reused skeletal
   checkpoint received fresh input revisions. The solver verifies geometry,
   settings and dependencies for every [reusable prefix](../../src/anthroforge/application/skin_avbd_identity.py).
   [Installation](../../src/anthroforge/application/guide_instances.py) now records
   the verified reads for every such enclosure while retaining identity and
   preserving the independent reads of intervening displacements.

   A packaged follow-up on `ec5b860c` also tested a second manual refresh
   after saving and reopening. Although the anatomy remained attached, the
   displacement returned to Waiting when the downstream skeletal batches
   finished. The membrane and three tissue phases had received new revisions
   for unchanged inputs. Whole-project refresh now also checks the Direct
   Membrane and all four tissue phases for available assets, matching input
   revisions and matching authored revisions before reusing them. A pending
   edit, missing asset, failed result or explicit target still requests work.
   Repeating the same command on the same saved state now brought all seven
   checkpoints to Current. A third refresh preserved the displacement mesh.
   A fresh session reopened all seven as current and refreshed again without
   changing any of the seven checkpoint IDs.
2. **Retry.** A test-only, one-shot failure in displacement evaluation made
   the Activity action available after the first fix removed the original
   trigger. Retry succeeded on the requested layer. The saved copy retained
   the same support and all seven rows, with no detached work. Activity keeps
   the failed attempt in history. A stale parent is rejected before scheduling
   with a message identifying the required checkpoint.
3. **Smaller previews.** The green Ready mesh replaced the previous silhouette
   on the strip. A side B split of 1 removed the lower bulge before Accept.
   The accepted profile matched, and one Undo restored 0.38. Reducing Beta
   depth on A from 0.095 to 0.015 m lowered the crest before acceptance.
   Cancel restored 0.095 m. All six entries were present in the picker.
   A separate scene check on the serratus verified that all five visible
   instances used the candidate mesh and Cancel restored every original.
   Mirrored previews reflect the candidate rest mesh. Acceptance still
   evaluates the final mirrored geometry independently.
4. **Precision.** Clicking Minimum thickness selected 0.00025 m. Clearing it
   and pressing Tab restored the same value. Editing to 0.0001256 m kept all
   digits visible. Both the authored and final material in the saved project
   contained that exact value.

The [refresh tests](../../tests/test_membrane_refresh.py) cover pending changes,
explicit targets and the stale-support refusal. The pose batching and shared
hook tests both completed with automatic guide building enabled after the
checkpoint fix. The viewport and input tests
cover candidate replacement, cancellation and exact display. This pass does
not qualify the separate final skin pipeline. Crossings remain advisory.

### Original observations on `6272e5d9`

The earlier ten retests below describe the initial release. This pass used the Windows desktop
from source with the 0.6.2 native runtime, an arrowed two-sided strip in Live
mode and isolated copies of the serratus project in Manual mode. The serratus
tissue itself uses On release. Crossing findings were advisory throughout.

### 11 · High · Full Recalculate invalidates the guide used by the membrane

On a fresh copy with the first two checkpoints current and the third waiting,
open **Calculation → Recalculate**. Activity reports that evaluating Serratus
anterior and building its displacement layer require a current guide at
checkpoint 2 (Head). The last visible tissue can remain on screen. Replaying
the command showed stale support layers and failed tissue output. Expect the
prerequisites to finish before the dependent jobs run, or a clear instruction
to rebuild the support first.

The Windows reproduction used Medial Spokes with two pins. A separate command
replay with Screened Poisson and a 0.00025 m minimum reproduced the same failure
on both `main` at `7dc493c1` and the task branch. The global
[evaluation request](../../src/anthroforge/application/application_evaluation.py)
includes skeletal evaluation as well as tissue construction. The
[landmark check](../../src/anthroforge/application/guide_landmarks.py)
requires the support to be current. The precise scheduling cause is unconfirmed.

**Verified alternative before failure.** Reopen the known-good saved copy.
With checkpoints 1 and 2 still current, expand **Guide surface** and rebuild
**3 · Tissue displacement** directly. It reached Current and the connection
survived saving. Recovery of an already detached project remains unverified.

### 12 · High · Retrying the failed guide build detaches the serratus

After 11, use **Activity → Build guiding surface layer → Retry**. The new job
built a skeletal guide. The displacement row disappeared, leaving six rows.
The panel asked for a checkpoint and listed the membrane and tissue as detached
work. The project could be saved in this state. Its manifest contained one
detached group, an empty active checkpoint and failed rest and final results.

Independent `job.retry` replays confirmed seven layers and no detached groups
immediately before Retry, then six layers and one detached group afterwards.
This occurred on both `main` with Screened Poisson and the branch with Medial
Spokes. Expect Retry to preserve the attachment or explain that a separate
repair is necessary. Check [automatic job retry](../../src/anthroforge/application/skin_jobs.py)
and [stage selection](../../src/anthroforge/application/skin_pipeline.py).
Avoid saving this result over a working project.

### 13 · High · The old shape hides a smaller inflation preview

Hide the box and skin overlay on the arrowed strip. In Front view, set Beta on
A to 0.095 m and preview 0.015 m. Ready still shows the old crest. Accept
reveals the smaller profile. Undo restores 0.095 m. With Implicit Lobes on A
and Medial Spokes on B, preview a B split of 1 from 0.38. The old lower bulge
remains visible until Accept. The same overlap obscured the serratus tilt edit.

Expect the candidate silhouette to be readable before acceptance.
[Scene publication](../../src/anthroforge/desktop/scene_projection.py)
retains the original rows and adds a [translucent preview](../../src/anthroforge/desktop/surface_scene.py).
This pass established a display problem. The accepted settings were correct.

### 14 · Medium · Minimum thickness hides meaningful precision in metres

Enter 0.00025 m on the serratus and press Enter. The inspector displays 0.0003 m
and selects 0.0003 when clicked again. A save and fresh open showed the same
rounded text. Both the authored value and accepted geometry settings in the
archive retained 0.00025 m. The [control](../../src/anthroforge/desktop/qml/TissueInspector.qml)
inherits four decimals. Editing should expose the precise value.

### Checks that passed

- All six models produced distinct strip profiles. Lobe separation 0 merged
  the peaks and 0.5 separated them. A weight of 0.1 reduced the second peak.
  Side B retained its Superellipse during A edits and could then switch to Spokes.
- Clearing Minimum thickness and leaving by Tab or the model picker restored
  the value. Subsequent edits worked. The earlier stuck blank field did not recur.
- Cancel restored 23° after a −34° trial. Accepting a scrub to −18° and a
  split of 0.55 created one undoable change. Redo restored both values.
- A missed pin was rejected and the next valid click succeeded. Moving a pin
  and undoing the move restored its location. Side selection followed the
  inspector during painting and pin editing. The mixed strip retained the
  35 mm and 12 mm spreads independently and stored the stroke only on B.
- Both projects reopened. The serratus retained lifts of −75% and +25%.
  The strip retained both models. The saved authored parts matched the
  accepted rest, intrinsic and final parts in both successful saves.
- Opening retired Direct Membrane Normal or Longitudinal, or an unknown
  final-material B strategy, showed the offending strategy and kept the
  current strip open.

No application changes, portable build or end-to-end skin qualification were
part of this pass. A concurrent control run hit a CUDA memory budget on a
later guide batch. Running the main control alone completed all six skeletal
batches and still reproduced 11 and 12.

## Initial release

All ten original reproductions passed after fixes in `50adf286`.

## Follow-up · Minimum thickness stays blank in 0.6.2

In the installed `7dc493c1` desktop, clicking a number could hide its text before
the first keystroke. Leaving an empty value moved focus without finishing the
edit. The field then ignored clicks. To recover with Screened Poisson selected,
open its model picker, press Escape, then Tab twice to focus Minimum thickness.
Press Escape to restore the stored value. This recovered the live serratus field
without committing an edit.

The shared numeric editor now retains the displayed text on entry and abandons
invalid input on focus loss. Untouched rounded text never overwrites the stored
number. The [Qt regression check](../../tests/numeric_field_probe.py) exercises
the tissue inspector with an unchanged value, blank input, incomplete numbers
and a valid replacement. Separate desktop checks covered dragging, undo and
preview cancellation.

## Retest

Repeated the Windows Qt desktop checks on the fixes branch and on its combined
source with local `main` at `7a65ea9f`. Used Qt Test mouse and keyboard input,
the native guide strip and a retained closed-rail project. Inspected both the
1440 × 900 and 1050 × 680 layouts. Commands covered API-only edits and measurements.

| ID | Verified result |
|---|---|
| 01 | Closed rails offered Control Point, Distributed and Normal. Inactive B rejected Section Profile with unchanged history and document. Save As and reopen preserved both stored sides. |
| 02 | After switching B to A, one stroke added 5 mm to A and 0 mm to B. Changing the brush selector also changed the inspector. Hiding B returned the active brush to A. |
| 03 | Edge width, Depth, Belly position, Side offset and Screen length drags updated the candidate on release. Cancel kept history unchanged. Accept added one edit and matched the Screened Poisson preview vertices exactly. Undo and redo restored the corresponding lengths. |
| 04 | Copying identical Screened Poisson settings changed measured thickness by 0 mm. Copying different settings preserved B’s 7 mm correction. Undo restored its previous model. |
| 05 | Without arrows, rejected Beta and Superellipse choices reverted to Edge Band and Screened Poisson respectively. The controls matched the picker. |
| 06 | Enabling B without its arrow left the box unchecked and added zero undo entries. After restoring the arrow, enabling B produced ready geometry. |
| 07 | Forcing a bound violation at 1 mm retained the previous mesh. The desktop displayed the affected side and the Screened Poisson bounds error through final evaluation. |
| 08 | The unfocused length fields displayed 0.000037 m and 0.000001 m. |
| 09 | Three consecutive opens of brush settings produced no QML exceptions. |
| 10 | Initial camera distances 4.0 and 4.25 both stayed at revision 80 with no close prompt. Manual framing still updated the saved camera. |

All four unsupported projects left the live document, history, path and resources
intact with zero temporary locks. The mixed Beta and Superellipse project retained
its settings and measured heights. All four presets reached ready final output.
The retained Anchor and Fiber pair reopened at 0.030 and 0.040 m. Supported
open-rail records decoded for all four retained modes.

The checks use a bounded fixture. Full character quality and production skin
generation remain outside this pass. The numerical rejection described below
remains intentional. The original observations and workarounds follow for reference.

## Original findings on `3545581e`

| ID | Priority | Finding | Comparison with `fdcf1ef4` |
|---|---|---|---|
| 01 | High | A retained loft accepts an edit that blocks saving | Confirmed regression |
| 02 | High | Thickness brush can target the wrong side | Selector mismatch reproduced before rework |
| 03 | High | Dragging values fails in Preview for all four models | Earlier Depth drag also failed |
| 04 | Medium | Copy side settings silently replaces paint | Earlier command also replaced paint |
| 05 | Medium | A rejected model remains selected in the dropdown | Reproduced with Longitudinal |
| 06 | Medium | Re-enabling a directional side bypasses the arrow check | Reproduced with Longitudinal |
| 07 | Medium | A downstream error hides the actionable failure | Origin unverified |
| 08 | Low | Positive width and screen length can read as zero | New controls using existing formatting |
| 09 | Low | Brush settings raise a QML exception | Reproduced before rework |
| 10 | Low | Startup framing marks an untouched project dirty | Adjacent desktop issue, outside inflation |

## 01 · An accepted edit blocks saving

**Reproduce.** Open a retained single-sided loft built from two closed Fiber rails.
Start with Distributed on A and B. In Manual mode, send the public command below
using the tissue ID. B is inactive and the UI does not expose its selector in this state.

```json
{"operation":"tissue.inflation","arguments":{"target":"<tissue-id>","side":"b","changes":{"mode":"SECTION_PROFILE"}}}
```

**Observed.** The edit succeeds. Save As then fails with an unsupported
`SECTION_PROFILE` error for authored side B. The same sequence saved and reopened
on the earlier commit. On the new branch the original file remained intact and
one undo restored Save As. The desktop also offers Section Profile on A, then
correctly rejects it when chosen.

**Expected.** Exclude Section Profile on closed rails in the inspector and reject
the invalid edit before changing history. Keep the strict file check. The
[edit policy](../../src/anthroforge/core/tissue_policy.py) checks rail closure on
active sides. The [archive policy](../../src/anthroforge/application/vcp_format.py)
checks both stored sides. Test that every accepted edit remains writable.

## 02 · Thickness brush can edit the opposite side

**Reproduce.** With Beta on A and Superellipse on B, select B, click **Paint
thickness**, switch the Shape inspector to A without finishing the brush, and
click the sheet with a +5 mm correction and a 40 mm radius.

**Observed.** The inspector showed A while brush options still showed B. A gained
0 mm and B gained 5 mm. With the brush still active, turning off **Two-sided
envelope** hid its side selector and left it targeting B. Painting then failed
with “Choose an enabled side of a direct Membrane Tissue.”

**Expected.** Keep one visible side selection, or clearly lock the side while
painting. Retire a disabled B target immediately. The [inspector](../../src/anthroforge/desktop/qml/TissueInspector.qml)
and [brush options](../../src/anthroforge/desktop/qml/MembraneBrushOptions.qml)
keep separate selections. **Recovery.** Undo an unintended stroke. Finish the
brush, select the desired side and start painting again. Re-entry on A gave
+5 mm on A only. Erasing returned the samples to their original heights.

## 03 · Numeric dragging fails in Preview

**Reproduce.** Select **Preview inflation** and drag Edge width, Belly position,
Side offset or Screen length horizontally by about 24 pixels. Also try Depth.

**Observed.** All five attempts reported “Finish the current edit before previewing
inflation.” The ready candidate stayed unchanged. A Screen length of 0.0108 m
kept the same value and preview token. Dragging outside Preview worked. Typing
0.042 m into Edge width during Preview also worked.

**Expected.** Scrubbing should update the provisional shape. Cancel should discard
it and Accept should create one undo step. [NumericEdits.begin](../../src/anthroforge/desktop/numeric_edits.py)
starts a session transaction that [preview](../../src/anthroforge/application/tissue_preview.py)
rejects. **Workaround.** Click and type the value during Preview.

## 04 · Copy side settings also replaces painted corrections

**Reproduce.** Give both sides identical Screened Poisson and smoothing settings.
Paint a +7 mm correction on B only, then use **Envelope → Copy A → B**.

**Observed.** B went from one correction to zero. The sample dropped from 206.961
to 199.961 mm. Undo restored the correction. The tooltip promises to copy
inflation and smoothing. The [copy operation](../../src/anthroforge/application/tissue_part_operations.py)
replaces the entire side, including its stroke history.

**Expected.** Preserve destination paint when copying only the named settings.
If replacing paint is intentional, explicitly include it in the command description
and [button hint](../../src/anthroforge/desktop/qml/TissueSideCopy.qml).

## 05 · A rejected strategy stays in the picker

**Reproduce.** With no arrow, switch Edge Band to Beta, or Screened Poisson to
Superellipse. Dismiss the message and edit a remaining parameter.

**Observed.** The picker showed Beta while the saved mode remained Edge Band.
Changing Edge width to 0.025 m edited Edge Band. The second pairing showed
Superellipse with a Screen length control. Adding an arrow alone did not clear
the mismatch. A closed retained loft also showed Section Profile after rejection.

**Expected.** Restore the accepted selection on rejection and keep the displayed
controls consistent. [UiEnumCombo](../../src/anthroforge/desktop/qml/UiEnumCombo.qml)
updated its index even when its bound mode stayed unchanged. **Workaround.**
Select the previous valid model explicitly before editing.

## 06 · Re-enabling a stored directional model bypasses validation

**Reproduce.** Set A to an arrow-free model and B to Superellipse with a valid
arrow. Disable B, delete the arrow and check that the tissue is ready. Click
**Enabled** on B.

**Observed.** The edit added a history entry. Rest, intrinsic and final evaluation
failed while the prior final asset remained. The equivalent API call including
both `mode="SUPERELLIPSE"` and `enabled=true` was rejected immediately. Sending
only `enabled=true` bypassed the check.

**Expected.** Apply the same prerequisites whenever a side becomes active.
[require_changes](../../src/anthroforge/application/tissue_operations.py) returns
early when the change omits the mode. Undo, add a valid arrow and enable again.

## 07 · The error shown after failure can hide the cause

**Reproduce.** Trigger finding 06 and let the evaluation queue finish.

**Observed.** The rest job reported “Draw Membrane directions before using this
operation.” The desktop instead showed “Intrinsic tissue has no usable accepted
output.” The last good mesh was still visible. The original reason remained in
the rest job in Activity.

**Expected.** Show the first actionable failure with the affected side. Keep
dependent failures in Activity. Check [phase completion](../../src/anthroforge/application/tissue_tasks.py)
and message selection. The exact order of asynchronous notices can vary.

## 08 · Small positive distances display as zero

**Reproduce.** In metres, type 0.000037 into Beta Edge width or 0.000001 into
Screened Poisson Screen length. Press Enter and leave the field.

**Observed.** Both ready edits displayed 0.0000 m. The positive values were
preserved. Focusing the field restored precision.

**Expected.** Use enough significant digits to distinguish a positive distance
from zero. [DirectInflation](../../src/anthroforge/desktop/qml/DirectInflation.qml)
inherits four decimal places from [NumericSetting](../../src/anthroforge/desktop/qml/NumericSetting.qml).

## 09 · Opening brush settings raises a QML exception

**Reproduce.** Start Paint thickness and open **Brush and falloff settings**.
Close and reopen it.

**Observed.** The panel appeared, with `ToolOptions.qml:15: ReferenceError: segment
is not defined` recorded on each opening. The same error occurred on the earlier
version. No crash or lost stroke was observed from this exception.

**Expected.** The [popup](../../src/anthroforge/desktop/qml/ToolOptions.qml)
should open without accessing undefined controls. Its opening handler also
references `fraction` after the failing statement.

## 10 · Opening a project at startup can trigger an unsaved-change prompt

**Reproduce.** Start the desktop with the mixed Beta and Superellipse project
as its initial project, with the default camera ending in distance 4.0. Wait for
loading and automatic framing to finish, then close without editing.

**Observed.** Two runs showed the dirty marker and asked for confirmation. The
stored revision was 80 and the live revision reached 81 with the undo cursor at
zero. The camera distance changed to 6.28995. In a control copy with only the
saved camera distance changed to 4.25, both revisions stayed at 80 and the
window closed directly. The explicit close-confirmation test also exited normally.

**Expected.** Automatic [initial framing](../../src/anthroforge/desktop/project_view.py)
should leave the loaded project clean. User-directed camera edits can still be
persisted. This is a startup workflow issue. No inflation edit was involved.

## Numerical limit tracked separately

On the native 901-vertex strip, Screened Poisson failed at 1 mm. An independent
read of the unbounded solve found 32 values above tolerance and a maximum of
1.004339254. Lengths of 2 and 3 mm also exceeded bounds. The same sheet passed
at 5 and 9 mm. At 0.1 mm, three of five saved footprints exceeded bounds. All
five passed at 9 mm. This is the [specified rejection of an out-of-range solution](../architecture_vcp_inflation.md).
Keep the guard. The error could suggest trying a longer screen on a coarse sheet.
These observations do not establish a universal minimum.

## Coverage and controls

- Used the full Windows Qt desktop from source, Direct3D 11 and the packaged 0.6.2
  native and AVBD runtime. Interactively stepped through mouse and keyboard events
  using Qt Test. Inspected the viewport and inspector at 1440 × 900 and 1050 × 680.
  Used commands for setup, state measurements and API-only paths.
- The main scene was a 640 × 210 mm strip on a box guide. The comparison used
  archived pre-rework source and a bounded guide fixture. The closed-rail case
  used a constructed retained record with guide contacts. It exercised editing
  and storage, without testing a full loft rebuild.
- All four models produced ready results on the strip with appropriate directions.
  A Screened Poisson preview matched the accepted vertices exactly. Undo restored
  Edge Band and redo restored Screened Poisson. A saved Beta A and Superellipse B
  pair reopened with the same settings and peaks. Arrow reversal with complementary
  peak and offset preserved sampled heights within 0.000001 mm.
- Layer, Pouch, Muscle and Custom preset applications reached ready final results.
  An earlier Anchor and Fiber project opened, accepted depth edits and reopened
  at 0.030 and 0.040 m. Retained open-loft Normal, Control Point, Distributed and
  Section Profile records decoded successfully.
- Desktop open rejected old Direct Membrane Normal and Longitudinal projects,
  a wrong-source Radial mode and an unknown final-material B mode. The document,
  history cursor, resources and path were preserved. No temporary lock remained.
- This was a targeted source QA pass. Portable packaging, a full production
  character and end-to-end final skin generation were outside this run.
