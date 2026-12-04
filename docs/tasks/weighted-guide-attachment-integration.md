# Weighted guide attachments in 0.4.6

New layer-0 guides capture fixed weighted frames on every contributing physical SCP. Ordinary value edits transport the captured frames and run the existing whole-shell audit. Rebuilding a guide installs the new capture policy. Previously saved guides retain their recorded definitions during edits and reopen.

## Capture and calculation

For each guide vertex, the union of its incident triangles’ construction masks gives its eligible sources. Let `d` be the world-space distance to a contributor’s barycentric anchor and `m` the shortest such distance. Each primary frame receives weight `(m / d)²`. Zero-distance anchors receive weight one. When `m` is zero, farther anchors receive zero.

Each source’s nearby radius is half the median length of the distinct edges of guide triangles touching its nearest-owned guide vertices. Equal nearest distances include each tied contributor. A source with contributors but no nearest-owned point uses its contributor patch to determine spacing. For every existing guide vertex and source pair, capture the source’s indexed vertices within this radius. Exclude any that coincide with its primary anchor to within 1e-10 model units. The additional weight is `max(0, 1 − distance / radius)`. The vertex frame uses its first incident physical triangle, including the winding of reflected instances.

The host compiles source and consumer descriptions into numeric surface, frame-pair, pin, reduction and wave tables. One CPU/CUDA operation resolves each frame pair. An SCP child uses that pose directly and can drive other pairs in the next dependency wave. A guide vertex has a reduction over its resolved inputs. The host maps requested output slots back to owners. Bone names, guide IDs and actor types stay outside the numerical plan.

```text
guide_position = captured_position + Σ weight × (resolved_frame_origin − captured_frame_origin)
```

Weights remain fixed and unnormalized across edits. The comparison uses no solver correction.

## Verification against the experiment

Among methods with complete sweeps, `weighted-p2-nearby` had the smallest worst outside-vertex depth across eight positive edits, 0.0407248112 model units. Its 474 additional frames belonged to the original and mirrored Little_Toe. The release applies the same capture rule to every SCP.

The retained project contains 58 physical SCPs, 12,199 layer-0 guide vertices and 16 synthetic muscles. The masks supplied frames on 56 physical SCPs. The all-SCP capture has 17,310 primary and 11,107 additional frames. Restricting the fresh capture to the original additional-frame scope reproduced the experimental binding records exactly. An independent expansion of the experimental SciPy radius search also reproduced every all-SCP binding record. Both checks matched indices, reference positions and topology. Maximum weight discrepancy was 4.23e-14.

Each table entry gives maximum outside-vertex depth in model units, outside bone vertices, and distinct intersected bone triangles, across the entire skeleton. Every edit starts from the same accepted baseline. Raw-SCP and minimum-thickness obstacle audits agree.

| X scale increase | Sternum, experimental scope | Sternum, every SCP | Little_Toe, both scopes |
| --- | --- | --- | --- |
| 0% | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| +0.1% | 0.00063715 / 2 / 7 | 0.00021506 / 1 / 5 | 0.00000708 / 1 / 6 |
| +1% | 0.00615165 / 2 / 7 | 0.00205046 / 1 / 5 | 0.00007056 / 1 / 6 |
| +5% | 0.02568354 / 2 / 7 | 0.00807397 / 9 / 37 | 0.00034684 / 2 / 10 |
| +10% | 0.04072481 / 2 / 8 | 0.02784617 / 56 / 128 | 0.00067917 / 3 / 15 |

Worst depth decreased 31.6%. Mean per-edit maximum depth decreased from 0.00928760 to 0.00491116. At +10% Sternum scale the deepest outside vertex belongs to the original clavicle. Other outside vertices lie on the mirrored clavicle, mirrored acromion and sternum. For the +10% Toe edit the outside vertices belong to the mirrored Ring_Toe and Tarsal_Front. Both zero edits passed. All eight positive edits failed strict containment. All candidates had zero guide self-intersections and zero degenerate faces.

CPU and CUDA produced bit-identical coordinates in all 20 replays. Maximum coordinate difference from the original recordings was 3.56e-15 for the control. The maximum difference from the independent all-SCP reference was 8.00e-15. Restoring the source geometry recovered the baseline within 2.91e-14. Separate `property.set` edits exercised the real app at +10% for each bone on both backends. The audit received coordinates within 1.78e-15 of the replay and retained the previously accepted guide and attachment on each rejection. These checks qualify fixed-topology layer-0 geometry for the tested edits. They provide no timing measurement.

## Application regression checks

This section records the ABI 3 release. The [0.4.6 regression follow-up](attachment-regression-fixes-046.md) covers the shortcut failures and shared rigid motion in the subsequent build.

The focused application and numerical suite passed 112 of 122 tests. The ten failures are in `test_shortcut_retained_bindings.py`. Those tests assert an empty scheduler error list after edits to their cube assembly. The strict guide audit reported containment failures. Rerunning that file with the previous delivered source and ABI 2 libraries reproduced the same ten failing test IDs. Individual defect counts can differ between the capture policies. The assertions and containment checks were preserved.

The standalone app also exercised successful edits of two bones with unequal captured weights, followed by undo/redo, save and reopen on CPU and CUDA. The portable checker independently sums each bone’s recorded weighted translations and compares all saved guide coordinates and binding arrays.

## Reproduction

Use the development environment, the retained [capture experiment](weighted-guide-attachment-experiments.md) fixtures, the 0.4.6 geometry runtime and the ABI 3 attachment libraries.

```powershell
$study = 'tools/experiments/guided_surface_updates'
python "$study/verify_weighted_integration.py" capture
python "$study/verify_weighted_integration.py" sweep
python "$study/check_weighted_app_edits.py"
```

The scripts preserve the original recordings. Under `build/qualification-046/crossing-visualization/weighted-integration`, `capture.json` compares bindings, `comparison.json` records per-case depths, defects and coordinate errors, and `application-edits.json` records command-path results. `measurements` contains geometry and per-face evidence. The project copy `weighted.anthroforge` opens with the new definition already captured.
