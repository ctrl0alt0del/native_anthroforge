# Muscle Paint 0.6.0 production QA repairs

Baseline `ed006f6e` · 14 December 2026 · BodyParts3D Torso and T-pose.
Work on copies. Keep the [stroke contract](../specification_muscle_paint.md)
and check each change through the desktop and the shared operations it uses.

| Part | QA finding | Acceptance checks | Status |
| --- | --- | --- | --- |
| 1 | D1 · Sparse strokes split on curved guides | G01–G04. Recheck upper chest and sacral fold at 30 mm. Compare two hits with a dense drag in preview and final. Generate four Fibers on the chest. Keep the vertical control continuous, the leg gap open and occluded surfaces clear. | Merged as `1931f15c`. Desktop, worker and focused checks passed. |
| 2 | D2 · Branch controls outside the window | B02, P03. Cross a vertical stroke. Exercise each visible root independently, including after orbit and resize. Check Generate, Undo and Redo. | Merged as `b137dae2`. Desktop acceptance and command replays passed. |
| 3 | D3, D4 · Ineffective edits and workspace boundaries | E04, A06. Verify remote edits preserve history, findings and subsequent geometry. Enforce scope for each new stroke even after a valid one. Keep real perimeter edits working. | Merged as `133621c6`. Focused tests and Torso replays passed. |
| 4 | D5, D6 · Hairpins and invalid loops | G06, B04. Check 10, 30 and 60 mm turns for duplicate triangles and edges shared by more than two faces. Keep prior valid geometry visible when a second stroke closes. Verify correction and Undo. | Merged as `a427f88d`. Torso turn and loop checks passed. |
| 5 | D7 · Shared Fiber feedback and regression run | P04, P05. Identify protected Fibers and a recovery action in the available space. Verify blocked publication, legal count changes, identity and undo. Rerun the 42 cases and report unrelated failures separately. | Merged as `67f7595a`. Shared-Fiber feedback, blocked publication, legal updates and reconnection checked. See Part 5 for the regression run. |
| 6 | Raised Torso guides and T-pose memory | Build both Torso layers, check the complete audit, draw on the new layer, switch back, undo and reopen. Replay the interrupted skeletal extension. | Implemented on the task branch. See Part 6. |

## Part 1 checkpoint

