# Inflation falloff and the connection to the guide

**Keep two boundaries distinct.** The muscle rim controls the thickness
profile. At the outer limit of the region affected on the guide, its total
displacement must meet the unchanged guide. A transition band outside the
muscle footprint can provide that return. These measurements support the
distinction and leave safe one-pass evaluation unresolved.

## Why zero height cannot guarantee a join

At a matched material sample the outer panel is C = A + Δ + H d, with
Δ = B − A and unit inflation direction d. For a direct patch replacement
with a stationary surrounding guide we need C = A at its shared boundary.
That requires Δ + H d = 0. Setting H = 0 leaves Δ. The two sides also
need compatible edge subdivisions or shared vertices. Equal positions
alone do not guarantee a smooth tangent or rule out distant intersections.

On the G2 acromial deltoid, zero height leaves a median displacement of
11.98 mm between corresponding rim vertices, with 28.34 mm at p95.
The unsigned distance to the nearest incoming guide triangle is 9.25 mm
at median and 25.57 mm at p95. These distances include lateral movement
or penetration and cannot be interpreted as an empty anatomical space.
Five triangles have all three corners on the rim. A literal zero-height
collapse would also make the two panels coincide there.

As a diagnostic we forced the entire movement to vanish inside the
footprint using P = A + smoothstep(x / width) (C − A). Every rim point
matched A exactly. Of [32 open patches](evidence/rim-patches.csv), 11
self-intersected before joining to the rest of the guide. At width 0.3
the G2 deltoid had no self-intersections but 65 face normals turned at
least 90° relative to A. A large rotation alone cannot establish inversion.
This experiment cannot certify a complete replacement.

## Actual guide replay

The two muscle panels close against each other with side triangles. The
application moves existing guide vertices. It spreads material displacement
beyond the supporting guide faces, checks clearance and audits the resulting
guide. The original guide triangles remain connected throughout.

The [G2 replay](rim_guide.py) used the six-batch project in a private session.
The captured checkpoint matched vertex positions and indices exactly.
We recovered supporting guide faces from footprint triangle centers and
verified the footprint samples lie on that support. An experimental tissue
uses the two saved panels and the original A as its material samples.
This tests the native guide path with the experimental geometry supplied
directly. The app did not author that geometry.

All [ten G2 proposals](evidence/rim-guide.csv) failed the initial audit.
All passed after local clearance correction against this muscle and the
86 skeletal sources. None needed a subsequent fold repair. The 0.1 mm
reference moved 406 guide vertices, including 147 outside the vertices
of its supporting faces. Clearance correction adjusted 253 vertices by
up to 9.34 mm. The smoothed 2 mm rim moved 416 vertices including 157
outside support and required up to 7.86 mm of correction.

This clearance operation is independent of the per-vertex inflation
correction field, which stayed off. A connected guide can still cross the
muscle. The pre-clearance failure rules out simply removing the correction
stage for these inputs. It does not establish that every one-pass strategy
must fail. Other muscles, later checkpoints, edits and poses remain untested.

## Inflation only

Use the eight [fixed rim 1× fits](SMOOTHING.md), with unchanged B, projection
rays, presets and depths. Measure x as distance along B's edge graph to the
rim divided by the 95th percentile of positive distances. On the deltoid
this reference distance is 21.70 mm. The 0.1 mm minimum belongs to this
experiment. The 2 mm comparison tests finite thickness without asserting
an anatomical default.

- **Taper** multiplies the signal above 0.1 mm by a clamped cubic
  [smoothstep](https://taichi-glsl.readthedocs.io/en/latest/api/taichi_glsl.scalar.smoothstep.html)
  over 15%, 30% or 50% of the reference distance.
- **Raised** adds 1.9 mm at the rim, fading the addition to zero by 30%.
- **Fair** smooths heights only where 0 < x < width. Use the same
  [squared Hessian energy](https://arxiv.org/abs/1707.04348) and mass
  weighting as the base study. Keep the rim and inner part fixed, and
  enforce the 0.1 mm floor. Test widths of 25% and 50% with smoothing
  lengths of 0.5 and 1 median projected edge. Raised and smoothed combines
  the 2 mm rim with 50% width and one edge of smoothing.

| Trial | Sharp edges across 8 | Near rim | Median shell p95, mm | Deltoid sharp edges | Deltoid volume vs original |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reference | 946 | 763 | 3.34 | 145 | −9.0% |
| Taper 30% | 1,246 | 874 | 3.79 | 245 | −13.5% |
| Raised | 1,018 | 863 | 3.40 | 173 | −7.5% |
| Fair 50%, 0.5 edge | 667 | 485 | 3.45 | 112 | −10.5% |
| Fair 50%, 1 edge | 635 | 442 | 3.68 | 105 | −14.6% |
| Raised and smoothed | 581 | 429 | 3.36 | 97 | −12.6% |

All [80 neutral shells](evidence/rim-shells.csv) had zero detected
self-intersections. Sharp edges have a face turn above 45°. Near-rim
edges touch a triangle containing a rim vertex. Shell p95 uses the worse
of 20,000 sampled distances in each direction against the posed original.

For a conservative candidate, the 50% band and half-edge smoothing reduced
sharp edges and bending on all eight muscles. The shell error increased
on five. Test the volume and shape cost before accepting any smoothing.
The next construction question is whether the outer guide transition can
be prepared once and replayed through changes in amplitude while retaining
clearance. Recheck containment at intermediate amplitudes as well as endpoints.

## Reproduce locally

Use the [base study inputs](SMOOTHING.md#reproduce), the same application
checkout at `9e3ea484`, the matching native library and the original
six-batch T-pose project in `$project`. From the experiment repository run

```powershell
$lab = "tools/experiments/inflation_base"
$root = "build/inflation-base"
$env:ANTHROFORGE_AVBD_RUNTIME = "$PWD/dist/0.6.3/AnthroForge.dist/anthroforge/_runtime/avbd"
python -B "$lab/falloff.py" $root
python -B "$lab/rim_guide.py" $root $project
python -B "$lab/falloff_checks.py" $root
python -B "$lab/rim_view.py" $root
```

Open `build/inflation-base/falloff/compare.html`. The two views cut the
same triangles at the same longitudinal station. The section may miss
violations elsewhere. Keep the viewer and geometry local.

BodyParts3D © The Database Center for Life Science. Derived geometry and
graphics under [CC BY-SA 2.1 Japan](https://creativecommons.org/licenses/by-sa/2.1/jp/).
