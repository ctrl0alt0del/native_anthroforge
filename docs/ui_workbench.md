# AnthroForge workbench

The 0.4.8 workbench organizes commands by task and shows the active tool's next step beside the model. Projects use the existing geometry, attachment, and calculation behavior.

## Where to find things

Choose **Skeleton · SCP**, **Tissue · VCP** or **Final skin** below the menu bar. The tree stays visible when a stage tool opens beneath it. The [properties guide](workbench_properties.md) follows the pelvic pieces and shared shoulder Hook through the panels.

| Work | Location |
| --- | --- |
| Start a blank project | **Add a primitive**, **Open project**, and **Import graph SCP** in the viewport; **New SCP from mesh…** in the main menu for a mesh |
| New/open/save, recent projects, recovery, import, and inspection export | **File** and the existing shortcuts |
| Primitives, curves, points, surfaces, tissue, and images | **Create**. Ordered curve loft is under **Add a primitive → Build from curves**. |
| Create or attach a Fiber | Select a curve and use the bottom tool row. Geodesic curves offer **Create fiber**. The existing **Edit** command is also available. |
| Move, rotate, or scale | Move, Rotate and Scale icons above the viewport for eligible selections. The existing mouse-transform shortcuts open a gesture with Apply and Cancel. |
| Camera views, saved cameras, grid, X-ray, and overlays | **View** and **View options** above the viewport |
| Guide layers, boundary paint, and final skin | Open **Guide surface** beneath the stage tree or choose the **Final skin** stage. While painting, the active strip shows the drawing layer and next action. |
| Object shaping, geometry findings, dependencies, and point explanations | Use the right-hand property editor for shaping and **Selection details** in the workbench toolbar for inspection. The toolbar also contains the surface ruler. |
| Exposed properties and drivers | **Model controls**, with **Owned by selection**, **Affecting selection** and **Whole project**. A selection without controls links directly to project controls. Use **New driver** beside the scope selector to create a driver. Select a control’s name to edit its value or attachment policy. |
| Adding a group or grouping the root | Skeleton tree options beside its search field |
| Jobs, issues, or recent operation details | Bottom strip. **View** also opens Activity and Issues. |
| Attachments, update policy, and recalculation | **Calculation** in the bottom strip |
| Profiling, recording status, reveal report, and viewport timings | **View → Diagnostics**. The recording shortcut and Help actions remain available. |

## Curve placement and drafts

To place points on a guide, show the guide first. In **Place curve points → Options → Curve placement**, set **Draw on** to **Surface** and choose **Follow surfaces**. Leave **Selected geometry only** off. Each click uses the nearest visible guide or anatomy surface under the pointer. Ctrl is optional in this mode. In **View** or **Image**, hold Ctrl to snap individual points and release it to return to the configured plane. Snapping places the control points. It does not attach the curve or constrain the segments between points to the guide.

Every plain viewport click adds one point. Use **Finish curve** or Enter to commit the draft, **Remove last point** or Backspace to step back, and **Cancel** or Esc to exit. An open curve requires two points and a closed curve requires three. Branch placement joins a visible curve control point before placing the remaining points. A freehand stroke still creates a curve on release and leaves the tool ready for another stroke. Choose **Done** to exit.

When switching tools with an unfinished point draft or painted boundary, choose **Finish and switch**, **Discard and switch**, or **Keep editing**. Finish is available when the draft is valid. A completed ruler measurement stays visible after **Done**.

Search the tree by name or construction type. Hover or select a row to reveal its actions. Hover over a clipped name to read it in full.

Overview identifies the selection above its property editor. Each new selection opens a relevant topic. Switching topics or closing the editor applies to the current selection. Pane widths, Focus editor and named disclosure sections persist locally in `workbench.ini`. **View → Focus editor** hides document navigation.

## Context editors

Tissues start with inflation and principal dimensions. Boundary/taper, control-point
position and profile stations have their own disclosures. Preview opens Accept and Cancel under the viewport. Existing smoothing, cropping,
relaxation, fields, constraints and stacking remain in Shape. **Source & settings**
contains classification, presets, source replacement and
independence. Preview/cancel remains available; it is not a prerequisite for direct edits.

Shared curves show their consumers and an action to build a body along the guide. Fiber supports, pin workflows and
display radius remain available under **Fiber supports**. Source use, conversion and
creation actions follow the primary editor. Ordinary construction transforms and
parenting are grouped under **Transform & relationships**. Fibers retain their transform
restriction. Hook/lattice transforms and following have a separate disclosure.

Body SCPs open on **Body fit**, segment chains on **Segment chain**, and groups and imported meshes on **Transform**. Transform, Attachment, display/evaluation, duplication,
deletion, deformers, replacement, splitting and mirroring retain their existing operations.
Mirrors are read-only and offer **Select source** on every context page. Images retain
assignment, dimensions, presentation, calibration and parenting controls. Surfaces retain
source order, correspondence, branches, sampling and Realign. No controls are invented for
unsupported combinations.

Menu and selector text uses readable names; persisted codes and command arguments stay
unchanged. Dynamic calculation messages use the reserved status area or existing toasts,
not rows inserted between numerical fields. Editors remain instantiated across page
changes so those changes do not discard active drafts.

Inspect bounds long related-object lists to eight visible rows with scrolling and
search. Filtering keeps the search field and list height stable. Delegates are reused;
the application does not create a control for every related object at once.

## Retention and qualification

| Retained workflow | Qualification performed |
| --- | --- |
| Numerical entry/drag, cancellation and one-action Undo | Real Qt events, decimal/comma locales, integer and vector fields |
| Curve editing and tissue previews across pages | Workbench acceptance asserts edit/draft retention and unchanged document identity |
| Inspector values and modes | Raw command IDs tested separately from displayed labels |
| Tissue stages, geometry findings and dependency inspection | Existing collectors and operations through the Inspect page |
| Support/pin, replacement, retarget and mirror workflows | Existing portable authoring suite and shared capability checks |
| Recovery, Preferences and reports | Existing background interaction and portable suites |
| Visibility, focus and panel dimensions | Two window sizes, 150% scale and text audits |
| UI workload | Serial before/after Qt profiler recordings on the migrated assembly |

Final validation results and physical-interaction limits are recorded in the
[task evidence](tasks/ui-workbench.md). The [reviewed design](ui_overhaul_design.md)
records the original design. The [UI philosophy](ui_philosophy.md) guides new changes, and the [0.4.8 comparison](workbench_parity_048.md) traces earlier controls to their current locations.
