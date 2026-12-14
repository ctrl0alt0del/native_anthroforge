# AnthroForge 0.5.4 guide batch QA

14 December 2026 · Windows · main · **QA-01 through QA-08 fixed and retested**

## Follow-up verification

| Finding | Observed after the fix |
| --- | --- |
| QA-01 | Editing Hands on the project kept Hands selected. Split, Dissolve and Undo in the two-pass case displayed the pass that the command changed. |
| QA-02 | Removing a mirror cleared its assignment for individual and split hulls. Undo restored it. A queued build and a save/reopen kept the pending and applied edge values separate. The original broken QA file exposed **Clear missing hull** and supported Undo. |
| QA-03 | Both default passes transferred with their original IDs. Release and deletion restored distinct names. Existing destination names take priority. |
| QA-04 | Creating Feet selected it. Applying the Feet preset left Arm at General. |
| QA-05 | Ulna stayed selected through membership edits and the second hull stayed on its new Palm group. |
| QA-06 | Duplicate Arm and Forearm entries retained the submitted text and the previous selection. Feedback named the conflict. |
| QA-07 | Deleting Feet displayed a pending removal in Batches. Undo restored Feet and cleared the message. The last-row case passed at the command level. |
| QA-08 | Labels stacked above the fields in the minimum sidebar at 1050 × 680. Smoothing and Delete batch remained reachable. |

[Command coverage](../../tests/test_guide_batch_edits.py) includes 11 regression
cases. The [native editor check](../../tools/guide_batch_acceptance.py) uses
the real QML, controller and history with a bounded builder. Run it from
the project root with the source root and project directory on `PYTHONPATH`
and a separate `ANTHROFORGE_PREFERENCES_PATH`.

The focused guide run passed all 60 tests. The wider run passed 79 with one
deselection and two failures, both reproduced on the original `c1fc8030351f`
checkout. The manual tissue mirror lifecycle case lacks a current root guide.
The bone preparation case exceeds the plane-normal tolerance. These runs
overlap. The CUDA failure and recovery rerun kept revision 2 after rejection,
then published revision 3 with six checkpoints. No full RC qualification or
3D viewport assessment was performed in this follow-up.

Local follow-up evidence is in `qa054/fixes.html` alongside the original
gallery. The rest of this record preserves the original observations and
source line numbers for comparison.

## Original review of `c1fc8030351f` · 3 high, 4 medium, 1 low

Start with **QA-01**. The name on a selector can differ from the target of the next edit. In a clean two-pass session, **Dissolve pass** removed a pass other than the one displayed. **QA-02** persists across save and reopen. **QA-03** prevents moving two otherwise valid passes into one batch.

This was the initial fix list for [Batched Follow Geometry](../guide_batches.md). Findings describe the tested build. A failure in a new workflow does not by itself establish a regression in an older workflow.

## Reproduction setup

- **Project** — A copy of the six-batch arms-down project, 120 owners and 85 mirrors. Start with all six batches applied. The copy and original had matching SHA-256 hashes after testing.
- **Small skeleton** — Spine has children Humerus and Femur. Ulna and Radius are children of Humerus. For pass tests, put Humerus, Ulna and Radius in Arm. Forearm contains Ulna and Radius. Shoulder contains Humerus. Both start with shared hulls.
- **GUI** — Drove the running source desktop with Qt 6.12 QTest mouse and keyboard input. Inspected native captures and checked the resulting document. Used 1480 × 1080 for the project, 1380 × 980 and 1050 × 680 for the small skeleton. The small editor fixture substitutes the numerical builder. Real commands, selection, undo and QML remained active.
- **Commands** — QA-02 and QA-03 used isolated sessions with the small skeleton and the production command handlers. QA-02 reaches worker recipe capture before solving. The recovery run below used the real CUDA worker on the project.
- **Local evidence** — Open `E:\development\anthroforge\build\guide054\qa054\index.html` for screenshots and logs by ID. Evidence and disposable projects are outside source control. Source locations below are relative to `src/anthroforge/` at the tested commit.

## High · The displayed selection must own the edit

