# SCP Boolean surface usage and the fixed attachment domain

**Date:** 3 December 2026. **Scope:** source/fixture inspection and design correction; no application change or new numerical benchmark.

## Confirmed contract

The user clarified that an SCP participating in attachments must preserve topology, indexing and the identity of its attachment domain during ordinary edits. A change to that domain requires full recapture/rebuild of the affected bindings and derived guide, rather than ordinary propagation through a remeshed surface. Existing code only partially enforces this contract.

Accordingly, the first attachment/CUDA refactor needs indexed surface evaluation and frame transport, not a general algorithm for recovering attachments across arbitrary SCP remeshing. The geometry/binding lifecycle must own and enforce the domain generation. A guide worker does not choose reconstruction after trying a correspondence lookup. Known domain-changing operations enter recapture/rebuild explicitly; unexpected generated topology/index changes must be intercepted before publishing ordinary-update geometry, supersede stale attachment work and enter that lifecycle.

This supersedes earlier requirements in the propagation plan to preserve SCP remesh correspondence as an ordinary-update feature. It does not remove unrelated guide-to-VCP ancestry requirements, which are outside the first-refactor scope.

## Where Boolean processing currently occurs

### 1. Segment-chain SCP construction changes the actual SCP mesh

[SegmentChain](../../src/anthroforge/core/segment_chain.py) defaults to `unite=True`; the desktop exposes [Unite overlapping segments](../../src/anthroforge/desktop/qml/SegmentChainInspector.qml). [The native constructor](../../native/src/segment_chain.cpp) generates separate capped segment meshes and, when `unite` is enabled, calls `boolean::exterior` to build the resulting outer surface. This is the accepted primitive geometry, not a fiber-only query proxy.

The extraction in [exterior.cpp](../../native/boolean/exterior.cpp) remeshes self-intersections, classifies cells and retains exterior faces. Segment construction records source-triangle ancestry and coordinates on the result. Disabling extraction returns the overlapping segment geometry; it changes topology and internal surfaces and cannot be called behaviorally equivalent without qualification.

Read-only inspection of the supplied project `E:/development/anthroforge/dist/0.4.5/58-bone skeleton - SCP only.anthroforge`, `manifest.json`, found 33 authored SCP records: 6 BODY, 1 LOFT, 15 IMPORTED, 1 without a primitive and 10 SEGMENT_CHAIN. All ten chain definitions have `unite=true`: Thumb, Index, Middle, Ring, Little, Big_Toe, Index_Toe, Middle_Toe, Ring_Toe and Little_Toe. Each contains four segments. These counts describe authored records, not mirrored physical-instance count or a new geometry evaluation. No source asset was modified.

Accepted SCP geometry is also consumed by [surface providers](../../src/anthroforge/application/surface_providers.py), [guide capture](../../src/anthroforge/application/guiding_surface.py) and [AVBD input capture](../../src/anthroforge/application/skin_avbd_capture.py). Thus changing the segment-chain result changes the input supplied to guide construction even when no fiber is attached to that SCP. This establishes a current consumer, not proof that Boolean cleanup is mathematically necessary for the guide solver.

### 2. Confirmed surface queries create a separate exterior proxy

[surface_query.cpp](../../native/src/surface_query.cpp) first attempts to reuse qualifying source geometry. Otherwise it creates an exterior query copy, retaining `query_source` and a face mapping. Hits are mapped back to the original source's triangle/barycentric coordinates. This preparation can preserve the original attachment domain even though the temporary query mesh is remeshed.

Current call sites include:

| Caller | Use |
| --- | --- |
| [native/attachments.py](../../src/anthroforge/native/attachments.py), `capture_surface` | SCP-to-SCP surface attachment capture, including reflected parent handling. |
| [anchor_capture.py](../../src/anthroforge/application/anchor_capture.py), `bind_point` | Capture a point anchor against an accepted anatomical surface. |
| [placement_inputs.py](../../src/anthroforge/application/placement_inputs.py), `confirmed` | Confirm ray/stroke placement against chosen surface references. |
| [drawing_projection.py](../../src/anthroforge/application/drawing_projection.py), `projected` | Drawing projection when confirmed mode is requested. |
| [snap_edits.py](../../src/anthroforge/application/snap_edits.py) | Authored curve/junction snapping through shared query inputs. |
| [tissue_region_goals.py](../../src/anthroforge/application/tissue_region_goals.py), `capture` | Capture target-relative constraint goals, independently of the tissue's guide-based source construction. |
| [placement_inspection.py](../../src/anthroforge/application/placement_inspection.py) | Compare and report preview/confirmed placement behavior. |

