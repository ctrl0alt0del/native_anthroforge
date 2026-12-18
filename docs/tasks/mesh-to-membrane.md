# Mesh to Membrane

## Approved behavior

A user supplies geometry, chooses its correspondence to a drawing checkpoint and
approves one or more regions. The editor suggests a result that can be accepted without
tracing an outline. Shape takes priority over surface noise. Computation uses geometry
alone. No anatomical catalogue, precomputed control files or trained model is required.

| Decision | Contract |
| --- | --- |
| 1 | Read OBJ, STL and PLY with units and axis choice. Inspect all components. Remove degenerate and duplicate triangles. Require approval for shape-changing repairs. MCS requires a closed working component. |
| 2 | Place on the surface. Transport the frame on drag. Offer a heading gesture, side flip and uniform scaling. |
| 3, 19 | Show separate regions. Approve selected regions together as independent Membranes, one connected region per sheet. |
| 4, 5 | Block invalid geometry and ambiguous attachment. Show shape loss and uncertain openings for review. Retain real holes. |
| 6 | Preserve deliberate corners and retained tips. Generated samples are adaptive during editing. |
| 7 | Default to one side. Allow explicit mirroring through standard mirror rules and preview its effect. |
| 8, 16 | Use ordinary undo for each completed gesture and one step for the complete approval. |
| 9–11, 14 | Each imported mesh is a session-only object under Unbound objects. Multiple can be visible. Only the selection exposes editing controls. Omit source and draft from all project saves and recovery archives. |
| 12, 13, 18 | Successful approval consumes the imported mesh. Undo brings it back with editable state, redo consumes it again. The created sheet has no dependency on the input file. |
| 15, 21 | Own a concrete checkpoint. Recover placement on guide changes, invalidating previous results. Ask for review on unreliable correspondence. |
| 17 | Restore selection-specific tools, stage and overlays. Leave the current camera alone. |
| 20 | Warn before discarding unfinished meshes on close or project replacement. Ordinary saves are uninterrupted. |
| 22 | Duplicate by sharing immutable source data with independent fitting and editing state. |

## Invariants

Mesh fitting supplies ordered guide loops, protected points and a material interior.
Drawing, API creation and import share application-level preparation, guide routing,
clipping, validation and installation. Each point of the unoffset base has a unique
material contact. Subdivision can add points within a source face. No free spans,
Fiber construction, Tissue generation or implicit remirroring of the file.

For each graph control measure the closest distance to the full source in physical
units. Preserve that distance to the nearest face of the guide through docking and
subsequent edits. Reject obstructed moves. Never silently relax a constraint.

## Evidence and qualification

The research branch used a web editor, prepared MCS files and a separate worker.
The right serratus Head reference has a 274.2 cm² initial cut. Light, Balanced and
Strong yielded 352, 154 and 99 points respectively. The legacy solver allowed only
one closed rim. Test multiple regions, holes, different poses, tiny components,
nearby guide folds, invalid pieces and delayed jobs in production. Measure from raw
input and distinguish graph preparation, docking, cut and final validation times.

Check identical normalized inputs across clients. Test undo, redo, variants,
serialization, loss of input, rebuilding, mirror override and downstream editing.
The 0.6.2 baseline uses application history for session data. Preview publication
must precede a creation transaction. Waiting for the worker inside an edit timed out
during the design review.

## Production workflow

In **Tissue · VCP**, choose a current checkpoint in **Guide & controls**. Select
**Membrane from mesh** there or under **Create**. Confirm units and up axis.
The imported mesh appears under **Unbound objects**. With multiple parts the
largest is checked initially. Expand the list to choose others. Closed single
parts go straight to placement. Repair is opt-in. If separating a touching edge
creates additional parts, inspect the updated selection before continuing.

Move the mesh on the checkpoint, drag sideways with Turn to set heading, or
change scale and side. Dock, adjust the dots if needed, then find the outline.
Keep and Remove pin a local region. Project uses the silhouette from the current
view within the chosen radius. Tip constrains a corner near the outline. Changing
the global pose clears docking and surface corrections. Moving one control
preserves its original source gap. Undo restores the previous fit.

Compare superimposes the orange fitted mesh and green checkpoint patch. Review
the openings and the selected regions before creating. Inheriting mirror rules
can produce coincident copies. The inspector reports rule instances and distinct
reflected positions. The default suppresses inheritance. Finish each import before
closing the project. A save only includes accepted Membranes.

Source parts and Allow repair are remembered per import. If Reset placement
fails, the review still represents the previous successful preparation. Apply
the changes successfully or use **Revert source changes** before approval.
Escape and Cancel stop an in-progress file read. Edit the fit in Tissue · VCP.
Switching stages suspends its tools. A checkpoint ray test hides obstructed
controls and correction marks and excludes hidden handles from dragging.

## Application API

