# Resting anatomy as geometric constraints

[Research overview](README.md) · [Mathematical models](geometry.md) · [Footprint study](experiment.md)

**Model the occupied region at a specified reference posture.** A muscle belly, an aponeurosis,
a free tendon and a fat pad can all contribute to the exterior. Their widths, boundaries and
deep contacts obey different geometric patterns. Give an author a shared language of position,
area, thickness, edge shape and local variation. Choose defaults according to the intended shape.
An anatomical name alone is insufficient to select the numerical method.

## What counts as volume

| Quantity | Interpretation for VCP |
|---|---|
| Occupied volume | Space inside a particular anatomical boundary. Declare whether free tendon, intramuscular aponeurosis, vessels and fat are inside that boundary. This is the main geometric target. |
| Lean or fat-free volume | A composition-specific estimate. It can be smaller than the space bounded by a segmented muscle. Applying this number directly to the outer surface can shrink a correct envelope. |
| Anatomical cross-sectional area (ACSA) | Area inside the outline in a named cutting plane. Its position and orientation matter. A limb-axis MRI slice can differ from a section normal to the local belly centreline. |
| Physiological cross-sectional area (PCSA) | An estimate based on the arrangement and lengths of fibres. Conventions include volume divided by fascicle length, sometimes with a pennation projection. It is unsuitable as a geometric slice area or a bump-height target. |
| Thickness | A length between interfaces measured along a specified direction or path. Record which interface was the source, and keep a separate deep gap. A ray through an oblique layer measures a longer path. |
| Skin displacement | Change at a particular location on the enclosing surface after assembly. Buried mass can have little effect, while a small superficial ridge can strongly affect silhouette. This output has a separate validation target. |

