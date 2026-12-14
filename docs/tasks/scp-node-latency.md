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
No new timings yet.
