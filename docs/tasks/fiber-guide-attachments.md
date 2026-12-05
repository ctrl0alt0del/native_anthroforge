# Fiber pin attachments to the skeletal guide

**Proposed specification.** Baseline is AnthroForge 0.4.6 at `40ef5619`. The agreed behavior is automatic capture on accepted layer 0, one frame pair per guide-bound point in the Fiber’s existing pin set, and removal of direct skeletal deformation inputs from Fibers. The offset and curve reconstruction choices below are proposals for qualification.

## What the author experiences

Creating a Fiber uses the pin set supplied by its creation operation. Curve conversion already defaults to both endpoints of an open curve or the first point of a closed curve. Quick placement currently treats the submitted placement points as pins. Preserve these distinctions and any explicitly pinned interior points. Each default or formerly SCP-backed pin binds automatically to the closest point on the accepted skeletal guide. Its visible position at capture is preserved, including a pin inside or above the shell. The author chooses which interior points are pins. The application chooses their guide attachment locations.

For example, on an open five-point Fiber with points 1, 3 and 5 pinned, capture produces three pairs. If a sternum edit moves the accepted guide triangle under point 3, that triangle carries point 3’s offset. Points 2 and 4 receive their shape from the Fiber evaluator. They generate zero attachment pairs. A pin can move even if the only motion of its guide triangle came from Kinetic Facade contact correction.

Explicit tissue pins and tissue deformation supports retain their existing roles. A Fiber may therefore have both guide and tissue pins. A bone selected as a routing obstacle can still affect the route between pins. Its collision geometry grants it no authority over a guide pin’s position. This scope also preserves direct SCP attachments for other actors, including Anchors and child SCPs.

The object covered here is `core.fibers.Fiber`, whose pin set is identified by `FiberBinding.point`. Ordinary geodesic construction curves already store guide landmarks and have a different contract. In particular, the direct curve-source branch for a VCP accepts an ordinary geodesic `Curve` by exact type. Adding Fiber pin propagation does not by itself make a Fiber eligible as that VCP source. [Fiber model](../../src/anthroforge/core/fibers.py) · [VCP source contract](../../src/anthroforge/application/tissue_sources.py)

## Capture and lifetime

| Event | Required operation |
| --- | --- |
| Create, add a pin, or convert a former SCP pin | Query the closest valid triangle on the accepted mesh of `ROOT` in world coordinates. Capture one parent surface frame and the child origin at the current control-point position. For a shared edge or equal-distance faces use a deterministic tie rule. Persist the full frame-local offset. |
| Ordinary guide publication | Reuse the captured triangle corners, barycentric coordinates and offset. Evaluate from the accepted vertex positions. A new mesh asset or stage revision is normal on every transport. |
| Move a pinned control point | At edit commit, capture that point from its edited position. An offset-only edit updates the retained offset. Preserve other pins’ records and use the edited accepted Fiber shape as the shape baseline under the existing edit transaction. |
| Change handles, insert or remove a point, or reorder points | Address pins by stable point ID. Keep the existing endpoint transfer and closed-curve minimum-pin rules. An unpinned point or handle edit alone does not recapture neighboring pins. |
| Reconstruct layer 0 | On acceptance of the rebuilt guide, automatically recapture affected guide pins from the last accepted Fiber shape in a common coordinate frame. A rebuild establishes a new capture epoch even if triangle counts happen to match. |
| Guide missing, pending, failed, or cancelled | Use the normal guide prerequisite and update-mode policy. Resume when the required accepted input becomes available. Keep the previous accepted path visible and its provenance intact. A newly created Fiber with no accepted path stays pending or reports the upstream failure. |

Use a persisted guide **construction generation** to distinguish a rebuild from transport, plus the indexed domain to validate records. Advance the generation at successful construction, carry it through ordinary publications, and restore it on undo or reopen. An existing identity may be reused if it satisfies all three properties. A geometry digest alone cannot distinguish two intentionally separate builds with identical output. A domain mismatch inside an alleged transport is an upstream invalidation or error. The numerical executor must never reinterpret stale indices.

