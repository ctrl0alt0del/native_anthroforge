# Properties and tools in AnthroForge 0.4.8

Select an object in the viewport or the object browser. Its name at the top of Properties is editable. The adjacent menu contains object actions, including Duplicate for SCPs and Delete. Inspect opens evidence under the viewport.

| To change or inspect | Where to go |
| --- | --- |
| A body piece | Select the body and open Geometry. Width, Depth, Fit entire curve, Fixed length, Position along curve and the source guide are together. Hover or edit a partial piece’s length or position to highlight its span on the guide. Bodies with several guides have a piece chooser. |
| A transform or an attachment | On an SCP, open Transform or Bindings. Follow the linked parent or expand Change parent to replace it. Pick anchor starts a viewport gesture. The exact anchor, rotation, recapture and origin controls are in the attachment editor. |
| The pelvic pieces | Select `pubis_arc` to see its consumers. Create body from this guide uses the existing primitive operation. Open the piece’s Deformers, then Add deformer or modifier and Lattice on base piece to shape the mesh before the bend. Geometry lattice acts on the generated mesh. |
| A shared Hook or cage | Select the control to see its named bindings and stages. Follow a linked name to visit the target. A lattice shows its U, V and W point counts and interpolation together. Add binding opens the SCP picker. |
| Split a shoulder body | Select a child body with one independent open Bézier or polyline guide and whole-guide fitting. Choose Split below the viewport and click an interior location on the guide. Options also accepts a segment and percentage. The resulting Hook joins the two ends. Undo split restores the body. Edit mode also retains the command for splitting at several selected authored points. |
| Make a muscle fuller | Select its tissue and change the inflation value for the active part and side. Preview inflation edits exposes Accept and Cancel below the viewport. A driven value links to its model control. |
| Find controls for a part | On a body, choose Bindings and Model controls affecting this object. The left pane can show controls owned by the selection, controls affecting it through dependencies, or the whole project. Use Objects above the task to change selection. |
| Draw, edit or paint | The row beneath the viewport names the active tool. Options contains projection and fit for drawing, exact coordinates for the cursor, and brush settings for weight painting. Field selection and painting have separate Finish actions. |
| Work on guides or final skin | Surface tools opens Guide layers or Final skin on the left. Locate a contributor from its Draft skin disclosure. Guide placement actions stay beneath the viewport. View options controls mirror, guide and skin visibility. |
| Understand a result | Inspect offers relationships, geometry, placement and tissue stages where applicable. A topology-lock link opens its blockers. Model-control inspection, saved-fit accuracy and final-skin diagnostics also open under the model. Activity and Issues share that space. |

## Precision editors

Custom Hook falloff shows the native evaluated curve, point coordinates and handle types. A segment chain shows paired position and radius-scale values. Muscle section profiles show four numbered stations with depth and peak. Exact weights, member indices and bulk profile input remain available. Drag a deformer by its grip or use Up and Down in Binding settings to reorder it within the same target and stage. Source replacement, making a curve independent, attachment recapture, mirror dependency review, fitting and pending export retain their existing review or command paths.