| Severity | Location | Before | After required | Why |
| --- | --- | --- | --- | --- |
| HIGH · QA-01 | `desktop/qml/BatchSettings.qml:10–19,43–45,91`, `desktop/qml/BatchMembers.qml:9–11,19–22,47–49,86`, `application/guide_batch_hulls.py:74–76` | After a refresh the selector displays the first row while the panel retains another ID. Pass edits can also reorder the rows. | Keep the label, fields and command target on the same ID through refresh, reorder, undo and redo. | An edit or dissolution can affect another object. |

**01a · Project** — Open Guide settings → Batches. Select Hands. Enter 4.20 mm for Target edge and press Enter. Even after two seconds the selector showed Torso and spine. The panel retained the 27 SCPs, 12 hulls and preset of Hands. Delete opened **Delete Hands?**. Cancel it. Select the Feet preset without reselecting a batch. Hands remained the only pending batch. Undo both edits. See `live.log`.

**01b · Small skeleton** — Explicitly choose Forearm in Members & passes, then toggle Split by mirror rule. The list order changed to Shoulder, Forearm. The selector displayed Shoulder while the member list still showed Ulna and Radius. Dissolve removed Forearm and left Shoulder with Humerus. One Undo restored Forearm. Reproduced in a second session with no preceding validation errors. See `multi.log`.

**Retest** both paths after editing a non-first row and after changing the row order. Compare the displayed name, ID, members, command payload and document after Undo and Redo. Until fixed, check members and the confirmation title before proceeding. Undo restores the dissolved pass.

## High · A valid edit needs a usable path forward

| Severity | Location | Before | After required | Why |
| --- | --- | --- | --- | --- |
| HIGH · QA-02 | `application/mirror_operations.py:25–37`, `application/guide_batch_hulls.py:18–36`, `application/guide_batch_queries.py:38–45`, `application/guide_batch_plan.py:98–108` | Turning off a mirror hides its hull while its saved assignment still blocks capture. | Reconcile the affected assignment at edit time or expose a way to resolve it. Keep other assignments and the missing-hull validation intact. | The user cannot rebuild or clear the hidden row from the hull editor. |
| HIGH · QA-03 | `application/guide_pass_operations.py:25–37,87–95`, `application/guide_batch_operations.py:95–107,137–159`, `core/guide_batches.py:46–48,93`, `desktop/qml/CombinedPassSettings.qml:25–38,57` | Default pass labels collide during moves. The reverse transfer permits indistinguishable labels. | Resolve label conflicts in the destination scope before committing. Preserve pass IDs and members and offer one undoable edit. | Valid cross-parent passes cannot be combined as authored. Releasing them can make choosing the right pass ambiguous. |

**02 · Small skeleton** — Enable Mirror Children on Spine. Put Humerus in a batch and assign only Humerus · mirror Spine to Left under Remesh separately. Capture succeeds. Disable Mirror Children and rebuild. Only the original hull remains in the picker. Capture reports “a remeshing assignment refers to a missing hull.” A direct clear of that pair returns “Choose a complete hull in this batch.” Save and reopen reproduced the capture error.

**Verified recovery** — Undo the mirror change, set that mirrored hull to Automatic, then disable mirroring. Capture succeeds again. Retest save, reopen, undo and re-enable with another unrelated group present. See `cases.log`.

**03 · Into a batch** — Under Spine and Humerus create one default standalone pass each. Assign Humerus and Ulna to their respective parents’ passes. Both are legitimately named Pass 1. Create a batch from Humerus and add Ulna. The second move reports “Duplicate guide identity or overlapping membership.” The original memberships stay intact. Use distinct names when creating the passes to avoid this collision.

**03 · Out of a batch** — Move Ulna’s standalone Pass 1 into a batch. Under Humerus create a new default pass for Radius. Release Ulna, or repeat with Delete batch. Both paths return two Pass 1 choices under Humerus with distinct IDs and a count of one each. Retest both directions, cancellation and undo. See `cases.log`.

## Medium · Keep editing context and show unapplied changes

