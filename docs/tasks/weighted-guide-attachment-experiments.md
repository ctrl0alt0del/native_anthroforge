# Weighted multi-bone and bone-independent capture experiments

## Outcome

Two separate experiments replayed the existing Sternum and Little_Toe X-scale edits.
Distance-weighting contributor-bone frames reduces neighboring-foot defects but does
not eliminate them, and weakens the improvement at the Sternum. A globally closest
surface frame plus distance-weighted vertices from any bone passes both whole-skeleton
audits for Toe edits through +10%, with radius 0.09 model units and linear falloff.
That policy still fails the Sternum cases. Neither experiment establishes a general
replacement for guide construction or collision correction.

This is an experimental capture-policy comparison using the production CPU/CUDA
attachment executor. Application capture, validation and delivery are unchanged.
No failed candidate was published. No application build or performance claim is part
of this experiment.

## Shared setup and preserved calculation

The retained accepted fixture has 58 physical SCPs, 12,199 layer-0 guide vertices,
52,412 indexed bone vertices and the previously created 16 synthetic muscles.
The tests move the layer-0 guide against the saved raw SCP and minimum-thickness
obstacle meshes; they do not test VCP/later-layer propagation. Original and mirrored
Toe geometry changes together in the saved Toe cases.

Every policy is captured once on the same original accepted geometry. Each scale is
an independent replay from that state, not an accumulation of earlier deformations.
Bone and guide topology remain fixed. Frame references and distance weights remain
fixed during edits. All policies use the agreed vector addition:

```text
guide_position(t) = guide_position(0)
                  + sum(weight_i * (frame_i(t) - frame_i(0)))
```

There is no normalization by the sum of weights. No solver correction is applied.
Every reported geometric candidate is checked against all 58 bones, not only the
edited bone. “Crossings” counts distinct bone triangles intersecting the guide;
it is not the number of holes or intersection pairs. “Outside” counts bone vertices
outside the guide. Depth is the maximum nearest-guide distance among those outside
vertices, in model units; it is not the maximum over the continuous bone surface.

## Experiment 1: distance-weighted multi-bone frames

The delivered multi-bone policy gives weight 1 to every primary contributor frame.
Only the earlier experimental additional vertex frames had distance weights.
This test retains the same 17,310 primary frames and contributor sets, changing their
weights to:

```text
d_i = distance from original guide vertex to frame_i's bone-surface anchor
d_min = minimum d_i among that guide vertex's contributor frames
weight_i = (d_min / d_i)^p, with p = 1, 2, or 4
```

The nearest primary frame keeps weight 1; a point with only one contributor therefore
keeps its original response. Zero-distance anchors have weight 1; farther anchors
have weight 0 when the nearest distance is zero. This is one explicit family of
weighting policies, not a test of every possible weighting rule.

Each power was tested alone and with the earlier nearby-vertex control: add frames
only for existing guide/Toe pairs, radius `0.5 * h` and linear distance falloff.
The original/mirrored radii remain 0.0886342730/0.0890098377 model units. The 474 extra
frames and their weights are unchanged, isolating primary-frame weighting. Nearby
frames are added only to the two Toes in this first experiment, as in the previous
experiment; consequently they do not alter its Sternum results.

At +1% X scale:

| Primary weighting | Toe crossings, primary frames only | Toe crossings, with nearby frames | Outside vertices with nearby frames | Sternum maximum outside depth |
| --- | ---: | ---: | ---: | ---: |
| Unweighted | 54 | 13 | 3 | 0.0002864723 |
| Inverse distance, p=1 | 52 | 11 | 2 | 0.0044926323 |
| Inverse-square, p=2 | 47 | 6 | 1 | 0.0061516455 |
| Fourth power, p=4 | 47 | 6 | 1 | 0.0076220055 |

The unweighted nearby-frame comparison comes from the immediately preceding
experiment, using the same fixture and executable. The original single-frame control
was rerun here: 41 Toe crossings and 0.0089519175 Sternum depth.

With primary frames alone, the original and mirrored Toe retain their original
14 and 27 crossings at every tested power. Weighting reduces additional neighboring
defects; it does not solve the original Toe deformation failure. With nearby frames,
both Toes are enclosed, but the six residual crossings for p=2/p=4 are against the
mirrored Ring_Toe. At p=4 the remaining outside depth is only 0.00000659833 at +1%,
but the strict audit still rejects it.

Scale confirmation, including the nearby frames:

