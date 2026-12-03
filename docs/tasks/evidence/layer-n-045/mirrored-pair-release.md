# Mirrored SCP pairs and bilateral muscle support in 0.4.5

The incremental skeletal builder prepares the two local extrusions for an adjacent Follow Geometry SCP and its reflected instance on the same accepted parent. It checks retained vertex positions, face ancestry and winding before merging the patches. Each new face retains its physical contributor, and seam faces can carry multiple contributors. The existing native solver audits enclosure and mesh validity. If the proposed edits compete for a parent face or cannot preserve its ancestry, the two ordinary incremental operations run in source order.

A pair publishes one checkpoint after both physical inputs succeed. Editing either member restores the preceding group and replays the affected suffix. Root initialization, independent SCPs, Fill Region and limb stages use their original strategies. Older saved meshes can still open. Version 7 checkpoints are generated on a skeletal rebuild.

## Verification on Layered obliques

| Check | Observed result |
| --- | --- |
| Fresh 58-input skeletal guide | 32 authored SCPs and 26 physical counterparts. 25 joint solves, one overlapping ischium pair solved in two steps, six ordinary inputs. 33 solves and 32 checkpoints. |
| Accepted skeletal mesh | 24,394 triangles, every triangle with at least one physical contributor, 3,418 with multiple contributors. The final audit reported zero self-intersections, outside vertices, crossings and degenerate triangles. |
| Runtime | 140.7 seconds from worker output creation to acceptance on the RTX 4080. The accepted stages recorded 137.2 seconds. The earlier one-at-a-time control recorded 249.8 seconds on the same captured geometry. The timings exclude loading the project in the desktop. The worker elapsed measurement includes preparation of the overlapping pair. |
| Edit and replay | Enlarged both inputs of the second disjoint pair by 0.2%. A seven-input fresh build took 12.4 seconds. A warm build took 7.3 seconds and restored the checkpoint through the preceding pair. Vertex positions, triangles, face contributors, material metrics, velocities and contacts matched byte for byte. |
| Existing and freshly rebuilt project | Both reflected obliques and all three layers published on the saved skeletal guide and after explicitly rebuilding its 58 inputs. On the saved guide, editing either profile and reopening the file kept all three layers current. |
| Closest-surface placement | 57 distinct landmarks for each muscle. Compared with an independent call to native closest-triangle capture, the measured placement error was zero. The largest moves from the raw reflections were 0.043795 and 0.060765 project units on support layers 0 and 1. |
| Muscle orientation | Reconstructing an ordered rail chart after reflection reverses its winding. Before compensating, all 252 displaced lower and 265 displaced upper counterpart samples went inward. After the correction all went outward. The material bases were within 2 Г— 10вЃ»В№вЃµ project units of their guides. |
| Packaged Final Skin | Increasing the underlying profile by 8% moved 150 vertices on the negative-Y side and 137 on the positive-Y side by more than 10вЃ»вЃё units. The largest displacements were 0.00638 and 0.00935 units. The topology asset, reference and all 4,098 triangle indices were preserved. |

Landmarks use the authored mirror plane and nearest triangle on their original support layer. Geodesics, clipped footprint and inflated tissue are then regenerated on that layer. A coincident point stays on the guide. The ordered chart preserves the authored inflation side under reflection. Placement still depends on the nearest physical sheet in tightly folded areas.

During the first full replay a short-lived Windows helper exited before the worker sampled its memory. The adapter now obtains the exit status from the original process handle when that sample is unavailable. The worker still reports a nonzero native exit. A clean replay completed all 58 inputs.

The focused checkpoint, guide, projection, chart orientation and mesh-replacement suite passed all 53 checks. The packaged desktop opened the edited Final Skin at 2,160 × 1,350 with zero reported Qt warnings.

[Earlier same-input timing controls](scp-batch-pressure.json) В· [Remaining regression inventory](mirrored-pair-regressions.md)
