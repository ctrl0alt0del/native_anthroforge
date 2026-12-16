# Stylized anatomy from tissue to skin

[Research overview](README.md) · [Inflation and finishing](pipeline.md) · [Illustrated comparisons and interactive section](style-study.html)

**17 December 2026 · visual observations and proposed operations.** The subject is static
character shape. The references show exterior surfaces, at different stages of construction.
They do not reveal how each artist built muscles, distributed soft tissue or shaded the result.
The recipes below describe ways to reproduce the *visible cues* in VCP. They are independent
of sex. A slim body can have graphic planes and a muscular body can have a smooth surface.

## Independent directions of style

| Decision | Examples of the range | Where to make it |
|---|---|---|
| Frame and proportions | Long limbs, small head, wide shoulders, narrow waist, large hands | Skeleton, support geometry and landmarks. |
| Regional mass | Strong upper body, lower-body emphasis, slender forearms, large calves | Footprint, depth and area by region. Include separate superficial volumes. |
| Distribution along a limb | Long gentle taper, short belly, high wedge, staggered paired peaks | Stations, branch allocation and tip bands. |
| Section shape | Round, flattened, asymmetric, square with a soft bevel | Apex position, exponent, edge width and tilt of the face. |
| Grouping | Many visible bellies or one continuous sweep | How locally the envelope follows or spans adjacent forms. |
| Definition | Deep cleft, shallow turn, short accented line, disappearing groove | Skin fit and protected features. Adjust tissue first if the real mass is wrong. |
| Level of detail | Broad graphic masses through to small surface accents | Region and scale dependent filtering. Judge shading separately. |

