# Can a construction preset recover the inflated surface?

**Finding.** Searching the existing model families recovers a coarse profile.
For these eight components, preserving the measured thickness at neutral
customization mattered more than refining the construction parameters.
A preset may still be useful for defining how an edit changes the shape.
This test only evaluates reconstruction at neutral settings.

See the [construction contract](../../../docs/specification_membrane_inflation_base.md#inflation-construction-and-customization)
and the [six-batch study](CHECKPOINTS.md). This is an offline experiment on
the user's existing geometry. No project or application state was changed.

## What we compared

Hold the fitted base B, topology, ray directions and target mesh fixed.
Vary only the height along each ray. First compare 16 previously screened
fits. Use a single placement per component for the main comparison. Prefer
the saved footprint when available, G1 for the two remaining torso parts
and G2 for acromial deltoid. These eight cases already had successful
per-vertex reconstructions. The other eight passes are repeated placements.
The nine previously flagged fits stay separate as negative controls.
Failures before a thickness field exists are outside this comparison.

For each shell, sample 20,000 surface points in each direction using fresh
seeds. Report the larger of the two 95th-percentile distances in mm. This
measures the whole shell, including B and its rim. The 2 mm screen is an
experimental diagnostic. The reference contains one subject and no held-out
subjects. These are new samples from the same meshes used for construction.

| Construction method | Median shell p95, mm | Cases at or below 2 mm |
| --- | ---: | ---: |
| Best eligible model default with calibrated depth | 4.40 | 0/8 |
| 8 presets per model plus defaults | 4.28 | 0/8 |
| 32 plus defaults, 12 discrete depth choices | 3.35 | 0/8 |
| 32 plus defaults, calibrated depth | 3.37 | 0/8 |
| 128 plus defaults, calibrated depth | 3.23 | 0/8 |
| 32 plus defaults, ranked by sampled shell distance | 3.40 | 0/8 |
| 32 plus bounded local refinement | 3.05 | 1/8 |
| 32 plus one byte of signed correction per vertex | 1.12 | 8/8 |
| One byte of direct thickness per vertex | 1.10 | 8/8 |
| Original full precision thickness | 1.11 | 8/8 |

Rounding, quantization and resampling can move a percentile slightly in
either direction. No tested winning shell had detected self-intersections
at neutral. This check covers neither the surrounding guide nor later edits.

| Component | 32 | 128 | Refined | Mesh ranking | Corrected 32 | Direct byte |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Serratus anterior | 2.77 | 2.76 | 2.67 | 2.82 | 0.85 | 0.85 |
| Rectus abdominis | 3.98 | 3.98 | 3.92 | 3.98 | 0.96 | 0.96 |
| External oblique | 2.76 | 2.76 | 2.74 | 2.70 | 1.01 | 0.99 |
| Infraspinatus | 7.08 | 3.69 | 3.36 | 5.06 | 1.22 | 1.22 |
| Sartorius | 2.70 | 2.58 | 2.51 | 2.68 | 1.57 | 1.57 |
| Sternocostal pectoralis major | 11.77 | 9.55 | 8.62 | 10.96 | 1.30 | 1.30 |
| Pectoralis minor | 2.33 | 2.27 | 1.57 | 2.33 | 0.69 | 0.69 |
| Acromial deltoid | 8.59 | 8.39 | 7.78 | 6.68 | 1.56 | 1.56 |

Across all 16 screened placements the 32 bank, refined and full precision
methods had median errors of 3.91, 3.57 and 0.87 mm. Among the nine
negative controls even full precision missed 2 mm in every case. Presets
cannot resolve the missing geometry in a failed footprint or a bad docking.

## How selection works

The experiment calls the six Direct Membrane height laws in AnthroForge
at `9e3ea484`. MCS arrows were absent from the captures. Principal-axis
progress on A stands in for Beta arrow progress. Superellipse uses a single
axis and the native strip check. These proxies limit conclusions about
branching. Rim distance and screened operators use B. For Medial Spokes
only its height law participates. The spoke tilt, side split, smoothing,
corrections, constraints and production guide update are outside the test.

Use [SciPy's seeded Sobol sequence](https://docs.scipy.org/doc/scipy-1.15.0/reference/generated/scipy.stats.qmc.Sobol.html)
for nested banks of 8, 32 and 128 parameter combinations. These banks
sample the parameter space without anatomical labels. Hand-curated families
could perform differently. The same construction recipes apply to all
meshes. Widths scale with the 95th percentile of positive rim distances.
See [preset_bank.py](preset_bank.py) for ranges and fixed seed.

| Law | Construction parameters sampled |
| --- | --- |
| Edge Band | Width and power |
| Beta | Width, power, peak location and concentration |
| Superellipse | Longitudinal power, transverse apex and section exponent |
| Screened Poisson | Power and one of eight screen lengths, reusing the field for each length |
| Implicit Lobes | Width, power, lobe spacing and balance |
| Medial Spokes | Width and power |

For observed thickness h, remove a shared 0.1 mm floor to form y. Weight
each measured vertex by its share of incident B triangle area. Exclude
interpolated misses from the score. For unit profile f, calibrate reference
depth once as `a = max(0, sum(w f y) / sum(w f f))`. Choose the smallest
weighted RMS error of `a f - y`. The separate discrete variant uses the
nearest of 12 scales from 0.1 through 1.2 times the ratio of weighted RMS
of y to that of f. A unit test checks equivalence to enumerating all 12.
Neither method varies an individual's customization settings.

For comparison, run bounded nonlinear least squares in each eligible
family starting from its best non-default 32 candidate, keeping the better
of the original bank and the refinements. The cap is 40 function evaluations
as counted by SciPy. This local comparison cannot establish a global
optimum. Superellipse rejected some strips, some Poisson lengths violated
height bounds and some refinements hit their cap. The [audit](evidence/preset-audit.csv)
reports them along with per-model scores. A preset search still incurs
each law's own forward evaluation, including a linear solve for Poisson.

In a separate [mesh ranking run](evidence/preset-geometry.csv) score every
eligible 32-bank candidate at its calibrated depth using 2,048 area samples
per direction. The saved 20,000-sample evaluation uses independent seeds.
Mesh ranking helped acromial deltoid and infraspinatus. Its median did not
improve. Median times on this workstation were 24 ms for the 32 bank,
46 ms extra for refinement and 3.79 s extra for full mesh ranking. These
are single-run stage timings per primary case, excluding sheet preparation,
base reconstruction, final validation and application work. The fast timing
includes profile computation and thickness scoring. These measurements
cannot predict customization latency.

## Why retain measured detail?

The 32 bank's area-weighted RMS thickness error was a median 34% of the
measured RMS thickness. A correction can carry substantial anatomy. In
the [detail comparison](evidence/preset-detail.csv) encode either the signed
difference `h - (0.1 + a f)` or h directly using the field minimum, step
and 256 equally spaced levels. Restore a positive floor using the original
minimum h. Each variant needs a byte per vertex plus scalar metadata. The
largest absolute height errors were 0.113 and 0.121 mm respectively. The
corrected form also needs a reproducible preset and its material coordinates.

A useful next experiment would keep one neutral thickness field and compare
how candidate families respond to the same belly-length, peak and regional
edits. Score attachment drift, changes outside the selected region, folds,
thickness bounds and restoration of neutral shape. A reference mesh alone
cannot tell us which response the author wants.

## Reproduce locally

Use the previous [six-batch captures](CHECKPOINTS.md), Python 3.12, NumPy
1.26.4, SciPy 1.15.3 and libigl 2.6.3. Point `$app` at an existing checkout
of AnthroForge revision `9e3ea484` containing the Direct Membrane laws.
The experimental documentation branch predates those application modules.
From the experiment repository root in PowerShell run the following commands.

```powershell
$lab = "tools/experiments/inflation_base"
$data = "build/inflation-base/six-batch"
$out = "build/inflation-base/preset-trial"
$env:PYTHONPATH = "$app/src"
$env:OPENBLAS_NUM_THREADS = "1"
$env:OMP_NUM_THREADS = "2"
python -B "$lab/preset_checks.py"
python -B "$lab/preset_study.py" $data $out
python -B "$lab/preset_geometry.py" $data $out
python -B "$lab/preset_detail.py" $data $out
python -B "$lab/preset_view.py" $data $out
```

The local `compare.html` contains derived geometry. Open it in a browser
to compare neutral slices. Keep it and the source captures out of Git.
[Full results](evidence/preset-results.csv) include all 25 cases. The
method `0` uses model defaults and `direct` reuses the measured field.
A zero training error for direct replay follows from its definition.