The shared surface-provider contract supports SCP and tissue Base/Final references. These call sites establish use beyond the old direct-fiber-to-SCP path. They do not imply that every call performs a Boolean: clean reusable geometry and cached queries can avoid extraction. Capture/query preparation is distinct from ordinary resolution of an already captured indexed binding.

### 3. Shared geometry services and ancestry are broader than exterior extraction

[Volume inspection](../../native/src/inspection_volume.cpp) calls classification/qualification from the same native Boolean library. Removing the whole library would also remove those services; they do not themselves constitute another accepted Boolean SCP surface.

The `TriangleMaterial` structure is also used without segment-chain Boolean construction. [Guided patch selection](../../native/src/guided_patch_selection.cpp) records parent guide faces and coordinates; [guide contributions](../../src/anthroforge/application/guide_contributions.py), `surface_source`, reads that ancestry to identify contributing guide faces. Refinement, solidification and persistence also preserve this metadata. Its legacy name/comments do not establish that it can be removed with exterior cleanup.

## Existing enforcement and conflict with the confirmed contract

[construction_policy.py](../../src/anthroforge/application/construction_policy.py) rejects topology edits when children or referenced attachment consumers lock the source. [primitive_operations.py](../../src/anthroforge/application/primitive_operations.py) invokes that guard when its authored topology signature changes. [segment_chain.topology](../../src/anthroforge/core/segment_chain.py) includes union mode, sample/side counts and zero-length membership, but not every bend/length/radius change that can alter the generated union triangulation.

[test_segment_material.py](../../tests/test_segment_material.py) explicitly covers material resolution across changed union triangulation and a child SCP remaining attached after a segment bend. Those tests encode current behavior; the user's clarified contract supersedes that behavior for ordinary attached-SCP updates. They must be revised deliberately when enforcement is implemented, rather than treated as a requirement to port remesh recovery to CUDA.

The source currently dispatches some retained SCP attachments into [triangle material recovery](../../native/src/attachment.cpp). Therefore omitting the CUDA port requires a coherent lifecycle/producer change, not simply deleting that call while continuing to publish topology-changing union results as ordinary edits. Count equality alone cannot prove stable indexing; the domain must preserve element identities/connectivity/order as well as counts.

## Removal assessment and next experiment

The hypothesis that exterior Boolean surfaces exist only for obsolete fiber attachment is false for the inspected checkout. Blanket removal is not justified by that condition. This does not establish that all existing Boolean use remains a desired product requirement.

**Confirmed first-refactor decision:** keep the existing Boolean producers. When a produced SCP result changes topology/indexing, classify it as an attachment-domain replacement at geometry publication and schedule affected recapture/rebuild. The ordinary attachment engine requires only fixed-domain mathematical inputs and needs no Boolean or remesh recovery logic. Replacing Boolean construction with a stable-topology representation is not a prerequisite to this refactor. See [the producer/publication pseudocode](attachment-propagation-pseudocode.md#11-trigger-routing-and-performance-boundaries).

Two independent changes could later be assessed if measurements justify them; neither blocks the confirmed first refactor:

1. **Segment-chain output:** compare existing unioned geometry with a fixed-topology segment representation for guide construction, enclosure/contact acceptance and actual display/placement behavior. If a change is chosen, migrate existing `unite` definitions and retained bindings explicitly. Keeping union generation is also possible, but topology-changing union results must trigger recapture/rebuild under the confirmed contract; that can make frequent digit edits expensive. Freezing a union topology and deforming it is another candidate algorithm, not equivalent behavior already implemented.
2. **Confirmed exterior queries:** decide the intended capture/snapping behavior for overlapping/interior surfaces across SCP parenting, anchors, drawing and constraints. Then remove or replace the shared operation for all affected callers. Moving fibers to guides alone does not answer those other cases. Initial capture may retain a CPU query stage without burdening ordinary CUDA propagation.

For the first attachment refactor, enforce the fixed domain, use direct indexed/barycentric frame evaluation on ordinary edits, and keep currently reachable Boolean construction/capture services isolated until their replacement is qualified. Guide-to-VCP integration remains deferred. Existing recovery can remain only where required for unrelated consumers or an explicit legacy migration path; it is not an ordinary-update CUDA requirement.

**Validation:** source call chains and existing test intent inspected; supplied project manifest inspected read-only. No application tests, GUI checks, builds, Boolean-removal trial or new performance measurement ran. Documentation links and whitespace are checked with the accompanying plan update.
