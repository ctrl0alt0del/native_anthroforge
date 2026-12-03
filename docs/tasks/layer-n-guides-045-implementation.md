# Layered guiding surfaces in 0.4.5

The [decision record](layer-n-guides-refinement/grilling.md), [authoring operations](../authoring_api.md) and [desktop workflow](../skin_workflow.md) describe the feature. The previous release held two fixed guide stages and stored pairwise covering decisions. This release stores one ordered sequence of accepted guides. Every tissue contributes its independently evaluated physical body to the successor of its support.

## Geometry and Final Skin

The unilateral oblique fixture uses the 58-bone skeleton and newly authored geodesic loft muscles. The underlying oblique uses layer 0 and the external oblique uses layer 1. Muscle mirroring was explicitly disabled for this fixture. Increasing the lower profile by 20% advanced layers 1 and 2 by one revision each. The skeletal guide kept its revision. Both layers passed the enclosure audit. The external footprint moved by up to 0.01534 project units. All evaluated upper curves used the new layer 1 mesh, including one rail whose sample count changed from 70 to 69.

Final mode was exercised with Instant Meshes, a 1,800-quad target, disabled symmetry and deformation proxy resolution 12. The edit retained the accepted topology, reference, 2,066 vertices and 4,098 triangulated faces. Final vertices moved by up to 0.01096 project units.

The split witnesses were tested on a remeshed face and between parallel candidate surfaces. A missing or ambiguous contributor requires repair. Deleting the underlying oblique preserved the external footprint's logical layer, made its support a pass-through and rebuilt the terminal guide. Undo restored both raised revisions. On this machine, the profile edit and removal took 10.81 s and 10.51 s, measured separately during other qualification work. The process peaked at 357.2 MiB in this run. This depth measurement has no equivalent in the two-stage 0.4.4 application.

[Cross-sections of the tested obliques and three guides](evidence/layer-n-045/layered-crest.png) В· [Desktop layer controls and skeletal guide](evidence/layer-n-045/layer-panel.png)

## Performance

The 58-bone, 264-synthetic-muscle fixture ran in eleven transactions of 24 peer inputs. Each batch published one raised guide. Three interleaved trials on identical hardware measured the full composition and a warm batch editing muscles 1, 89 and 256. Both versions changed 32 vertices. All three pairs of output vertex arrays were exactly equal. The final build measured 1.8% slower cold and 4.3% faster warm in the median.

| Measurement | 0.4.4 median | 0.4.5 median |
| --- | ---: | ---: |
| Cold guide rebuild | 7.363 s | 7.499 s |
| Warm three-muscle edit | 4.254 s | 4.070 s |
| Peak process working set | 726.4 MiB | 647.9 MiB |

The 264 synthetic muscles share one layer. The two-muscle overlapping oblique fixture exercises depth. Both workloads are needed to distinguish peer batching from dependent evaluation.

## Verification

The domain and architecture group passed all 24 tests, including a manual geodesic retaining its accepted path while its edits await evaluation. The skin pipeline and tissue-preset group passed all 27 tests. The guided construction, recovery, batching and assembly group passed all 20 tests. Two additional regressions confirmed that a pending manual source preserves its accepted parts and copied layout without rescheduling unchanged guide inputs.

In a separate bilateral fixture, a symmetric test root produced current layers 1 and 2 with both the original and reflected tissue on each support. A second fixture used the AVBD skeletal enclosure of two boxes. The reflected landmark fell off that asymmetric triangulated support and layer 1 stopped with a repair diagnostic. This preserves the [existing exact-reflection contract](guided-vcp-architecture.md). The oblique performance and shape measurements above are unilateral.

The whole-muscle move was exercised on the external oblique through destination rebuild, explicit placement, confirmation and undo. Both muscles on the same support produced an advisory overlap of 0.09393 cubic project units. Upper penetration blocked the affected raised guide in the independent negative fixture. An explicit import onto the destination surface showed the five rails, closed outline and filled footprint before commit. Saving an unconfirmed move kept the original support on reopen.

The desktop loaded the overlapping muscles and showed all three accepted revisions. Changing the drawing selection and enabling its guide overlay rendered the skeletal guide. The Qt smoke reported zero warnings.


The installed Windows executable launched with no arguments and closed normally. With Python, AVBD, Qt and AnthroForge environment overrides cleared, it then ran all 45 commands of the bundled muscle example and reopened the oblique Final Skin. The run accepted three guide layers and the desktop produced a 2,160 Г— 1,350 image with zero Qt warnings. [Packaged Final Skin view](evidence/layer-n-045/final-skin.png)

All 59 public-contract tests for weight painting, serialization, imports, checkpoints and reference meshes passed after updating the layer-aware fixtures. The broader regression sweep still has 106 recorded failures, including 56 also recorded against 0.4.4. Read the [remaining regression list and qualification scope](evidence/layer-n-045/regressions.md) before treating this as a release-wide pass.

### Bilateral oblique edit on the 58-bone skeleton

The [mirror-pair release qualification](evidence/layer-n-045/mirrored-pair-release.md) repeats this case with closest-point projection and corrected material orientation. Both muscle guides and Final Skin now update on both sides.

On December 2 the unilateral oblique project opened with three current guides. The 58 skeletal inputs comprised 32 authored bones and 26 reflected instances. Final Skin was built using the Instant Meshes and deformation settings above. Both obliques were then set to inherit the skeletonвЂ™s existing Y = 0 mirror plane. The application reported an original and a reflected instance for each muscle.

