# AnthroForge 0.4.5

Open [Branch Builds.cmd](<Branch Builds.cmd>) to compare published main with recent branches, see what your current branch lacks, and build from either source. [Build instructions](docs/release_candidate.md)

AnthroForge 0.4.5 places muscles on numbered guiding surfaces. Layer 0 follows the skeleton. Draw the underlying muscle on layer 0, select layer 1 for its covering muscle, and use the highest layer for Final Skin. See the [authoring workflow](docs/skin_workflow.md) and [qualification record](docs/tasks/layer-n-guides-045-implementation.md).

Set **Patch remesh density** in the Guide tab for the project or override it for a selected SCP. Mirrored instances share their source's override. See the [0.4.5 release notes](docs/tasks/release-045.md).

0.4.3 exposes current editable components, candidate geometry/images and compatible choices
through the shared authoring API. JSON requests can preserve literal `$` text with
`literal_paths`. Geometry algorithms, attachments and project schema 9 remain unchanged.
See [authoring workflow](docs/authoring_043.md), [API](docs/authoring_api.md) and
[qualification evidence](docs/tasks/authoring-fixes-043.md).

0.4.2 adds shared replacement readiness, spatial findings for SCPs/construction/skin,
placement explanations, world and section dimensions, sampled volume checks and temporary
neighborhood inspection with Restore. Find these in **Inspect** and **Skin diagnostics**.
See [workflow and limits](docs/inspection_042.md). Existing anatomy algorithms remain unchanged.

**File → Import Anatomy from Project…** copies selected anatomy and its required construction
from another project. Map external supports explicitly, review any requested rebind, or keep
repairable missing references. Copies are independent; the source stays unchanged. See the
[assembly walkthrough](docs/assembly_042.md). Version 0.4.5 writes schema 12. Earlier bone-only projects can open. An unsupported tissue in the project or a retained reconstruction identifies the offending scope and object.

**File → Update Skeleton from Project…** compares replacement bones while preserving existing
SCP identities, names, hierarchy and compatible controls. Review attachment/driver decisions
and dependent anatomy in synchronized views, then apply the prepared result with one Undo.
See [skeleton updates](docs/skeleton_update_042.md). Source projects remain unchanged.

**View → Reconstruction** opens persistent alternatives, anatomical types and review work.
Edit a variant with the ordinary tools, compare its stages, and explicitly promote it to
accepted anatomy. The panel also records independent review decisions and resumable work,
and embeds original/transferred reference surfaces. See the
[reconstruction walkthrough](docs/reconstruction_042.md).

0.4.1 completes the skin audit: draft-based deformation references, retained solver and
geometry diagnostics, achieved topology budgets, persistent FAST weights, effective
inherited values, Reset defaults and moving-region fit summaries. These corrections
preserve the addon's algorithms and do not repair or reject skin based on diagnostics.
See the [workflow](docs/skin_workflow.md) and [0.4.1 evidence](docs/tasks/release-041.md).

0.4.0 adds skin envelope generation, guided quad topology, fixed-topology deformation,
shortcut-to-bone fitting, independent fitted playback and skin-only OBJ export. Open
**Skin** in the vertical inspector tabs; use **Fit to bones** in shortcut settings.
See the [skin workflow](docs/skin_workflow.md), [specification](docs/specification_040.md)
and [qualification evidence](docs/tasks/skin-040.md).

Draft skin uses SCP/VCP surfaces; construction paths guide topology separately. Preferences
selects finished/cropped tissue (default) or uncropped rest inflation for new references,
sampling both sides. The original 0.4.0 delivery saved schema 7 and read schemas 4–7. Ordinary anatomical
updates preserve skin vertex identities and connectivity. Remesher openings and incomplete
contact coverage remain explicit limitations; successful construction is not a watertight
mesh guarantee. GUI evidence is background/offscreen, not physical interactive acceptance.

0.3.7 adds Recent Projects, configurable recovery autosave (every five minutes by
default), a recovery browser, and layout fixes for menus, dialogs, inspectors and
shortcut attachment policies. Preferences also opens the autosave folder and registers
the portable app for Windows file associations; shared tooltips wrap long help text.
See the [workflow and evidence](docs/usability_037.md). The
[workbench](docs/ui_workbench.md) adds Shape / Shortcuts / Inspect pages, viewport-local
tools, a stable calculation strip, remembered layouts and clearer control labels.
Qualified with 2,250 Python tests, five native CTests and the complete minimal-PATH
portable suite. Schema 6 and numerical geometry remain unchanged. GUI evidence is
background/offscreen; physical desktop acceptance is not claimed.

