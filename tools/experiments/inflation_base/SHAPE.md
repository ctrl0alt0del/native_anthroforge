# Separate anatomical sources and simplify the parameter fitting target

Use the finest named parts supplied by the atlas. Keep a record of all their
connected pieces. A named part, an island of mesh faces and a VCP may each
have a different boundary. A small disconnected solid has no anatomical
meaning assigned by this experiment.

## What was separated

The local BodyParts3D surface catalogue contains 437 source files. The
catalogue marks 13 as structural references, leaving 424 muscle sources
in 193 groups. None of the 437 IDs is a parent in either local table
`composite_parts.txt` or `conventional_part_of.txt`. This scope covers
the supplied catalogue only.

The existing app importer welds vertices, removes duplicate or degenerate
faces and identifies connected components through shared vertices. The
earlier six-batch experiment selected part 0. That made the comparison
reproducible but omitted large pieces in some cases. In this study the
native importer recorded 3,263 removed faces across the muscle sources.
Seam separation increased their component count from 2,168 to 2,172.
All 17,251,033 cleaned faces were assigned exactly once. Each exported OBJ
was reopened and checked against the separated vertices and triangles.
Original files remained unchanged.

- 1,347 pieces had a bounding-box diagonal below 1 mm. Retain them for
  review without assuming they are noise. Nine pieces failed the closed
  manifold check. Closure alone cannot rule out intersections.
- Right deltoid has three named sources. The acromial one has 29,672 faces
  in the main piece and six in a second piece spanning 0.38 mm.
- Right serratus anterior has one named source, one main piece and two
  islands of eight and six faces. There are no supplied individual slips
  in this catalogue.
- Right latissimus dorsi has eight pieces. The three largest by area have
  139,814, 76,570 and 11,548 faces. The first accounted for only 61.33% of
  the original study target's available faces. Its prior failure is still
  inconclusive. Fitting those pieces together requires a coverage decision.

## Shape preservation and the inflation model

The app already reduces a working component for MCS. The prior [preset
comparison](PRESETS.md) used full-resolution posed triangles for thickness.
Here the 32-preset bank, continuous refinement and neutral customization
remain unchanged. Each of the eight primary cases still uses the same
component as that study. The new exports do not silently alter the target.
Only these eight components had their inflation parameters tested here.

The [first comparison](evidence/shape-levels.csv) used native quadric
decimation to 15%, 5% or 2% of the posed source faces, with zero or twelve
Taubin passes before decimation. At 5% with smoothing only two of eight
reduced surfaces passed the geometric screen. Some posed inputs already
intersected themselves. Other inputs such as serratus gained intersections
during simplification. Failed configurations remain diagnostic controls.

