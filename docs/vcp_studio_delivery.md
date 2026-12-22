# VCP Studio delivery

## AnthroForge 0.6.4

This release integrates the eight Studio commits through `d326e90b`.
The final Studio branch run passed 248 focused tests. The three packaged
reference cases passed creation, undo and redo. A combined example saved
in Manual mode reopened with all 72 drawings and all three Tissues ready.
The observations below record development milestones, including failed
trials. The small-overhead target for skeletal customization remains open.

Track the [approved release plan](https://chatgpt.com/space/page_d9ba149ef4608191b96c574556213eaf)
on `codex/vcp-studio`, based on local main `9e3ea484` (published 0.6.3 plus
the AVBD contact change). The research worktree at `fbbccaae` supplies
`docs/specification_membrane_inflation_base.md` and the two modal mockups.
Keep its unrelated changes and large source meshes out of this branch.

## Required cases

Each case starts from its own copy of the six-checkpoint project.
The original package matches the study digest
`59B111ABF8E1EF11443D312487C61C2141EF1121E85B774C8D3CFB416D91CCD2`.
Manual corrections are allowed. Record the corrections and audits.
Require native creation at neutral, undo, redo, save, reopening without
the source or cache, ordinary editing and return to neutral for each.

| Mesh | Input | Required evidence |
| --- | --- | --- |
| Right rectus abdominis FMA13377 | Piece 1, G1 | Balanced outline, Definition and regional bands |
| Right serratus anterior FMA13398 | Piece 1, G1 | One footprint, explicit saved outline only on verified support, nine pairs |
| Right latissimus dorsi FMA13358 | Piece 2, G2 | Clipped ribs and humerus, open axilla, mixed footprint and notch correction |

A split serratus on G2 must be rejected. Keep the full latissimus and
high-gain trials separate. No substitutions or bypassing guide checks.

## Integration order

1. Establish desktop and geometry baselines.
2. Implement local placement on the ordinary Tissue path.
3. Extend shared fill for chains, SCP groups and intermediate sections.
   Preserve hand and foot controls. Exclude painted guide contributors.
4. Stage recovery and rollback for occupied support.
5. Connect mesh fitting, presets and customization.
6. Audit and publish one transaction including recovered groups.
7. Add optional attachment fields and check final topology.
8. Integrate both modal editors alongside the geometry work.
9. Run native, interactive, performance and packaging checks.

## Native material checkpoint

Previously, Direct Membrane base capture used the source geometry including
its scalar clearance. Explicit placement now recovers the footprint from
triangle material, rotates vectors in incident face frames and scales them
by the square root of the local area ratio. The displacement includes
clearance. A missing field retains the existing base path. Thickness edits
invalidate Rest and keep Base. Accepted material and the project codec retain
the settings used to reproduce the shell. Rebinding to a changed domain
needs independent validation.

The unmodified native baseline passed 98 tests. The first placement run
passed 39 tests across inflation, preparation, pins, project opening and
the new local frame and persistence tests. These are component tests.

## Native integration checkpoint

The next run passed 121 tests across Direct Membranes, inflation workflow,
chains, Mesh Fit, graph editing, queue, preparation, pins, reopening and
placement. The native desktop smoke test opened both windows as modals and
exercised maximize and restore at 1050 × 680.

The private test driver is `tools/qualify_studio.py`. From separate copies,
all three cases completed Review, Create Tissue, undo, redo, save, reload
without the import and a gain change to 0.85 and back. The maximum neutral
shell vertex drift was 0 mm. These were application commands. Desktop input
and downstream construction have separate checks.

| Case | Fit p95, mm | Corrections in the trial |
| --- | ---: | --- |
| Rectus | 2.197 | Balanced, automatic clearance up to 0.238 mm |
| Serratus | 1.648 | Explicit saved outline, clearance up to 0.578 mm, nine grouped pairs |
| Latissimus | 4.209 | Clipped fill, 32 mm projection reach, 48 faces restored, four handles |

The projection distance excludes a separate distant patch. Expanding the
search to 58 mm also finds 75 faces beyond 34 mm. Reject multiple regions.
The filled guide needs wider correction than a cached local edit mask
covers. Recompute displacement from the input when that correction was used.
The first downstream Hands trial found one outside sample and seven bone
crossings on the displaced guide. Transport tolerance had accepted these.
Keep the strict downstream audit. Recheck the isolated cases after repair.

## Continuation, recovery and direction checks

The strict repair confirms questionable pseudo-normal signs using winding
numbers before moving any vertices. Two of three suspected samples were
inside. Correcting only the exterior sample, then repeating the complete
audit, resolved the discrepancy. The next failure exposed a queue variable
that hid a second action after the same skeletal batch. Both actions now
consume zero additional skeletal members. A worker allocation failure was
also observed once. Retrying with the workspace drive as temporary storage
completed the remaining batches. No memory limit has been established.

On the study PC (RTX 4080, 32 GB RAM) the isolated latissimus run continued
through all six batches with one Fill and one displacement. Extending the
occupied fill with the corresponding mirrored contributors preserved the
original Tissue with zero measured shell change. The drawing command
`guide.fill.preview` left the project unchanged. `guide.fill.accept` and
undo and redo passed with one shared fill.

The combined trial used rectus and serratus at G1 with one displacement.
After reconstructing G2 the original notch vertex indices were invalid.
The study driver measured the two closest boundary locations, 2.05 and
6.61 mm from the original picks. They shared an edge, so the trial omitted
the old closure. It transferred all four handles by position and world
displacement (maximum centre change 0.636 mm). Latissimus passed Review at
3.307 mm p95. Input, Fill and displacement all had zero outside samples
and zero crossings for raw and padded bones. Continuing from that saved
prefix took 43.96 s through the last skeletal checkpoint, 206 sources.
This is a construction measurement. Do not assume old indices on a new guide.

The G1 serratus test found one valid automatic region both in the imported
pose and with docking. G2 in the imported pose yielded **three** regions
and **two** openings, rejected before area selection. Automatic G2 docking
separately stopped at control 24. Shared, Grouped and Separate each provided
3,097 finite FLOW samples through topology capture with identical shell
vertices. Steering remains opt-in. See the final quad comparison below.

The fixed-support serratus sweep accepted gains 0.5, 0.75, 1, 1.25 and
1.5. At zero the panels coincided and the Studio shell gate rejected the
draft. The next neutral edit passed. Warm previews took 0.129–0.166 s
after the initial grouped field calculation. Review took another
0.913–1.078 s. These figures exclude downstream construction and saving.

Use `tools/studio_studies.py` for the rejection and FLOW checks,
`tools/studio_stack_check.py` for construction and
`tools/studio_desktop_check.py` for native window checks. These require
the user's local meshes. The test driver sets the study pose and correction
parameters explicitly. Do not count it as manual control-by-control evidence.
Release qualification is still open.

The first isolated latissimus gain sweep stalled in native local clearance
at every non-neutral positive gain. Filled supports now use the bounded
expansion and fold check on that specific stall as well as a detected fold.
Every recovery still passes the full guide and strict bone audits.
On retest, 0.5, 0.75, 1.25 and 1.5 passed, with 0.149–0.178 s warm
preview and 7.179–8.553 s additional Review. Gain zero failed as expected
for coincident surfaces. Returning to neutral passed. These results cover
the corrected Piece 2 fit only.

## How to use the branch build

1. In VCP, select a current, assignable guide checkpoint. Choose **Membrane
   from mesh…** and import the geometry. In the Mesh Fit inspector choose
   **Open VCP Studio…**. Select one component and prepare it. If seam repair
   creates new pieces, check the selection and prepare it again.
2. Keep an aligned pose or adjust and dock the placement. The earliest-outline
   search tries checkpoints in order. It checks connectivity and reference
   crossings. Review the suggested placement before fitting or select another
   checkpoint. A raw FMA13377 import needed a second preparation after a
   four-face split. The search proposed G0 and creation succeeded at 2.104 mm
   p95. The required neutral trial below deliberately uses G1.
3. Inspect the outline. Use **Request Fill Region** if support is missing.
   The workbench also exposes **Fill Region…** beside **Draw Membrane**.
   The two entry points use the same support operation. Only existing SCP
   groups, chain links and optional intermediate sections supply new material.
4. Inspect the lift, preset and optional attachment pairs. Set band positions
   and widths during construction. Adjust their strengths in Customize.
   Use **Review** and **Create Tissue** to publish. An invalid review leaves
   the draft editable.
5. After reopening, select the Tissue and use **Shape → Customize**.
   A session recipe can help with support changes until the document closes.
   Ordinary shape edits after reopening need neither the recipe nor the STL.

## Desktop and project evidence

All three neutral cases ran in native Windows Qt. The driver used the study
geometry and supplied the recorded corrections via the Studio panel. It
clicked Next through the eight pages, exercised a local edit and undo,
captured pages 2–7, maximized and restored the modal and clicked Create
Tissue. Undo restored the import and redo consumed it again. There were
no QML warnings. The controls were checked at 1050 × 680 logical pixels.
These trials do not establish pointer-only placement for every correction.

A separate workbench test loaded each saved checkpoint without any imported
mesh or recipe. It clicked Customize and the Size field, sent 85 and 100
with the keyboard, and evaluated Rest, Intrinsic and Final after each edit.
All three neutral meshes returned with zero measured vertex drift and passed
the earlier-bone and guide checks. The matching command trials gave these
peak vertex changes at 85%.

| Tissue | Construction preset | Measured detail | Maximum change, mm |
| --- | --- | ---: | ---: |
| Rectus | Implicit Lobes 18 | 75% | 2.460 |
| Serratus | Edge Band 3 | 75% | 1.776 |
| Latissimus Piece 2 | Edge Band 3 | 0% | 1.222 |

The isolated study uses G1 `26bf00107460450594484f1d35370edf` and
G2 `93c347dfa4734e38b5a118418364245b`. Use the study poses, pairing
and correction inputs in [the driver](../tools/qualify_studio.py) and
[the Piece 2 setup](../tools/studio_latissimus.py). Keep these choices
out of the application defaults. The local build folder contains
`<case>-page2.png`,
`<case>-page7.png` and `<case>-inspector.png` for each case.
The generated studies stay local and outside the source archive. The three
isolated trial copies were moved to temporary storage to free build space.

## Fill and rejection tests

- The mirrored extension test was repeated with the original Tissue and
  nine additional copies of its source outline. A test exception in the
  tenth binding left the live document and its asset keys unchanged. The
  failed token could not commit. With the fault removed all ten groups
  recovered, and acceptance, undo and redo succeeded. This exercises
  transaction failure, not ten independently fitted muscles.
- After removing the intestinal envelope on a private copy, all six
  checkpoints rebuilt. The removal logged an unknown-SCP error on that run.
  Reopening the copy independently was clean. G4 used 12 ribs and two hip
  bones. A direct span produced 31,227.756 cm³ and a section at halfway
  with scale factors 0.80 and 0.83 produced 29,920.043 cm³. Both outputs
  were single genus-zero exteriors. The 1,307.713 cm³ difference measures
  guide volume only.
- The unclosed latissimus outline passed at 1× with 4.265 mm p95. At
  1.5× its outer-guide audit reported 395 outside samples and 194 crossing
  faces. Review blocked it. The corrected outline passed both tests.
  The native trials use a 32 mm reach to exclude the distant second patch.
- The additional posed G2 acromial deltoid (FMA34682) and G4 sartorius
  (FMA22354) inputs had five and 27 intersecting triangle pairs respectively.
  The original trials stopped at reference validation. A diagnostic copy
  moved only vertices on crossing faces toward their one-ring means by
  35% per iteration. Nine deltoid vertices moved by up to 1.618 mm and
  38 sartorius vertices by up to 0.200 mm. This preprocessing was external
  to Studio. The repaired deltoid penetrated the right scapula and humerus
  with lift off and failed the bounded clearance pass with lift on. The
  repaired sartorius split into two outlines. Its explicitly selected
  saved outline also failed clearance. No failing input was installed.


## Downstream continuity

The combined copy reached six skeletal batches, one Fill and two displacements.
Replacing G2 through G5 detached 60 earlier drawings on those obsolete supports.
There were no cycles. The application checkpoint repair projected 59 drawings
onto their corresponding replacements. Moving the left pectoralis major
interior point failed. Keeping the interior fixed and moving the 77 rim
points 1% toward the average of their two neighbours succeeded. The largest
input adjustment was 0.132 mm before snapping. The isolated study copy at
`build/three-tissues-recovered.anthroforgex` reopened with zero detached
objects, zero blocked ports, all nine stages current and all three Tissues
ready. Reprojection is a reviewed operation. These checks do not certify
the anatomical location of each prior outline.

A guide publication after the On Release pass used to leave the G1 Tissue
sources pending. The guide now schedules affected outputs when their support
arrives. On matching material, use the accepted triangles and barycentric
weights to move a placed footprint. Re-clipping had invalidated the serratus
binding during a 0.5 mm rib edit. A nonrigid change still computes and
audits a fresh displacement. Preserve the material ID only on the same
predecessor and generation with the same ordered contributors, vertex
count and triangle indices. A rigid reuse still requires the original
common-frame test. Manual refresh follows the remaining checkpoints.

On the combined study, the 0.5 mm right hip X translation and its reversal
took 11.02 s and 5.88 s in On Release mode. The matching unmodified input
took 10.57 s and 7.64 s. For the right seventh rib, On Release took 32.63 s
and 24.80 s with the three Tissues, and 15.94 s and 17.36 s on the control.
The combined rib trial kept the existing guide attachments, reached nine
current checkpoints both times and logged no scheduler errors. The control
reported stale-guide messages during the sequence. These are single
observations during compilation. They do not demonstrate the C1 target.


## QuadWild comparison

On the accepted G1 serratus guide, switch the same nine pairs between the
three modes. Disable symmetry, keep the requested budget at 3,500 and
use the pinned QuadWild runtime. Each input had 3,097 FLOW samples.
The application topology evaluator returned these results.

| Mode | Actual guide quads | Topology evaluation, s |
| --- | ---: | ---: |
| Shared | 7,523 | 101.39 |
| Grouped | 7,550 | 93.14 |
| Separate | 7,267 | 103.27 |

The lateral crop in `build/quad-comparison.png` shows the three results at
the same scale. Quad spacing and convergence around the lower slips vary.
All three exceed the target substantially. An equal requested budget here
did not produce equal output counts. The differences alone cannot establish
which grouping best reproduces anatomical flow. This was a G1 comparison,
before the later bones. Keep generated guidance opt-in.

## Validation scope

The focused suite passed 235 tests with 81 warnings. Five Tissue workflow
tests initially called the retired surface command. Their fixture now
draws the same boundary as a Direct Membrane. The original five assertions
ran on the branch after confirming the failures on unmodified local main.

A separate group of topology, skin FLOW, guide attachment and shape
tests had 23 passes and eight failures. The eight also failed on
`9e3ea484` with no current checkpoint for drawing. They are in
`test_skin_topology_capture.py`, `test_tissue_stage_topology.py` and
`test_tissue_shape_workflow.py`. The repository-wide function-length
check listed nine existing functions. The diff-specific AST scan found
no newly added or modified Python functions over 15 physical lines.

## Reversing a manual guide edit

On the recovered copy, returning the right seventh rib by 0.5 mm left
one lower serratus sample 0.094 mm outside the displaced span. Expanding
the whole span failed the bone audit. The bounded retry on a filled guide
now considers contact with an earlier Tissue only. It checks the exterior
by winding number, moves vertices within 15 mm of the contact with a
0.15 mm margin, then repeats the complete audit. It cannot waive a failed
current Tissue, fold, bone check or self-intersection. No successful retry
means the candidate stays unpublished.

With dependent evaluation deferred until support publication, the manual
edit and reversal took 26.235 s and 29.029 s. Both ended with all nine
stages current, all three Tissues ready, no blocked dependencies and no
scheduler errors. The focused retry suite passed 45 tests.

## Waiting for intermediate displacements

An additional On Release run exposed an ordering issue for the 60 repaired
drawings. The skeletal pass can publish G2 through G5 before the intervening
displacements are current. A pending drawing then ran too early on release.
Only schedule automatic Direct Membranes with current support. After each
publication compare the contiguous ready checkpoints before and after the
change. Resume consumers when their support becomes usable, including
checkpoints that retain an unchanged mesh. Explicit single-item evaluations
still report a missing prerequisite.

In the repeat of the 0.5 mm right seventh rib edit, 23 drawings resumed
after the first displacement and 37 after the second. Both the edit and
reversal finished with all 72 drawings ready, nine current checkpoints
and no blocked dependencies or scheduler errors. The two runs took
37.491 s and 29.908 s respectively. The combined example was evaluated,
saved in Manual mode and reopened with all 72 drawings ready.

## Repeated Studio edits and additional direction trials

After fitting, alternate 85% and 100% twice for each Tissue. All twelve
previews and reviews reused the first five Studio calculation states.
Instrumented docking, clipping, region and elevation fitting, ranking,
selection, attachment creation, field solving, fill evaluation, enclosure
construction and replay had zero calls. These timings include concurrent
compilation and exclude saving and construction of subsequent checkpoints.

| Tissue | Warm preview, ms | Further review, s |
| --- | ---: | ---: |
| Rectus | 125–163 | 0.753–0.784 |
| Serratus | 137–182 | 0.912–0.940 |
| Latissimus Piece 2 | 157–210 | 8.628–9.630 |

At the same 3,500-quad request, a shared field from opposite rim arcs
on rectus produced 2,277 samples and 5,831 quads in 94.12 s. A wide
origin and narrow insertion on the latissimus piece gave 4,158 samples
and 10,585 quads in 159.88 s. Both trials preserved shell vertices
exactly. The endpoint choices used height extrema to exercise strip and
fan configurations. They have no independent anatomical validation.
