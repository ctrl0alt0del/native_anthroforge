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

The launcher reuses a current instance. When an older Studio occupies the
default port, the launcher leaves its drafts open and checks the next port.
Follow the printed URL. Append `?mesh=FMA13375` to open the right pectoralis
minor. On the study PC, append `?example=rectus` or `?example=serratus` to
open the [morphology examples](#definition-and-regions) at Step 6.
Use `?example=latissimus&step=2` for the editable Fill Region or
`?example=latissimus` for the full reconstruction and side-by-side view.
Use `?example=latissimus&notch=draw` to close the scapular notch yourself
or `?example=latissimus&notch=closed` to replay the stroke and fit.
These examples run the same operations as the panels. Use the numbered
steps to return to the original inputs.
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
   shape. **Definition** amplifies existing relief. Open **Regional
   hypertrophy** to **Add band** or **Pick spot on VCP**. Tap the outer
   surface to place a spot. Select a region to adjust its strength and
   extent, move it or remove it. The gold line or dot marks its center.
   Close the section to hide the mark. Toggle **Neutral** above the model
   to compare without changing the settings or camera. Measurements describe
   the last checked edit. **Update preview** checks the shell and records
   a history step. **Restore neutral** clears all edits, including regions.
   **Validate guide** checks the shell and guide with the current sliders.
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

## Drawing on the footprint

In Step 3 a directional projection is ready for painting. For an automatic
or saved clip, choose **Edit guide faces** on the desired region. This makes
an editable copy. The initial mask uses faces with more than half their area
covered by the clip. If this produces a disconnected or invalid disk, Studio
tries nearby coverage thresholds and shows the resulting area. Undo restores
the exact clip. The existing Include, Exclude and Keep tip actions still
recompute the automatic outline. In Placement, **Paint a footprint from
scratch** starts with an empty selection on the current guide. Fitting still
requires the anatomical reference.

- **Add brush** and **Erase brush** accept a tap or drag. The radius is in
  mm. Each hit selects its triangle and spreads across shared edges up to
  the radius, using distances between face centers through edge midpoints.
  The cursor circle indicates scale. The actual selection follows the surface.
  Erase from a boundary to avoid punching a hole.
- **Close notch** shows the boundary vertices. Drag between two dots across
  the opening. Rotate or zoom beforehand to separate overlapping edges. The
  tool snaps the ends in the viewport and favors unselected guide edges near
  the stroke. It splits the exterior at that path and adds the smaller area.
  This does not create new guide geometry. Coarse triangulation limits how
  closely a curved stroke can be followed.
- Select an active tool again to rotate. One successful stroke is one undo
  step. An invalid stroke leaves the previous disk intact. **Fit base B**
  uses the painted disk, including faces beyond the original facing cutoff.
  Orange faces on a projection error flag the original directional exclusions
  for inspection. They are not a proof of which faces prevented fitting.

The [editing operation](painting.py) runs at construction time. For an
edited directional disk, [projection refitting](refit.py) first tries to
keep the original chart close in axis and divergence. The experimental
objective weights divergence by a 170 mm lever arm and uses a 0.07 margin
on unnormalized face constraints. These are human-scale study values.
The candidate must pass projection and shell checks. A failed candidate
triggers a full projection search on the same edited disk. No painted face
is dropped to satisfy a projection. Saved recipes contain the resulting
material bindings and fields. Stroke history stays in the browser session.

## Extended Fill Region

Open **Placement → Fill Region → Add fill**. The editor lists the evaluated
SCPs and mirror instances available at the chosen checkpoint. Add several
SCPs to a group, remove them by tapping their names and optionally cut the
group hull with a world-space plane in mm. Reorder groups with **Move up**.
**Fill between** controls each adjacent gap. **Add section** slices the
initial hull at a fraction of the distance between group centers. Width and
depth scale the slice in its plane. XYZ offsets translate it in world mm.
Sections must be in increasing order. Leave them out for a direct span.

Choose **Protect opening**, then tap empty space in the viewport. Each
pink line must clear the original, filled and final guide. This checks
the specified line only. It cannot prove the whole axilla is unobstructed.
**Preview fill** rebuilds from the original checkpoint, clears individual
MCS pins when support changes and recomputes placement. Toggle **Original
guide**, **Filled guide** and the amber **Fill** surface. **Clear fill**
returns to the unfilled checkpoint. Undo restores the previous preview.
Changing checkpoints clears the fill. Reusing a saved project footprint
requires its original support.

Try **Find footprint** first. For a divided outline, rotate to face the
sheet, open **Directional footprint**, choose **Use view** and **Project
footprint**. The alternative selects the largest edge-connected patch of
front-facing guide triangles whose center rays hit the reference within
the chosen reach. Its edges follow the triangulation. Inspect coverage
before proceeding. Standard outline marks apply to the normal route.
Both routes require a disk and must pass the existing projection tests.
**Smooth projected base samples** relaxes sample positions in the fitted
chart and recasts the rays. It keeps A, the triangle indices and the
orientation checks. Uncheck it to compare or if smoothing fails.

### Construction and replay

The group builder uses the application's evaluated physical SCP geometry.
It clips group hulls and unions consecutive hulls with Manifold3D (tested
with 3.5.5). A short 0.1 mm shared band prevents adjacent section hulls
from touching only on a plane. The new solid is simplified at 0.25 mm,
refined at 4 mm and relaxed for three passes before union. The untouched
checkpoint is retained. The candidate must preserve genus, have one
exterior, pass intersection and skeletal checks and respect the sight lines.
The private resource snapshot drops stale face masks. Studio stores source
identities and cuts in the fill recipe, reconstructs the effective support
on reopen and verifies both guide digests before accepting material bindings.
Full guide triangles can be verified by matching indices directly. Ordinary
clipped regions retain the previous barycentric support checks.

The original local correction stalled on the mixed span. For filled guides,
**Validate guide** tries a separate bounded expansion. It probes vertices,
edge midpoints and face centers of the VCP, groups witnesses in 3 mm cells
and spreads outward corrections within 90 mm for up to six passes. A
crossing cluster receives a common translation with a 12 mm transition.
This can move vertices outside the footprint. Inspect the result. The
existing whole-guide tissue and bone checks, physical SCP audit and protected
lines must pass before download. Separate triangle-pair counts flag VCP
intersections with SCP surfaces even when the enclosing guide passes.
These human-scale settings are experimental. Live slider evaluation still
reuses the neutral field and never rebuilds a hull or runs expansion.

The [design](../../../../docs/specification_membrane_inflation_base.md#fill-region)
also describes native skeletal chains and possible guide-region inputs.
Studio uses group inputs and keeps existing checkpoint fills. It does not
edit saved native chains, generate new contributor masks, or support arbitrary
painted patches as fill inputs.

### Right latissimus dorsi study

Use `?example=latissimus` to reproduce the [authored example](latissimus.js).
This uses the six-batch T-pose, FMA13358, G2 and Piece 2 of 8 (76,570 faces).
The reference is in the study pose with zero detected self-intersections.
No independent attachment annotation was supplied. The study pose, group
selection, cuts, projection, protected line and four elevation handles are
specific to this example. The builder has no muscle-name rules.

- Clip the right sixth, seventh and eighth rib group to Y ≥ −55 mm. Keep
  X ≥ −260 mm of the right humerus. Use a direct span. Protect a line
  parallel to Y at X = −188 and Z = 1190 mm. The resulting volume increase
  is 496.614 mL. This measures added guide volume, not missing muscle.
- The original automatic outline split into 158.42 and 16.26 cm². The same
  directional query on the original guide failed the disk test. A direct
  fill alone still left an opening with the ordinary outline. On the filled
  guide, direction (−0.28, 1, −0.15), reach 58 mm, selected a 254.34 cm²
  disk. Its 4,110 triangles cover 146.91 cm² of pre-existing surface and
  107.43 cm² of new span (triangle centers classified at 0.00001 mm).
  The 95th percentile signed distance of 30,000 area samples on the
  posed reference to its support fell from 66.17 to 24.91 mm.
- Use smoothed projected samples, one edge length of interior smoothing,
  full resolution, 0.1 mm rim, fairing 0.5 and measured detail 0. Before
  applying handles, the base entered the humerus by about 3.6 mm. The
  handles address the arm, thoracic spine and scapular contacts. The
  example runs through Elevation with the four edits already applied.
  Starting at `&step=2` stops at fill authoring. Fresh projections need
  their own handles because face indices can change.
- Edge Band #3 gave 4.17 mm bidirectional shell p95, 169.24 mL shell
  volume (−5.15%) and 9.81 mm peak. The neutral guide needed local fold
  repair and moved 8,548 vertices including 6,334 outside the footprint.
  Minimum reported guide clearance was 0.297 mm. No intersection pairs
  were detected between the neutral shell and physical SCP surfaces.
  Reopened sizes 0.8, 1 and 1.2 passed. Size 1.5 failed skeletal validation.
  These discrete checks establish no safe interval. The original example
  retains the scapular notch for comparison. Changing the section and nearby
  groups did not produce a better valid outline.
- In the drawing example drag between the two orange dots. The marked ends
  and close-up view belong to the example. The general tool accepts any pair
  of nonadjacent rim vertices with a valid cut. The stroke included 48 faces
  from the original guide, all rejected by the initial orientation cutoff.
  Footprint area increased from 254.34 to 257.40 cm². The filled guide
  stayed identical. Keep the example handles enabled to transfer their world
  movements to retained vertices. Erasing an anchor removes its example handle.
  Use **Fit base B**, **Find presets** and choose **Edge Band #3** in Step 5
  to compare with the original. The replay selects this preset explicitly.
  The neutral shell had p95 4.12 mm, p99 7.76 mm (previously 7.22 mm),
  volume error −2.62% and a small residual crease. Guide validation passed at
  1× and 1.5×, with 0.307 and 0.047 mm minimum reported tissue clearance.
  The equivalent study fit failed at 1.8×. The guide expansion algorithm
  is unchanged. These measurements cover only Piece 2.
- Piece 1 has 139,814 faces and 15,854 detected intersecting triangle
  pairs after posing. The trial spanning the arm failed the single
  projection test on G2 and G4. The smaller Piece 3 is available via
  `?example=latissimus&piece=3` to inspect a failure. Its shell p95 is
  2.16 mm and the enclosing guide passed. The separate check reported
  74 scapula and 62 humerus triangle pairs. Both fits are independent.
  No full latissimus or combined checkpoint has been validated.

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
Gain scales the entire field. Live previews send only the new outer vertices.
Full checks still require native work.

## Definition and regions

Previously the single fixed-width Gaussian spanned an entire station.
Increasing size enlarged valleys as well as peaks, and an edit on one slip
could affect adjacent slips. [Morphology](morphology.py) now accepts a list
of signed edits. Each band is a Gaussian along the principal-axis station,
with width measured as a fraction of the station range. Each spot takes
the nearest material vertex of a picked top triangle. Its smoothstep weight
falls to zero at the specified radius along the edges of A. The first edit
at an index computes shortest distances. Further edits at that index use
the per-fit cache. A region is independent of MCS branches. The trial caps
the list at 32 and rejects a combined regional log gain beyond ±1.5.
Sum regional contributions with the belly and peak controls in log space,
then multiply neutral thickness by the size and the resulting exponential.

[Definition](definition.py) is independent of mesh identity, atlas,
construction family and region placement. It uses the neutral top, including
any accepted measured detail. Compute the [mass matrix and cotangent Laplacian](https://libigl.github.io/libigl/tutorial/)
on B, pin the rim and use implicit diffusion to estimate relief. Reuse the
[SciPy factorization](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.factorized.html)
for both passes at the broader scale. For scale
`s`, the smoothing operator solves `(M − s²L)X = MP` in the interior.
Smooth the top at 0.065 times the sheet radius, then apply the high-pass
residual twice at 0.25 times that radius. A single broad residual saturated
on the curved serratus sheet and barely separated the slips. The second
pass attenuates broad curvature. Project onto the rays, normalize by
median interior thickness and bound the response with `0.44 tanh(5x)`.
Fade it to zero at the rim over 65% of the sheet radius.

For current thickness `h`, mask `w`, contrast `c` and Definition `d`, use
`h + h w (d c + t)`. Only the top moves. Its signed volume is cubic in
the common offset `t`. Precompute triangle coefficients and choose the
unique real root in the contrast bounds that restores the pre-definition
volume. Reject an ambiguous or missing solution. This works with diverging
rays and holds the rim stationary. At zero, skip the calculation entirely.
The scalar correction does not constrain the later guide clearance step.
There is no per-edit surface solve, preset search or anatomical classification.
Strong definition can also accentuate sampling artifacts.

Version 2 recipes store the contrast, mask and all region settings. Version 1
reopens with zero definition and maps an existing regional edit to a band
of width 0.13. Derive the missing relief once from the saved neutral surface.
Older Studio servers cannot read version 2.

### Two G1 trials

Both examples used the right side, first piece, study pose, one-edge smoothing,
checked reduction, 0.75 measured detail, 0.1 mm rim, boundary smoothing 0.5
and size 1.0. Other global sliders stayed neutral. The selected regions are
illustrative manual edits. Their positions are specific to these fits.

| Case | Neutral mL | Definition 1 mL | Definition 1 with regions mL | Peak mm in that order |
| --- | ---: | ---: | ---: | --- |
| Rectus abdominis, balanced automatic outline, Implicit Lobes #18 | 216.519 | 216.519 | 250.268 | 19.53 / 20.39 / 26.55 |
| Serratus anterior, saved project footprint, Edge Band #3 | 138.585 | 138.585 | 148.802 | 12.11 / 13.62 / 19.04 |

- Rectus uses bands at 0.18, 0.33 and 0.48, each of width 0.04 and strengths
  0.37, 0.35 and 0.30 respectively. The transverse grooves became clearer.
- Serratus uses spots at indices 667, 220 and 336, with radii 42, 40 and
  40 mm and strengths 0.42, 0.35 and 0.30. The lower ridges changed more
  visibly than the upper slips. Edge distances approximate surface distance.

All six shells passed the native guide audit. Reopened surfaces matched the
exported preview coordinates at display precision. With regions enabled,
turning Definition off also preserved the reported volumes. The median of
seven batches of 150 warm thickness evaluations was 0.18 ms for rectus
(1,362 vertices) and 0.22 ms for serratus (1,916 vertices) with both controls,
compared to 0.057 and 0.065 ms for regions alone. This excludes construction,
cold spot distances, browser transport, rendering, shell checks and guide work.

The example links use only `rectus.vcp.json` and `serratus.vcp.json` under
`build/inflation-base/editor`. Those two filenames are served to allowed
Studio clients. The generated recipes are local assets. On another checkout,
repeat these steps on the matching project and save the validated recipes
to those paths to enable the links.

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
try { & $python -B -m unittest editor.checks editor.fill_checks editor.paint_checks -v } finally { Pop-Location }
```

The prototype handles one disk from one component against an existing
checkpoint with optional fill. It has no simultaneous VCP stack,
native project writer or guarantee of a valid fit for every mesh. Reopening
an exported recipe restores the evaluated construction for customization.
Revising the footprint or choosing another preset requires the source.
Automated safety checks cannot decide whether a muscle belongs in a location.
