# Six-checkpoint comparison

This study keeps the muscle pose fixed. See [docking follow-ups](FINDINGS.md)
and the [sartorius support experiment](SARTORIUS.md) before interpreting a
rejection as a limitation of the full import workflow.

Use `BodyParts3D-T-pose-56-Muscle-Groups-0.6.2.anthroforgex` for this investigation.
Its six batches let us compare a muscle before and after structures covering it
are included. The test reads the saved checkpoints and opens a private session.
It never installs a membrane, edits the project or changes the production solver.

The [measurements](evidence/checkpoints.csv) include all 61 automatic trials on
15 right-side muscle parts, plus eight controls with existing project membranes.
Source package SHA-256 was `59B111ABF8E1EF11443D312487C61C2141EF1121E85B774C8D3CFB416D91CCD2`.

| Guide | Batch added | Guide vertices |
| --- | --- | ---: |
| G0 | Torso and spine | 17,338 |
| G1 | Head | 21,733 |
| G2 | Arms and shoulders | 33,183 |
| G3 | Hands | 37,872 |
| G4 | Pelvis and legs | 56,594 |
| G5 | Feet | 62,455 |

## Findings

The recommended test order is to identify what must already be present for
the intended footprint, then compare the last checkpoint before a possible
obstruction with the next checkpoint. Check target placement, footprint
topology and reconstruction separately. A later batch can also reshape
distant areas of the guide. The comparisons isolate the checkpoint change,
without attributing its effect to any one bone.

| Fixed reference | Earlier | Later |
| --- | --- | --- |
| Serratus anterior | G1 gives one disk, 0.88 mm shell p95. 8.66% of samples are inside by over 1 mm. | G2 gives three regions and two holes. 38.33% are inside by over 1 mm. |
| Rectus abdominis | G3 gives one disk and 0.75 mm p95. | G4 is still connected but has an opening. |
| Acromial deltoid | G1 gives no usable outline. | G2 gives one disk and 1.59 mm p95. G5 gives 4.97 mm. |
| Posterior deltoid | G1 gives no usable outline. | G2 gives one disk but misses geometry at 6.16 mm p95. |
| Extensor digitorum longus | G4 gives one disk but misses distal geometry at 16.52 mm p95. | G5 gives four selected regions. |

Of 61 automatic trials, 11 met the existing experimental screen, six produced
a fit outside it, 30 split into multiple regions and 11 stayed connected with
holes. One remaining disk failed projection and two placements produced no
usable outline. The 11 passes cover five distinct parts. These counts describe
geometry across repeated placements, including negative controls. A good shell
can still have a poor anatomical footprint. For example, at G1 the sternocostal
pectoral shell passes while 38.82% of the reference is over 30 mm outside the guide.

For eight parts the project had a separate right-side membrane for exactly
that atlas code. Substituting its footprint kept both guide and target unchanged.

| Saved footprint | Guide | Automatic result | Saved shell p95 | Screen |
| --- | --- | --- | ---: | --- |
| Serratus anterior | G1 | Pass | 0.85 mm | Pass |
| Rectus abdominis | G1 | Pass | 0.93 mm | Pass |
| External oblique | G1 | Hole | 1.01 mm | Pass |
| Latissimus dorsi | G2 | Split | 11.41 mm | Review |
| Infraspinatus | G2 | Split | 1.23 mm | Pass |
| Extensor digitorum | G2 | Split | 22.43 mm | Review |
| Sartorius | G4 | Split | 1.50 mm | Pass |
| Extensor digitorum longus | G4 | Review | 104.40 mm | Review |

The saved outlines establish that the existing base solver can handle three
additional cases on the same guide. The project membranes were designed for
surface coverage. Their boundaries may exclude parts of the full reference,
particularly tendons. These comparisons do not establish the source of every
remaining error. Latissimus retains only 61.33% of its source faces and the
posed target has 15,854 detected triangle intersections. It is inconclusive
as a test of whether multiple inflation intervals are necessary.

## Method and limits

- The earlier docked comparison used G1 throughout. Re-docking each time would
  change both inputs. Here the import pipeline prepares each primary component
  once. We keep its working surface, graph and full reference fixed across
  checkpoints and invoke the application footprint preview on each guide.
  This is a controlled experiment with no per-stage docking. The two studies
  cannot be directly compared as success rates.
- Pose handling follows the project and its existing T-pose study.
  Serratus, rectus, external oblique, pectoralis minor, sartorius and extensor
  digitorum longus use original coordinates. The two forearm cases follow
  the right radius. The three deltoid portions, infraspinatus, lateral triceps,
  latissimus and sternocostal pectoral use the prior 56-group study's approximate
  humerus blends. These weights are specific to this atlas. They are isolated
  from the fitting algorithm. `target_crossings` records intersections in the
  reference, including any introduced by posing.
- All six saved guides passed checks for manifold connectivity, closure and
  self-intersections. We used [libigl](https://libigl.github.io/tutorial/) signed
  distances on the same 30,000 area samples per muscle for each checkpoint.
  `inside_mm1` and `beyond_mm30` are percentages of surface area samples more
  than 1 mm inside or 30 mm outside. `distance_p95` is absolute distance to
  the guide in millimetres. The thresholds are diagnostic, with no anatomical
  interpretation. A winding number cross-check reproduced the inside fractions
  on G0–G2 serratus, G3–G4 rectus and G2 acromial deltoid.
- `proposed`, `selected` and `invalid` describe the automatic preview. It can
  omit small or invalid regions. The topology columns describe the selected
  mesh. At G5 the serratus preview omitted one invalid region. The remaining
  disk still failed the projection test. The base solver never silently takes
  just the largest of several selected regions.
- The [original screen](README.md#interpreting-the-numbers) is unchanged.
  All shell errors above use the larger of two fresh p95 measurements, each
  with 50,000 samples. The audit checks saved vertex and triangle indices,
  fitted sheet and shell intersections, full guide replay at four gains,
  identical reference and guide arrays across pairs, and rejection reasons.
  The solver still requires a disk. Valid anatomical placement, attachment
  fidelity and collisions after adding later batches remain unverified.

## Run locally

Use the [capture environment](README.md#reproduce-the-local-study). Set
`$project` to the six-batch package above and `$source` to the directory
containing the matching `FMA*.stl` files. Choose a new output directory.

```powershell
$lab = "tools/experiments/inflation_base"
$run = "build/inflation-base/six-batch"
python "$lab/six_batch.py" $project $source $run
$folders = 0..5 | ForEach-Object { Join-Path $run "g$_" }
python "$lab/study.py" "$run/measured" @folders
python "$lab/study.py" "$run/control_results" "$run/saved"
python "$lab/batch_report.py" $run
python "$lab/batch_view.py" $run
```

Open `compare.html` locally. Both panels slice the same reference at the same
scale. Choose any pair of tested stages or compare a saved footprint with the
automatic one. The coloured contours show the exact triangle sections at
display precision. The fit overlay shows B and C for both passing and flagged
results. Keep the generated assets local. BodyParts3D © The Database Center
for Life Science. Posed meshes and study graphics are shared under
[CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/).
