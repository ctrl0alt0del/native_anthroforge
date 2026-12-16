# Guide construction in 0.6.1

## What changed

The former skeletal solve produced a drawing surface only after the last bone.
For the batched T-pose that put the upper arm in front of the intended serratus
footprint. The anatomy tree now determines the default skeletal order, including
authored batches, standalone hulls and regional work. Each accepted top-level
action supplies a drawing instance. An authored VCP consumes the exact instance
used for its source. Peers share one input and publish one displacement. The
next action waits for every member. No additional concurrency is required.

[Queue](../../src/anthroforge/core/guide_construction.py) ·
[Compilation and receipts](../../src/anthroforge/application/guide_queue.py) ·
[Checkpoint publication](../../src/anthroforge/application/guide_instances.py) ·
[User workflow](../skin_workflow.md) · [Commands](../authoring_api.md)

## Ownership and restart

An instance ID survives exact reuse, extended reload and compatible material
transport. A newly solved instance receives a new ID even when coordinates match.
An action key describes the recipe. A content prefix identifies a compatible
numerical restart. Neither can stand in for the drawing instance. The graph and
witness codecs still use internal layer identifiers for existing dependencies.

The worker restores a private copy of the latest compatible numerical prefix.
A displacement updates the positions there without consuming a physical slot.
Following steps receive padded tissue obstacles and must pass enclosure checks
against the actual preceding tissues. Padding is 25 µm and the initial mixed
displacement adds 60 µm clearance margin. These values were exercised on the
T-pose. They are not universal numerical bounds. The existing volume tolerance
separates penetration from surface contact. Penetration of earlier tissue by an
incoming SCP results in a warning per pair. Earlier tissue remains mandatory
for enclosure. Physical cursor checks, source order and peer membership guard
the receipt boundary.

Keeping a single skeletal root or swapping to the nearest new surface would
lose material identity. The [retirement code](../../src/anthroforge/application/guide_retirement.py)
captures evaluated witnesses before retiring an instance. A group with shared
sources is indivisible. [Repair](../../src/anthroforge/application/guide_repair.py)
only publishes approved groups from the same document. Detached tissue keeps
Final stale. Ordinary saves omit drawing and restart checkpoints. Extended
saves preserve them. Embedded snapshots and recovery use the same dependency check.
Selective assembly reads packed graph resources from the extended file. Both
import strategies require a reviewed destination for every imported support.
Including lower anatomy expands the selection without matching by depth.

## Final Skin

Subtracting the first skeletal mesh from the terminal vertices assumes identical
connectivity. The mixed queue invalidates that assumption. The numerical worker
propagates exact parent indices and records the source slot and seed coordinates
at vertex birth. [Material transfer](../../src/anthroforge/application/guide_material_transfer.py)
matches unique origins with consistent face contributors. It limits residuals
to the displaced region and incident triangles. A missing local triangle uses
the existing constrained landmark recovery. Ambiguity requests reference repair.
Transferring every terminal motion would also move samples outside the edit.

## Development evidence

The supplied BodyParts3D T-pose Abdomen Simple 0.6.0 project was read as input.
Generated projects and probes stayed outside the repository. The original file
was left unchanged. These measurements describe that fixture only.

- A clean run produced six selectable batch checkpoints at 53, 76, 86, 140,
  150 and 206 physical inputs. Selecting Head exposed the 76-input surface.
- Two controlled lateral patches produced one displacement at 76. The worker
  continued to 206 and the terminal mesh had 62,449 vertices. A transfer probe
  on 62,455 prior terminal vertex samples changed 648 local samples. This
  exercises the transfer function independently of the complete Final solver.
- A separate live session created two point-based test VCPs through the public
  API on Head. With generated mirrors there were six contributors in a single
  displacement. The subsequent four skeletal checkpoints completed. Reopening
  preserved the Head selection. An edit replaced the displacement, cleared
  the retired selection and detached its dependent point. Undo and redo
  reproduced the respective guiding surfaces exactly.
- Moving the right humerus by 1 mm retained all seven IDs, kept the first
  three meshes and updated the four meshes from Arms onward.
- Applying the viewport filter to the production copy's 206 skeletal and six
  tissue scene IDs retained 76 at Head and restored 212 on exit. This checks
  scene membership separately from interactive picking.
- [Lifecycle tests](../../tests/test_checkpoint_lifecycle.py) exercise extended
  recovery, detached-only saving, invalid previews, group approval and undo.
  [Queue tests](../../tests/test_guide_construction_queue.py) cover peer barriers.
  A Qt offscreen inspection covered the checkpoint panel and projection review.
- The final focused runs passed 251 application and queue tests, 116 related
  workflow tests and two viewport tests. Some lifecycle tests use a bounded
  mesh fixture. Native runs covered the sheet and coincident SCPs, combined
  tissue edits compared with clean computation, Final deformation on a retained
  topology and two extended assembly imports. Both shipped authoring examples
  completed with current checkpoints and no detached groups.
