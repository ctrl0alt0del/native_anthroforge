# AnthroForge 0.5.1 — Graph SCPs in the document

**Status: confirmed product requirements for milestone 2; released 2026-12-08 as 0.5.1.**
Consolidated on
2026-12-08 from the milestone 2 interview (Q1–Q20). It builds on the
[0.5.0 SCP graph editor](specification_050.md); design evidence and progress are in the
[task record](tasks/graph-driven-scps.md).

## 1. Outcome and boundaries

Users bring bones made in the SCP graph editor into the document as **graph SCPs**. Apart from
its kind, a graph SCP is like any other SCP: it has a parent, takes part in surface attachments,
deformers and thickness, and can be the source of a document mirror instance.

Out of scope for 0.5.1 (milestone 3 or later):
- editing a document graph SCP in the editor, or applying editor work back to it
- exporting an `.afgraph` file from the document
- showing a graph SCP's graph in the main viewport
- converting existing imported SCPs to graph SCPs
- graph-to-graph attachment, and removing the other SCP kinds
- tilted mirror planes for left/right pairs; the unmatched-parent queue of 0.5.0 §8 is dropped

## 2. The graph SCP kind

- A new primitive kind `GRAPH` beside `IMPORTED`, `LOFT`, `BODY` and `SEGMENT_CHAIN`.
- Its data is the bone's whole graph SCP document (0.5.0 §8), embedded in the project as an
  asset, so the project stands alone.
- **Baked geometry.** When the bone is added, or its source replaced, the deformed simplified
  surface the editor shows (0.5.0 §6.2, at the editor's face count) is computed once and stored
  as the SCP's mesh. Document evaluation reads that mesh, as for an imported mesh. Mirroring
  done in the editor (mirror half, graph mirroring) is already part of it.
- A bone can be added as soon as its graph exists. If its Shape stage was never visited, the
  undeformed simplified surface is used.

## 3. Bringing a bone in

- **Import mesh** in the main window also accepts `.afgraph` files. Unit and up-axis options do
  not apply to them: the file records its own.
- **Add to document** in the editor window embeds the editor's current state, saved to a file
  or not.
- **Placement:** the bone lands at its source coordinates. On import or Add to document,
  the new SCP's origin is the bounding-box center of the baked surface shown in the editor.
  The geometry offset compensates for the translated origin, so the gizmo rotates and
  scales the bone around its center. Opening a project restores its saved pivot.
- **Parent:** the document decides, as for an imported mesh (the selected SCP, else the root).
  The file's parent id is not used.
- **Name:** the source's name, the object or piece the editor recorded, else the file name
  without extension; editable like any SCP.

## 4. Replacing a bone's source

**Replace source** on a graph SCP accepts a new `.afgraph` through the existing replacement flow:
the new surface is assessed, and attachments it would break are listed for approval.

## 5. Project files

The project format version rises, so 0.5.0 builds refuse a project that contains graph SCPs.
Save and reopen keeps the embedded graph SCP document and the baked surface identical.

## 6. Acceptance

- Build the sacrum, L5–L1 and the right hip in the editor and import them both ways.
- Each lands at its source position; parent them.
- Make the left hip as a document mirror instance.
- Attach a surface-based child to one of them.
- Replace one bone's source with a re-edited `.afgraph`; its dependents follow.
- Save and reopen with identical geometry; a 0.5.0 build refuses the project.
- Drive the workflow in the real GUI and in the packaged build.

## 7. Release

0.5.1: squash onto `main`, tag `0.5.1`, Branch Builds Quick into `dist/0.5.1`.
