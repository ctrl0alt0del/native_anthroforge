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
| Every muscle sample within reach is covered | By construction: every guide triangle that receives a projected sample is forced inside, except a region handed back (step 6), whose samples lie at most τ = 5 mm farther from the kept footprint than from their own projection. Measured: at most 2.7 mm. |
| No area without muscle above it, so branches stay apart | Closing and hole filling add only guide area where the line along the guide normal meets the muscle (pinholes excepted). Nothing joins two tendons or slips across bare guide. |
| No pinhole | Holes smaller than the closing disc (πρ², 28 mm²) fill; holes up to 100 mm² fill when at least half their area has muscle above it. |
| Repeatable | Fixed sampling gives an identical result; changing the sample set moves 0.5–1.3% of the area. |
| Nothing is dropped silently | The share of the mesh beyond reach, regions handed back with their largest extra distance, filled holes, regions and loops are reported. A part that the muscle joins only through bare guide stays a separate region. |

**Method.**

1. Sample the mesh surface (0.5 mm spacing) and send each sample to its **closest point** on the
   guide. A closest point always exists, whether the sample is outside or inside the guide.
2. Measure distance **along the guide surface** (multi-source shortest paths on the guide's edge
   graph, seeded at the projected points). Distance through space would let a footprint on one face
   of a thin bone leak onto the opposite face.
3. **Close** the region: grow it by the closing width ρ (3 mm), then shrink it by ρ − 0.5 mm, both
   measured along the surface. This fills the gaps between neighbouring samples; the result never
   shrinks below the samples.
4. **Gate** what the closing added: keep a guide triangle only if it holds a projected sample or if
   the line along its normal, within the muscle's reach on either side, meets the muscle. The V
   between two tendons where they split has no muscle above it, so it stays open.
5. **Fill** pinholes smaller than πρ², and holes up to 100 mm² when at least half their area has
   muscle above it.
6. **Hand back** a region when every one of its samples lies at most τ = 5 mm farther from the
   rest of the footprint than from its own projection. Such samples sit where two guide surfaces
   are almost equidistant, so their closest point jumped to the other surface. A region that fails
   this test is a separate attachment and stays.
7. Extract the zero set as loops, simplify each to landmarks (Douglas–Peucker, 1 mm), and choose
   the interior point at the deepest projected sample. Pass these to the guide paint preview.

The probe refines the local guide to about 0.5 mm edges so the piecewise-linear field resolves
the boundary. A production version would do steps 1–6 in native code and refine only near the
boundary.

**Rejected: bridging, ungated closing and ungated hole filling.** The first version joined
regions the muscle connects along the shortest guide path, and it closed and filled holes
without the muscle-above test.
- Its 3 mm closing webbed the V between tendons where they split: 453 mm² on the foot extensor.
- A bridge in the deep finger flexor crossed the palm from one tendon to the next, and the
  84 mm² hole it enclosed was then filled.
- The visual review rejected both.
- Every piece the bridges joined turned out to be a near-tie that step 6 hands back. With the
  gate, a bridge restricted to guide area with muscle above it found no route on any of the
  five muscles, so the step was removed.

## Evidence

Guide-0 of the mirror-fixed anatomical skeleton and the five right-sided BodyParts3D working
meshes from the structural lab's MATTopo run (`bodyparts3d-muscle-mattopo-20261210`), with the
lab's own tip targets from the earlier graph experiment. ρ = 3 mm, reach 50 mm, two sample seeds.

| Muscle | Inside Guide-0 by winding number | Footprint area | Regions / loops | Uncovered samples | Handed back: regions, samples, largest extra distance | Tips inside | Holes filled | Landmarks at 1 mm | Area moved between seeds |
| --- | ---: | ---: | --- | ---: | --- | --- | ---: | ---: | ---: |
| Sartorius | 5% | 11,127 mm² | 1 / 1 | 0 | none | 2 of 2 | 1 | 80 | 0.64% |
| Serratus anterior | 90% | 26,685 mm² | 2 / 2 | 0 | none | 9 of 9 | 12 | 193 | 0.48% |
| Extensor digitorum longus | 49% | 7,140 mm² | 1 / 1 | 0 | 1, 64, 2.7 mm | 4 of 4 | 3 | 91 | 1.17% |
| Flexor digitorum profundus | 60% | 7,351 mm² | 1 / 1 | 0 | 4, 204, 1.0 mm | 4 of 4 | 2 | 100 | 1.26% |
| Extensor digitorum | 16% | 6,630 mm² | 1 / 1 | 0 | none | 4 of 4 | 0 | 80 | 1.24% |

- Both seeds gave the same regions and loops on every muscle. Every filled hole was a pinhole
  (0.2–7 mm²) opened by the gate.
- The serratus keeps a 582 mm² slip on its own rib near ribs 1–2, 16 mm from the main region. Its
  link to the rest of the muscle runs inside the guide, so nothing joins them. The main region holds
  all nine rib tips.
