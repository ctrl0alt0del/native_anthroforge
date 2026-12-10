# AnthroForge 0.5.2: the graph SCP as the only SCP

**Status: confirmed product requirements for milestone 3; not implemented.** Consolidated on
2026-12-08 from the milestone 3 interview (Q1–Q51). It builds on the
[0.5.0 SCP graph editor](specification_050.md) and [0.5.1 graph SCPs in the document](specification_051.md).
- **Design evidence and progress:** the [task record](tasks/graph-driven-scps.md).
- **Work plan and removal inventory:** the [milestone 3 plan](tasks/graph-scps-milestone-3-plan.md).

## 1. Outcome and boundaries

Every SCP is a graph SCP: a mesh made in the graph editor, deformed by its graph. SCPs attach
to each other only graph control to graph control. Hooks become a standalone feature. The
other SCP kinds, the SCP deformer stack, SCP surface attachment and shortcut attachment
policies are removed.

**Out of scope for 0.5.2:**
- defining a graph and generating a mesh around it (a likely later feature)
- exporting `.afgraph` from the document
- hooks that drive anything other than construction elements
- per-joint gap and angle
- twist
- anisotropic section scale for flat bones

## 2. Compatibility

- **No backward compatibility (Q1, Q12).** 0.5.2 refuses every project saved before 0.5.2,
  including 0.5.1 projects that hold only graph SCPs. The message names 0.5.1 as the last
  build that opens it. The project format version rises.
- **The `.afgraph` format moves to version 3 (Q13)**, with persistent control identities.
  Version 2 files are refused. No production `.afgraph` files exist.

## 3. Bringing bones in

- **The graph editor is the only way to make an SCP from a mesh (Q2).** Import mesh, and the
  IMPORTED, LOFT, BODY and SEGMENT_CHAIN kinds, are removed. There is no shape source (Q3).
- **Main window (Q14):**
  - **New SCP from mesh…** opens the graph editor with that mesh loaded.
  - Adding an existing `.afgraph` file directly stays.
  - The editor's **Add to document** stays.
- **Grouping SCPs (Q22).** SCPs without geometry ("Assembly", empty groups) stay pure
  hierarchy nodes. A group follows its parent's transform, and its children follow the group
  with no joint.

## 4. A bone in the document

### 4.1 Storage (Q27)

- **The embedded asset holds what is not edited in place:**
  - the prepared mesh
  - the raw graph
  - the Prepare-stage settings
- **The SCP's document fields hold the authored work:**
  - detail level
  - pin, remove and merge rules
  - control edits (slides, displacements, scales)
  - surface settings (faces, smoothing)
- **Consequences:**
  - Undo, saving and property drivers work on ordinary document data.
  - **Replace source** swaps the asset.
  - "Add to document" and "Edit in graph editor" translate between the editor state and these
    two parts.

### 4.2 Editing

- **Edit in graph editor (Q5).** Opens a document bone in the editor window. Applying back
  is one undoable change that re-bakes the mesh and updates its dependents.
- **Graph in the main viewport (Q5, Q17).**
  - An icon beside the SCP in the tree shows its graph in the viewport.
  - Its controls can be picked and edited with the transform gizmo, as in Shape mode (slide,
    move, scale). Each finished drag is one undoable change.
  - The bone re-skins live during a drag. Graph-attached children move live. Surface
    dependents (guides) update according to the SCP's update mode.
  - Several SCPs can show their graphs at once.
  - The main viewport and the graph editor draw branches and controls at constant screen
    sizes. Zoom changes the distance between projected controls. Ordinary branches are
    two logical pixels wide and ordinary control markers have a 3.5-pixel radius.
  - Graph-stage work (detail, pins, removes, merges) stays in the editor window.
- **One writer (Q18).** While the editor holds a bone, viewport editing of that bone is
  disabled.
- **Property drivers (Q51).**
  - Each control's displacement (x, y, z) and cross-section scale are numeric properties
    that Shortcuts, formulas and Parametric drivers can target.
  - A driven channel is read-only in the editor and the viewport, under the existing
    driven-property rule.
- **Speed (Q35).** During a drag on the qualification fixture, the bone plus its
  graph-attached children update in under 50 ms per frame. This is measured and reported.

### 4.3 Topology changes (Q4, Q15, Q16)

