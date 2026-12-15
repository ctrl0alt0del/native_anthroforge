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

## Limits and next checks

The probes use test tissues. They do not establish the anatomical quality of a
finished serratus. Legacy multi-layer projects require separate targeted rebuilds.
The 0.6.0 portable runtime rejects the smooth graph-box seed in some broader
tests at 402 initial vertices on both baseline and this branch. The same fixture
passed native containment at 802. The tissue example and corresponding native
tests select 802 explicitly. The project default remains 402. The headless
paint example retains its own 1,602 setting. Run release qualification against
the intended published version before distributing a portable build.
