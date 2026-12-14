# Muscle Paint 0.6.0 production QA repairs

Baseline `ed006f6e` · 14 December 2026 · BodyParts3D Torso and T-pose.
Work on copies. Keep the [stroke contract](../specification_muscle_paint.md)
and check each change through the desktop and the shared operations it uses.

| Part | QA finding | Acceptance checks | Status |
| --- | --- | --- | --- |
| 1 | D1 · Sparse strokes split on curved guides | G01–G04. Recheck upper chest and sacral fold at 30 mm. Compare two hits with a dense drag in preview and final. Generate four Fibers on the chest. Keep the vertical control continuous, the leg gap open and occluded surfaces clear. | Implemented. Worker replays and focused tests passed. |
| 2 | D2 · Branch controls outside the window | B02, P03. Cross a vertical stroke. Exercise each visible root independently, including after orbit and resize. Check Generate, Undo and Redo. | Next |
| 3 | D3, D4 · Ineffective edits and workspace boundaries | E04, A06. Verify remote edits preserve history, findings and subsequent geometry. Enforce scope for each new stroke even after a valid one. Keep real perimeter edits working. | Pending |
| 4 | D5, D6 · Hairpins and invalid loops | G06, B04. Check 10, 30 and 60 mm turns for duplicate triangles and edges shared by more than two faces. Keep prior valid geometry visible when a second stroke closes. Verify correction and Undo. | Pending |
| 5 | D7 · Shared Fiber feedback and regression run | P04, P05. Identify protected Fibers and a recovery action in the available space. Verify blocked publication, legal count changes, identity and undo. Rerun the 42 cases and report unrelated failures separately. | Pending |

## Part 1 checkpoint

The [sampling change](../computation_history.md#ch-111--sparse-muscle-paint-strokes-060-14-december-2026)
is confined to guide capture. Keep the accepted ribbon, fitting, command
schema and edit history contracts. A real depth break on the Torso diagonal
persists with dense input. Treat that as a split control. A clean application
launch alone cannot establish that a visible stroke is continuous.
