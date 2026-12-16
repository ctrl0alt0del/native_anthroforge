# Mesh to Membrane manual QA

The original observations below were recorded 16 December 2026 on Windows using the installed AnthroForge 0.6.2 Quick build from `codex/mesh-to-membrane` at `75df93ab`. P1 means a wrong result or a major obstacle to reviewing it. P2 means an editing or recovery problem. P3 means misleading feedback or an avoidable dead end.

## Retest on 17 December 2026

All ten reproductions passed on the updated Windows desktop source using the 0.6.2 native runtime, D3D11 and disposable copies of the same project. Interactive checks used a Qt scale factor of 0.60. A separate startup capture checked the loaded depth scene at default scaling.

| Finding | Observed after the fix |
| --- | --- |
| M01 | The approved and hand-drawn patches were solid on load and in both projections. Zooming, changing selection and toggling the guide preserved their shapes. The far side stayed occluded in Right view. Clearance remained 0.00 mm. |
| M02 | The upper controls disappeared in Right view. A short drag over the obstructed area selected underlying anatomy without stretching the fit. A visible front control moved locally and Undo restored it. |
| M03 | On a duplicated review, choosing Part 3 and failing Reset placement kept Create disabled. Revert restored Part 1 and the 151-point review. Approval succeeded and one Undo restored the draft. |
| M04 | Final skin hid fitting tools. Clicking the chest selected a rib. Reselecting serratus in Tissue restored Keep and the unchanged 274.8 cm², one-loop review. |
| M05 | Keep and Remove showed a green plus and red minus. Both followed zoom. Undo removed only the minus and Clear marks removed the plus. |
| M06 | Both checked parts, Allow repair and the expanded eight-part list survived selecting a Membrane and returning to minor. |
| M07 | Only the failed copy showed the small-part error. The original retained its review and the next minor import dialog opened cleanly. |
| M08 | Escape and Cancel during separate serratus reads both left the same four objects and selection. A subsequent import succeeded. |
| M09 | Clearing the last region requested a selection and disabled Create. Restoring the region restored mirror counts and approval. |
| M10 | In an empty project both the pane and Create menu disabled mesh import. Clicking the disabled entry opened no picker. The pane explained the checkpoint prerequisite. |

The targeted suite passed 89 tests with 225 warnings. Save and continue warned about unfinished imports and opened a clean project. The checks cover the reported scenarios on this machine. They do not qualify all GPUs, camera extremes or display scales. The source session logged nonfatal Qt warnings about property names and initial camera magnification.

## Reproduction setup

Use a disposable copy of the BodyParts3D T-pose abdomen project. In **Tissue · VCP**, select **Head** under **Guide & controls**. Import in millimetres with the default up axis. Use Part 1 and Balanced smoothing unless a step says otherwise. The [workflow and approved contracts](mesh-to-membrane.md) apply.

- **Serratus** uses `FMA13398.stl`. Parts 1, 2 and 3 have 248,624, 8 and 6 faces. Dock and find the outline. The reference review has one loop, 151 points and 274.8 cm².
- **Minor** uses `FMA13375.stl`. For a front-facing test, move pectoralis minor inward onto the visible chest before docking. This placement makes the interaction easy to see from the front.
- **Depth scene** contains the previously accepted serratus, two regions from the repositioned minor and a hand-drawn triangle. All four are ready on Head (`26bf00107460450594484f1d35370edf`) at 0 mm clearance. Their outer loops contain 151, 46, 14 and 3 points. The saved project and captures are kept outside Git.

## P1

### M01 · The parent checkpoint hides an approved Membrane

**Reproduce.** With the guide visible, approve pectoralis minor. Draw another Membrane on the same front-facing chest and approve it. Leave drawing mode. Switch between Front orthographic and perspective, zoom, change selection and toggle the guide eye. Save and reopen.

