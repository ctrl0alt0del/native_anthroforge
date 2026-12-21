# Smoothing the inflation base before choosing a preset

**Recommendation for the next reconstruction experiment.** Keep the existing
rim of B and try one median edge length of depth smoothing. Score both the
old and new shells. Keep the old fit available when the new one loses too
much volume or shifts an important region. No production default or acceptance
threshold has been set.

On the eight primary [six-batch](CHECKPOINTS.md) components, this reduced
the number of sharp outer edges from 1,408 to 946. The median shell error
changed little, from 3.37 to 3.34 mm. None of the 224 trial results met the
earlier 2 mm experimental screen. See [all trials](evidence/base-scores.csv)
and [fresh samples](evidence/base-resampled.csv). The 28 entries for each
component include controls and sometimes identical winners.

## Acromial deltoid at G2

All trials keep the 685 vertices, 1,174 faces and projection lines of the
same fitted patch. The fixed rim holds 194 base vertices exactly. The
reference is the posed 29,672-face component. Customization is neutral and
the local correction field is off.

| Method | Preset | Sharp B | Sharp outer | Shell p95, mm | Outer ray p95, mm | Volume change |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Previous | Screened Poisson 10 | 120 | 218 | 8.53 | 14.00 | −7.6% |
| Same B, last exit as target | Screened Poisson 10 | 120 | 218 | 8.52 | 14.00 | −7.6% |
| Fixed rim 1× | Screened Poisson 10 | 48 | 145 | 8.31 | 13.80 | −9.0% |
| Fixed rim 1× with matched volume | Screened Poisson 10 | 48 | 136 | 8.90 | 14.68 | 0% |
| Fixed rim 2× | Implicit Lobes 4 | 50 | 159 | 7.09 | 11.23 | −13.4% |
| Fixed rim 2×, smoother pick within 5% | Screened Poisson 2 | 50 | 84 | 7.51 | 12.90 | −15.9% |
| Free rim 4× | Implicit Lobes 18 | 50 | 137 | 5.31 | 21.09 | −8.1% |
| 16 thin plate controls | Implicit Lobes 4 | 11 | 124 | 7.21 | 14.12 | −11.9% |
| Fixed rim plus 16 interior anchors | Medial Spokes 12 | 54 | 150 | 7.45 | 11.65 | −15.3% |

The 1× trial preserves the selected preset ID. Its base moves 4.15 mm at
p95. Interior sharp edges on the inflated sheet drop from 115 to 50.
Those bordering a triangle with a rim vertex drop only from 103 to 95.
The preset law and its recalibrated depth both matter. With the old B,
allowing a 2% RMS margin alone picks the Screened Poisson default and also
gives 145 sharp edges, with different locations and a volume loss of 11.0%.

Free rim 4× looks particularly good by nearest-surface distance alone.
Its rim moves 14.43 mm at p95 and its along-ray outer error is worse.
That trade is a poor basis for automatic selection. A sparse fit can make B
very smooth while the preset still creates sharp edges. Volume calibration
also costs accuracy on this component. Its scalar depth change can restore
the amount of tissue without placing it correctly.

## Fixed rim 1× across the full comparison

| Component | Sharp edges before → after | Shell p95 before → after, mm | Volume change before → after |
| --- | ---: | ---: | ---: |
| Serratus anterior | 330 → 176 | 2.77 → 2.69 | −2.1% → −5.6% |
| Rectus abdominis | 89 → 60 | 3.97 → 3.91 | −2.8% → −3.9% |
| External oblique | 235 → 162 | 2.75 → 2.68 | +2.3% → +1.1% |
| Infraspinatus | 146 → 108 | 7.14 → 5.23 | −2.3% → −1.8% |
| Sartorius | 194 → 147 | 2.70 → 2.77 | −15.4% → −26.7% |
| Sternocostal pectoralis major | 81 → 64 | 11.59 → 11.52 | +6.5% → +5.1% |
| Pectoralis minor | 115 → 84 | 2.34 → 2.31 | −9.5% → −11.0% |
| Acromial deltoid | 218 → 145 | 8.53 → 8.31 | −7.6% → −9.0% |

The length-weighted bending per unit area also decreased in every case.
Three new paired draws of 20,000 samples each way confirmed lower shell
p95 each time on six components. Rectus changed direction on one draw.
Sartorius worsened every time. Sampling repeats test stability on the same
meshes. They give no evidence about new subjects.

