# What the supplied projects and meshes show

[Decision and priorities](README.md) · [Anatomical catalog](anatomy.md) · [Evaluation rules](workflow.md)

## Implementation baseline

The design branch carrying this research is older than the application used
to create the example. These checks use local **main at 9e3ea484** for the
implementation and **0.6.2** for the saved 56-group project. The filenames
below are relative to that revision. No guide was rebuilt for this study.

- `docs/skin_workflow.md` and `src/anthroforge/core/guide_construction.py`
  describe ordered Follow, Region, Hull, Batch and Displacement actions.
  A drawing checkpoint precedes its consumers. Tissue peers share one input.
  Layering requires an accepted predecessor. Follow Geometry can thicken thin
  structures for enclosure. The documented default minimum is 10 mm. Inspect
  the project's settings before using it for a thin membrane or cartilage.
- `docs/architecture_vcp_inflation.md` describes the existing rest evaluator
  for one occupied interval per membrane sample. It separates baseline height,
  shell construction, relaxation and guide displacement. Reuse that capability
  wherever the geometry permits it.
- Under `src/anthroforge/application/`, `skin_job_intents.py` and
  `guide_attachment_transport.py` choose build or transport for automatic
  guide changes. `guide_displacement_pose.py` requires a common rigid motion
  for the specific tissue displacement reuse path. In `outer_guide.py`,
  `raised_surface` otherwise evaluates displacement and checks the candidate.
  A rib cage resize can therefore cost more than moving stored samples.
  A cheap recipe alone does not establish cheap customization.

## Coverage audit

The supplied `BodyParts3D-T-pose-56-Muscle-Groups-0.6.2.anthroforgex`
manifest at revision 728 has 120 skeletal graph entities, one **Intestinal
envelope** graph parented to the third lumbar vertebra and a grouping root.
The 0.6.0 abdomen example contains **Intestinal volume**. The 0.6.1 simple
example and the 56-group project use **Intestinal envelope**. These demonstrate
that an aggregate organ support can already be expressed. They do not establish
the fidelity of either shape.

The six cumulative inputs have 53, 76, 86, 140, 150 and 206 members.
The intestinal envelope enters at the first. The right clavicle, scapula
and humerus enter at 86. The right serratus Membrane consumes Head at 76.
Thus a layer-order remedy already exists. All 69 construction objects are
Direct Membranes. There are no accepted muscle tissue objects in this copy.
The 126 placement records comprise 69 editable sources and 57 linked mirrors.
A shortlisted muscle cannot provide underlying bulk just by having a footprint.

[Structures CSV](structures.csv) covers every key in the supplied
`skeleton-v3/source-tree.json`. It is a catalog of source records, not a count
of disjoint anatomical structures. Labels come from `parts_list_e.txt`.
The last column is a suggested first [geometric recipe](patterns.md), not a
decision to construct each file. I and X describe relationships across records.

| Status | Records | Meaning |
| --- | ---: | --- |
| graph source | 119 | Distinct skeletal file IDs directly referenced by graph assets. One sesamoid source supplies two pieces |
| skeleton list | 84 | Remaining skeletal files, including opposite-side counterparts. Mirroring prevents interpreting these as missing bones |
| reference | 148 | Bilateral source IDs on the revised 56-group shortlist. The existing fit uses 74 right reference IDs, including reflected estimates |
| other soft tissue | 289 | Other supplied records from the original 437-source study, including 13 connective tissue records |
| other local | 78 | Additional supplied files including teeth, gingiva, eye, ear, skin, cartilage, interosseous membranes and 23 spinal discs |
| index only | 216 | Named in the supplied index, no STL in either inspected STL folder. No geometry inference from these rows |
| derived mesh | 3 | Isolated and remeshed leg files, excluded from anatomical counts |

All 718 local files in `skeleton-v3/stl` and `surface-muscles/stl` matched the
source index blob digests. The selection uses `Revised-shortlist.csv`, not
the older Build flags. The original group strings can combine separate
shortlist groups. Individual sources may also bundle multiple parts. Do not
add whole costal-cartilage files and their individual components twice.
No index label explicitly identifies a bursa or adipose compartment. A
negative name search cannot establish that no combined mesh includes one.

[Placement screen](placements.csv) joins the existing
`vcp-inventory-20261218/work/results.json` measurements to
`VCP-inventory.csv` by object ID. Source and checkpoint IDs and assets were
checked against the saved project. These are prior draft results. Outward,
inward-only, miss and ambiguous percentages are weighted by sampled footprint
area. Gap area is a subset of outward area. Mean gap includes zero distance
where a usable outward segment starts inside tissue. Blank means no usable
measurement. The original direction and approximate shoulder poses limit
interpretation. The recommended review actions were 13 support checks,
14 shell repairs, 36 neighboring tissue reviews and six shape reviews.
A positive gap covered at least half the footprint for 30 of 69 sources.
Eight had no usable outward samples. Treat those as unresolved placement
or sampling problems before proposing additional volume.

