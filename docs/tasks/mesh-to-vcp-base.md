# Turning a mesh into a VCP base on the guide

**Proposal and probe · 11 December 2026.** A graph SCP can be made from any mesh. This records
how a muscle mesh could become a guided VCP the same way, and a footprint extractor qualified
on five BodyParts3D muscles and through the shipped guide paint commands. No production code
changed. [Guided VCP requirements](guiding-surface-vcps.md) ·
[Guided VCP architecture](guided-vcp-architecture.md)

## Proposal

The conversion keeps requirement 4 of the guided VCP model: the mesh is converted into an
authored point, curve or surface base, not kept as an independent base.

1. **Base surface.** Guide painting already turns closed boundary strokes plus an interior point
   into closed geodesic boundary Fibers, a clipped PATCH Membrane and a Tissue in one commit
   (`guide.paint.preview`, `guide.paint.commit`). From a mesh only the strokes and the interior
   point are new: the footprint extractor below computes them. The result is the same editable
   construction that painting makes, and guide rebuilds recover it by decision 36.
2. **Fiber direction.** The graph editor's mesh skeleton (Prepare and the raw graph) gives the
   muscle's long path, its two ends and any heads as branches. Not yet probed.
3. **Shape.** Measure the mesh's height over each base sample along the guide normal, as an
   entry-to-exit interval so a muscle wrapping a bone is measured correctly.
   - *Fit:* set inflation amount, the four profile stations and the tapers by least squares.
     Fully editable; coarse.
   - *Captured remainder:* store each base vertex's remaining offset in the tissue's local frame
     as an embedded asset; evaluation adds it to the fitted inflation. This mirrors the graph SCP,
     whose asset holds what is not edited in place. It needs a new tissue input.
   - Not recommended: attaching the mesh itself to the guide with the attachment capture. It is
     faithful and fast but is not a tissue: no inflation editing, stacking or mirroring.

Open decisions: fit only or fit plus captured remainder (the shape probe below recommends fit plus
a 5 mm remainder); where the command lives (a main-window
**New VCP from mesh…** next to **New SCP from mesh…** is the natural place); which guide layer
a muscle uses (the layer directly beneath it; deep muscles are converted first because each upper
layer's guide is built from accepted muscles below it).

## Footprint extractor

**Contract.** For a closed manifold guide layer (every accepted guide passes this audit) and any
triangle mesh:

| Property | How it holds |
| --- | --- |
| Every boundary loop is a simple closed curve and loops never cross | By construction: the boundary is the zero set of a piecewise-linear field on a manifold mesh. |
| Every muscle sample within reach lies inside the footprint | By construction: every guide triangle that receives a projected sample is forced inside. Measured: 0 uncovered on every case. |
| The footprint has the muscle's own connectivity | Regions that the muscle joins are bridged along the shortest guide path. A mesh in several pieces may give several regions, reported. |
| No hole smaller than the hole limit | Small enclosed holes are filled and counted. |
| Repeatable | Fixed sampling gives an identical result; changing the sample set moves 0.5–1.2% of the area. |
| Nothing is dropped silently | The share of the mesh beyond reach, bridges, filled holes, regions and loops are reported. |

**Method.**

1. Sample the mesh surface (0.5 mm spacing) and send each sample to its **closest point** on the
   guide. A closest point always exists, whether the sample is outside or inside the guide.
2. Measure distance **along the guide surface** (multi-source shortest paths on the guide's edge
   graph, seeded at the projected points). Distance through space would let a footprint on one face
   of a thin bone leak onto the opposite face.
3. **Close** the region: grow it by the closing width ρ (3 mm), then shrink it by ρ − 0.5 mm, both
   measured along the surface. Gaps narrower than 2ρ between neighbouring samples or slips fill;
   the result never shrinks below the samples.
4. **Bridge** regions that the muscle itself connects: where adjacent mesh vertices project into
   different regions, add the shortest guide path between their projections and repeat steps 2–3.
5. **Fill** enclosed holes smaller than the hole limit (100 mm²).
6. Extract the zero set as loops, simplify each to landmarks (Douglas–Peucker, 1 mm), and choose
   the interior point at the deepest projected sample. Pass these to the guide paint preview.

The probe refines the local guide to about 0.5 mm edges so the piecewise-linear field resolves
the boundary. A production version would do steps 1–5 in native code and refine only near the
boundary.

## Evidence

Guide-0 of the mirror-fixed anatomical skeleton and the five right-sided BodyParts3D working
meshes from the structural lab's MATTopo run (`bodyparts3d-muscle-mattopo-20261210`), with the
lab's own tip targets from the earlier graph experiment. ρ = 3 mm, reach 50 mm, two sample seeds.

| Muscle | Inside Guide-0 by winding number | Footprint area | Regions / loops | Uncovered samples | Tips inside | Bridges / holes filled | Landmarks at 1 mm | Area moved between seeds |
| --- | ---: | ---: | --- | ---: | --- | --- | ---: | ---: |
| Sartorius | 5% | 11,129 mm² | 1 / 1 | 0 | 2 of 2 | 0 / 0 | 80 | 0.59% |
| Serratus anterior | 90% | 26,835 mm² | 1 / 1 | 0 | 9 of 9 | 1 / 3 | 195 | 0.48% |
| Extensor digitorum longus | 49% | 7,309 mm² | 1 / 1 | 0 | 4 of 4 | 1 / 0 | 99 | 0.97% |
| Flexor digitorum profundus | 60% | 7,667 mm² | 1 / 1 | 0 | 4 of 4 | 3 / 1 | 133 | 1.24% |
| Extensor digitorum | 16% | 6,711 mm² | 1 / 1 | 0 | 4 of 4 | 0 / 0 | 80 | 1.03% |

- Both seeds gave one region and one loop on every muscle.
- Without closing, the sartorius split into 7 regions and 211 loops. Without bridging, the
  serratus rib-2 slip, the foot extensor's 0.09% piece and three deep-flexor pieces stayed
  separate, 10–18 mm away on the same guide surface. Without hole filling, the serratus had 3–4
  loops depending on the seed: holes of 23–68 mm².
- **Compared with the lab's outward rays:** the guide's hull across bone gaps encloses most of the
  serratus and half or more of the foot extensor and the deep finger flexor, which outward rays
  cannot reach. The
  lab's rays lost serratus ribs 1–4 and gave the deep flexor 17 patches (173 with inward rays
  allowed); the closest-point extractor reaches all nine ribs with one region.
