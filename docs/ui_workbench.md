# AnthroForge workbench

The 0.4.8 workbench organizes commands by task and shows the active tool's next step beside the model. Projects use the existing geometry, attachment, and calculation behavior.

## Where to find things

The workbench toolbar sits below **File**, **Edit**, **View**, and **Help**. It
groups **Create**, **Surface tools**, **Inspect**, and **Model controls** above
the viewport. The guide to [Properties and contextual tools](workbench_properties.md) follows the pelvic pieces and shared shoulder Hook through the redesigned panels.

| Work | Location |
| --- | --- |
| Start a blank project | **Add a primitive**, **Open project**, and **Import mesh** in the viewport |
| New/open/save, recent projects, recovery, import, and inspection export | **File** and the existing shortcuts |
| Primitives, curves, points, surfaces, tissue, and images | **Create**. Ordered curve loft is under **Add a primitive → Build from curves**. |
| Create or attach a Fiber | Select a curve and use **Properties**. Geodesic curves show **Create Fiber**. The existing **Edit** command is also available. |
| Move, rotate, or scale | Labeled tools above the viewport for eligible selections. The existing mouse-transform shortcuts open a gesture with Apply and Cancel. |
| Camera views, saved cameras, grid, X-ray, and overlays | **View** and **View options** above the viewport |
| Guide layers, boundary paint, and final skin | **Surface tools**. While painting, the active strip shows the drawing layer and next action. |
| Object shaping, geometry findings, dependencies, and point explanations | **Properties** and its **Inspect** action below the viewport. Surface ruler and measurements are under **Inspect**. |
| Exposed properties and drivers | **Model controls**, with **Owned by selection**, **Affecting selection** and **Whole project**. A selection without controls links directly to project controls. **Advanced controls** contains driver creation. |
| Adding a group or grouping the root | **Object groups** menu in the Anatomy outliner |
| Jobs, issues, or recent operation details | Bottom strip. **View** also opens Activity and Issues. |
| Attachments, update policy, and recalculation | **Calculation** in the bottom strip |
| Profiling, recording status, reveal report, and viewport timings | **View → Diagnostics**. The recording shortcut and Help actions remain available. |

## Curve placement and drafts

Every plain viewport click adds one point. Use **Finish curve** or Enter to commit the draft, **Remove last point** or Backspace to step back, and **Cancel** or Esc to exit. An open curve requires two points and a closed curve requires three. Branch placement joins a visible curve control point before placing the remaining points. A freehand stroke still creates a curve on release and leaves the tool ready for another stroke. Choose **Done** to exit.

When switching tools with an unfinished point draft or painted boundary, choose **Finish and switch**, **Discard and switch**, or **Keep editing**. Finish is available when the draft is valid. A completed ruler measurement stays visible after **Done**.

Both navigation views offer search. Anatomy row actions appear on hover or selection,
leaving more room for inactive object names. Clipped names expose their full text on hover.

The inspector remembers Properties or Details for each object category. Pane widths, Focus editor
and named disclosure sections persist locally, beside the preferences file in
`workbench.ini`. They do not change the project or create Undo entries. **View → Focus
editor** hides document navigation without changing the anatomical workspace.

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

SCPs open on Geometry, beside Transform and Bindings. Transform, Attachment, display/evaluation, duplication,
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
remains the rationale; its HTML concept is illustrative, not the runtime application.