## Which structures occupy a measured gap?

The new [probe](gap_probe.py) uses supplied right-side meshes and the saved
footprints for ten targets in unchanged atlas coordinates. Each has one
target STL. The test excludes moved upper limbs and blended shoulder targets.
This avoids pretending that an unposed deep muscle and a raised arm align.

For each footprint vertex use area-weighted normals and one third of each
incident triangle's area as weight $w_i$. Trace the full line through the
target using [libigl's AABB tree](https://libigl.github.io/dox/classigl_1_1AABB.html).
Sort all crossings and reject an odd count, nearly coincident depths, grazing
incidence or inconsistent orientation. Take the first interval reaching positive
depth. Its forward entry $g_i$ is zero if it straddles the guide. Ignore
missing and rejected targets when computing the mean gap, and track rejected
area separately. Unlike the older screen this uses the whole STL and checks
the full line. Small differences in counts are expected.

For each tested candidate intersect its occupied intervals with $[0,g_i]$.
Merge overlaps before measuring the union $U_i$. Report three ratios with
common denominator $\sum_i w_i g_i$.

- **Occupied** uses $\sum_i w_i |U_i|$. Individual candidate percentages
  can overlap. The probe never adds their percentages to estimate the union.
- **Continuous** counts only the uninterrupted portion of the union starting
  at zero. Even a small positive separation breaks continuity. This strict
  measure is sensitive to segmentation and registration.
- **Surplus** measures the extra length that would be filled by connecting
  the guide to the farthest occupied end of this union. Empty unions contribute
  zero. The extra length may contain tissue outside the tested set.

These are weighted column lengths. Rays may converge, diverge or hit another
fold, so these ratios are neither true volume fractions nor proof of contact.
The candidate lists are explicit hypotheses, not an exhaustive fit or a
causal attribution. A mesh elsewhere along a ray can be the wrong anatomical
layer. No inferred material was inserted into the project.

| Right target | Usable area | Mean gap, mm | Occupied | Continuous | Surplus | Largest single contribution |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Serratus anterior | 95.2% | 1.135 | 21.8% | 18.4% | 0.8% | External intercostals 21.8% |
| Rectus abdominis | 97.0% | 1.85 | 30.3% | 10.8% | 12.1% | Internal oblique 26.0% |
| External oblique | 90.0% | 8.51 | 49.2% | 8.4% | 25.6% | Internal oblique 21.6% |
| Gluteus maximus | 87.9% | 11.36 | 15.3% | 13.3% | 0.5% | Gluteus medius 15.3% |
| Gluteus medius | 90.2% | 5.31 | 81.7% | 81.7% | 0.0% | Gluteus minimus 81.5% |
| Rectus femoris | 97.2% | 11.79 | 94.7% | 91.4% | 0.6% | Vastus intermedius 89.3% |
| Sartorius | 85.1% | 14.61 | 53.6% | 47.1% | 2.0% | Vastus medialis 22.0% |
| Gracilis | 95.3% | 16.34 | 88.4% | 86.6% | 0.6% | Adductor magnus 72.3% |
| Soleus | 93.2% | 0.31 | 0% | 0% | 0% | None of the four tested |
| Tibialis anterior | 47.9% | 0 | — | — | — | No positive gap to explain |

The [30 runs](gap_samples.csv) include rotations of −5° and +5° toward a
local tangent, calculated by crossing the normal with its least aligned
coordinate axis. Across those three directions the vastus intermedius share
was 88.2–90.1%, gluteus minimus 81.45–81.54%, and external intercostals
21.76–21.84%.
The strongest examples persist under this small directional change. This
does not test pose changes. A rejected candidate line contributes no interval
for that candidate. The affected fraction of the gap is reported in
`uncertain_gap_pct`. Its maximum was 0.024%. The target rejection fraction
was zero in these runs. This check does not certify manifold input geometry.

## Reproduce and interpret

Run from the repository root using the supplied data folder, Python with
NumPy 1.26.4 and libigl 2.6.3. No downloads or application writes are involved.

```powershell
.venv/Scripts/python.exe -B docs/research/guide_support/gap_probe.py E:/development/bodyparts3d --angles 0 -5 5
```

The script reads `membranes-56/fitted/NN-0.npz` and the target ID in row NN
of `surface-muscles/Revised-shortlist.csv`. It reads the candidate IDs listed
in CASES from `surface-muscles/stl`. It emits the results CSV to standard
output, including individual candidate percentages in the last column.
A blank ratio means the denominator is zero. Keep the original row order and
native millimetres. The project archive SHA-256 for the comparison is
`59b111abf8e1ef11443d312487c61c2141ef1121e85b774c8d3cfb416d91ccd2`.

Source labels and geometry-derived tables credit BodyParts3D, © Database
Center for Life Science, under the supplied archive's
[CC BY-SA 2.1 Japan license](https://creativecommons.org/licenses/by-sa/2.1/jp/).
The classification and measurements are adaptations. No meshes are redistributed.
