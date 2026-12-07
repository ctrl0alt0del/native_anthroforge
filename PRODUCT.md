# Product

<!-- impeccable:product-schema 1 -->

## Platform

desktop

Windows desktop application in Python with PySide6 6.12 and Qt Quick (QML), native C++ and
optional CUDA computation, delivered as a portable build. This value is outside Impeccable's
web/ios/android/adaptive set: apply desktop conventions (menu bar, multiple top-level windows,
pointer and keyboard first, resizable panes). Phone-sized rendering is not a product target.

## Users

Two co-primary audiences (confirmed 2026-12-07):

- **Anatomy artists** building human figures by construction. They know 3D view navigation
  and the anatomy they want, but are new to AnthroForge's construction types, guide layers
  and drivers. Their attention belongs on the anatomy, not on the tool.
- **Technical artists** producing anatomy assets and automating work through the shared
  headless authoring API and JSON requests. They need the same rules, names and results as
  the window.

## Product Purpose

AnthroForge builds an anatomical figure from the skeleton outward: bones as skeletal
construction primitives (SCPs), muscles and other tissues as volumetric construction
primitives (VCPs) on numbered guide surfaces, then a final skin. Attachments link every
layer, so an edit to a bone carries through to the tissues and skin that depend on it.
Success is a figure that stays anatomically coherent while the artist reshapes it.

## Positioning

Anatomy as a live dependency graph rather than a sculpt: every part is authored
construction attached to its parent, recalculated by shared native operations, inspectable
(placement explanations, findings, evidence) and identical through the GUI and the API.
From 0.5.0, each bone carries its own skeleton graph as its editing handle.

## Operating Context

- Work is organized in stages: **Skeleton · SCP**, **Tissue · VCP**, **Final skin**.
  The stage tree, the viewport and the property editor are the stable places to return to.
- Projects are versioned files with autosave recovery, background calculation and one undo
  step per gesture. Secondary windows (Reconstruction, and from 0.5.0 the SCP graph editor)
  live in the same application.
- Inputs include imported meshes (OBJ, STL, PLY), reference images and other projects.
  Outputs include projects, OBJ export and inspection reports.
- Qualification uses real Qt events, 1050 × 680 and 1440 × 900 windows, 150 % scale,
  profiler recordings and the packaged portable build.

## Capabilities and Constraints

- Terminology: SCP (skeletal construction primitive), VCP (volumetric construction
  primitive), Fiber, Membrane, Tissue, Guide surface, Anchor, Hook, Lattice, Mirror instance,
  Model controls (exposed properties and drivers).
- Mirrors are strict reflections of a source, read-only, with **Select source**.
- Shared application operations own behavior; QML owns presentation only. Persisted codes
  and command IDs never change for display reasons.
- Functions are at most 15 physical lines; numerical work is native.
- Confirmed but not implemented: the 0.5.0 SCP graph editor (`docs/specification_050.md`),
  the automatic skin pipeline, Muscle Paint (postponed, no version).

## Brand Commitments

- Name: AnthroForge.
- The established charcoal and amber visual identity is retained (approved in the 0.3.7
  workbench redesign); changes improve grouping, contrast, wording and density.
- Copy: the label names the thing being changed; help starts with what a control does, then
  one consequential constraint. Readable names in the UI, never raw enum identifiers.
  Ellipses only when a further choice follows.

## Evidence on Hand

- Design history and rules: `docs/ui_philosophy.md`, `docs/ui_workbench.md`,
  `docs/workbench_interaction.md`, `docs/ui_overhaul_design.md`, `docs/ui_polish.md`,
  `docs/torso_ux_audit.md`, interactive concept `docs/design/workbench.html`.
- Runtime tokens: `src/anthroforge/desktop/qml/Theme.qml`; shared controls `Ui*.qml`;
  icons `src/anthroforge/desktop/qml/icons/*.svg`.
- Acceptance tools: `tools/workbench_layout_acceptance.py`, `tools/ui_polish_acceptance.py`.
- No customer testimonials, usage metrics or marketing claims exist; do not fabricate them.

## Product Principles

1. **Start from the action.** The artist came to shape a rib or place a guide point; show
   that action first and keep setup reachable but out of the way.
2. **Keep a place to return to.** Tree, Overview and viewport stay put while tools open.
3. **One working decision at a time.** A selection opens its relevant topic; a command that
   waits for a click on anatomy sits beneath the viewport with finish and cancel.
4. **One home per setting, one rule per behavior.** GUI and API share operations; no control
   is invented for an unsupported combination.
5. **Show failures, never hide them.** Problems stay discoverable in Issues; fallbacks do
   not mask invalid results.

## Accessibility & Inclusion

Keyboard alternatives for hover actions, visible focus on every control, readable tooltip
contrast, usable targets at narrow widths, and layouts verified at 150 % scale and with
decimal-comma locales.
