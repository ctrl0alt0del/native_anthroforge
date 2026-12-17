# Draw a Membrane on a guide

In AnthroForge 0.6.2, draw the boundary directly on a guide checkpoint.
You can add or change direction arrows independently of the outline.

## Draw and refine the shape

1. In **Tissue · VCP**, open **Guide** and choose the current drawing surface.
   Use **Draw Membrane**. Click to place corners and drag to trace bends. Return to
   the starting point to close the outline. A second closed loop can cut a hole.
2. Choose **Pick interior** (target) in the bottom bar and click inside the material.
   Check the preview and choose **Create Membrane** (checkmark). One continuous sheet can have many tips. Draw separate
   sheets for disconnected regions.
3. Select the sheet and choose **Edit Membrane**. Select a tool group below the
   viewport, then click an action icon. Hover or focus an icon to see its name. The inspector
   holds clearance and **Show all boundary points**. Changing handle visibility
   leaves the shape unchanged.
4. Drag with **Grab**. Falloff follows the perimeter in both directions. The sliders
   button opens the radius and single-point settings. **Redraw** replaces the span
   in point order between the chosen ends. **Add** and **Erase** push a nearby
   boundary out or in. Start near the edge. **Smooth** softens a corner.
5. Finish editing and save as `.anthroforgex`. The Membrane can exist on its own.
   A change to a shared sheet updates every linked Tissue. Undo reverses a completed
   gesture. A failed outline edit leaves the last accepted outline in place.

## Add direction when needed

Choose **Draw arrow** and drag from the start to a tip. Draw from a shaft to fork
an arrow. Starting away from a shaft adds an independent path. Use **Move node**
for junctions or tips. **Reverse** changes the whole tree, including all its tips.