- A broader development sweep stopped at 50 failures during the cutover.
  The focused runs above cover the repaired workflows. The entire repository
  suite has not been rerun or qualified.

## Corrections after manual QA

- The old move preview could keep an obsolete destination or skip a changed
  predecessor when the last skeletal stage still appeared current.
  [Move preparation](../../src/anthroforge/application/guide_move_candidate.py)
  now excludes the tissue, removes empty actions and evaluates the first
  invalid step in order on owned state. A later output is a proposal for
  explicit review only. Confirmation publishes the reviewed instances.
  A move onto its disappearing output is rejected before work starts.
- An attached polyline used to resolve its original deformation field during
  repair. That field needed the very support that had been retired. Repair
  now uses the accepted path as its fixed starting shape and recaptures the
  reviewed pins on the chosen instance. Ordinary live edits still resolve
  their supports. The repair panel separates the checkbox from the label,
  gives each axis a numeric editor and wraps the confirmation controls.
- Previously only enclosures were transported. A [rigid displacement
  update](../../src/anthroforge/application/guide_displacement_pose.py)
  requires a transported parent, unchanged identity and membership,
  matching authored inputs, identical indexed topology and a common rigid
  transform of the support, tissue vertices and base samples. It carries the
  existing shell and rotates cached motion vectors, then runs the usual
  geometry audit. A failed correspondence check requires a fresh solve.
  Comparing the output of a fresh solve to the old mesh would violate the
  identity contract even if their coordinates were identical.
- [Native regressions](../../tests/test_checkpoint_edits.py) cover moves both
  ways across a skeletal checkpoint, detached polyline repair and a 1 mm
  translation of two stacked tissue passes. The regression for a disappearing
  destination is in [the move lifecycle tests](../../tests/test_guide_layer_lifecycle.py).
  The production-copy exercise moved the Head test tissue to Arms and
  shoulders and to Torso and spine. Both reached review and remained on
  the approved instance after evaluation. The backward move correctly
  detached a separate point and anchor left on the retired Head instance.

## 0.6.2 follow-up — continuing past a welded Membrane

The first skeletal batch after a valid displacement could fail the native
geometry check. Welding a zero-thickness rim can give an edge between two
rim vertices four incident faces. Padding those shared vertices kept the
invalid connectivity. In the reported T-pose, the original and two mirrored
constraints had 21, 18 and 18 such edges. The bone inputs passed in isolation.
Removing the coincident triangles lost tissue coverage. Three vertices of
the original tissue were outside the resulting arm enclosure.

During [continuation export](../../src/anthroforge/application/guide_continuation.py),
the [collision constraint](../../src/anthroforge/application/guide_tissue_constraints.py)
now checks for overused edges. It verifies matching material samples, reversed
face correspondence and a shared boundary before padding the two sheets
separately and closing their rim. Ordinary obstacles keep their saved geometry.
The solver still audits the original tissue and Base. The drawing checkpoint,
its physical identity, overlap checks and the saved format stay unchanged.
This also covers displacement checkpoints saved before the fix.

The saved skin carries a single error string. A successful skeletal publication
clears a recorded AVBD worker failure, including a batch-labelled failure.
Publishing tissue alone leaves the error in place. Unrelated Final Skin failures
remain available for retry. See the [regression tests](../../tests/test_guide_tissue_constraints.py).

The recovered project reopened in the 0.6.2 executable with all seven
checkpoints current. The first three retained their original records.
The four later batches passed the enclosure audits, and switching between the
displacement and Feet preserved the checkpoint IDs. Existing peer overlap
warnings remained. Arbitrary nonmanifold inputs without matching sheet
connectivity remain unsupported.

On a separate copy, changing inflation from 20 to 21 mm preserved the two
preceding instances and automatically replaced the displacement and all
four later checkpoints. The same edit once reported a memory allocation
failure at Feet while the test suite also ran. It passed in isolation.
The cause of that allocation failure is unconfirmed.

All 126 selected tests passed. The Final Skin retry fixture now starts its
smooth box at 802 vertices because the 402-vertex seed failed feature
detection on the 0.6.2 runtime before reaching the retry. The application
default and the native geometry checks remain unchanged.

## Limits and next checks

The probes use test tissues. They do not establish the anatomical quality of a
finished serratus. Legacy multi-layer projects require separate targeted rebuilds.
The 0.6.0 portable runtime rejects the smooth graph-box seed in some broader
tests at 402 initial vertices on both baseline and this branch. The same fixture
passed native containment at 802. The tissue example and corresponding native
tests select 802 explicitly. The project default remains 402. The headless
paint example retains its own 1,602 setting. Run release qualification against
the intended published version before distributing a portable build.