Use the same session for every command. Keep the ID from `mesh_fit.status`.
Each open, prepare, recover and preview returns a job token. Wait for completion
outside a transaction, then inspect state, error and meshes. An invalid part can
remain available for repair after import. Select a current checkpoint explicitly
when opening or use the active one.

| Command | Arguments |
| --- | --- |
| `mesh_import.open` | path, units in metres per unit (default 0.001), y_up, checkpoint |
| `mesh_import.choose` | mesh, parts as zero-based indices, repair. Stage source choices for this import without running preparation |
| `mesh_import.prepare` | mesh, parts as zero-based indices, repair, optional checkpoint_id for a fresh placement |
| `mesh_fit.edit` | mesh and action. Use move with point, transform with scale, heading in radians or flip, dock, control with index and point, or branch with index |
| `mesh_fit.edit` | Use mark with kind keep, remove, tip or project, point, radius_mm and axis toward the camera for project. Use clear to reset marks |
| `mesh_fit.edit` | Use level with value Light, Balanced or Strong, regions with indices, mirror, visible or name with value, duplicate or delete |
| `mesh_footprint.preview` | mesh. Inspect each region's area in cm², loops, points, warnings and error |
| `mesh_footprint.approve` | mesh. Returns the new Membrane IDs |
| `mesh_fit.recover` | mesh. Rebind saved contacts to its rebuilt checkpoint. Review placement and calculate a new outline |
| `mesh_fit.cancel`, `mesh_fit.status` | No arguments |

Status reports the current job's `owner` and token. Each mesh reports applied
`parts` and `applied_repair`, pending `chosen_parts` and `repair`, and
`source_pending`. Preview and approval reject unapplied changes. To revert,
call `mesh_import.choose` with the applied parts and repair flag.

## Implementation and checks

The application computes MCS on a reduced mesh per component, measures gaps on
the full input and blends control displacements using graph distances along the
surface. A local binary minimum cut trades occupied area against outline length.
The score combines two-sided normal intersections, proximity to active branches
and corrections on the checkpoint. Removing the prototype's single-root and
single-exterior constraints permits islands and openings. Marching crossing edges
gives closed loops. Smoothing and simplification feed the same normalized boundary,
geodesics, native clipping and installation used by drawing and scripting.
The material validator checks the unoffset patch against its parent triangles.
No fitted mesh or cached graph enters the document.

Coincident patches previously competed with their parent for the same depth
samples, particularly after leaving drawing mode. The viewport requests finer
perspective depth precision before publishing a parent checkpoint. It shifts
that rendered guide and its selection mask away along the camera rays. Other
geometry retains ordinary depth testing. Authored geometry, picking, attachment
and clearance stay unchanged. See the [desktop retest](mesh-to-membrane-qa.md).

An enclosure rebuild can replace both the checkpoint ID and the guide asset.
Recovery uses the original ID when available. A retired ID requires a unique
match on step kind, construction action and contributor list. Landmark matching
then runs against the replacement material. An ambiguous successor or missing
ancestry requires a new placement. The integration test rebuilds the guide
with a changed resolution, rejects the stale approval, recovers the docked
controls and creates both sheets on the new checkpoint.

Measured on the Head checkpoint in a private session, using the largest part
of each raw STL and Balanced smoothing. Times include worker scheduling and
publication. The cut column includes routing, clipping and validation.

| Sample | Import + preparation | Cut and validate | Points | Triangles |
| --- | ---: | ---: | ---: | ---: |
| Serratus anterior | 6.11 s | 0.86 s | 151 | 3,083 |
| Pectoralis minor | 1.07 s | 0.42 s | 43 | 1,172 |
| Pectoralis major | 1.11 s | 0.64 s | 60 | 2,079 |
| External oblique | 14.49 s | 1.21 s | 164 | 6,338 |
| Rectus abdominis | separate and review, then 2.64 s preparation | 0.66 s | 58 | 2,284 |
| Latissimus dorsi | 3.94 s with repair | 0.87 s | 69 | 2,775 |

The first metre-scale ray test missed 78 of 100 interior hits on a 1 mm
triangulated grid. Scaling the ray directions and converting the parameters
back to metres kept the same geometry and recovered all 100. On serratus this
changed the Balanced outline from 154 to 151 points and the cut from 273.75 to
274.85 cm². The approved sheet retained its 151 points after a package round trip.

Rectus required separating a four-triangle shell. Latissimus required separating
non-manifold edges. Ordinary welding and hole filling failed both. The split
preserves every triangle and exposes newly disconnected pieces. Very small pieces
or open inputs can still fail graph preparation. A valid sheet does not establish
an anatomical match. The user supplies correspondence, especially when pose,
source frame, guide topology or coverage differs. The sampled cut can miss narrow
gaps or pick up nearby surfaces. Review with Compare before approving.

See [application tests](../../tests/test_mesh_fit.py) for regional topology,
obstruction, cancellation, session isolation and atomic approval checks.
