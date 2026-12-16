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

## Next action

Review the research for integration. The first proposed implementation experiment would
measure both interfaces on the exact Direct Membrane evaluator using supplied reference
geometry. That work would require a separate implementation task.
