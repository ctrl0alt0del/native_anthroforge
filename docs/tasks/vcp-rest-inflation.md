# Static VCP inflation research

- Task branch `codex/vcp-rest-inflation`, integration branch `main`.
- Started on published 0.6.2 at `f1ce68f8`, 16 December 2026, Europe/Bucharest.
- Desktop research, in progress. Scope covers the geometry of resting muscle and other
  tissues in one reference posture. No application change, animation or force model.

## Decisions and evidence

Direct Membrane combines a common boundary field with optional longitudinal depth.
An earlier mesh fit used a different chart. Separate placement from thickness before
comparing methods. The local mesh-to-VCP task and its five saved shape probes are
historical evidence. No reference geometry belongs in this branch.

## Verification and next action

Reviewed the source capability policy, direct Membrane path, native weights and older
computational history. [Five-footprint analysis](../research/vcp_rest_inflation/experiment.md)
covers 13 model variants and two spatial block sizes. The existing power is a useful control.
The experiment measures conditional thickness, leaving placement and closed-shell validation
open. Reproduction, dependencies, local inputs and hashes are in the analysis.

The Windows run completed. Square-grid area, stiffness, distance, coverage masks, constant
field recovery and held-out value perturbation passed. Finish literature synthesis,
recommendations, links and independent numerical review. No app build planned.
