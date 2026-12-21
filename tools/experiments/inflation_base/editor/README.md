# VCP Studio

This is a browser experiment for the [Membrane specification](../../../../docs/specification_membrane_inflation_base.md#guided-reconstruction).
It runs on the host PC against a private copy of the loaded document in memory.
No step writes to an AnthroForge project. The earlier batch studies used saved
NPZ captures. Studio computes a fresh footprint and fit from your selection.
An existing project footprint is available as an explicit second route.

## Start

Double-click [Start VCP Studio.cmd](../../../../Start%20VCP%20Studio.cmd) on
the host. Open [the local editor](http://127.0.0.1:8746/) or use the LAN
address printed by the launcher on a phone connected to the same network.
Keep the host awake. Use a trusted private network. This experimental HTTP
service has no login. Anyone on the permitted subnet can inspect atlas
geometry and submit jobs. Files selected on a phone go to the PC.

The launcher reuses a running instance. If an older Studio without rim
correction occupies the default port, the launcher leaves its drafts open
and uses port 8747 instead. Follow the printed URL. Append
`?mesh=FMA13375` to open the right pectoralis minor.
On a new start it binds loopback
and the first private IPv4 address with a default gateway when available.
Pass `-LocalOnly` for loopback only or `-Lan 192.168.1.72/24` to select a
specific local interface and client subnet. Use `-Port` for a separate
instance. Logs are in `build/inflation-base/editor`. To stop the service,
end the editor's Python process tree identified by the launcher in Task
Manager. Restart to change the binding or pick up Python changes.

### Inputs on this workstation

- Repository Python 3.12 environment with the [study dependencies](../README.md)
  and a checkout containing the application mesh fitting modules. This
  experiment used revision `9e3ea484` from the main worktree. The launcher
  discovers the first compatible worktree or accepts `-Application <path>`.
- Matching native library and AVBD runtime from
  `dist/0.6.3/AnthroForge.dist/anthroforge/_runtime`. Override with `-Runtime`.
- `-Data` defaults to the adjacent `bodyparts3d` directory. It must contain
  `skeleton-v3/BodyParts3D-T-pose-56-Muscle-Groups-0.6.2.anthroforgex`,
  `surface-muscles/Revised-sources.csv` and the associated `surface-muscles/stl`
  files. [Checkpoint identities](../CHECKPOINTS.md) are checked on startup.
- Three.js 0.182.0 is served locally. The existing placement lab installation
  works. On a fresh checkout run `npm install --ignore-scripts` in this
  directory. The optional **Author from scratch** link opens the earlier
  placement lab if installed. It uses its own study data and file format.

## Guided reconstruction

1. **Mesh.** Start with acromial right deltoid, first piece, G2, study pose.
   Search by name, region or FMA identifier. Enter loads the first match.
   For a local OBJ, STL or PLY, choose units and up axis before choosing the
   file. The size limit is 64 MiB. The viewer isolates the selected piece
   after cleaning and seam splitting. Allow repairs explicitly if needed.
2. **Placement.** Inspect the working graph and full-resolution target.
   Use **Whole** to see the support. Move the mesh center to a guide point,
   change rotation or scale, or pin an individual MCS control to the guide.
   Moving the center clears individual pins. Apply placement before clipping.
   Docking moves the graph and deforms the reference using its own geodesic
   weights. Check the reported displacement and the **Before docking** layer.
   Stage G0 contains the torso. G1 adds the head. G2 adds the arms and
   shoulders. G3 adds hands. G4 adds pelvis and legs. G5 adds feet.
3. **Footprint.** **Find footprint** generates candidate regions. Select a
   region, inspect warnings, and use Include, Exclude or Keep tip followed
   by a tap on the guide. A disk without holes is required by this fitter.
   If the outline splits, try the checkpoint before an obstructing structure
   appeared. For eight matching first pieces the placement panel also offers
   **Use saved project footprint** on its original checkpoint. Try the right
   serratus anterior on G1. Go back to generate an editable automatic outline.
4. **Elevation.** Compare footprint A, fitted base B and reference. If a
   correction passed, select **Missed ray** or **Layer jump** to zoom in.
   Switch **Correct sharp rim turns** off and on to inspect the difference
   from the same camera angle. Select the turn again to clear its marker.
   Use **Focus** to see the whole base. To see the raw fit, disable both
   rim correction and interior smoothing and remove any handles.
   Tap B to add a local handle. The wheel adjusts
   N in 0.5 mm steps. Unlock tangent movement for horizontal U and vertical V
   drag. On a phone use the three numeric inputs. Each additive displacement
   fades smoothly with shortest edge distance on A. Update the base and inspect
   the change in ray coverage and maximum rim motion. A projection or fold
   rejection requires a revised outline, placement or handle.
5. **Inflation.** The editor tests the construction presets and selects
   from a shortlist. **Compare** synchronizes rotation, zoom and pan on both
   surfaces. **Overlay** restores the individual layers. Adjust rim height,
   smoothing and optional measured detail. The menu shows raw candidate errors.
   The measurements above it reflect the current checked, filtered shell.
   If reduction fails, clear the reduction option in Elevation to use the
   full mesh.
6. **Customize.** Sliders preview an individual using the frozen neutral
   shape. **Update preview** checks the shell and refreshes measurements.
   **Restore neutral** resets morphology. **Validate guide** uses the current
   sliders and performs the shell and full guide checks, including clearance.
7. **Result.** Inspect the incoming guide, initial proposal and corrected
   guide. Download the shell or guide as an OBJ in mm, or download the
   `.vcp.json` recipe. **Open recipe** restores customization without the
   source mesh. It requires the same guide topology and positions. **Last
   recipe** keeps the last successful download available in the current tab
   while you revise the draft. Save before reloading or closing the page.

Back, Undo and Redo operate on computed previews. Editing after returning
discards the redo path. A rejected operation leaves the previous draft
available. Cancel abandons a response. A native calculation already running
may finish before another job starts. The host serializes geometry work
and keeps 36 recent draft snapshots across clients. The tab retains up to
22 earlier previews. Expired or restarted sessions require reopening a
recipe or reselecting a mesh.

## What is automatic

The catalogue has 437 named sources here. Fifteen have study-specific pose
rules in [six_batch.py](../six_batch.py), including some identity transforms.
An uploaded file can use one of those mappings only on a byte-for-byte
match in the original mm and Z-up frame. Other uploads start in their own
coordinates. Placement is the author's responsibility. A suggested guide
is a starting point. An atlas identity alone cannot establish an attachment.

The fitting path uses indexed clipping, projection and depth estimation.
The [base filter](../SMOOTHING.md) starts at one projected edge length with
a fixed rim. The [reduction screen](../SHAPE.md) operates on the scoring
target. It keeps the original for the final surface comparison. A change
in hit count is reported. Optional detail blends the measured height only
at valid single intervals on both surfaces, fading away near the rim.

Each compatible family contributes a default and up to 32 sampled parameter
sets. The [bank](../preset_bank.py) estimates depth for each. The best per
family and five lowest profile errors proceed to geometric comparison.
Among non-crossing candidates, lower shell p95 wins with bending as a
tie-breaker. The starting rim is 0.1 mm. Raised thickness fades by 30% of
the reference radius. Smoothing uses a half-edge length over the outer 50%.
[Falloff evidence](../FALLOFF.md) explains why the guide needs a separate
transition beyond the tissue rim.

The recipe records footprint parents and barycentric weights, oriented
incident triangles, local displacement and inflation directions, graph,
profile values, neutral thickness, station and morphology. It stores the
filtered neutral field once. The surface is recomputed from these values.
Gain scales the entire field. The other trial controls use smooth weights
along a principal-axis station. These responses are experimental. Graph
branches do not yet define regional hypertrophy. Live previews send only
the new outer vertices. Full checks still require native work.

## Verification

Tests used the [six-checkpoint project](../CHECKPOINTS.md) with its recorded
SHA-256 unchanged. Measurements below are for the first piece at neutral
settings. Shell p95 is the larger of the two directed 95th percentiles using
20,000 sampled points per direction. The volume is relative to the posed
target. Guide success measures clearance and geometry separately from fit.

| Original runs with rim correction off | Shell p95 | Volume | Guide audit | Max clearance correction |
| --- | ---: | ---: | --- | ---: |
| Acromial deltoid, G2, automatic outline, Medial Spokes #18 | 7.66 mm | −9.57% | Passed | 11.11 mm |
| Serratus anterior, G1, saved footprint | 2.74 mm | −7.42% | Passed | 3.19 mm |

Additional browser checks covered right infraspinatus, separate STL and
aligned OBJ uploads, component selection, docking, brush edits, handle
edits and history, Screened Poisson, live morphology, both OBJ exports and
recipe replay. A 390 × 844 Chromium viewport exercised the LAN address from
the host. Physical phone connectivity depends on the network and firewall.

Reloading both exported OBJs from the aligned upload showed closed,
edge-manifold surfaces with zero detected self-intersections. The shared
guide replay now takes a checkpoint argument. At its original G2 default,
all ten [falloff](../FALLOFF.md) proposals and corrected guides reproduced
the saved coordinates within 0.0000001 mm.

### Selective rim correction

Previously every fitted rim depth was fixed, including estimates for missed
rays. Increasing interior smoothing could never correct those points. In a
control on six isolated misses on the G0 pectoralis minor, interpolating
indiscriminately increased local mean error at three sites. Studio now
keeps the original fit and computes a second candidate once. The selection
is on by default. The [rim code](rim.py) uses these experimental rules.

1. Inspect turns of at least 45° that grew by at least 25° from A to B.
   Start with the sharpest. A move reserves its two neighbors on each side
   so later moves cannot change the inspected turns.
2. Interpolate an isolated missed ray between two single intervals using
   projected edge lengths. For measured points, probe each incident edge
   at 65 positions. A first-hit change larger than half a median projected
   edge must coincide with a gap above that size in a multi-interval probe.
   Here the candidate is the closest source point to the interpolated 3D
   chord position. A finite probe grid can miss narrow gaps.
3. Limit movement to 1.5 median projected edge lengths. Require a reduction
   of at least 10° at the center, lower sum of squared turns over the three
   affected corners and no higher peak turn there. Sample both incident
   edges at 65 positions each against the full-resolution posed surface.
   Both mean and p95 must decrease and the maximum must not increase.
4. Retain a simple, consistently oriented projection with at least 20% of
   each original projected triangle area. Reject any base intersection.
   The interior filter pins the selected rim. Then Studio applies the user
   handles and remeasures the rays. Corrections and reported local metrics
   precede handle edits. Export stores the selected vectors, directions and
   setting. Existing recipes replay their stored fields unchanged.

The eight [baseline cases](../preset_geometry.py) plus G0 right pectoralis
minor used the same original [study captures](../CHECKPOINTS.md). Comparing
the same full-resolution reference, one-edge smoothing, checked reduction
and neutral profile settings produced the following results. Of 21 candidates,
seven passed, ten failed the quality check, two failed geometry checks and
two overlapped an earlier change. Four fits retained their exact rim.

| Case | Accepted changes | Shell p95 off → on (mm) | Guide result with either setting |
| --- | ---: | --- | --- |
| G0 pectoralis minor | 2 | 2.5353 → 2.4825 | Passed |
| G1 pectoralis minor | 1 | 2.3522 → 2.3517 | Passed |
| G2 acromial deltoid | 2 | 7.6613 → 7.6313 | Passed |
| G1 saved serratus anterior | 1 | 2.7403 → 2.7405 | Passed |
| G1 saved external oblique | 1 | — | Clearance stalled |
| G1 saved rectus abdominis, G2 saved infraspinatus, G1 sternocostal part of right pectoralis major (FMA79979) | 0 each | Unchanged | Clearance stalled |
| G4 saved sartorius | 0 | Unchanged | Bone validation failed |

Unchanged inputs were evaluated once. The local checks cannot guarantee
lower whole-shell error, anatomical correctness or a valid checkpoint.
On G0 the two turns changed from 95.52° to 1.46° and from 68.46° to 9.22°.
Both settings selected Beta #10. Relative volume changed from −9.24% to
−9.32%. Both passed the native guide audit.

### Run the checks

With Studio running, use PowerShell from the repository root. Set `$app` to
the application checkout described above and use the active port below.

```powershell
$python = (Resolve-Path .venv/Scripts/python.exe).Path
$lab = (Resolve-Path tools/experiments/inflation_base).Path
$env:PYTHONPATH = "$app/src;$lab"
$env:ANTHROFORGE_NATIVE_LIBRARY = "$PWD/dist/0.6.3/AnthroForge.dist/anthroforge/_runtime/bin/af_native.dll"
$env:VCP_STUDIO_URL = 'http://127.0.0.1:8746'
Push-Location $lab
try { & $python -B -m editor.checks -v } finally { Pop-Location }
```

The prototype handles one disk from one component against an existing
checkpoint. It has no general Fill Region builder, simultaneous VCP stack,
native project writer or guarantee of a valid fit for every mesh. Reopening
an exported recipe restores the evaluated construction for customization.
Revising the footprint or choosing another preset requires the source.
Automated safety checks cannot decide whether a muscle belongs in a location.
