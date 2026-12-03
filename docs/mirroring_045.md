# Mirroring rules in AnthroForge 0.4.5

An anatomical mirror rule identifies a physical instance of an authored source. A bone without a resolved mirror contributes its full authored shape once, including any asymmetry. A paired bone contributes the source and its exact reflection. The skeletal guiding surface has its own construction process.

## Which objects receive a mirror

| Authored choice | Result |
| --- | --- |
| Enable **Mirror children** on an anatomical source | The owner stays single and starts a mirror rule for participating descendants. Ordinary rules default to disabled, with inheritance enabled. |
| Leave **Inherit parent mirror** on | An ordinary child receives an instance from its parent's active rule and passes the rule down. Turning inheritance off at a bone cuts that branch's inherited rule. A new rule can start farther down. |
| Enable **Mirror children** on an already participating child | The child becomes the new plane owner. Its own inherited instance disappears and its descendants use the new rule. A retained reference can block this change. |
| Import part of a mirrored assembly | An inherited plane can survive as a shared rule with explicit boundary members. Those members can participate even where ordinary tree inheritance would be off. Imported roots are protected against accidental inheritance from the destination. |
| Attach or connect construction | Attachment targets and the contributors recorded on guide landmarks can supply a rule. Required curves, guided surface boundaries, deformer controls and curves joined at a junction can receive it through their dependencies. A VCP participates through its source construction and can opt out. A name such as `.L`, a coordinate on one side, or an otherwise unused ownership association does not create a mirror. |
| Receive multiple rules | Instances are keyed by both source and rule. On construction with an attachment or guide contributor, incompatible inherited planes cause a conflict. A previously accepted instance can keep its placement while its rule exists. **Override inherited plane** gives participating construction an explicit plane. |
| Author left and right as two independent bones | Both remain distinct sources. Enabling an ancestor rule on both can create a reflected instance of each, even if one already occupies the other's reflected position. |

[Resolution and exceptions](../src/anthroforge/core/mirror_resolution.py) · [Guide landmark contributors](../src/anthroforge/core/guide_landmarks.py) · [Assembly import](../src/anthroforge/application/assembly_mirrors.py) · [Inheritance tests](../tests/test_mirroring.py) · [Conflict tests](../tests/test_mirror_conflicts.py)

## Geometry, editing and attachments

- A rule selects one document-space X, Y or Z plane and a shift. With shift `s`, the selected coordinate `q` becomes `2s − q`. The other two coordinates stay fixed. The default is X at zero. The source pose is applied before reflection. Moving the rule owner leaves the document plane in place. [Reflection transform](../src/anthroforge/core/mirroring.py) · [Surface placement](../src/anthroforge/application/mirror_surfaces.py)
- The identity `mirror/<rule>/<source>` survives a plane edit. Each instance shares the source's evaluated geometry and material. It is selectable and read-only, with **Select source** for editing. Rules and retained placements survive save/open. Both sides, Source only, Mirror only, Hide and Isolate control display. [Desktop controls](../src/anthroforge/desktop/qml/MirrorSettings.qml) · [Instance operations](../src/anthroforge/application/mirror_operations.py) · [Storage](../src/anthroforge/application/mirror_codec.py)
- A retained attachment normally maps to the target's instance under the same rule. A binding already targeting that instance maps back to the original. **Use same target on both sides** explicitly shares a support and reflects the source binding. It does not certify contact with an asymmetric support. Missing counterparts and incompatible rules are reported. References to an instance can block source or rule removal. [Target mapping](../src/anthroforge/application/mirror_bindings.py) · [Contact checks](../src/anthroforge/application/mirror_attachment_checks.py) · [Removal policy](../src/anthroforge/application/mirror_policy.py)
- A plane edit invalidates dependent results. For example, an anchor can follow its reflected parent using its existing binding. An outstanding mesh-replacement review that read the plane expires and must be refreshed. [Anchor and parent tests](../tests/test_mirroring.py) · [Replacement tests](../tests/test_mesh_replacement.py)
- A **symmetric loop** and a **mirrored-row surface** each produce one complete authored construction. The resolver suppresses a second instance for those constructions, and for a VCP whose source uses mirrored rows. Reference images also receive no spatial mirror instance. [Symmetric paths](../src/anthroforge/application/symmetric_paths.py) · [Suppression rules](../src/anthroforge/core/mirror_resolution.py)

