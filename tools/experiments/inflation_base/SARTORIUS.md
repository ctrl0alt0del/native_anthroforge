# Sartorius · FMA22354

**Adding support helped connect the automatic footprint. Fitting the entire
strip still failed because no single projection could keep every triangle
facing forward.** The project's saved outline provides a successful control
on both bare G4 and a guide with all nine experimental supports.

![Right sartorius at 650 mm on three matched G4 variants](evidence/mid-thigh.png)

## What we tested

The [six-batch project](CHECKPOINTS.md) adds the pelvis and legs at G4 and
the feet at G5. Neither includes inflated thigh muscles. Its right thigh
membranes are saved outlines. A later batch alone cannot test muscle stacking.

Anatomically, sartorius passes over the quadriceps, iliopsoas, pectineus and
adductor longus. Its relationship to the underlying muscles changes along the
thigh. See [sartorius relations](https://www.kenhub.com/en/library/anatomy/the-sartorius-muscle)
and [quadriceps relations](https://www.kenhub.com/en/library/anatomy/the-quadriceps-femoris-muscle).

We used the supplied right-side meshes in the same frame. The G4 fixed
footprint ends at 635.473 mm and resumes at 669.651 mm in project Z.
Of 30,000 deterministic area samples on the original muscle, 2,078 fall
strictly in this band. Using rounded bounds in the preliminary check gave
2,081 samples. The conclusion was unchanged.

We traced segments from each band sample to its nearest G4 point.
The [segment counts](evidence/segments.csv) show that all 2,078 crossed
the adductor longus mesh, 572 crossed vastus medialis and 196 crossed
adductor magnus. Counts can overlap. They measure the presence of a surface
crossing, without assigning all the intervening volume to a particular tissue.

### Support variants

We held guide faces and indices fixed and varied only right-thigh positions.
The test used five guide variants on both G4 and G5.

| Key | Included surface contributions |
| --- | --- |
| bare | Original checkpoint |
| longus | Adductor longus 22456 alone |
| quads | Rectus femoris 38928 and vasti medialis 38932, intermedius 38934 and lateralis 38930 |
| medial | Quadriceps plus adductor longus 22456, adductor magnus 22459 and pectineus 22450 |
| all | Medial set plus iliacus 22322 and psoas major 22342 |

For each native vertex in the test band, cast an outward horizontal ray
from a centerline sampled from right femur 24474. Take the largest positive
radial excess over the guide from the selected meshes. Smooth with an 8 mm
Gaussian truncated at 24 mm. Fade toward the midline and the ends of the
370–850 mm interval. Check for collapsed triangles and self-intersections.
The supports never use sartorius as an input. This atlas-specific surrogate
tests cumulative geometry. It does not simulate a native stack of inflated
VCPs, and the taper limits conclusions near the attachments.

## Results

The [automatic trials](evidence/sartorius.csv) hold the imported mesh fixed
or use the normal placement, MCS docking, weighted deformation and footprint
routines. The bare controls matched the application previews in topology and
within 0.000001 mm in position. In the table, gap is the median unsigned
distance to the guide in the missing band. Motion is median displacement of
the working mesh vertices from their input positions including initial alignment.

| G4 variant | Gap in band | Fixed regions | Docked regions | Docking motion | Working mesh crossings after docking |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bare | 28.50 mm | 2 | 1 | 14.55 mm | 149 |
| Adductor longus alone | 10.43 mm | 1 | 1 | 10.03 mm | 157 |
| Quadriceps | 14.48 mm | 1 | 1 | 8.58 mm | 203 |
| Medial | 4.45 mm | 1 | 1 | 4.55 mm | 200 |
| All nine | 4.45 mm | 1 | 1 | 4.54 mm | 228 |

The whole reference p95 distance fell from 28.89 to 16.37 mm on G4.
At G5 the median band gap fell from 41.44 to 4.21 mm. The G5 fixed
footprint went from three regions to two. Docking produced one region
on bare G5 and on the full support variant. The fixed working mesh
already had 19 detected triangle intersections. Smaller displacements
did not ensure valid tissue geometry. For example, after docking the
G4 working surface more than 1 mm inside the guide increased from 12.17%
on bare G4 to 21.86% with all supports.

### Why the automatic fit still fails

None of the 20 automatic cases passed the complete solver. Disconnected
footprints fail its disk check first. For every automatic footprint,
an independent linear feasibility test also ruled out the current family
of parallel or diverging rays across all faces. This distinguishes an
incompatible footprint from an optimizer that simply failed to converge.

For each face, the solver requires a positive value of
`n · direction + spread × (n · x)`, with unit face normal `n`,
normalized face center `x` and nonnegative spread. The
[projection checks](evidence/band.csv) find nonnegative weights summing
to one that cancel the normals. The weighted sum of `n · x` is negative
in every case. No direction and nonnegative spread can make all faces
positive. In the G4 all-support docked case the conflicting triangles
include both the upper end near 896 mm and the lower region near 445 mm.

As a diagnostic, group triangles by whether their center is below or above
650 mm. Each half of every docked G4 case separately passed disk, positive
area and simple-boundary checks. See `dock_lower` and `dock_upper`. This
does not test seam continuity, joint inflation, or collisions between halves.
The [next experiment](FINDINGS.md#open-question-about-projection-rays) would
test those conditions across the full strip with locally varying rays.

### Control using the saved G4 membrane

We bound the 757 saved footprint vertices to their original G4 triangles,
carried those positions to each variant with the same barycentric weights
and retained the original face array. All five controls used the unchanged
52,418-triangle sartorius component. The source had 27 detected intersections.
Each reported p95 uses fresh samples, with 50,000 per measurement.

| Saved footprint on G4 | Shell p95 | Base p95 | Screen |
| --- | ---: | ---: | --- |
| Bare | 1.50 mm | 1.19 mm | Pass |
| Adductor longus alone | 1.68 mm | 1.55 mm | Pass |
| Quadriceps | 4.18 mm | 2.21 mm | Review |
| Medial | 1.55 mm | 1.85 mm | Pass |
| All nine | 1.51 mm | 1.65 mm | Pass |

[Control data](evidence/saved-footprint.csv) include the median movement
of the footprint. That differs from the working mesh motion above. All five
controls passed the sampled sheet, shell and guide replay intersection checks.
The saved outline covers a different domain than the automatic outline.
These results support using the saved membrane as a control and checking
footprint coverage separately from the amount of support.

## Reproduction

Use the [capture environment](README.md#reproduce-the-local-study) and the
six-batch project. Set `$source` to the supplied `surface-muscles/stl`
directory. The right femur must be at `../../FMA24474.stl` relative to
that directory. Use a fresh output folder.

```powershell
$lab = "tools/experiments/inflation_base"
$run = "build/inflation-base/six-batch/sartorius-study"
python "$lab/sartorius.py" $project $source $run
python "$lab/sartorius_check.py" $run $source
python "$lab/sartorius_control.py" $run $project
```

The scripts use a private session and isolated resources. All generated meshes
stay in the local run directory. The application and source project are
unchanged. BodyParts3D © The Database Center for Life Science. Modified
geometry and figures use [CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/).
