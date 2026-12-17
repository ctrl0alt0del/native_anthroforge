# What the five saved footprints can tell us

[Research overview](README.md) · [Calculation](probe.py) · [All 130 results](scores.csv)

**Question.** Once the footprint and sampling direction are fixed, how much can we learn from
a scalar thickness law? There are two separate measurements. First, estimate how much empty space
a shell attached to the guide would have to cover to reach every observed interval. Then ignore
that placement problem and test the ability to interpolate occupied length. An inaccurate placement
can coexist with an excellent thickness prediction.

This is an exploratory reanalysis of local measurements, completed 16 December 2026. No geometry
was downloaded, reconstructed or published. Nothing here times the app, reproduces its exact
Membrane meshes, establishes anatomical accuracy, or sets a product threshold.

## 1. Where the guide is a poor backing

The existing mesh-to-VCP probe sampled along smoothed guide normals, in 0.5 mm steps from −50 to
+50 mm. It used a winding-number occupancy test. For each vertex it saved first and last occupied
sample centres (`lo`, `hi`), total occupied length `t`, positions, triangles and a provisional
longitudinal coordinate `u` derived from distance to the end sets. Only its retained largest
connected patch is present here. Each vertex receives a third of its incident triangle areas.

Treat an occupied sample as a cell extending 0.25 mm to either side. If the two sides must contain
the guide at zero and cover every occupied cell, they include at least the following empty lengths.

- Empty bridge to the guide, `g = max(0, lo − 0.25, −hi − 0.25)`.
- Empty space inside the observed span, `v = hi − lo + 0.5 − t`. A positive value indicates gaps
  in the sampled occupancy. It does not tell us their locations or whether sampling caused them.

Both are zero on a miss. Columns touching either end of the search window are censored. The first
three percentages below use all base area and can overlap. The final two divide area-weighted
excess length by area-weighted occupied length, excluding censored columns. A value over 100%
means more extra material than observed material under this column approximation.

| Saved footprint | Miss, % | Censored, % | Split, % | Bridge excess, % | Internal void excess, % |
|---|---:|---:|---:|---:|---:|
| Sartorius | 1.26 | 0 | 0.015 | **475.48** | 0.001 |
| Serratus anterior | 1.53 | 2.31 | 0.690 | **167.87** | 0.231 |
| Extensor digitorum longus | 9.79 | 0 | 0.619 | 21.80 | 0.135 |
| Flexor digitorum profundus | 5.58 | 0 | 0.825 | 12.55 | 0.170 |
| Extensor digitorum | 4.74 | 0 | 0.065 | **103.54** | 0.023 |

The earlier project note reported approximately 470%, 168%, 15%, 8% and 97% overfill. It
compared a span of sample centres to the sum of whole cells and included window-edge hits. Here
the same half-cell convention is used on both interfaces, gap and void are separated, and
censored hits are excluded from the ratios. Differences matter most on thin tissue. These
percentages are **column proxies**, not measured errors of closed volumes. Curvature, overlapping
columns, off-footprint geometry, sampling phase, open meshes, ambiguous winding and subdivisions
below the step size can all affect the interpretation. A miss can be a projection failure.

The earlier inspection located sartorius above the bone guide, extensor digitorum above deeper
forearm tissue and part of serratus behind a guide spanning the scapula and ribs. Review support
order and anatomical side there first. Permitting a varying offset might encode a gap but cannot
make the far side of a bone the right support. The modest aggregate void ratios also cannot
authorize joining a pair of tendons. Count and inspect disconnected sections locally.

## 2. Thickness interpolation with spatial holdouts

**Target** is the occupied length `t` in mm, including zero on a miss, excluding split and
censored samples. The same coverage mask is applied to every candidate. Absolute position, side
split and overhang are deliberately absent. This is a more limited task than fitting two surfaces.
The previous study fitted the two outer heights of the closest attached shell, including gaps,
using a longitudinal and transverse chart. Its p95 values and these have different targets.

Each run partitions the footprint into occupied 3D cubes with an origin at the componentwise
minimum. A seeded shuffle assigns whole cubes to five folds. Fit on four folds and predict the
fifth, rotating until every scored sample has one out-of-fold prediction. Cubes have 6 mm or
12 mm sides. Geometry and `u` are available throughout. No target from a held-out cube participates
in its fit. Adjacent cubes can share a fold or a common border. This tests local interpolation
on a known footprint, with no spatial buffer and no independent subject. The models were explored
on these cases, so they remain development data.