| Severity | Location | Before | After required | Why |
| --- | --- | --- | --- | --- |
| MEDIUM · QA-04 | `desktop/qml/BatchSettings.qml:10–17,48–49`, `desktop/qml/GuideBatchDialog.qml:32–35,48–50` | With Arm selected, use New to create an empty Feet batch. Arm stays selected. Choosing Feet as the preset changes Arm’s target edge from 5.90 to 4.60 mm. | Select the new ID on success. Keep the old one on cancel. | The natural next action edits the previous batch. Here the displayed name and command agree, unlike QA-01. |
| MEDIUM · QA-05 | `desktop/qml/BatchMembers.qml:14,62–76,93–94,104–116` | With Humerus first and Ulna second, give Ulna a new Palm group. The controls jump to Humerus and Automatic. Adding Ulna to an empty pass also resets the member picker to Humerus. | Retain member ID and hull plus mirror identity while they still exist. | Both edits succeeded. The jump hides the result and changes the target of the next click. |
| MEDIUM · QA-06 | `desktop/qml/BatchMembers.qml:39–41`, `desktop/qml/GuideBatchDialog.qml:28,32–35,48–50`, `core/guide_batches.py:46–48,93,141` | With Shoulder selected, try creating another Forearm. The name clears and the existing Forearm becomes active. A duplicate Arm batch closes the dialog with a generic identity error. | Keep the original selection and entered text on rejection. Identify the conflicting name. | A failed create can redirect later edits or force re-entry. |
| MEDIUM · QA-07 | `application/guide_batch_queries.py:48–65`, `desktop/qml/GuidingSurfacePane.qml:106,125–133`, `desktop/qml/BatchSettings.qml:52–56` | Delete Feet in the applied project. Batches shows Applied on the survivors. All five pending flags are false. The applied recipe still has six batches. Only switching to Mesh revealed “settings pending” in this check. | Surface pending removals in Batches, even if the list becomes empty. Clear the notice on undo or successful rebuild. | Current layer status correctly describes the accepted guide. The editor gives no local indication that a deletion still needs rebuilding. |

For QA-04 to QA-06 see `desk.log`. Retest with non-first rows and an existing name. Verify the next edit on the intended ID. For QA-07 see `live.log` and `rebuild.log`. Undo restored all six rows and the Mesh pending notice cleared.

## Low · Readability at minimum width

| Severity | Location | Before | After required | Why |
| --- | --- | --- | --- | --- |
| LOW · QA-08 | `desktop/qml/BatchSettings.qml:21–36`, `desktop/qml/NumericSetting.qml:27–29` | At 1050 × 680, drag the sidebar to its minimum of about 200 px. Scroll to the common values and expand Smoothing. Contour, Vertices, Gaussian and Iterations split inside words beside the 96 px field. | Keep labels readable at this width and the controls reachable by scrolling. | Broken words slow scanning of values and units. The controls were reachable. |

## Checks that passed and limits

- **GUI** — Escape cancelled the contributor chooser and a move. The tree’s right-click and Menu key routes worked. Moving Forearm transferred both SCPs and reset remeshing to Automatic. Undo restored Palm, and Redo moved both again. Switching Radius alone to Follow geometry left Ulna in Forearm. Dissolving Forearm retained Palm on both individual hulls. Numeric edit, preset reset and undo worked.
- **CUDA** — In a separate project session, an intentionally invalid 1000 mm Hands pitch failed with an empty contour after 14.78 s. Revision 2 and asset prefix `6de1fcca` survived. Three of six checkpoints remained. Restoring 1.60 mm and rebuilding took 36.80 s, published revision 3 and restored six checkpoints. These are single recovery observations. See `rebuild.log`.
- **Automated** — 26 passed and 7 failed across `tests/test_guide_batches.py`, `tests/test_scp_skin_policy.py`, `tests/test_skin_guide_batch.py` and `tests/test_mirror_stacking.py`. Reran the seven mirror-stacking tests alone on both commits. All seven also failed on parent `95308e6835e7`. Five failed for a missing current root guide on both. The mirrored-final-surface and unresolved-layer tests reached an unknown `tissue.stacking.configure` operation on 0.5.4, while the parent stopped earlier on a missing current layer. Attribution of that difference is unresolved. See `focused.log`, `mirrors.log` and `parent.log`.
- **Not verified** — GPU viewport appearance, geometric fit, interactive fast update, import/export, full suite, portable packaging, RTL and 200% scaling. The offscreen Qt backend cannot display Quick 3D. Browser-specific 320 px and zoom checks do not exercise this native editor. The real-project offscreen run also emitted layout binding warnings in `UiButton.qml:16,30` and `StageEditor.qml:32`. No interaction failure was attributed to them.

**Original verdict** — Block. See the follow-up verification above for the current disposition.
