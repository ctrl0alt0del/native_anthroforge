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

## Overview

**Creative North Star: "The Anatomist's Atelier"**

A craft studio for building bodies. Tools are laid out by task, within reach and in a fixed
place; the work in progress, the anatomy in the viewport, sits at the centre and holds the
light. The room itself is dark charcoal so the specimen reads clearly, and a single warm
amber marks what the artist is doing right now: the primary action, the checked tool, the
selection.

The atelier is orderly rather than decorative. Panels are flat planes separated by hairline
dividers and whitespace, never a grid of bordered cards. Density is compact (30 px
controls, 12 px text) because artists keep the tree, viewport and property editor open
together, and values align on one column so a scan finds them. Construction colours (guide
cyan, curve violet, point yellow, handle blue, axis red/green/blue) belong to the scene and
the tools that draw on it; chrome never borrows them.

Purple gradients, glows and rounded-card grids were reviewed in the 0.3.7 redesign and
rejected as not belonging here; the established charcoal/amber identity is binding.

**Key Characteristics:**
- Charcoal tonal layers, one amber accent, scene colours reserved for construction.
- Flat surfaces; depth from tone and 1 px borders, not shadows.
- Compact, aligned, keyboard-reachable controls with a visible cream focus ring.
- Spacing explains ownership: 4 / 8 / 12 / 16.

## Colors

Cool charcoal neutrals with a warm amber voice and a separate, saturated construction set
for the viewport.

### Primary
- **Workshop Amber** (accent-amber): primary buttons, the checked state's text, the
  active tool. Hover lifts to **Lamplight** (accent-amber-hover). Text on amber is
  **Burnt Ink** (accent-ink), never white.
- **Umber Selection** (selection-umber, bordered by selection-border): checked and pressed
  backgrounds, selected rows, text selection.
- **Cream Focus** (focus-cream): the 2 px keyboard focus ring and focused field border.

### Neutral
- **Deep Charcoal** (background-deep) and **Canvas** (canvas): window and viewport ground.
- **Field Well** (field-well): recessed text and number inputs.
- **Chrome** (chrome), **Panel** (panel), **Header** (header): the three raised planes of
  bars, panes and buttons, lightest last.
- **Hover Slate** (hover): pointer hover on any neutral control.
- **Divider** (divider) and **Border** (border): pane rules and control outlines.
- **Bone White** (text) and **Muted Slate** (text-muted): primary and secondary text;
  muted also marks disabled text.

### Status
- **Sage** (success) and **Coral** (danger): results and failures. Failures also stay
  listed in Issues; colour is never the only signal.

### Construction (scene only)
- **Guide Ink** cyan, **Curve** violet (hover lilac), **Curve Point** yellow, **Handle**
  blue, **Control** teal, **Snap** green, axes X/Y/Z in muted red, green, blue.

### Named Rules
**The One Lamp Rule.** Amber marks only the current decision: one primary button per
region, the checked tool, the selection. If two things on screen are amber, one is wrong.

**The Scene Colour Rule.** Construction colours mean geometry. Chrome, labels and status
never use guide cyan, curve violet or axis colours, so a coloured line in the viewport is
always something the artist can pick.

## Typography

**Body Font:** Segoe UI (system sans fallback)
**Evidence Font:** Consolas (monospace fallback), for diagnostic evidence only

**Character:** The native Windows voice: neutral, legible at small sizes, unremarkable on
purpose so the anatomy carries the attention.

### Hierarchy
- **Heading** (600, 15 px): pane and dialog titles, the selected object's name in Overview.
- **Body** (400, 12 px): controls, fields, menus, values. Checked and primary controls
  switch to 600.
- **Section title** (600, 12 px): disclosure headers in the property editor.
- **Label** (400, 11 px, muted): field captions and secondary facts.
- **Caption** (400, 10 px, muted): group labels in popups, units, dense annotations.
- **Evidence** (Consolas 400, 10 px, muted): issue codes and diagnostic text.

### Named Rules
**The Name Once Rule.** The selection is named once, in Overview. Topics and sections below
it do not repeat the object's name as a heading.

## Layout

