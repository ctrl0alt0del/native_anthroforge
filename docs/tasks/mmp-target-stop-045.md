# MMP curve target stopping in 0.4.5

- Task branch: `codex/mmp-target-stop-045`
- Integration branch: `main`
- Starting revision: `5c2276dfa607e597e6a9cd7cd83d547dc5c34953`
- Status: complete; installed 0.4.5 and integrated into main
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
The final development gate stops at 374 unrelated repository lint findings. Production
qualification on all 48 skeleton-guide pairs passes lengths, endpoints and supporting
faces across 240 evaluations. All 240 coordinate arrays are identical to the saved shipped
reference. All 30,240 supporting spans contain their endpoints. Five deterministic shuffled
repetitions of 48 pairs use CPU affinity 0 and a warm-up, with the same original mesh and
face-centroid endpoints. Timings include production projection, evaluation and face extraction;
they exclude mesh creation. They measure this machine and workload, not a universal guarantee.

| Distance band | Original median (ms) | Corrected median (ms) |
| --- | ---: | ---: |
| All | 267.356 | 41.376 |
| Short | 265.058 | 0.625 |
| Medium | 267.444 | 19.104 |
| Long | 268.341 | 108.226 |
| Very long | 267.640 | 224.455 |

The complete package is staged from the existing qualified 0.4.5 distribution, replacing
only its primary native DLL plus documentation/build identity. The executable, Qt runtime
and independent AVBD bundle are unchanged. With a clean PATH and no developer Python/Qt
settings, the relocated package passes doctor, creates four GEODESIC curves on the original
guide, saves/reopens them, and preserves exact path coordinates and supporting-face arrays.
Normal desktop smoke opens that saved copy with zero warnings; its 2160x1350 capture was
visually inspected for normal skeleton/project display. This is startup evidence, not an
interactive curve-editing usability assessment. The original project is unchanged.

The user closed the running app before promotion. The complete distribution is installed
at the canonical 0.4.5 path, and the matching source archive is refreshed. Installed-path
doctor, saved-project inspection and normal desktop smoke all pass. The delivered DLL hash
matches the qualified binary. Source ZIP integrity, unique members and corrected-source
content pass. The original project SHA-256 remains
`91f421f3bccc2d1174a5d497be4c9471d15584dfe9241fbb190840adde5c1f6c`.
Implementation commit `f37c48e5` is integrated into main through `e2df6052` and pushed;
the final delivery record follows in the same task history. No product-code work remains.
Raw qualification inputs/results and the inspected screenshot are local release evidence
under `dist/0.4.5/mmp-target-stop-qualification`; they are not bundled into Git.

The qualification scripts use Python 3.12, NumPy 1.26.4, the source checkout on `PYTHONPATH`,
and `geodesic-benchmark-20261203` for the original endpoint/reference data. Run
`qualify_mmp.py <absolute-DLL-path> <output-label>` to reproduce the geometry checks and
five timing repetitions. `qualify_package.py` accepts `ANTHROFORGE_QUALIFICATION_PACKAGE`
to select a complete distribution, using a project copy for authored test curves.

## Recovery inputs

Use the existing source checkout and `build/skin-pipeline` Release native build. Python,
Qt and build tools are in `E:/development/anthroforge/.venv` and `.tools`. Keep temporary
outputs in `E:/development/anthroforge/build/mmp-target-stop-045`.
The project is `dist/0.4.5/58-bone skeleton - SCP only.anthroforge` under the main directory.
The previous benchmark's queries, paths and input hashes are in
`dist/0.4.5/geodesic-benchmark-20261203` there; these large local inputs are not in Git.
