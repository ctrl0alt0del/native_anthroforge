# Author muscles on guide checkpoints

Open **Guiding Surface** and choose the checkpoint whose surface you need.
The first completed build selects the terminal checkpoint. Choosing a stored
checkpoint switches the drawing surface without running a solve. The viewport
omits later contributors while drawing and restores the saved view on exit.

For a serratus footprint in the batched T-pose, choose **Head**. This includes
the rib cage from **Torso and spine** and leaves the arms out. Create the
guided source and its tissue there. All tissue on Head reads the same mesh.
One accepted displacement feeds **Arms and shoulders**, then **Hands**,
**Pelvis and legs** and **Feet**. Final Skin uses the terminal surface
independently of the drawing choice.

A standalone combined hull creates one checkpoint. Hulls grouped inside a
batch share its checkpoint. [Batched Follow Geometry](guide_batches.md)
explains those controls. A checkpoint pending removal can still be inspected.
Use an unaffected current checkpoint for new work.

## Choose how an existing guide follows edits

The first guide can still build automatically. Under **Guide surface**, the
project's **Guide reconciliation** setting controls later skeletal edits.

- **Fast update** is the default. A compatible edit uses RigidRBF on newly
  built checkpoints. Older checkpoints keep their existing method until you
  rebuild them. The app selects the method separately for each checkpoint.
- **Full rebuild** marks approximate or changed results as waiting. Select
  **Rebuild** on the skeletal checkpoint to start the work. Changing the
  setting, opening Paint, evaluating, retrying or exporting cannot start a
  Full rebuild. Manual mode still waits for an explicit evaluation.

A change to membership, a connected chain's depth or the construction order
can require a Full rebuild even if no bone moved. A failed update leaves
the previous accepted result in place. Check the reason in the Guide tray.
Use **Rebuild** on the first affected skeletal checkpoint. Earlier matching
checkpoints can be reused. Undo restores the previous project state.

## Move an existing tissue

Select the tissue and choose a destination under **Guide surface**. Choose
**Move tissue**, wait for the preview, then choose **Place**. A displacement
that would disappear when the tissue leaves is unavailable. If the move
invalidates a later skeletal step, that step waits for a Full rebuild.
Check the surface and the number of other objects that will detach before
choosing **Confirm placement**. Cancel preserves the original project.

## When a support changes

Compatible pose transport and exact reuse retain the instance. A fresh solve
creates a different instance. When the active instance is retired, select a
new one before drawing. If a pose update leaves no compatible solver restart,
later work pauses until you choose an explicit rebuild.

Detached objects keep their last evaluated positions. Select a destination,
choose the affected groups and select **Preview projection**. Review the
landmarks in metres. Edit X, Y or Z if needed and choose **Update projection**.
Check complete groups and choose **Confirm selected**. Cancel
leaves the project untouched. Removing the last member of a displacement
retires its output. Undo restores the original support and dependents.
Unresolved tissue keeps Final Skin stale.

Overlapping peers and a later bone penetrating earlier tissue produce warnings.
The cumulative surface must still enclose all contributors. An invalid
extension keeps earlier accepted checkpoints available.

**Patch remesh density (×)** sets the project-wide starting vertex target multiplier for each new Follow Geometry patch or batch contour. The default is 1.00. A value of 2.00 requests twice the starting vertices. To change just one SCP, select it in the anatomy tree, open **Selected SCP** in the Guide tab and enable **Override project density**. Its mirrored patches share that value. Children use their own overrides or the project setting. Clear the checkbox to resume using the project value. Choose **Rebuild** on a skeletal checkpoint to apply changes. An ordinary first enclosure uses **Initial root vertices**, and Fill Region uses its own surface construction. Enclosure validation can still retry a patch at higher density.

Under **Preferences → Computation**, **Minimum SCP enclosure thickness** controls how thin skeletal shapes contribute to the next guide build. The default is 0.01 metres (10 mm). Choose **Rebuild** on a skeletal checkpoint to apply a change immediately. An open sheet gets a closed rim and half the thickness on each side for this calculation. The authored shape remains available for editing.

If an SCP collapses to a line or point, the guide identifies the shape and waits. Its last complete guide stays visible if one exists. Restoring a surface allows the app to reassess the edit under the project's reconciliation setting.

For existing projects, opening a file containing older VCPs identifies the unsupported record and scope. To reuse its skeleton, choose **Import Anatomy from Project** and select the bones. When importing current-format muscles, choose the lower supporting anatomy or explicitly map source guides and review the proposed footprint.

## Combine ribs and sternum in a single extension

