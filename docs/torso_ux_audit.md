# Torso authoring UX audit

The 0.4.7 Windows workbench let a first-time evaluator build a rough skeleton and widen its upper torso. Muscle authoring stopped after the evaluator painted a boundary because entering paint mode hid **Pick interior** and **Create tissue**. Restore those controls in the shipped workbench. In the proposed UI, carry the user's intent from the first stroke through editable Fibers and a Membrane, then make muscle creation and resizing easy to find.

The walkthrough ran on December 5, 2026, from an empty project in the packaged Windows 0.4.7 build. The assumed user knows basic 3D view navigation and understands the anatomy they want to sketch. They are new to AnthroForge's construction types, guide layers, and drivers. The exercise is a simulated first-use review of one workflow. The existing workbench shipped in 0.3.7. The proposed workflow below follows the confirmed Muscle Paint requirements (now postponed) and adds interaction proposals for primitives, curves, and shortcuts. [Cognitive walkthrough method](https://www.nngroup.com/articles/cognitive-walkthroughs/) · [Shipped workbench design](ui_overhaul_design.md) · [Muscle Paint requirements](specification_muscle_paint.md)

## Walkthrough findings

| Finding | Priority | Observed result | Effect on first use |
| --- | --- | --- | --- |
| F1 | P0 | **Guide → Paint muscle boundary** accepted strokes on Layer 0. The replacement pane showed curve creation controls and omitted **Pick interior** and **Create tissue**. In the matching 0.4.7 source archive, `Main.qml` hides `GuidingSurfacePane` while drawing is active, and that pane owns both finish actions. | The user can see a painted boundary and has no visible way to turn it into a muscle. |
| F2 | P1 | **Create → Create Tissue** stayed disabled for an ordinary curve, after **Attach Curve**, and for a closed-boundary Surface. **Attach Curve** added Fiber-support controls while the object still appeared as a Curve. | The release requires an Anchor, Fiber, or Membrane. The menu offers no way to tell which source is suitable or how to get one. |
| F3 | P1 | A **Segment chain**, **Curve deformed capsule**, and two **Curve deformed cylinder** arches produced the skeleton. At a wide zoom, the rib's Bézier handles crowded together under the nearly constant-size transform gizmo. | Users lose the target they were editing when they zoom out to judge the torso proportions. |
| F4 | P1 | After entering `Spine` and creating a capsule, the capsule acquired `Spine` when focus left the name field. Focusing the cylinder's name later displayed stale `Pelvis` text. Pressing Enter before changing objects committed the intended names. | The inspector can rename the wrong object. |
| F5 | P1 | The shortcut target picker returned no match for its displayed row text. Searching `Upper ribs` and scrolling exposed the axis choices. A click while the list moved chose Y. After correcting the target to X, `1.00 → 1.35` visibly widened the upper rib arch. | The author has to guess the search syntax and can bind the wrong axis. |
| F6 | P1 | The desktop displayed **Calculation failed** while both pectorals had current accepted geometry at `0.08 m` and Layer 1 showed **Waiting**. The issue checker separately reported a `TissueDiagnostic` serialization error for both muscles. | The status bar alone cannot tell a user whether changing fullness worked or which downstream stage needs attention. |
| F7 | P1 | In the final recheck, starting paint and pressing Escape before any stroke left **Show drawing layer** checked and marked the workspace unsaved. Restoring the checkbox fixed the view. Reopening still prompted to save or discard changes. | An abandoned tool changes the view and triggers a save prompt even when the user has drawn nothing. |
| F8 | P2 | The Guide pane put five solver fields before **Paint muscle boundary**. In the inspected layout, the viewport had roughly one third of the window width. | Setup competes with the starting action and leaves less room to trace and inspect the model. |
| F9 | P2 | After deliberately exposing the raw scale and its named driver in the same fixture, **Shortcuts → All** presented the raw vector fields and **Shoulder width** at similar prominence. | The user has to infer which control owns the current value and which one to edit. |
| F10 | P1 | **New driver** started a real scalar at `0`. A valid scale driver needed the neutral value `1.00` before applying its direct `value` formula. | Linking a default input to scale can submit an invalid or unintended value before the user makes the intended edit. |

