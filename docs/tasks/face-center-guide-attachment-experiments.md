# Face-center guide attachment experiment

## Outcome

Replacing nearby bone-vertex anchors with nearby triangle-face centers did not
improve the best result from the preceding experiment. The best face-center setting
in the tested grid is still radius 0.09 model units with linear falloff. It leaves
more Sternum defects and develops original-Toe penetration at +10% X scale, where
the vertex-based control remains clear. Neither policy solves the Sternum generally.

This is an experiment only. The normal app capture and numerical acceptance rules
were not changed. No application build, GUI check or end-to-end update qualification
was performed for these capture-policy experiments. Work is uncommitted and unpushed.

## What changed

The same accepted 58-SCP fixture, 12,199 guide vertices, fixed source topology,
globally closest primary surface frames and saved Sternum/Toe edits were reused.
Each primary frame keeps weight 1. Additional anchors now sample the centers of the
104,592 retained bone triangles instead of the 52,412 indexed bone vertices.
The original and mirrored Toe move together in the retained Toe edit cases.

For triangle vertices `a, b, c`, the anchor is `(a + b + c) / 3`, with retained
barycentric coordinates `(1/3, 1/3, 1/3)` on that same triangle. This means centers
of triangulated surface faces, not centers of pre-triangulation authored polygons.
The existing triangle attachment frame and offset capture reconstruct the original
guide position at capture. [CGAL centroid reference](https://doc.cgal.org/latest/Kernel_23/group__centroid__grp.html).

Additional frames come from any bone with its triangle center inside radius `R`
around the original guide point. No contributor mask or per-bone ownership filter
is used. A center coinciding with the primary anchor on the same bone is excluded.
The exact radius query uses the same installed SciPy 1.15.3 API, with Euclidean
distance and `eps=0`. [SciPy radius-query reference](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.spatial.cKDTree.query_ball_point.html).

The calculation remains:

```text
extra_weight = max(0, 1 - distance_to_face_center / R)^p
guide(t) = guide(0) + sum(weight_i * (frame_i(t) - frame_i(0)))
```

No normalization, area weighting, gain adjustment, neighbor cap or solver correction
was introduced. Each capture stays fixed across edits. The shared offset-capture
helper and radius/capture traversal now accept the face-center sampling policy;
the production CPU/CUDA propagation code requires no changes.

## Initial radius and falloff grid

Eight face-center configurations were tested: radii 0.045, 0.09, 0.18 and 0.36,
each with linear (`p=1`) and squared (`p=2`) falloff. The previous vertex-based
winner and globally closest-only policy were rerun as controls.

At +1% X scale, each cell reports outside bone vertices / intersected bone triangles
across all 58 bones. Crossings count distinct bone triangles, not holes or pairs.

| Additional anchors | Radius / falloff | Total frames | Sternum edit | Toe edit | Guide self-intersection |
| --- | --- | ---: | ---: | ---: | --- |
| None: closest only | — | 12,199 | 2 / 7 | 5 / 41 | No |
| Vertices: previous winner | 0.09 / linear | 17,659 | 1 / 5 | 0 / 0 | No |
| Face centers | 0.045 / linear | 12,517 | 2 / 7 | 3 / 29 | No |
| Face centers | 0.045 / squared | 12,517 | 2 / 7 | 4 / 33 | No |
| Face centers | 0.09 / linear | 22,323 | 2 / 7 | 0 / 0 | No |
| Face centers | 0.09 / squared | 22,323 | 2 / 7 | 1 / 4 | No |
| Face centers | 0.18 / linear | 131,973 | 176 / 261 | 7 / 18 | Sternum edit |
| Face centers | 0.18 / squared | 131,973 | 1 / 5 | 2 / 8 | No |
| Face centers | 0.36 / linear | 813,753 | 3,063 / 1,419 | 8 / 32 | Sternum edit |
| Face centers | 0.36 / squared | 813,753 | 238 / 566 | 6 / 24 | Sternum edit |

All raw-SCP and physical-obstacle audit results agree. No guide face degeneracy was
reported. At +1%, the best face policy has seven crossed bone triangles across the
two edit cases; the vertex control has five. Radius 0.18 squared reduces the Sternum
count to five, but adds eight Toe crossings, giving a worse combined result.

## Scale confirmation of the best face setting

Both controls below use radius 0.09 and linear falloff, with the same closest-point
primary frames. Each cell is again outside vertices / intersected bone triangles.

| Scale increase | Sternum: vertices | Sternum: face centers | Toe: vertices | Toe: face centers |
| --- | ---: | ---: | ---: | ---: |
| 0% | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| +0.1% | 1 / 5 | 2 / 7 | 0 / 0 | 0 / 0 |
| +1% | 1 / 5 | 2 / 7 | 0 / 0 | 0 / 0 |
| +5% | 1 / 7 | 2 / 7 | 0 / 0 | 0 / 0 |
| +10% | 1 / 9 | 2 / 9 | 0 / 0 | 3 / 10 |

Neither configuration has guide self-intersections in this confirmation sweep.
At +10%, the three outside vertices and ten crossings in the face-center Toe case
are all on the original Little_Toe. The mirrored Toe and other bones remain enclosed.
Maximum outside-vertex depth is 0.007284175 model units. The vertex control has no
outside vertices or crossings in that edit.

The largest Sternum outside depth is unchanged between the two policies at each
scale: 0.000939710, 0.008951917, 0.035428286 and 0.053825232 for the four positive
scale increases. Face centers leave an additional outside Sternum vertex. At +1%,
its depth is 0.0000341983. Depth is measured at outside bone vertices, not over the
whole continuous surface.

Summing crossing counts over the same eight nonzero edit cases gives 26 for vertices
and 40 for face centers. This is a sum of per-case counts, not a count of unique
triangles across the entire sweep.

## What the captures show

Face-center sampling adds 10,124 frames at radius 0.09, versus 5,460 vertex frames.
It therefore changes both anchor locations and contribution density. The maximum
number of frames at a guide point increases from 43 to 80, and the maximum sum of
weights from 8.4914 to 17.4211. Since contributions are summed without normalization,
equal radius and per-frame falloff do not imply equal total influence. No density
compensation was tested, so these results do not isolate anchor location from that
change in total influence.

The additional Sternum defect provides a concrete coverage difference. One corner
of its intersected guide triangle 2453 is guide vertex 906. Its nearest Sternum
vertex is only 0.01563 units away, but its nearest Sternum face center is 0.29028
away. The 0.09 radius therefore includes additional Sternum vertex support there
and excludes Sternum face-center support. The other two corners of this guide
triangle also have no Sternum face center within 0.09. Sampling face centers can
miss support close to triangle corners, even while adding more frames elsewhere.

## Verification and reproduction

36 candidates were evaluated: 20 initial +1% cases and 16 zero/small/large-edit
confirmation cases. All production CPU/CUDA coordinates agree bitwise. Returning
to original source geometry after every edit reproduces original guide coordinates
within 2.85e-14. All four explicit zero-edit confirmation cases pass both audits.

The previous vertex winner was recaptured after extracting the shared offset helper;
every retained array equals the earlier capture exactly. Its ten re-evaluated
candidate meshes, across both bones and all five scales, are byte-identical to the
previous experiment's outputs. This checks that the experimental helper refactor
did not change the comparison control.

For each face policy, brute-force distances from 131 guide points to all 104,592
triangle centers match the queried neighbor counts. Every additional stored frame
has centroid barycentrics and lies inside its radius. Recomputing distance weights
from the stored anchors differs by at most 1.54e-13 due to floating-point arithmetic.
Frame capture reconstruction error is at most 4.45e-16. Scoped lint passes; all 50
functions in the affected experiment and verification modules meet the 15-line limit.

Outputs are retained under
`build/qualification-046/crossing-visualization/face-center-policies`:
`captures.json`, per-policy `.npz` definitions, `grid.json`, `confirmation.json`,
`verification.json`, and `provenance.json`. Each candidate's full mesh, whole-skeleton
audits, exact crossing pairs and outside-vertex measurements remain in `measurements`.
The same retained inputs and runtime prerequisites as the
[previous experiment](weighted-guide-attachment-experiments.md) are required.

```powershell
$python = 'E:\development\anthroforge\.venv\Scripts\python.exe'
$study = 'tools/experiments/guided_surface_updates'
& $python "$study/compare_face_centers.py" capture
& $python "$study/compare_face_centers.py" grid
& $python "$study/compare_face_centers.py" confirm vertex-r0.09-p1 face-r0.09-p1
& $python "$study/verify_face_centers.py"
```

These results qualify only the retained positive X-scale edits. They do not establish
arbitrary deformation, later guide-layer or VCP behavior, visual shape quality,
end-to-end app acceptance, or a speed improvement. The vertex policy remains the
best tested overall configuration by crossing count; face centers are not adopted.

## Combined-anchor follow-up

The [combined vertex and face-center experiment](combined-guide-attachment-experiments.md)
retains one primary frame and both sets of additional frames. Radius 0.09 with
squared falloff matches the vertex-only winner through +10% Toe scale, while linear
combined falloff fails at +5% and +10%. The combined policy does not improve the
remaining Sternum defects and uses more frames.
