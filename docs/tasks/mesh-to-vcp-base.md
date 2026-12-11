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

Open decisions: fit only or fit plus captured remainder; where the command lives (a main-window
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
- Fiber direction and the shape fit are not probed.