- **Through the app** (0.5.2 7-bone fixture, sartorius in the same atlas frame): the extractor
  reported 81.5% of the muscle beyond reach (the fixture has no femur) and one region on the hip.
  Its 56 landmarks went through `guide.paint.preview` (ready in 0.2 s) and `guide.paint.commit`,
  creating the tissue with its base published. Patch area 1,395 mm² against the extracted
  1,385 mm². The patch boundary lies within 0.8 mm of the extracted loop; the loop lies within
  2.5 mm (95th percentile) and 3.3 mm of the patch's boundary vertices, mostly from simplifying to
  landmarks.

**Visual check** (`build/mesh-vcp-footprint/shots`, two views per muscle). The lab's rays split the
deep flexor into 16 patches, the extensor digitorum into 6 and the foot extensor into 4; the new
footprints keep each muscle's tendons as fingers of one region. The sartorius footprints agree.
The serratus images show a limit the numbers did not: the deep part of the muscle runs between the
scapula and the ribs, inside the guide, where the hull has no surface. Its footprint therefore
includes the hull over the back of the scapula — the nearest guide surface, but not the muscle's
anatomical base. Its rib side keeps all nine slips as teeth.

Probe: `build/mesh-vcp-footprint/footprint_probe.py`, `test_footprint_app.py` and `render.py`
(local; the BodyParts3D meshes stay out of Git).

## Shape probe

**Question.** Over each extracted footprint, can Section Profile inflation reproduce the muscle
(fit only), and how much does a stored remainder add (fit plus remainder)?

**Method.**
1. Refine the footprint region of Guide-0 to about 1.3 mm edges.
2. On each line along the guide normal (smoothed over 4 mm, outward positive), find the muscle's
   first and last inside offsets, `lo` and `hi`, by winding number at 0.5 mm steps up to ±50 mm.
3. A tissue part inflates side a outward and side b inward from its base, so it covers `[-b, a]`.
   The closest it can come to the muscle is `a = max(hi, 0)` and `b = max(-lo, 0)`. Anything
   between the base and the muscle is **overfill**: no setting can remove it.
4. Fit each side's nine Section Profile settings (four depths, four peaks, roundness) by weighted
   least squares. The profile is a port of the native `section_profile` formula, on a probe chart:
   `u` runs along the footprint by surface distance between its ends, and `v` runs across it,
   harmonic between the two side arcs.
5. Store the remainder of each side as one averaged value per cell, at 10, 5 or 2 mm cells. Read
   it back at every vertex by interpolating the four nearest cells, so no vertex reads its own
   value.
6. Errors are the larger of the two sides' surface errors, area weighted, measured against the
   best two-sided tissue. Overfill is reported separately.

