# Layer-N guiding surfaces

## Requirement and baseline

Replace pairwise covering order with a single ordered collection of guide layers in the document. Layer 0 is formed from SCPs. A VCP may follow the raised surface produced by underlying VCPs. Refine consequences, then interview the author.

The requested model has one ordered collection on the document’s guiding surface. Layer 0 is the skeletal enclosure. The working example is an external oblique whose complete path and footprint follow a layer already raised by an internal oblique.

Repository-backed refinement of the 0.4.4 release. Two isolated investigators reviewed the same source packet. A third agent independently checked the evidence and adjudicated each candidate. The review yielded 14 decisions, 1 investigations and 9 regression checks.

[Source archive](../../../dist/AnthroForge-0.4.4-source.zip) · [0.4.4 qualification](../guided-vcp-044-implementation.md) · [Structured report](refinement.json)

## Decision and verification agenda

| ID | Capability | Decision or check | Priority | Owner |
|---|---|---|---|---|
| [Q-001](#q-001) · decision | Layer membership | When A and B use layer 0, should both raise one common layer 1, and should a VCP authored on layer 1 in turn raise layer 2 automatically? | blocking | Product / anatomy author |
| [Q-002](#q-002) · decision | Shared constructions | If C and D share a GEODESIC and only D should move up, is the support changed on the shared construction, on an independent copy, or on a particular use? | blocking | Product / design |
| [Q-003](#q-003) · decision | Layer identity and lifecycle | When an intermediate layer empties or its position changes, how are existing bindings retained, explicitly remapped or blocked? Which layer operations does the author need? | blocking | Product / engineering |
| [Q-004](#q-004) · decision | Meaning of support | Does B stay on material of its selected guide when A moves away, or is B attached to A and needs repair if A no longer supports that site? | blocking | Product / anatomy author |
| [Q-005](#q-005) · decision | Physical muscle contact | What counts as acceptable contact, penetration or clearance for same-layer peers and for an upper muscle whose finished underside intersects a lower one? | blocking | Product / geometry engineering |
| [Q-007](#q-007) · regression check | Material recovery | Verify exact transfer on known material, then test a true remesh with a split face and nearby sheets. Check a point, GEODESIC and painted interior through repeated edits, undo and reopen. | blocking | QA / geometry engineering |
| [Q-012](#q-012) · decision | Final Skin source | Should Final Skin always consume the outermost authored layer after its prerequisites are current? What is the target with zero tissues, an empty top layer or a failed top layer? | blocking | Product |
| [Q-014](#q-014) · decision | Project compatibility | How should a 0.4.4 guided project open when its tissues are flat peers, carry a representable cover order, or contain side/region choices a single ordering cannot preserve? | blocking | Product / persistence engineering |
| [Q-016](#q-016) · regression check | Cycle prevention | Reject a direct or transitive dependency cycle, name its actual path, and retain the previous assignment across ordinary edits, retarget, import or promotion. | blocking | Engineering and QA |
| [Q-017](#q-017) · regression check | Incremental recomposition | Do batch, sequential and clean results agree at every changed depth after movement, removal and undo, including inherited parent movement outside a child’s old footprint? | blocking | Geometry Engineering and QA |
| [Q-018](#q-018) · decision | Partial success and retry | If a lower layer succeeds and the next one fails, which newly current layers can authors use, what remains inspectable only, and where does retry resume? | blocking | Author, Engineering and Desktop |
| [Q-022](#q-022) · regression check | Cumulative guide enclosure | Verify that each accepted raised guide still encloses the required skeletal and previously covered physical geometry as well as the newly added tissues. | blocking | Geometry Engineering and QA |
| [Q-006](#q-006) · decision | Sides and regional crossings | Must one authored tissue be above another on one side or patch and below it elsewhere, or should the author split it into separate pieces? | design | Product / anatomy author |
| [Q-008](#q-008) · decision | Patch boundaries and chart rails | If a shared boundary or hole moves to a different logical layer, must patch assembly reject it, or may an explicit correspondence carry it onto the patch’s support? | design | Product / geometry engineering |
| [Q-009](#q-009) · regression check | Picking, painting and repair | Verify Desktop and Authoring address the intended layer, and reject stale paint or repair after that layer changes, even if another layer has the same mesh or revision. | design | QA / desktop engineering |
| [Q-010](#q-010) · decision | Assembly import | When importing an upper tissue into a different guide chain, should import include its contributing lower anatomy, map its support in the destination, or stop for repair? | design | Product / assembly engineering |
| [Q-011](#q-011) · regression check | Asymmetric mirrors | Verify an exact mirror against its own physical support. If the opposite raised surface cannot accept it, identify that instance, retain the accepted result and expose repair. | design | QA / geometry engineering |
| [Q-013](#q-013) · regression check | Final update and export | After a multi-depth transaction, verify one compatible Final deformation from the chosen current target, stable topology/reference, and a clear distinction between exporting accepted and updated geometry. | design | Engineering and QA |
| [Q-015](#q-015) · regression check | Variant and skeleton-update isolation | Verify that a private upper tissue stays pinned until refresh, that refresh follows the actual main prerequisites, and that promotion or Update Skeleton revalidates stale proposals without changing the wrong scope. | design | QA / reconstruction engineering |
| [Q-019](#q-019) · investigation | Layer-depth qualification | On a real overlapping chain, which depths and edits preserve clean geometry, anatomical clearance and useful edit times? Measure audit time, memory and retained asset growth separately. | design | Geometry Engineering and QA |
| [Q-020](#q-020) · regression check | Persistence and resource retention | Verify that normal and extended saves, Save As, recovery, undo and reopening keep every referenced layer, authored witness, accepted path/mesh and retained-scene asset. | design | Persistence and Reconstruction Engineering |
| [Q-021](#q-021) · decision | Public Authoring compatibility | What should existing calls to guide.scp.build, guide.vcp.build, skin.envelope.build, and tissue.stacking.* return after the cutover? How will clients obtain the ordered layers from guide.inspect? | design | Product and Engineering |
| [Q-023](#q-023) · decision | Topology guides on inner layers | Should an eligible closed curve or an open curve with FLOW on a buried layer still shape Final topology, and under what conditions may it be projected to the chosen envelope? | design | Product and Geometry Engineering |
| [Q-024](#q-024) · decision | Choosing a support while drawing | What support should drawing use by default, and how does an author keep creating peers before intentionally moving up one layer? | design | Product and Design |

## Findings

<a id="q-001"></a>

### Q-001 · Layer membership

**When A and B use layer 0, should both raise one common layer 1, and should a VCP authored on layer 1 in turn raise layer 2 automatically?**

A and B are adjacent deep muscles. C should cross both and D should cross C. Inspect what is present in each accepted guide across all four creations.

The same sequence of valid edits can create a different anatomy or force authors to wait after every independent tissue.

**Priority** — Defines how an author builds the first usable dependency chain.

**Evidence** — supported. The single ordered array and a raised surface suitable for the next construction are required. The old builder gathers every tissue onto one output. The new contribution and successor-creation rules are unspecified. [E-001](#e-001), [E-002](#e-002), [E-004](#e-004), [E-006](#e-006), [E-014](#e-014), [E-030](#e-030), [E-052](#e-052)

**Affected behavior** — Point/curve/surface creation, Selected support in Desktop and headless Authoring, Layer contribution membership and ordering

Options under consideration

- Each contributor on N raises the common N+1. Authors choose the support when creating the construction.
- Authors explicitly choose which eligible contributions populate the successor.

<a id="q-002"></a>

### Q-002 · Shared constructions

**If C and D share a GEODESIC and only D should move up, is the support changed on the shared construction, on an independent copy, or on a particular use?**

C and D directly reference curve R on layer 0. A surface elsewhere also uses R as a boundary. The author wants D alone to cross the lower oblique on layer 1, then undoes that choice.

Changing R in place can move three constructions or make a previously compatible patch boundary unusable. Creating an independent source changes future edit sharing.

**Priority** — The answer determines ownership, downstream effects and what one undo restores.

**Evidence** — supported. Creation can convert the original shared source in place, per-use placement already exists, and tissue retarget can change a single tissue’s source. Those operations have different effects on other users. [E-002](#e-002), [E-014](#e-014), [E-015](#e-015), [E-032](#e-032), [E-053](#e-053)

**Affected behavior** — Shared curve placement, Tissue retarget, Dependent guided surface and its fields, Undo

Options under consideration

- Change the construction's support for all its consumers, using explicit duplication/retarget when only one should move.
- Allow independent placement per use and define the corresponding witness and initialization rules.

<a id="q-003"></a>

### Q-003 · Layer identity and lifecycle

**When an intermediate layer empties or its position changes, how are existing bindings retained, explicitly remapped or blocked? Which layer operations does the author need?**

Layer 1 is raised by A alone. B has a saved path on layer 1 and raises layer 2. Delete A, inspect B and Final, undo, then insert a new level between 0 and 1 if supported. Two entries can temporarily have the same mesh.

An index or shared mesh by itself can silently reassign B to a different anatomical surface. Eagerly deleting the empty level can sever or flatten its dependents.

**Priority** — Collection operations and references need consistent meaning before persistence and history can be specified.

**Evidence** — inferred. The baseline can let an empty tissue stage share its parent’s accepted asset. Asset equality and array position alone cannot distinguish logical supports after a structural edit. The requirement does not grant arbitrary insertion or reordering. [E-001](#e-001), [E-004](#e-004), [E-007](#e-007), [E-012](#e-012), [E-038](#e-038), [E-048](#e-048)

**Affected behavior** — Layer creation/removal and renumbering, Guided reference resolution and serialization, Final selection, Undo

Options under consideration

- Retain a referenced empty layer as a pass-through. Preserve existing binding identity through supported structural edits.
- Restrict removal or movement of referenced layers, or require the author to retarget affected constructions first.

<a id="q-004"></a>

### Q-004 · Meaning of support

**Does B stay on material of its selected guide when A moves away, or is B attached to A and needs repair if A no longer supports that site?**

A raises a patch over the ilium. B has a landmark on its bulge and a segment continuing across unchanged pelvic material. Move A sideways so the old patch flattens and a neighboring muscle now contributes there. Then delete A.

The upper VCP might stay on the same pelvic material, follow A's moving body, or require repair. Each result can look geometrically plausible while expressing a different authoring intent.

**Priority** — Determines which piece of anatomy an upper muscle follows after an ordinary lower edit.

**Evidence** — supported. Current correspondence uses skeletal contributor identity. The outer result records participating tissue and bone association, but this does not make a lower muscle an authored attachment. The answer governs a flattened or replaced bulge. [E-001](#e-001), [E-006](#e-006), [E-012](#e-012), [E-016](#e-016), [E-027](#e-027), [E-051](#e-051)

**Affected behavior** — Material correspondence, Geodesic recomputation and painted-interior recovery, Contributor deletion and repair

Options under consideration

- Bind to material of the selected layer through contributor changes.
- Support explicit attachment to a named lower contributor and define what happens when it disappears.

<a id="q-005"></a>

### Q-005 · Physical muscle contact

**What counts as acceptable contact, penetration or clearance for same-layer peers and for an upper muscle whose finished underside intersects a lower one?**

A and B intersect as peers. Move B’s Base to the raised guide and inflate it so it penetrates A away from the path or through a fixed attachment. The outer shell can still enclose both tissues.

A shell can enclose the muscles while their tissue meshes overlap. Enforcing separation or clearance can instead reject intentional intersections or produce visible offsets at each level.

**Priority** — The retired solver changed the shape and acceptance of individual muscles.

**Evidence** — supported. The old stacking solve changed muscle Final and validated complete tissue surfaces. The guide audit checks bones and each tissue against the shell. Retiring pair order leaves the acceptance rule for muscle-to-muscle geometry open. [E-001](#e-001), [E-006](#e-006), [E-018](#e-018), [E-019](#e-019), [E-027](#e-027), [E-035](#e-035), [E-039](#e-039), [E-040](#e-040)

**Affected behavior** — Physical tissue Final, Clearance and diagnostics, Independent shell audit, Same-level composition

Options under consideration

- Require physical separation for the applicable tissues and identify both participants when it fails.
- Permit specified contacts or intersections and define which cases receive diagnostics or block acceptance.

<a id="q-007"></a>

### Q-007 · Material recovery

**Verify exact transfer on known material, then test a true remesh with a split face and nearby sheets. Check a point, GEODESIC and painted interior through repeated edits, undo and reopen.**

A’s profile rises and moves material tangentially near the crest; B is authored on that material. Preserve established barycentric material where known. Force an actual remesh and ambiguous interior, then explicitly repair on the current chosen level.

A nearest-position re-snap on a different face can shorten a path through a neighboring sheet, lose the chosen interior, or make authored coordinates drift over repeated edits.

**Priority** — A cover that slides to different material on ordinary lower-muscle movement violates the intended upper path.

**Evidence** — supported. Decision 36 separates authored position from evaluated material and requires explicit repair on ambiguity. The release fast path also checks vertex coordinates. In the investigator’s one-face replay this produced 0.10 model units of tangential slip under a material-preserving translation with an unchanged frame. The probe is restricted to that resolver. [E-003](#e-003), [E-012](#e-012), [E-015](#e-015), [E-016](#e-016), [E-050](#e-050), [E-051](#e-051), [E-053](#e-053), [E-058](#e-058)

**Affected behavior** — Preserve material weights on a known corresponding face and use a known split map where available., Recompute shortest paths and boundary/holes/interior. If recovery is ambiguous, retain the accepted footprint, identify the witness and permit deliberate repair.

<a id="q-012"></a>

### Q-012 · Final Skin source

**Should Final Skin always consume the outermost authored layer after its prerequisites are current? What is the target with zero tissues, an empty top layer or a failed top layer?**

Build Final on two raised layers. Hide the highest layer, remove its last contributor, then introduce a failure below it while an older Final exists.

A different selected envelope can omit a superficial muscle even when the inner stages build successfully.

**Priority** — Final computation and a claim that an export is current need a defined source of truth.

**Evidence** — inferred. The old sole outer stage feeds Final. The packet identifies outermost-layer selection as a proposal. Display visibility is a view setting. No source authorizes silently selecting a lower current layer on failure. [E-001](#e-001), [E-008](#e-008), [E-013](#e-013), [E-025](#e-025), [E-048](#e-048), [E-054](#e-054)

**Affected behavior** — Choice of the support used for Final Skin, Readiness and applicability of the previous accepted Final

Options under consideration

- Always target the terminal guide, with layer 0 as the terminal material in a bones-only project. Retain the previous Final on a blocked update.
- If partial-depth Finals are an intended workflow, require an explicitly selected target and expose its depth and readiness.

<a id="q-014"></a>

### Q-014 · Project compatibility

**How should a 0.4.4 guided project open when its tissues are flat peers, carry a representable cover order, or contain side/region choices a single ordering cannot preserve?**

Open the 58-bone/264-muscle guided project, a simple cover chain, and a project with an ambiguous saved relationship only in a retained scene. Exercise failure before session adoption and independent bones-only extraction.

All-layer-0 import can preserve existing bases but drop muscle ordering on rebuild. Automatic reassignment can move saved routes or be impossible for regional/opposite orders. Treating these saves as pre-guided unnecessarily blocks legitimate projects.

**Priority** — An existing supported production project may gain different anatomy on first open or lose its authored relationships.

**Evidence** — supported. guided_vcp_1 is distinct from the pre-guided tissue and mesh_vcp formats already rejected. A serialized order describes intent even when its old physical fixture fails. The earlier rejection policy cannot decide conversion or preservation of current-format anatomy. [E-002](#e-002), [E-007](#e-007), [E-009](#e-009), [E-010](#e-010), [E-018](#e-018), [E-028](#e-028), [E-040](#e-040), [E-045](#e-045), [E-047](#e-047), [E-059](#e-059)

**Affected behavior** — Project opening and adoption, Retained scenes and extended save, Accepted snapshots and first recalculation, Diagnostics and public command compatibility

Options under consideration

- Convert unambiguous guided documents and expose individual unmapped relationships for explicit review.
- Require a separate conversion or reject specified guided documents before adoption, retaining supported bones-only extraction.

<a id="q-016"></a>

### Q-016 · Cycle prevention

**Reject a direct or transitive dependency cycle, name its actual path, and retain the previous assignment across ordinary edits, retarget, import or promotion.**

A builds layer 1. B uses layer 1 to build layer 2. Retarget A to B's guided source, or give a supporting bone a pose/deformer driven by B. Repeat through import and a variant proposal, inspecting the old assignments and accepted assets after refusal.

Workers can wait indefinitely, or accept their own earlier geometry to mask the loop.

**Priority** — A layer index order alone cannot establish a valid global evaluation graph.

**Evidence** — inferred. The current graph includes bone geometry/pose, guided sources and tissue Final. Its special validation walks transitive bone inputs. Additional guide levels introduce cycles through valid existing edges, even when the numeric layer sequence appears ordered. [E-002](#e-002), [E-013](#e-013), [E-029](#e-029), [E-032](#e-032), [E-045](#e-045), [E-053](#e-053)

**Affected behavior** — Construction and tissue retarget, Anatomical inputs, Proposals and import

<a id="q-017"></a>

### Q-017 · Incremental recomposition

**Do batch, sequential and clean results agree at every changed depth after movement, removal and undo, including inherited parent movement outside a child’s old footprint?**

A raises layer 1 and moves B’s shortest path outside A’s old patch. B then raises the next guide under C. Perform multiple edits and delete B before commit. Compare every guide’s vertices and connectivity to independent clean runs, including an unaffected distant region.

A child can miss a new inherited bulge, double-apply a displacement or retain deleted anatomy.

**Priority** — Cumulative shape after lower edits defines the raised surface itself.

**Evidence** — inferred. Decision 33 covers old/new footprints and connected clearance/smoothing regions. Descendants also inherit displaced parent material where no local child contributes, and a rerouted path changes its own support. A prefix edit therefore propagates through actual dependencies while a top-only edit leaves earlier accepted geometry intact. [E-003](#e-003), [E-006](#e-006), [E-027](#e-027), [E-036](#e-036), [E-046](#e-046), [E-049](#e-049)

**Affected behavior** — Previous and current footprints, overlaps and distant unchanged vertices, Moves, deletion and batch undo through multiple generations, Preservation of the base of the edited tissue and clean numerical equivalence

<a id="q-018"></a>

### Q-018 · Partial success and retry

**If a lower layer succeeds and the next one fails, which newly current layers can authors use, what remains inspectable only, and where does retry resume?**

A lower edit publishes layer 1. The layer-2 patch interior becomes ambiguous; layer 3 and Final had previously succeeded. Inspect each layer, repair on layer 1, retry twice, then undo with an upper job still running.

Marking stale descendants current can expose an outdated Final. Disabling every lower layer can prevent repair.

**Priority** — The new chain makes an intermediate success visible before a later guide fails.

**Evidence** — inferred. Current publication separates accepted data, freshness and captured reads. A stale preview cannot commit. The two-stage baseline permits some partial publication, but it does not decide per-layer versus affected-suffix publication for this new chain. Both choices must preserve an addressable current repair surface. [E-003](#e-003), [E-038](#e-038), [E-041](#e-041), [E-048](#e-048), [E-054](#e-054)

**Affected behavior** — Failure and retry, Layer inspection and authoring, Final readiness

Options under consideration

- Publish each successful layer immediately. Mark blocked descendants stale and retry from the first invalid prerequisite.
- Publish the affected suffix together, while making a valid repair target available and retaining previous accepted results for inspection.

<a id="q-022"></a>

### Q-022 · Cumulative guide enclosure

**Verify that each accepted raised guide still encloses the required skeletal and previously covered physical geometry as well as the newly added tissues.**

A lower muscle overhangs its footprint. An upper tissue with a neighboring footprint displaces the next surface inward locally. Check the complete candidate against bones, lower physical muscles and the new upper tissue, then induce an audit failure.

A later guide could cut back through a lower muscle and become an invalid support for the next one.

**Priority** — A deeper raised surface can cease to enclose visible lower anatomy even if its new contributor fits.

**Evidence** — inferred. The requested layers form one enclosing chain, and the release audits physical bones and tissues. A successor must preserve the inherited enclosure guarantee. A proven equivalent incremental audit can satisfy the check. No new numerical clearance threshold or implementation strategy is assumed. [E-003](#e-003), [E-006](#e-006), [E-019](#e-019), [E-027](#e-027), [E-039](#e-039), [E-046](#e-046), [E-052](#e-052)

**Affected behavior** — Cumulative enclosure and clearance at each accepted depth, Whole-output geometry and last accepted result on failure

<a id="q-006"></a>

### Q-006 · Sides and regional crossings

**Must one authored tissue be above another on one side or patch and below it elsewhere, or should the author split it into separate pieces?**

A covers B on material side a while B covers A on b, or they need a regional exception. Separately consider bilateral physical copies. Verify whether independent pieces are an acceptable representation.

A single order can invert intended anatomy or discard an explicit exclusion. Retaining all prior controls would restore the pair-order mechanism.

**Priority** — A monotonic whole-construction layer order cannot express every existing stack relationship.

**Evidence** — supported. The old records carry material side and optional regions. Side a/b is a tissue-material side; it is distinct from a left/right mirror instance. A single ordinal for the whole construction cannot express opposite strict orders. The known-failing fixture establishes representable intent only. [E-009](#e-009), [E-011](#e-011), [E-018](#e-018), [E-027](#e-027), [E-040](#e-040), [E-047](#e-047), [E-059](#e-059)

**Affected behavior** — Two-sided tissues and mirrored physical instances, Stack removal, Existing saved intent and inspection

Options under consideration

- Support one level per construction and diagnose unrepresentable orders or author separate constructions.
- Define support at an explicitly finer anatomical unit, and define how joins retain continuous material.

<a id="q-008"></a>

### Q-008 · Patch boundaries and chart rails

**If a shared boundary or hole moves to a different logical layer, must patch assembly reject it, or may an explicit correspondence carry it onto the patch’s support?**

A patch made from an outer closed geodesic and a hole lies on layer 1. The hole is a shared curve and is changed to layer 0, possibly where the two meshes are initially coincident. A profiled surface also has separate authored chart rails.

Combining unrelated triangle indices may produce an invalid or inverted patch. Rejecting all off-layer chart inputs would also change ordinary chart authoring.

**Priority** — Multi-layer reuse makes construction inputs that were previously guaranteed to agree independently selectable.

**Evidence** — supported. Clipping currently uses one guide for all loops and the selected interior. A profiled surface can also have ordinary chart rails with a distinct role. Equal mesh assets across two layers cannot establish the intended material relation. [E-015](#e-015), [E-031](#e-031), [E-051](#e-051), [E-053](#e-053)

**Affected behavior** — Shared curve editing, Hole clipping and interior selection, Profiled and branched tissue construction

Options under consideration

- Require clipping boundaries and interior to share one layer; leave independent chart rails under their existing rules.
- Permit mapped boundary uses across layers only with an explicit correspondence and revalidated interior.

<a id="q-009"></a>

### Q-009 · Picking, painting and repair

**Verify Desktop and Authoring address the intended layer, and reject stale paint or repair after that layer changes, even if another layer has the same mesh or revision.**

Show two coincident layers. Start a paint preview or repair on the upper one. Change its lower provider, remove/reassign the target or change an unrelated layer only. Compare what can commit and which witness each interface reports.

A valid-looking stroke can land on the underlying skeleton or commit against an unrelated stage with the same revision. Invalidating every draft makes upper-level authoring difficult.

**Priority** — An author must distinguish coincident surfaces with the same visible revision while drafting or repairing.

**Evidence** — inferred. Inspection and paint assume a single support today. A logical layer, its producing inputs and its current state distinguish a valid commit from an old or wrong-layer selection. Apply the chosen mixed-boundary policy independently. [E-005](#e-005), [E-015](#e-015), [E-023](#e-023), [E-024](#e-024), [E-037](#e-037), [E-038](#e-038), [E-045](#e-045), [E-048](#e-048)

**Affected behavior** — Picking and visibility, Preview token, revision and guide identity, Explicit repair, Stale vs ready editing state

<a id="q-010"></a>

### Q-010 · Assembly import

**When importing an upper tissue into a different guide chain, should import include its contributing lower anatomy, map its support in the destination, or stop for repair?**

Select the ilium with Include associated tissues in a source project, then select just its upper oblique for a separate import. A different or missing underlying oblique exists in the destination. Check side, source closure and provenance, then undo the import.

Direct bone lookup can omit an upper tissue. Importing an entire earlier layer can bring in unrelated body regions. Matching by number can place the muscle on different anatomy.

**Priority** — Importing a selected upper tissue produces unresolved placement unless destination support mapping has a rule.

**Evidence** — supported. The release resolves automatic bone association using accepted physical support and required authored sources. A matching layer number in another document proves neither support equivalence nor which lower muscles belong in the import. [E-012](#e-012), [E-021](#e-021), [E-022](#e-022), [E-045](#e-045)

**Affected behavior** — Explicit tissue selection and Include associated tissues, Physical mirror and skeletal provenance, destination settings, rollback and undo

Options under consideration

- Resolve the transitive local support and present missing dependencies at the existing import boundary.
- Map to an explicitly chosen compatible destination layer with review or repair where material cannot be established.

<a id="q-011"></a>

### Q-011 · Asymmetric mirrors

**Verify an exact mirror against its own physical support. If the opposite raised surface cannot accept it, identify that instance, retain the accepted result and expose repair.**

Original C sits above A on the left. Reflected positions project near an unrelated higher bump on the right. Exercise the documented repair/failure path and verify the affected physical instance is named, the last accepted guide survives, and the original is not rewritten.

A nearest projection could silently snap across the model or reflection might float over the right support. Multi-layer qualification needs physically asymmetric input.

**Priority** — A physically separate mirror instance cannot be assumed to have the original side’s material beneath it.

**Evidence** — supported. The historical design explicitly keeps an off-guide exact reflection unresolved until repair. The implementation checks reflected Base samples against the actual support. The multi-layer regression extends this established behavior to a symmetric skeleton with asymmetric muscles. Independent per-instance overrides would be a separate feature. [E-017](#e-017), [E-020](#e-020), [E-027](#e-027), [E-040](#e-040), [E-053](#e-053)

**Affected behavior** — Mirror enable, disable and plane edit, Physical contributor identity and retained accepted output, Author’s original construction stays independent from failure on the opposite side

<a id="q-013"></a>

### Q-013 · Final update and export

**After a multi-depth transaction, verify one compatible Final deformation from the chosen current target, stable topology/reference, and a clear distinction between exporting accepted and updated geometry.**

Change a lower and an upper muscle, hold an upper or Final job, then undo or switch to Draft. Repeat successfully and after a repair failure. Compare Final vertices with clean recomposition, check triangle bytes, and exercise both export policies.

Double application can over-displace Final. A delayed job can restore a deleted top or overwrite current intent.

**Priority** — The cross-layer extension must preserve existing incremental Final and undo behavior.

**Evidence** — supported. The baseline applies the difference of total outer-minus-skeletal offsets once. Applying a whole cumulative offset for each generation would double-count earlier motion. Reference or topology incompatibility uses the existing repair path. Source-selection policy is tracked separately. [E-008](#e-008), [E-010](#e-010), [E-020](#e-020), [E-025](#e-025), [E-026](#e-026), [E-034](#e-034), [E-038](#e-038), [E-041](#e-041), [E-054](#e-054)

**Affected behavior** — Final-on versus Draft, retry, undo, obsolete work, Topology, triangle buffer and reference retention; deformation without double counting, Explicit last accepted export and current-update export

<a id="q-015"></a>

### Q-015 · Variant and skeleton-update isolation

**Verify that a private upper tissue stays pinned until refresh, that refresh follows the actual main prerequisites, and that promotion or Update Skeleton revalidates stale proposals without changing the wrong scope.**

Main edits the lower muscle after a tissue-only variant pinned its upper support. Refresh, fail once, switch between scopes, then promote a layer change after another main edit. Check preview/apply agreement and undo.

Copying the whole array could replace private upper results, whereas copying only entry 0 can keep a stale lower stage beneath the private upper tissue.

**Priority** — Variants can share geometry yet publish independently and have a specialized selective refresh path.

**Evidence** — inferred. Variant refresh currently copies the skeletal stage and checkpoints only in a specific ownership case. Proposal failure names one of two fields. Extending these operations to arbitrary depth must preserve their private ownership and scope. [E-013](#e-013), [E-033](#e-033), [E-043](#e-043), [E-044](#e-044), [E-045](#e-045)

**Affected behavior** — Pinned shared assets and independent accepted state, Selective refresh, reviewed promotion, Update Skeleton preview/apply and undo

<a id="q-019"></a>

### Q-019 · Layer-depth qualification

**On a real overlapping chain, which depths and edits preserve clean geometry, anatomical clearance and useful edit times? Measure audit time, memory and retained asset growth separately.**

Use the 58-bone anatomical baseline, an overlapping chain of at least three muscles at the crest, and a distant sibling. Time and inspect a lower edit, upper-only edit, failed audit, deletion and undo. Include bilateral and two-sided/overhang fixtures separately.

A flat-model benchmark can hide both missing dependencies and repeated whole-scene work.

**Priority** — Neither sparse scale nor an old stack solve measures depth, propagated edits or multilayer contacts.

**Evidence** — unknown. Sparse 264-muscle public Authoring and stacked crest runs exercise different behaviors. Neither measures several guide generations or establishes a depth, latency or memory threshold. Record cross-sections alongside numerical audits and separate them from timing. [E-008](#e-008), [E-010](#e-010), [E-019](#e-019), [E-027](#e-027), [E-039](#e-039), [E-040](#e-040), [E-046](#e-046), [E-049](#e-049), [E-059](#e-059)

**Affected behavior** — Pelvic crest peer/cover/third-level chain and distant sibling, Bilateral, fixed-attachment, mixed-shell, overhang and two-sided cases, Lower and upper edits, deletion, rollback and cold versus incremental costs

<a id="q-020"></a>

### Q-020 · Persistence and resource retention

**Verify that normal and extended saves, Save As, recovery, undo and reopening keep every referenced layer, authored witness, accepted path/mesh and retained-scene asset.**

Keep an upper witness on an older accepted mesh, replace a middle stage, save both ways, then reopen and perform repair and undo. Include resources reachable only in a retained reconstruction. Compare normal and extended checkpoint behavior.

A missing guide mesh or witness makes the saved project impossible to reopen or repair faithfully.

**Priority** — A project can appear correct until reopening or recovery drops the only asset needed to restore material.

**Evidence** — supported. The current resource walk enumerates two fixed stage records plus witness meshes, path-associated guides, the Final reference and retained reconstruction. Normal and extended saves have distinct checkpoint semantics. Variant evaluation is tracked separately. [E-007](#e-007), [E-012](#e-012), [E-025](#e-025), [E-028](#e-028), [E-042](#e-042), [E-043](#e-043), [E-045](#e-045)

**Affected behavior** — Save and recovery of available and stale layer assets, Material recovery after reopen, Portable resources and extended-save checkpoint eligibility

<a id="q-021"></a>

### Q-021 · Public Authoring compatibility

**What should existing calls to guide.scp.build, guide.vcp.build, skin.envelope.build, and tissue.stacking.* return after the cutover? How will clients obtain the ordered layers from guide.inspect?**

A release-era script builds the VCP guide, reads guide.inspect().vcp and changes a pair’s order. Run it against a document with layers 0–3. A silent alias for the entire chain can give the caller a surface with different meaning.

Old scripts can silently target the wrong guide or appear to restore the retired pair-order workflow.

**Priority** — The cutoff determines whether existing scripts fail clearly or continue under a documented mapping.

**Evidence** — supported. The registry and inspection return value expose the architectural distinction outside storage. Data migration does not decide compatibility for callers. A temporary external adapter, if chosen, still requires one internal layer collection. [E-024](#e-024), [E-055](#e-055), [E-056](#e-056), [E-057](#e-057)

**Affected behavior** — Public commands and guide inspection payload, Desktop’s named rebuild actions and external automation

Options under consideration

- Version the interface and diagnose retired calls with their layer-based replacements.
- Retain only explicit unambiguous compatibility mappings and diagnose ambiguous operations.

<a id="q-023"></a>

### Q-023 · Topology guides on inner layers

**Should an eligible closed curve or an open curve with FLOW on a buried layer still shape Final topology, and under what conditions may it be projected to the chosen envelope?**

A standalone closed GEODESIC on a deep muscle lies beneath two later muscles. A second deep curve has FLOW enabled, while another closed trace exists only for paint. Toggle viewport visibility and inspect the Final loops and flow controls.

A deep loop can place unexpected topology on the outer skin, or a former authored topology control can disappear.

**Priority** — A buried loop can alter surface topology even if its muscle is no longer exposed.

**Evidence** — inferred. Current closed GEODESIC eligibility, FLOW opt-in for open curves, exclusion of paint-only traces and independence from display are established. Whether support depth alone should filter or otherwise change a legitimate guide is new. [E-020](#e-020), [E-034](#e-034), [E-045](#e-045), [E-054](#e-054)

**Affected behavior** — Topology loop/FLOW eligibility and projection, Closed paint traces, mirrored instances and viewport independence

Options under consideration

- Preserve existing eligibility across all depths and report unusable projections.
- Define an explicit depth or author selection for topology guides independently of viewport visibility.

<a id="q-024"></a>

### Q-024 · Choosing a support while drawing

**What support should drawing use by default, and how does an author keep creating peers before intentionally moving up one layer?**

Starting from bones, draw two adjacent muscles on layer 0, then an unattached GEODESIC on the layer raised by both and a new muscle using it. Repeat in Desktop and in headless Authoring.

Ordinary repeated creation can change the anatomical order unintentionally.

**Priority** — The creation default can silently turn peers into successive covers.

**Evidence** — supported. The current Desktop exposes two named rows and the paint action shows the SCP guide. The support-selection default is a separate decision from which tissues geometrically populate N+1. [E-001](#e-001), [E-002](#e-002), [E-005](#e-005), [E-014](#e-014), [E-023](#e-023), [E-024](#e-024), [E-030](#e-030)

**Affected behavior** — Direct placement of points, GEODESICs and guided surfaces, Repeated creation, active support selection and explicit Authoring input

Options under consideration

- Keep the current support for repeated creation until the author changes it.
- Choose the support on each guided construction, with an explicit and predictable default.

## Settled constraints

- The author requires one document-owned ordered collection of guide layers in place of the scp and vcp fields. Layer 0 is built from SCPs. A raised layer can guide constructions that produce the next raised surface. The upper path and footprint follow actual underlying raised geometry. Separate input producers for the root and successor layers are compatible with this shared representation. [E-001](#e-001), [E-002](#e-002), [E-004](#e-004), [E-006](#e-006)
- The requested covering workflow retires pairwise stacking as the mechanism for placing one muscle over another. The old group, side and contact solver behavior is evidence for cutover and admissibility decisions. It does not establish a requirement to keep that solver. [E-001](#e-001), [E-018](#e-018), [E-035](#e-035), [E-039](#e-039)
- The released guided model supports direct guided point, GEODESIC curve and guided surface sources. Ordinary ROUTED curves remain available. A guided tissue edit acts downstream of its own base. [E-002](#e-002), [E-014](#e-014), [E-029](#e-029), [E-030](#e-030)
- Decisions 31 and 33 describe direct material displacement, recomposition of old and new supports with their overlaps and transitions, and exact preservation of unaffected material. A tissue can be removed without deleting the contribution of a surviving muscle. Decision 31’s original fixed SCP/output roles are superseded by the single ordered layer collection. [E-001](#e-001), [E-003](#e-003), [E-027](#e-027), [E-049](#e-049), [E-052](#e-052)
- Decision 36 keeps authored coordinates separate from evaluated positions. Known correspondence takes precedence. Lost correspondence triggers constrained recovery by physical contributors and sheet/side, with a named repair if ambiguous. Painted interiors retain their last accepted footprint for inspection. Measured status of the released resolver is recorded separately. [E-012](#e-012), [E-016](#e-016), [E-050](#e-050), [E-051](#e-051), [E-058](#e-058)
- In the two-stage baseline an exact mirror that falls off its physical support remains unresolved on that side until repair. Existing guide and job lifecycles distinguish accepted assets from current readiness and protect against superseded publication. [E-017](#e-017), [E-038](#e-038), [E-041](#e-041), [E-053](#e-053), [E-054](#e-054)
- Existing Final behavior keeps compatible topology and reference through tissue-only deformation. An accepted skin can be exported explicitly after a failed update, and the update export requires a completed current result. Display changes do not authorize a geometry change. [E-008](#e-008), [E-025](#e-025), [E-026](#e-026), [E-054](#e-054)
- Pre-guided tissue and mesh_vcp records are rejected, including in retained snapshots, while bones-only extraction is a separate supported path. guided_vcp_1 is the currently supported guided record and needs an explicit cutover policy. [E-002](#e-002), [E-007](#e-007), [E-028](#e-028), [E-045](#e-045)

## Evidence ledger

Source locations refer to the inspected 0.4.4 snapshot. The structured report also identifies the direction and evidence for each dependency.

<a id="e-001"></a>

**E-001** · `input:requirement`  
The author requires replacing the two guide fields with one ordered collection. Layer 0 is generated from SCPs. Upper VCPs can follow geometry raised by lower VCPs.

<a id="e-002"></a>

**E-002** · `docs/tasks/guiding-surface-vcps.md#project-model`  
0.4.4 describes a singleton, point/curve/surface bases, direct construction references, ordinary ROUTED and a pre-guided format rejection.

<a id="e-003"></a>

**E-003** · `docs/tasks/guiding-surface-vcps.md#accepted-decision-33--which-skin-an-edit-can-change`  
Decision 33 requires old and new footprints, overlaps and connected smoothing/clearance regions to be recomposed, with exact positions and connectivity outside the affected region.

<a id="e-004"></a>

**E-004** · `src/anthroforge/core/guiding_surface.py:GuidingSurface`  
GuidingSurface currently owns scp and vcp as separate SkinStage fields. Its published method maps named stage outputs back to those fields. Builder settings and retained checkpoints belong to the guide.

<a id="e-005"></a>

**E-005** · `src/anthroforge/application/guide_landmarks.py:mesh`  
Snap and recovery currently resolve the SCP guide. The accepted mesh, material data and authored coordinates are used.

<a id="e-006"></a>

**E-006** · `src/anthroforge/application/outer_guide.py:evaluate`  
The composer currently reads the accepted skeletal mesh, collects every active physical tissue source, composes displacement, and audits the candidate before producing mesh, material fields and receipt.

<a id="e-007"></a>

**E-007** · `src/anthroforge/application/storage.py:decode_guiding_surface`  
Storage reads two named stages. read_package subsequently validates resources and checkpoints.

<a id="e-008"></a>

**E-008** · `tests/test_guided_vcp_batches.py:test_final_mode_batch_deforms_existing_topology_once`  
The fixture asserts one envelope job and one Final deformation after a Final-mode batch, with the prior topology, triangle buffer and reference retained.

<a id="e-009"></a>

**E-009** · `tests/test_tissue_stack_groups.py:test_opposite_side_orders_publish_complete_bundles_and_roundtrip`  
This fixture records intended opposite-side ordering, group publication and round-trip behavior. The shipping recheck lists this fixture among failures.

<a id="e-010"></a>

**E-010** · `docs/tasks/guided-vcp-044-implementation.md#delivered-044-package-and-full-size-public-authoring-run`  
The delivered public Authoring run used 58 physical bones and 264 spatially sparse GEODESIC VCPs, accepted and reopened in batches. A three-muscle edit agreed with sequential and clean recomposition. This is one tissue generation.

<a id="e-011"></a>

**E-011** · `src/anthroforge/application/tissue_stack_observation.py:membership`  
Current observation includes participant family/group, per-tissue settings and mirror rules.

<a id="e-012"></a>

**E-012** · `src/anthroforge/core/guide_landmarks.py:GuideLandmark`  
Witnesses carry asset, triangle corners, weights, position, contributors and guide frame.

<a id="e-013"></a>

**E-013** · `docs/tasks/guided-vcp-architecture.md#document-ownership`  
The historical design puts guide state on the document, directly referenced material on constructions and Final topology/deformation on Skin. It explicitly describes immutable sharing across variant scopes.

<a id="e-014"></a>

**E-014** · `src/anthroforge/application/guided_creation.py:source`  
The tissue operation binds an unguided point or converts a Bézier curve to GEODESIC on the original editable record. Existing consumers can share that source.

<a id="e-015"></a>

**E-015** · `src/anthroforge/application/guided_patches.py:trace`  
Patch evaluation checks its boundary paths against the accepted SCP asset, supports per-use transformed paths and clips the interior selected by its witness against those loops.

<a id="e-016"></a>

**E-016** · `src/anthroforge/application/guide_correspondence.py:retained_face`  
Fast recovery currently requires corners AND unchanged coordinates. Fallback filters physical SCP contributors; significant movement with absent ancestry requests repair.

<a id="e-017"></a>

**E-017** · `src/anthroforge/application/guide_contributions.py:physical_faces`  
A reflected tissue reuses its reflected physical Base only if it lies on the guide within scale-aware tolerance. The physical instance is identified in the diagnostic.

<a id="e-018"></a>

**E-018** · `src/anthroforge/core/tissue_stacking.py:StackRelationship`  
0.4.4 can encode automatic, requested and explicit pair order, per-pair sides, exclusions, selected regions and per-tissue clearance.

<a id="e-019"></a>

**E-019** · `src/anthroforge/application/guide_audit.py:receipt`  
Publication inspects skeletal validity and each tissue's clearance, crossings, outside, self and degeneracy results against the outer guide. The function does not certify pairwise tissue separation.

<a id="e-020"></a>

**E-020** · `src/anthroforge/core/skin_sources.py:guides`  
Physical source enumeration includes original and mirror identities, independently of selection or visibility. Non-paint closed GEODESICs and open curves with FLOW can also feed Final topology.

<a id="e-021"></a>

**E-021** · `src/anthroforge/application/assembly_copy.py:accepted_supports`  
Automatic import inclusion reads accepted outer material-support fields and checks the single SCP asset and outer freshness. Explicit tissue selection is offered when no current receipt exists.

<a id="e-022"></a>

**E-022** · `src/anthroforge/application/assembly_selection.py:physical_supports`  
Associated selection intersects selected SCPs with owner-to-bone contributor sets, normalizes instance IDs and follows required construction dependencies.

<a id="e-023"></a>

**E-023** · `src/anthroforge/application/guide_paint_service.py:GuidePaint`  
Preview starts against an SCP revision, verifies its mesh asset on publication, and requires a matching token/current preview to create tissue.

<a id="e-024"></a>

**E-024** · `src/anthroforge/desktop/qml/GuidingSurfacePane.qml:Repeater`  
The pane exposes two guide rows, display toggles, revision/reason and rebuild. Guided paint currently targets SCP explicitly.

<a id="e-025"></a>

**E-025** · `src/anthroforge/application/skin_guide_deformation.py:apply`  
Final reference capture checks outer and skeleton triangle indices. The update subtracts stored skeletal-to-outer displacement from current offsets on the material vertices. A remeshed reference can require repair.

<a id="e-026"></a>

**E-026** · `src/anthroforge/application/skin_export.py:completed_mesh`  
Skin export has accepted and update policies. An incomplete updated skin is refused and the user can explicitly choose the last accepted skin.

<a id="e-027"></a>

**E-027** · `docs/tasks/guided-vcp-044-implementation.md#anatomical-replay-and-engineering-evidence`  
The pelvic replay with two left obliques documented accepted covering, incremental agreement with clean recomposition, removal and exact undo, plus a fixed-attachment rejection when order reversed.

<a id="e-028"></a>

**E-028** · `src/anthroforge/application/vcp_format.py:require`  
The explicit guided_vcp_1 kind differs from rejected tissue and mesh_vcp kinds. Rejection recursively checks reconstruction snapshots.

<a id="e-029"></a>

**E-029** · `src/anthroforge/core/guide_dependencies.py:extend`  
The outer output depends on skeletal guide and all tissue Finals. GEODESIC paths, bound points and guided surfaces depend on the skeletal guide. The guard traces transitive bone prerequisites including tissue.

<a id="e-030"></a>

**E-030** · `src/anthroforge/core/tissue_policy.py:domain`  
Point, curve and surface constructions have VCP adapters. Only surface participants can enable the old stacking solve.

<a id="e-031"></a>

**E-031** · `src/anthroforge/application/surface_operations.py:guided_chart`  
Surface charts may have ordinary curve rails, separate guide-boundary uses and an interior witness. The chart and footprint are distinct inputs.

<a id="e-032"></a>

**E-032** · `src/anthroforge/application/tissue_retarget.py:assess`  
Existing retarget lists guided sources, evaluates a candidate, records affected bindings and installs changes through its review operation.

<a id="e-033"></a>

**E-033** · `src/anthroforge/application/variant_reconciliation.py:refreshed`  
If a variant owns no active SCP, refresh inherits the accepted skeletal stage and checkpoints while retaining its own outer stage. Array sharing must respect the analogous ownership boundary.

<a id="e-034"></a>

**E-034** · `src/anthroforge/application/skin_loop_capture.py:capture`  
Accepted closed eligible paths, including mirrored ones, are projected into the topology envelope. Unavailable or unusable loops have individual warnings.

<a id="e-035"></a>

**E-035** · `src/anthroforge/application/tissue_evaluation.py:final`  
With stacking enabled, a valid plan invokes physical tissue stack evaluation. Without it, the muscle Final uses its accepted Intrinsic shape. This is distinct from skin-envelope construction.

<a id="e-036"></a>

**E-036** · `src/anthroforge/application/guide_edit_region.py:changed`  
Unions last accepted and new changed source support, including connected overlaps, for a single input mesh.

<a id="e-037"></a>

**E-037** · `src/anthroforge/application/guide_landmark_operations.py:repair`  
Repair compares the submitted revision with the single SCP stage, then snaps to the current SCP mesh.

<a id="e-038"></a>

**E-038** · `src/anthroforge/application/skin_jobs.py:publish`  
Publication checks captured intent and reads. Identical payloads can alias one mesh. Only a changed SCP stage explicitly notifies downstream construction from this publication path.

<a id="e-039"></a>

**E-039** · `src/anthroforge/application/tissue_stack_evaluation.py:resolve`  
Stacking explicitly validates assembled tissue geometry against other usable tissue Final surfaces via native.validate_surfaces.

<a id="e-040"></a>

**E-040** · `docs/tasks/guided-vcp-044-implementation.md#qualification-limits`  
The release records mixed NORMAL/side arrangements rejected for new folds, intersecting bases, insufficient clearance or fixed-attachment conflicts. Earlier successful trials do not generalize to these cases.

<a id="e-041"></a>

**E-041** · `tests/test_skin_pipeline_interleavings.py:test_inflight_required_repair_rejects_obsolete_input_and_mode`  
The held Final repair goes obsolete after a mode or anatomy change while the preceding Final remains available and the new intent settles.

<a id="e-042"></a>

**E-042** · `src/anthroforge/application/skin_assets.py:references`  
Enumerates two fixed stages and their mesh/data resources along with Final, reference, fits and checkpoints.

<a id="e-043"></a>

**E-043** · `src/anthroforge/application/resources.py:Resources.required_keys`  
Includes path-associated meshes, each authored witness mesh, current stage buffers and retained reconstruction resources.

<a id="e-044"></a>

**E-044** · `src/anthroforge/application/candidate_guides.py:failed`  
Isolated skeleton/variant proposals evaluate and mark failure on one of two named guide stages.

<a id="e-045"></a>

**E-045** · `docs/tasks/guided-vcp-architecture.md#desktop-authoring-and-persistence`  
Variant pin/refresh, skeleton transfer, active/retained preflight and save, associated import and destination remapping are documented.

<a id="e-046"></a>

**E-046** · `docs/tasks/guided-vcp-architecture.md#building-and-editing-the-vcp-guide`  
Existing contract uses same indexed guide triangles and global audit, retains exact unaffected regions and distinguishes last accepted geometry from current readiness.

<a id="e-047"></a>

**E-047** · `src/anthroforge/application/tissue_stack_policy.py:available_pair`  
Explicit covering order, different side pairs, exclusion and named material regions persist. Negative intent can survive deactivation.

<a id="e-048"></a>

**E-048** · `src/anthroforge/application/skin_stages.py:envelope`  
An empty tissue envelope reuses the current skeletal payload. A guide may complete before another step of an explicit construction fails.

<a id="e-049"></a>

**E-049** · `tests/test_guided_vcp_batches.py:test_transaction_publishes_one_vcp_guide_equal_to_sequential_and_clean_updates`  
One publication after commit equals independent sequential and clean recomposition; undo restores exact prior vertices.

<a id="e-050"></a>

**E-050** · `tests/test_guided_recovery.py:test_nearby_parallel_sheets_require_provenance_or_repair`  
Two nearby sheets must be distinguished by contributor mask or flagged for ambiguity.

<a id="e-051"></a>

**E-051** · `docs/tasks/guiding-surface-vcps.md#accepted-decision-36--recovering-landmarks-and-painted-interiors`  
Decision 36 preserves authored coordinates, uses known material correspondence, restricts fallback by contributors and side, requests explicit repair on ambiguity and retains a last accepted painted footprint.

<a id="e-052"></a>

**E-052** · `docs/tasks/guiding-surface-vcps.md#accepted-decision-31--building-the-vcp-based-guide`  
Decision 31 selects direct material displacement for the first implementation. Its fixed SCP input and stacking step belong to the previous architecture.

<a id="e-053"></a>

**E-053** · `docs/tasks/guided-vcp-architecture.md#guided-construction-and-material-identity`  
The historical design documents shared construction, per-use placement, path recovery and an exact reflection that remains unresolved on an asymmetric guide until repaired.

<a id="e-054"></a>

**E-054** · `docs/tasks/guided-vcp-architecture.md#scheduling-and-observable-editing-behavior`  
The existing two-stage design distinguishes accepted geometry from current readiness, holds stale results for inspection and rejects obsolete work after edits, undo or mode/context changes.

<a id="e-055"></a>

**E-055** · `src/anthroforge/application/command_sets/skin.py:COMMANDS`  
The public registry exposes guide.scp.build, guide.vcp.build and skin.envelope.build in addition to inspection, painting, repair and Final operations.

<a id="e-056"></a>

**E-056** · `src/anthroforge/application/command_sets/tissue.py:COMMANDS`  
The public registry exposes tissue.stacking.configure, relationship, remove and inspect alongside other tissue operations.

<a id="e-057"></a>

**E-057** · `src/anthroforge/application/guiding_surface.py:inspect`  
The operation returns an identity and named scp and vcp objects with revisions and current state.

<a id="e-058"></a>

**E-058** · `src/anthroforge/application/guide_correspondence.py:resolve (failure investigator’s isolated 0.4.4 one-triangle replay)`  
Ran resolve on [(0,0,0),(1,0,0),(0,1,0)] and its translation by (+0.1,0,+0.05), identical ordered faces, one physical bone bit and unchanged guide frame. Weights (0.5,0.3,0.2) transport to (0.4,0.2,0.05). Existing resolver returned (0.3,0.2,0.05) and weights (0.6,0.2,0.2), rounded. This tests the baseline resolver in isolation.

<a id="e-059"></a>

**E-059** · `docs/tasks/guided-vcp-044-implementation.md#regression-suite-status`  
Release recheck lists 61 remaining failures including opposite-side and Manual stacking fixtures. The separate release selection passed all 178 tests.

## Coverage

**Inspected**

- Compared the requirement with historical decisions 31, 33 and 36 and reopened the substantive headings in the architecture proposal and 0.4.4 qualification record. Confirmed the supplied release source archive checksum.
- Read the release working tree for layer fields, publication and readiness, direct construction, material witnesses, patch geometry and repair, dirty regions, separate guide/tissue audits, physical mirrors, dependencies, Final, storage, variant and assembly behavior, and public Authoring declarations.
- Read the one-generation batch, obsolete Final, ambiguous-sheet and opposite-side fixtures and the release recheck outcomes. Compared the reported one-triangle replay with the release resolver’s retained-face condition.

**Blind spots**

- The inspected 0.4.4 implementation has one skeletal and one tissue stage. Multi-generation geometry, timings, storage use and Desktop behavior are unmeasured. No layer-N app, candidate build or complete test suite was run for this review.
- The one-face native replay was reported by the failure investigator. The judge independently read its resolver and the test geometry description, but did not rerun the native probe. Its result is confined to the illustrative change of material coordinates.
- No external Authoring clients were inspected. Release documentation distinguishes sparse scale tests from overlapping anatomy, and lists remaining mixed-shell, opposite-side, Manual and other failures. The judge did not independently rerun these release tests.

**Open frontier**

- Author decisions on layer membership and lifecycle, material or contributor binding, contact, final targeting, partial publication and compatibility must precede outcome-specific acceptance fixtures.
- Measure and inspect a nested real crest case, deep local edits, parent remesh, asymmetric or two-sided anatomy, batch recovery and peak asset growth after the layer model is available. No maximum supported depth or performance target has been established.
- Inventory actual external script and file consumers during cutover, and exercise the chosen migration/command policies against supported 0.4.4 files, retained reconstructions, normal and extended saves, recovery and explicit import.

Read the release boundaries responsible for each proposed decision and regression. The two-stage baseline can show what depends on the change. Product intent and multi-generation geometry now require answers from the author and later qualification on the new implementation.

## Revision

AnthroForge 0.4.4 release working tree codex/guided-vcp-044 at 046ffc551eef4b7511c7483643f9cf11ee4b686e plus uncommitted release sources. Corresponding dist archive SHA-256 48dfd751c8efaeb840352b8e3892aff6e296861615db6e0029175c210b21617e.
