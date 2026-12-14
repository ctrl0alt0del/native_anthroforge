# Author muscles on guide layers

With **Follow Draft / Final mode**, a project with just layer 0 and no final
skin opens on the skeleton. Click the eye in **Guide surface** or check
**Show drawing layer** in the viewport to see the guide. Save the project
to remember that choice in the workspace. When the drawing layer is also
the outermost guide, the eye controls both views of that same surface.
Drawing tools can temporarily show the guide without changing the saved choice.

Open **Guiding Surface** and choose **Draw and snap on**. Layer 0 encloses the skeleton, including mirrored bones. Each muscle follows one support layer. All muscles on that layer contribute to the next guide. Each guide has its own status, accepted revision, overlap findings and rebuild control.

A raised guide follows the exposed muscle with a minimum separation of 0.001% of the skeletal normalization length, capped at 0.1 mm. The separation can be larger where a triangle bridges a change in curvature or covers another muscle. Local smoothing and correction can move the guide as far as the tissue shape requires. Every accepted layer passes whole-mesh checks for tissue clearance, skeletal enclosure and intersections.

To combine multiple additions in one solve, choose **Batched Follow Geometry** on an SCP or **Add to batch** in the tree.
In **Guide settings → Batches**, choose a preset under **Surface**. Use **Passes** to combine SCPs into hulls and **Remesh** to assign hulls to groups.
Choose **Rebuild** on layer 0 to apply pending changes. Existing projects keep their authored layout.
See [Batched Follow Geometry](guide_batches.md) for the settings, limits and recovery steps.

1. Import the skeleton and wait for layer 0. Set **Initial root vertices**, bending stiffness, rest length, stopping motion and remeshing settings here. The default initial count of 402 seeds the first triangulated enclosure. Later iterations can add vertices.
2. On layer 0, author the underlying muscle using a guided point, a geodesic, or a guided surface. For a loft, select ordered rails and explicitly closed boundaries, then pick its interior. For a painted region, connect the segments, choose the interior and review the preview. A hole needs its own closed boundary.
3. Wait for layer 1 and select it explicitly to draw the covering muscle. Its landmarks, paths and footprint now follow the raised surface of the underlying muscle. Adding this muscle creates layer 2. Selection persists per project, and changing it discards an unfinished stroke.
4. Use **Move tissue** to change an existing muscle's support. Wait for the destination to rebuild with its old contribution removed. Choose **Place**, inspect the footprint, correct a landmark if needed and confirm. Cancelling preserves the committed anatomy. Saving before confirmation keeps the original layer assignment.
5. **Final Skin** reads the highest layer. Set the document and subtree quad budgets there. Enable **Update final skin** to deform compatible existing topology as a muscle changes. While a higher layer rebuilds you can still draw on a current lower layer. Numeric and other edits that require no surface hit remain available.

**Patch remesh density (×)** sets the project-wide starting vertex target multiplier for each new Follow Geometry patch or batch contour. The default is 1.00. A value of 2.00 requests twice the starting vertices. To change just one SCP, select it in the anatomy tree, open **Selected SCP** in the Guide tab and enable **Override project density**. Its mirrored patches share that value. Children use their own overrides or the project setting. Clear the checkbox to resume using the project value. Choose **Rebuild** on layer 0 to apply changes. An ordinary first enclosure uses **Initial root vertices**, and Fill Region uses its own surface construction. Enclosure validation can still retry a patch at higher density.

Peers with overlapping volumes receive a warning. A raised guide that fails the enclosure audit or crosses into an underlying muscle retains its accepted revision and reports the failure. Delete an empty pass-through layer through its reviewed rebind operation.

Under **Preferences → Computation**, **Minimum SCP enclosure thickness** controls how thin skeletal shapes contribute to the next guide build. The default is 0.01 metres (10 mm). Choose **Rebuild** on layer 0 to apply a change immediately. An open sheet gets a closed rim and half the thickness on each side for this calculation. The authored shape remains available for editing.

If an SCP collapses to a line or point, layer 0 identifies the shape and waits. Its last complete guide stays visible if one exists. Editing the SCP back into a surface restarts the build automatically.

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

Preferences chooses the tissue surface used by new references: **Finished** is the
default and follows cropping, relaxation and stacking; **Inflated rest** uses uncropped
inflation before relaxation and stacking. Both inflated sides contribute. Existing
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

## Save and export

Projects retain skin definitions, reference data, requested mode, pending/applied builder
configuration and fitted results. Opening restores saved output without starting calculations.
Schema 10 reads versions 4–10. Legacy Draft without applied provenance remains explicitly
unknown until a successful build; migration does not invent a successful configuration.

Ordinary **`.anthroforge`** files omit construction checkpoints. Extended **`.anthroforgex`**
files additionally retain one eligible checkpoint per enclosure source and the complete
combined displacement checkpoint. Save preserves the chosen format. AVBD reuses only a
complete compatible prefix of the compiled source order. Changed geometry, ordering,
configuration, normalization or runtime identity invalidates the affected suffix. Checkpoint
resources belong to document/history and are checksummed; transient failed VCP prefixes
are retained only in the current session.

Automatic recovery copies use the ordinary format: accepted results remain recoverable,
but construction checkpoints must be rebuilt. Use an extended project save to retain them.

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

Saving an extended project (`.anthroforgex`) without passes writes format 17. Each durable
checkpoint keeps its original builder version, source, prefix, state and file
checksums. Raw restart files are stored once per SHA-256 digest in independently
compressed Zstandard frames. The embedded source member of each graph is shared
by digest, with the original archive bytes reconstructed for graph editing and
export. Ordinary projects without passes use format 16. A pass definition in the project
or any reconstruction snapshot selects format 18 for ordinary saves or 19 for
extended saves. This build reads all four. Use 0.5.3 or later to reopen pass-bearing files.

The reader checks checkpoint references at open, pins that archive generation
while the document or its snapshots use it, and validates the restored bytes
before handing a checkpoint to the worker. An atomic save can copy unchanged
compressed checkpoint records. On the 205-contributor BodyParts3D anatomical
tree this reduced the archive from 9,443,281,021 to 2,639,182,022 bytes while
retaining all 120 checkpoints. Contact byte shuffling increased the size in a
full-history experiment, so the writer compresses the original records directly.

