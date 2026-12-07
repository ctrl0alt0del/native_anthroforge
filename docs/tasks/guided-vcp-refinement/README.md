# Guiding Surface and VCP rework

**Refinement result.** The proposed rework gives tissue authors a known location on the SCP envelope before inflation begins. The key contract is the identity of that material across edits. Drawing a geodesic establishes where a curve runs on one version of the guide. The application must also specify which region a tissue owns, how skin keeps that correspondence after displacement, and what an author sees when an edit makes it ambiguous.

**Decided by the author.** Each project owns one first-class guiding surface. New VCPs use guided point, curve or surface construction directly. Curve-based VCPs follow envelope geodesics. Deprecate ROUTED and retain its implementation. Raw meshes are ineligible as authored VCP bases. Unsupported legacy VCPs raise an explicit error. There is no migration, silent omission or backward-compatible VCP reader. The exact error text and format discriminator can be chosen during implementation. [Legacy rejection check](#q-030) · [Generated and reference meshes](#q-018)

**Review basis.** This repository-backed review used two isolated investigators and a third, independent evidence judge. The judge reviewed all 53 candidates against the sources. The resulting **42 findings** comprise **25 decisions, 13 regression checks and four investigations**. Of those, **17 are blocking**: 16 decisions plus the dependency-cycle regression. A blocking finding prevents the affected behavior or acceptance contract from being specified. Other areas can proceed independently. The [structured report](./refinement.json) contains the original request, all finding IDs and the directed dependencies.

### What changes in a real project

The archived full-body example contains 33 authored SCPs and 133 authored VCPs. All 133 VCPs reference membranes, have anatomy-owner associations and have an empty transform-parent field. Its 417 fibers all use POLYLINE. The captured worker recipe expands that project to 58 skeletal rows and 265 tissue rows. Removing an SCP parent field or retiring ROUTED alone would leave this entire authoring workflow in place. Once the old VCP format is rejected, the archive remains a historical comparison and rejection fixture. Numerical acceptance needs freshly authored guided tissue. [Source manifest](#e-077) · [Worker recipe](#e-084) · [Fixture and producer inventory](#q-041)

### Recommended decision order

| Discuss together | Decision and a concrete way to expose it |
| --- | --- |
| **1. The guide and its inputs** | Open a construction-only document, add the first SCP, then change or remove it. Establish the guide’s lifecycle and which enclosure settings feed it. Decide whether intestinal bulk can shape the abdomen before abdominal muscles are drawn. Exercise the cycle where an SCP consumes a curve evaluated on its own guide. [Q-001](#q-001)–[Q-004](#q-004) |
| **2. What the author selects** | Draw the same two landmarks on opposite sides of the pelvis and select an oblique patch bounded by guided curves. Specify route intent, the whole interior, outward orientation, and the physical width or area of a point or curve VCP. Include shared-curve placement and the case where a later edit makes a source ineligible. [Q-005](#q-005)–[Q-008](#q-008), [Q-013](#q-013), [Q-016](#q-016) |
| **3. What survives an edit** | Run three separate cases: remesh the SCP envelope, displace skin with one muscle, then add a second muscle over the same patch. Define what identifies the material after each transition, who controls shared skin, and how the author repairs a lost correspondence. [Q-009](#q-009)–[Q-011](#q-011) |
| **4. Where the same tissue goes** | Move only the opposite pelvis under an exact reflected oblique. Then fork a variant, replace the skeleton and import a tissue into another project. Decide which guide revision each operation uses and how conflicting or missing correspondence is presented. [Q-012](#q-012), [Q-026](#q-026)–[Q-029](#q-029) |
| **5. The format cutover and qualification** | Open a mixed legacy project with an old VCP present only inside a stored scene. Verify the active project survives the failure. Separately decide whether a dedicated skeleton-only extraction is in scope. Qualify fresh files, anatomical outcomes, interactive cost and the packaged worker. [Q-030](#q-030)–[Q-034](#q-034), [Q-039](#q-039)–[Q-042](#q-042) |

### Dependencies the change reaches

```mermaid
flowchart LR
    S["SCP geometry and enclosure settings"] --> G["Per-project Guiding Surface"]
    G --> C["Guided point, curve or surface"]
    C --> V["Authored VCP and its footprint"]
    G --> K["Outer draft skin"]
    V --> K
    K --> T["Topology and deformation reference"]
    T --> F["Final skin, fitting and export"]
```

The existing AVBD policy can route a point tissue into enclosure. It currently has no supported draft-skin path for a curve-based tissue. Supporting a curve VCP therefore requires both a Guided authoring tool and a rule for which area of skin that curve affects. [Guide inputs](#q-002) · [Point and curve participation](#q-008)

**Downstream scope.** Existing behavior also uses fibers for topology loops and FLOW, membranes for local material coordinates, and SCP associations for finding tissues when importing anatomy. Numeric shortcuts can write curve properties, paints and constraints refer to material, and the confirmed future Muscle Paint workflow promises free-depth strokes and attached output. Each needs an explicit replacement, a preserved contract or a revised product decision. [Q-019](#q-019)–[Q-025](#q-025), [Q-029](#q-029), [Q-035](#q-035)–[Q-038](#q-038)

**First geometric acceptance case.** Author a new bilateral external oblique, inspect the complete footprint, then change the pelvis enough to remesh the guide and add an overlapping tissue. Measure skin layers at the iliac crest, bone and tissue clearance, the arm passage and movement outside the footprint. Measure edit latency separately from a complete rebuild. Prior oblique measurements provide a comparison. Anatomical quality, performance thresholds and clean-install behavior remain unverified for the new model. [Anatomical acceptance](#q-039) · [Performance](#q-040) · [Packaged verification](#q-042)

**Source boundary.** Main checkout `d3e1b948`, application checkout `046ffc55`, AVBD checkout `b3b92969`, with working-tree evidence. Nine relevant application modules matched the distributed 0.4.3 source archive after line-ending normalization. The separately staged fold experiment provides historical measurements. This refinement inspected sources, archived data and test definitions. It did not run a new solver, GUI or packaged build. [Release-source comparison](#e-070)

## Decision and acceptance agenda

### Blocking · 17

| ID | Capability | Question or acceptance check | Suggested owner |
| --- | --- | --- | --- |
| [Q-001](#q-001) · decision | Guide lifecycle | What can the author do before a guide first evaluates, while a rebuild is pending, or after the last usable SCP disappears? | Product and desktop UX |
| [Q-002](#q-002) · decision | Guide inputs and settings | Which SCP instances and enclosure settings define the guide, and which settings belong exclusively to the outer skin? | Product and geometry engineering |
| [Q-003](#q-003) · decision | Abdominal volume and the first guide | How can an author supply the central abdominal volume before drawing the muscles over it? | Product and skin engineering |
| [Q-004](#q-004) · regression | Cyclic construction dependencies | Reject or flag a live cycle when an SCP defining the guide consumes a guided construction, directly or through a shared input. Report the dependency path. | Core dependency graph and QA |
| [Q-005](#q-005) · decision | Geodesic route intent | How does the author choose and recover the anatomical side of a route with several valid geodesics or disconnected endpoints? | Product, geometry engineering and UX |
| [Q-006](#q-006) · decision | Surface footprint and interior | How is the intended guide region selected and validated when its boundary admits two interiors, a hole, a crossing or a branch? | Product and geometry engineering |
| [Q-007](#q-007) · decision | Inflation frames, sides and presets | What local frame, axes, sidedness and part identities does each supported source supply to inflation and presets? | Tissue geometry and product |
| [Q-008](#q-008) · decision | Skin participation for points and curves | What skin region, if any, does a guided point or curve affect, and how do width, caps and thickness determine it? | Product and solver engineering |
| [Q-009](#q-009) · decision | Landmarks after guide regeneration | After an SCP edit or remesh, what proves a landmark still identifies the same anatomical material, and what needs local repair when that proof fails? | Geometry, reconstruction and QA |
| [Q-010](#q-010) · decision | Material after skin displacement | How does the skin worker find the original guide material after an earlier tissue has displaced or remeshed the shell? | Skin and solver engineering |
| [Q-011](#q-011) · decision | Overlapping tissue footprints | Which tissue moves shared skin when guide footprints overlap, and what determines order, accumulation and the movement collar? | Product and skin engineering |
| [Q-012](#q-012) · decision | Mirrors on asymmetric guides | What happens to the reflected tissue and its outer-skin contribution when its exact mirror lies off the opposite side of the guide? | Product and symmetry geometry |
| [Q-013](#q-013) · decision | Placement by curve consumers | Which ranges, reversals and consumer transforms remain valid for a guided VCP source? | Geometry and core architecture |
| [Q-016](#q-016) · decision | A shared source becomes ineligible | What happens to dependent VCPs if a shared guided source is edited into an ordinary or partly off-guide construction? | Product and application authoring |
| [Q-026](#q-026) · decision | Variants, checkpoints and promotion | Which guide revision does a reconstruction variant use, and how are a changed skeleton and an edited variant reconciled on promotion? | Reconstruction product and architecture |
| [Q-027](#q-027) · decision | Whole-skeleton replacement | What guide and tissue results can Update Skeleton use for preview and publish on Apply when replacement bones invalidate landmarks? | Skeleton update product and architecture |
| [Q-028](#q-028) · decision | Cross-project guided import | How does a selected tissue acquire a valid footprint on the destination project's different or unevaluated guide? | Assembly product and application |

### Design · 25

| ID | Capability | Question or acceptance check | Suggested owner |
| --- | --- | --- | --- |
| [Q-014](#q-014) · regression | Spatial frame and instance checks | Verify world, parent, mirror and worker coordinates identify the same accepted material and each intended instance is applied once. | Geometry engineering and QA |
| [Q-015](#q-015) · regression | Source sharing, independence and undo | Verify shared edits reach both tissues, Make Independent copies just the selected source graph, and delete/undo preserves surviving references. | Application graph and QA |
| [Q-017](#q-017) · regression | VCP creation across entry points | Verify creation, presets, retarget and command fixtures enforce the same guided eligibility and leave no partial objects after a rejected operation. | Authoring engineering and QA |
| [Q-018](#q-018) · regression | Evaluated and reference meshes | Keep generated VCP triangles and imported comparison meshes usable while refusing a raw mesh as an authored VCP source. | Reconstruction and file QA |
| [Q-019](#q-019) · decision | Generic ROUTED curves | What can users do with a standalone ROUTED construction after deprecation, including creating, opening, editing, copying and evaluating it? | Product and construction engineering |
| [Q-020](#q-020) · decision | Attached construction outside VCPs | Which standalone Anchor, Fiber, Membrane and Quick Fiber operations still serve non-VCP consumers, and what replaces any retired entry point? | Product and construction authoring |
| [Q-021](#q-021) · decision | Focused workspaces and picking | How can an author pick the intended guide sheet in a focused workspace and see which project-wide edits affect other workspaces? | Desktop UX and product |
| [Q-022](#q-022) · regression | Inspection and retained evidence | Verify desktop, headless inspection and saved evidence report the same target, stage, side and guide revision for a picked footprint. | Desktop engineering and QA |
| [Q-023](#q-023) · decision | Shortcuts and formula writers | Which guided properties can formulas and shortcuts drive, and what happens to an existing XYZ writer when ordinary knots become guide landmarks? | Controls and authoring architecture |
| [Q-024](#q-024) · regression | Paint, fields, crop and review regions | Verify reversal, retargeting and guide reattachment preserve compatible authored fields and reject a stale stroke or mismatched anatomical region. | Tissue engineering and QA |
| [Q-025](#q-025) · regression | Target roles and tissue constraints | Verify explicit Base, Final and SCP targets survive eligible retargeting, with reviewed failure for a role the replacement source can no longer supply. | Tissue authoring and QA |
| [Q-029](#q-029) · decision | Finding tissues associated with a bone | What replaces Include attached tissues and bone-focused discovery after VCPs lose SCP source bindings? | Product and assembly |
| [Q-030](#q-030) · regression | Unsupported VCP rejection | Verify all whole-document readers reject an unsupported VCP before replacing the open session, including a VCP found only in a stored reconstruction scene. | Persistence engineering and QA |
| [Q-031](#q-031) · decision | Using an independent skeleton from a mixed archive | Must selective skeleton or reference-stage import fail at the same whole-package boundary as Open, or is a separate read-only, VCP-free extraction operation in scope? | Product and file format |
| [Q-032](#q-032) · regression | Save, recovery and resource ownership | Round-trip the guide, authored material references and accepted outputs through both file formats, recovery, Save As and undo/redo after deleting worker temporaries. | Persistence and evaluation engineering |
| [Q-033](#q-033) · regression | Jobs, partial failure and undo | Verify a stale, cancelled or partly successful job cannot publish mixed guide, tissue and skin generations or overwrite a later accepted result. | Evaluation engineering and QA |
| [Q-034](#q-034) · regression | Incremental rebuild and resume | Verify a changed side, footprint, order, normalization frame or worker version invalidates the affected checkpoint suffix, while an unchanged prefix remains reusable. | Runtime engineering and QA |
| [Q-035](#q-035) · decision | Final topology loops, FLOW and charts | Which constructions request closed loop topology or open FLOW guidance, and how are those roles distinguished from an ordinary VCP patch boundary? | Product and topology engineering |
| [Q-036](#q-036) · regression | Final deformation, shortcut fitting and export | Verify guide edits choose the correct Final deformation or reference rebuild, and both export policies and shortcut fitting use the intended accepted Final stage. | Skin engineering and QA |
| [Q-037](#q-037) · decision | Muscle Paint product contract | How will Muscle Paint handle free depth over gaps, multiple attachment strips and generated branches when the intended VCP must follow the guide? | Product and Muscle Paint owner |
| [Q-038](#q-038) · decision | Intersections after inflation | How should outer skin report or handle an otherwise valid guided tissue that penetrates another region after inflation? | Product and skin simulation |
| [Q-039](#q-039) · investigation | Bilateral anatomical acceptance | Can a newly authored external oblique move the intended pelvic skin on both sides while preserving clearance and the arm passage after remesh and overlap? | Anatomical review and geometry QA |
| [Q-040](#q-040) · investigation | Interactive and full-project cost | What are cold and warm costs for a landmark edit, guide rebuild, one displaced muscle and a full-body build on target hardware? | Performance engineering and product |
| [Q-041](#q-041) · investigation | Public authoring fixtures and producers | Which bundled scripts, reconstruction producers and representative fixtures can produce fresh guided VCPs through supported public operations? | Release engineering and reconstruction |
| [Q-042](#q-042) · investigation | Portable release and worker compatibility | Can the packaged desktop and CLI author and reopen a new guided file and execute the correct native worker protocol on a clean installation? | Release and native engineering |

## Scenarios and impact

## Guiding surface, geometry and material identity

<a id="q-001"></a>

### Q-001 · Guide lifecycle

**What can the author do before a guide first evaluates, while a rebuild is pending, or after the last usable SCP disappears?**

A new document contains reference images and independent curves but no physical SCP. The author opens Guided drawing, adds a grouping root, adds the first usable bone, then deletes or undoes it in a second document tab.

A mandatory evaluated mesh would break legal construction-only documents. Recreating the entity at each rebuild strands references.

**Blocking decision.** Editing eligibility and the operation that can create the first evaluable guide need a common contract.

**Basis · supported.** The singleton is explicit. The note proposes a stable pre-geometry entity. Current AVBD requires an SCP root, and generic construction is already valid without anatomy.

**Options to consider**

- Expose the stable guide immediately and gate drawing on a usable accepted result.
- Define when an older accepted guide can be inspected or used for an edit, and how the resulting dependency is recorded.

**Affected behaviors** · Guide identity, empty project and workspace, undo and cross-document isolation

**Review ownership** · Product and desktop UX　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-001](#e-001), [E-002](#e-002), [E-005](#e-005)　 **Dependencies** · [D-001](#d-001), [D-002](#d-002)

<a id="q-002"></a>

### Q-002 · Guide inputs and settings

**Which SCP instances and enclosure settings define the guide, and which settings belong exclusively to the outer skin?**

Draw on the pelvis, switch a child bone to a different limb policy, then change only a downstream skin setting. Repeat with an applied configuration and a pending edit. Identify which operations create a new guide generation.

Using the wrong settings can move every existing landmark when an author only intended to tune skin. Ignoring a genuine enclosure change leaves landmarks attached to obsolete anatomy.

**Blocking decision.** Authors need to know which changes can replace the surface used by every guided construction.

**Basis · supported.** Current AVBD orders physical instances and inherits skeletal settings through the SCP tree. The existing builder distinguishes pending, applied and failed requests. The new guide needs a defined boundary within that lifecycle.

**Options to consider**

- Use the accepted SCP enclosure stage and declare exactly which contributor and builder settings it reads.
- Give the guide its own persisted SCP scope and settings and define how downstream skin consumes the result.

**Affected behaviors** · Guide contributor and mirror scope, Applied enclosure settings, Downstream skin settings, Guide invalidation and reattachment

**Review ownership** · Product and geometry engineering　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-003](#e-003), [E-004](#e-004), [E-005](#e-005), [E-055](#e-055), [E-006](#e-006)　 **Dependencies** · [D-002](#d-002), [D-024](#d-024)

<a id="q-003"></a>

### Q-003 · Abdominal volume and the first guide

**How can an author supply the central abdominal volume before drawing the muscles over it?**

Start with a rib cage and spine and a central anisotropic abdominal volume that should establish the pre-muscle shell. Require the point to lie on the as-yet unbuilt guide, then attempt the first build and edit its radii.

A circular prerequisite loses the internal volume or feeds it back into its own guide. Moving the center onto the shell changes the intended anatomy.

**Blocking decision.** The phase decision controls whether a document can build the first guide at all.

**Basis · supported.** The earlier abdominal experiment recorded a capture failure. Current inspected APP and release-source policy routes point Final geometry to enclosure without a paired Base. Neither record defines how an interior center could depend on the guide it helps create.

**Options to consider**

- Keep point VCPs downstream and define the treatment of internal volume when the guide uses SCPs alone.
- If an abdomen proxy remains a prerequisite, give it an independently placeable upstream representation and keep guided VCPs downstream.

**Affected behaviors** · first guide generation, point placement/frame, AVBD phase order, abdominal overlap

**Review ownership** · Product and skin engineering　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-003](#e-003), [E-018](#e-018), [E-005](#e-005), [E-073](#e-073), [E-074](#e-074), [E-070](#e-070)　 **Dependencies** · [D-002](#d-002), [D-004](#d-004)

<a id="q-004"></a>

### Q-004 · Cyclic construction dependencies

**Reject or flag a live cycle when an SCP defining the guide consumes a guided construction, directly or through a shared input. Report the dependency path.**

A pelvis SCP references an ordinary construction curve as part of its primitive. Another non-anatomical surface also consumes that curve. Switch it to GUIDED or replace an SCP curve with an existing GUIDED path. Undo the attempt and inspect both consumers.

An indirect SCP → curve → guide → SCP cycle can deadlock evaluation or present stale geometry. A blanket ban on generic shared construction would be wider than necessary.

**Blocking regression.** The graph must have an evaluable start before dependent tissues can be authored.

**Basis · inferred.** An SCP and an ordinary surface can both consume a curve. Including that SCP in the guide closes the loop. The guard must check at both edits, including changing the curve engine or changing the guide contributor set.

**Affected behaviors** · SCP primitive generation, engine switching, dependency graph, shared sources

**Review ownership** · Core dependency graph and QA　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-002](#e-002), [E-007](#e-007)　 **Dependencies** · [D-003](#d-003), [D-002](#d-002)

<a id="q-005"></a>

### Q-005 · Geodesic route intent

**How does the author choose and recover the anatomical side of a route with several valid geodesics or disconnected endpoints?**

Place endpoints on opposite sides of a nearly symmetric pelvic structure, choose the long way around with a waypoint and save. Remesh with different face numbering, make the opposite route marginally shorter, then split the guide so an endpoint has no connected route.

A globally short or nearest reattachment can route a muscle to the other side. Disconnected landmarks may display a chord or stale accepted result as current.

**Blocking decision.** Material and authored paths need stable semantics before a surface or tissue can depend on them.

**Basis · supported.** CGAL exposes global shortest paths between surface locations. Geometry Central can straighten a supplied path to a local geodesic. Both meet a possible reading of the word geodesic. Neither chooses the author's anatomical route.

**Options to consider**

- Use global shortest segments between ordered landmarks, with explicit tie, closure and disconnection behavior.
- Persist the author's seeded route or pinned waypoints and request local repair when the intended path disappears.

**Affected behaviors** · landmark editing, geodesic selection, remesh recovery, persistence

**Review ownership** · Product, geometry engineering and UX　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-013](#e-013), [E-014](#e-014)　 **Dependencies** · [D-005](#d-005)

<a id="q-006"></a>

### Q-006 · Surface footprint and interior

**How is the intended guide region selected and validated when its boundary admits two interiors, a hole, a crossing or a branch?**

Close a loop on the torso and select the small muscle patch or its complement. Join two geodesics across a curved rib cage, add a hole or branch, reverse winding, and inspect the full base after reopening.

A loft can cross the torso between on-guide rails. A correct-looking border can enclose the wrong material or leave the footprint undefined.

**Blocking decision.** A boundary or ordinary loft cannot establish which 2D material a tissue owns.

**Basis · supported.** Existing LOFT, PATCH and BRANCHED records encode rail consumption and alignment. Choosing an interior on a closed guide requires an additional rule. Inspect the complete interior on the envelope.

**Options to consider**

- Store an oriented boundary plus explicit interior seed(s) or selected material region, with defined invalid-loop behavior.
- Limit initial guided surfaces to an explicitly selected simple region and report unsupported shapes before tissue creation.

**Affected behaviors** · surface construction, footprint repair, source eligibility, inflation

**Review ownership** · Product and geometry engineering　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-015](#e-015), [E-010](#e-010)　 **Dependencies** · [D-006](#d-006), [D-007](#d-007)

<a id="q-007"></a>

### Q-007 · Inflation frames, sides and presets

**What local frame, axes, sidedness and part identities does each supported source supply to inflation and presets?**

An eccentric bulk was sized in Anchor axes, a Rim tapers along its open path, and a two-sided branched oblique has part-specific settings. Replace their construction contracts, reverse a loop or flip the guide, then adjust Section Profile or switch presets.

A legal-looking source can rotate a bulk, turn an outward layer inward, exchange sides or silently lose directional inflation when a raw triangle patch takes the old loft's place.

**Blocking decision.** The new source names do not specify directional information needed by existing tissue families.

**Basis · supported.** The old capability matrix distinguishes ordinary open lofts from closed/branched shapes and exact backing. A footprint does not inherently carry material axes or point roll.

**Options to consider**

- Define a material chart where directional or branched strategies need it, including reversal, side and seam identities.
- Specify which presets remain available on a point, a path, a regular patch or an irregular patch, and show why an unavailable mode is excluded.

**Affected behaviors** · Radial/PROFILE/NORMAL/grid families, Side A/B, per-branch IDs, profile stations and crop, defaults

**Review ownership** · Tissue geometry and product　 **Evidence** · [E-008](#e-008), [E-015](#e-015), [E-010](#e-010), [E-074](#e-074), [E-016](#e-016), [E-009](#e-009)　 **Dependencies** · [D-004](#d-004), [D-007](#d-007)

<a id="q-008"></a>

### Q-008 · Skin participation for points and curves

**What skin region, if any, does a guided point or curve affect, and how do width, caps and thickness determine it?**

Create an open geodesic VCP with finite profile width on a thin limb, a closed loop on the same guide, and a guided point close to a neighboring sheet. Invoke draft build for each and vary the width across a seam.

The authored paths may be valid while capture requires a 2D base unavailable to either lower-dimensional source, or expands onto unrelated skin.

**Blocking decision.** Three authored types do not identify a region of skin or a solver phase.

**Basis · supported.** A point and a path each have zero area. Current APP routes point Final to enclosure and rejects curve-based AVBD input. A finished swept volume can exist without any defined patch of skin to displace.

**Options to consider**

- Use a material-domain strip/region derived from profile or explicit width for eligible lower-dimensional displacement.
- Give each domain a distinct declared physical role or explicit non-participating state with author-visible reasons.

**Affected behaviors** · curve sweep and point inflation, AVBD capability, support region, skin scope

**Review ownership** · Product and solver engineering　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-003](#e-003), [E-017](#e-017), [E-018](#e-018), [E-074](#e-074)　 **Dependencies** · [D-004](#d-004), [D-008](#d-008)

<a id="q-009"></a>

### Q-009 · Landmarks after guide regeneration

**After an SCP edit or remesh, what proves a landmark still identifies the same anatomical material, and what needs local repair when that proof fails?**

A material landmark and a painted fixed region lie on the pelvis beside a near-contact arm. A bone move changes tessellation or closes a passage. Two candidate faces are close, or the source ID and triangle layout remain the same while the intended patch switches sides. A crop and saved anatomical review refer to the old region.

Face indices, nearest points or equal counts can silently move tissue, constraints or signed-off regions to different anatomy. One bad patch should not falsely invalidate unrelated material history.

**Blocking decision.** Landmark positions, field membership and anatomical reviews have separate validity conditions.

**Basis · supported.** A stable source ID, equal vertex counts or nearby geometry can all survive a change of anatomical sheet. Reconstruction already distinguishes historical regions from regions compatible with current material.

**Options to consider**

- Accept a mapped landmark only with evidence of the original component, side and intended region.
- Keep the prior accepted result inspectable and expose which landmarks or dependent regions require explicit redefinition.

**Affected behaviors** · Reprojection and explicit rebind, field/crop/constraints, named regions and review freshness, historical geometry

**Review ownership** · Geometry, reconstruction and QA　 **Evidence** · [E-012](#e-012), [E-040](#e-040), [E-075](#e-075), [E-076](#e-076), [E-033](#e-033), [E-034](#e-034)　 **Dependencies** · [D-006](#d-006), [D-017](#d-017)

<a id="q-010"></a>

### Q-010 · Material after skin displacement

**How does the skin worker find the original guide material after an earlier tissue has displaced or remeshed the shell?**

Record an oblique patch on the original guide. Displace skin toward the arm with another tissue, remesh locally, then apply the oblique. Compare the skin material that moved with the original patch and its collar.

Current nearest-shell projection could move the arm-facing layer or an adjacent fold while still passing geometric clearance. Equal buffer dimensions do not prove anatomical correspondence.

**Blocking decision.** The motivating behavior cannot be accepted if material identity is rediscovered on already-deformed skin.

**Basis · supported.** The inspected experimental worker projects vertices to the current shell before choosing a movement collar. Paired base and target triangles do not identify material on the remeshed shell. Rebinding authoring landmarks after a bone edit is a separate operation.

**Options to consider**

- Carry material lineage from the original accepted guide through deformation/remeshing, and fail or repair if correspondence is lost.
- Restrict intermediate topology changes until an equivalent validated mapping can be supplied.

**Affected behaviors** · AVBD capture and native seed selection, displacement, repair, material inspection

**Review ownership** · Skin and solver engineering　 **Evidence** · [E-012](#e-012), [E-017](#e-017), [E-071](#e-071), [E-019](#e-019)　 **Dependencies** · [D-008](#d-008), [D-009](#d-009)

<a id="q-011"></a>

### Q-011 · Overlapping tissue footprints

**Which tissue moves shared skin when guide footprints overlap, and what determines order, accumulation and the movement collar?**

Create partially overlapping rectus/oblique footprints, assign stacking off, then on with explicit provider ordering for eligible surface tissues. Build A→B and B→A, move one boundary and retry only the eligible suffix.

The second contributor can overwrite protected material, double displacement or lose the first footprint. Independent tissue stacking can be mistakenly treated as the skin composition rule.

**Blocking decision.** One-footprint correctness cannot define the visible result of two overlapping tissues.

**Basis · supported.** The inspected skin pipeline traverses tissue records in document order and sorts instances. Tissue-to-tissue stacking has its own eligibility, provider, side and exclusion rules. Reversing creation order or disabling stacking makes the distinction observable.

**Options to consider**

- Declare ordered composition with explicit precedence, eligible participants and immutable unaffected material.
- Define joint or order-independent composition on the overlap with a specified underlying tissue relationship.

**Affected behaviors** · tissue stacking, skin displacement order, material collar, checkpoint reuse

**Review ownership** · Product and skin engineering　 **Evidence** · [E-012](#e-012), [E-017](#e-017), [E-015](#e-015), [E-005](#e-005), [E-073](#e-073), [E-019](#e-019), [E-020](#e-020)　 **Dependencies** · [D-010](#d-010), [D-009](#d-009)

## Symmetry, shared construction and authoring controls

<a id="q-012"></a>

### Q-012 · Mirrors on asymmetric guides

**What happens to the reflected tissue and its outer-skin contribution when its exact mirror lies off the opposite side of the guide?**

Mirror the left oblique about its shifted plane. Move only the right pelvis so the reflected landmarks leave the right-hand guide. A midline crossing symmetric loop or mirrored-row surface is already complete. A second automatic instance would double its contribution.

Independent reprojection breaks the approved mirror contract. Unconditional reflection can violate the new prerequisite and move the wrong right-hand skin patch.

**Blocking decision.** Both strict reflection and guaranteed guide contact cannot always hold for the same opposite-side geometry.

**Basis · supported.** The confirmed mirror rule preserves exact reflection even in asymmetric surroundings and suppresses redundant instances. The new physical contribution can lack a valid guide footprint while the existing reflected display is well defined.

**Options to consider**

- Retain strict reflected geometry and surface the missing or ambiguous opposite-side correspondence during skin construction.
- Allow separate opposite-side authored tissue for cases requiring independent guide conformity. Any change to strict mirror semantics needs an explicit new contract.

**Affected behaviors** · Read-only mirror instances, exact reflection, guide correspondence, bilateral skin physical stages

**Review ownership** · Product and symmetry geometry　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-021](#e-021), [E-022](#e-022)　 **Dependencies** · [D-011](#d-011), [D-008](#d-008)

<a id="q-013"></a>

### Q-013 · Placement by curve consumers

**Which ranges, reversals and consumer transforms remain valid for a guided VCP source?**

Two consumers share one on-guide curve. An ordinary construction uses Shape only with an offset. A muscle surface applies its own CurveUse matrix or shares a rotated/scaled parent with its guide. After moving the parent, the generic consumer should still keep its legitimate placement while the muscle footprint must remain on the envelope.

A valid geodesic can be translated off its material after validation or transformed twice, yielding a VCP that violates its defining guarantee.

**Blocking decision.** Checking the engine on a source curve cannot guarantee the consumed path stays on the guide.

**Basis · supported.** Existing consumer-owned placement explicitly allows different frames and matrices for shared curves. The guaranteed membership of the consumed geometry needs to be checked at the surface/point of use.

**Options to consider**

- Allow only placements that demonstrably preserve the same guide material.
- Require a deliberate guide-side rebind for a moved guided use, preserving ordinary consumers' independent placement.

**Affected behaviors** · Shape-only vs shape-and-transform, reference-frame/pose conversion, parent motion, model/world units, mirror and crop

**Review ownership** · Geometry and core architecture　 **Evidence** · [E-011](#e-011), [E-002](#e-002), [E-007](#e-007), [E-023](#e-023)　 **Dependencies** · [D-012](#d-012), [D-004](#d-004)

<a id="q-014"></a>

### Q-014 · Spatial frame and instance checks

**Verify world, parent, mirror and worker coordinates identify the same accepted material and each intended instance is applied once.**

Place a guided stroke with a nonidentity parent and transformed root, mirror its consumer, reverse the path and edit a shape-only/shape-and-transform use. Submit both instances and a central point to the worker, save and reopen.

Applying a mirror or transform twice, using a world normal as a local axis or reflecting onto absent material can move, invert or double the footprint.

**Design regression.** Frame mistakes survive simple origin-centered checks and produce displaced mirrored anatomy.

**Basis · inferred.** The existing system composes source and tissue frames, per-use transforms, spatial mirrors and worker normalization. Exercise shifted origins and nonidentity frames after choosing the asymmetric-mirror policy.

**Affected behaviors** · picking, construction transform, mirroring, capture normalization, point/curve profile direction

**Review ownership** · Geometry engineering and QA　 **Evidence** · [E-017](#e-017), [E-021](#e-021), [E-074](#e-074), [E-009](#e-009), [E-023](#e-023), [E-022](#e-022)　 **Dependencies** · [D-011](#d-011), [D-012](#d-012), [D-008](#d-008)

<a id="q-015"></a>

### Q-015 · Source sharing, independence and undo

**Verify shared edits reach both tissues, Make Independent copies just the selected source graph, and delete/undo preserves surviving references.**

A/B use one guided surface, two paths share a junction and another surface uses one path. Change it from A's source editor, make A independent, change its new path, then delete A and undo/redo. Attempt to delete B's still-referenced source.

Hidden copies suppress expected live edits. Copying the singleton creates the wrong authority. Deleting a shared path damages the survivor. Failed creation should not publish provisional construction.

**Design regression.** Direct sharing changes the scope of subsequent edits and is easy to break through old conversion callers.

**Basis · supported.** The archived authoring project has 133 membrane-sourced tissues with populated owners and empty transform parents. Dependencies, ownership and parenting must be tested separately, including when a shared junction is copied and the single guide is referenced.

**Affected behaviors** · Create from selection, source navigation, branch/junction identity, remaining consumers, history

**Review ownership** · Application graph and QA　 **Evidence** · [E-011](#e-011), [E-024](#e-024), [E-002](#e-002), [E-025](#e-025), [E-026](#e-026), [E-077](#e-077)　 **Dependencies** · [D-013](#d-013)

<a id="q-016"></a>

### Q-016 · A shared source becomes ineligible

**What happens to dependent VCPs if a shared guided source is edited into an ordinary or partly off-guide construction?**

Create a VCP from a guided surface. Switch one of its constituent curves to Bézier, add an off-guide branch via an existing drawing tool, or replace a row with an ordinary curve through the API. Another non-tissue surface still uses that shared row.

A VCP may stay marked valid with a partially free base. Rejecting generic edits globally would unnecessarily block independent construction.

**Blocking decision.** Valid-at-creation alone cannot enforce the new model for a live shared construction.

**Basis · supported.** Existing APIs and GUI can create or modify ordinary engine/branches. GUIDED labels on a parent cannot identify the eligibility of every consumed part or a true patch interior.

**Options to consider**

- Refuse an incompatible change while guided dependents use the source and name the affected objects.
- Allow the ordinary edit, retain accepted tissue with explicit invalid status, and expose a repair, retarget or independent-copy action.

**Affected behaviors** · Source mutation, retarget, engine switching, UI/CLI validation, shared graph and undo

**Review ownership** · Product and application authoring　 **Evidence** · [E-011](#e-011), [E-024](#e-024), [E-002](#e-002), [E-010](#e-010), [E-026](#e-026)　 **Dependencies** · [D-013](#d-013), [D-012](#d-012)

<a id="q-017"></a>

### Q-017 · VCP creation across entry points

**Verify creation, presets, retarget and command fixtures enforce the same guided eligibility and leave no partial objects after a rejected operation.**

Through desktop and named commands, try an eligible guide-based construction, an ordinary curve with identical coordinates, a mixed-rail surface, an off-guide copy, and a raw mesh. Check returned IDs, undo history, retained outputs and pending jobs.

A UI-only restriction could leave scripts able to create arbitrary or half-published tissues.

**Design regression.** The source restriction concerns every producer and cannot be enforced by the new UI alone.

**Basis · supported.** The current create path automatically converts ordinary construction and can return a different result shape. Shared validation must distinguish an accepted guided definition from coincident samples. Existing Manual or pending sources need an explicit status policy.

**Affected behaviors** · authoring/API response, object ownership, construction conversion, headless commands, retarget, mesh input versus evaluated mesh

**Review ownership** · Authoring engineering and QA　 **Evidence** · [E-011](#e-011), [E-024](#e-024), [E-008](#e-008), [E-048](#e-048), [E-009](#e-009), [E-026](#e-026)　 **Dependencies** · [D-013](#d-013), [D-004](#d-004)

<a id="q-018"></a>

### Q-018 · Evaluated and reference meshes

**Keep generated VCP triangles and imported comparison meshes usable while refusing a raw mesh as an authored VCP source.**

Import an external oblique scan as ORIGINAL or TRANSFERRED, overlay a new guided VCP, then attempt Create Tissue or retarget with the reference mesh. Save and reopen to compare valid accepted triangles and historical evidence.

A file-wide mesh ban destroys established comparison workflows. A generic mesh-as-guide patch shortcut restores the arbitrary off-envelope problem.

**Design regression.** Mesh geometry has both an explicitly valid non-authoring use and a newly prohibited authoring use.

**Basis · supported.** Reconstruction accepts mesh-only ORIGINAL and TRANSFERRED stages. The three-domain requirement constrains the authored base. Accepted output can still use triangles and may be retained for comparison.

**Affected behaviors** · Reconstruction/inspection evidence, mesh import, normal creation and retarget, evaluated mesh persistence

**Review ownership** · Reconstruction and file QA　 **Evidence** · [E-011](#e-011), [E-040](#e-040), [E-072](#e-072), [E-009](#e-009)　 **Dependencies** · [D-004](#d-004), [D-032](#d-032)

<a id="q-019"></a>

### Q-019 · Generic ROUTED curves

**What can users do with a standalone ROUTED construction after deprecation, including creating, opening, editing, copying and evaluating it?**

Open the existing generic curve-only automatic-routing fixture. Duplicate it, change routing settings, bind it into an ordinary SCP construction and try to make it a VCP. Try the same through CLI and desktop engine picker.

Removing decoding breaks standalone inputs. Keeping an unconstrained create/promote path for tissue bypasses the new source contract.

**Design decision.** A published CLI recipe directly contradicts the assumption that only Fiber authoring uses ROUTED.

**Basis · supported.** The public automatic-routing example creates an ordinary ROUTED curve. In the archived full assembly, all 417 Fibers are POLYLINE. Testing for the ROUTED engine cannot reliably identify legacy VCPs.

**Options to consider**

- Permit independent ROUTED read/edit/evaluate with deprecation feedback while removing it from new guided-VCP authoring.
- Retain read/evaluation for independent curves with restricted creation/editing under an explicit policy.

**Affected behaviors** · legacy independent curves, engine picker, named commands, tissue eligibility, ROUTED diagnostics

**Review ownership** · Product and construction engineering　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-078](#e-078), [E-002](#e-002), [E-079](#e-079), [E-077](#e-077)　 **Dependencies** · [D-012](#d-012), [D-005](#d-005)

<a id="q-020"></a>

### Q-020 · Attached construction outside VCPs

**Which standalone Anchor, Fiber, Membrane and Quick Fiber operations still serve non-VCP consumers, and what replaces any retired entry point?**

Use an attached Fiber as an ordinary construction input or topology guide, then invoke Quick Fiber from the desktop or a script in a document without tissues.

Retiring every attached construction operation can break a supported independent consumer. Keeping a conversion to tissue can reintroduce arbitrary VCP sources.

**Design decision.** Existing independent construction consumers need a documented replacement or retained operation if their attached subclasses are retired.

**Basis · supported.** Quick Fiber currently captures surface clicks and creates a ROUTED Fiber. Existing construction and topology use Fibers directly. The requested removal of the distinction for VCP authoring does not alone specify those non-VCP workflows.

**Options to consider**

- Retain explicit construction-only capabilities with independent consumers.
- Retire or replace the affected commands and define the alternative operations for supported construction and topology workflows.

**Affected behaviors** · Non-VCP attached construction, Quick Fiber, Generic surface and SCP consumers, Topology guides, Public authoring operations

**Review ownership** · Product and construction authoring　 **Evidence** · [E-011](#e-011), [E-024](#e-024), [E-002](#e-002), [E-080](#e-080), [E-079](#e-079)　 **Dependencies** · [D-013](#d-013), [D-012](#d-012), [D-026](#d-026)

<a id="q-021"></a>

### Q-021 · Focused workspaces and picking

**How can an author pick the intended guide sheet in a focused workspace and see which project-wide edits affect other workspaces?**

With only the pelvis in the workspace, an artist starts on the pelvis but the nearest front surface is a hidden arm, Final skin or displaced layered tissue. Another workspace relies on the same guide yet should not acquire edit rights to unrelated anatomy.

An invisible or wrong-sheet selection can look like a valid guide point. Treating the singleton as a shared owner may expose the entire scene in a focused workspace or hide necessary guide context.

**Design decision.** A first-class guide shared by everything is neither a normal anatomical workspace member nor automatically editable everywhere.

**Basis · supported.** Workspace rules follow anatomy/associations and hide/pick state. Existing tools provide bone/plane/image choices. These do not settle guide picking or global controls.

**Options to consider**

- Define guide visibility and hit selection under occlusion independently from editable workspace membership.
- Make project-level guide edits explicit while allowing local tissue authoring against the shared surface.

**Affected behaviors** · Outliner/navigation, draw/pick filter, guide visibility, focus/lock state, direct API hit identity

**Review ownership** · Desktop UX and product　 **Evidence** · [E-012](#e-012), [E-002](#e-002), [E-027](#e-027), [E-081](#e-081), [E-029](#e-029)　 **Dependencies** · [D-014](#d-014), [D-015](#d-015)

<a id="q-022"></a>

### Q-022 · Inspection and retained evidence

**Verify desktop, headless inspection and saved evidence report the same target, stage, side and guide revision for a picked footprint.**

Leave an old outer skin visible in front of the guide. Pick on the pelvis. Inspect the same ray via API, save a snapshot of the full footprint, rebuild the guide so the hit face disappears and reopen. Compare old retained path/footprint to new authored geometry.

A nearest visible surface can record an SCP or outer skin hit as a guide point, and a retained inspection may be relabeled current after remesh.

**Design regression.** The user's conformity goal depends on identifying the correct surface before building a tissue.

**Basis · inferred.** Inspection currently separates envelope, topology and Final and retains accepted geometry with its own provenance. A current guide and a retained path from a prior guide can overlap visually.

**Affected behaviors** · pick filtering, guide visibility, headless inspection, snapshot retention, stale read handling

**Review ownership** · Desktop engineering and QA　 **Evidence** · [E-012](#e-012), [E-028](#e-028), [E-029](#e-029), [E-030](#e-030)　 **Dependencies** · [D-015](#d-015)

<a id="q-023"></a>

### Q-023 · Shortcuts and formula writers

**Which guided properties can formulas and shortcuts drive, and what happens to an existing XYZ writer when ordinary knots become guide landmarks?**

An existing generic curve has a driver writing one knot's X component. Make the curve guided, drag that landmark, advance its driver and move the underlying SCP with a different shortcut. A shortcut fit samples this sequence out of view.

Two writers can disagree about the same material point. Silently snapping arbitrary XYZ or deleting the formula changes authored control and may cause a fit to jump sheets.

**Design decision.** Drivers provide a headless write path that can bypass viewport snapping or overwrite material intent.

**Basis · supported.** The catalog exposes Curve.points and Point.position numerically, while guards enforce a single enabled formula per component. The new authoring coordinate type and admissible degrees of freedom are open.

**Options to consider**

- Expose writable material coordinates with meaningful identities and read-only evaluated world positions.
- Allow qualified on-guide writes with explicit rejection or review of incompatible drivers during an engine switch.

**Affected behaviors** · Property discovery and read-only axes, formula attachment, transform tools, shortcut sampling and undo

**Review ownership** · Controls and authoring architecture　 **Evidence** · [E-002](#e-002), [E-031](#e-031), [E-032](#e-032), [E-023](#e-023)　 **Dependencies** · [D-016](#d-016), [D-012](#d-012)

<a id="q-024"></a>

### Q-024 · Paint, fields, crop and review regions

**Verify reversal, retargeting and guide reattachment preserve compatible authored fields and reject a stale stroke or mismatched anatomical region.**

Paint an asymmetric weight near one end of a guided curve and add a constrained/cropped region on a patch. Retarget or reverse the curve with the same resolution and closure, or reselect an equal-layout patch on the opposite side. Commit a previously prepared stroke. Undo and reopen.

Count/closure or connectivity equality can accept values on a different anatomical site. Automatic reset loses authored material or allows an old paint stroke onto the replacement.

**Design regression.** Silent changes to material fields can change anatomy while topology checks and counts still pass.

**Basis · supported.** Point fields can share one signature. Curve fields can share sample count and closure. Equal connectivity and material axes also fail to prove anatomical identity on a replacement surface. Check reviewed losses, old evidence and undo.

**Affected behaviors** · source replacement, field domains, crop and constraint masks, stack regions, paint previews

**Review ownership** · Tissue engineering and QA　 **Evidence** · [E-040](#e-040), [E-039](#e-039), [E-075](#e-075), [E-076](#e-076), [E-033](#e-033), [E-034](#e-034), [E-035](#e-035), [E-036](#e-036)　 **Dependencies** · [D-017](#d-017)

<a id="q-025"></a>

### Q-025 · Target roles and tissue constraints

**Verify explicit Base, Final and SCP targets survive eligible retargeting, with reviewed failure for a role the replacement source can no longer supply.**

Attach an external construction or regional constraint to a tissue's accepted Base and another to its Final. Retarget that tissue to a guided path. Inspect losses and undo. If constraints may still target SCPs, change their target without changing the guided base.

A global removal of anatomical links could erase still-valid target constraints. Substituting Final for a missing Base changes physical meaning and can pass while producing the wrong shape.

**Design regression.** Decoupling source attachment must preserve still-supported dependent relationships.

**Basis · supported.** Source binding and target constraints have different dependencies. Some downstream consumers need an accepted tissue Base, others its Final. Existing role tests prohibit silently rebinding Base consumers to Final.

**Affected behaviors** · Base/Final capability, target-relative regions, field losses, retarget options and approval, dependency cycles

**Review ownership** · Tissue authoring and QA　 **Evidence** · [E-015](#e-015), [E-082](#e-082), [E-039](#e-039), [E-037](#e-037), [E-038](#e-038), [E-034](#e-034)　 **Dependencies** · [D-018](#d-018), [D-017](#d-017)

## Variants, skeleton replacement and cross-project authoring

<a id="q-026"></a>

### Q-026 · Variants, checkpoints and promotion

**Which guide revision does a reconstruction variant use, and how are a changed skeleton and an edited variant reconciled on promotion?**

Fork a checkpoint containing the oblique, edit the accepted pelvis, return to the inactive variant and refresh supports. Separately fork a variant that includes pelvis and muscle, change the bone, and promote after another accepted guide edit.

Reading the live guide mutates the meaning of pinned work. Treating each checkpoint as an editable project singleton can leak global configuration or stale results on promotion.

**Blocking decision.** Project-level singleton and isolated alternatives imply different ownership for guide identity and geometry.

**Basis · supported.** Existing variant isolation, immutable checkpoints, manual refresh and explicit promotion are confirmed, but a guide spanning chosen anatomy and external support is new.

**Options to consider**

- Pin the accepted guide for tissue-only variants and refresh deliberately.
- When a variant edits guide inputs, evaluate a private candidate generation and reconcile its material on promotion, or explicitly limit that operation.

**Affected behaviors** · Variant support pinning, refresh, current vs historical comparison, changed-dependent review, one promotion undo

**Review ownership** · Reconstruction product and architecture　 **Evidence** · [E-012](#e-012), [E-040](#e-040), [E-041](#e-041), [E-050](#e-050), [E-042](#e-042)　 **Dependencies** · [D-019](#d-019)

<a id="q-027"></a>

### Q-027 · Whole-skeleton replacement

**What guide and tissue results can Update Skeleton use for preview and publish on Apply when replacement bones invalidate landmarks?**

Replace pelvis geometry during a whole-skeleton update while the oblique is Manual. The old guide material is ambiguous on the new skeleton and the prior Final skin is displayed. Inspect Before/After, cancel once and then apply a reviewed candidate.

Reusing the old guide yields a false successful review. Rebuilding all Draft/Final skin with Apply would violate the current qualified integration contract.

**Blocking decision.** Current skeleton update promises both dependent assessment and an explicit no-Draft-regeneration boundary.

**Basis · supported.** The replacement contract assesses all affected destination definitions, including Manual tissues, and leaves Draft, topology and fits to later regeneration. A first-class guide upstream of the reviewed tissues affects what can be proved before Apply.

**Options to consider**

- Evaluate an isolated candidate guide, report affected dependents and publish only the agreed results in one undoable Apply.
- Keep the guide unresolved until a separate explicit rebuild and show which dependent reviews cannot yet establish success.

**Affected behaviors** · Skeleton Update assessment, dependent failures, Manual modes, skin impact, undo

**Review ownership** · Skeleton update product and architecture　 **Evidence** · [E-012](#e-012), [E-043](#e-043), [E-075](#e-075), [E-044](#e-044)　 **Dependencies** · [D-020](#d-020), [D-024](#d-024)

<a id="q-028"></a>

### Q-028 · Cross-project guided import

**How does a selected tissue acquire a valid footprint on the destination project's different or unevaluated guide?**

Import one oblique and its branched, shared construction into a destination whose pelvis was rotated or remeshed. Repeat into a document with no evaluated guide.

Source IDs or faces cannot silently map to another project. Copying the singleton can introduce two guides or drag the whole source skeleton into a selective import.

**Blocking decision.** The source singleton cannot simply be copied into a populated destination.

**Basis · supported.** Existing selective assembly preserves source sharing and leaves destination global state authoritative. Exercise importing a single muscle, a multi-bone patch and a detached snapshot after removal of the source package.

**Options to consider**

- Rebind only when the destination can verify the material match.
- Allow an explicitly unresolved import with source evidence and a reviewed destination-side repair.

**Affected behaviors** · Assembly dependency closure, typed remap, world placement, unresolved reference repair, repeat import

**Review ownership** · Assembly product and application　 **Evidence** · [E-011](#e-011), [E-012](#e-012), [E-045](#e-045), [E-046](#e-046), [E-083](#e-083), [E-047](#e-047)　 **Dependencies** · [D-021](#d-021), [D-006](#d-006)

<a id="q-029"></a>

### Q-029 · Finding tissues associated with a bone

**What replaces Include attached tissues and bone-focused discovery after VCPs lose SCP source bindings?**

Select the pelvis subtree for assembly and enable Include attached tissues. An oblique covers both ribs and ilium and a second muscle shares part of the same guide. Neither has an SCP binding. Then open the pelvis-only workspace.

A traversal through the singleton includes almost the whole body, while legacy attachment traversal returns nothing. Geometric proximity alone could include muscles the author never intended.

**Design decision.** A bone selection no longer implies a set of attached muscles.

**Basis · supported.** Optional expansion follows support chains, while required construction is copied by references. Neither empty transform parents nor the document-wide guide identifies the relevant muscles. A patch may span both ilium and ribs.

**Options to consider**

- Use explicit non-binding anatomy associations/collections to select related VCPs without affecting geometry
- Retire or relabel the optional expansion and require direct tissue selection, preserving named workspace membership

**Affected behaviors** · Assembly inventory/scope, workspace association, following sources vs anatomical membership

**Review ownership** · Product and assembly　 **Evidence** · [E-011](#e-011), [E-002](#e-002), [E-045](#e-045), [E-046](#e-046), [E-027](#e-027), [E-077](#e-077)　 **Dependencies** · [D-021](#d-021), [D-014](#d-014)

## File cutover, recovery and background work

<a id="q-030"></a>

### Q-030 · Unsupported VCP rejection

**Verify all whole-document readers reject an unsupported VCP before replacing the open session, including a VCP found only in a stored reconstruction scene.**

Put an old VCP last in a mixed package, then only inside a retained scene. Try Open, CLI open, recovery restore and whole-document inspection from a dirty session. Check the diagnostic, prior session and absence of partial records. Also try a supported VCP-free file with ordinary ROUTED construction.

A discriminator based on transform parent, engine or triangle presence can miss real legacy tissues or reject independent constructions. The archived example has no nonempty tissue parents and all its Fibers use POLYLINE.

**Design regression.** The unsupported-VCP rule applies wherever a project is decoded, including embedded project scenes.

**Basis · supported.** The current decoder reconstructs missing stage and material fields. A test must distinguish an explicitly supported guided record from an old tissue before legacy defaults make it appear valid. Use a known legacy package, mixed top-level data, a stored scene, recovery and a dirty session.

**Affected behaviors** · format discriminator, open and import, resource allocation, recovery, variant baseline, transactional adoption

**Review ownership** · Persistence engineering and QA　 **Evidence** · [E-011](#e-011), [E-048](#e-048), [E-049](#e-049), [E-051](#e-051), [E-050](#e-050), [E-052](#e-052), [E-054](#e-054), [E-077](#e-077)　 **Dependencies** · [D-022](#d-022)

<a id="q-031"></a>

### Q-031 · Using an independent skeleton from a mixed archive

**Must selective skeleton or reference-stage import fail at the same whole-package boundary as Open, or is a separate read-only, VCP-free extraction operation in scope?**

A legacy project contains valid bones and old tissue. Ordinary Open fails as requested. An author then tries Update Skeleton from Project or requests a reference stage that depends only on a supported bone.

The decision determines whether valid bones in a mixed archive are accessible through these tools. It does not change the unsupported VCP rule.

**Design decision.** Returning the explicit unsupported-VCP error is a coherent default. A separately supported extraction workflow changes the scope of assembly and skeleton update.

**Basis · supported.** Today both operations inspect the document before selecting records. No path may instantiate, accept, skip silently, or convert an old VCP. The observable question is whether an operation that never reads or depends on those records should exist.

**Options to consider**

- Keep whole-document inspection and report the unsupported VCP for mixed archives at these entry points.
- Specify a separately scoped extraction of independently verifiable supported records with clear exclusions and no legacy VCP decode.

**Affected behaviors** · Selective assembly inspection, Update Skeleton from Project, Project reference-stage import, VCP-free data boundaries

**Review ownership** · Product and file format　 **Evidence** · [E-011](#e-011), [E-045](#e-045), [E-043](#e-043), [E-051](#e-051), [E-072](#e-072), [E-050](#e-050), [E-052](#e-052), [E-077](#e-077)　 **Dependencies** · [D-022](#d-022), [D-021](#d-021), [D-032](#d-032)

<a id="q-032"></a>

### Q-032 · Save, recovery and resource ownership

**Round-trip the guide, authored material references and accepted outputs through both file formats, recovery, Save As and undo/redo after deleting worker temporaries.**

Save a project containing one accepted guide, a pending VCP, an accepted outer skin and transient/durable displacement work to both file extensions. Close/delete the worker folder, reopen each, then restore an ordinary recovery file and compare references.

Normal save strips all checkpoints. Treating the only authorable guide or material map as a checkpoint can produce unbound constructions on recovery.

**Design regression.** The new authored entity must survive common project formats and recovery independently of optional resume data.

**Basis · supported.** Ordinary saves and recovery omit resumable checkpoints. Extended saves retain eligible durable checkpoints. The source or equivalent durable state needed to rebuild an authorable guide must survive both paths, including stored variants.

**Affected behaviors** · normal/extended storage, autosave, accepted versus pending state, resource pruning, history

**Review ownership** · Persistence and evaluation engineering　 **Evidence** · [E-001](#e-001), [E-056](#e-056), [E-055](#e-055), [E-053](#e-053), [E-052](#e-052), [E-054](#e-054), [E-030](#e-030)　 **Dependencies** · [D-023](#d-023), [D-022](#d-022)

<a id="q-033"></a>

### Q-033 · Jobs, partial failure and undo

**Verify a stale, cancelled or partly successful job cannot publish mixed guide, tissue and skin generations or overwrite a later accepted result.**

Start a G1 skin build, edit an SCP to queue G2, change the VCP footprint and undo while G1 finishes. Let the new guide succeed and downstream tissue fail. Retry, undo/redo and open another document before a late callback.

Late jobs can pair G1 material with G2 anatomy or publish source-project geometry into a different document. A partial checkpoint could be mistaken for authorable geometry.

**Design regression.** Existing contracts for accepted outputs and failed work must survive adding the guide stage.

**Basis · inferred.** Accepted state, pending edits and resumable checkpoints already have separate publication rules. Include Manual updates, a late completion after document switch, and downstream failure after a new guide succeeds.

**Affected behaviors** · job supersession, accepted guide versus pending skin, manual results, undo/redo, resource ownership

**Review ownership** · Evaluation engineering and QA　 **Evidence** · [E-001](#e-001), [E-056](#e-056), [E-057](#e-057), [E-058](#e-058)　 **Dependencies** · [D-024](#d-024)

<a id="q-034"></a>

### Q-034 · Incremental rebuild and resume

**Verify a changed side, footprint, order, normalization frame or worker version invalidates the affected checkpoint suffix, while an unchanged prefix remains reusable.**

Save an extended project after A and B. Change only A's material-side choice or collaborator patch identity while mesh coordinates still match, then resume. Contrast with appending C unchanged and with changing solver runtime or root frame.

An obsolete prefix can skip the only computation intended to change. Including all VCPs in the guide key instead would rebuild independent skeletal work on every edit.

**Design regression.** A warm build can succeed with stale material while a cold build is correct.

**Basis · supported.** Ordered recipe rows, physical buffers and runtime identity already participate in resume. A semantic change on the same triangles can change the intended result. Confirm a warm replay agrees with a cold rebuild.

**Affected behaviors** · checkpoint identity, warm/cold build parity, resume after failure, undo retained resources

**Review ownership** · Runtime engineering and QA　 **Evidence** · [E-056](#e-056), [E-055](#e-055), [E-053](#e-053), [E-059](#e-059), [E-069](#e-069)　 **Dependencies** · [D-025](#d-025), [D-024](#d-024)

## Downstream skin and adjacent product contracts

<a id="q-035"></a>

### Q-035 · Final topology loops, FLOW and charts

**Which constructions request closed loop topology or open FLOW guidance, and how are those roles distinguished from an ordinary VCP patch boundary?**

Draw two closed patch boundaries, one intended annular guide and one open FLOW line, with mirrored instances. Run each supported topology backend, change only an explicit role and inspect loops, warnings, flow and affected faces.

Class-based dispatch can drop every guide. Treating every closed guided curve as an annulus instead cuts holes for ordinary VCP boundaries. Irregular charts can silently lose FLOW.

**Design decision.** The physical skin may look plausible even when the final topology loses loop cuts and FLOW guidance.

**Basis · supported.** Closed accepted Fibers feed a loop path. QuadWild can use explicit open FLOW Fibers and regular material charts from tissues. Enabling every closed boundary would introduce unintended loops. Removing Fiber tests would drop current guidance.

**Options to consider**

- Give construction an explicit topology role independent of tissue eligibility, with backend-specific capability feedback.
- Specify defaults and overrides that distinguish an annular guide, an open FLOW direction and an ordinary footprint boundary.

**Affected behaviors** · topology guide selection, annular cuts, QUADWILD FLOW, material charts, mirrored instances

**Review ownership** · Product and topology engineering　 **Evidence** · [E-004](#e-004), [E-060](#e-060), [E-055](#e-055), [E-061](#e-061), [E-062](#e-062)　 **Dependencies** · [D-026](#d-026)

<a id="q-036"></a>

### Q-036 · Final deformation, shortcut fitting and export

**Verify guide edits choose the correct Final deformation or reference rebuild, and both export policies and shortcut fitting use the intended accepted Final stage.**

Move an SCP without changing correspondence, then change contributor scope or guide material topology. Compare fixed-vertex deformation, fit training and playback, accepted export and isolated updated export. Cancel an update while an existing output file is present.

A stale reference trains against inconsistent vertex identities or exports an old shell as updated. A failed isolated rebuild could replace a valid destination.

**Design regression.** A shape-only guide edit can invalidate a trained reference or exported skin without changing displayed topology.

**Basis · supported.** Current fitting samples fixed quads, deformation checks topology/retained support, export captures an immutable document and replaces atomically. Include failed rebind and pose-only paths and inspect accepted generation provenance.

**Affected behaviors** · final deformation, shortcut fitting, rebuild reason, updated export, accepted export

**Review ownership** · Skin engineering and QA　 **Evidence** · [E-055](#e-055), [E-063](#e-063), [E-064](#e-064), [E-065](#e-065), [E-066](#e-066), [E-058](#e-058)　 **Dependencies** · [D-027](#d-027), [D-024](#d-024)

<a id="q-037"></a>

### Q-037 · Muscle Paint product contract

**How will Muscle Paint handle free depth over gaps, multiple attachment strips and generated branches when the intended VCP must follow the guide?**

A painter draws a two-headed muscle between separated bones, adjusts the unsupported span's depth and assigns endpoint strips to several SCPs. Generate creates ordinary attached Fibers and a Membrane according to its confirmed specification. New Create VCP requires a guided footprint.

A future author could generate valid paint output that the VCP workflow cannot consume, or lose the deliberately chosen depth when trying to use it.

**Design decision.** An existing confirmed design promises outputs that can be ineligible for the reworked tissue model. Its own release contract needs a decision before delivering that workflow.

**Basis · supported.** The Muscle Paint specification is confirmed and explicitly unimplemented (now postponed). It generates editable attached construction and does not automatically create a tissue. The conflict affects the handoff from painting to tissue creation.

**Options to consider**

- Redefine eligible painting as guide-native coverage and direction authoring.
- Keep free-depth paintings as construction or reference outputs and explicitly define which additional guided operation is needed.
- Defer affected painting capabilities and update the confirmed specification.

**Affected behaviors** · Upcoming Muscle Paint generation/update, free depth gestures, attachment strips and branches, output identity

**Review ownership** · Product and Muscle Paint owner　 **Evidence** · [E-011](#e-011), [E-067](#e-067), [E-010](#e-010)　 **Dependencies** · [D-028](#d-028)

<a id="q-038"></a>

### Q-038 · Intersections after inflation

**How should outer skin report or handle an otherwise valid guided tissue that penetrates another region after inflation?**

Draw a valid oblique footprint around a concavity, inflate its two sides until the tissue crosses itself or an adjacent arm, then build skin. A separate confirmed placement/inspection still reads the underlying tissue Final.

Promising success for every conforming base repeats the original failure assumption. Rejecting the accepted editable tissue would change an explicit intersection policy. Continuing outer skin without a diagnostic hides failure.

**Design decision.** Guide conformity at the base gives no bound on intersections after inflation. Skin needs a defined outcome while the accepted tissue remains available.

**Basis · supported.** The implemented tissue contract explicitly allows intrinsic self-intersection. A conforming base still permits an inflated surface to cross itself, neighbouring tissue or a nearby arm. The outer skin needs a bounded result or a diagnostic for that input.

**Options to consider**

- Fail the skin stage with an identified cause and preserve the accepted tissue and previous skin.
- Define a qualified range and diagnostics for handling such intersections during skin construction.

**Affected behaviors** · Intrinsic tissue result, exterior queries, displacement-stage admission, Issues and continued authoring

**Review ownership** · Product and skin simulation　 **Evidence** · [E-012](#e-012), [E-003](#e-003), [E-015](#e-015), [E-019](#e-019)　 **Dependencies** · [D-033](#d-033), [D-008](#d-008)

## Anatomical, performance and release qualification

<a id="q-039"></a>

### Q-039 · Bilateral anatomical acceptance

**Can a newly authored external oblique move the intended pelvic skin on both sides while preserving clearance and the arm passage after remesh and overlap?**

Author a new oblique over the ilium from a skeleton-only fixture. Record its route and full guide footprint, then build once, remesh the pelvis, add an overlapping muscle and repeat for the mirror. Inspect the skin material moved and nearby unclaimed sheets.

Zero crossings or a favorable view can coexist with displacement of the wrong sheet. The historical stage 10 mirror showed 600 multiple hits and 547 misses despite zero source crossings and zero self-intersections.

**Design investigation.** The feature is motivated by a specific wrong-skin failure that can coexist with good global mesh statistics.

**Basis · supported.** At historical stage 11, all 1,147 pelvic probes on each side saw one layer, and all 341 source and 350 mirror arm probes remained open. Minimum clearances were also recorded. Repeat comparable sections and probes, trace the full footprint and obtain anatomical review for the newly authored case.

**Affected behaviors** · Footprint tracing, Pelvic layer count, Arm passage and clearance, Bilateral sections, Anatomical review

**Review ownership** · Anatomical review and geometry QA　 **Evidence** · [E-012](#e-012), [E-071](#e-071), [E-019](#e-019), [E-077](#e-077), [E-084](#e-084)　 **Dependencies** · [D-031](#d-031), [D-009](#d-009), [D-008](#d-008)

<a id="q-040"></a>

### Q-040 · Interactive and full-project cost

**What are cold and warm costs for a landmark edit, guide rebuild, one displaced muscle and a full-body build on target hardware?**

Measure picking and dragging a landmark, committing one route, rebuilding after a pelvis edit, and appending versus editing an early muscle. Record wall time, peak memory and the number of recomputed stages on a small case and a representative full assembly.

An accurate guide can still make each drag rebuild an entire skeleton or hundreds of spatial tissue stages. Old oblique stage timings do not measure guide authoring latency.

**Design investigation.** Interactive cost and large-project replay affect qualification. The future guide needs a representative instrumented fixture before a budget can be justified.

**Basis · supported.** The archived fixture contains 133 defined tissues and its retained worker recipe has 265 tissue rows. The requirement sets no hardware, frame-time or rebuild budget. Agree tolerances from measurements and author experience.

**Affected behaviors** · Landmark interaction, Guide and route rebuild cost, Cold and warm replay, Peak memory, Full-assembly throughput

**Review ownership** · Performance engineering and product　 **Evidence** · [E-012](#e-012), [E-071](#e-071), [E-013](#e-013), [E-059](#e-059), [E-077](#e-077), [E-084](#e-084)　 **Dependencies** · [D-031](#d-031), [D-025](#d-025)

<a id="q-041"></a>

### Q-041 · Public authoring fixtures and producers

**Which bundled scripts, reconstruction producers and representative fixtures can produce fresh guided VCPs through supported public operations?**

Run the existing tissue creation example, which uses attached sources, then attempt its external-oblique and full-body equivalents with public guided point, curve and surface operations. Record independently editable inputs and expected outputs for branching and overlap.

Relying on the old assembly for editable acceptance would immediately exercise the intentional format rejection. External comparison meshes and prior output may still provide anatomical references.

**Design investigation.** Intentional format rejection makes old fixtures unusable as new editable fixtures, and a package can appear healthy while shipping broken authoring examples.

**Basis · supported.** One archived schema-9 file contains 133 native tissues, 133 membrane sources, 417 POLYLINE Fibers, 8 ordinary curves and 33 SCP records. Every tissue has owners and an empty transform parent. This is a concrete affected fixture. Its derived recipe's 265 tissue rows are spatial work items, and the external producer inventory remains open.

**Affected behaviors** · Public command sequences, examples, acceptance projects and comparison baselines, externally stored reconstruction families

**Review ownership** · Release engineering and reconstruction　 **Evidence** · [E-011](#e-011), [E-040](#e-040), [E-085](#e-085), [E-068](#e-068), [E-079](#e-079), [E-026](#e-026), [E-077](#e-077), [E-084](#e-084)　 **Dependencies** · [D-029](#d-029), [D-032](#d-032)

<a id="q-042"></a>

### Q-042 · Portable release and worker compatibility

**Can the packaged desktop and CLI author and reopen a new guided file and execute the correct native worker protocol on a clean installation?**

Build with a configured development worker that accepts the new inputs, then run the identical portable CLI/desktop scenario without a source checkout. Exercise an old or incomplete worker, canceled work, and opening a legacy tissue file.

A source checkout can pass using its configured worker while a portable build fails or still projects by the old buffer contract.

**Design investigation.** Changing just the editor can leave a clean installation unable to consume the new authoring output.

**Basis · supported.** The release source archive matches nine inspected APP Python modules after line-ending normalization. This narrows the source baseline. It does not verify packaged binaries, runtime payloads or the separately staged native algorithm. Inspect the bundle manifest and use a newly authored fixture against the actual packaged worker.

**Affected behaviors** · packaged runtime discovery, serialization ABI/protocol, CLI and GUI parity, error handling, release fixtures

**Review ownership** · Release and native engineering　 **Evidence** · [E-017](#e-017), [E-071](#e-071), [E-059](#e-059), [E-069](#e-069), [E-070](#e-070)　 **Dependencies** · [D-030](#d-030), [D-008](#d-008), [D-022](#d-022)

## Settled constraints

- The user requests one first-class Guiding Surface per document, alongside SCPs, VCPs and constructions. The name is provisional. ([E-011](#e-011), [E-012](#e-012))
- The user requests direct guided construction as the VCP source, without an SCP attachment or conversion to Anchor, Fiber or Membrane as a creation prerequisite. ([E-011](#e-011))
- The user requires curve-based VCPs to use geodesics of the SCP envelope. Deprecate ROUTED and retain its implementation. GUIDED and GEODESING are working names. ([E-011](#e-011))
- The three authored domains are point, curve and surface. An independently imported mesh is ineligible as an authored VCP source. ([E-011](#e-011))
- Reject an unsupported legacy VCP explicitly. No VCP migration, silent dropping or backward-compatible VCP reader. The exact message and record discriminator are implementation details to verify. ([E-011](#e-011))
- Existing confirmed contracts allow construction-only documents, shared curve consumers and independent copies. Hierarchy, anatomical attachment and source reference have distinct meanings. ([E-002](#e-002), [E-024](#e-024))
- Existing mirror policy requires exact read-only reflection and suppresses redundant instances of complete symmetric constructions. Any new behavior on an asymmetric guide must address that contract explicitly. ([E-021](#e-021))
- The confirmed tissue policy permits intrinsic self-intersection and distinguishes Base, Final, target constraints and tissue stacking. A change to a downstream skin rule requires its own decision. ([E-015](#e-015), [E-039](#e-039), [E-037](#e-037), [E-038](#e-038))
- The confirmed assembly and reconstruction contracts preserve source ownership and reviewed dependencies. Variants pin supports. Whole-skeleton Apply reviews dependent failures and leaves later skin regeneration outside the transaction. ([E-045](#e-045), [E-040](#e-040), [E-043](#e-043))
- Existing skin behavior distinguishes accepted output, failed or pending work, ordinary recovery and optional durable resume data. Current Final deformation and fitting depend on verified topology. ([E-056](#e-056), [E-055](#e-055), [E-053](#e-053), [E-064](#e-064))

## Coverage

### Inspected

- Current requirement, earlier proposal, implemented 0.2.0/0.2.2/0.3.5 and 0.4.2 product contracts, confirmed future Muscle Paint design, source snapshots, public command fixtures and the two geodesic algorithm references.
- Guide lifecycle and construction cycles, middle-of-face locations, intended route and interior, point and curve participation, surface charts, overlap, worker capture, mirror frames, ordinary transforms and material tracking.
- Source graph sharing, ownership, independent copy and undo, focused workspaces and picking, constraints, numeric writers, field painting and retarget review, assembly, whole-skeleton replacement, reconstruction variants and mesh-only comparisons.
- Full-document and stored-scene readers, recovery and extension-specific checkpoints, partial or stale jobs, scope invalidation, topology loops/FLOW, deformation, fit, export and runtime qualification.
- Read the schema-9 full-project manifest and its retained worker recipe. Recomputed the 133 authored tissues versus 265 tissue rows. Nine release-archive Python files match the APP checkout. Read source and mirror probes at stages 10 and 11 of the historical oblique case.

### Blind spots

- No implementation of the proposed guide, new-format editable fixture, live GUI, build, clean-install run or new numerical experiment was available in this refinement. Existing test definitions and recorded measurements were inspected.
- Relationships among material after guide regeneration, a displaced shell and an overlapping tissue remain unqualified. Robustness on disconnected surfaces, holes, branched patches and asymmetric anatomy needs a prototype.
- One archived project and nine source-module comparisons establish a bounded baseline. External user files, internal or third-party producers outside the named roots, and deployed worker binary equivalence remain unverified.
- Published specifications, the main working tree, the APP checkout, the release source archive and the separately staged AVBD experiment have different provenance. The abdominal experiment's earlier missing-Base result and current point-enclosure routing must be interpreted at their respective revisions.

### Remaining evidence

- Obtain product decisions for enclosure inputs, internal bulk, route/patch intent, invalidation and repair, remeshed material, overlap, mirrored participation, and the scope of standalone construction and selective interchange.
- Create fresh authoring fixtures and measure bilateral oblique quality, movement outside the selected footprint, latencies, peak memory, incremental replay and full-assembly throughput on identified hardware.
- Verify the chosen format discriminator across all readers and real packaged binaries, exercise the worker manifest/protocol, and inventory independently maintained producers and authorized user-held fixtures before qualification.

Source tracing reached the user-visible producers, readers, result stages and release boundary in the authorized roots. Remaining material questions require a product decision, representative new-format data or a runtime measurement. This review is bounded by the named sources and artifacts.

## Evidence index

| ID | Kind | What the source establishes | Location |
| --- | --- | --- | --- |
| <a id="e-001"></a>E-001 | code | One Skin record already belongs to the document. This is a starting point for lifecycle, not evidence of an existing authorable guiding surface. | [src/anthroforge/core/document.py · Document.skin](<E:/development/anthroforge/src/anthroforge/core/document.py>) |
| <a id="e-002"></a>E-002 | approved-spec | Construction-only documents are valid. Ordinary curves can use ROUTED independently of tissue. Consumers own path ranges, order and placement. Parenting, attachment, references and workspace membership have separate meanings. | [docs/specification_020.md · Objects and relationships, Curves and path engines, Curve consumers](<E:/development/anthroforge/docs/specification_020.md>) |
| <a id="e-003"></a>E-003 | code | APP AVBD classifies SCPs and point-based tissues as enclosure, surface-based tissue as displacement and curve-based tissue as unsupported. | [APP · src/anthroforge/core/skin_source_policy.py · PROFILES](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/skin_source_policy.py>) |
| <a id="e-004"></a>E-004 | code | Physical contributors are source or mirrored SCPs and tissues. Closed and FLOW-enabled Fibers are separate topology candidates. | [APP · src/anthroforge/core/skin_sources.py · contributors and guides](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/skin_sources.py>) |
| <a id="e-005"></a>E-005 | code | Enclosure uses SCP hierarchy and instances, with bulk before attachment-specific limbs. Surface displacement follows document object and instance order. Fill requires explicit compartment inputs. | [APP · src/anthroforge/application/skin_stage_policy.py · ordered_sources, tissue_sources and fill](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_stage_policy.py>) |
| <a id="e-006"></a>E-006 | code | SCP enclosure policies inherit down the anatomical hierarchy, including grouping bones. | [APP · src/anthroforge/core/skin_tree.py · preorder, override](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/skin_tree.py>) |
| <a id="e-007"></a>E-007 | code | Both SCP primitives and generic surfaces are live consumers of CurveUse records. | [APP · src/anthroforge/core/curve_consumption.py · uses; with_uses](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/curve_consumption.py>) |
| <a id="e-008"></a>E-008 | code | Current domain checks Anchor, Fiber and Membrane. Inflation modes additionally depend on source shape and loft closure. | [src/anthroforge/core/tissue_policy.py · domain](<E:/development/anthroforge/src/anthroforge/core/tissue_policy.py>) |
| <a id="e-009"></a>E-009 | code | Old base capture produces point/frame, accepted path plus relative transform, or transformed/refined material surface plus stable part identifiers; it dispatches on attached classes. | [APP · src/anthroforge/application/tissue_sources.py · capture](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_sources.py>) |
| <a id="e-010"></a>E-010 | code | Construction surfaces carry loft, patch or branch topology, orientation and closure, material stations and per-part definitions. | [APP · src/anthroforge/core/surfaces.py · Surface and SurfaceAlignment](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/surfaces.py>) |
| <a id="e-011"></a>E-011 | requirement | The author requests the entity, eligibility, dimensionality, and deprecation changes and explicitly rejects legacy VCPs. The error wording is an example. | input:requirement |
| <a id="e-012"></a>E-012 | documentation | Proposal for a stable document guide, waypoint routes, selected surface interiors and material correspondence after displacement. Its migration suggestion is superseded. | [docs/tasks/guiding-surface-vcps.md · Project model and Geometry contract](<E:/development/anthroforge/docs/tasks/guiding-surface-vcps.md>) |
| <a id="e-013"></a>E-013 | documentation | CGAL computes global surface shortest paths with triangle-face barycentric endpoints. Its query tree is rebuilt when the source point set changes. | https://doc.cgal.org/latest/Surface_mesh_shortest_path/index.html |
| <a id="e-014"></a>E-014 | documentation | Geometry Central straightens supplied paths/loops/networks on a manifold triangle mesh to locally shortest paths; input paths and pinned points affect how authors specify a route. | https://geometry-central.net/surface/algorithms/flip_geodesics/ |
| <a id="e-015"></a>E-015 | approved-spec | The implemented tissue contract defines source sharing, part/side and material capabilities, role-specific constraints and stacking. Intrinsic tissue self-intersections are allowed. Downstream consumers have their own rules. | [docs/specification_022.md · Release contract, Construction/inflation and Stacking](<E:/development/anthroforge/docs/specification_022.md>) |
| <a id="e-016"></a>E-016 | code | Native muscle evaluation expects one regular material grid per active part. Orientation, seams, settings and output labels depend on those grids. | [APP · native/src/tissue_parts.cpp · inflate_parts](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/native/src/tissue_parts.cpp>) |
| <a id="e-017"></a>E-017 | code | Displacement writes paired base and muscle triangles. Capture uses material correspondence or matching counts and connectivity and records spatial identity. | [APP · src/anthroforge/application/skin_avbd_capture.py · write_tissue and paired_base](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_avbd_capture.py>) |
| <a id="e-018"></a>E-018 | test | Tests assign point Final to enclosure, independently from the anchor bone's settings. Surface displacement requires Base correspondence. Point tissues cannot serve as root SCPs. | [APP · tests/test_skin_source_policy.py · test_point_source_uses_enclosure_without_inventing_a_base and test_surface_tissue_still_uses_displacement_and_requires_correspondence](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/tests/test_skin_source_policy.py>) |
| <a id="e-019"></a>E-019 | code | The staged AVBD worker projects base vertices to the current shell, derives seeds and a movement collar, and separately creates an initial collider from the final shape. | [build/application-boundaries/tools/experiments/avbd_envelope/vcp_geometry.hpp · project, mask and birth](<E:/development/anthroforge/build/application-boundaries/tools/experiments/avbd_envelope/vcp_geometry.hpp>) |
| <a id="e-020"></a>E-020 | code | Current stacking eligibility is based on accepted SURFACE material and stacking participation, separate from skin displacement and anatomical classifications. | [APP · src/anthroforge/application/tissue_stack_scene.py · participants](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_stack_scene.py>) |
| <a id="e-021"></a>E-021 | approved-spec | A mirror is read-only and reflects the source at every geometry stage even in asymmetric surroundings. A complete symmetric object suppresses a redundant instance. | [docs/specification_035.md · Release boundary and Complete symmetric constructions](<E:/development/anthroforge/docs/specification_035.md>) |
| <a id="e-022"></a>E-022 | code | Mirror normalization separates the source owner from its read-only spatial instance and composes reflected frames at consumption. | [APP · src/anthroforge/application/mirror_surfaces.py · frame](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/mirror_surfaces.py>) |
| <a id="e-023"></a>E-023 | code | A consumer owns the sampled range, direction, matrix, bind frame and shape-only versus shape-and-transform mode, capable of moving an otherwise guided path off the envelope. | [APP · src/anthroforge/core/curve_uses.py · CurveUse](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/curve_uses.py>) |
| <a id="e-024"></a>E-024 | documentation | Current authoring shares an attached source, converts ordinary inputs, and provides independent copy, edit and deletion workflows. | [docs/tissues_022.md · Select construction and create](<E:/development/anthroforge/docs/tissues_022.md>) |
| <a id="e-025"></a>E-025 | code | Independent source copying remaps construction IDs, material part identities, downstream region references and shortcuts. External support surfaces are shared. | [APP · src/anthroforge/application/tissue_independence.py · independent](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_independence.py>) |
| <a id="e-026"></a>E-026 | code | Desktop and headless creation share an operation which converts a generic construction automatically, returns a different result shape on that branch, inherits source owners and schedules evaluation. | [APP · src/anthroforge/application/tissue_operations.py · create](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_operations.py>) |
| <a id="e-027"></a>E-027 | code | Focused membership requires SCP/VCP. Construction association follows consumers/owners and old Fiber/Anchor bindings; presentation state can hide or disallow picking. | [APP · src/anthroforge/application/workspace_policy.py · members, validate_references, associations, object_anatomy, included](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/workspace_policy.py>) |
| <a id="e-028"></a>E-028 | documentation | Desktop and authoring operations share inspection of accepted stages with retained resources and validity checks. | [docs/architecture.md · Shared authoring inspection (0.4.3)](<E:/development/anthroforge/docs/architecture.md>) |
| <a id="e-029"></a>E-029 | code | Inspection enumerates SCPs, construction surfaces and tissues with accepted geometry, with skin resolved by a distinct stage adapter. | [APP · src/anthroforge/application/inspection_surfaces.py · targets](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/inspection_surfaces.py>) |
| <a id="e-030"></a>E-030 | code | Reading a retained path decodes the separately serialized authored curve and restores native samples and parameters. The retained asset can differ from current authored settings. | [APP · src/anthroforge/application/resource_storage.py · read_path](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/resource_storage.py>) |
| <a id="e-031"></a>E-031 | code | The numeric property catalogue exposes editable components for construction and a read-only eligibility check. | [APP · src/anthroforge/application/property_catalog.py · ROOTS and described](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/property_catalog.py>) |
| <a id="e-032"></a>E-032 | code | Current numerical writers and referenced component changes are guarded at the application boundary. | [APP · src/anthroforge/application/property_guards.py · validate_writers, require_changes and require_references](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/property_guards.py>) |
| <a id="e-033"></a>E-033 | code | The curve base-field signature is sample count and closure. Point uses a constant signature. Surface signature comes from connectivity and material axes. Validation rejects a signature or count mismatch. | [APP · src/anthroforge/application/tissue_fields.py · domain](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_fields.py>) |
| <a id="e-034"></a>E-034 | code | Assessment reconciles fields, crop, regions, material/stack relations and parts when replacing a tissue source. | [APP · src/anthroforge/application/tissue_retarget_evaluation.py · matching_base](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_retarget_evaluation.py>) |
| <a id="e-035"></a>E-035 | code | Tissue paint selects a stage, existing field and material mapping. Preview/commit depend on signatures and retained resources. | [APP · src/anthroforge/application/tissue_painting.py · signature](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_painting.py>) |
| <a id="e-036"></a>E-036 | code | A stroke must still match the prepared, current preview to commit. Stale/incomplete strokes fail without a commit. | [APP · src/anthroforge/application/painting_compatibility.py · commit](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/painting_compatibility.py>) |
| <a id="e-037"></a>E-037 | code | The tissue base depends on source output and pose, while intrinsic reads constraint targets and Final reads accepted stack provider outputs. | [APP · src/anthroforge/core/tissue_dependencies.py · source_inputs, constraint_inputs, tissue_edges, final_inputs](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/tissue_dependencies.py>) |
| <a id="e-038"></a>E-038 | code | Only SCP geometry and Tissue Final plus membrane-backed Tissue Base are target roles; per-instance and pose ports are explicit. | [APP · src/anthroforge/core/anatomical_surfaces.py · roles, reference, port](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/anatomical_surfaces.py>) |
| <a id="e-039"></a>E-039 | test | Tests preserve explicit target roles, retain compatible custom fields and review losses on source-family changes. | [APP · tests/test_tissue_retarget.py · test_unavailable_base_role_never_silently_changes_to_final and test_compatible_source_preserves_custom_material_field](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/tests/test_tissue_retarget.py>) |
| <a id="e-040"></a>E-040 | approved-spec | Reconstruction variants pin external supports, explicitly refresh and promote from checkpoints and retain immutable comparison stages. Unverified topology changes can invalidate review regions. | [docs/reconstruction_042.md · Product contract](<E:/development/anthroforge/docs/reconstruction_042.md>) |
| <a id="e-041"></a>E-041 | code | Pinned external supports are read-only in variant contexts. Project-wide operations cannot run inside a variant. | [APP · src/anthroforge/application/variant_policy.py · require, command](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/variant_policy.py>) |
| <a id="e-042"></a>E-042 | code | Variant selection copies the required source graph, moves selected subjects into an editing scope, pins external identities and remaps path/attachment assets. | [APP · src/anthroforge/application/variant_graph.py · duplicate](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/variant_graph.py>) |
| <a id="e-043"></a>E-043 | approved-spec | Update Skeleton evaluates affected destination definitions including Manual, reviews new failures, preserves identities and leaves Draft, topology and fit regeneration outside Apply. | [docs/skeleton_update_042.md · Attachments, controls and results](<E:/development/anthroforge/docs/skeleton_update_042.md>) |
| <a id="e-044"></a>E-044 | code | Skeleton replacement reviews dependents of changed bones and rebinds specific supported owners. A guide relays changes across the whole source graph. | [APP · src/anthroforge/application/skeleton_bindings.py · rebind_dependents](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skeleton_bindings.py>) |
| <a id="e-045"></a>E-045 | approved-spec | Selective assembly owns independent copies, preserves shared sources within the selection and offers reviewed handling for missing material references. Destination global state remains authoritative. | [docs/assembly_042.md · Workflow and Relationships and boundaries](<E:/development/anthroforge/docs/assembly_042.md>) |
| <a id="e-046"></a>E-046 | code | Required construction is copied separately from optional anatomically attached tissues, which are discovered from support chains. | [APP · src/anthroforge/application/assembly_selection.py · expand, complete_sources and attached_tissues](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/assembly_selection.py>) |
| <a id="e-047"></a>E-047 | code | Assembly computes typed boundary relationships over owned records, remaps identities and collects missing external references. | [APP · src/anthroforge/application/assembly_graph.py · boundaries](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/assembly_graph.py>) |
| <a id="e-048"></a>E-048 | code | Generic curve/fiber, surface/membrane, point and tissue identities have separate serialization dispatch paths. | [src/anthroforge/application/object_codec.py · encode/decode](<E:/development/anthroforge/src/anthroforge/application/object_codec.py>) |
| <a id="e-049"></a>E-049 | code | The tissue reader reconstructs missing fields and stage/material defaults, which is pertinent to rejecting legacy records. | [APP · src/anthroforge/application/tissue_codec.py · tissue/completed_states](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_codec.py>) |
| <a id="e-050"></a>E-050 | code | Retained reconstruction baseline/current scenes recursively use the document decoder. A document with clean live objects can still contain a legacy tissue. | [APP · src/anthroforge/application/reconstruction_codec.py · snapshot](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/reconstruction_codec.py>) |
| <a id="e-051"></a>E-051 | code | Assembly snapshots a source package and decodes its document before record selection. | [APP · src/anthroforge/application/assembly_source.py · inspect](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/assembly_source.py>) |
| <a id="e-052"></a>E-052 | code | Source branch reads project versions 4–10, decodes project objects before loading resources and verifies retained resources before adoption. CLI and project open share this reader. | [APP · src/anthroforge/application/storage.py · read_package](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/storage.py>) |
| <a id="e-053"></a>E-053 | code | Only durable checkpoints are saved to .anthroforgex. Normal .anthroforge strips them, including inside variant snapshots; recovery writes ordinary .anthroforge. | [APP · src/anthroforge/application/skin_checkpoint_storage.py · project](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_checkpoint_storage.py>) |
| <a id="e-054"></a>E-054 | code | Recovery autosaves are ordinary .anthroforge packages with metadata and per-project retention; listing only inspects recovery metadata, and writing calls atomic_save. | [APP · src/anthroforge/application/recovery.py · RecoveryStore.write](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/recovery.py>) |
| <a id="e-055"></a>E-055 | documentation | The guide for existing skin workflows describes pending and applied settings, Draft and Final outputs, optional FLOW/loop guidance, fixed-topology deformation, ordinary and extended saves, and accepted or updated Final export. | [APP · docs/skin_workflow.md · Shape and topology, Deformation, Save and export](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/docs/skin_workflow.md>) |
| <a id="e-056"></a>E-056 | test | Tests cover partial checkpoint publication, prior-draft preservation, prefix reuse and invalidation after changes. | [APP · tests/test_skin_avbd_checkpoints.py · test_partial_checkpoint_publishes_without_promoting_builder_or_replacing_draft and test_appended_vcp_reuses_combined_prefix_but_earlier_edit_replays_skeleton](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/tests/test_skin_avbd_checkpoints.py>) |
| <a id="e-057"></a>E-057 | code | Skin jobs freeze builder settings, read output-specific ports and guard publication by target epoch and requested final mode. | [APP · src/anthroforge/application/skin_job_intents.py · require](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_job_intents.py>) |
| <a id="e-058"></a>E-058 | code | Document skin port closures include source scope, physical stages, root poses, path/pose guides and tissue material stages. Scope changes can obsolete running results. | [APP · src/anthroforge/application/skin_inputs.py · construction](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_inputs.py>) |
| <a id="e-059"></a>E-059 | code | The checkpoint digest chains recipe rows and bone or base/muscle triangle buffers from a runtime and normalization-frame identity. | [APP · src/anthroforge/application/skin_avbd_identity.py · prefixes](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_avbd_identity.py>) |
| <a id="e-060"></a>E-060 | code | QuadWild captures open FLOW Fibers and the material chart of accepted surface tissues; its tissue path reads reversed orientation/base/rest. Physical capture does not determine these guides. | [APP · src/anthroforge/application/skin_topology_capture.py · selected, tissue, fiber, capture](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_topology_capture.py>) |
| <a id="e-061"></a>E-061 | code | Closed accepted Fiber paths and mirrored instances are eligible as topology loops; capture reports unpaired or degenerate projections. This can apply independently of QUADWILD flow. | [APP · src/anthroforge/application/skin_loop_capture.py · sources](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_loop_capture.py>) |
| <a id="e-062"></a>E-062 | code | Native flow extraction depends on compatible regular base material grids and rest-domain correspondence; it derives directions and centerlines from grid sampling. | [APP · native/src/skin_guides.cpp · charts](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/native/src/skin_guides.cpp>) |
| <a id="e-063"></a>E-063 | code | Fitting reads actual Final mesh samples across shortcut values and repeat playback and checks topology compatibility. | [APP · src/anthroforge/application/skin_fit_capture.py · collect and sample](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_fit_capture.py>) |
| <a id="e-064"></a>E-064 | code | Position-only updates require final vertex identity/connectivity to match the immutable reference; mismatch raises RepairRequired. | [APP · src/anthroforge/application/skin_deformation_evaluation.py · original](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_deformation_evaluation.py>) |
| <a id="e-065"></a>E-065 | code | Reference sampling captures source owner/instance, policy, asset and sample IDs. A changed contributor set raises a construction repair requirement. | [APP · src/anthroforge/application/skin_support_capture.py · targets](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_support_capture.py>) |
| <a id="e-066"></a>E-066 | code | Export can write the accepted mesh or perform an isolated rebuild/update. Incomplete update fails; disk replacement is atomic. | [APP · src/anthroforge/application/skin_export.py · updated](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_export.py>) |
| <a id="e-067"></a>E-067 | approved-spec | The confirmed future Muscle Paint design uses gap depth and attachment strips to generate editable attached Fibers and a Membrane. Generation does not create tissue. Implementation is pending. | [docs/specification_muscle_paint.md · SCP placement, gaps and depth, Attachment regions and Generate/update](<E:/development/anthroforge/docs/specification_muscle_paint.md>) |
| <a id="e-068"></a>E-068 | contract | The command fixture creates attached fibers and tissues, then a Final-bound anchor and a point bulk. | [examples/tissues.json · fiber.create, tissue.create and anchor.create](<E:/development/anthroforge/examples/tissues.json>) |
| <a id="e-069"></a>E-069 | code | The compiled application resolves its contained worker bundle and validates the manifest; source runs can point to a separately rooted runtime. | [APP · src/anthroforge/application/skin_avbd_runtime.py · installed](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/skin_avbd_runtime.py>) |
| <a id="e-070"></a>E-070 | observation | The release source archive matches APP text for tissue_policy, skin_source_policy, skin_avbd_capture, object_codec, projects, tissue_codec, document, curve_engines and skin_sources. This check covers nine Python modules. | [dist/AnthroForge-0.4.3-source.zip · anthroforge/src/anthroforge](<E:/development/anthroforge/dist/AnthroForge-0.4.3-source.zip>) |
| <a id="e-071"></a>E-071 | observation | Historical stage 11 records one pelvic layer on all 1,147 rays on each side, 341/341 and 350/350 open arm probes, zero source crossings and zero self-intersections. Stage 10 still had 600 multiple and 547 missing mirrored pelvic hits. | [docs/tasks/evidence/muscle-batching-20261130/unfolding/oblique-packaged-verification.json · stages 10 and 11, source/mirror probes](<E:/development/anthroforge/docs/tasks/evidence/muscle-batching-20261130/unfolding/oblique-packaged-verification.json>) |
| <a id="e-072"></a>E-072 | code | ORIGINAL and TRANSFERRED can be imported as static meshes or as selected accepted resources from another inspected project. | [APP · src/anthroforge/application/reconstruction_stages.py · import_mesh and load_project](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/reconstruction_stages.py>) |
| <a id="e-073"></a>E-073 | observation | A historical packaged run recorded an anisotropic central point volume, a missing Base during capture and no active overlap plan on ten abdominal surfaces. Current source routes point volumes to enclosure. | [docs/tasks/abdominal-contents-vcp-20261130.md · Authored deliverable and Abdominal muscles over the bulk](<E:/development/anthroforge/docs/tasks/abdominal-contents-vcp-20261130.md>) |
| <a id="e-074"></a>E-074 | code | Point inflation uses the accepted point frame. Curve inflation sweeps a profile along the accepted path. | [APP · src/anthroforge/application/tissue_construction.py · construct and sweep](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_construction.py>) |
| <a id="e-075"></a>E-075 | code | Stored regions retain role, topology digest and source lineage, and report unavailability when incompatible. Existing tissue lineage uses source ID. | [APP · src/anthroforge/application/reconstruction_regions.py · set_region, lineage, compatible](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/reconstruction_regions.py>) |
| <a id="e-076"></a>E-076 | code | Material identity hashes vertex count, topology and axes. Position changes alone preserve it. | [APP · src/anthroforge/application/field_domains.py · mesh_domain](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/field_domains.py>) |
| <a id="e-077"></a>E-077 | observation | Schema 9 contains 33 SCP records, 8 ordinary curves, 417 Fibers, 133 Membranes and 133 tissues. All tissue sources are Membranes. All tissues have owners and empty transform parents. All 417 Fibers use POLYLINE. | [build/avbd-bounded-20261129/full-project-v3/input.anthroforge · manifest.json, revision 75823](<E:/development/anthroforge/build/avbd-bounded-20261129/full-project-v3/input.anthroforge>) |
| <a id="e-078"></a>E-078 | code | Curve engines are decoded on the generic curve contract and include ROUTED. Fiber exclusivity is not established by the engine declaration. | [APP · src/anthroforge/core/curve_engines.py · decode](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/core/curve_engines.py>) |
| <a id="e-079"></a>E-079 | code | The included automation creates a generic ROUTED curve on an SCP with no Fiber or TissueVCP record. | [APP · examples/automatic_routing.json · curve.create](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/examples/automatic_routing.json>) |
| <a id="e-080"></a>E-080 | code | Surface-click authoring expects targets per click, seeds temporary geometry, constructs a ROUTED Fiber, and publishes through an atomic authored job. | [APP · src/anthroforge/application/quick_fiber.py · create, compute, publish](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/quick_fiber.py>) |
| <a id="e-081"></a>E-081 | documentation | Ordinary drawing accepts view planes, annotation/image planes and scene surfaces. Those inputs have different picking semantics from an explicit guide target. | [docs/construction_020.md · Create and shape a curve](<E:/development/anthroforge/docs/construction_020.md>) |
| <a id="e-082"></a>E-082 | code | Retarget assesses allowed inflation and two-sidedness from the source, reconciles fields and constraints, and records strategy changes. | [APP · src/anthroforge/application/tissue_retarget_policy.py · prepare and strategy_changes](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/src/anthroforge/application/tissue_retarget_policy.py>) |
| <a id="e-083"></a>E-083 | test | Assembly import owns the captured resources and is undoable as one operation after removal of the source file. | [APP · tests/test_assembly_resources.py · test_snapshot_survives_source_removal_and_import_is_single_undo](<C:/Users/alexe/.codex/worktrees/general-agent-instructions/anthroforge/tests/test_assembly_resources.py>) |
| <a id="e-084"></a>E-084 | observation | The recorded worker recipe contains 58 skeletal rows and 265 tissue rows, compared with 33 authored SCP records and 133 tissue definitions in the source project. | [build/avbd-bounded-20261129/full-project-v3/diagnostics/afskin-xdat9e1x/recipe.json · bones and muscles](<E:/development/anthroforge/build/avbd-bounded-20261129/full-project-v3/diagnostics/afskin-xdat9e1x/recipe.json>) |
| <a id="e-085"></a>E-085 | documentation | The reconstruction task records an existing full assembly workflow and external candidate locations. It does not inventory current external files. | [docs/tasks/remaining-muscle-assembly.md · Outcome and acceptance](<E:/development/anthroforge/docs/tasks/remaining-muscle-assembly.md>) |

## Dependency map

| ID | Directed relationship | Why the change propagates | Basis and evidence |
| --- | --- | --- | --- |
| <a id="d-001"></a>D-001 | Construction-only document → requires → independent construction identities | A global guide must have a representable state before anatomy exists. | supported · [E-001](#e-001), [E-002](#e-002) |
| <a id="d-002"></a>D-002 | Enclosure stage → reads → root, ordered skeletal instances and source policy | Contributors and applied settings determine which surface can support authoring. | supported · [E-003](#e-003), [E-004](#e-004), [E-005](#e-005), [E-006](#e-006) |
| <a id="d-003"></a>D-003 | SCP primitive and construction surface → reads → shared curve inputs | A guided construction becomes an upstream dependency if used to build a contributing bone. | supported · [E-007](#e-007), [E-002](#e-002) |
| <a id="d-004"></a>D-004 | Tissue base capture → reads → point frame, path or oriented surface material | The old source subclasses deliver different data at Base. All three replacements need corresponding evaluation contracts. | supported · [E-008](#e-008), [E-009](#e-009), [E-010](#e-010) |
| <a id="d-005"></a>D-005 | Guided curve proposal → requires → a path on the accepted envelope | Global shortest and locally straightened seeded paths can encode different route intentions. | supported · [E-011](#e-011), [E-012](#e-012), [E-013](#e-013), [E-014](#e-014) |
| <a id="d-006"></a>D-006 | Guided surface authoring proposal → requires → an interior on the guide | Rails alone do not identify a surface region or its side. | supported · [E-012](#e-012) |
| <a id="d-007"></a>D-007 | Per-part muscle inflation → requires → oriented part grids and seam relationships | A general patch needs enough material structure for each offered mode and preset. | supported · [E-015](#e-015), [E-016](#e-016), [E-010](#e-010) |
| <a id="d-008"></a>D-008 | AVBD displacement capture → writes → paired base and finished geometry for each instance | Existing pair checks do not identify the material on a later remeshed shell. | supported · [E-017](#e-017), [E-018](#e-018) |
| <a id="d-009"></a>D-009 | Staged displacement worker → reads → projected seeds, movement collar and final shape | Nearest projection can select a different sheet from the guide material. | supported · [E-019](#e-019) |
| <a id="d-010"></a>D-010 | Tissue stacking → requires → opted-in providers and accepted surface material | Stack relationship membership cannot by itself specify which skin patches move. | supported · [E-015](#e-015), [E-020](#e-020) |
| <a id="d-011"></a>D-011 | Mirrored stage output → implements → strict reflection of the accepted source | A reflected point may lack a counterpart on an asymmetric accepted guide. | supported · [E-021](#e-021), [E-022](#e-022) |
| <a id="d-012"></a>D-012 | SCP and surface curve consumer → reads → range, direction, frame and placement per use | Consumer placement can move valid curve samples away from the guide. | supported · [E-002](#e-002), [E-023](#e-023), [E-007](#e-007) |
| <a id="d-013"></a>D-013 | Tissue creation and independence → writes → source references, copied construction and junctions | Direct sources must preserve meaningful sharing, review and undo. | supported · [E-024](#e-024), [E-025](#e-025), [E-026](#e-026) |
| <a id="d-014"></a>D-014 | Focused workspace → reads → explicit membership, consumer/owner associations and visibility | Treating all users of the singleton as anatomical members can change picking and selection. | supported · [E-027](#e-027), [E-002](#e-002) |
| <a id="d-015"></a>D-015 | Inspection → exposes → accepted target, stage, geometry and revision | A saved path and a current guide can have different sources and revisions. | supported · [E-028](#e-028), [E-029](#e-029), [E-030](#e-030) |
| <a id="d-016"></a>D-016 | Property writers → writes → addressed numeric construction components | Changing a knot to a material landmark changes what an existing writer's values mean. | supported · [E-031](#e-031), [E-032](#e-032) |
| <a id="d-017"></a>D-017 | Retarget and field painting → reads → Base/Rest material signatures and source identity | Matching counts or layout can accept a different anatomical patch. | supported · [E-033](#e-033), [E-034](#e-034), [E-035](#e-035), [E-036](#e-036) |
| <a id="d-018"></a>D-018 | Tissue intrinsic and Final stages → requires → explicit target roles and stack providers | Removing the anatomical source binding also affects independent target relationships if these are conflated. | supported · [E-037](#e-037), [E-038](#e-038), [E-039](#e-039) |
| <a id="d-019"></a>D-019 | Reconstruction variant and promotion → reads → pinned supports and explicitly copied construction | An unversioned guide reference can change a checkpoint's meaning. | supported · [E-040](#e-040), [E-041](#e-041), [E-042](#e-042) |
| <a id="d-020"></a>D-020 | Skeleton replacement → enforces → isolated dependent review and atomic application | An upstream guide can invalidate tissues outside changed SCP identities. | supported · [E-043](#e-043), [E-044](#e-044) |
| <a id="d-021"></a>D-021 | Assembly selection → reads → required source closure and optional anatomical support chains | Transplanting guide material and discovering tissues associated with bones are distinct operations. | supported · [E-045](#e-045), [E-046](#e-046), [E-047](#e-047) |
| <a id="d-022"></a>D-022 | Project reader and assembly inspection → reads → typed object records and stored snapshot scenes | A compatibility check placed only in the live top-level scene misses alternate inputs. | supported · [E-048](#e-048), [E-049](#e-049), [E-050](#e-050), [E-051](#e-051), [E-052](#e-052) |
| <a id="d-023"></a>D-023 | Save and recovery → writes → portable authored results and extension-specific checkpoints | Ordinary saves and recovery discard construction checkpoints. A guide needed by authored data needs a durable representation. | supported · [E-053](#e-053), [E-054](#e-054), [E-055](#e-055) |
| <a id="d-024"></a>D-024 | Skin job publication → requires → captured input provenance and current update intent | Late callbacks and partial results must not present a mixed generation as current. | supported · [E-056](#e-056), [E-057](#e-057), [E-058](#e-058) |
| <a id="d-025"></a>D-025 | Checkpoint lookup → reads → ordered recipe prefixes, buffers and runtime identity | Material identity can change while geometry bytes remain the same. | supported · [E-059](#e-059), [E-056](#e-056) |
| <a id="d-026"></a>D-026 | Final topology capture → reads → closed paths, explicit FLOW and oriented tissue material | The removed Fiber subclass and changed chart representation both feed Final topology. | supported · [E-004](#e-004), [E-060](#e-060), [E-061](#e-061), [E-062](#e-062) |
| <a id="d-027"></a>D-027 | Fit, deformation and export → requires → accepted Final topology and compatible supports | The guide, current displaced Draft and accepted Final serve different roles. | supported · [E-055](#e-055), [E-063](#e-063), [E-064](#e-064), [E-065](#e-065), [E-066](#e-066) |
| <a id="d-028"></a>D-028 | Confirmed Muscle Paint output → conflicts → new direct guided source eligibility | The confirmed tool permits gap depth and generates attached free geometry. | supported · [E-067](#e-067), [E-011](#e-011) |
| <a id="d-029"></a>D-029 | Bundled tissue authoring example → writes → attached sources for native VCP commands | Example scripts and reconstruction producers need fresh, representable output. | supported · [E-068](#e-068), [E-026](#e-026) |
| <a id="d-030"></a>D-030 | Runtime resolver → requires → the packaged worker bundle or the development override | Development success cannot establish what the released executable runs. | supported · [E-069](#e-069), [E-070](#e-070) |
| <a id="d-031"></a>D-031 | Recorded external oblique outcome → details → pelvic layer and arm passage checks | Geometry and cost require measurements on freshly authored guided material. | supported · [E-071](#e-071), [E-012](#e-012) |
| <a id="d-032"></a>D-032 | Reference-stage import → reads → independent comparison mesh or selected project result | Mesh geometry may remain usable for inspection without entering the authored VCP domains. | supported · [E-072](#e-072), [E-040](#e-040) |
| <a id="d-033"></a>D-033 | Outer skin evaluation → reads → accepted tissue Final | An intrinsic intersection is permitted today. Downstream acceptance needs its own rule. | supported · [E-015](#e-015), [E-003](#e-003) |