Blockout establishes the large forms before refinement, consistent with
[Heymann and House](https://smi2020.sciencesconf.org/data/heymann2020.pdf).
A strong style often mixes endpoints within a single character. A full forearm, one sharp
elbow turn and a smooth upper arm can coexist. A single global style slider would couple
choices that the examples vary independently.

## Evidence from the visual comparisons

In the [male](https://www.3dscanstore.com/base-mesh-3d-models-and-textures/male-morphable-stylised-base-mesh)
and [female](https://www.3dscanstore.com/base-mesh-3d-models-and-textures/female-morphable-stylised-base-mesh)
3D Scan Store sets, compare the first two figures of each front lineup, then compare the
backs. The heavier figure is a separate example of coverage and silhouette. It cannot
isolate the underlying tissue composition.

| Projected band | Male slim → athletic, px | Change | Female slim → athletic, px | Change |
|---|---:|---:|---:|---:|
| Shoulder span | 491 → 535 | +9% | 452 → 522 | +15% |
| Waist | 224 → 244 | +9% | 226 → 242 | +7% |
| Upper thigh | 151.25 → 170.75 | +13% | 162.5 → 211 | +30% |
| Calf | 105.5 → 128.5 | +22% | 119.5 → 134.5 | +13% |

**Interpretation.** Within these two designs, calf width relative to waist grows by about
12% in the male pair, and upper thigh relative to waist grows by about 21% in the female
pair. A single common scale cannot reproduce either distribution. The result supports
regional controls. It supplies no universal male or female body ratios. Projected width
cannot determine cross-sectional area, volume, muscle thickness or mass fraction.

**Measurement method.** Use the original front plates at 3840 × 1913 and 4000 × 2160.
In each 1%-high band centred at 22%, 32%, 54% and 73% image height, threshold blue below
220/255 to separate the light background. Measure the outside shoulder span, waist excluding
arms, and the mean of left and right widths for each limb pair. Use the median across rows.
Compute 100 × (athletic/slim − 1) within each plate. The alternate thresholds 201 and 232
changed these gains by less than one percentage point. Camera, pose, band selection and
artist intent still matter. The [visual appendix](style-study.html) shows the bands and
source credits. Its linked render previews require internet access. No model files were
imported, extracted or used to fit a muscle sheet.

### Ten examples and the cue worth retaining

| Source | Observed cue | Possible construction |
|---|---|---|
| [Skinny, Mac ’n’ Cheese](https://www.zbrushcentral.com/t/mac-n-cheese-zbrush-progress/301474) | Long thin arm, noticeable forearm swell and large hand. | Establish proportions. Move the forearm peak toward the elbow and keep one long arc. |
| [Follygon, Stylized Character Base Mesh](https://follygon.gumroad.com/l/pFhwR) | Slender upper body, fuller upper thigh, restrained knee transition. | Give the thigh real width. Blend interior divisions into a smooth surface. |
| [md.anuz, Builder](https://www.zbrushcentral.com/t/builder/406993) | Broad angled chest, strong lower edge, forearm wedges, simplified abdomen. | Create a wide chest face. Preserve the lower turn selectively. |
| [Skillerdose, Stylized character](https://www.zbrushcentral.com/t/stylized-character/408483) | Strength reads through rounded upper arms and thighs, with small ankles. | Keep large bellies and suppress lesser channels. Clothing limits torso interpretation. |
| [龟龟li, male anatomy stages](https://80.lv/articles/detailed-stylized-male-anatomy-study) | Chest and arm silhouette is present before detailed rib and abdominal accents. | Compare levels of visible relief on an unchanged blockout. |
| [Yacine Brinis, Muscular Female Anatomy](https://www.zbrushcentral.com/t/muscular-female-anatomy/439902) | Strong separation within the shoulder, arm and thigh outlines. | Stagger major masses and preserve a few long channels. Test fine striations in shading. |
| [Nick3Dart, Thin Man](https://www.cgtrader.com/3d-models/character/man/stylized-thin-man-anatomy-blockout) | Angular turns persist in very slim limbs. | Combine small depth with rapid local slope changes. |
| [George Zaky, female blockout](https://www.zbrushcentral.com/t/stylized-anatomy-blockouts/457068) | The side separates hip projection from thigh sweep. | Author those peaks independently. Colour divisions label parts and need not become grooves. |
| [George Zaky, Stylized Hero Anatomy](https://blenderartists.org/t/stylized-hero-anatomy/1353677) | Plate-like chest and wedge-like shoulders and forearms. | Give the masses a directional face. Enclose secondary partitions. |
| [HazelTheHobbit, Orc Lady](https://polycount.com/discussion/201922/wip-orc-lady) | The abdomen reads in more divisions than the upper arm. | Use regional masks so torso definition can coexist with smooth arms. |

Posed work informs shape language only. A blockout seam is evidence of how the parts were
grouped, while a finished render also includes lighting, materials, clothing and perspective.
The comparison is a selected design sample. No population or frequency claim follows.

## Region-by-region recipes

Start with a neutral posture. Keep the same camera, support, material and light when changing
one layer. Use normalized longitudinal depths only as **trial ratios** times a selected
amplitude in the user's units. Values run from arrow start to end. The boundary field also
multiplies the interpolated depth. The maximum may move away from the largest station.

| Region | Support and tissue inflation | Final skin |
|---|---|---|
| Pectorals | Establish chest-wall depth and the lower outline. Try [0.20, 0.95, 0.95, 0.20] for a broad middle. Use a tilted face, softer upper falloff and short inferior bevel. Place breast volume separately when relevant. | Maintain a narrow sternum depression and the lower turn. Join upper slips. Fade the line into the shoulder. |
| Deltoid | Put fullness high, widen the upper footprint for a square cap and taper to the insertion. Change the support if the joint must move. | Group the heads. Retain a short deltopectoral groove and one lower plane change. |
| Upper arm | Stagger opposing peaks and avoid a spherical belly at either attachment. Use long, low slopes for a slim arm. | Retain the elbow landmarks. Merge minor divisions into broad front and side surfaces. |
| Forearm | Try [0.25, 1.00, 0.55, 0.10] from elbow toward wrist. Widen the proximal footprint and shift the ridge laterally for a wedge. | Join longitudinal channels into one or two planes. Preserve the wrist and one directional ridge. |
| Back | Set scapular support first. Adjust latissimus width and depth separately from trapezius. Taper into the waist. | Keep the spinal channel and lower lat turn. Soften minor partitions. Exclude the arm from underarm bridging. |
| Abdomen | Use shallow fullness or larger independent blocks if a cut through the side shows real steps. Use a separate rib arch. | Tune the midline and transverse grooves independently. Vary line length and fade the ends. Avoid an equal outline around every block. |
| Hip and thigh | Set pelvis and trochanter landmarks first. Separate gluteal projection, outer sweep, inner knee peak and superficial fullness. | Blend hip into thigh. Let a smooth limb retain the turn above the knee. Reveal one diagonal channel for more definition. |
| Calf and ankle | Stagger head heights, shorten the upper rise and lengthen the Achilles taper for a diamond silhouette. | Merge into one sweep or retain a short upper split. Preserve shin and ankle landmarks. |

**The supplied hero reference.** Establish the small head, large hands, shoulder span,
tapered waist and forearm proportions first. The chest reads as a gently sloping face
with a distinct underside. Put the break in the rim when it coincides with the outline.
For a break inside the mass use a slope constraint. Keep most upper transitions quiet,
protect the lower edge, narrow the central valley and simplify the abdominal divisions.
One frontal image leaves the true depth and underside ambiguous. Inspect side and oblique
sections before choosing extra bulk.

## Final surface controls to test

These operations are **proposals**. The [current pipeline](pipeline.md) has no equivalent
local skin style stack. Construct the targets on a well-defined enclosing surface with
stable correspondence to the contributing anatomy. Keep a valid close-fit candidate for
comparison. Do not feed finished skin back as support for its own tissue.

1. **Coverage.** Assign regional minimum clearance from the actual contributor envelope.
   Add a thin superficial offset once. Use separate soft-tissue geometry for substantial
   mass. In the flat section below a constant vertical offset raises the peaks and valley
   equally. Three-dimensional normal offsets can also change silhouette or collide.
2. **Bridging.** Within a compatible region compute a smoother enclosing candidate that
   spans selected gaps. A small radius can preserve a broad channel while filling a fine
   seam. A larger radius can join whole muscle groups. Limit the operation to named
   neighbours. Keep holes and body-part gaps open. Global Euclidean proximity could join
   an arm to the torso or two inner thighs.
3. **Definition and line protection.** Blend from the close fit to the enclosing target
   with a regional amount. Reduce it near selected skin curves. Give the line a surface
   width, strength, sidedness and taper along its length. Protection reveals existing
   relief. Creating a new indentation requires an explicit geometry edit with available
   clearance. If blocked, lift adjacent flanks or correct the underlying form.
4. **Planes and bevels.** Select a region and fit a plane with an artist-controlled tilt.
   Shift outward enough to clear the desired support. Blend toward it with a feathered
   border. For a crease between planes, set the change of normal and bevel width.
   A tissue curve follows one isolated muscle. A skin curve can cross several muscles
   or sit exactly between two of them.
5. **Detail filtering.** On a common mesh, decompose the close surface into a coarse
   shape and residuals at several scales. Recombine with regional gains and pinned
   landmarks. For example, with successively smoother meshes X₀, X₁, X₂, use
   X₂ + g₁(X₁−X₂) + g₀(X₀−X₁). Both gains at one recover X₀. Lower g₀ first
   to lose small channels while keeping larger planes. [Multiresolution modelling](https://www.graphics.rwth-aachen.de/publication/03101/)
   motivates this separation. It does not guarantee containment.
6. **Validation and topology.** Reconcile the blended result with contributor clearance,
   boundaries, contact and self-intersection constraints. Sample between vertices as
   well as on them. A few nearest-normal distances cannot certify enclosure. Inspect
   the accepted topology at the intended display resolution. Raise local sampling where
   a narrow feature is undersampled. Rebuild an incompatible reference explicitly.

## Controlled examples and their limits

**Torso relief.** The earlier paired illustration used a common partial front surface,
procedural chest, shoulder and abdominal heights, an identical outline, a shared camera
and the same clay lighting. It blended rounded heights toward plate-like faces with a
separate lower-edge roll-off. The shoulder cross-section varied from an elliptical cap
toward an exponent of 3.35. A blend between a smoothed and raw height field set how
strongly grooves survived. The last smoothing control affected both sides. This couples
groove visibility to other high-frequency details, which motivates separate masks.

The stylized heights were scaled by the ratio of the summed reference and candidate heights
on the shared grid. The smoothing passes preserved that sum within numerical precision
in the tested settings. This holds the **total added relief** constant across the torso,
with individual regions free to change. The illustration used one depth per projected
sample. It could not validate a closed muscle, a true undercut, actual dermal thickness
or the reference character's exact anatomy.

**Paired section.** In the [interactive section](style-study.html#lab), two symmetric
60 mm wide bellies share a flat support. For distance d to the closest edge of a belly,
height H, roll-off b and exponent p, use h = H S(clamp(d/b,0,1))^p. Sample every
0.25 mm from −60 to 60 mm. The central seam is x = 0. The following parabolic
[closing](https://dare.uva.nl/id/06733db2-8fd7-427b-a4ae-f8eb4e2800cf) is a
one-dimensional illustration of an enclosing target. R = 100 mm.

```text
D(x) = max_y [h(y) − (x−y)²/(2R)]
C(x) = min_y [D(y) + (x−y)²/(2R)]
M(x) = 1 − protect × exp(−(x/6 mm)²)
skin = h + cover + bridge × M(x) × (C−h)    between −30 and 30 mm
skin = h + cover                            elsewhere
```

C ≥ h since every maximum includes the original sample. With bridge and protect in [0,1]
this construction preserves at least the vertical cover at the samples. Integration is
over both muscle profiles. Groove depth is outer peak minus outer midpoint.

| Trial | H, b in mm | p | Cover, mm | Bridge / protect | Muscle area, mm² | Groove, mm |
|---|---:|---:|---:|---:|---:|---:|
| Broad, cut | 19, 16 | 0.85 | 2 | 57% / 41% | 1711 | 13.0 |
| Broad, smooth | 19, 16 | 0.85 | 2 | 100% / 0% | 1711 | 1.2 |
| Slim, angular | 8, 13 | 1.30 | 1 | 80% / 42% | 731 | 4.7 |
| Slim, smooth | 8, 23 | 0.55 | 3 | 100% / 0% | 681 | 2.2 |
| Rounded, defined | 17, 30 | 0.60 | 1.5 | 53% / 35% | 1230 | 12.5 |

Only the first two trials isolate the skin treatment with identical muscle geometry.
The changed valley demonstrates the possible separation of controls. The filling under the
outer curve is an illustrative envelope gap, with no assigned tissue composition. A
sampled vertical inequality gives no guarantee of three-dimensional Euclidean clearance.

## Diagnose before adding another modifier

- **Outline wrong in every view.** Check the frame and support. Inspect tissue boundaries,
  distribution, other volumes and occupied intervals before changing the skin.
- **Inflated shape correct, finished shape wrong.** Inspect constraints, relaxation, crop
  and stack in order. Compare the same section before and after the first failure.
- **Finished tissue correct, envelope too smooth or too segmented.** Inspect the terminal
  guide. Adjust regional blending and protection where information is still available.
- **Clay surface correct, final render wrong.** Test light, bevel shading, normal maps
  and material contrast. Avoid adding geometry solely to reproduce a shadow.
- **Verification.** Keep orthographic front, rear and side views, plus a grazing-light
  oblique view. Compare silhouette, cross-sections, plane normals, groove width and depth,
  and the contour outside the edited region. Verify that a skin-only edit leaves the
  accepted tissue unchanged and that changing a tissue refreshes dependent masks safely.
