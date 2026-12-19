# What should support a VCP?

**[Поверхневі м’язи людини та структури під ними](superficial-muscles.md)**
lists the layers beneath each surface muscle, including those outside the
56-group selection. Names link to anatomical references. Project numbers
distinguish selected groups from unused and missing source meshes.

The [underlying structure index](underlying-entities.md) groups those
observations by tissue and shows which muscles share each structure.
The [CSV](underlying-entities.csv) separates tissue, landmarks, passages
and uncertain relationships.

**Recommendation.** Keep the current VCP as the first choice for a muscle
that can be represented as one thickness interval on its support. Start with
a lower muscle where there is evidence for it. Add geometric patterns for
shared supports when repeatedly drawing that lower layer would be costly.
The first new pattern worth testing is a **sheet spanning an ordered set of
rails**. Leave healthy bursae implicit by default.

The [guide support criteria](../../tasks/guide-support-criteria.md) govern this
comparison. The measurements below are observations. The proposed recipes,
controls and priority order are design recommendations.

## How a body edit reaches the muscle

**Decide which material owns a point.** For a lower belly attached to a
guide, store its normalized height $S_i$ at construction. With current
point $G_i'$, normal $n_i'$, peak A and size multiplier m, propose
$G_i'+m A S_i n_i'$. For a structure spanning two ribs, evaluate both
current rib attachments. For a sliding obstacle, its own attachments
survive but the points it touches can change. A 2 mm slide in the examples
changed hundreds of intercostal contacts. A bursa with no shape effect
adds no height. A clearance check is sufficient if a consumer needs one.

Use [the reconciliation calculation](reconciliation.md) for dependency
handling, geometry updates, peer selection, subsequent layers and failure.
The [measured comparison](measurements.md) follows lower contributions
through to the actual upper footprints. Mean projected separation fell
from **11.79 to 1.61 mm** under rectus femoris and **5.31 to 0.99 mm**
under gluteus medius. Under serratus the change was much smaller,
**1.135 to 0.927 mm**. The [replay](replay/attached.py) computes the one-pass
height update separately from the full endpoint checks.