The [sampling change](../computation_history.md#ch-111--sparse-muscle-paint-strokes-060-14-december-2026)
is confined to guide capture. Keep the accepted ribbon, fitting, command
schema and edit history contracts. A real depth break on the Torso diagonal
persists with dense input. Treat that as a split control. A clean application
launch alone cannot establish that a visible stroke is continuous.

## Part 2 checkpoint

On the Torso copy, draw the main stroke down the right side of the chest, then
cross it horizontally at 30 mm. Both root buttons previously projected to the
same off-screen point. Qt received wrapped NumPy scalars as coordinates and
converted both triples to (−1, −1, −1). Store native floating-point values in
the ribbon snapshot and reuse the stroke transformation for fit markers after
guide motion. Keep placement in world space. Clamping the invalid positions to
the viewport would leave two coincident controls unrelated to the painted edges.

With valid coordinates, a zoom still left markers at the previous camera depth.
The overlay now observes the camera's applied scene transform. The
[desktop check](../../tools/muscle_paint_acceptance.py) compares both button
centers against their projected world positions within one logical pixel before
and after resize, zoom and orbit. It exercises each click, checks Generate,
and undoes the choice. [Command tests](../../tests/test_muscle_paint.py)
also cover Redo and rigid guide movement. In the two-hit Torso replay both
choices rejected a total of three Fibers, generated five on opposite main edges
and updated to four with the original Membrane ID and two distinct junctions.
Existing shared-Fiber protections and fitting rules remain in force.

## Part 3 checkpoint

On the Torso copy, generate four Fibers from a 30 mm chest stroke. Miss the
ribbon with Add, Erase and both signs of clearance. Previously each miss
raised supported faces from 426 to 520, removed both findings and consumed
an Undo step. [Restricting edits to existing coverage](../computation_history.md#ch-112--muscle-paint-refinements-and-workspace-scope-060-14-december-2026)
preserved the accepted draft in each replay. Adding at the edge changed it
once. After an Erase or clearance miss, extending the stroke matched the
control. A focused workspace rejected outside runs alone, after a valid
stroke and within either ordering of a mixed gesture. The
[focused tests](../../tests/test_muscle_paint.py) also check preview recovery,
Redo, partial edits, motion and the existing interior-hole error.

## Part 4 checkpoint

Replay a right angle, a tight return and a wider return on the Torso guide
at 10, 30 and 60 mm. Check preview and release separately. The
[per-face union](../computation_history.md#ch-113--muscle-paint-turns-and-closed-strokes-060-14-december-2026)
left all 18 cases with one connected part, no duplicate triangles, no edge
with more than two incident triangles and visible end strips. A four-Fiber
Generate succeeded for seven paths. Both 60 mm returns enclosed unpainted
areas and requested a wider turn or narrower brush.

On the same project, draw a 30 mm vertical stroke, then a 12 mm circle to
its left. The first ribbon stays visible. In the Brush panel, choose Move end,
select Stroke 2 and extend its highlighted end on the guide. The correction
then asks to connect the separate stroke. Undo restores the closed path, and
a second Undo returns to the first stroke. [Regression tests](../../tests/test_muscle_paint.py)
also cover a closed first stroke, invalid Update, preview and Redo.

## Part 5 checkpoint

On the Torso, generate four Fibers along a 30 mm vertical stroke. Add along
the right edge and request three. The warning identifies Fiber 1.1 and five
mirrors. With an independent Membrane on the rail it also names that consumer.
At 1080 and 1443 logical pixels wide, the mirror warning fits on one line.
Errors and corrections use a compact canvas-colored background so the guide
does not wash out the text. Undo removes only the edit. Update to three keeps
the original Membrane ID and retains the released rail for its mirrors.
Undo gives four, Redo gives three. A separate unshared test verifies removal.

The 42-case run also revealed a false branch when connecting two sections
of a Torso stroke. The [overlap test](../computation_history.md#ch-114--muscle-paint-reconnection-and-protected-updates-060-14-december-2026)
restored both connecting passes at three input densities. Check a genuine gap
and both perpendicular branch choices alongside this case.

At the end of Part 5, two existing Torso Membranes reported ambiguous guide support when building
the Tissue layer. A short 18 mm six-Fiber control built layer 1. The desktop
accepted a stroke on that layer and cleared it from view on a switch to the
root. A full skeleton build ran out of memory in the guide worker. Keep that
resource failure distinct from testing strokes on an existing T-pose guide.
See the local QA folder `build/qa-muscle-060-ed006f6e/part-5` for individual
outcomes, controls and limitations.

## Part 6 checkpoint

The [guide corrections](../computation_history.md#ch-115--raised-guides-and-skeletal-cache-recovery-060-14-december-2026)
keep the Muscle Paint stroke and fitting contracts. On the three- and
four-Fiber Torso copies, create a Tissue from Muscle 1. Expect both guides
current, all six Tissue contributions audited and zero skeletal intersection
pairs. Keep the existing overlap warnings for coincident mirrored peers.
Draw over the raised region and return to Skeleton. The upper stroke and
brush should disappear. Save the raised guide, undo Tissue creation, then
reopen the saved copy and compare the restored layer asset.

On T-pose, replay the failed mirrored toe extension after checkpoint 106.
The allocation failure was injected for this replay. The native retry
completed the remaining work. The separate default box fixture also failed
on local main at `67f7595a`. See the local QA folder
`build/qa-muscle-060-ed006f6e/part-6` for the comparison, screenshots and limits.
