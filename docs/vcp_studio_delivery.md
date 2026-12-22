# VCP Studio delivery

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
vertices. Steering remains opt-in pending inspection of the final quads.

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
