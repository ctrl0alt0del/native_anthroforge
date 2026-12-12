# Combined Qhull implementation for 0.5.3

Branch `codex/combined-qhull-053`, based on published main `6498a9b3`.
Desktop, 12 December 2026. [Specification](../specification_combined_qhull_passes.md).

The owner confirmed sibling-only membership, one hull including generated
mirrors, maximum effective patch density and regeneration after each edit.
The two local T-pose projects have 15 authored chest sources under 14
parents, producing 27 physical inputs. Keep those originals unchanged.
Use a detached test fixture with shared parentage.

In progress. Extract the numerical tree, verify warm multi-mesh extension
and ancestry, integrate authoring and persistence, then qualify the result
before tagging main and building 0.5.3. The installed 0.5.2 runtime and
source archive are available locally. No application checks completed yet.

First implementation checkpoint. The operation compiler, worker, receipts,
membership commands and file codecs are in place. A detached 41-input
replay succeeded through the combined chest and two clavicles (14
operations, 33.37 seconds). Separate extensions stopped at a disconnected
join after 64.49 seconds. The initial focused test run passed 50/62.
A failing box root reports "No sharp seed edges to protect". Compare
with baseline. Still pending UI, correspondence, resume, storage and
release qualification. No changes to the user's projects.

Desktop and recovery checkpoint. Added Guide settings, direct tree actions
and modal, assembly review, lifecycle and numerical tests. Twelve new
tests passed. On main 6498a9b3 the same 12 baseline tests failed with the
installed solver. A capsule-root application session successfully replaced
the pass after adding each of two small boxes. Mouse add, keyboard move,
Escape and a differing selection were exercised with no QML warnings.

The measured detached chest run completed in 33.19 seconds with 1,212,211,200
bytes peak sampled aggregate worker RSS. Both checkpoint replays matched
every final checkpoint file byte-for-byte. The separate control failed at
the same disconnected join after 68.27 seconds. All 37,530 combined faces
have support. Audit reported closed, valid, no intersection pairs. The front,
side and section plots show a continuous surface across the sternum and rib
spaces. Refined the radial correspondence to test triangle cones including
coplanar and shared edge cases. This maps the remeshed seed to physical
hull triangles. It does not record the native remesher's internal edits.

Next verify wider regression results, edge cases and release packaging.

Implementation is complete for the sibling-only 0.5.3 scope. See CH-106 in
[computation history](../computation_history.md). Reproduce the warm replay
from the project environment with the source tree on PYTHONPATH. Invoke
`tools/check_combined_qhull.py PROJECT RUNTIME OUTPUT` with the local
T-pose skeleton and an installed AVBD directory. Use a fresh output folder
for each run. Add `--separate` for the control and `--resume OUTPUT --boundary 12`
or `--resume OUTPUT --boundary 13` to repeat the two restore checks.

All 23 focused tests passed, including an edit during a running job, retention
of a prior accepted guide after failure, assembly import, parent deletion
and reconstruction snapshots. The standalone runtime discovery tests passed
without the temporary runtime substitution used for numerical tests. The
native window check also rejected a stale chooser and removed an assignment.
Guide settings distinguish the applied 1.0 density from the pending 1.2 in
a second capsule fixture. An explicit rebuild applied 1.2. Reopen scheduled
no guide job and a repeat rebuild restored two checkpoints. Checked changed
Python function lengths, changed lines with Ruff, documentation links and
whitespace. The user projects and unrelated working copies stay unchanged.

No end-to-end moving anatomical landmark study was performed on the
detached chest. Its geometry replay exercises the native extension, face
support and checkpoint state. The application workflow and attachment
tests use separate fixtures. Cold multi-input seeding is unsupported.
The separate chest replay did not produce a final surface for comparison.

Wider regression run with the installed AVBD bundle and native library
passed 132 cases and failed 19. Compared test IDs against two control runs
on main 6498a9b3. The failure sets match exactly. Eighteen cases lack a
current root guide and one lacks the accepted sheet asset. The box fixture
reported a sharp-edge seed error. Affected suites cover guide layers,
assembly, anatomy tree, skeletal enclosure, tissue routing and mirror lofts.
These baseline failures remain unresolved. This is Quick build scope.
After integration publish the annotated 0.5.3 tag, run Branch Builds Quick
on that main revision and check the delivered executable and source ZIP.