| Toe scale increase | Unweighted: outside / crossings | p=2: outside / crossings | p=4: outside / crossings |
| --- | ---: | ---: | ---: |
| +0.1% | 2 / 11 | 1 / 6 | 1 / 6 |
| +1% | 3 / 13 | 1 / 6 | 1 / 6 |
| +5% | 7 / 29 | 2 / 10 | 1 / 6 |
| +10% | 14 / 37 | 3 / 15 | 1 / 6 |

The unweighted confirmation column is retained from the previous experiment. All
weighted zero-edit cases pass; all positive Sternum edits still fail. There are no
guide self-intersections in these weighted cases.

The captured anchors explain the Sternum regression. Guide vertex 933 is 0.04939
units from the stationary ribs but 0.22320 from its Sternum surface anchor. Its
Sternum weight falls from 1 to 0.2213, 0.04896 and 0.002397. Vertex 787's Sternum
weight similarly becomes 0.7099, 0.5039 and 0.2539. The moving bone loses influence
precisely where earlier investigation found that its motion was needed. Geometric
proximity alone does not encode the need to enclose both bones.

## Experiment 2: globally closest surface plus any nearby bone vertices

This capture does not consult contributor masks or existing guide/bone ownership:

1. Find one closest point on the union of all 58 bone surfaces, using the existing
   native surface-capture API. Give that primary frame weight 1.
2. Find every indexed surface vertex of every bone within a fixed radius of the
   original guide point. Radius is a single world-space value, independent of bone
   identity or guide ownership. No neighbor count cap is applied.
3. Reuse the existing vertex-frame capture: one deterministic incident triangle,
   one-hot barycentric anchor, and offset that reconstructs the original guide point.
   Exclude a vertex duplicating the primary anchor on the same bone.
4. Weight each additional frame by `max(0, 1 - distance/radius)^p`, with p=1 or p=2.
   Sum its displacement with the primary contribution using the same executor.

“Bone-independent” describes capture eligibility. Each retained frame still records
its physical bone identity so the shared propagation system can resolve it later.

The radius queries use the installed SciPy 1.15.3 `cKDTree.query_ball_point`, Euclidean
distance, `eps=0`, and sorted results. This uses the documented exact radius-search
mode. [SciPy API reference](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.spatial.cKDTree.query_ball_point.html).

Removing contributor restrictions changes the primary bone for 2,160 of the 12,199
guide vertices. The global-closest-only control still fails: 41 Toe crossings and
7 Sternum crossings at +1%. The additional vertex frames are necessary for the
successful Toe result in this experiment.

At +1% X scale, whole-skeleton results:

| Radius / extra-frame falloff | Total frames | Toe outside / crossings | Sternum outside / crossings | Sternum self-intersection |
| --- | ---: | ---: | ---: | --- |
| Closest only | 12,199 | 5 / 41 | 2 / 7 | No |
| 0.045 / linear | 12,421 | 4 / 33 | 1 / 5 | No |
| 0.045 / squared | 12,421 | 4 / 33 | 1 / 5 | No |
| 0.09 / linear | 17,659 | **0 / 0** | 1 / 5 | No |
| 0.09 / squared | 17,659 | 1 / 8 | 1 / 5 | No |
| 0.18 / linear | 72,612 | 3 / 10 | 24 / 62 | No |
| 0.18 / squared | 72,612 | **0 / 0** | 1 / 5 | No |
| 0.36 / linear | 413,849 | 7 / 29 | 1,508 / 1,198 | Yes |
| 0.36 / squared | 413,849 | 5 / 19 | 131 / 433 | Yes |

The 0.09 linear policy adds 5,460 frames across the full guide. Of those, 47 reference
a bone different from that guide point's global primary bone. The extra capture
therefore really crosses bone ownership boundaries; it is not a nearest-bone-only
query. Maximum frames per guide vertex is 43; maximum sum of weights is 8.4914.

Confirmation of both policies that passed the +1% Toe edit:

| Scale increase | Toe, R=0.09 linear | Sternum, R=0.09 linear | Toe, R=0.18 squared | Sternum, R=0.18 squared |
| --- | ---: | ---: | ---: | ---: |
| 0% | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| +0.1% | 0 / 0 | 1 / 5 | 0 / 0 | 1 / 5 |
| +1% | 0 / 0 | 1 / 5 | 0 / 0 | 1 / 5 |
| +5% | 0 / 0 | 1 / 7 | 4 / 14 | 59 / 115 |
| +10% | 0 / 0 | 1 / 9 | 4 / 14 | 218 / 318 |

