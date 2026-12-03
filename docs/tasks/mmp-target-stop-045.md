# MMP curve target stopping in 0.4.5

- Task branch: `codex/mmp-target-stop-045`
- Integration branch: `main`
- Starting revision: `5c2276dfa607e597e6a9cd7cd83d547dc5c34953`
- Status: implementation and release qualification in progress
- Last updated: 2026-12-03, Europe/Bucharest
- Active writer: desktop Codex chat; no delegated writers

## Outcome and acceptance

Correct MMP point-to-point curve stopping while retaining version 0.4.5, exact paths,
face-interior endpoints, supporting triangles, equal-length history preference and
disconnected-surface diagnostics. Deliver the complete qualified package to
`E:/development/anthroforge/dist/0.4.5/AnthroForge.dist` and refresh
`E:/development/anthroforge/dist/AnthroForge-0.4.5-source.zip`.

## Mechanism and decision

`guided_geodesic.cpp::solve` passes `GEODESIC_INF` with the destination list. The vendored
MMP `check_stop_conditions` first requires the queue distance to reach that value, so
finite destination checks are suppressed and every curve segment propagates over the
whole component. Passing zero enables the existing destination-coverage condition.
All curve and history-retrace callers share this solve function. Exact section-footpoint
searches inspect seam windows/ambiguity, and sampled section fields cover the surface;
their different contracts remain unchanged.

The prior benchmark on the user's 13,009-vertex layer-0 guide demonstrated equal path
lengths for 48 pairs with five repetitions. The face-targeted prototype reduced median
solve time from 219.73 ms (shipped evaluator) to 36.50 ms, and short-query medians from
218.50 ms to 0.579 ms. These are prototype measurements, not yet production qualification.
The alternative VTP reference returns distance fields without path traceback; FlipOut
changes global-shortest-path behavior. Neither is needed to remove this failure mechanism.

## Verification and next actions

The new planar-grid regression fails on the delivered old DLL as expected: nearby
paths take 28.68 ms versus 28.00 ms for distant paths after warm-up. It requires a broad
4x local-query advantage and independently checks exact lengths and supporting faces.
The production solve now uses the existing target check. The rebuilt native CTest suite
passes all four tests. The guided Python selection reports 18 passed and nine failures;
the original delivered DLL reproduces the same nine failures plus the new performance
regression (17 passed, ten failed). Changed-file Ruff and the 15-line function check pass.
The full development gate stops at 376 existing repository lint findings. Production
qualification on all 48 skeleton-guide pairs passes lengths, endpoints and supporting
faces across 240 evaluations; its median is 41.38 ms. A fresh baseline and packaged
CLI/GUI checks are still in progress. The complete distribution has been staged.

1. Add and demonstrate a local-versus-distant propagation regression against the old DLL.
2. Correct the shared curve solve, rebuild native and run relevant geometry/lifecycle tests.
3. Repeat the 48 original-guide queries through the rebuilt production evaluator.
4. Stage the complete 0.4.5 distribution, qualify packaged CLI/GUI behavior, promote,
   refresh the source archive and integrate/push the result.

## Recovery inputs

Use the existing source checkout and `build/skin-pipeline` Release native build. Python,
Qt and build tools are in `E:/development/anthroforge/.venv` and `.tools`. Keep temporary
outputs in `E:/development/anthroforge/build/mmp-target-stop-045`.
The project is `dist/0.4.5/58-bone skeleton - SCP only.anthroforge` under the main directory.
The previous benchmark's queries, paths and input hashes are in
`dist/0.4.5/geodesic-benchmark-20261203` there; these large local inputs are not in Git.
