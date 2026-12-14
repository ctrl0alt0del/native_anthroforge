# SCP node edit latency

- Branch `codex/scp-node-latency` from `main` at `ed006f6e`
- Windows desktop, 2026-12-14 (Europe/Bucharest), investigation in progress
- Keep the curve placement branch separate. No merge or package update.

Measure the time between moving a graph control and seeing the changed SCP. Separate
algorithm cost, admission, obsolete requests, publication and desktop presentation.
[Q35](../specification_052.md#42-editing) sets a 50 ms fixture target.
The earlier B8 probe in [graph-driven SCPs](graph-driven-scps.md) measured through
session completion only. Reproduce isolated and continuous edits using the matching
0.6.0 runtime, then test any improvements against final positions, undo and cancellation.

## Joint preparation checkpoint

The user confirmed the graph gizmo in the main viewport. The 121-entity local
arms-down project reproduced a missed three-second mesh deadline on the second
Right humerus edit. An attachment job was cancelling while reserving the same
SCP. Profiling its 30 targets in isolation showed 29 full archive decodes at
5.14 s out of 5.38 s. The repeated evaluation took 13 ms.

The runtime now retains one verified source. ZIP opening still checks each
local header. Reuse requires identical compressed bytes, compression method,
lengths, CRC and manifest digest. Every graph still loads its own arrays.
Standalone reads continue to check the embedded source hash. Cache misses build
outside the shared LRU lock and cancelled joint work stops between children.
The same cold evaluation took 375 ms and the next two took about 14 ms.
The input had one shared 74,482,312-byte source. Distinct imports still need
individual validation. No file format, skinning or joint mathematics changed.

Next, finish checking worker admission, frame presentation and transaction
behaviour. Preserve previous meshes for picking until the replacement frame.
