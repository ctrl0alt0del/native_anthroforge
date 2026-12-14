# SCP node edit latency

- Branch `codex/scp-node-latency` from `main` at `ed006f6e`
- Windows desktop, 2026-12-14 (Europe/Bucharest)
- Keep the curve placement branch separate. No merge or package update.

[Q35](../specification_052.md#42-editing) sets a 50 ms fixture target.
The earlier B8 probe in [graph-driven SCPs](graph-driven-scps.md) measured through
session completion and a subsequent frame. Here the endpoint is the first
presented frame with a different mesh handle for the edited SCP.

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

## Main viewport

Python 3.12, Qt 6.12 and the local 0.6.0 native runtime. Use copies of the
projects, the Windows desktop engine and a visible QML window positioned off
screen. In LIVE mode select the bone and show its graph. Pick the rightmost
world X control by ray. Start Move and feed the viewport 12 increasing totals,
each 0.1 mm farther along X. Run the Qt event loop until the render model's
activation signal shows a new handle for that owner. Allow another 32 ms before
the next input. Record the first sample and exclude the first two from the
median and 90th percentile. Worker time comes from the matching construction job.

| Project and control | Revision | First frame | Median | 90th percentile | Median worker |
| --- | --- | ---: | ---: | ---: | ---: |
| 57 entities, sacrum | ed006f6e | 214 ms | 212 ms | 235 ms | 2.86 ms |
| 57 entities, sacrum | Updated | 54 ms | 38 ms | 49 ms | 2.59 ms |
| 121 entities, right humerus | Updated | 279 ms | 84 ms | 92 ms | 2.65 ms |
| 7 entities, sacrum with hooks | Updated | 64 ms | 47 ms | 54 ms | 10.47 ms |

On the 57-entity scene, the old panel converted its whole state 38 times per
edit. The contributor revision changed on each movement. Caching the converted
dictionary still sent unchanged reports to QML and left a 158 ms median.
Publishing individual sections reduced this to 93 ms. Deferring the inspector
during the gesture, starting eligible work immediately and reusing existing
mesh delegates removed further delays. The previous scheduler also let one
39 ms cold worker sample impose a 56 ms delay on subsequent small graph edits.

For 30 inputs requested 16 ms apart, allow the event loop to run at least
1 ms after each call. On the 57-entity scene, the actual median input interval
was 78 ms before and 47 ms after. The mesh changed during the drag 7 and 30
times respectively. On the 121-entity scene it changed 28 times with a 67 ms
median input interval. Faster requests can supersede earlier work. These
observations measure the edited SCP in local projects. They do not establish
the 50 ms target for every frame and every dependent.

## Mouse and cancellation

Use the QML Move gizmo X handle on the 57-entity scene. Send six successive
two-pixel mouse movements while holding the button. Check vertices and the
displayed handle on each movement. Press Escape and release. After 600 ms,
select Move again and repeat while the restored guide is updating.

The second drag's first movement took about 2 s even after cancelling the guide.
The old fit continued querying and solving for all 56 sources while reserving
compute capacity. Checking for cancellation before each source search and fit
reduced that movement to 94 ms in the repeat. Subsequent movements took 29–49 ms.
Both cancellations restored the previous vertices, displayed mesh and undo
cursor. No Qt warnings or job errors were reported. A single search or fit
already in progress can still finish before cancellation is observed.

## Validation and handoff

- Automated checks passed all 93 focused cases, including the graph gizmo,
  update modes, scheduling, render leases, archive validation and guide transport.
  A separate graph, hook and joint run passed all 75 cases.
- The broader coordination run had two failures. On both this branch and
  `ed006f6e`, `test_live_parent_and_child_commit_together_and_undo` got a child
  height of 2.000569 instead of 2 and
  `test_edit_invalidation_preserves_first_pending_deadline` timed out.
- Ruff and the 15-line function check passed. The application and native files
  passed targeted mypy with missing imports ignored. The local environment lacks
  type stubs for the existing SciPy import.
- The QML mouse test also verified six movements, release, one history entry
  and undo back to the original mesh. Inspected the graph overlay and selection
  outline on both the sacrum and humerus. Local project copies and diagnostic
  output stay outside version control.
- Integration and packaging remain on hold. The curve placement fix stays on
  `codex/curve-guide-snap`. A follow-up performance check on the user's exact
  project would establish whether it matches these scenes.