The skeleton is a geometric stand-in. **Shoulder width** sets the upper rib arch's X scale as a proxy for shoulder breadth. The saved first-pass project is `Torso walkthrough.anthroforge`. In the assisted continuation, `Torso with pectoral shortcuts.anthroforge`, the evaluator used the packaged command interface to create and wire both native muscles, then increased **Pectoral fullness** from `0.02` to `0.08 m` through the desktop. Both accepted results regenerated, chest depth visibly increased in the side view, and the two values survived a save and reopen.

## UX assessment

Ratings describe this workflow on a 1–5 expert scale. A 1 means the interaction prevents completion, a 3 means it works with substantial friction, and a 5 means it is clear and dependable. A dash marks a factor that needs other evidence. [UX Audit and Rethink rubric](https://github.com/mastepanoski/claude-skills/blob/main/skills/ux-audit-rethink/SKILL.md) · [IxDF UX factors](https://ixdf.org/literature/article/the-7-factors-that-influence-user-experience) · [IxDF usability characteristics](https://ixdf.org/literature/article/an-introduction-to-usability)

| UX factor | Rating | Walkthrough evidence |
| --- | --- | --- |
| Useful | 4 | Native primitives, editable rib curves, and drivers address the task. The same build generated both muscles through its command interface. |
| Usable | 2 | The visible path stops during muscle creation. The other stages need several mode changes or inspector searches. |
| Findable | 1 | A disabled Create Tissue action offers no route to a valid source. Active paint hides the finish actions. |
| Credible | 2 | Stale names and a broad calculation failure reduce trust in which object changed and whether its visible result is current. |
| Desirable | — | Assess perceived quality with representative users performing the task. |
| Accessible | — | The walk revealed a viewport readability problem. Keyboard reachability, assistive technology, and display scaling require separate checks. |
| Valuable | 4 | One authored control can drive both pectorals, and a second can alter upper-torso width independently. This value was demonstrated after setup. |

| Usability characteristic | Rating | Walkthrough evidence |
| --- | --- | --- |
| Effectiveness | 2 | Skeleton construction and resizing succeeded. Desktop muscle creation did not reach a commit. |
| Efficiency | 2 | Rib placement required leaving primitive editing. Duplication was below other inspector sections. Selecting a driver target took repeated searches and scrolling. |
| Engagement | — | Evaluate with representative users. |
| Error tolerance | 2 | Escape provides a paint exit. No visible path completes that paint, and switching objects can apply a rename to the wrong target. |
| Ease of learning | 1 | A first-time user must infer source-type requirements and uncover an unavailable next step. |

| Interaction dimension | Rating | Design implication |
| --- | --- | --- |
| Words | 2 | Name the required source and tell the user how to obtain one. Label width, depth, and height at the point of editing while keeping the axis visible. |
| Visual representations | 2 | Maintain legible selected paths and hit targets at whole-torso zoom. Give paint, pending results, and accepted geometry distinct visual states. |
| Physical objects and space | 2 | Keep finish controls near the viewport. Check pointer and keyboard access when panes narrow or the display scales up. |
| Time | 2 | Keep the target row stable during selection. Show immediate acknowledgment of edits and identify the object or guide doing background work. |
| Behavior | 1 | Preserve the action that completes the current mode. Bind a text edit to its originating object and make partial recalculation outcomes explicit. |

The same interaction principles apply beyond this model. An active tool needs visible completion and exit actions. A new selection needs a fresh editor value. Status belongs to the affected object or stage. The reported experience elsewhere in the app gives these patterns practical importance, and tasks outside torso authoring can check how widely they recur. [IxDF interaction design dimensions](https://ixdf.org/literature/topics/interaction-design) · [Nielsen usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)

### Impeccable critique

This was a direct review of the packaged Qt desktop workbench, with a live recheck of the saved torso, Shortcuts, and the Guide-to-paint transition. The proposed Muscle Paint flow was reviewed against its specification (Muscle Paint is now postponed). The native QML viewport calls for visual inspection, so the score uses direct evidence and the heuristics rubric. [Impeccable critique playbook](https://github.com/pbakaus/impeccable/blob/main/skill/reference/critique.md)

The workbench is specific to 3D anatomy authoring. The Anatomy and Construction views reflect different objects, axis views help with placement, and named shortcuts let users adjust the model by intent. Keep those strengths. The Guide pane's five solver fields and two creation actions are competing choices for someone trying to start one muscle. The greatest drop in confidence happens after the user enters paint, sees their work on the model, and loses the next action. The successful end of the task should be the named muscle selected in the viewport with a visible way to adjust it.

| Nielsen heuristic | Score | Change that would earn the next point |
| --- | --- | --- |
| Visibility of system status | 2/4 | Attribute the current muscle output and next guide status separately (F6). |
| Match with the user's language | 2/4 | Explain when a Curve becomes an eligible Fiber and identify affected anatomy by name (F2). |
| User control and freedom | 2/4 | Keep completion and Exit available. Restore the drawing view when the user exits paint (F1, F7). |
| Consistency and standards | 2/4 | Keep object identity and the next action stable as modes or selections change (F1, F4). |
| Error prevention | 1/4 | Bind names to their originating objects and seed a scale shortcut from its target value (F4, F10). |
| Recognition over recall | 1/4 | Show the next action and the required source beside the blocked action (F1, F2). |
| Flexibility and efficiency | 3/4 | Let users expose a property from its Shape control and focus its shortcut directly (F5, F9). |
| Minimalist design | 2/4 | Put muscle authoring above solver settings and make the driven property subordinate to its named shortcut (F8, F9). |
| Error diagnosis and recovery | 1/4 | Identify the failed stage and offer recovery at the associated object, guide, or boundary (F1, F2, F6). |
| Help and documentation | 2/4 | Place a short recovery instruction at the blocked action and link to details from there (F2, F3). |
| **Torso workflow** | **18/40** | The blocking paint handoff takes priority. |

A first-time 3D author sees a plausible **Create Tissue** label but must infer the source type and locate Guide on their own. A repeat author expects **Shortcuts → All** to be the fast path and has to distinguish the named driver from the raw property. A user relying on keyboard cues or a zoomed-out view needs a persistent action focus and a legible selection target. Keyboard-only and assistive-technology checks belong in the retest.

## How to do it in the 0.4.7 workbench

1. **Block out the skeleton.** Choose **Create → Primitive → Segment chain**. Use the X side view and the **Rotate** gizmo to stand the chain upright. Name it `Spine` in **Shape** and press Enter before creating another object. Select the spine before adding the **Curve deformed capsule** for the pelvis or a **Curve deformed cylinder** for the rib. The release creates those primitives as children of the selected spine.
2. **Shape and place the ribs.** In the Y front view, select the cylinder. Use **Finish editing** to leave curve editing and the **Move** gizmo to raise it to the chest. Use **Shape → Edit Primitive** to drag the two inward Bézier handles and bend the rib. Finish editing, find **Duplicate** farther down **Shape**, and move the copy lower. At wide zoom, return to a working zoom before trying to grab a handle. [Workbench control locations](ui_workbench.md)
3. **Expose shoulder width.** Select the upper rib. Open **Shortcuts → New driver**, name it `Shoulder width`, and set its Real Scalar value to `1.00` before adding a target. Search for the object name `Upper ribs` and choose **Transform scale · X** after the list stops moving. Use the expression `value` to drive the X component. [Driver values, dimensions, and formula semantics](shortcuts_030.md)
4. **Author each pectoral on the skeleton guide.** In **Guide**, choose the current **Layer 0 · skeleton** and start **Paint muscle boundary**. Paint a connected boundary on one side of the chest. The intended release sequence continues with **Pick interior**, a click inside that boundary, and **Create tissue** after the patch is ready. In the tested build, the pane hides those actions as soon as painting starts. On a copy of the same project, the 0.4.7 command interface completed both sides using `guide.paint.preview`, `wait`, `guide.paint.status`, and `guide.paint.commit`. This was an assisted QA continuation.
5. **Resize from Shortcuts → All.** A Real Length driver named `Pectoral fullness` can write the active side's inflation **Amount** on both pectorals with `value`. In the assisted project, the evaluator entered `0.08 m` in the desktop and checked chest depth from the side. Set `Shoulder width` to `1.35` for the broad upper-rib silhouette. Check the muscle geometry and the relevant guide status independently, then save and reopen. [Shortcut scope and influence](shortcuts_030.md)

To create a standalone guide Fiber, the 0.4.7 source exposes **Shape → Curve → Path engine → Geodesic** on an ordinary curve and **Edit → Create Fiber from geodesic Curve**. Start with an ordinary curve on the current drawing layer. Wait for its geodesic path to evaluate before converting it. This alternate route was checked against the release source and is a separate test case for the desktop retest.

### Repair the old UI in place

- Keep one action location in the active tool area. Start with **Paint muscle boundary**, show **Pick interior** after the boundary can be submitted, and show **Create tissue** when the patch is ready. Keep **Cancel** visible throughout and return focus to the paint entry point when the tool closes. Present the drawing layer as a temporary view override so starting and canceling the tool leaves a saved project clean. Move solver fields below authoring under an expandable **Guide settings** section.
- At **Create Tissue**, explain the requirement for the selected object. For an eligible geodesic curve, point to the existing **Create Fiber from geodesic Curve** action. For a generic curve or surface, point to the existing **Guide** workflow. Show the authored construction type beside its name consistently.
- Give the active curve and its handles a readable minimum screen-space size. Use shape, outline, and focus as well as color to distinguish points and tangents. Keep picking aligned with the drawn handle. When transform axes obscure the active edit target, reposition or de-emphasize the axes while keeping the selection and a **Frame selected** route available.
- Commit or cancel a name edit against its original object before rebinding the inspector. Seed a new scale binding from the current property value, label its axis, and match searches against the visible target description. Preserve the target identity from pointer press to release. When a field is driven, show **Driven by Shoulder width** and link to that control. Report muscle evaluation, guide build, and diagnostic failures beside their respective objects or layers.

## Proposed new UI workflow

| User goal | User action | Feedback and recovery |
| --- | --- | --- |
| Start a skeleton from a blank project | Choose the same native primitives from **Create** or the viewport rail. Use the front or side view and the primary Shape fields to place the spine, pelvis, and two rib arches. Name each object in the inspector. | Show the new primitive and its parent immediately. Put **Edit Primitive**, **Transform**, and **Duplicate** near the primary controls when available. Finish a name edit on its originating object even if creation or selection changes. Keep the viewport the largest work area in the default layout. At narrower widths, use the existing **Focus editor** route and keep the active action and Exit reachable. |
| Edit while seeing the whole torso | Select the rib and enter curve editing directly. Move a control point or tangent, zoom out, then return to the same edit. | Keep selected paths and handles legible against geometry. Use the visible handle for picking and keep a fit-to-selection route available. Distinguish point, tangent, and object transforms. |
| Add a control for the desired dimension | From the upper rib's X-scale control, use a proposed **Add to Shortcuts** action. Name it `Shoulder width`. After creating both pectorals, start from one muscle's inflation Amount and add the other muscle's Amount as a second target. Name the shared control `Pectoral fullness`. | Start with the selected property's current value and unit. Show the objects and properties that will change before the first edit. Put formulas and target management behind the shortcut's options. **All** exposes both named controls together. |
| Paint the pectoral bases | Open **Paint Muscle** and start a named painting for each side. Use **Directional** strokes to define the base and fiber direction across eligible chest primitives. Use **Perimeter** to refine coverage, and adjust proposed attachment strips or a gap depth only where the stroke calls for one. | Keep the active painting, flow, coverage, and start/end supports visible across camera changes. Identify an unsupported span or missing attachment on the model and explain the corresponding correction. The other pectoral stays a separate painting. |
| Create editable sources, then muscle | Choose **Generate Membrane** for each finished painting. The tool selects the generated Membrane. Choose **Create Tissue** with the Muscle preset. | Generation shows the resulting Fibers and Membrane as editable construction. The next action stays visible. A generation failure preserves the preceding accepted result and identifies the affected region. One Undo reverses generation while preserving its strokes. Successful tissue creation discards its associated temporary painting. |
| Change proportions and check the result | Open **Shortcuts → All** and change pectoral fullness and shoulder width independently. Check the chest from the side and upper-torso width from the front. Save and reopen. | Identify which named objects each value drives. Show whether their geometry is updating, accepted, or failed, along with the separate guide-layer state. Preserve the last complete visible result during recalculation. |

The proposed primitive and shortcut controls reuse existing operations. The new painting sequence follows Muscle Paint's explicit **Generate Membrane**, **Update Membrane**, and **Create Tissue** contract. A Perimeter stroke refines coverage directly. Named paintings live in the editing session and generated construction persists in the project. **Generate Membrane** is the direct action once the painting is ready. [Confirmed Muscle Paint requirements](specification_muscle_paint.md)

### State and action copy

Use the same visible action location as the tool progresses. Button text names the operation. A short line in the same area identifies what the user needs to do or what is waiting. Keep advanced numerical settings out of this spot.

| UI and state | Primary action or feedback | Proposed copy beside it |
| --- | --- | --- |
| 0.4.7 Guide paint with open segments | **Pick interior** becomes available when the boundary can be submitted | Join the ends of the painted boundary. |
| 0.4.7 Guide paint choosing an interior | Viewport guides the click | Click inside the painted boundary. |
| 0.4.7 Guide paint preview ready | **Create tissue** beside the highlighted patch | — |
| Muscle Paint draft missing an end attachment | Bring the affected strip into view | Move the highlighted end strip onto an eligible support. |
| Muscle Paint draft ready | **Generate Membrane** | — |
| Muscle Paint result generated | Select the editable Membrane and offer **Create Tissue** beside it | Pectoral Left membrane is ready. |
| Either UI with a successful muscle edit and a waiting guide | Keep the changed shortcut value visible and link to the guide | Both pectorals updated. Layer 1 is waiting. |

## Validation and delivery order

1. **Unblock the shipped guide tool.** Exercise the packaged Windows build from a blank project. Paint one connected boundary, pick the interior, and create a native muscle through visible controls. Test disconnected strokes, pending preview, and retry with the strokes still present. Start and immediately cancel paint with drawing-layer visibility both on and off. Verify the previous setting, focus, and saved state. Capture the active tool before drawing and when the patch is ready.
2. **Validate shared editor behavior.** Switch selection while a name is being edited and verify that only the originating object can change. Edit a rib at working and whole-torso zoom, then repeat at the existing 1050 × 680 and 1440 × 900 workbench sizes and at 150% scaling. Create a width shortcut and verify neutral initialization, target selection by mouse and keyboard, Undo, and the visible change. Search using the entire visible target row and repeat with a similar name and a neighboring axis. Check the same behaviors on another primitive and another editable curve. [Existing workbench qualification](tasks/ui-workbench.md)
3. **Qualify the new painting interaction.** Starting from the same native skeleton, complete two separate paintings, verify their support strips and generated sources, and create both muscles. Test a missing attachment, a disconnected stroke, Undo Generate, and save/reopen of generated construction. Confirm both pectoral targets publish accepted geometry after changing one control, and compare the upper rib at `1.00` and `1.35`. Record guide and issue-check status separately from muscle acceptance. [Muscle Paint acceptance requirements](specification_muscle_paint.md#10-research-and-future-implementation-acceptance)
4. **Observe first-time users of each UI.** Give people familiar with 3D tools an empty project and the goal of creating a simple torso, adding pectorals, and changing both proportions using shortcuts. Give them the goal before showing any menus, terms, or steps. Record task completion, first action, wrong turns, assistance needed, time to a useful result, and whether they can tell an accepted result from a pending guide. Include a separate curve or Fiber task to test whether the improvements transfer beyond the torso. [NN/g usability testing](https://www.nngroup.com/articles/usability-testing-101/)


## 0.4.8 workbench verification

The Windows regression walkthrough uses native primitives and the production Qt
controls. It checks naming across a selection change, handle selection and dragging
while zoomed out, open-boundary and invalid-interior feedback, Escape recovery,
and creation of the two tissues through Guide. It runs at 1440 × 900 and 1050 × 680
logical pixels and was visually reviewed at 150% display scaling.

Create the shortcuts from the upper rib’s X scale and the left tissue’s inflation
field. Find the right tissue by its displayed target label. When the target already
has the same value, linking it keeps both authored values. Shortcuts → All shows both
named controls and the accepted geometry state for each pectoral. The walkthrough
checks 1.00 → 1.35 for width, 0.02 m → 0.08 m for both tissues, Undo and Redo for
width, and the stored values after reopening. Guide layer status remains in Guide.

The regression fixture is a geometric stand-in for the torso. The desktop run is a
scripted interaction check. The separate uncoached user study described above is
still pending. [Windows walkthrough](../tools/workbench_048_acceptance.py)