0.3.6 integrates the preserved 0.3.4 authoring work with strict mirroring and selectable
Fiber propagation. It adds Fiber support controls, pin offsets/checks/repairs, cold routing,
solver controls, connected SCP splitting, reviewed mesh/tissue-source replacement,
existing-tissue presets, surface-click Fibers, display radius and surface-source selection.
See the [workflow and evidence](docs/workflows_036.md).
Projects save schema 6 and read schemas 4/5/6. No project remigration or independent
counterpart pairing is performed. The accepted welded-Ribs difference remains documented.
Qualified with 2,222 Python tests, five native CTests and the full minimal-PATH portable
suite. Background UI checks and hidden GPU captures pass; no physical interactive
desktop acceptance is claimed.


Shortcut updates reduce repeated property queries, formula observation, document reconstruction
and priority dependency bookkeeping. See [0.3.3 performance evidence](docs/shortcuts_033.md).

The [addon functionality audit](docs/addon_functionality_audit.md) maps implemented
workflows, missing details and deferred systems. The migrated assembly still has
[unresolved shoulder/Thumb parity findings](docs/addon_parity_findings.md); unchanged
standalone geometry in performance checks does not establish Blender parity.

Shortcut comparison adds a session-only baseline, Before/After/Overlay views, paired
inspection reports and optional isolated replay. Existing bug reports can include frozen
comparison evidence. See the [0.3.2 walkthrough](docs/shortcuts_032.md).

Shortcut inspection adds affected-output navigation, captured formula evidence, effective
attachment policies and propagation status, with optional viewport effects. See the
[0.3.1 walkthrough](docs/shortcuts_031.md). Numerical geometry, attachments and schema 5
remain unchanged.

0.3 adds numerical-property shortcuts, typed driving formulas, attachment-edit policies
and general XYZ Parametric curves. See the [walkthrough](docs/shortcuts_030.md),
[specification](docs/specification_030.md) and [qualification](docs/research/shortcuts_030/windows_review.md).
Projects save in schema 5; existing 0.2.4/schema-4 projects remain readable with their
accepted geometry and attachments preserved. Blender shortcut migration is separate.