- The handed-back regions were 3–46 mm² pieces 1–18 mm away on the guide surface. Their samples lay
  at most 2.7 mm farther from the main region than from the piece, so they sat on near-ties.
- Without closing, the sartorius split into 7 regions and 211 loops.
- **Compared with the lab's outward rays:** the guide's hull across bone gaps encloses most of the
  serratus and half or more of the foot extensor and the deep finger flexor, which outward rays
  cannot reach. The
  lab's rays lost serratus ribs 1–4 and gave the deep flexor 17 patches (173 with inward rays
  allowed); the closest-point extractor reaches all nine rib tips in its main region.
- **Through the app** (0.5.2 7-bone fixture, sartorius in the same atlas frame): the extractor
  reported 81.5% of the muscle beyond reach (the fixture has no femur) and one region on the hip.
  Its 56 landmarks went through `guide.paint.preview` (ready in 0.2 s) and `guide.paint.commit`,
  creating the tissue with its base published. Patch area 1,395 mm² against the extracted
  1,385 mm². The patch boundary lies within 0.8 mm of the extracted loop; the loop lies within
  2.5 mm (95th percentile) and 3.3 mm of the patch's boundary vertices, mostly from simplifying to
  landmarks. This run used the rejected first version. The sartorius has no branches, and on
  Guide-0 its footprint changed by 2 mm², but the app run was not repeated.

**Visual check** (`build/mesh-vcp-footprint/shots`). The lab's rays split the deep flexor into
16 patches, the extensor digitorum into 6 and the foot extensor into 4. The new footprints
(`gated-*.png`) keep each muscle in one region, with every tendon separate from where it splits to
its tip. The sartorius footprints agree. The serratus images show a limit the numbers did not:
the deep part of the muscle runs between the scapula and the ribs, inside the guide, where the hull
has no surface. Its footprint therefore includes the hull over the back of the scapula. That is the
nearest guide surface, but not the muscle's anatomical base. Its rib side keeps the slips as teeth.

Probe: `build/mesh-vcp-footprint/footprint_probe.py` (sampling, distances, closing, loops),
`branch_probe.py` (gate, holes, hand-back), `gated_run.py`, `test_footprint_app.py`, `render.py`
and `gated_draw.py` (local; the BodyParts3D meshes stay out of Git).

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
| Sartorius | 8.5 mm | 2% / 97% / 0% | 29 / 38 mm | 470% | 6.9 mm | 10.3 / 9.5 / 8.7 mm |
| Serratus | 14.0 mm | 18% / 0% / 80% | 8 / 33 mm | 168% | 33.9 mm | 5.8 / 4.9 / 3.2 mm |
| Extensor digitorum longus | 13.0 mm | 56% / 20% / 15% | 0.5 / 5 mm | 15% | 4.5 mm | 2.9 / 2.4 / 1.8 mm |
| Flexor digitorum profundus | 19.5 mm | 70% / 10% / 15% | 0 / 5 mm | 8% | 5.0 mm | 2.9 / 2.5 / 1.8 mm |
| Extensor digitorum | 10.5 mm | 30% / 65% / 0% | 5 / 13 mm | 97% | 3.4 mm | 3.8 / 4.2 / 3.5 mm |

The remainder holds about 400, 1,100–1,200 and 5,000 values per muscle at 10, 5 and 2 mm (both
sides). These numbers are on the final footprints, without webs between tendons. Run on the first
version's footprints, the p95 results differed by at most 0.4 mm on the two muscles that lie on the
guide, and by up to 1.2 mm on the serratus. The share of the footprint with
no muscle above it fell from 14.4% to 9.8% on the foot extensor and from 8.7% to 5.6% on the deep
finger flexor.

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
  error of 4.5–5.0 mm, 26–35% of the thickness. The error gathers where the tendons split and on
  the belly's peak. Many fitted settings sit at their bounds (peaks 0.02 or 0.98, roundness 0.1),
  so the single tent across the width limits the fit; a branched footprint shares one profile
  across all its tendons.
- **The remainder roughly halves the error.** A 5 mm remainder brings p95 to 2.4–2.5 mm; 2 mm brings
  it to 1.8 mm. It stays near 2 mm because a height along the base normal cannot follow an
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

- The Python probe took 8–43 s per muscle because it refines the whole cropped guide to 0.5 mm;
  its time with the muscle-above test and native timing are unmeasured.
- Surface distance uses the guide's edge graph, which overestimates true geodesic distance by
  several percent; this widens the closing slightly.
- The closing width, the hand-back distance τ and the hole limits are tuning values.
- The muscle-above test casts one straight line per guide triangle. Where it slips past a thin
  muscle edge it opens pinholes, which step 5 fills. It may also trim a tendon lying obliquely to
  the guide; that was not seen on these five muscles.
- A footprint with several regions, such as the serratus's separate slip, cannot go through the
  one-patch paint path as one tissue. One tissue per region, or refusing the conversion, is an open
  decision.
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