The [second comparison](evidence/guard-attempts.csv) uses the intersection
check in [libigl](https://libigl.github.io/libigl/tutorial/#mesh-decimation)
through `igl.qslim(..., block_intersections=True)`. Start at 5% with twelve
Taubin passes, then try 5% without smoothing. The study also allows 15% or
2% with smoothing if both fail. Check closure, component count, Euler
characteristic, zero self-intersections, absolute volume drift at most 2%,
and two-way sampled surface drift up to 0.5 mm p95 and 1 mm p99. These are
experimental thresholds. They do not certify landmarks, topology or a
global distance bound. Exterior and interior errors can compensate in
signed volume, especially on an intersecting source.

All eight passed at 5%, six with smoothing. External oblique and sartorius
needed the unsmoothed variant. In total 1,178,722 triangles became 58,944.
Median p95 drift was 0.159 mm, worst p95 was 0.397 mm, and worst absolute
volume drift was 0.46%. As a roughness diagnostic, sum edge length times
the unsigned angle between adjacent face normals and divide by surface
area. [This measure](evidence/guard-bending.csv) dropped by a median 59%.
It includes genuine features as well as noise. The thickness differences
from neighboring samples on the footprint changed much less.

### Score against the full-resolution target

Hold A, B and ray directions fixed. Recast the same lines on each simplified
copy. Fit the observed spans, omitting unmeasured vertices from parameter
scoring. Validate each result against its original posed component with
20,000 fresh area samples in each direction. P95 below is the larger of the
two shell distance percentiles, in mm. The original and filtered columns
use the same 32-preset search with reference depth calibration.

| Component | Source faces | Working faces | Surface drift p95 | Original preset p95 | Filtered preset p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Serratus anterior | 248,624 | 12,432 | 0.124 | 2.77 | 2.77 |
| Rectus abdominis | 189,490 | 9,476 | 0.130 | 3.98 | 3.97 |
| External oblique | 548,604 | 27,432 | 0.125 | 2.76 | 2.75 |
| Infraspinatus | 31,680 | 1,584 | 0.179 | 7.08 | 7.14 |
| Sartorius | 52,418 | 2,622 | 0.160 | 2.70 | 2.70 |
| Sternocostal pectoralis major | 33,762 | 1,690 | 0.397 | 11.77 | 11.59 |
| Pectoralis minor | 44,472 | 2,224 | 0.158 | 2.33 | 2.34 |
| Acromial deltoid | 29,672 | 1,484 | 0.205 | 8.59 | 8.53 |

In the [fixed-base comparison](evidence/guard-fixed.csv) every family and
preset index stayed the same. Reference depths could change. Median preset
error went from 3.3745 to 3.3740 mm and continuous fitting from 3.05 to
3.08 mm. Direct thickness replay went from 1.11 to 1.11 mm. No evaluated
winning shell crossed itself at neutral. The results give little support
to local surface noise as the main explanation for the earlier errors.

A separate [full refit](evidence/guard-rebuilt.csv) reran the chart and base
search on the filtered mesh. Median preset error became 3.52 mm. Base
vertex shifts reached 18.96 mm p95 on sartorius. Acromial deltoid's direct
shell error rose to 3.13 mm. A small change in source geometry can lead to
a different projection and correspondence. Keep this step explicit.

### Where a small change becomes large

Of 8,200 previously measured rays, 8,146 still measured a span, 54 lost
coverage and 63 previously missing rays gained coverage. Of 32 shared
rays changing by over 2 mm, 24 changed intersection count. [Ray records](evidence/guard-rays.csv) contain all such rays and the most changed shared
ray of each case. Coordinates are signed mm from the fixed base.

- Infraspinatus vertex 396 originally intersected two intervals, 0–0.13
  and 15.44–18.83 mm. The first-to-last rule included a 15.31 mm gap.
  Only 15.76–18.93 remained after filtering. Thickness changed by 15.66 mm.
- Acromial deltoid vertex 298 gained an interval around −10 mm. The main
  interval stayed near 0–26 mm. Its reported thickness jumped by 10.43 mm.

Flag missing or changed intervals separately from surface error before
accepting local detail. A continuous envelope can be intentional in a
bridge. The mesh alone cannot decide which gaps to fill.

## Reproduction

Use the environment and application checkout in [PRESETS.md](PRESETS.md#reproduce-locally)
and the matching 0.6.3 native library. Set `$atlas` to the local BodyParts3D
folder containing `surface-muscles` and `skeleton-v3`. The study needs the
previous six-batch captures. Run from the repository root.

```powershell
$lab = "tools/experiments/inflation_base"
$data = "build/inflation-base/six-batch"
$out = "build/inflation-base/part-study"
$env:PYTHONPATH = "$app/src"
$env:ANTHROFORGE_NATIVE_LIBRARY = "$PWD/dist/0.6.3/AnthroForge.dist/anthroforge/_runtime/bin/af_native.dll"
python -B "$lab/part_inventory.py" "$atlas/surface-muscles" "$out/parts"
python -B "$lab/part_exports.py" "$atlas/surface-muscles" "$out/parts" "$out/individual"
python -B "$lab/shape_study.py" $data $out
python -B "$lab/shape_guard.py" $data "$out/guarded"
python -B "$lab/shape_audit.py" $data "$out/guarded"
python -B "$lab/shape_report.py" $out
```

Open `index.html` in the output folder. Its individual OBJs use atlas
millimetres. The eight filtered OBJs use the study's posed millimetres.
The local inventories preserve file hashes, side, ID, area, face membership
and seam provenance. Keep those files and source geometry out of Git.

BodyParts3D © The Database Center for Life Science. Derived geometry and
graphics under [CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/).