The first raised guide failed before the profile edit. All 426 material samples from the original underlying oblique lay on the skeletal guide within the acceptance tolerance of 0.000004113 project units. All 426 exact reflections exceeded that tolerance. The median distance to the guide was 0.026674 and the maximum was 0.062843. After increasing the underlying profile by 20%, the measured base distances were unchanged. The skeletal guide remained current, the first raised guide reported the mirrored-support error and the second raised guide waited. The accepted Final Skin kept its topology and reference, with zero vertex displacement on either side. A bilateral Final Skin update remains unqualified on this fixture.

![Measured cross-section and distances for the reflected underlying oblique](evidence/layer-n-045/bilateral-oblique-support.png)

#### Skeletal guide symmetry

Reflecting the saved layer-0 mesh across the project's Y = 0 plane and measuring each point against the nearest triangle of the original surface put 12,996 of 13,009 vertices and 25,995 of 26,014 triangle centroids outside the VCP tolerance. Median reflected-vertex distance was 0.004905 project units and the largest sampled distance was 0.146145. All 24,140 corresponding vertices of the 26 paired bone sources reflected exactly. The six unpaired skeletal meshes had measurable differences under self-reflection, including the ribs and sacrum. The AVBD recipe supplies ordered skeletal stages with independent physical inputs for mirrored instances. These observations do not isolate the amount of guide asymmetry introduced at any particular stage.

An in-memory control kept the authored oblique side of the accepted guide, cut it at Y = 0, placed its cut boundary on the plane, and reflected and welded the triangles with reversed winding. The closed control had 26,170 triangles. The production mirrored-support check accepted both sets of 426 oblique samples on that surface. The maximum nearest-triangle distance on either side was below 9 Г— 10вЃ»В№вЃ¶ project units. This check exercised the lower support only. Across all 52,414 bone vertices, 16 previously enclosed vertices fell outside the control by more than tolerance (14 ribs, one sternum, one coccyx). Bone enclosure and exact guide symmetry therefore require separate checks.

![Transverse section through the skeletal guide with its reflection overlaid](evidence/layer-n-045/skeletal-guide-symmetry.png)

#### First loss of skeletal guide symmetry

Replaying the first two SCP steps from **Layered obliques.anthroforge** with the packaged 0.4.5 worker isolates the first loss of surface symmetry at the root isotropic remesh. This replay used the saved project's capture, normalization and settings, an empty checkpoint history and the original first two recipe entries. The worker accepted the root in four frames and the second SCP in three, matching the saved stage receipts.

Each row measures the distance from a vertex reflected about the project's Y = 0 plane to the nearest triangle on the same stage. The comparison uses the final project's VCP tolerance of 0.000004113 project units throughout.

| Root stage | Reflected vertices outside tolerance | Median distance | Maximum distance |
| --- | ---: | ---: | ---: |
| Raw Qhull | 0 / 596 | 0.00000073 | 0.00000327 |
| Padded hull | 0 / 820 | 0.00000065 | 0.00000327 |
| Isotropically remeshed seed, before AVBD | 339 / 460 | 0.007609 | 0.092323 |
| Accepted after AVBD | 460 / 460 | 0.006148 | 0.074379 |

Triangle-centroid measurements gave the same stage boundary. All 1,636 padded-hull centroids passed and 702 of 916 remeshed centroids missed. In the ordinary root path used here, the native remesher applies five isotropic iterations over the whole hull, with a target edge length and patch boundary constraints. It receives no mirror plane or left/right edge correspondence. The triangulation can therefore approximate a curved region differently on each side. [Root seed builder](../../src/anthroforge/avbd_runtime/root_seed.py) and [enclosure stage runner](../../src/anthroforge/avbd_runtime/enclosures.py).

A control replaced the root SCP with the convex hull of its points and their exact reflections. All 1,162 reflected padded-hull vertices had zero measured distance and all triangle centroids were within tolerance. After the same remesh, 333 of 446 reflected vertices exceeded tolerance before AVBD. The root remesh alone can introduce the mismatch even with symmetric input geometry.

A separate control tested exact input connectivity as well as geometry. An ellipsoid was formed from one triangulated half and its exact Y = 0 reflection, sharing the seam vertices and reversing reflected face winding. All 738 input vertices and all 1,472 triangles had verified partners. Running the packaged `sphere-isotropic` operation directly with target 402 produced 493 vertices and 982 triangles. Zero output vertices or triangles had reflected partners within 10вЃ»В№вЃ° project units. The maximum reflected-vertex distance to the opposite surface was 0.01555. This test isolates the remesher from Qhull and AVBD.

The discrepancy also reaches the eventual muscle footprint early. Of 426 samples on the final original oblique, 273 lie on guide triangles attributed solely to the second SCP. Projecting those 273 positions onto the accepted two-SCP envelope, then reflecting the projected points, gave 273 misses on that early envelope, with median distance 0.020968. In the finished project, 98 of the 426 have exactly mirrored nearest SCP geometry and equal measured clearance to it on both sides (within 10вЃ»В№вЃ°). All 98 still miss the opposite guide surface, with median distance 0.023947. Across the whole finished footprint the median is 0.026674. The two-step replay locates the first loss and an early local mismatch. It does not apportion the final distance among the remaining 56 iterations.
