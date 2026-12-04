# Combined vertex and face-center guide attachments

## Outcome

The combined policy works best in these tests at radius 0.09 model units with
**squared distance falloff**. Its whole-skeleton containment results match the
previous vertex-only winner: the Toe edits pass through +10% X scale, while one
Sternum vertex remains outside at each positive Sternum edit. It does not reduce
the remaining Sternum crossings or their maximum outside-vertex depth.

Keeping linear falloff for both families makes the combined policy worse: original
Toe penetration appears at +5% and increases at +10%. The squared combined policy
uses 27,783 frames versus 17,659 for the equally successful linear vertex policy.
There is therefore no measured containment advantage over the earlier winner on
this fixture, and no timing advantage is claimed.

These are experimental captures only. Application defaults, publication and strict
validation are unchanged. No application build, GUI or packaging qualification was
performed. Work remains uncommitted and unpushed.

## Exact combination

The same accepted 58-physical-SCP fixture and its 12,199 layer-0 guide vertices were
used. Retained captures from the [vertex experiment](weighted-guide-attachment-experiments.md)
and [face-center experiment](face-center-guide-attachment-experiments.md) were combined
without recapturing, changing their weights or changing their support triangles.

Each guide vertex has:

1. Exactly one globally closest surface-point frame, with weight 1.
2. Every previously captured indexed bone-vertex frame within the selected radius.
3. Every previously captured triangle-center frame within the same radius.

The primary frame shared by the two previous definitions is retained only once.
The remaining frames retain their original physical bone identity, point index,
barycentric anchor, offset, weight and reference position. Eligibility remains
independent of contributor masks and existing per-bone guide ownership.

```text
w(d) = max(0, 1 - d / R)^p
P(t) = P(0) + primary_displacement(t)
            + sum(w_vertex * vertex_frame_displacement(t))
            + sum(w_face * face_frame_displacement(t))
```

Both families use the same radius, power and unit gain. No normalization, division
by frame count, area weighting, solver correction or additional candidate selection
was added. Weights and bindings remain fixed during each replay. Original and
mirrored Toe geometry changes together in the retained Toe edit cases.

The underlying radius captures use the same SciPy 1.15.3 Euclidean query with
`eps=0`; their brute-force verification is retained in the previous reports.
[SciPy radius-query reference](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.spatial.cKDTree.query_ball_point.html).

## Initial comparison at +1% X scale

Four radii and two falloffs were tested, plus the previous linear vertex-only and
face-only controls. Each cell below is outside bone vertices / intersected bone
triangles, counted over the entire skeleton. Intersections count distinct bone
triangles, not holes or pairs.

| Policy | Total frames | Sternum edit | Toe edit | Guide self-intersection |
| --- | ---: | ---: | ---: | --- |
| Vertices, R=0.09, linear | 17,659 | 1 / 5 | 0 / 0 | No |
| Faces, R=0.09, linear | 22,323 | 2 / 7 | 0 / 0 | No |
| Combined, R=0.045, linear | 12,739 | 1 / 5 | 3 / 29 | No |
| Combined, R=0.045, squared | 12,739 | 1 / 5 | 4 / 33 | No |
| Combined, R=0.09, linear | 27,783 | 1 / 5 | 0 / 0 | No |
| Combined, R=0.09, squared | 27,783 | 1 / 5 | 0 / 0 | No |
| Combined, R=0.18, linear | 192,386 | 299 / 324 | 4 / 14 | Sternum edit |
| Combined, R=0.18, squared | 192,386 | 2 / 11 | 3 / 10 | No |
| Combined, R=0.36, linear | 1,215,403 | 6,281 / 978 | 8 / 36 | Sternum edit |
| Combined, R=0.36, squared | 1,215,403 | 569 / 1,072 | 7 / 28 | Sternum edit |

At R=0.09 with squared falloff, the separate policies previously had eight Toe
crossings for vertex anchors and four for face centers. Their combination clears
both Toes. It therefore helps compared with either family at that same squared
falloff, but only ties the earlier linear vertex-only winner.

Large-radius cases can place many bones wholly outside the guide and can create
guide self-intersections. Crossing count alone must not be interpreted as acceptance;
the outside and self-intersection results are retained separately. Both raw-SCP and
minimum-thickness obstacle audits agree for every tested candidate.

## Confirmation across edit sizes

Both combined policies at radius 0.09 were tested at zero, +0.1%, +1%, +5% and +10%,
alongside both previous linear controls. The table reports whole-skeleton crossed
bone triangles for the Toe edit, which changes the original and mirrored Toes.