| Worked anatomy | What changes during reconciliation |
| --- | --- |
| [Intercostals, membranes, retinacula and webs](entities.md#external-intercostals-and-other-spans) | Evaluate paired rails, recalculate side and crown, keep both edges on their owners |
| [Disc, cartilage, labrum and meniscus](entities.md#intervertebral-disc-joint-cartilage-meniscus-and-labrum) | Transport facing loops, recompute radial bulge and check remaining separation |
| [Abdomen, organ envelopes and chambers](entities.md#abdomen-visceral-mass-hollow-chambers-and-muscular-hydrostats) | Move the cage from the parents and optionally restore volume while preserving the ends |
| [Deep muscle beds and cuff](entities.md#deeper-muscles-rotator-cuff-and-grouped-muscle-beds) | Re-evaluate intrinsic profiles and size controls on the current guide before the upper action |
| [Costal cartilage, shells, tendons and bundles](entities.md#costal-cartilage-axial-struts-tendons-and-bundles) | Apply a parent frame or rebuild sections along a controlled path |
| [Fat pads and glands](entities.md#fat-compartments-pads-and-glandular-lobes) | Re-evaluate compact fields with current width, height or target volume |
| [Bursae, sheaths, fascia and tethers](entities.md#bursae-tendon-sheaths-fascia-capsules-and-tethers) | Reproject sliding witnesses or measure the distance between fixed attachment points |
| [Openings, tunnels and omission](entities.md#openings-tunnels-and-omitted-detail) | Verify passage after motion and clear old contributions when removing a layer |

## Supporting references

| Question | Reference |
| --- | --- |
| What anatomy may be missing? | [Regional review of all 56 groups, additional tissues and nonhuman cases](anatomy.md) |
| What is actually in the example? | [Project audit and measurement method](evidence.md) · [937 indexed source records](structures.csv) · [69 editable placement records](placements.csv) |
| How can each family be represented? | [Equations, selection rules and limits](patterns.md) |
| What must the author do, and what runs on every edit? | [Authoring, construction, customization and failure handling](workflow.md) |
| How can the gap observations be repeated? | [30 measurement rows](gap_samples.csv) · [Read-only diagnostic](gap_probe.py) · [Run instructions](evidence.md#reproduce-and-interpret) |

## Where to start

The supplied 56-group project contains an intestinal envelope and 69
editable Membranes. It has no accepted muscle tissue objects. Treating a
footprint as already supplied muscle volume would obscure the first choice
available to the author.

The [measurement](evidence.md#which-structures-occupy-a-measured-gap) samples
the distance from a saved footprint to the first forward entry into the
target muscle. Percentages below describe the share of that **area-weighted
gap length** intersected by another supplied mesh. They do not measure final
shape accuracy, actual tissue volume or direct contact.

| Priority | Observation on the supplied right side | Design decision to test |
| --- | --- | --- |
| 1 · Deep muscle | Vastus intermedius occupies 89.3% beneath rectus femoris. Gluteus minimus occupies 81.5% beneath gluteus medius | Add each missing belly as a lower M using the existing VCP path. Compare the upper result against omission and a hand-authored lower support |
| 2 · Multiple contributors | Adductor magnus occupies 72.3% beneath gracilis. The tested set occupies 88.4%. No single tested structure reaches 23% beneath sartorius | Share lower masses between consumers where order permits. Keep independent controls where motion or size differs. Review the corridor before combining anything |
| 3 · Repeated span | External intercostals occupy 21.8% beneath serratus. Mean sampled gap is 1.135 mm. Tested costal cartilage adds no measured length on these rays | Compare one S family spanning selected ribs against the existing guide. Keep holes and attachment regions. Omit spans that do not improve the completed shape |
| 4 · Regional core | Tested tissues occupy 49.2% beneath external oblique. Only 8.4% is continuous from the guide along the sampled rays | Inspect the existing V envelope, its relation to pelvis and lower ribs, then the transverse and internal oblique layers. Filling to the farthest tested surface would add 25.6% of gap length outside the tested union |
| Hold · unexplained space | Gluteus maximus has an 11.36 mm mean gap. The tested candidates occupy just 15.3% | Check alignment, attachment, footprint and missing compartments. The residual is unassigned. It supplies no reason to invent a pad or a bursa |
| Hold · insufficient support evidence | The tibialis anterior sample has no positive gap and only 47.9% usable area. Eight of the 69 prior placements lack usable outward samples altogether | Check the chosen checkpoint and sampling first. Adding outward bulk can make burial worse |

**Serratus is a useful counterexample.** A hard surface extraction problem can
coexist with a small measured mean separation. Our earlier side selection
could keep a valid mesh while retaining wall material. The new measurements
ask which structures occupy the intervening space. Neither result verifies
that a pure deep surface was extracted or that the full target has been
reproduced. Compare whole reinflated shapes before adopting a new layer.

**The deltoid needs a separate check.** The project includes infraspinatus
as a reference. The other cuff members are available among unselected sources.
The upper-arm pose differs from the original reference. Register the cuff,
deltoid and underlying bones together before attributing a gap to any one
member. The thigh measurements cannot predict the outcome at the shoulder.

## How a pattern earns its place

A pattern should reduce recurring decisions, propagate through edits and
preserve exceptions. The author supplies intent. For example, one ordered
selection, a side and a shared profile could generate several intercostal
spans. For n selected adjacent rails there are at most n−1 consecutive
intervals. A single authoring operation can still incur work in every interval.
A local edit to an internal rail touches two adjacent spans directly and can
invalidate many later consumers. Time the full update.

| If the feature primarily changes… | Start with… |
| --- | --- |
| The position of a hard boundary | R · structural solid or shell, or J · spacer between facing parts |
| A repeated bridge between neighbors | S · span or sheet |
| Thickness over known material | M · ordinary deeper muscle, or P · pad |
| A narrow path through the body | T · swept cord, ribbon or bundle |
| The extent of a compartment | V · core or chamber |
| Contact or permitted relative motion | I · interface or restraint |
| An opening, tunnel or inside surface | X · preserve the void or construction order |
| Nothing a current consumer uses | D · omit or retain as reference |

## Limits and next comparison

This catalog covers every supplied source-index entry and organizes additional
anatomy by what it contributes. It does not presume a finite list of species.
Authors retain direct control of exceptions. A free wing web, an internal
exoskeletal surface and multiple intervals along one normal can exceed the
current outside-guide representation.

The standalone replay measures the base of the next Membrane. The first
application comparison should be **complete rectus femoris reconstruction
with and without an earlier vastus intermedius VCP**, followed by the
analogous gluteal pair and an independent rib-span case. In each case
compare scratch authoring and mesh reconstruction at matched shape quality.
Record what the author must decide
and repair, the additional build cost, the full accepted customization latency
and any failed checkpoint. No proposed support has been installed or timed
in the application. No numerical overhead budget has been approved.
