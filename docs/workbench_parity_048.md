# 0.4.8 workbench functionality comparison

**Baseline.** `7be75b34` is the first parent of `6cf4cc65`, the first commit in the 0.4.8 workbench redesign. The baseline commit itself changed only the Muscle Paint specification. The comparison starts at that native workbench, includes the redesign through `b85bfa97`, and covers the finishing changes shipped with this note.

**Recovered.** Construction search previously matched the object name and type together. The unified tree had lost type matching. On the same skeleton, searching for `LaTTiCe` in the old Construction list and the repaired tree returns the same ten distinct objects. The tree also shows their parent paths and can list a shared object more than once.

A second check followed a guide selection with a pectoral selection. Overview could stay hidden after its previous content measured zero, concealing the inflation amount. The revised Overview follows selection and explicit disclosure. Content height now determines only the space it occupies.

| Earlier entry point | Current entry point and behavior checked |
| --- | --- |
| Anatomy and Construction lists | The stage tree shows owners, Bound Objects and Unbound objects. Show all anatomy widens its scope. Row options retain hide, viewport picking and deletion. |
| Curve toolbar and viewport placement | Create offers points, curves, primitive shapes and placement at the cursor. The bottom row holds editing, point insertion, branching, split, finish and cancel. Placement now continues on successive clicks until Finish or Enter. This replaces the old Shift-click continuation gesture. |
| SCP, control and construction inspectors | Overview handles renaming and object actions. The topic menu leads to body fit, sampling, transforms, attachment, modifiers, thickness and calculation. Selecting a related object and framing it still have separate actions. |
| Guide, tissue and final-skin settings | Stage trays hold guide layers, contributors, solver and final topology. A tissue opens on Shape. Regions and fields lead to their viewport tools. Custom skin symmetry still accepts all three components of its origin and normal. |
| Shortcuts and drivers | Model controls contains owned, affecting and project scopes. A field’s context menu can expose a property or open its driver. |
| Workspace, inspection and diagnostics | Workspace modes contain membership, units, presets, visibility and picking. The evidence drawer holds selection and calculation details. File, Edit, View and Help retain document and application actions. |

**How this was checked.** Starting at `Main.qml`, the source comparison followed component declarations and literal QML/JS references through 184 baseline and 213 redesigned files. It compared literal operation names, application method calls, edited settings, control identifiers and changed action labels. All 149 baseline direct `App.<model>.<method>` calls still had a reachable caller. The two missing literal rename operations moved into the typed selection adapter. The earlier Outliner, Construction list and Curve toolbar were traced to their replacements.

The native checks used copies of the skeleton and a two-pectoral authoring project. They exercised selection, search, guide editing, modifier ordering and undo, shell options, stage switching, shortcut-driven proportions, saving and reopening. The comparison establishes routes for the remaining controls. Rare backend combinations and every individual parameter value were outside the interactive check.
