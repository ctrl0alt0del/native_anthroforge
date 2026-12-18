# Static VCP inflation research

- Task branch `codex/vcp-rest-inflation`, integration branch `main`.
- Started on published 0.6.2 at `f1ce68f8`, 16 December 2026, Europe/Bucharest.
- Scope covers resting muscle and other tissues in one reference posture.
  The user approved merging into local main and building after a successful retest.

## Follow-up after the first release

Constrained Field in `39d26339` provides per-side pins. Implicit Lobes and
Medial Spokes extend the Direct Membrane picker to six choices. Crossing
reports remain advisory. [Equations and measured results](../research/vcp_rest_inflation/field_and_volume_probes.md#production-model-checks)
cover the desktop strip and the downstream displacement checkpoint on a
serratus copy. The follow-up approval covers the six models and pins after
[retesting the four desktop findings](vcp-rest-inflation-qa.md#retest-of-findings-11-to-14).
A Quick build from the merged local main is the delivery target.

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

## 17 December implementation

Edge Band is the new default. Beta reuses propagated directional progress. Superellipse
uses an arrow-aligned projection on a single strip. Screened Poisson pins all boundary
loops before solving on the base. The [architecture](../architecture_vcp_inflation.md)
and [workflow](../direct_membranes.md) describe limits, units and controls. The reader
and writer validate each scene's authored and accepted modes before loading geometry.
Project open reports the offending VCP and leaves the current document in place.

Source checks used Python 3.12 and the packaged 0.6.2 native and AVBD runtime because
the local development DLL lacked a required bone-skin entry point. The expanded
135-test run passed. One earlier run found four automatic skeleton tips instead of
three in the coarse guide fixture. Its baseline, standalone retry and complete rerun
passed. The new Beta endpoint test also passed. Both headless examples completed
with no job errors after adjusting the layered example to grow outward and bounding
endpoint roundoff in Beta. The saved example reopened with ten objects.

The offscreen Qt inspector selected all four laws, edited one numeric parameter on
each and produced ready geometry with no QML warnings. A rejected desktop open showed
the named error and released its temporary lock. A final 102-test subset passed
after the endpoint and two-sided admission checks. All functions in the 29 changed
Python files are within 15 lines. Ruff found 16 pre-existing line-length warnings
and no new warnings compared to the original files. No portable build or publication.

## 17 December source qualification

The [reproducible measurements](../research/vcp_rest_inflation/qualification.md)
cover the four laws on a common strip and the three applicable methods on five saved
footprints. After sharing connectivity and equal-length screened solves within each
job, all 369,936 side heights matched the initial four-law implementation exactly.
The native check found crossings on serratus anterior and sartorius. Keep the
existing on-demand geometry check and avoid automatic depth changes.

Added cancellation checks around numerical work. Direct Membrane rejects grid
control initialization through direct edits, reset and preview. Tests cover
freshness, manual save and reopen, source replacement in both directions, the
independent A field, formula-driven width and advisory inspection.

The final branch run passed 167 tests. Ruff passed on the files changed in this
qualification step. All functions in the 31 Python files touched by the rework
fit the 15-line limit. All newly linked local documents and scripts resolve.
An isolated combination with local main at `7a65ea9f` passed 104 tests including
mesh fit, welded guide rims, queue integration and automatic skin updates. The
desktop check used the application Qt style and an offscreen inspector. Four
model changes and four numeric edits produced ready geometry with zero QML warnings.
An unsupported project kept the active document and left no temporary lock.
The source branch remains separate. No application build, install or publication.
Intrinsic cross-sections for curved and branching sheets remain deferred.

## 17 December manual QA

The [desktop and regression report](vcp-rest-inflation-qa.md) records ten open
findings on `3545581e` and compares them with the earlier `fdcf1ef4` code where
possible. Prioritize the retained-loft save failure, paint side selection and
preview drag transaction. Keep the archive rejection policy. This pass changed
documentation only. No fixes, merge, build or publication.

## 17 December fixes and integration checks

Commit `50adf286` addresses the ten [QA findings](vcp-rest-inflation-qa.md).
The closed-rail check now includes inactive sides. Activating a directional law
requires its arrows. Copying settings preserves destination strokes and the brush
uses the inspector side. Preview scrubs submit on release without opening a history
transaction. Downstream evaluation preserves the side and error from the failed law.
Automatic startup framing uses camera restoration. Manual framing still persists.

The fixes branch passed 41 targeted tests. The combined tree with local main
`7a65ea9f` passed 207 distinct checks across membrane construction and inflation,
guide layers, skin updates, retained shapes, mesh fit, editing and camera behavior.
One check initially lacked the captured unit-sphere tables in the isolated test
directory. After extracting those files from the same tree, all 12 tissue shape
checks passed. Both source desktop runs passed the ten reproductions. The
numerical bounds guard and strict project admission remain in force. Use Branch
Builds **Current branch** on merged main for the approved Quick build.
