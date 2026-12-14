# Place curve points on visible guide surfaces

- Branch `codex/curve-guide-snap` from `main` at `ed006f6e`
- Tested on Windows desktop, 2026-12-14 (Europe/Bucharest)

## Outcome and acceptance

Reproduce Draw on → Surface with Ctrl in Place curve points. Verify that the preview,
draft and finished curve use the visible guide, respect selection and visibility, and
preserve existing depth fallback, offset, asynchronous confirmation and one-step Undo.

## Implementation

The overlay passed Ctrl correctly. Curve input capture excluded every guide because
the shared snap list contains anatomy only. Rendered guide rows now identify their
layer. A stroke retains the displayed handle and uses a GUIDE_LAYER reference during
confirmation. See [CH-111](../computation_history.md#ch-111--guide-surfaces-in-curve-placement-14-december-2026)
and [placement instructions](../ui_workbench.md#curve-placement-and-drafts).
Opening Options also tried to reset two removed split controls. Removed that handler
and clarified when the Ctrl hint applies.

## Verification

- Windows, Python 3.12 and PySide6 6.12.0, with native libraries and the bundled AVBD
  worker from the 0.6.0 installation at `ed006f6e`. No user project was opened.
- In Qt, generate a guide for `examples/graphs/box.afgraph` with a root target of
  1602 vertices, show the guide over the bone and look down the Z axis. Choose Place
  curve points → Options → Surface → Follow surfaces. Keep Selected geometry only
  unchecked. Ctrl-click three positions, finish and undo. Compare the stored rays
  against independent guide picks. The original source's three errors were 0.058–0.062 m.
  The Windows rerun measured 0.000000779 m at all three points, consistent with the
  outward margin. Inspected the rendered settings and curve. No QML warnings.
- `python -m pytest -q tests/test_curve_guide_snap.py tests/test_point_placement.py tests/test_branch_placement.py tests/test_guide_visibility.py` passed all 24 cases.
  The eight new cases use a bounded outward guide fixture. Existing point and branch
  tests now use the pointer and explicit Finish actions in the workbench.
- Ruff lint passed on the five touched Python files. The formatter reported existing
  layout differences in the untouched move and paint previews in `skin_scene.py`.

## Broader checks

The following selection passed 122 tests with two failures. Both failures reproduced
individually on unchanged `main` at `ed006f6e` with the same runtime.

```powershell
python -m pytest -q -m "routed or not routed" `
  tests/test_curve_guide_snap.py tests/test_point_placement.py tests/test_branch_placement.py `
  tests/test_branch_creation.py tests/test_guide_visibility.py tests/test_drawing.py `
  tests/test_drawing_parity.py tests/test_strokes.py tests/test_confirmed_snapping.py `
  tests/test_placement_creation.py tests/test_surface_snapping.py tests/test_surface_query_modes.py `
  tests/test_surface_query_reuse.py tests/test_muscle_paint_entry.py
```

- `test_branch_follows_resolved_fiber_root_without_changing_its_binding` could not
  attach the fiber. The default box guide build reported no sharp seed edges. A
  separate 1602-target run built the guide but missed the later translation assertion
  by 0.00056922 m. Guide generation and fiber motion are outside this change.
- `test_moving_transform_parent_does_not_double_apply_snap_displacement` differed by
  0.00013646 m against a 0.0001 m tolerance on both revisions.

## Next actions

Await approval to merge into main. No portable package was requested or installed.
Local diagnostics are in the ignored worktree build directory.