The existing native point capture can query a batch against a single guide mesh. The landmark code already does this on a specified layer. Pass `ROOT` explicitly because the UI’s active drawing layer can differ. Keep the full capture record: the landmark snapping API extracts the surface hit and its placement helper moves the control point onto it. A Fiber pin needs its off-surface displacement. Stable primitive coordinates reused over successive deformations also have an established implementation in Houdini. [Guide landmark capture](../../src/anthroforge/application/guide_landmarks.py) · [Native point capture](../../src/anthroforge/native/point_attachments.py) · [SideFX Surface Deform](https://www.sidefx.com/docs/houdini/nodes/sop/surfacedeform.html)

## Shared propagation and publication

```text
SCP changes → existing SCP-to-guide frame pairs → Kinetic Facade and guide audit
                                                     ↓ accepted layer 0
                                             guide-to-pin frame pairs
                                                     ↓ absolute pin goals
                     accepted tissue inputs → Fiber shape and path evaluation
                                                     ↓ accepted Fiber path
                                             downstream construction
```

The guide job publishes the complete corrected mesh. The Fiber job observes the accepted layer output through `guide_support.port(document, ROOT)`. Private replay steps produce no Fiber notifications. These are two scheduled evaluations because the guide acceptance boundary sits between them. Fibers sharing that guide revision may evaluate independently subject to their junction, tissue and path prerequisites. [Guide publication contract](guide-kinetic-facade.md) · [Guide output ports](../../src/anthroforge/core/guide_support.py)

| Owner | Contract |
| --- | --- |
| Fiber document and resources | Persist stable pin ID, parent reference (guide layer or anatomical tissue), capture generation/domain, the existing surface record, and the curve reference shape needed for deformation. Keep guide identity distinct from an SCP object ID. Refer to shared capture geometry once where needed. |
| Guide provider | Supply a lease on the accepted indexed mesh, its coordinate frame, generation, domain and read revision. Guide mesh coordinates are already in document space in the current guide lookup. |
| Fiber adapter | Map each distinct source and binding to opaque source and output slots. Retain the mapping from an output slot to the Fiber pin ID outside the numerical graph. Supply one source per guide snapshot and one pair per independent pin. |
| Shared executor | Reuse `Gathered`, `Source` and `point_response` with an edge-aligned frame. The point response already compiles to a surface-frame pair with a canonical child frame at its origin. One pair can write its output slot directly. The existing unit-weight, single-input reduction is equivalent for position. No Fiber opcode, actor-type dispatch or Fiber-specific CUDA kernel is needed. |
| Fiber evaluation and scheduler | Consume absolute pin goals, convert world to Fiber-local once, evaluate the shape, then publish the complete path with its evaluated control points. Check the guide and other input revisions before acceptance. A failed pair, superseding edit or cancelled solve cannot publish half a Fiber. |

Conceptual dispatch for a same-generation edit, using existing graph vocabulary:

```text
source    = describe_accepted_surface(layer0_snapshot)
outputs   = allocate_slots(captured_guide_pins)
pairs     = point_response(batch_key, outputs, source, records, RIGID)
graph     = Gathered(pose_seeds, [source], [pairs])
poses, status = executor.outputs(graph, outputs, cancellation)
require_success(status)
goals     = route_origins_to_pin_ids(poses, outputs)
candidate = evaluate_fiber(reference_shape, goals, tissue_inputs, path_settings)
publish_if_inputs_current(candidate, read_revisions)
```

**Proposed offset rule.** Let `q₀` be the barycentric hit at capture, `F₀` the orthonormal edge frame and `p₀` the actual pin. Store `d = F₀ᵀ(p₀ − q₀)`. On the accepted guide compute `p = q + Fd` from the same ordered corners. This follows guide translation and rotation, including contact corrections, and preserves the length of a normal clearance during local triangle stretch. The anchor itself follows the stretched triangle through its barycentric coordinates. Confirm this behavior with an off-surface pin before selecting it as the permanent default. The SCP-to-guide source-affine rule acts at a different attachment boundary. [Point response and frame rules](../../src/anthroforge/core/attachment_graph.py) · [Pair compilation](../../src/anthroforge/native/attachment_program.py)

## How the rest of the Fiber moves

Today `SMOOTH_SHAPE` fits regional transforms to captured support meshes and constrains a sparse reconstruction with exact pin goals. `LOCAL_SURFACE` resolves a dense attachment field for path samples and control records. Merely changing the endpoint provider would leave the old bone influences active. Passing an empty support array into the current smooth solver also fails to define the motion between pins. [Current evaluator](../../src/anthroforge/application/fiber_deformation.py) · [Shape reconstruction](../../native/src/fiber_deformation_solve.cpp)

**Proposed implementation to qualify.** Retain the accepted reference path, its control points, handles, and arc-length parameters. Use the displacement and rotation of the bracketing pin frames to predict positions along each reference span. A concrete first trial is to transform each reference position by each endpoint’s capture-to-current rigid transform and interpolate those two resulting positions by reference arc length. Wrap the final span of a closed curve. A closed curve with a single pin follows that pin’s rigid frame. Exact pin goals take precedence at the pin rows. This reproduces a shared rigid motion, including a rotation around an axis through two stationary pin origins. Position deltas alone lose that rotation. Obtain the orientation from the pair output before any position-only reduction.

Use the span prediction as the proposed guide contribution for Local Surface Following. For Smooth Shape Preservation, feed that prediction and frame rotations into the existing differential reconstruction with exact pin constraints, adapting its preparation so a guide-only Fiber needs no bone support field. Mixed Fibers must retain tissue-derived motion and exact tissue pin constraints. Qualify the composition on a mixed span before replacing the current methods. Handles follow the reconstructed local curve frame and their authored handle modes. The selected path engine owns final sampling and routing. Geodesic knots have their own on-surface witnesses. Where that engine is supported, define one owner for each constrained knot and report incompatible guide layers or off-surface constraints explicitly.

## Removing direct Fiber-to-SCP attachment

| Integration point | Change required |
| --- | --- |
| Creation and editing | Route `fiber.create`, `fiber.place`, attached tissue construction, pin edits, rebind and repair through the same automatic guide capture. A placement click may locate the new point. It must never establish a skeletal parent. A pin can be added from its existing position with no surface selection. Keep explicit tissue selection. [Creation defaults](../../src/anthroforge/application/fiber_operations.py) · [Quick placement](../../src/anthroforge/application/quick_fiber.py) · [Attached creation](../../src/anthroforge/application/attached_creation_compute.py) |
| Support candidates and fields | Remove nearest-SCP defaults, automatic bone candidates, direct bone overrides, and original/mirrored SCP rows from Fiber capture, recapture and both deformation methods. Rebuild mixed fields from the visible reference shape and retained tissue intent. Deleting columns and renormalizing historical weights cannot establish shape continuity. Keep shared nearest-SCP helpers used by Anchors. [Support selection](../../src/anthroforge/core/fiber_support_policy.py) · [Capture workers](../../src/anthroforge/application/fiber_tasks.py) |
| Dependencies and scheduling | Replace each direct bone attachment read with the root guide port, including provisional creation jobs and pending edits. Keep genuine object-parent, mirror, junction, tissue and obstacle reads under their respective owners. A Fiber with only guide pins and no independent bone relationship has zero direct SCP input ports. Include the guide generation and pin layout in relevant plan and warm-start validity checks. [Curve dependencies](../../src/anthroforge/core/curve_dependencies.py) |
| Routing | The router currently indexes each binding’s surface in the obstacle list. A guide pin provides a positional constraint with no anatomical obstacle owner. Pass the existing no-owner value for it. The router may still discover geometric contact or query configured obstacles for span clearance. Neither operation rewrites the pin. [Routing adapter](../../src/anthroforge/application/routing_evaluation.py) · [Native contact handling](../../native/src/routing.cpp) |
| Commands and inspector | Show guide attachment and offset on guide pins. Remove bone targets and bone support overrides from Fiber controls. Proposed compatibility rule: translate an explicit legacy SCP target on a pin-creation or bind request into automatic guide capture at the supplied point and report the effective target. Reject new attempts to configure an SCP as a deformation support with an actionable message. Tissue commands keep their target and scope. |
| Shared points, copies and maintenance | A junction has one binding authority. Resolve its source once and distribute the accepted point to followers. Preserve independent copied point IDs and mirror semantics. Cross-document assembly recaptures against the destination guide. Skeleton replacement, issue repair, inspection, serialization and resource retention must understand document-owned guide pins and must never recreate direct bone supports. [Junction binding ownership](../../src/anthroforge/application/junction_bindings.py) · [Assembly](../../src/anthroforge/application/assembly_bindings.py) · [Skeleton replacement](../../src/anthroforge/application/replacement_bindings.py) |

## Saved projects and cutover

1. Version the persisted Fiber capture format. Decode legacy evidence into owned migration inputs. For a guide-only Fiber persist the pin set and reference curve geometry without requiring a dense anatomical field. For a mixed Fiber retain the tissue material assets, roles, instance references and support intent. [Existing archive layout](../../src/anthroforge/application/attachment_storage.py)
2. On migration, take control locations, handle geometry and samples from the **last accepted** Fiber in its matching world frame. Pair them with the accepted guide at the same pre-edit pose. Convert every direct SCP pin, including mirrored targets. Strip skeletal support rows and policy overrides even on Fibers whose pins all target tissue. Preserve authored pending edits separately and replay them against the migrated baseline. If the first operation after open is an SCP edit, capture on the pre-edit state before consuming its new guide revision.
3. For an old project without a guide, request the first layer-0 construction from the saved pose under the ordinary scheduling policy. Keep the accepted Fiber visible while it is pending. Preserve the baseline snapshot if an edit arrives meanwhile. If no accepted Fiber exists, use valid authored geometry through the ordinary creation path. Report insufficient historical evidence explicitly. An unverified pairing of old Fiber points and a newly edited skeleton would make the first edit disappear.
4. Commit the new capture, reference shape and accepted result together. Migration and automatic recapture participate in the initiating transaction and create no extra user undo step. Undo/redo, a cancelled worker, retries and save/reopen must preserve the appropriate generation and pending intent. Retire a legacy asset only when accepted states, snapshots and undo history release it.
5. Land the guide source and pin adapter first, then the Fiber shape consumer and all authoring and dependency paths. Enable the new write format and migration together once a saved project can round-trip. Finally remove legacy runtime skeletal evaluation for Fibers, retaining the decoder for supported older files. Scope deletions by caller so shared anatomical attachment operations remain available.

## Acceptance evidence required for implementation

| Test | Observable result |
| --- | --- |
| Open five-point Fiber with three pins, closed one-pin Fiber, optional interior pin and shared junction | One pair per independent guide pin. Capture preserves the complete displayed curve, including off-surface and mirrored placements. Switching the active drawing layer cannot redirect capture. |
| Known triangle translation, rotation, stretch and contact-only correction | An independent evaluation of `q + Fd` matches every pin on CPU and CUDA to declared numerical tolerances. Nonidentity Fiber transforms and movement shared by the Fiber parent and guide are applied once. Multiple ordinary updates perform zero nearest-point queries. |
| Guide job delayed, rejected, cancelled, or overtaken by a second edit | No candidate guide leaks into the Fiber. Old accepted geometry remains available. Only a result whose input revisions match may reach a downstream VCP. |
| Rebuild with reordered corners or a new construction with identical connectivity | One automatic recapture per affected pin for the accepted new generation. Compare world-space pin locations, handles and samples immediately before and after. Saving and reopening the new capture triggers zero extra recaptures. |
| Migration of skeletal-only, mixed, tissue-only with an old bone support, and mirrored/junction projects | Preserve pin membership, neutral shape, explicit tissue roles, pending edits and one-action undo. Inspect serialized assets, packed sources and direct graph inputs for residual skeletal drivers. Exercise conversion, quick placement, assembly and replacement through their public entry points. |
| Routed Fiber next to an SCP | The obstacle can change the connecting route while the pin still equals its guide goal. Removing the bone obstacle from routing removes only that collision input. A guide-only non-routed control case reads no SCP directly. |
| 58-SCP inventory with synthetic Fibers spanning sternum/rib and foot, including a curved multi-pin Fiber and a supported path consumer | Run the established 0%, +1%, +10%, +1%, 0% edit cycle with save/reopen at +10%. Record pins against the **published** guide, repeated-pose and rest errors, maximum handle and path deviation, and downstream job status for both deformation preferences. Inspect the resulting shape and crossings in the affected region. Report capture, guide-to-pin resolve, curve solve and whole-edit time separately. |

The previous sternum and toe qualification measured guide motion. Fiber shape quality, mixed tissue behavior and end-to-end latency require their own measurements. [Guide qualification](guide-kinetic-facade.md) · [Existing Fiber method qualification](fiber-propagation-methods.md)