Cells are outside vertices / intersected bone triangles. Both raw-SCP and physical
obstacle audits agree. R=0.09 linear has no guide self-intersections or degenerate
faces in these samples. R=0.18 squared develops guide self-intersections in the
larger Sternum edits and fails the larger Toe edits.

The previously stationary Sternum-area guide vertices 787 and 933 still choose ribs
as their globally nearest bone. Their nearest indexed Sternum vertices are 0.21936
and 0.23947 model units away. Neither receives a Sternum vertex frame at R=0.09 or
R=0.18. By comparison, the mirrored-Toe-area vertex 10487 still chooses Tarsal_Front,
but its nearest mirrored Toe vertex is only 0.04335 units away and is included.
Increasing the radius can reach farther needed geometry, but the broad-radius
results show that the accumulated contributions also damage neighboring regions.

## Verification, limits and reproducibility

There are 66 audited cases: 34 initial +1% comparisons and 32 zero/small/large-edit
confirmations. CPU and CUDA output coordinates agree bitwise for every case.
After each edited evaluation the original source geometry was evaluated again;
maximum return-to-baseline error is 2.91e-14, below the 1e-10 check. The eight explicit
zero-edit confirmation cases pass both whole-shell audits. Raw-SCP and physical
obstacle validation reports agree in all 66 cases.

An independent exhaustive check evaluates all 58 surface choices at 131 guide points
(7,598 forced surface queries); all minimum distances match global capture exactly.
For those same points, brute-force distances to all 52,412 bone vertices agree with
the radius-neighbor counts for every tested radius/falloff. All additional frames
have one-hot indexed-vertex anchors, lie inside their stated radius, and have exactly
the stated distance weight. This also includes the three previously identified
stationary witness vertices.

These are geometric replay experiments, not application edit/undo/save, GUI, later
guide-layer, VCP, timing, or arbitrary-deformation acceptance tests. Only positive
X-scale edits of Sternum and Toe are qualified here. Weights remain unnormalized:
shared translation adds repeatedly, and results depend on how densely bone vertices
sample the nearby surface. The large-radius frame counts and failures make that
limitation concrete. No candidate from this study is enabled in app defaults.

The current propagation architecture already accepts these frame/weight arrays, so
both policies run through the existing CPU/CUDA path without a new numerical special
case. Any future integration belongs in guide attachment capture. A policy change
would need a new explicit capture/rebuild; existing fixed bindings must not silently
change on value edits. The Sternum failures remain a blocking geometry issue for
adopting either policy as a general solution.

Implementation and replay tools are in `tools/experiments/guided_surface_updates`:
`capture_policies.py`, `compare_capture_policies.py`, and `verify_capture_policies.py`.
Scoped lint passes; all 30 new functions are at most 15 physical lines. No application
tests or packaging checks were rerun for this experiment-only change. Work remains
uncommitted and unpushed.

Local retained inputs and outputs are under
`build/qualification-046/crossing-visualization`. The replay requires the earlier
`run_multiple.py`, `causal_data.py`, binary `scale-sweep` fixtures, exported
`multiple-attachments/definition.npz`, the crossing probe and the 0.4.6 native runtime.
These large diagnostics are deliberately outside source control. Input/runtime
hashes are in `weighted-capture-policies/provenance.json`.

From the worktree root, using the existing numerical environment:

```powershell
$python = 'E:\development\anthroforge\.venv\Scripts\python.exe'
$study = 'tools/experiments/guided_surface_updates'
& $python "$study/compare_capture_policies.py" capture
& $python "$study/compare_capture_policies.py" grid
& $python "$study/compare_capture_policies.py" confirm weighted-p2-nearby weighted-p4-nearby global-r0.09-p1 global-r0.18-p2
& $python "$study/verify_capture_policies.py"
```

`weighted-capture-policies/captures.json` describes each retained definition.
`grid.json` and `confirmation.json` include all-bone defects, depths, CPU/CUDA parity
and reversal errors. `verification.json` contains the independent capture checks and
witness distances. Every candidate's positions, faces, source meshes, exact crossing
pairs, outside vertices and production audit reports remain in `measurements/`.

## Face-center follow-up

The [face-center comparison](face-center-guide-attachment-experiments.md) replaces
nearby indexed bone vertices with triangle centroids, retaining the same primary
frames, radii, falloffs and executor. Its best tested setting has more Sternum
defects and fails the +10% Toe edit. The original radius-0.09 linear vertex policy
remains the best tested overall configuration by crossing count.
