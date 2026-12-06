# Workbench interaction rules

Use the [UI philosophy](ui_philosophy.md) when adding or relocating a control.

The stage tree stays above its resizable tools panel. Expand an SCP or VCP to see **Bound Objects** first, followed by its anatomical children. A shared guide appears beneath each owner. Selecting any copy edits the same object. Search finds names and construction types and reveals their parent branches. Loose construction lives under **Unbound objects**. The layer and slider icons below the tree open Guide and Model controls at the current sidebar width.

The viewport workspace menu opens on mirror display and visibility presets. Its eye opens per-category visibility and picking. Open Members to choose which objects are editable. Settings holds its name and display units.

A person shaping a skeleton should be able to select a bone, see what they selected, and try an edit without knowing what an SCP owns.

| When the user asks… | The interface should… |
| --- | --- |
| What did I select? | Reveal the selection on the model. Name it once in Properties. Show the facts that distinguish it, such as the curve type, point count and which body uses it. |
| What can I do here? | Put the likely first action in the bottom row. Use recognizable icons with their names on hover and keyboard focus. Put a gap or rule between editing and creating. Open a chooser only when the operation needs a value, such as the shape of a new body. |
| How do I do it? | Use direct input on the model. During point editing, show insertion, point operations and the knife directly. A checkmark finishes editing. In Split, point to the cut location. Offer exact segment and percentage on request. |
| Where are the other settings? | Give each setting one home. Dimensions and relationships belong to the selection. Brush radius belongs to painting. Show a point weight once vertices are selected. Keep advanced properties accessible by name. |

Choose a stage across the top. **Skeleton · SCP** opens the skeleton tree. **Guide** previews the surface and exposes its contributor settings. **Controls** opens the model shortcuts. **Tissue · VCP** opens existing tissues, or the guide if the project has none. Its Guide area adds painting, geodesic surfaces and layer transfer. **Final skin** opens the build, topology and diagnostic tools. Returning to a stage restores its last area. The hierarchy menu can show all anatomy.

**Overview** stays above the editor. Keep the selected object’s name, dimensions and connections there while a property topic scrolls below. Use the topic menu for a single job such as **Body fit** or **Deformers**. A modifier card identifies its control and where it acts. A single modifier opens directly. A longer stack starts folded so every modifier can be found. Expand one to edit its strength or weights. The card header carries its enable switch and order menu. [Blender modifier stack](https://docs.blender.org/manual/en/latest/modeling/modifiers/introduction.html)

**Review before packaging.** Run `python tools/workbench_layout_acceptance.py` in the configured development environment, then open the saved skeleton in the native app from source. Select a shared guide, frame it, enter point editing, select a point, and finish. Select a splittable body, cancel a cut, then make and undo one. At 1050 × 680 and a wider window, inspect the actual row, including open menus. A wrapped row of competing commands, a repeated heading, a clipped action or an unreachable old control means the change needs another pass.

The separation between a chosen tool and its settings also appears in the [Blender tool system](https://docs.blender.org/manual/en/4.5/interface/tool_system.html).