In Authoring, `mirror.list` enumerates the actual instances, optionally filtered by source. `mirror.inspect` returns the selected source settings or a particular instance's effective plane. `mirror.planes` lists available rules, including retained import planes. Use these queries when an authored left/right pair looks identical to a source with a reflected instance. [Authoring commands](../src/anthroforge/application/command_sets/mirroring.py)

## Where symmetry applies in the skin pipeline

| Stage | Current behavior |
| --- | --- |
| Skeletal guide, layer 0 | Every contributing SCP appears once as an original, plus once per resolved mirror rule. Each physical instance gets its own ordered enclosure step under its owner's policy. Follow Geometry advances the evolving envelope for each step. There is no source-to-counterpart copy of the finished hull, remesh or AVBD patch. A mirrored limb uses reflected attachment points and separate state for its side. |
| Fill Region | The authored choice inherits through the SCP tree. In 0.4.5 the ordinary authoring-to-AVBD path stops at recipe creation because it lacks explicit compartment inputs. A developer-supplied regional recipe is a separate worker path. |
| VCP guide layers | An original and its mirror contribute to the same next layer above their authored support layer. For an instance, the app reflects the source tissue's material samples and finds their nearest triangles on the actual supporting guide. If even one sample is farther than `max(guide bounding-box diagonal × 10⁻⁷, 10⁻¹²)`, the layer fails. The error says “SCP guide” even when the supporting layer is higher. |
| Final Skin topology | The independent **Symmetry** setting accepts None, X, Y, Z or Custom. Its plane follows the root transform. With symmetry enabled, the remesher works on a half proxy and reflects the result. This happens downstream of guide and VCP evaluation. |

[Skeletal inputs](../src/anthroforge/application/guiding_surface.py) · [AVBD recipe](../src/anthroforge/application/skin_avbd_capture.py) · [Follow, limb and fill policies](../src/anthroforge/application/skin_stage_policy.py) · [Fill and limb tests](../tests/test_scp_skin_policy.py) · [Layer membership](../src/anthroforge/application/guide_layers.py) · [Mirrored support check](../src/anthroforge/application/guide_contributions.py) · [Topology plane](../src/anthroforge/application/skin_topology_evaluation.py) · [Topology remeshing](../src/anthroforge/application/skin_remeshing.py)

## Required SCP mirror rules on the continuous guide

**Receives** means the SCP participates in an ancestor's mirror rule. **Passes** means the SCP introduces its own mirror rule for descendants. An SCP that receives a rule carries that rule onward whether or not it introduces another. A grandchild can therefore receive the ribs' rule through a child that introduces none.

| Receives ancestor rule | Introduces own rule | Update to the existing shell |
| --- | --- | --- |
| No | No | Add the authored contribution once. Its local shape may be asymmetric. |
| No | Yes | Add the authored contribution once, with its actual shape. Its rule supplies a plane to participating descendants. |
| Yes | No | Prepare the source contribution once, copy it into the resolved counterpart's placement and insert both in one batch. The ancestor's rule continues to descendants. |
| Yes | Yes | Use the same source-and-copy batch. The SCP also introduces its own rule for descendants. |