All candidates use nonnegative least squares weighted by vertex area, minimizing squared error.
The four or eight amplitudes multiply the piecewise-linear basis at equally spaced stations
including both ends. The comparison uses a single total thickness, no minimum and no side-specific
smoothing. Symbols below use millimetres, lumped area matrix `M` and positive semidefinite linear
triangle stiffness `K`.

| CSV family | Cross-footprint multiplier and degrees of freedom |
|---|---|
| `global-1`, `global-4` | `w = x²(3−2x)`, with edge-graph distance to all boundaries divided by its maximum. One amplitude or four amplitudes. These approximate the power-one baseline. |
| `quarter-4`, `fit-4`, `fit-8` | `w^p`. Fixed p = 0.25 or select p separately on each training split by training error over 0.1, 0.15, 0.2, 0.25, 1/3, 0.5, 0.75, 1 and 1.5. The power control already exists. Eight stations would be new. |
| `flat-4` | Constant multiplier one, leaving a full rim. Useful control for layers. |
| `torsion` | Square root of the solution to `K q = M 1` with zero boundary. The amplitude absorbs scaling. A curved-surface adaptation of [Baran and Lehtinen](https://alecjacobson.com/weblog/media/notes-on-inflating-curves-2009-baran.pdf). |
| `screen-1/3/6` | Square root of `(M + ℓ² K) q = M 1` with zero boundary and ℓ equal to 1, 3 or 6 mm. Limits influence of distant boundaries. All PDE candidates have four amplitudes. |
| `+field` | After fitting, solve `(W + 3² K) r = W (t − prediction)` with training area matrix W, zero elsewhere, then clamp predicted thickness plus r at zero. This residual has a free rim. It can alter edge heights, uses dense training data and is different from today's paint or a tiny editable parameter set. |

The reference and the chart came from a previous mesh study. Current Direct Membrane arrows use
different progress, normals and topology. **No row is a measured result of the shipped evaluator.**

### Results

Area-weighted mean absolute error in mm on 12 mm blocks. Columns labelled “field” use much
more local information.

| Footprint | Global 4 | p = ¼ | Fitted p, 4 | Fitted p, 8 | √Poisson | Screen 3 | Fitted 4 + field | Screen 3 + field |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sartorius | 2.49 | 1.42 | 1.33 | 1.14 | 1.44 | 1.31 | 0.76 | 0.73 |
| Serratus anterior | 4.19 | 2.78 | 2.59 | 2.47 | 2.93 | 2.52 | 1.15 | 1.15 |
| Extensor digitorum longus | 1.91 | 1.30 | 1.24 | 1.02 | 1.26 | 1.41 | 0.92 | 1.09 |
| Flexor digitorum profundus | 2.85 | 1.49 | 1.39 | 1.23 | 1.56 | 2.03 | 0.95 | 1.28 |
| Extensor digitorum | 2.08 | 0.85 | 0.84 | 0.76 | 0.81 | 0.84 | 0.70 | 0.70 |

Area-weighted 95th percentile absolute thickness error in mm. Each pair gives **6 mm / 12 mm**
block results. Small rank differences well below one sampling step deserve little weight.

| Footprint | Global 4 | Fitted p, 4 | Fitted p, 8 | Fitted 4 + field |
|---|---:|---:|---:|---:|
| Sartorius | 5.39 / 5.37 | 3.19 / 3.25 | 3.00 / 3.01 | 1.85 / 2.07 |
| Serratus anterior | 11.55 / 11.61 | 7.47 / 7.48 | 7.06 / 7.16 | 2.98 / 3.53 |
| Extensor digitorum longus | 5.26 / 5.22 | 3.73 / 3.99 | 2.91 / 2.93 | 2.25 / 2.99 |
| Flexor digitorum profundus | 7.64 / 7.88 | 3.56 / 3.74 | 3.48 / 3.68 | 2.34 / 2.67 |
| Extensor digitorum | 5.50 / 5.56 | 2.31 / 2.33 | 2.04 / 2.06 | 1.68 / 1.93 |

- Changing the power is the first low-cost control to test. Four fitted stations beat four
  power-one stations in mean absolute error on every case at both scales. More stations help
  unevenly. The deep flexor's 12 mm p95 barely moves from 3.74 to 3.68 mm.
- A low signed total bias can hide a wrong shape. Serratus with a full rim on 12 mm blocks has
  only +0.30% aggregate column bias but 7.10 mm p95. The proxy bias in the CSV is
  `100 Σ mᵢ(predᵢ − tᵢ) / Σ mᵢtᵢ` over scored samples.
- The Poisson family offers plausible rim geometry, with no uniform accuracy advantage over
  fitting p. Test it when a local edge width or an outline-only rounded shape matters.
- Local information helps, especially where layers or branches differ. Repeat with equal control
  budgets, explicit edge conditions and qualified backing before attributing the gain to a solver.
  The 3 mm diffusion length was chosen for this comparison. Its optimal value is unknown.

## 3. Can the four planned models use these footprints?

On 17 December, the [feasibility script](readiness.py) checked the four
[first release calculations](../../architecture_vcp_inflation.md) on the common
160 × 52 mm strip and tested their input requirements on the five stored surfaces.
This checks numerical behaviour and the availability of sections. It measures
neither anatomical accuracy nor the performance of the production evaluator.

For each surface we cut the triangulation at u = 0.05, 0.10, …, 0.95. Each crossed
triangle connects two crossed edges. A candidate section must form a single connected
open chain with two rim endpoints. The test uses [connected components](https://docs.scipy.org/doc/scipy-1.15.3/reference/generated/scipy.sparse.csgraph.connected_components.html)
and rejects a sample level through a vertex. None of these 95 levels hit a tie.
The provisional progress comes from the saved probes. The actual arrow field needs
its own test. A passing section still needs consistent orientation and a valid width.

| Footprint | Single open chains out of 19 | Edge Band max | Beta max | Screened Poisson max |
|---|---:|---:|---:|---:|
| Sartorius | 19 | 1.0000 | 1.0000 | 0.7275 |
| Serratus anterior | 6 | 1.0000 | 1.0000 | 0.9942 |
| Extensor digitorum longus | 15 | 0.9949 | 0.9789 | 0.5827 |
| Flexor digitorum profundus | 13 | 1.0000 | 1.0000 | 0.7979 |
| Extensor digitorum | 13 | 1.0000 | 0.9702 | 0.6353 |

The maxima are dimensionless factors before user edits. Use a 10 mm edge width and
power 1, Beta peak 0.34 and concentration 4, and a 9 mm screen with power 0.5.
No observed maximum was rescaled to 1. The relative interior residual of the
screened solve was below 10⁻⁹ in all five cases. The strip checks cover a simple
cut, a deliberately split cut, unit scaling, reversing Beta and mirroring the
Superellipse apex. The parameter choices are diagnostic examples.

**29 of 95 cuts failed the chain requirement.** Counting crossed boundary edges
independently gave the same totals. One serratus level crossed 18 boundary edges.
Longitudinal progress alone cannot identify the correct pair. A sleeve-like region
can support the superelliptic calculation. A divided section needs an unambiguous
branch assignment or a visible explanation. No Superellipse result was imputed
for the saved samples. These tests cannot decide model eligibility across an entire
surface from 19 levels or establish native mesh correspondence.

## Reproduction

The local inputs are the existing `shape_FMA*.npz` measurements in
`build/mesh-vcp-footprint` from the main project directory. The local `shape_probe.py`
generated them. They are intentionally outside Git. Pass the original directory to the
[offline script](probe.py) from the research worktree root. The run used Windows, Python 3.10,
NumPy 1.26.4 and SciPy 1.15.3. The script prints the input SHA-256 and metrics. The
[CSV](scores.csv) records all combinations to three decimal places.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
python docs/research/vcp_rest_inflation/probe.py E:/development/anthroforge/build/mesh-vcp-footprint
python docs/research/vcp_rest_inflation/readiness.py E:/development/anthroforge/build/mesh-vcp-footprint
```

```text
Sartorius dc6edfa20b5becc9df51fbcdc45337cd5b73b19fde8ceb52a996cb3d82fed99e
Serratus anterior a5873b8b3cdaf611fca5a7c539c9b405740372726e2b9b9e8d0671a5782a95bd
Extensor digitorum longus 03d9cdb0b781572f87106c0a579aea7b6b1b42ed818f266a88a6c07f39bac7c9
Flexor digitorum profundus 44eba0e937716c49c2704aa8b9ca16b0278ae3f58e13a7ef2be1f9002e8985b6
Extensor digitorum 3ffcc9545ac08df9478e0aa9dc2ef6cc0e5a9545a1c61f191cc263982eb02491
```

The additional eligibility check used the project environment with Python 3.12,
NumPy 1.26.4 and SciPy 1.15.3. Keep both scripts in the same directory.
The calculation uses [SciPy shortest paths](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.csgraph.dijkstra.html),
[nonnegative least squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.nnls.html)
and [sparse direct solves](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.spsolve.html).
No application dependency is added. A significant negative Poisson result is an error in
this analysis. Production code would also need to check conditioning, degenerate regions,
positive support and mesh convergence.
