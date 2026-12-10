# Graph-skinned guide prediction (study, 2026-12-10)

Scope: fast guide update for edits that do **not** drive bones into each other (bone collisions are reported
by `guide_bone_collisions.py` and excluded by agreement). Probe: `build/fast-guide-study/test_guide_graph_probe.py`
(`test_final`, `test_graph_skinned_guide`); screenshots: `build/fast-guide-study/shots/`.

## Approach
Old prediction: closest-contributor `PointSum` (translates guide offsets with nearby bone points; offsets never
turn or scale). New prediction: bind every guide vertex to each graph SCP with the app's own bone skinning
(`native.bone_skin.Binding`, source = nearest working-mesh vertex, points in that SCP's asset frame, capture world
matrix), deform with the current control rows and world matrix, and blend bones by surface distance
(Gaussian, sigma 3 mm, relative to the nearest bone). The guide deforms as "one more bone". Bind 155 ms once,
deform 3 ms. The Kinetic Facade then corrects from this start; nothing else changes.

## Evidence (2,616-vertex fixture, facade after each prediction; all zero self / cross / buried)
| Edit | shipped facade ms / stretch p99 / max / flipped | graph-skinned facade ms / stretch p99 / max / flipped |
| --- | --- | --- |
| wide pelvis (width x1.25) | 434 / 6.7 / 16.9 / 107 | 272 / 1.6 / 2.4 / 77 |
| stylized wide vertebrae + pelvis | 734 / 6.7 / 17.6 / 114 | 274 / 1.6 / 2.4 / 120 |
| stocky x1.15 | 276 / 2.9 / 13.9 / 56 | 226 / 1.2 / 1.7 / 69 |
| female pelvis x1 | 285 / 3.0 / 5.4 / 75 | 194 / 2.3 / 5.1 / 0 |
| female pelvis x2 | 356 / 4.8 / 9.6 / 178 | 253 / 3.7 / 9.3 / 4 |
| female pelvis x3 | 378 / 6.3 / 13.6 / 259 | 230 / 5.2 / 13.1 / 16 |
| male pelvis x1 | 416 / 4.6 / 17.7 / 160 | 156 / 1.5 / 3.4 / 128 |
Stretch = edge length / captured edge length; flipped = faces turned > 90 deg from capture. Slim, taller and
tapered edits were equal or slightly better. Prediction alone: 3-7x fewer crossings than `PointSum` on shape edits.

## Limits and open items
- Width edits leave the raw graph-skinned guide a few mm inside widened rims (the app graph mesh matches the
  request bone exactly, so the cause is in how off-surface points take section scale); the facade removes it.
- Remaining flipped faces sit at joints and gaps between bones, where the blend crosses two graphs.
- Mirrored instances: in the probe's guide request the mirrored hip did not follow a source edit (0.0 mm); not yet
  known whether probe or app. Mirrored instances need a reflected binding.
- Not yet measured at production size (12-13k vertices) or wired into the app.

## Rejected in this study
Neighbour propagation inside the facade (failures move later, not away); AVBD replay as correction (needs a valid
seed and static bones); LBS from the ~20 control frames per bone (bone itself reproduced only to 2 mm mean,
8-42 mm max). Shape-quality metrics above should join the strict audit.

## Next step
Wire the graph-skinned prediction into `guide_attachment_transport` as the facade's start (bind at capture,
cached with the captured guide), keep `PointSum` for non-graph sources, add stretch/flip metrics to the audit,
and remeasure the 97-edit sweep and production size.

## Implementation (branch codex/graph-skinned-prediction)
Shipped as bone following rather than a stored graph binding: `guide_bone_following.followed` fits, per captured
guide point, an affine map to the capture-to-current motion of its 16 nearest contact points on each candidate
bone (ridge toward the patch's best rotation with uniform scale, so rigid motion is exact), then blends bones
by surface distance (sigma 3 mm). It needs only data the Kinetic Facade already holds (captured and current
contact points per source and the captured guide), so there is no format change and mirrored sources work.
`KineticFacade.predict` runs it on the transported guide; `guide_attachment_transport.kinetic_update` corrects
and adds `shape` (stretch p99/max, turned faces) from `guide_shape_quality` to the published audit (report only).

Ownership rule: a point blends its captured contributors (`targets`) plus any bone at least as close as its
nearest contributor. Pure contributor restriction kept every contract but lost the gain (67/74, female x2/x3
regressed) because skeletal capture records one owner per point and seams stop blending; nearest-bone blending
(69/74) broke `test_two_source_guide_follows_selected_owner_then_reverses`. Trade-off: an explicitly selected
owner no longer fully isolates a point from a nearer bone. Decision pending.

Measured (74-edit probe sweep, 2,616-vertex fixture): 68 zero-issue vs 67 today, no regression; prediction
110-130 ms; e.g. wide pelvis facade 644 -> 200 ms, stretch max 16.9 -> 5.3; male x1 17.7 -> 4.3.
Guide test suites: same 6 failures as the unchanged code (pre-existing layer lifecycle/boundary/mirroring),
90 passed. `test_authoring_transport` hung while the module imported scipy at load time (the headless
server it starts then stalled); scipy is now imported on first use and the test passes (2 passed).
Not yet: production-size timing, packaged build.