MRI Dixon work measures composition alongside regional muscle size. CT studies can specifically
predict fat-free volume. Keep those definitions in the source metadata.
[Quadriceps imaging](https://pmc.ncbi.nlm.nih.gov/articles/PMC10505373/) ·
[CT volume prediction](https://pubmed.ncbi.nlm.nih.gov/31667655/).
The classic leg MRI calculation uses a pennation factor and fibre length. More detailed methods
reconstruct individual fascicle cross sections. Neither method specifies the enclosing transverse
contour. [Leg PCSA](https://pubmed.ncbi.nlm.nih.gov/1403308/) ·
[Geometric fascicle reconstruction](https://pubmed.ncbi.nlm.nih.gov/22406468/).

If only mass is supplied, `V = mass / density` needs matching tissue composition and specimen
condition. Fixation and hydration change this conversion. Do not hard-code a universal density
from preserved specimens. [Ward and Lieber](https://pubmed.ncbi.nlm.nih.gov/16154420/).
Use millimetres, mm² and mm³ in reports, with 1 mL = 1 cm³ = 1,000 mm³. Convert at the app
boundary from metres, m² and m³.

## Rest is a measurement condition

A static image already includes support, weight and the chosen joint configuration. In 40 people
scanned supine and prone, with the thigh supported or suspended, reported changes in peak ACSA
ranged up to 7.9% for quadriceps, 19.1% for hamstrings and 19.2% for adductors. Total measured
thigh muscle volume was 0.6–3.8% lower with compression. These are differences across acquisition
conditions, not a material compressibility law. [Posture study](https://pubmed.ncbi.nlm.nih.gov/39543446/).

**Consequence.** Match side, pose, gravity direction, support/contact areas, scan plane,
breathing state when relevant, units and inclusion rules before fitting. Keep the measured shape
in that posture. A second automatic sag pass could duplicate the effect of gravity. A relaxed
living subject, a fixed cadaver and an artist's neutral pose are different references. A single
equilibrium shape does not identify its unloaded state, pressure or elastic constants.

### Evidence priority for an individual model

1. Registered, supplied surfaces or segmented slices of both interfaces in the desired posture.
   Check coverage, orientation, topology, resolution, missing attachments and boundaries shared
   with neighbours. A beautifully smooth reference can still have incorrect correspondence.
2. Matched sections, outlines, anatomical support faces and reliable thickness or volume
   measurements. Freehand 3D ultrasound has been compared with MRI for specific hamstrings,
   gracilis and two tendons in 13 participants. Reported repeatability depends on the structure.
   Good volume agreement cannot guarantee correct placement. [3D ultrasound validation](https://pubmed.ncbi.nlm.nih.gov/36948893/).
3. A subject's bone proportions and neighbouring tissues, followed by matched population
   distributions. Use as soft estimates with uncertainty. Retain deliberate artistic edits.
4. Unmeasured geometry. Use a simple editable prior. Identify which depths, contacts or
   subdivisions are conjectural. An unobserved surface contributes no evidence for zero thickness.

Near insertions, even individual quadriceps boundaries can be hard to identify consistently.
Use region-specific confidence and preserve attachment bands. [Independent MRI segmentation](https://pubmed.ncbi.nlm.nih.gov/24615897/).

## Muscle size and where the area belongs

### Scale is a hierarchy

- In 24 healthy young participants, the product of height and mass explained 92% of variance
  in total lower-limb muscle volume. Median explained variance for individual muscles was 61%
  with that predictor and 66% with total muscle volume. These are sample associations. They
  provide no subject-specific surface or attachment location. [Handsfield et al., 35 muscles](https://pubmed.ncbi.nlm.nih.gov/24368144/).
- Whole-body MRI of 102 adults aged 18–50 covered 70 muscles and 13 bones. The associated bone
  volume was a stronger predictor of individual muscle size than the anthropometric predictors
  in that study. If two estimates disagree, inspect local anatomy and data coverage before
  rescaling an entire region. [Whole-body MRI study](https://pubmed.ncbi.nlm.nih.gov/41348452/).
- In ten young adults, total volumes of 32 upper-limb muscles varied roughly threefold.
  The deltoid averaged 15.2% of that measured total. The denominator matters. A total for
  just the visible muscles cannot be divided according to the same fractions without
  accounting for omitted tissues. [Holzbaur et al.](https://pubmed.ncbi.nlm.nih.gov/17241636/).

A useful statistical hierarchy would estimate a regional total, then positive muscle fractions,
then normalized shape and placement. For a complete mutually exclusive group,
`Vᵢ = Vregion exp(zᵢ) / Σⱼ exp(zⱼ)` enforces the budget. Include an unmodelled remainder
when necessary. Do not impose this equality on overlapping envelopes, incomplete groups or an
arbitrary collection of selected VCPs. No coefficients have been fitted for AnthroForge.

### Longitudinal asymmetry is measurable

MRI of 39 competitive soccer players gives the following mean locations of maximum anatomical
area, as percentages of each muscle's length. The source uses **distal = 0%, proximal = 100%**.
The last column converts the mean for an arrow running in the opposite direction. Values are
study estimates ± standard deviation. [Study and Figure 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC11933715/) ·
[Published results](https://journals.physiology.org/doi/full/10.14814/phy2.70263).

| Muscle | From distal end | From proximal end |
|---|---:|---:|
| Vastus medialis | 29 ± 3% | 71% |
| Vastus intermedius | 56 ± 6% | 44% |
| Vastus lateralis | 61 ± 10% | 39% |
| Rectus femoris | 64 ± 10% | 36% |
| Biceps femoris, short head | 45 ± 3% | 55% |
| Biceps femoris, long head | 48 ± 9% | 52% |
| Semitendinosus | 58 ± 7% | 42% |
| Semimembranosus | 38 ± 8% | 62% |

These are **area peaks**. The thickest point of a wide flattened belly need not occur at the area
peak. A fixed mid-belly maximum would erase a 35 percentage-point separation between two heads of
the quadriceps. The MRI lengths also exclude any extra construction path outside the segmented
muscle. Map the endpoints explicitly. The study reports a trade-off between lower average bias
for a shape factor and tighter agreement limits for truncated cones.

### A compact measure of fullness

For comparable sections let `k = V / (L Amax)`. This is the mean-to-peak area ratio when
length and section plane match the integration convention. A uniform prism gives 1, an ellipsoid
2/3, double cones 1/3. [Albracht et al.](https://pubmed.ncbi.nlm.nih.gov/18555257/) studied
the dependence on muscle identity. [Mersmann et al.](https://pubmed.ncbi.nlm.nih.gov/24607005/)
estimated factors in 32 participants, then assessed volume estimates in 21 others.

| Muscle | k, mean ± SD | RMS difference against full reconstruction |
|---|---:|---:|
| Soleus | 0.497 ± 0.026 | 7.9% |
| Medial gastrocnemius | 0.596 ± 0.030 | 4.8% |
| Lateral gastrocnemius | 0.556 ± 0.041 | 8.3% |

An ellipsoid with the same length and peak area as the study's mean soleus factor gives about
34% more volume, since `(2/3)/0.497 − 1 ≈ 0.341`. This comparison isolates the area law.
It does not establish a subject's soleus volume or justify copying a calf factor to the arm.
A peak location and k still leave infinitely many area profiles and transverse shapes.

### External shape and internal organization

| Anatomy | Evidence | Proposed geometric consequence |
|---|---|---|
| Strap or spindle | Parallel, convergent, circular and pennate arrangements describe fascicles. A long muscle may stay wide through much of its course. [Anatomy overview](https://openstax.org/books/anatomy-and-physiology-2e/pages/11-1-interactions-of-skeletal-muscles-their-fascicle-arrangement-and-their-lever-systems) | Separate proximal and distal tapers, permit a plateau and centreline curvature. Do not infer transverse roundness from a fascicle label. |
| Gastrocnemius | 3D fascicle orientation varies regionally and depends on the plane used to describe it. [MRI study](https://pubmed.ncbi.nlm.nih.gov/36004517/) | Arrows can supply a shape coordinate without encoding pennation. Measure transverse ridge offset and section tilt separately. |
| Soleus | Four compartments. In six young adults posterior compartments comprised about 80% of the total. The posterior structure wraps the anterior portion. [In vivo and dissection evidence](https://pmc.ncbi.nlm.nih.gov/articles/PMC5910694/) | An equal split of a medial sheet has no anatomical basis. Preserve wrapping and deep extent. Internal partitions need not produce exterior grooves. |
| Deltoid | Dissection of 60 shoulders identified seven anatomical segments by intramuscular tendon distribution. [Anatomical study](https://pubmed.ncbi.nlm.nih.gov/21118198/) | Model a broad cap with regional fullness. Add independent lobes only for visible or measured departures. Seven separate inflated bumps would be an unjustified interpretation. |
| Lateral abdominal wall | Several flat layers transition to aponeuroses. Imaging shows the transition width and muscular extent vary with section level. [Layer anatomy](https://www.ncbi.nlm.nih.gov/books/NBK525975/) and [cross-sectional measurements](https://pmc.ncbi.nlm.nih.gov/articles/PMC11224142/) | Use a sheet with local thickness zones and separate transition bands. A long straight peak or forced zero-depth edge loses structure. |
| Broad fan, digitations or shared belly with several slips | The project's [saved measurements](experiment.md) include serratus and digital flexors/extensors. | Preserve one continuous mass where it exists. Keep open clefts between tips, permit unequal branch amplitudes, and test for overhang at every split. A guide spanning a void can destroy the intended deep route. |
| Ring or repeated segment | Circular fibres and repeated muscular units cannot be ordered naturally by one open coordinate. [Arrangement taxonomy](https://openstax.org/books/anatomy-and-physiology-2e/pages/11-1-interactions-of-skeletal-muscles-their-fascicle-arrangement-and-their-lever-systems) | Use a periodic sweep where supported, an annular sheet with a real hole or separate components. Avoid a false taper at a chart seam. |

For population work, aligning complete corresponding surfaces retains width, thickness,
curvature and regional variation. The [in vivo shape framework](https://journals.physiology.org/doi/full/10.1152/japplphysiol.00638.2021)
distinguishes shape from fibre orientation. A [landmark-free calf study](https://pmc.ncbi.nlm.nih.gov/articles/PMC11978459/)
used surface alignment and statistical shape analysis in 21 younger and 15 older adults.
Separate size, posture and correspondence before using principal components. There is no basis
here for age or sex switches that prescribe a particular individual's contour.

## Other tissues and their boundaries

| Structure | Static observations | Suitable VCP control and failure to look for |
|---|---|---|
| Free tendon | In ten adults the central centimetre of the free Achilles tendon averaged 65.7 ± 18.6 mm² in section, with interindividual and subtendon variation. [High-field MRI](https://pmc.ncbi.nlm.nih.gov/articles/PMC10686703/) | Use an oriented ribbon or sweep with controllable area, aspect, rotation and terminal bands. A constant circular radius loses flattening. Internal twist need not twist the external section by the same amount. |
| Wide tendon and enthesis | In 32 cadaveric knees, proximal, central and distal patellar tendon widths averaged 29.9, 27.3 and 25.0 mm. [CT reconstruction](https://pubmed.ncbi.nlm.nih.gov/30635153/) | Retain finite width at both attachments, independently editable depth and width, and actual insertion footprints. Avoid collapsing to endpoints. |
| Aponeurosis | Many lower-limb aponeuroses broaden and flatten into the muscle and thicken near the free tendon. [Review](https://pmc.ncbi.nlm.nih.gov/articles/PMC11668723/). [NURBS reconstruction](https://pubmed.ncbi.nlm.nih.gov/17900745/) treats them as surfaces. | A thin sheet or internal interface. Include its thickness only once. A change in attachment width can coincide with the opposite change in thickness. |
| Ligament | The ACL formed a flattened ribbon close to its femoral insertion in a 111-knee dissection series. Width 11.43–16.18 mm and thickness 2.54–3.38 mm at that site. [Study](https://pubmed.ncbi.nlm.nih.gov/24972997/) | Prefer a band with oriented end sections there. This single site cannot set a universal ligament aspect ratio. |
| Deep fascia | Thigh ultrasound measurements in a study including 20 volunteers put lateral deep fascia at 1.60 ± 0.52 mm and medial at 1.00 ± 0.33 mm. [Anatomical comparison](https://onlinelibrary.wiley.com/doi/10.1111/joa.13360) | Use a regionally varying thin layer with finite cut edges or an interface-only constraint. Avoid inventing mass where the base already includes this layer. |
| Subcutaneous fat | In abdominal dissections and CT, a membranous layer separated superficial and deep fat. Lobule organization and layer thickness differed. [Abdominal layers](https://pubmed.ncbi.nlm.nih.gov/21212951/) and [whole-body 3T MRI](https://pubmed.ncbi.nlm.nih.gov/25552237/) | Use a regional thickness field on support. Preserve tether lines where observed. Split layers only if the reference or required output resolves them. Do not fill all unassigned volume with fat. |
| Local fat pad | Heel ultrasound distinguishes superficial microchambers from deeper macrochambers and measured unloaded thickness. [Heel study](https://pubmed.ncbi.nlm.nih.gov/17272407/) | Model a bounded cushion with asymmetric shoulders and a broad support footprint. Keep sublayers optional. A pad can be flattened even at rest. |
| Skin and dermis | Mapping in 152 volunteers shows regional variation. Dermal thickness, hardness and total subcutaneous depth are different measurements. [Ultrasound mapping](https://pubmed.ncbi.nlm.nih.gov/39212117/) | Reserve skin clearance at the enclosing stage. Add a physical skin thickness once if needed. Inflating every contributing tissue by that amount compounds error. |
| Cartilage | Spatially registered femoral and tibial thickness maps are used to study regional variation in a knee cohort. [MRI thickness maps](https://pmc.ncbi.nlm.nih.gov/articles/PMC9932103/) | Use bone-side support and a bounded thickness map with an articular margin. Disease-cohort means are unsuitable healthy defaults. Joint clearance is separate from tissue volume. |
| Asymmetric soft bulk | A surface scan can lack the posterior chest-wall boundary required to close a breast volume. [Posterior boundary estimation](https://pmc.ncbi.nlm.nih.gov/articles/PMC7685503/) and [110-scan shape study](https://link.springer.com/article/10.1007/s00371-022-02431-3) | Start with the true footprint and backing. Allow an off-centre apex and inferior fullness. Escalate to a multi-patch envelope when the contour folds back over itself. An ellipsoid can serve as an initial size estimate. |

These measurements illustrate scale and variation. They do not establish universal sliders.
A one-millimetre error may remove an entire fascial layer while barely changing a large belly.
Use absolute and relative errors, clear named interfaces, and regional resolution checks.
