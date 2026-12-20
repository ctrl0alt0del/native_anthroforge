# Selected inflation presets next to the anatomical mesh

The local `build/inflation-base/ray-comparison/compare.html` shows the
full-resolution posed component and the experimental VCP shell. The two
views share a camera, center and scale. The right side uses only a selected
preset, its calibrated depth and the 0.1 mm minimum. Customization stays
neutral. No per-vertex correction, relaxation or later guide replay is shown.

**Finding.** Measuring only occupied intervals reduced large changes in
estimated thickness after decimation. It barely changed the median preset
error. Three of eight primary components changed their winning family
under at least one alternative rule.

## Paired rerun

Use the [same base and guard checks](SHAPE.md), fixed ray directions and
[construction parameter bank](PRESETS.md) as before. The original control
uses the full posed mesh for fitting. The remaining four rules fit on the
checked working copy. All are evaluated against the full-resolution mesh.
A ray with several entry and exit pairs can provide several measurements.

| Rule | Measurement used to score the preset | Median preset p95 | Median refined p95 | Changes over 2 mm | Largest change |
| --- | --- | ---: | ---: | ---: | ---: |
| First to last | Length including gaps | 3.374 | 3.085 | 32 | 15.66 |
| Occupied | Sum of lengths inside the mesh | 3.373 | 3.244 | 12 | 5.04 |
| Longest | Length of the largest interval | 3.369 | 3.332 | 31 | 5.92 |
| Single only | Omit ambiguous rays from fitting | 3.376 | 2.979 | — | — |

Distances are in mm. The [stability comparison](evidence/ray-stability.csv)
uses the same 8,146 rays that measured a valid interval on both meshes.
The decimated meshes had 8,209 usable measurements including 106 with
multiple intervals. Single only excludes those 106 and still evaluates
the entire predicted shell. No method translates B to a different entry.
Occupied and longest supply lengths only. Neither can recreate several
independent layers with one scalar.

Each fit selects by area-weighted RMS thickness error. The reported shell
score is the larger p95 distance over 20,000 samples in each direction.
Refinement is a separate bounded least-squares control. The viewer displays
the actual discrete winner. The distance overlay interpolates the distance
of VCP vertices to the reference. It can miss regions entirely absent from
the VCP, so inspect the opposite direction in the two-way scores.

| Primary component | First to last | Occupied | Longest | Single only |
| --- | ---: | ---: | ---: | ---: |
| Serratus anterior | 2.77 | 2.77 | 2.78 | 2.78 |
| Rectus abdominis | 3.97 | 3.97 | 3.96 | 3.97 |
| External oblique | 2.75 | 2.74 | 2.73 | 2.74 |
| Infraspinatus | 7.14 | 7.56 | 5.16 | 6.91 |
| Sartorius | 2.70 | 2.73 | 2.73 | 2.73 |
| Sternocostal pectoralis major | 11.59 | 11.60 | 11.51 | 11.49 |
| Pectoralis minor | 2.34 | 2.34 | 2.34 | 2.34 |
| Acromial deltoid | 8.53 | 8.55 | 8.11 | 8.13 |

The original filtered baseline reproduced all eight model IDs, preset
indices and recorded shell scores. Switching to longest changed
Infraspinatus from Medial Spokes 12 to Superellipse 4, and acromial
deltoid from Screened Poisson 10 to Beta 30. For Sartorius it selected
Implicit Lobes 10 in place of Screened Poisson 7 with a small increase
in error. None of the four preset rules reached the experimental 2 mm
screen for any primary component. The result supports auditing ambiguous
rays, but provides no general reason to make one alternative mandatory.
These axis-based experiments have the same MCS limitations as the original
preset comparison.

## Independent components and exclusions

The rerun covered the 15 right-side sources in the [six-batch study](CHECKPOINTS.md).
Their 91 additional pieces were examined independently. Sixty were below
the existing eight-vertex MCS minimum and two yielded no usable branches.
Across 143 checkpoint trials on the other 29 pieces, 111 produced no
usable footprint and eight failed the single-disk projection requirement.
The remaining 24 fits came from seven pieces. The [attempt log](evidence/separate-parts.csv)
keeps every component and failure. These results are diagnostic. Repeated
checkpoints are not independent muscles.

Both substantial secondary pieces of right latissimus produced fits at
G0 and G1. First-to-last errors were 19.00 and 17.79 mm for piece 1,
4.94 and 4.95 mm for piece 2. G0 and G1 lack the arms and shoulders.
At G2–G5 each piece produced multiple footprint regions. The primary
latissimus component and the primary extensor digitorum longus component
failed all attempted [reduction checks](evidence/ray-sources.csv). Their
three placements show only the original control. Small components can
retain considerably more than 5% of their faces due to minimum resolution.

There are 25 earlier placements and 24 new ones. The 46 placements with
checked reductions have five options and the remaining three have one,
giving [233 discrete results](evidence/ray-scores.csv). All 233 displayed
neutral shells and all refined controls had zero detected self-intersections.
A passing shell does not verify adjacent VCPs, anatomical attachments or
the full guide. No production project was modified.

## Reproduce

Use the checkout, captures, local library and split OBJ exports from
[the simplification study](SHAPE.md#reproduction). Set `$project` to
the original six-batch T-pose project. The viewer embeds the local Three.js
bundle from `tools/vcp_placement_lab/node_modules/three`. Run from the
repository root with the same Python environment.

```powershell
$lab = "tools/experiments/inflation_base"
$root = "build/inflation-base"
python -B "$lab/ray_parts.py" $project "$root/part-study/individual" "$root/ray-comparison/components"
python -B "$lab/ray_inputs.py" $root
python -B "$lab/ray_compare.py" $root
python -B "$lab/ray_checks.py" $root
python -B "$lab/ray_view.py" $root
```

Keep the generated HTML, captured geometry and binary height fields local.
A source without a usable base cannot produce an honest side-by-side shell.