In 0.5.3, all authored members must be direct children of the same SCP.
Grouping leaves the skeleton intact. A sternum in a chain or ribs under
different vertebrae cannot join one pass in that hierarchy.

1. Open **Guide surface → Guide settings → Combined Qhull passes**. Choose
   the shared parent, optionally name the pass, and select **Create combined pass**.
2. Open a child's SCP options with the pointer or Shift+F10. Choose
   **Add to combined Qhull pass**. When the parent has several passes,
   select one and confirm. Escape cancels the choice.
3. Repeat for the remaining siblings. Generated mirrors join automatically.
   The panel shows physical input count and the highest effective patch
   density. **On rebuild** shows a pending density change, when applicable.
4. Use **Move to combined Qhull pass** or **Remove from pass** in a member's
   menu. **Delete** in Guide settings releases all members. Undo restores
   the previous assignment and pass ID.

Each membership edit requests a fresh extension with the full membership,
using applied guide settings. The guide retains earlier siblings, then
processes children of participating SCPs after the combined checkpoint.
Use **Follow geometry** for all members. A multi-input pass requires an
existing guide seed. Empty passes do no work. An explicit developer bone
order and an active pass cannot be used together.

## Final topology

Under **Topology**, choose QuadWild or Instant Meshes, **Document target quads**, refinement
and symmetry. The selected SCP's **Set subtree budget** reserves quads inside the nearest
explicit ancestor's allocation, or inside the document total when none exists. **Inherit
topology budget** shares that enclosing budget with siblings. The panel identifies its
source/value and lets you select that ancestor or focus the document total. A root SCP's
subtree allocation does not replace the document total. These budgets affect quad topology,
independently of Draft initialization. Fiber FLOW controls also belong to Topology.

QuadWild uses the supported loop and FLOW guides. Change these construction settings,
then explicitly rebuild to apply them. Compatible Final updates preserve topology;
changed contributor/material identities can require reconstruction. The default display
follows Draft/Final mode. Explicit stage selection, hidden skin and fit previews remain
independent presentation choices.

Choose the symmetry axis for the project's actual coordinates; it is not inferred from
anatomical names. The migrated 96-muscle assembly uses Y. The quad count is a target:
guide constraints may require more quads. The preserved remesher may return usable output
with openings or discarded-patch warnings. Inspect those findings before export; completing
Build Skin does not certify a watertight or intersection-free surface.

If a later build stage fails, inspect its Issue and retry the relevant stage. A failed
deformation-reference build retains the new topology for retry while preserving any
previously accepted final skin and reference.

## Deformation

With **Update final skin** selected and a reference available, ordinary anatomical updates move skin vertices while
preserving their identities and connectivity. Live, On Release and Manual update modes
remain available. **Update skin** explicitly evaluates the current anatomy against the
retained reference. A typed incompatibility can request required construction through the
same pipeline; compatible evaluation preserves topology.

Preferences selects the tissue surface for new references. **Finished** is the
default and follows any applicable relaxation, constraints and material crop.
**Inflated rest** uses the earlier uncropped inflation. Both inflated sides contribute. Existing
references retain their captured choice until explicitly rebuilt.

The deformation controls select Linear Elasticity or FAST and their settings. Proxy
resolution changes require reference rebuilding. Explicit material or topology incompatibility
requests the required upstream construction. A failed numerical solve is reported as failure;
it is not treated as permission to reconstruct everything.

New references use the draft envelope reduced with the Blender Decimate subset to about
64,000 triangles, then tetrahedralize it. Final skin topology is retained unchanged. Only
projects without a draft use topology as the proxy source. Existing saved references are
not silently rebuilt. FAST retains checksummed weights under
`%LOCALAPPDATA%/AnthroForge/deformation/anthroforge-bbw-v1`; missing, corrupt or unavailable
cache files cause normal recomputation. This disposable cache is not project data.

**Skin diagnostics** shows retained solver and geometry findings. Issues explains inverted
proxy elements, extrapolated embeddings, contact-motion limits and intersections. Reference
comparisons retain at most 256 intersection witnesses, so an incomplete comparison cannot
prove the absence of new intersections. Sampled nearest-normal clearance is not a complete
skin/anatomy volume penetration check. Diagnostics never repair or reject otherwise usable
skin. The budget list shows achieved exclusive-region quads; deviations above 20% produce
the addon's advisory warning. Opening this panel does not recalculate geometry.

## Fit a shortcut to bones

Select a continuous scalar shortcut and click **Fit to bones…** beside its settings.
Enter a value range, sample count and bone budget. Fitting samples the real shortcut in
an isolated document, including its formulas and attachment policies. Your editable
anatomy stays unchanged. The bone count is a budget, not a guarantee of exact reproduction.

