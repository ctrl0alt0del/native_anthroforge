---
name: AnthroForge
description: Anatomy built by construction, from the skeleton outward
colors:
  accent-amber: "#edb17e"
  accent-amber-hover: "#f7c99e"
  accent-ink: "#271b14"
  focus-cream: "#ffe1b9"
  selection-umber: "#44372f"
  selection-border: "#856247"
  background-deep: "#161a20"
  canvas: "#191e25"
  field-well: "#1b2128"
  chrome: "#20252c"
  panel: "#242a32"
  header: "#303842"
  hover: "#3a4654"
  divider: "#353e49"
  border: "#4c5866"
  text: "#eef1f5"
  text-muted: "#abb6c4"
  success: "#8bc6a3"
  danger: "#ef9393"
  guide-ink: "#70e8e1"
  curve: "#c595f2"
  curve-hover: "#e9d2ff"
  curve-point: "#ffd166"
  handle: "#72b7ff"
  control: "#6fcbe1"
  snap: "#a5ee86"
  axis-x: "#e17e85"
  axis-y: "#92bf83"
  axis-z: "#7ea6df"
typography:
  heading:
    fontFamily: "Segoe UI, sans-serif"
    fontSize: "15px"
    fontWeight: 600
  body:
    fontFamily: "Segoe UI, sans-serif"
    fontSize: "12px"
    fontWeight: 400
  label:
    fontFamily: "Segoe UI, sans-serif"
    fontSize: "11px"
    fontWeight: 400
  caption:
    fontFamily: "Segoe UI, sans-serif"
    fontSize: "10px"
    fontWeight: 400
  evidence:
    fontFamily: "Consolas, monospace"
    fontSize: "10px"
    fontWeight: 400
rounded:
  sm: "3px"
  md: "5px"
  lg: "6px"
spacing:
  compact: "4px"
  related: "8px"
  inset: "12px"
  section: "16px"
components:
  button-primary:
    backgroundColor: "{colors.accent-amber}"
    textColor: "{colors.accent-ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    height: "30px"
  button-primary-hover:
    backgroundColor: "{colors.accent-amber-hover}"
    textColor: "{colors.accent-ink}"
  button-secondary:
    backgroundColor: "{colors.header}"
    textColor: "{colors.text}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    height: "30px"
  button-secondary-hover:
    backgroundColor: "{colors.hover}"
  button-checked:
    backgroundColor: "{colors.selection-umber}"
    textColor: "{colors.accent-amber}"
  field:
    backgroundColor: "{colors.field-well}"
    textColor: "{colors.text}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "0 9px"
    height: "30px"
---

# Design System: AnthroForge

<!-- impeccable:design-map -->
Name: AnthroForge
Colors: accent-amber #edb17e, accent-amber-hover #f7c99e, accent-ink #271b14, focus-cream #ffe1b9, selection-umber #44372f, selection-border #856247, background-deep #161a20, canvas #191e25, field-well #1b2128, chrome #20252c, panel #242a32 (+18 more in the frontmatter)
Fonts: Segoe UI (heading, body, label, caption); Consolas (evidence)
Spacing: compact 4px, related 8px, inset 12px, section 16px
Radius: sm 3px, md 5px, lg 6px
North Star: "The Anatomist's Atelier"
Rules:
- The One Lamp Rule. Keep one primary action per region.
- The Scene Colour Rule. Construction colours mean geometry.
- The Name Once Rule. The selection is named once, in Overview.
- The Place to Return Rule. Keep the tree, Overview and viewport in place when opening tools.
- Contextual bottom bars allow one group dropdown. Use a row of named, focusable icon buttons for actions. Show the active tool and wrap at narrow widths.
- The Flat Bench Rule. No shadows, glows or blur in chrome.
Don't:
- Don't build panels from bordered cards; use pane boundaries, headings and whitespace.
- Don't add shadows, glows, gradients or purple accents to chrome.
- Don't use construction colours for chrome, labels or status.
- Don't insert transient messages between fields; use the reserved status area or toast.
- Don't invent a control for an unsupported combination to fill a page.
Do:
- Do keep one primary amber action per region and put text on amber in burnt ink.
- Do use 4 / 8 / 12 / 16 px spacing to show what belongs together.
- Do align numeric values on one column and keep units visible.
- Do show a visible cream focus ring and a keyboard route for every hover action.
- Do use readable names (Control point, On release) and keep persisted IDs underneath.
Full: .impeccable/design-full.md (read a section when you need its detail)