**Generate from MCS** proposes directions from the current sheet. Review the
highlighted starting point, restore pruned edges or cut unwanted edges, including
cycles. Pick a numbered end on the sheet to move the square **Start** marker. Pick a segment
on the sheet to highlight its ends, or use the inspector lists. If you switch to Tissue,
choose **Review** in the bottom bar to return to the proposal. **Accept directions**
replaces all arrows on this sheet. Cancel or discard to keep manual work. The
[command API](authoring_api.md#direct-membranes-for-062) also accepts a graph
already aligned to the sheet. OpenSim import and outline extraction are outside
this version.

An arrow interrupted by a new boundary is marked in red. Move its nodes or edit
the outline to repair it. Directional inflation keeps its last accepted result until
the directions are valid. Edge Band and Screened Poisson ignore arrows. Implicit
Lobes and Medial Spokes can infer the long axis when there are no arrows.

## Build Tissue

Select the sheet and use **Create Tissue**. In **Shape → Inflation**, choose a
model for the selected side. Use **Envelope** to enable a second side. A and B
can use different models. Depth sets the procedural amplitude. A narrow sheet may
never reach that depth. Set the minimum independently. Minimum thickness and
model-specific lengths show extra decimal places when needed, up to 12 in
the selected display unit. Leaving a blank edit restores the previous value.

| Model | How to use it |
|---|---|
| **Edge Band** | New tissues start here. Increase edge width to taper farther inward from the outline and holes. Profile power shapes this transition. |
| **Beta** | Draw an arrow. Move Belly position toward 0 for the tail or 1 for the tips. Increase Concentration to shorten the full part. The same profile runs along each branch. |
| **Superellipse** | Draw one unbranched arrow on a simple strip. Set Section exponent to 2 for an ellipse or raise it for a broader top. Side offset moves the crest across the strip. Profile power shapes the ends. The arrow endpoints define one straight axis. Holes, folds, and sections split by a cleft can prevent evaluation. |
| **Screened Poisson** | Use the whole outline, including holes. A longer Screen length extends boundary influence farther inward. Profile power adjusts the flanks. |
| **Implicit Lobes** | Adjust Lobe separation to move two peaks apart. Second lobe weight of 1 balances them. Increase it to favour the tip. With arrows, the profile follows their progress along the branches. |
| **Medial Spokes** | Set Opposite side fraction to 0.38 to place 38% of this side's depth across the sheet. Spoke tilt leans the section across the long axis. The first arrow sets the axis when present. |

For these two models, **Rim width** sets the distance over which the edge rounds
off. **Profile power** shapes the combined profile. For Spokes, Depth and Minimum
thickness refer to the total perpendicular contribution before splitting. Tilt
changes the spoke length but preserves that perpendicular depth. Set the fraction
and tilt to zero for straight, one-sided growth. Enabling side B adds a separate
contribution. It is optional even for a split spoke.

Use **Preview inflation** to try a shape. Dragging a number updates the candidate
on release. When Ready, the green preview replaces the selected tissue and
its mirrored copies in the viewport. This makes a smaller profile visible.
**Accept** records the preview as one undo step. **Cancel** restores the
previous surface.
Before enabling a side that uses Beta or Superellipse, restore its required directions.

**Paint thickness** uses the side shown in the Shape inspector and brush settings.
Changing either selector changes the next stroke. Turning off the two-sided envelope
returns the brush to A. **Copy side settings** transfers inflation and smoothing.
Each side keeps its own painted corrections and [field pins](research/vcp_rest_inflation/field_and_volume_probes.md#using-pins).
Use **Constrained field** with any of the six models for local lift and depressions.

Paint a signed correction in millimetres. A +5 mm correction on a 20 mm baseline gives
25 mm. Changing the baseline to 40 mm gives 45 mm. **Thickness → Erase** restores
the procedural baseline. A minimum clamps the output while retaining the correction.

Use **Check geometry** after changing the depth or direction on a tightly curved sheet.
The check reports crossings without changing the shape or blocking model edits.
Check both rest and final geometry for your own outline.
**Calculation → Recalculate** reuses current skeletal meshes, Direct Membranes
and their accepted tissue results. In Manual mode a later pass can build the
next set of guide checkpoints while keeping the current displacement. If a displacement
job fails, **Activity → Retry** requests that layer again. If its support is stale,
rebuild the indicated preceding checkpoint first. Rebuilding the skeletal guide
is a separate operation that can retire attachments.

See [model checks on serratus](research/vcp_rest_inflation/field_and_volume_probes.md#production-model-checks).

Try the [forked sheet](../examples/muscle_paint.json) or the
[stacked Tissue example](../examples/tissues.json) from the repository root.

## Computation history and constraints

In 0.6.1 a sheet depended on Curve or Fiber rails. The previous paint and loft
routes could manufacture those inputs. Branch geometry, direction and inflation
then depended on the rail layout. Those creation paths have been retired,
including initial Surface previews and the multi-Fiber Tissue shortcut.
Existing ordinary Surfaces retain their source editing and realignment operations.
Existing standalone construction and projects without Tissue VCPs can still open.
**Project compatibility.** Direct Membrane Normal and Longitudinal have been retired.
Use the earlier release to open projects containing either. The reader rejects
unknown, missing or unsupported inflation strategies before adopting a project.
This includes disabled sides, accepted material records and retained snapshots.
The error identifies the affected Tissue and strategy. The original file stays intact.
Anchor, Fiber and supported retained membranes keep their existing strategies.

- A direct sheet owns its checkpoint, interior witness, identified loops, signed
  clearance and optional arrows. Native guide geodesics join successive points
  and close each loop. Their triangle crossings carry barycentric weights.
  Ordinary motion reuses a route on the same indexed domain. Changed domains
  require resolved witnesses and a new trace. Retired checkpoints require review.
- The drawing tool simplifies freehand spans at 0.25 mm and checks proposed
  geodesics against intermediate samples. Deliberate corners are protected.
  Brush editing samples the affected arc, estimates the tangent across the brush
  footprint and simplifies the result. A nearest-neighbor tangent could produce
  a crossing during repeated Add and Erase. The final clip rejects crossings.
- Clipping uses the chosen interior on the guide. The coarse T probe originally
  had no interior samples for inflation. Refining the clipped sheet before Tissue
  creation provides interior vertices without increasing the number of handles.
  Base triangle provenance recovers unoffset contacts even with clearance.
- The skeleton extractor needs a closed input. It runs on a temporary centered
  shell of the unoffset footprint with thickness 2.5% of its bounding diagonal.
  This value only controls extraction. The proposal prunes short terminal arms
  and can lose small features. A count of three tips alone missed one arm in an
  earlier experiment. Tests check left, right and stem positions at two guide
  densities. Restore or edit the graph when its branches miss the intended paths.
- Direction progress follows the longest remaining route at each fork. A 40 mm
  stem with arms of 60 and 20 mm reaches 40% at the fork and 70% halfway down
  each arm. Reversal maps progress to one minus its previous value. Mesh-edge
  distances propagate samples through connected material, followed by smoothing
  with the samples held fixed. These are discrete approximations.
- Side corrections retain guide contacts and apply after procedural height
  smoothing. Initializing the brush leaves the baseline intact. Automatic
  QuadWild guidance lifts direction paths onto the shell. Explicit FLOW inputs
  remain independent. Missing automatic paths produce a warning.

## Verification scope

[Geometry and command tests](../tests/test_direct_membrane.py) and
[desktop input tests](../tests/test_direct_editor.py) use the bundled box graph.
Windows desktop inspection covered the T outline, manual arrows, the proposed
skeleton and accepted directions in a 1050 × 680 window. Coverage on a production
muscle, closely folded surfaces and a full QuadWild skin run remains unverified.
See [build and qualification](release_candidate.md) for the distinction between
a development build and release qualification.
