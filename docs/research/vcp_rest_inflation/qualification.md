# Direct Membrane rest inflation checks

**17 December 2026 · source branch · static geometry**

[Architecture](../../architecture_vcp_inflation.md) · [Authoring](../../direct_membranes.md) ·
[Reproduction script](check_release.py) · [Footprint provenance](experiment.md)

## What the models do on the comparison strip

The evaluator uses one 160 × 52 mm planar strip with 96 × 36 cells, two triangles per cell,
zero minimum, a single enabled side and no edits. The two normalizations below are separate
offline measurements. In the application, depth remains an upper bound on baseline height.

| Law | Volume at 24 mm peak (cm³) | Middle section (mm²) | Peak at 82 cm³ (mm) | Middle section (mm²) |
|---|---:|---:|---:|---:|
| Edge Band | 151.669 | 1007.96 | 12.976 | 544.95 |
| Beta | 81.960 | 818.41 | 24.012 | 818.81 |
| Superellipse | 132.579 | 1134.27 | 14.844 | 701.55 |
| Screened Poisson | 155.765 | 1036.49 | 12.634 | 545.64 |

Use a 10 mm edge band for Edge Band and Beta. Set Beta peak to 0.34 with concentration 4,
and use exact axial progress. Superellipse has offset 0.25, exponent 3.8 and power 0.7.
Screened Poisson has length 9 mm and power 0.5. All rims were zero. Sum vertex heights
times the cell area for volume and sum the middle row times the transverse spacing for
section area. On this regular triangulation every interior sample has equal lumped area.

Superellipse and Screened Poisson reproduce the [strip study](pipeline.md#the-six-strip-experiments)
at its displayed precision. Beta had 79.580 cm³ at 24 mm in that study. Its elliptical
transverse profile was replaced with the distance band so the law can run on forked sheets.
The observed difference is 2.380 cm³. Production arrows also introduce a discrete progress field.

## Five saved footprints

The saved sheets have 6,859 to 20,814 vertices. This test uses their original coordinates
and triangles. For Beta it uses saved progress to isolate the height step from direction
capture. Arrow propagation is tested separately in the [authoring tests](../../../tests/test_direct_membrane.py).
Superellipse is excluded from this comparison because there is no authored strip axis and
the saved outlines do not establish the two monotone banks that method requires.

The shared colour scale on the inspected height maps ran from 0 to 20 mm. Edge Band
filled broad regions up to the cap. Beta restricted the fullest part to the middle of
the saved progress field. Screened Poisson kept narrow extensions much thinner. On the
extensor digitorum longus, the three peak heights were 19.898, 17.944 and 6.790 mm.

### Crossing check

Offset side A along the area-weighted vertex normals with zero clearance, no brush or
field, zero minimum and default law settings. Compare each displaced **open surface**
against its input with the native deformation check. The original sheets had zero crossings.
There were no new collapsed triangles. Rows with at least one measured crossing follow.

| Footprint and law | 1 mm | 2.5 mm | 5 mm | 10 mm | 15 mm | 20 mm |
|---|---:|---:|---:|---:|---:|---:|
| Serratus anterior, Edge Band | 26 | 53 | 39 | 108 | 372 | 812 |
| Serratus anterior, Beta | 26 | 47 | 36 | 106 | 290 | 524 |
| Serratus anterior, Screened Poisson | 2 | 0 | 0 | 0 | 7 | 33 |
| Sartorius, Edge Band | 0 | 0 | 0 | 0 | 0 | 19 |

The counts can vary nonmonotonically with depth. The test cannot establish a safe global
cap, fit to a person, volume of a closed shell or clearance between tissues. The application
preserves authored offsets and provides an advisory **Check geometry** operation. Its
[intersection policy](../../tasks/tissue-intersection-policy.md) rules out automatic repair.
Check the actual rest and final meshes after editing depth, profile, placement or orientation.

## Cost and numerical agreement

The previous implementation at `bd657e85` sorted undirected edges separately for the
graph and rim. It also repeated the same screened solve for side B. The revised evaluator
prepares connectivity once per sheet and shares the raw solution only at equal screen length.
Powers, depth and edits remain independent. The exact comparison covered both sides,
all five sheets and three methods. **369,936 heights were identical** in the saved arrays.
The comparison baseline is the initial four-law implementation.

The table shows the largest sample, serratus anterior. Timings include fresh preparation of
the numerical inputs and two side evaluations per call. A uses 20 mm and power 1, B uses
10 mm and power 0.7. First means the first call for that method on that sheet in a running
process. Repeat is the median of five further calls, each with a new job-local cache.

| Law | Initial first / repeat (ms) | Revised first / repeat (ms) | Initial / revised traced peak (MiB) |
|---|---:|---:|---:|
| Edge Band | 155.98 / 112.47 | 19.87 / 20.13 | 12.16 / 6.56 |
| Beta | 110.24 / 141.52 | 24.22 / 23.20 | 12.32 / 6.71 |
| Screened Poisson | 311.68 / 216.54 | 99.01 / 91.71 | 18.85 / 18.85 |

These are single-machine observations. They exclude guide binding, live arrow propagation,
shell construction, rendering and subsequent phases. Python allocation tracking ran in a
separate repetition. Native library allocations can fall outside that measurement.
A cancellation requested at entry to SciPy's [direct sparse solve](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.spsolve.html)
on the same sheet was observed after 44–66 ms across seven runs, median 50.5 ms.
The test set the job's cancellation event immediately before calling the real solver
and measured until the evaluator raised. An in-progress factorization still finishes.
No cancelled field was cached or returned.

## Reproduce locally

Use the application environment with its native runtime and set `PYTHONPATH` to the
checkout's `src`. The original run used Python 3.12, one OpenBLAS thread and the
packaged 0.6.2 DLL. Run the script alone for the strip. To include the five saved
`shape_FMA*.npz` inputs, pass their directory and a writable output path.

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
$env:OPENBLAS_NUM_THREADS = 1
python docs/research/vcp_rest_inflation/check_release.py build/mesh-vcp-footprint build/heights.npz
```

Each footprint row prints the first call, repeat median, traced peak and side A peak in
millimetres. The next line prints the six crossing counts in the order above. To compare
against the initial implementation, rerun the same script with `PYTHONPATH` pointing to
the archived `bd657e85` source tree. Use distinct output names and compare all matching
keys with `numpy.testing.assert_array_equal`. Keep input meshes and result arrays local.