- **These keep the surface topology:**
  - Graph-stage edits (detail, pins, removes, merges, slides, graph mirroring)
  - Shape edits
  - hooks
- **These change it:**
  - Prepare-stage changes: bone choice, repair, decimation target, mirror plane and mirror
    half
  - the surface settings `faces` and `smooth`
  - Replace source
- **A topology change is assessed like Replace source.** The surface dependents it would
  break are listed for approval: guides, catalogue regions, and anything bound on guide
  layers that the change invalidates. There is no hard lock.
- **Graph-attached children always follow:**
  - Graph-stage edits re-project their joints.
  - A Prepare-stage change rebuilds the graph from scratch. Joints are then re-captured with
    the automatic rule at the current pose. Manual joint picks are cleared and listed in the
    review.

## 5. Attachment between SCPs

- **Graph control to graph control is the only attachment between SCPs.** These are
  removed:
  - parent and child anchor modes
  - face and vertex locks
  - the rotation strategy (Auto, Stable surface, Deformation flow)
  - the surface binding record for SCP children

  Follow rotation stays as a switch. Recapture stays and re-captures the joint at the current
  pose.
- **The joint (Q19).**
  - **Candidate nodes:** the controls shown in Shape mode: end and junction keys, and mid
    handles.
  - **Automatic choice:** the closest parent–child control pair in space, at rest.
  - **Stored:** the two control identities and the rigid relative transform between their
    frames, captured at rest.
  - **Placement:** child = parent × parent control frame × relative transform × inverse child
    control frame.
- **The joint frame comes from the lever arm (Q6).** It uses the graph point to joint
  direction, with the branch tangent as the secondary axis, so a small handle edit no longer
  swings a bone. When the graph deforms, the frame turns by the lever's minimal rotation and
  then by a twist about the deformed lever: the least-squares turn that best carries the
  controls off the control's own branch, measured from the lever's far end. A rigid turn of the
  parent therefore turns the child by exactly that turn, roll included. A single-branch graph
  has no off-branch controls and keeps the lever turn; the twist is zero at rest.
- **Override (Q9, Q20).**
  - The Attachment inspector's Anchors page becomes two fields, **Parent node** and **Child
    node**, each with a Blender-style eyedropper.
  - While an eyedropper is active, both SCPs' graphs are shown.
  - Picking a control fills the field and recaptures.
  - **Reset** returns to the automatic choice.
  - If a picked control disappears, the joint falls back to the automatic choice, and the
    change is reported.
- **Mirror instances as parents (Q23).** Joints on a mirror instance use its reflected graph
  frames, with a handedness check.
- **Shortcut attachment policies are removed:** backsolve, scope and descendant overrides.
  A child's joint is carried by its own graph frame, so a reshaped owner stays seated.

## 6. Hooks (Q7, Q21, Q28–Q34, Q43–Q45)

- **A hook is a standalone document object.**
  - It has its own transform. It can follow nothing (world) or one graph control, picked with
    an eyedropper.
  - It binds elements of construction objects:
    - graph controls
    - control points and handles of free Curves (Bézier, polyline)
    - free Points
  - Guide-derived objects (guided Points, Anchors, guide Fibers) and tissue VCPs cannot be
    hooked.
  - One hook can bind elements of several objects.
- **Effect.**
  - Bound elements move by the hook's transform relative to its bind transform, captured at
    link time.
  - On graph controls, the hook's scale scales the cross-section. Control rotation stays
    derived from the branch tangents.
  - Each bound element has a weight from 0 to 1, and the hook has an overall strength.
    There is no radius falloff and no falloff curve.
  - The hook's contribution is added at evaluation, on top of authored edits and driven
    values. It is never written into them. Moving a graph control through a hook moves the
    mesh, the graph-attached children and the surface dependents as one shared deformation.
- **Lifecycle.**
  - If a Graph-stage edit removes a bound control, that binding is dropped and reported.
  - A graph rebuild moves each binding to the nearest control at rest and lists it in the
    review.
  - Hooks are mirrored by the existing mirror logic: a hook joins its targets' mirror rule
    through its dependencies, and its instance is a read-only reflection.
