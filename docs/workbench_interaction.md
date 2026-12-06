# Workbench interaction rules

A person shaping a skeleton should be able to select a bone, see what they selected, and try an edit without knowing what an SCP owns.

| When the user asks… | The interface should… |
| --- | --- |
| What did I select? | Reveal the selection on the model. Name it once in Properties. Show the facts that distinguish it, such as the curve type, point count and which body uses it. |
| What can I do here? | Put the likely first action in the bottom row. Use recognizable icons with their names on hover and keyboard focus. Put a gap or rule between editing and creating. Open a chooser only when the operation needs a value, such as the shape of a new body. |
| How do I do it? | Use direct input on the model. During point editing, show insertion, point operations and the knife directly. A checkmark finishes editing. In Split, point to the cut location. Offer exact segment and percentage on request. |
| Where are the other settings? | Give each setting one home. Dimensions and relationships belong to the selection. Brush radius belongs to painting. Show a point weight once vertices are selected. Keep advanced properties accessible by name. |

The named **Objects**, **Guide layers**, **Final skin** and **Model controls** tabs switch work areas in one click.

The fixed identity band holds the object name and type. **Overview** puts editable dimensions on the open panel and destinations in a recessed **Connections** area. **All properties** opens one named subject at a time. Its navigation stays above the scrolling form.

**Review before packaging.** Run `python tools/workbench_layout_acceptance.py` in the configured development environment, then open the saved skeleton in the native app from source. Select a shared guide, frame it, enter point editing, select a point, and finish. Select a splittable body, cancel a cut, then make and undo one. At 1050 × 680 and a wider window, inspect the actual row, including open menus. A wrapped row of competing commands, a repeated heading, a clipped action or an unreachable old control means the change needs another pass.

The separation between a chosen tool and its settings also appears in the [Blender tool system](https://docs.blender.org/manual/en/4.5/interface/tool_system.html).