The window keeps stable regions: a menu strip; the stage selector; the stage tree above its
resizable tools panel on the left; the viewport as the largest area with its toolbar above
and its tool row beneath; Overview plus the property editor on the right; a bottom strip
for activity, issues, update mode and save state. Secondary work opens in its own top-level
window in the same application (Reconstruction; from 0.5.0 the SCP graph editor) with the
same tokens.

Spacing explains ownership: 4 px between related icons, 8 px between related fields, 12 px
at pane edges, 16 px between independent groups. A group's title and its values share a
leading edge; numeric fields align on one value column. At narrow widths mode icons move
below the title rather than shrinking past a usable target. Pane widths and disclosure
states persist per user. Verify at 1050 × 680, 1440 × 900 and 150 % scale.

### Named Rules
**The Place to Return Rule.** Opening a tool never moves the tree, Overview or viewport, and
background updates never shift fields under the pointer.

## Elevation & Depth

Flat. Depth comes from three tonal planes (chrome, panel, header) over the deep background,
1 px borders and dividers. Popups and menus are a panel plane with a border and a 6 px
radius, no drop shadow. The only luminous elements are the anatomy and construction
overlays in the viewport.

### Named Rules
**The Flat Bench Rule.** No shadows, glows or blur in chrome. If something needs to stand
forward, give it the next tonal plane and a border.

## Shapes

Gently softened rectangles: 5 px on buttons, fields and combo boxes, 6 px on popups and
menus, 3 px on small insets such as evidence text areas. Icons are 24 px line drawings with
round caps and joins, about 1.8 px stroke in a light grey, shown at 16 px beside text and
20 px alone; disabled icons drop to 35 % opacity.

## Components

### Buttons
Compact and quiet until chosen.
- **Shape:** softened rectangle (5 px), 30 px tall, at least 28 px wide.
- **Primary:** amber fill, burnt-ink 600 text, no border; lamplight on hover and press.
- **Secondary:** header fill, 1 px border, bone-white text; hover slate on hover.
- **Checked:** umber fill, umber border, amber 600 text.
- **Flat:** transparent until hovered; used for disclosure headers and tool rows.
- **Focus:** 2 px cream ring (burnt ink on primary). Disabled: 62 % opacity, muted text.
- Icon-only buttons carry their name in a tooltip after 500 ms and as the accessible name.

### Inputs / Fields
- **Style:** recessed field-well fill, 1 px border, 5 px radius, 9 px side padding, 30 px.
- **Hover / Focus:** border turns muted on hover and cream on focus.
- **Selection:** umber highlight with bone-white text. Disabled text is muted.
- Number fields accept drag and typed entry; a drag is one undo step and Esc restores.

### Sections (disclosure)
A 1 px divider, then a flat full-width header button with a 12 px chevron and 600 title;
content follows with 8 px between fields. Open state persists by key. Optional **?** help
sits at the header's end.

### Tooltips
One shared, bounded and wrapping style: purpose first, then one consequential constraint.

### Viewport tool row
Commands that wait for a click on anatomy sit beneath the viewport with their active state,
a finish action (checkmark) and cancel. Editing and creating are separated by a gap or rule.
Every contextual tool row may use one dropdown for its group. Display all of the group's
actions as icon buttons in a row. Keep the current tool visibly selected. Give each icon a
tooltip, accessible name and keyboard focus. Wrap on narrow windows. Put settings in the
options panel.

## Do's and Don'ts

### Do:
- **Do** keep one primary amber action per region and put text on amber in burnt ink.
- **Do** use 4 / 8 / 12 / 16 px spacing to show what belongs together.
- **Do** align numeric values on one column and keep units visible.
- **Do** show a visible cream focus ring and a keyboard route for every hover action.
- **Do** use readable names (Control point, On release) and keep persisted IDs underneath.

### Don't:
- **Don't** build panels from bordered cards; use pane boundaries, headings and whitespace.
- **Don't** add shadows, glows, gradients or purple accents to chrome.
- **Don't** use construction colours for chrome, labels or status.
- **Don't** insert transient messages between fields; use the reserved status area or toast.
- **Don't** invent a control for an unsupported combination to fill a page.
