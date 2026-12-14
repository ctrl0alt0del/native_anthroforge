# Guide visibility on the 0.6.0 branch

On 2026-12-14 the desktop work on `codex/guide-main-060` started from
`main` at `9409b315`. The user deferred merging and rebuilding until further
notice. Keep the two steps pending until the user gives approval.

## Result

Port only the visibility fix from `e4ae9f6f`. With one guide, no final skin
and no saved choice, open on the skeleton with the eye off. Keep the eye
and the shared draft in sync. Preserve explicit choices and the temporary
guide used by drawing tools. See [skin workflow](../skin_workflow.md) and
[measurements](../computation_history.md#guide-visibility-and-attachment-marker-projection-2026-12-13).

## Verification

On Windows, run `python -m pytest -q` with the following files under
`tests/`. All 116 tests passed with the 0.6.0 native runtime.

```text
test_guide_visibility.py test_skin_pipeline_repair.py test_skin_pipeline_interleavings.py
test_scene_changes.py test_guide_attachment_visibility.py test_mirroring_desktop.py
test_graph_display_desktop.py test_skin_contributor_desktop.py test_muscle_paint.py
test_guide_batches.py test_guide_batch_edits.py test_skin_guide_batch.py test_skin_guides.py
```

Use a copy of the local BodyParts3D optimized anatomical tree at revision
405. Offscreen Qt clicks on the guide eye and **Show drawing layer** kept
the eye and the single render row in sync. Separate GPU captures confirmed
the visible surfaces. Saving to another file and reopening retained the
choice, all 120 graph digests and 120 checkpoint references. Toggling
started no jobs. Local logs and captures are under `build/visibility-060`
in the primary checkout. The original project stays outside Git.

## Next steps

After approval, reconcile with the latest published `main`, verify any
overlapping changes and integrate. Use [Branch Builds](../release_candidate.md)
in Quick mode for published Main. Check the installed revision, source
archive, native runtime and guide visibility in the new package.
