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

Remaining gates include occupied support recovery, combined construction,
ordinary inspector interaction, final topology, performance and packaging.
The release remains unqualified.