- **Interface.**
  - Selecting anything hookable shows a hook tool in the context bottom bar. It opens a
    floating panel to link the selection to an existing hook (searchable) or to create a new
    hook at the selection's centroid. Linking is one undoable change, with weight 1.
  - The inspector of every hookable object (SCP, Curve, Point) has a **Hooks** section that
    lists its hooks and lets you edit them.
  - Hooks have a tree category and can be selected in the viewport. A hook's own inspector
    shows its transform, what it follows, and all its bound elements with their weights.

## 7. Removed deformation (Q8 and the user's decision of 2026-12-08)

- Lattice (with lattice controls), Shrinkwrap, Subdivision and Displace are removed, along
  with the SCP deformer stack and its stages.
- Thickness is removed.

## 8. Surfaces other objects attach to (Q24, Q37–Q42, Q46–Q49)

- **Guides** keep attaching to SCP surfaces in this version.
- **Everything else attaches to guide surfaces:**
  - **AttachedPoint is removed.** Guided Points already do the same on guide layers. The
    Point inspector's "Anatomical attachment" becomes **Place on guide**: choose a layer, and
    the Point gets a guide landmark at its nearest guide position.
  - **AttachedCurve is kept and moves to guide layers.** It does what guide Fibers cannot: a
    curve of any type (Bézier, polyline, routed) whose bound points sit on a surface while
    the rest runs freely.
    - Bound points carry guide landmarks.
    - Supports, pins and their review use guide layers.
    - "Attach curve…" binds the endpoints to the nearest guide layer.
  - **Tissue constraint goals** (the target surface a masked tissue region is held to)
    target a guide layer (a new surface role) or another tissue's Base or Final surface. The
    SCP option is removed.
  - **Catalogue regions** may be saved on guide layers as well as on SCP surfaces.
- The attachment surface picker no longer lists SCP surfaces.
- **Read-only uses of SCP geometry stay:**
  - routing obstacles
  - collision checks
  - snapping
  - measurements
  - the skin pipeline's bone source

## 9. Project-to-project workflows (Q50)

**Update Skeleton from Project** and **Import Anatomy from Project** stay, adapted:
- A bone's construction is its asset plus its authored graph fields.
- Bone-to-bone review becomes joint recapture or re-projection. Face and vertex lock review is
  gone.
- Required hooks are copied once.
- Rebind review covers guides, AttachedCurves, tissue goals and catalogue regions.
- Reconstruction comparisons compare a bone by its source identity and mesh.
- Both workflows read only 0.5.2 projects.

## 10. Delivery

- **Order (Q10).**
  1. Move test fixtures to committed procedural `.afgraph` files.
  2. Make hooks standalone.
  3. Build editing, the viewport graph and graph attachment.
  4. Delete by area: kinds, deformers, SCP surface attachment, shortcut policies.

  There is no intermediate per-kind registry.
- **Fixtures (Q26).**
  - A tool builds small `.afgraph` files from procedural closed meshes (capsule, box, a
    branched shape) through the real pipeline. They are committed under `tests/data` and
    `examples`.
  - `examples/primitives.json` and `examples/segment_chain.json` are deleted, and
    `examples/issues.json` is rewritten.
  - Tests, tools and examples that still call `anchor.create(parent, role)` or
    `fiber.create(bindings)` move to the guide paths. Tools that cannot be ported are
    deleted and reported (Q41).
- **Superseded work (Q25).**
  - The matching-replacement fix `ec303eb3` stays unlanded.
  - AF-45 is narrowed to shared recapture triggers for surface dependents (guides,
    AttachedCurves, tissue goals, catalogue regions), plus joint re-projection.

## 11. Acceptance (Q36)

GUI acceptance on the sacrum, L5–L1 and both hips, built from local BodyParts3D meshes (not
committed):
1. Build the bones in the editor and add them.
2. Joints are chosen automatically by the closest pair.
3. A parent edit in the viewport carries the children, with each joint seated exactly.
4. Scaling the L4 body control ×1.3 changes the disc spacing, as in the prototype.
5. An override pick, followed by a Graph-stage change, re-projects the joint.
6. A Prepare-stage change triggers recapture and the review.
7. A hook bound to controls moves a bone and its children.
8. The mirrored hip follows.
9. Save and reopen gives identical results, and a 0.5.1 project is refused.

The automated tests use the committed procedural fixtures. The drag speed of §4.2 is measured.

## 12. Release (Q11)

0.5.2: squash onto `main`, tag `0.5.2`, and build with Branch Builds Quick into `dist/0.5.2`.