**Observed.** A solid preview becomes nearly invisible in orthographic view. In perspective, fragments of pink and guide colour compete as zoom changes. Both creation paths are affected. Hiding the guide reveals the sheet. Entering a drawing or fitting mode can temporarily make existing sheets readable again. The same saved scene exhibits the defect on the pre-feature source revision `99f2551e` with the same native runtime. This is a shared rendering defect.

**Acceptance.** A Membrane must always render above its own parent checkpoint wherever the surfaces coincide. This must hold while selected, deselected, editing, reviewing, after approval and after reload, across camera angles, zoom and both projections. Preserve normal occlusion by nearer unrelated geometry and the far side of the body. Keep authored clearance, geometry, attachment and picking unchanged. Inspect [Viewport.qml](../../src/anthroforge/desktop/qml/Viewport.qml#L275) and its [per-model offsets](../../src/anthroforge/desktop/qml/Viewport.qml#L337). The active tools change depth precision and preview offsets. The exact renderer fix remains unverified.

### M02 · Dragging an occluded control moves it across the torso

**Reproduce.** Dock pectoralis minor on the front of the chest and choose Adjust. Switch to Right orthographic with `1`. Drag the upper dot seen through the shoulder by about five screen pixels. Return to Front with `2` and compare with Undo.

**Observed.** The endpoint jumped from one side of the sternum to the other. The upper mesh stretched across the chest. Undo returned the previous fit and outline. [Handle selection](../../src/anthroforge/desktop/qml/MeshFitOverlay.qml#L18) uses screen distance. The [drag target](../../src/anthroforge/desktop/mesh_fit_scene.py#L104) takes the nearest ray hit, which can belong to another side.

**Acceptance.** Hide or disable obstructed handles, or constrain the gesture to the original local patch. A small drag must preserve local contact and clearance, or reject the move without changing the fit.

### M03 · Failed source reset still allows approval of the previous part

**Reproduce.** Review the 151-point serratus. Expand Source parts. Uncheck Part 1, check only Part 3 and press Reset placement. After the failure, scroll down and press Create Membrane.

**Observed.** The inspector reports “Part 3 is too small for graph fitting.” Part 3 stays checked, the old 274.8 cm² result stays selected, and Create installs the old Part 1 Membrane and consumes the import. Undo restores the import.

**Acceptance.** Keep the last valid fit recoverable. Either restore the applied source selection on failure and identify it clearly, or block approval until the pending choices are applied or reverted. Cover both [inspector state](../../src/anthroforge/desktop/qml/MeshFitInspector.qml#L211) and [approval](../../src/anthroforge/application/mesh_fit/review.py#L69).

## P2

### M04 · Final skin still accepts edits to a hidden mesh inspector

**Reproduce.** Review serratus and select Keep. Switch to Final skin and click the chest. Return to Tissue · VCP.

**Observed.** The mesh toolbar remained active after the inspector disappeared. The click added a correction, exposed Clear marks and replaced Review outline with Find outline. Undo restored the review.

**Acceptance.** Suspend fitting input and hide its controls outside the editing context. Returning should retain the selected tool, draft and review. Check the [viewport activation condition](../../src/anthroforge/desktop/qml/Viewport.qml#L471).

### M05 · Applied correction marks give no visible location feedback

**Reproduce.** On the docked pectoralis minor, click Keep on exposed guide just beyond the mesh within the local fitting area. Move the cursor away. Add Remove elsewhere, zoom and inspect the guide before finding the outline.

**Observed.** Clear marks appeared but no point was discernible at either location in the manual run. Find outline produced a second 4.0 cm², 14-point island at the Keep location. The input had taken effect. Also observed on the serratus copy. The manual window used a reduced Qt scale factor of 0.60. Retest at default scaling before assigning a rendering cause.

**Acceptance.** Each active mark should have a legible, anchored indicator that identifies its operation. Verify zoom, view changes, undo and clearing. Check the [marker delegate](../../src/anthroforge/desktop/qml/MeshFitOverlay.qml#L58).

### M06 · Pending source choices disappear on reselection

**Reproduce.** Import minor. Before preparing, select Part 2 in addition to Part 1, expand all eight parts and check Allow repair. Select an existing Membrane and return to minor.

**Observed.** Only Part 1 remained checked. The part list collapsed and Allow repair was cleared. [The inspector resets these values on selection changes](../../src/anthroforge/desktop/qml/MeshFitInspector.qml#L17).

**Acceptance.** Restore the pending choices per import, separately from the last successfully prepared parts. Changing selection alone must neither apply repairs nor reset the user's choices.

### M07 · A failed job reports its error on other imports

**Reproduce.** Duplicate a reviewed serratus. Reset only the copy to Part 3. Select the original and then open the import dialog for minor.

**Observed.** The original displayed “Part 3 is too small for graph fitting.” despite having only Part 1 checked and a valid preview. The same text appeared on the minor dialog before Import mesh was pressed. [The panel reads the session's latest job error](../../src/anthroforge/desktop/mesh_fit_panel.py#L81).

**Acceptance.** Associate errors with their initiating operation and draft. Keep diagnostics in Activity. A new file dialog must begin without unrelated validation messages.

### M08 · Escape dismisses a running import but it still publishes and selects a draft

**Reproduce.** Start importing serratus. While Read mesh is running, press Escape. Repeat with the explicit Cancel button.

**Observed.** Escape closed the modal. The draft subsequently appeared and took selection. Cancel left the existing object count unchanged. Only the [Cancel button](../../src/anthroforge/desktop/qml/MeshFitImport.qml#L55) explicitly cancels the read.

**Acceptance.** All dismissals during a read should cancel publication consistently, or the dialog should stay visible until the operation is explicitly cancelled or complete.

## P3

### M09 · Deselecting the last region reports a missing mirror rule

**Reproduce.** Enable Use mirror rules on a reviewed minor with one selected region. Deselect that region.

**Observed.** The message changed from four mirrored copies at one position to “No mirror rule available.” Only region selection changed. Approval correctly became unavailable.

**Acceptance.** Ask for a region selection or hide the count while none is selected. Reserve the missing-rule message for a real absence of applicable rules. Check [mirror preview](../../src/anthroforge/desktop/mesh_fit_scene.py#L76).

### M10 · Create offers import without a usable checkpoint

**Reproduce.** Start an empty project and switch to Tissue · VCP. Compare Guide & controls with Create → Membrane from mesh. Use the menu to choose minor and press Import mesh.

**Observed.** The guide pane correctly disables the action. The menu opens the file and units dialogs before failing with “Select a current checkpoint before drawing.”

**Acceptance.** Use the same availability check in the [Create menu](../../src/anthroforge/desktop/qml/Main.qml#L239) and [guide pane](../../src/anthroforge/desktop/qml/GuidingSurfacePane.qml). Explain the prerequisite before file selection.

## Original regression checks

- Manual passes included moving the mesh and undoing or redoing the gesture, scale undo after leaving the field, docking, changing selection while preparing, explicit cancellation, independent duplicate edits, Delete and Undo, two-region approval in one step, undoing approval, reselecting the restored fit, and completing a hand-drawn Membrane.
- New project and Close both warned about unfinished imports. Cancel kept the work. Save and continue opened an empty document. Packaged CLI inspection of the saved file found exactly the same four approved IDs and loop counts as before the two extra drafts.
- The targeted run passed 84 tests with 225 warnings. Coverage included mesh fitting, direct Membrane creation, brush, picking, viewport publication, QML bindings, contextual toolbar and editing contexts. These checks did not detect the issues above.
- Scope excluded a full release qualification, GPU and DPI matrix, every mesh format, manual checkpoint rebuilding and broad anatomical accuracy. Only M01 was reproduced on the earlier revision. The other findings concern the added workflow. The existing project issue count was excluded.
