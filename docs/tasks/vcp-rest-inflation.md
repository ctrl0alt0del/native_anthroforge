# Static VCP inflation research

- Task branch `codex/vcp-rest-inflation`, integration branch `main`.
- Started on published 0.6.2 at `f1ce68f8`, 16 December 2026, Europe/Bucharest.
- Desktop research complete, pending integration approval. Scope covers resting muscle and other
  tissues in one reference posture. No application change, animation or force model.

## Decisions and evidence

Direct Membrane combines a common boundary field with optional longitudinal depth.
An earlier mesh fit used a different chart. Separate placement from thickness before
comparing methods. The local mesh-to-VCP task and its five saved shape probes are
historical evidence. No reference geometry belongs in this branch.

## Findings and verification

The [research report](../research/vcp_rest_inflation/README.md) separates backing,
occupied thickness, regional distribution and optional volume control. Test the current
power, local edges and per-branch overrides before introducing another global solver.
These are recommendations. No production method or default changed.

Reviewed the source capability policy, direct Membrane path, native weights and older
computational history. [Five-footprint analysis](../research/vcp_rest_inflation/experiment.md)
covers 13 model variants and two spatial block sizes. The existing power is a useful control.
The experiment measures conditional thickness, leaving placement and closed-shell validation
open. Reproduction, dependencies, local inputs and hashes are in the analysis.

Windows reproduction matched all 130 CSV rows. Square-grid area, stiffness, distance,
coverage masks, constant field recovery, held-out value perturbation, analytic section
integrals and spherical shell checks passed. Checked internal link targets and matched
64 external URLs against search results. Some articles had only abstract or excerpt
access. Local Chrome inspection and interaction checks covered desktop and mobile layouts
of the [examples](../research/vcp_rest_inflation/explorer.html) and a local combined reader.
No AnthroForge GUI, application suite or packaging run. The combined reader is a local
convenience export in the main project's build/vcp-rest-inflation folder, outside Git.

## 17 December continuation

The [model and processing chapter](../research/vcp_rest_inflation/pipeline.md) records the
current path reviewed against local main `7a65ea9f`, six worked strip examples, the proposed
modifiers and the distinction between inflated rest, finished tissue and final skin.
The [style study](../research/vcp_rest_inflation/stylization.md) records two matched
lineups, ten additional references, regional recipes, a torso relief comparison and
the paired section. Keep amount, shape and visibility independent. No new default or
production mode was approved. The [interactive appendix](../research/vcp_rest_inflation/style-study.html)
uses remote public render previews and local section math. No reference assets are committed.

Recomputed the 24 tabulated strip outputs independently with a sparse five-point operator
and Simpson integration of the linear interpolants. All matched at the displayed precision.
Verified the five section presets and 162 clearance and protection cases. The earlier
Chrome checks of the local visual study covered all 14 images, selectors, sliders, keyboard
input and viewport widths of 320–1360 px. The tracked copy adapts footer links. Checked
Markdown tables, internal files, anchors and the locally refreshed combined reader.
These are documentation and synthetic geometry checks. No application tests, build
or release packaging were needed.

## 17 December architecture draft

The [design proposal](../architecture_vcp_inflation.md) keeps the shared rest path
and isolates per-side scalar height laws on Direct Membrane. The original draft
recommended a parity-first migration. The decision below supersedes that recommendation.
The implementation remains unchanged. Two newer main-only integration details are
called out for the mesh-fit handoff and paired welded panels.

Correction to the first report: the layered guide decision retired pairwise stacking.
The current graph takes final from intrinsic, then composes contributors on a shared
checkpoint. A stale test invoked a removed parameter before reaching its rest assertion.
Separate tests now check the actual edges and rest-only invalidation. The earlier
single-container assertion also conflated archive admission with tissue record identity.
The tests now check supported container versions and reject a legacy VCP kind independently.

Python 3.12 checks passed for all 19 selected dependency, tissue contract, guide queue
and retained-record cases. Ruff passed on both test files. The shared editor dependency
test passed. The repository-wide function length test reported ten existing violations
on this branch, all outside the changed files. No application build, GUI or numerical
parity run was performed for the design draft.

## 17 December release scope and readiness

The user confirmed replacement of Direct Membrane Normal and Longitudinal with all
four first-release models, Edge Band, Beta, Superellipse and Screened Poisson. Keep
valid Anchor, Fiber and retained surface modes. Reject an unknown or unsupported
strategy before adopting a project and identify the affected VCP to the user.
No conversion or load fallback. Edge Band is the proposed arrow-free creation default.

On a Direct Membrane fixture serialized through `storage.document_state`, the current
decoder rejected `RADIAL` on authored A. The same edit on inactive B or in any of
the three accepted material records passed. Removing the mode had the same outcomes
because `TissueInflation` supplied `DISTRIBUTED`. An unknown ID failed generically.
Desktop open also needs the specific reason in its failure message.

The [offline check](../research/vcp_rest_inflation/experiment.md) covers a synthetic
strip and five local footprints. All five screened solves passed the residual test.
29 of 95 cuts lacked one open chain. This puts section correspondence ahead of
further shape tuning. The provisional u values differ in origin from live arrows.
All 22 selected existing tests passed. Ruff passed on the offline script. No production
code, saved project, GUI build or packaging changed in this readiness review.

## Next action

Start with failing project admission tests and the shared source policy, then prove
section correspondence on real Direct Membrane jobs. Integrate all four laws,
reader, writer, presets, controls and preview together before releasing. See the
[implementation sequence](../architecture_vcp_inflation.md) for the test matrix.