Missing skin or an incompatible reference disables fitting with a tooltip. Unapplied
build settings show a warning when the existing skin/reference is still usable. A failure
within the sampled range stops that fit; it does not substitute an old skin sample.

Saved fits appear in Skin. Select one and vary its preview value to inspect independent
playback without recalculating anatomy. **Fit accuracy** lists training and held-out
errors. Values outside the sampled range clamp to the endpoint. Source changes mark a fit
stale but keep its saved preview usable. Refitting is explicit; removal is undoable.
The summary includes the number of active fitted bones and held-out error in the moving
region, alongside the whole-mesh error. This separates fit accuracy from unaffected anatomy.

To compare bone budgets, refit the same shortcut with a different bone count.
The session can reuse its last successful pose set, including the return to the
first sample. A new fit still solves for bones and measures accuracy. Changing
the range, samples, other fit settings, preferences or anatomy requires a new
capture. Larger pose sets may exceed the cache limit. Saved projects include
the fitted results and their reports. Reopening starts with an empty pose cache.

See the [0.6.3 measurements](tasks/shortcut-fit-release.md) and the
[Calculate Bones investigation](tasks/shortcut-fit-precomputation.md).

## Save and export

Ordinary **.anthroforge** files omit checkpoints. Rebuild after opening.
Use **.anthroforgex** for live assignments, including guided constructions,
bindings and embedded reconstruction snapshots. Ordinary saves remain
available for detached work with no live dependencies. Recovery chooses
the extended format automatically when live dependencies require it.
Temporary Muscle Paint drafts stay in the session.

The Windows portable app includes AVBD's interpreter, numerical dependencies and native
solvers. Launch **AnthroForge.exe** from the complete app folder; no Python installation,
environment variable or separate runtime checkout is needed. Keep the `_runtime/avbd`
folder with the app when moving it. An incomplete bundle reports an error without replacing
accepted Draft. AVBD remains experimental and retains its NVIDIA GPU/driver requirements.
Source development can still select a qualified runtime with `ANTHROFORGE_AVBD_RUNTIME`;
packaged applications ignore that override. Legacy FIELD output remains readable; new
draft construction uses AVBD.

Point-based tissues use their finished volume as an enclosure obstacle, through the same
Follow geometry strategy as SCPs. Surface-based tissues retain their displacement strategy.
Select an SCP or point tissue to edit its **Draft skin** section in Skin or Inspector.
Point tissues use **Default → Follow geometry** independently of their anchor's SCP settings;
SCPs inherit Follow Geometry or Fill Region through the tree. Batched Follow Geometry requires explicit membership.
Choose [Connect chains](guide_batches.md#connect-chains) to define the paths,
gaps and extent for Fill Region. A legacy Fill Region setting without paths
still needs explicit inputs. Applying the group replaces that inherited setting
with Follow Geometry outside the connected paths.
This skin routing does not enable overlapping-tissue stacking. See
[source strategies](tasks/skin-source-strategies.md) for ordering and checkpoint behavior.

**Export OBJ…** writes only the skin mesh, retaining polygon/quad connectivity in metres
and application axes. It does not export anatomy, fit bones, weights or drivers. For
pending or stale output choose the last accepted skin, update/rebuild a frozen copy and
export it, or cancel. Subsequent live edits cannot change the captured export revision.

For a compact headless example, run `AnthroForge.exe --cli run examples/skin.json` from
the distribution directory. It uses explicit low-cost demonstration settings, creates
skin and a one-bone fit, and writes `skin.anthroforge` and `skin.obj`. These settings do
not change the application's defaults. See the [authoring API](authoring_api.md) for the
same operations used by the desktop.

### Full-history project storage

The guide format uses version 26 for ordinary storage and 27 for extended
storage. Both remember the project setting and whether a guide has already
been built. Extended projects retain drawing instances and durable restart
bundles. Opening a project without its previous reference can require an
explicit Full rebuild.
Each bundle records its builder version, prefix and checksums. Raw restart
files share independently compressed Zstandard frames by SHA-256 digest.
Existing projects with multiple legacy guide layers need a separate rebuild.

The reader checks checkpoint references at open, pins that archive generation
while the document or its snapshots use it, and validates the restored bytes
before handing a checkpoint to the worker. An atomic save can copy unchanged
compressed checkpoint records. On the 205-contributor BodyParts3D anatomical
tree this reduced the archive from 9,443,281,021 to 2,639,182,022 bytes while
retaining all 120 checkpoints. Contact byte shuffling increased the size in a
full-history experiment, so the writer compresses the original records directly.
