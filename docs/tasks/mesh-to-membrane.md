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
