# Inflation base from a guide footprint and an imported mesh

Open [VCP Studio](editor/README.md) to select a mesh, review placement,
compare inflation profiles, customize the result and validate a guide.
The [Windows launcher](../../../Start%20VCP%20Studio.cmd) uses the same
six-checkpoint study as the batch experiments.

See the [Membrane specification](../../../docs/specification_membrane_inflation_base.md)
for the authoring contract. The solver estimates a 3D base position at each
footprint vertex. [Vector replay](FINDINGS.md#direct-vector-replay) stores
the difference from the footprint. Scalar lift is one way to author that field.

Start with the [findings and corrections](FINDINGS.md) for the design
decisions, docking workflow and individual muscle diagnoses.
The [sartorius comparison](SARTORIUS.md) tests the effect of deeper muscles
and separates the footprint and projection failures.
The [elevation comparison](FINDINGS.md#footprint-and-elevation) checks replay
and the limits of scalar placement. The [abdominal fill](FINDINGS.md#abdominal-fill-experiment)
tests the convex hull construction. [Preserving orientation across a curved
footprint](FINDINGS.md#open-question-about-projection-rays) remains open.
The [base smoothing study](SMOOTHING.md) compares fixed rims, sparse depth
controls and preset selection on the same eight anatomical components.
The [boundary falloff study](FALLOFF.md) tests thickness profiles and
replays the G2 deltoid through the guide displacement and clearance stages.

For checkpoint selection use the [six-batch T-pose study](CHECKPOINTS.md).
The initial docked and transfer runs below all used G1, before the arms and
shoulders enter the guide. Treat those runs as geometric tests only. Their
errors cannot establish correct shoulder placement or explain the cause of
the latissimus failures.

This experiment keeps the clipped footprint **A** supplied by AnthroForge. It fits a
second position **B** for every vertex. The base and inflated sheet **C** reuse the
exact face array of A, including the rim. No reference mesh is needed to evaluate
the stored inflation.

The practical question was whether the guide must reproduce every support under a
muscle before it can reconstruct the muscle. In the posterior deltoid example,
moving the base independently recovered the gap. The gap can remain unexplained.
This result does not identify its anatomical contents.

## Try a single pair

Run from the repository root. The standalone solver uses Python 3.12, NumPy 1.26.4,
SciPy 1.15.3 and libigl 2.6.3 with its CGAL bindings. These were the versions tested.

```powershell
$lab = "tools/experiments/inflation_base"
python "$lab/solve.py" footprint.obj aligned-reference.obj build/new-fit
```

Supply indexed triangles in millimetres in the same coordinate frame. The footprint
must be an outward-oriented manifold disk. Supply one aligned reference component
with an interior. The solver cannot infer the correct anatomical side if all the
footprint faces are reversed. Use a new output directory for each run.

- `footprint.obj`, `base.obj` and `inflated.obj` preserve vertex and triangle order.
  `shell.obj` joins the latter two sheets along the rim for comparison.
- `fit.npz` contains `a`, `f`, `b`, `direction`, `thickness`, the projection,
  ray counts, gaps and a measured mask. An interpolated vertex has `measured=False`.
- `quality.json` reports the screening result, reference crossings, missing coverage
  and distance errors. A `review` result is a diagnostic mesh. Inspect the gaps and
  outliers even for a `measured` result.

## How fitting works

1. Choose outward parallel or diverging rays. Fit an axis and divergence to the
   footprint faces with a constrained least-squares solve. Test nearby directions
   and spreads. Require positive projected triangle areas, a simple boundary and
   sufficient distance from the projection centre. The disk check follows the
   principle in [Lipman's work on bijective mesh mappings](https://arxiv.org/abs/1310.0955).
2. Overhangs can leave part of the target outside the footprint's projection.
   For three promising projections, use smooth lateral displacements to improve
   coverage. Shorten or drop any step that makes the rim cross or reduces any
   projected triangle below 20% of its original area. A itself stays unchanged.
3. For each displaced sample, intersect the **whole line** with the target using
   [libigl](https://libigl.github.io/tutorial/). Start at the entry on the
   guide-facing side and end at the last exit. A ray can start inside the target.
   Separate layers are enclosed together and their intervening gaps recorded.
   For missing, odd or collapsed spans, extend the midpoint harmonically over
   the footprint graph and assign a thin rim of 5% of median edge length.
4. Score both directions of point-to-triangle distance and penalize layer gaps.
   Use fixed seeds and 6,400 target and 3,200 shell samples. Keep the best
   candidate that passes the intersection check. Fail explicitly when there
   is no suitable projection.

For displaced origin `O`, unit ray `d` and signed entry and exit distances
`l` and `u`, the stored positions and update are

```text
B[i]    = O[i] + l[i] d[i]
H[i]    = u[i] - l[i]
C[i, g] = B[i] + g H[i] d[i]
```

Each ray keeps its projected coordinate as gain `g` changes. B and C have the
same planar triangulation. Every vertex of C is farther along its ray for positive
gain. At zero gain display B alone. The projection constraint concerns the sheets.
It says nothing about collisions with bones, a neighbouring sheet or the rest of
the guide. Direction can differ from the guide normal. Integrating this into a
scalar normal-only VCP would require storing the base displacement and direction.

## Evidence on supplied meshes

See [all trials](evidence/results.csv) and [fresh samples](evidence/verification.csv).
The 27 placements reuse anatomical parts from one source. They are not independent
subjects. Eighteen passed an experimental screen across ten distinct parts,
two need review and seven have disconnected footprint regions.

| Placement | Passed / attempted | Median shell p95 among passes | Median with B replaced by A |
| --- | ---: | ---: | ---: |
| Original primary component, arms down | 5 / 12 | 0.86 mm | 7.91 mm |
| Docked working geometry | 8 / 9 | 0.75 mm | 7.05 mm |
| Docked footprint with original primary component | 5 / 6 | 0.88 mm | 52.79 mm |

The control keeps the **same fitted C** and joins it to A. This isolates the
effect of the deep surface. Transfer can involve large pose offsets, especially
for the deltoid heads. Treat those as geometry stress tests. Accuracy there does
not establish correct placement or attachment to the skeleton.

- **Posterior deltoid, original** — 671 vertices, 1,092 triangles. The median
  displacement from A to B was 14.21 mm. The shell p95 fell from 17.41 to
  0.86 mm. From the previous gap probe at (−177.20, −41.85, 1282.10) mm,
  the nearest guide, target and B distances were 9.76, 9.64 and 9.69 mm.
  The closest target point was 0.23 mm from B. These are 3D nearest distances.
- **Serratus anterior, transfer** — 1,898 vertices, 3,083 triangles. The shell
  p95 fell from 3.21 to 0.88 mm. The original component had 248,624 faces.
  Two fragments of 8 and 6 faces were excluded by component selection.
  Nine previously identified rib-tip graph landmarks projected onto the target
  were within 0.59 mm of the shell. This samples the tips, leaving the complete
  notch shapes unverified. The original arms-down preview split into five regions.
- **Latissimus dorsi** — both single-patch tests missed substantial parts of the
  target. The target-to-shell p95 was 4.60 and 6.54 mm. Both targets contained
  self-intersections. Separate spans explain a limitation of this representation.
  The original primary component contained only 61% of the imported triangles.
- **Disconnected footprints** — latissimus, rectus abdominis, serratus, sartorius,
  extensor digitorum longus, flexor digitorum profundus and extensor digitorum
  split into two to five regions. The solver rejects these inputs. Selecting
  only the largest footprint would lose correspondence to the rest.

### Interpreting the numbers

The screen uses at most 2 mm at the 95th percentile in each of three directions
and at most 5% of footprint vertices with over 1 mm of gaps. These are experimental
choices. In `results.csv`, `p95_target` and `p95_shell` measure target to shell
and shell to target with 40,000 area samples each. Shell p95 is the larger of
those numbers. `p95_base` uses 20,000 samples from B to the target.
`attached_p95` is the control. All lengths are in mm. Across the 18 passes,
the median shell p95 was 0.84 mm and the worst sampled shell deviation was
7.95 mm. All nine posed inputs had crossings before fitting.

Verification repeats the three distances with fresh sets of 50,000 samples.
It also casts 8,000 new rays from triangle interiors on B. Across the passes,
91.1–99.6% of these samples returned a nonempty even hit count. Among these,
97.6–99.8% were closer along the ray to the first entry than the last exit.
This measures agreement with the chosen direction. It cannot label anatomical
ground truth. Entry depth error at p95 reached 6.25 mm on lateral triceps.
Grazing rays can give small nearest distances and large depth errors.

### Separate checkpoint replay experiment

The one-to-one contract applies to the **clipped footprint**. Some vertices were
introduced by clipping. For a separate full-guide test, map only exactly coincident
guide vertices, extend lateral movement to neighbours and limit inward motion
using a local guide intersection. Back off lateral movement when validation fails.
For original posterior deltoid, 421 of 671 indices mapped directly and 52 of
these needed the floor at zero gain. Two of the twenty cases reduced lateral
motion, to 75% for original acromial deltoid and zero for original lateral triceps.
The shell errors above do not measure this constrained guide update.

At gains 0, 0.5, 1 and 1.5, all 20 fits had zero detected self-intersections of
the sheet, nonzero-gain shell and full replayed checkpoint. A second run produced
identical saved arrays. Replay only supports those four settings on the identical
captured checkpoint. There is no proof for intermediate settings on the guide,
the motion from A to B, or changes to the underlying skeleton.

Across the 18 passes, fitting took 0.90–2.67 s and preparing the guide update
took 0.46–1.60 s locally. On guides of 21,733 or 69,993 vertices the median of
per-case median replay times was 0.061 ms over 200 updates per case. This measures
a NumPy copy and indexed updates. It excludes capture, validation, downstream
checkpoints, graphics and application overhead. This experiment leaves the
application unchanged.

## Reproduce the local study

The optional capture step requires the mesh import and footprint preview APIs
from the local main checkout at `9e3ea484` and its compatible native runtime
(tested with 0.6.3). Set `PYTHONPATH` to that checkout's `src` and set
`ANTHROFORGE_NATIVE_LIBRARY` to the native library. It opens a private session
and never saves the project. Use separate directories for each run.

```powershell
$lab = "tools/experiments/inflation_base"
$run = "build/inflation-study"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "2"
$original = 13358,13377,13398,22354,22548,32547,34680,34682,34684,37697,38479,38501
$docked = 13336,13358,13375,13377,13398,34680,34682,34684,79979
$rawFiles = $original | ForEach-Object { Join-Path $source "FMA$_.stl" }
$dockFiles = $docked | ForEach-Object { Join-Path $source "FMA$_.stl" }
python "$lab/capture.py" $armsDownProject root "$run/original" original @rawFiles
python "$lab/capture.py" $torsoProject $checkpoint "$run/input" dock @dockFiles
python "$lab/pairing.py" $run
python "$lab/study.py" "$run/measured" "$run/input" "$run/original" "$run/transfer"
python "$lab/verify.py" $run
npm ci --prefix tools/vcp_placement_lab
python "$lab/review.py" $run
```

Set `$source` to the local muscle STL directory and supply both project paths.
The torso checkpoint in this run was `26bf00107460450594484f1d35370edf`.
Original uses the existing preview with the original graph pose and keeps the
full selected reference component. Docked uses the application's fitted working
mesh. Transfer reuses the docked footprint with the original reference. Capture
prints import errors per file. Check the case list before interpreting results.

Open `review.html` locally in a WebGL browser or inspect the indexed OBJ files
in `meshes`. Slice starts at the gap probe height for the original posterior
deltoid. The viewer shows raw fits. Build outputs contain supplied geometry.
Keep them local. [BodyParts3D](https://dbarchive.biosciencedbc.jp/data/bodyparts3d/20110915/)
© The Database Center for Life Science, [CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/).
The posed meshes, fitted geometry and study graphics use the same terms.

The next unresolved cases need a way to associate separate footprint regions
with source regions or preserve several depth intervals. A changed guide also
needs an explicit rule for transporting B before production use.