| Toe scale increase | Vertices, linear | Faces, linear | Combined, linear | Combined, squared |
| --- | ---: | ---: | ---: | ---: |
| 0% | 0 | 0 | 0 | 0 |
| +0.1% | 0 | 0 | 0 | 0 |
| +1% | 0 | 0 | 0 | 0 |
| +5% | 0 | 0 | 8 | 0 |
| +10% | 0 | 10 | 14 | 0 |

The linear combined failures are on the original Little_Toe: two outside vertices
at +5%, maximum depth 0.0040958405; four at +10%, maximum depth 0.0102087412 model
units. The mirrored Toe and neighboring bones remain enclosed in these cases.
The squared combined policy has zero outside vertices, crossings, guide
self-intersections and degenerate faces in every tested Toe case.

For Sternum edits, the vertex-only control and both combined variants give the
same measured containment counts and maximum depth:

| Sternum scale increase | Outside vertices | Crossed bone triangles | Maximum outside-vertex depth |
| --- | ---: | ---: | ---: |
| 0% | 0 | 0 | 0 |
| +0.1% | 1 | 5 | 0.000939710 |
| +1% | 1 | 5 | 0.008951917 |
| +5% | 1 | 7 | 0.035428286 |
| +10% | 1 | 9 | 0.053825232 |

The face-only control leaves two Sternum vertices outside at every positive scale.
All four policies avoid guide self-intersection and degeneracy in this confirmation
sweep. Depth is sampled at outside bone vertices, not maximized over the continuous
bone surface. Matching audit results does not mean the resulting guide meshes are
identical or establish visual shape quality.

Across the same eight nonzero Sternum/Toe cases, sums of per-case crossing counts
are 26 for vertices/linear, 40 for faces/linear, 48 for combined/linear and 26 for
combined/squared. These totals do not count unique triangles across the sequence.

## Frame count and influence

The R=0.09 combination contains 12,199 primary frames, 5,460 vertex frames and
10,124 face-center frames. Maximum frames per guide vertex is 121. Maximum sum of
weights is 24.9125 for linear falloff and 9.3172 for squared falloff; the previous
linear vertex winner has maximum sum 8.4914.

The requested unnormalized sum retains repeated common-motion contributions.
Adding face samples increases influence as well as spatial coverage. These tests
do not isolate sampling location from total influence or compare normalized,
area-weighted or density-compensated alternatives. No such policy was enabled.

## Verification and reproducibility

52 candidates were audited: 20 initial +1% cases and 32 confirmation cases. CPU and
CUDA output coordinates agree bitwise throughout. Returning to original source
geometry after every edit reproduces the original guide within 2.85e-14. All eight
explicit zero-edit confirmation cases pass both whole-shell audits.

The combined captures were independently split by primary, one-hot vertex and
centroid barycentrics. Every frame field in each family equals its retained input
exactly. Each guide point has its original primary exactly once. All twenty
re-evaluated control meshes match the preceding experiment's coordinate arrays
exactly.

For every one of the sixteen combined +1% candidates, an independent coordinate
check uses the previously evaluated separate policies:

```text
P_combined = P_vertex_policy + P_face_policy - P_primary_only
```

The maximum discrepancy is 1.43e-13, below the 1e-10 check. This verifies that the
combination adds both contributions without counting the shared primary twice.
Scoped lint passes and all twelve new functions meet the 15-line limit. Fixture,
runtime and prerequisite script hashes are recorded in `provenance.json`.

Outputs are under
`build/qualification-046/crossing-visualization/combined-anchor-policies`:
`captures.json`, per-policy `.npz` definitions, `grid.json`, `confirmation.json`,
`verification.json`, `provenance.json` and full candidate/audit files in `measurements`.
The retained vertex/face captures and diagnostic runtime from the previous studies
are required; no source project is modified.

```powershell
$python = 'E:\development\anthroforge\.venv\Scripts\python.exe'
$study = 'tools/experiments/guided_surface_updates'
& $python "$study/compare_combined_anchors.py" capture
& $python "$study/compare_combined_anchors.py" grid
& $python "$study/compare_combined_anchors.py" confirm vertex-r0.09-p1 face-r0.09-p1 combined-r0.09-p1 combined-r0.09-p2
& $python "$study/verify_combined_anchors.py"
```

The scope remains fixed-topology layer-0 geometry replay on the retained positive
X-scale edits. No arbitrary-deformation, VCP, later-layer, app persistence, visual
quality or performance qualification is implied. The smaller vertex-only linear
policy remains an equally successful tested option; the remaining Sternum failure
still prevents treating either option as a general containment solution.