The final 0.3.1 suite passes 2,026 tests and all five native tests; the development gate,
full minimal-PATH portable suite and background GUI/render checks pass.
See [0.3.1 delivery evidence and limits](docs/tasks/shortcut-inspection-031.md).
The earlier one-file skeleton migration adds
retained Bézier construction and an explicit attachment-policy scope for multi-SCP controls.
See [delivery evidence and limits](docs/development_status.md#shortcuts-and-parametric-curves-030).

Shared priority propagation now keeps dependent pose updates responsive during broad
shortcut edits. The Ribs Top Radius/Ulna case is qualified with unchanged geometry and
attachments; see [timings and validation](docs/tasks/task-priority-propagation.md).

0.2.4 improves tissue editing and evaluation performance: prepared inspection UI,
incremental collision checks, retained stacking preparation, a smaller height-smoothing
QP, and reusable native tissue frames/operators. Geometry, attachments and schema 4
remain unchanged. See [measurements and validation](docs/performance_024.md).

**Edit → Preferences… → ROUTED solver** selects Custom (default) or sparse PIQP for
curves and Fibers. The choice saves automatically across projects and launches. It
applies to future calculations; current results and running jobs stay unchanged.
Use Recalculate when you want existing routes updated. See the
[0.2.3 contract](docs/specification_023.md) and [API](docs/authoring_api.md#application-preferences-023).

**Edit → Preferences → Fiber propagation** selects **Smooth Shape Preservation** (default)
or **Local Surface Following** (the original method). It applies to future calculations;
current geometry remains visible and unchanged until recalculation. This is independent
of the curve engine and does not guarantee obstacle clearance. See
[validation and limits](docs/tasks/fiber-propagation-methods.md).

[0.2.2 unified tissues](docs/specification_022.md) adds attached Point/Anchor and Membrane
construction, muscle/soft-tissue inflation, relaxation, constraints, cropping and stacking.
Start with the [tissue walkthrough](docs/tissues_022.md) or [headless example](examples/tissues.json).
**Create Tissue** is on the viewport tool rail and Create menu. Select a Point, Curve or Surface
(including Anchor, Fiber or Membrane) to create directly. Generic construction obtains
independent attached copies automatically; source objects remain unchanged. **Create Fiber** is
available from an ordinary curve's inspector and binds to nearest SCP surfaces by default.
See [validation and limitations](docs/development_status.md#unified-tissues-022).

Tissue self-intersections are intentionally permitted without changing inflation or
height smoothing. This policy may be revisited for demonstrated downstream defects;
see [the intersection contract](docs/specification_022.md#release-contract) and
[downstream integration status](docs/tasks/tissue-intersection-policy.md).

Standalone curves, reference images, fibers and curve-based surfaces follow the
[confirmed specification](docs/specification_020.md) and
[implementation plan](docs/implementation_020.md). See the
[release validation](docs/development_status.md#curve-workflows-021) for source,
native parity, profiling, offscreen interaction and relocated portable evidence.

A standalone anatomical construction editor for Windows, built with a shared Python
application core, C++ geometry and attachment kernels, and a Qt Quick 3D desktop.

Open **AnthroForge.exe** in the complete portable folder `dist/0.4.5/AnthroForge.dist`.
Builds use `dist/<version>/AnthroForge.dist`, replacing the previous build of the same version.
Do not add feature/task suffixes. Running installations remain intact until closed.
Start with [the walkthrough](docs/quickstart.md) and the included
[cube fixture](examples/primitives/cube.obj). Keep the entire distribution folder
together. The executable supports desktop use and a numerical headless JSON API.
The packaged AVBD skin builder includes its numerical runtime; no environment variable,
Python installation or separate checkout is needed. See [skin workflow](docs/skin_workflow.md).

Start construction with [the curves/fibers/images walkthrough](docs/construction_020.md)
or [the shared API example](examples/construction.json). Curves use Bézier, exact polyline
or native routing engines. Fibers add anatomical bindings and use the same curve/surface
tools. Reference images are embedded, and explicit junctions support branched open lofts.
Schema 4 rejects earlier formats, including 0.2.1 projects; legacy conversion is deferred.
[0.2.1 curve workflows](docs/specification_021.md) remain available. Tissues use shared
Anchor/Fiber/Membrane construction and retain all editable parameters. Anatomical labels
choose creation defaults, not different evaluators. General physical contact and dynamics
are outside this release. Failed calculations retain usable accepted geometry with Issues.

Curve creation and cursor/patch tools sit below the transform gizmos. Place Points finishes
on plain left-click from the second point; Shift-click continues. Hold Ctrl to snap to
SCP surfaces; Ctrl+Shift snaps and continues. New routed curves use
automatic obstacles. Select **Path engine** directly in the inspector: one undoable change,
preserving existing authored points, with no preview/accept steps. Obstacle exclusions use
bounded searchable lists. Numerical budgets live under Advanced.
The Patch / Surface icon creates a patch from one closed curve, or a standalone loft
from two or more selected curves/fibers. Ctrl-click in Construction to select sources.
Right-click **Place Points → Place Branched Points** to start a curve at an existing control
point with a shared junction. **Surface** detects selected branch groups automatically,
asking only when the grouping is ambiguous. See the [construction walkthrough](docs/construction_020.md)
and [headless branch example](examples/branched_curves.json).
Anatomy and Construction have separate full-height tabs. Import world reference images
with the image icon beside the projection control; use Add reference image in Properties
for an image parented to the selected object. Orthographic axis views set initial alignment.

0.1.9 refined the editor with consistent dark menus, aligned controls and expandable
inspection details. See [UI polish](docs/ui_polish.md).

0.1.8 added [two-point surface rulers with XYZ readouts and named camera bookmarks](docs/workflow_inspection.md#measurements-and-named-views-018).
Rulers and views persist per workspace and are included in inspection reports.
[Profiler reports](docs/profiling.md#recalculation-cache-and-memory-evidence-018) now explain
invalidation, base-cache reuse and native geometry retention by overlapping owners.
Relationship inspection, workspace management, display units and shareable reports
remain available. The Issues panel distinguishes cycle
participants from downstream blocked outputs. Existing checks, dismissal, navigation
and verified repairs remain available; diagnostics never change anatomy or block saving.

Activity updates incrementally: job rows retain their identity, changed fields
update without rebuilding the list, and the header uses separate status summaries.
Cancel/Retry, errors, target names, diagnostics and the latest 40 jobs remain available.

Bug/recommendation reporting: **Help → Report a bug / recommendation** or **F12** captures
the window and opens a screenshot editor with red rectangles, arrows and text. Add a
description and submit to the version-independent local `AnthroForge/Reports` inbox.
The [report format and replaceable destination](docs/feedback_reports.md) are independent
of project files. No network submission is enabled.
Use **Help → View reports…** to preview existing reports, edit their description text,
or delete a report after confirmation.

Runtime performance recording: press **Shift+F12**, reproduce a slowdown, then
press Shift+F12 again and share the `.afprofile.zip` under your local AnthroForge `Profiles`
folder. Recording works during edits; no restart or rebuild is needed. See
[recording and interpreting reports](docs/profiling.md).

The editor includes distinct move/rotate/scale gizmos, selection outlines, translucent curve editing,
and keyboard/tree deletion that preserves children. Hold Shift to preview curve-point insertion
and click repeatedly; hold Ctrl during a point drag to snap to other SCP surfaces. Curves,
points and handles have distinct colors. G/R/S starts mouse transforms; 1/2/3 centers X/Y/Z
views without ending an edit; 4 restores the original camera, including zoom and projection.
While snapping, the wheel adjusts surface offset and middle-click
or Ctrl release resets it. Snapping stays outside the hit face; scrolling inward stops
at a small numerical safety margin. Numeric fields accept decimal points or commas:
click to type, or drag horizontally for live adjustment with one undo action; Escape
cancels a drag. Integer settings retain whole-number input.
It includes editable Bézier lofts and curve-deformed box/cylinder/capsule bodies,
shared Hooks and lattice cages, Simple Solidify thickness, and OBJ/STL/PLY imports.
It retains explicit units, SCP hierarchy and transforms,
attachments and anchor controls, transactions/undo, background calculation scheduling,
portable project files, focused workspaces, precise picking and diagnostics.
The [primitive specification](docs/primitives_012.md) defines the implemented scope.
Since 0.5.2 every authored SCP is a graph SCP: try **New SCP from mesh…**, then edit its graph,
or run the shared authoring example [examples/graph_scps.json](examples/graph_scps.json). Skin construction and export are
later milestones. Editable anatomy is preserved permanently; Apply/Bake is unavailable.

## Development

```powershell
cd E:\development\anthroforge
./tools/setup.ps1
./tools/check.ps1
./tools/run.ps1
```

For Codex Cloud or Ubuntu development, run `bash tools/cloud/setup.sh`.
See [cloud development and phone workflow](docs/cloud_development.md) for environment
creation, dependency refresh, verification and the Windows GUI/release boundary.
Use [work continuity](docs/work_continuity.md) for task branches, frequent pushed
checkpoints and resuming the same work after a power outage.

See [development commands](docs/development.md), [implementation contract](docs/implementation_01.md),
[observed validation](docs/development_status.md), and [architecture](docs/architecture.md).
Follow the [engineering guidelines](docs/engineering_guidelines.md) for fixes, features and design review.
The [computation inventory and history](docs/computation_history.md) lists implemented
calculations, their owners/tests, and why computational approaches changed.
The [research reading list](docs/research_sources.md) bookmarks Pixar's research library
and distinguishes candidate methods from qualified application algorithms.
The [confirmed specification](standalone_application_recommendations.md) remains authoritative;
the [stack analysis](standalone_technology_stack_analysis.md) records the technology decisions.

| Directory | Responsibility |
| --- | --- |
| src/anthroforge/core | Immutable documents, entities and job contracts |
| src/anthroforge/application | Operations, scheduler, history and project storage |
| src/anthroforge/native | Owned C ABI bindings; no Blender or Qt dependency |
| src/anthroforge/desktop | Qt/QML presentation, interaction and GPU publication |
| native | C++ mesh import/query, migrated attachment kernel and Qt geometry bridge |
| tests | Behavioral, native, Blender-reference and architecture checks |
| tools | Setup, builds, deployment and desktop acceptance tools |

Application source is GPL-3.0-or-later. Third-party code retains its own licenses;
see [notices](licenses/THIRD_PARTY.md) and [native provenance](native/vendor/PROVENANCE.md).
The original Blender addon is a migration reference and is not required at runtime.
The unrelated pre-existing root __init__.py is preserved outside the standalone package.