| Muscle | Thickness p95 | Base touches / floats above / inside | Gap median / p95 | Overfill | Fit only, p95 | Fit + remainder p95 at 10 / 5 / 2 mm |
|---|---:|---|---|---:|---:|---|
| Sartorius | 8.5 mm | 2% / 97% / 0% | 29 / 38 mm | 471% | 6.9 mm | 10.3 / 9.6 / 8.6 mm |
| Serratus | 14.0 mm | 18% / 0% / 80% | 8 / 33 mm | 169% | 33.1 mm | 6.6 / 6.0 / 3.6 mm |
| Extensor digitorum longus | 13.0 mm | 53% / 19% / 14% | 0.5 / 5 mm | 15% | 4.5 mm | 2.9 / 2.5 / 1.8 mm |
| Flexor digitorum profundus | 19.5 mm | 67% / 10% / 15% | 0 / 5 mm | 8% | 4.9 mm | 3.3 / 2.9 / 1.9 mm |
| Extensor digitorum | 10.5 mm | 30% / 63% / 0% | 5 / 13 mm | 97% | 3.0 mm | 3.7 / 4.1 / 3.4 mm |

The remainder holds about 400, 1,150 and 5,000 values per muscle at 10, 5 and 2 mm (both sides).

**Findings.**
- **Placement decides first.** Inflation grows from the base, so a muscle that does not touch its
  base gets the gap filled. Only the two muscles that lie on Guide-0 can be represented from it:
  the extensor digitorum longus and the flexor digitorum profundus, with 8–15% overfill. The
  sartorius lies on the thigh muscles 29 mm above the bone guide. The extensor digitorum lies on
  the deep forearm extensors. The serratus lies inside the guide. For these three the overfill is
  97–471% and no fit or remainder helps.
  For the sartorius and the extensor digitorum the remainder even makes p95 worse. The best
  tissue height jumps from 0 to the gap plus the thickness at the muscle's edge, and the
  interpolation smears that cliff.
- **Fit only is coarse.** On the two well-placed muscles, two sides of nine settings leave a p95
  error of 4.5–4.9 mm, 25–34% of the thickness. The error gathers where the tendons split and on
  the belly's peak. Many fitted settings sit at their bounds (peaks 0.02 or 0.98, roundness 0.1),
  so the single tent across the width limits the fit; a branched footprint shares one profile
  across all its tendons.
- **The remainder roughly halves the error.** A 5 mm remainder brings p95 to 2.5–2.9 mm; 2 mm brings
  it to 1.8–1.9 mm. It stays near 2 mm because a height along the base normal cannot follow an
  overhanging edge or a tendon narrower than the cell.
- **Recommendation.** Fit plus remainder, at 5 mm, for a muscle that touches its base layer. The
  remainder is added on top of the fitted settings, so editing a depth or a peak still changes the
  shape as an offset from the captured one. Convert deep muscles first and extract each footprint
  on the cumulative guide layer that includes the muscles beneath it. Report the gap and the
  overfill, and refuse a base whose overfill exceeds a set limit (25% would separate these five).
- **New data.** The remainder is a per-side height field over the tissue chart, in length units.
  A TissueField holds 0..1 weights, so the remainder needs a new tissue input (proposal step 3).

Probe: `build/mesh-vcp-footprint/shape_probe.py` and `render_shape.py`; maps in
`build/mesh-vcp-footprint/shots/shape-*.png`.

## Limits

- The Python probe took 8–43 s per muscle because it refines the whole cropped guide to 0.5 mm.
  Native timing is unmeasured.
- Surface distance uses the guide's edge graph, which overestimates true geodesic distance by
  several percent; this widens the closing slightly.
- The closing width and hole limit are tuning values. Gaps between separate slips wider than 2ρ
  stay as holes or separate regions unless the muscle joins them.
- The footprint lands on the nearest guide surface, which is the muscle's base only when the muscle
  lies on that surface. When most of the mesh is inside the guide (the serratus is 90% inside
  Guide-0), the share inside must be reported as a warning; a correct base needs a guide that has a
  surface where the muscle lies, such as a separate layer between scapula and ribs.
- A muscle lying on other muscles projects onto the bone guide unless a muscle guide layer exists
  beneath it; the sartorius here lies a median 28 mm above Guide-0.
- The paint path was exercised with one loop. A footprint that circles a bone (two loops) and the
  tissue's later stages after commit were not checked.
- Fiber direction is not probed.
- The shape probe's chart stands in for the app's tissue grid, and its remainder is interpolated in
  3D cells; a production remainder lives on the tissue grid. Heights are quantized at 0.5 mm along
  smoothed guide normals. A layered base was not tested, because the fixture has no tissues for the
  muscles beneath the sartorius or the extensor digitorum.