Each batch updates one continuous shell. The post-AVBD copy experiment reserved the counterpart footprint on the incoming guide and tracked it through the source solve. A copied clavicle checkpoint reproduced the subsequent scapula solve after reopening an extended project archive. On the 58-SCP project the strategy that checked both rims before each source solve copied five of 26 pairs. Nine reservations had incompatible boundaries, eleven fitted patches failed physical validation, and one weld produced a nonmanifold edge. The existing joint batch ran faster. An unpaired SCP imposes no symmetry requirement on its own geometry or guide region, including when it introduces a plane. Final Skin owns output topology. [Full-project copy qualification](tasks/scp-guide-batching.md#full-project-post-solve-copy-qualification)

### Muscle counterparts on the supporting guide layer

Place each muscle counterpart using distances along its accepted guide layer. The proposed symmetry curve is the intersection of that layer with the effective rule plane. At a regular point, keep the same footpoint on the same curve component and the same shortest surface distance to the curve, on the opposite side. Equal distance alone describes a whole contour. The footpoint distinguishes positions along that contour. A point on the curve maps to itself. Where the closest footpoint is ambiguous, or the opposite side cannot realize the requested distance from that footpoint, the mapping requires an explicit result for that case.

Map the muscle's guided base onto the actual destination faces, then construct its fibers, base and inflation using the same authored settings on that side. The underlying oblique uses layer 0 and the external oblique uses layer 1. Validate surface support, side, curve footpoint and geodesic distance for the mapped footprint. A world-space reflection of the inflated mesh or of its support samples tests the old placement behavior. The native point-to-point geodesic solver is available for verification. Computing distances to an entire curve and choosing corresponding opposite-side points are additional operations. [Native geodesics](../native/src/guided_geodesic.cpp) · [Surface distance to curves](https://nzfeng.github.io/research/SignedHeatMethod/SignedDistance.pdf)

A read-only slice of the saved 0.4.5 **Layered obliques** project at its Y = 0 plane found one closed curve on each of the three stored guides. The intersections had 293, 293 and 294 segments on layers 0, 1 and 2. This checks that a curve exists for this fixture. Muscle transfer and distances remain untested.

## What the 58-bone oblique project demonstrates

The saved **Layered obliques** project contains **32 authored bone meshes and 26 reflected instances**, under one imported Y = 0 rule. All 58 inputs use Follow Geometry. The spine owns the rule. The ribs, sternum, sacrum, coccyx and pubis have inheritance turned off. Together these are six unpaired inputs. The ilium, femur and fibula are examples with reflected instances. Both saved obliques also have inheritance turned off.

Enabling inheritance in a read-only check of the saved project yielded two underlying oblique instances on support layer 0 and two external oblique instances on support layer 1, counting each original. The Final Skin topology setting was **None**. The production support check accepted all 426 original underlying-oblique samples and rejected the reflected footprint. All 426 reflected samples missed layer 0. Their median distance was 0.026674 project units and the tolerance was 0.000004113.

In the recorded bilateral build, all 24,140 vertices across the 26 paired bone meshes reflected exactly. Layer 1 failed on the oblique footprint and layer 2 waited. A two-step replay located the first loss of surface symmetry at the isotropic remesh of the root, before AVBD. A separate control that reflected the entire finished guide put 16 previously enclosed bone vertices outside, including 14 on the ribs. [Measured bilateral check and cross-sections](tasks/layer-n-guides-045-implementation.md#bilateral-oblique-edit-on-the-58-bone-skeleton) · [Root remeshing replay](tasks/layer-n-guides-045-implementation.md#first-loss-of-skeletal-guide-symmetry)

For incremental batching, the resolved source/rule pair identifies which authored contribution to copy. The opposite boundary can differ on an asymmetric parent. The existing experimental patch weld requires matching boundary correspondence, so its demonstrated joins cover only part of the proposed batch behavior.

The layer-0 batching study measures canonical-side remeshing, paired Follow extrusions and two Fill behaviors at forks. It also isolates the loss of paired vertex positions during AVBD using a symmetric obstacle. [Numerical results and Fill surface comparison](tasks/scp-guide-batching.md)
