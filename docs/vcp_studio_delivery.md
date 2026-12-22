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
The three anatomical release checks are pending.