Boundary-adjacent edges account for 5,800 of 22,101 shared edges and 763 of
946 remaining sharp edges. This locates the next experiment. Keep the
base and rim fixed, then compare the thickness transition from the edge
to the belly while monitoring silhouette, volume and where the peak lands.
Proximity alone cannot separate the contributions of the rim shape, skinny
triangles and the prescribed falloff.

## What changed in construction

The [earlier study](RAYS.md) held the base fixed. Here the input to smoothing
is its existing axial depth z on the validated projection chart, including
the previously interpolated misses. The projected coordinates of B remain
fixed. A change in depth moves the base along each existing unit ray d by
Δz divided by the dot product of d and the chart axis. This is an offline
fitting constraint on the test. The output can still be stored as the full
vector B − A with the same vertex and face indices as A.

- **Smooth** minimizes a mass-weighted squared depth change plus ℓ⁴ times
  the [squared Hessian energy](https://arxiv.org/abs/1707.04348) using
  [libigl](https://libigl.github.io/libigl/tutorial/#data-smoothing). Here
  ℓ is the multiplier times the median edge length in the projected chart.
  Test 1, 2 and 4 with a free rim and 0.5, 1 and 2 with a fixed rim.
- **Sparse fit** uses 16, 32, 64 or 128 farthest-point centers in the chart.
  Fit the [thin plate kernel and affine term](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.RBFInterpolator.html)
  by least squares over all base depths. Constrain radial coefficients to
  have zero affine moments. This simplifies the depth function only.
  With 16 controls, median shell p95 reaches 4.76 mm and 573 target depths
  fall below the minimum. The chart may put unrelated branches close together.
- **Anchors** minimize Hessian energy subject to the complete rim and
  0, 16, 32 or 64 additional farthest-point interior depths. The rim also
  costs controls. Median shell p95 with the rim alone reaches 8.29 mm.
  With 64 interior controls it is 3.53 mm.
- **Preset scoring** first reproduces the previous first-to-last baseline
  exactly. Refit each changed B to the last hit of the [checked proxy](SHAPE.md)
  measured from the new B. The unchanged B with this target isolates that
  switch. A span length is independent of movement of the ray origin, so
  reusing that span would shift the desired outer surface along with B.
  Keep infeasible targets in the residual and report their count. The
  0.1 mm minimum still applies to generated heights. Recompute sheet
  operators, distances, area weights and calibrated depth for each base.
- **Smoother pick** tests an exploratory 2% or 5% relative margin above
  the best weighted RMS fitting error. Within it, choose the preset with
  the smallest sum of edge length times unsigned turn divided by sheet area.
  The margin concerns training error only. **Match volume** separately
  recalibrates the selected preset's depth with a bounded scalar root on
  [0, 3] times its fitted depth. This leaves its 0.1 mm floor unchanged.

Shell p95 uses the worse of two directional nearest-surface distance
percentiles on the original full-resolution component and closed VCP.
Outer ray p95 is the unweighted absolute difference from the original last
hit on originally measured rays. Volume uses signed triangle volumes and
is sensitive to reference overlaps. Sharp edges have an unsigned turn above
45° between adjacent faces. The count excludes the side walls and measures
both intentional and accidental creases.

All 224 reconstructed shells passed the neutral self-intersection check.
The tests verified projected orientation, a simple rim, replay of stored
presets and exact fixed-rim positions. They cover one pose, one preselected
placement per component and the previous ray charts. Attachment validity,
clearance to the rest of the guide, other customization amounts and runtime
cost remain untested. No user project or production code changed.

## Reproduce

Use the inputs from [the ray comparison](RAYS.md#reproduce) and its existing
environment including the native library. From the repository root run

```powershell
$lab = "tools/experiments/inflation_base"
$root = "build/inflation-base"
python -B "$lab/base_study.py" $root
python -B "$lab/base_checks.py" $root
python -B "$lab/base_view.py" $root
```

Open `build/inflation-base/base-study/compare.html`. The viewer shares
camera controls with the earlier comparison. Keep generated HTML, geometry
and screenshots local. The two CSVs in that folder are the source of the
published evidence tables.

BodyParts3D © The Database Center for Life Science. Derived geometry and
graphics under [CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/).
