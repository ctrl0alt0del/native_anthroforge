# Attachment regression fixes in 0.4.6

The [subsequent guide-margin measurements](guide-penetration-margin-046.md) supersede this build's strict bone-crossing outcomes for guide edits.

The comparison used the pre-refactor source at `4122ddb0`, the first delivered 0.4.6 archive and the subsequent weighted-guide release. All three could open the original fixtures. Five behaviors required corrections in the weighted release.

| Reproduction | Previous result | Corrected behavior |
| --- | --- | --- |
| Deform a Boolean thumb's material chart while retaining its indices | The child rotated 21.54° away from the pre-refactor result and moved 0.00931 model units | The material chart supplies the frame axes and position. The anonymous frame-pair executor applies the hierarchy and child offset. The 16 matrix entries match the original solver to floating-point precision. |
| Duplicate an attached SCP subtree and reopen it | The copied child's material domain still identified its original parent. Evaluating it failed. | The duplicate remaps the verified producer identity for internal links, keeps all captured frame parameters and checks its own parent's domain. |
| Move a small SCP out of a larger one, then edit its scale through a shortcut | Sparse guide support left part of the moved bone outside the shell. Ten previously passing shortcut workflow tests reported scheduler errors. | A failed containment check can trigger an enclosure fit for an originally nested source. Each candidate uses the same guide indices and undergoes the complete audit. |
| Change a parent with a healthy child and a sibling carrying damaged triangle indices | One invalid record aborted both branches | Gathering records the failure on its owner. Dependency waves block that branch's descendants. A healthy sibling still receives its resolved pose. |
| Translate all 58 physical sources by 0.1 model units | 3,980 of 12,199 guide points moved too far. One moved 4.8763 units. | The guide follows shared rigid motion once. The existing weights combine the remaining frame displacements. |

## Common motion and saved guides

New weighted captures store the world frame of each physical instance. The guide adapter extracts the rotation and translation between capture and evaluation. For earlier weighted captures it estimates each support's rigid motion from up to 32 retained reference points and their evaluated positions. A support with too few independent points can provide a translation estimate only.

Each support predicts the movement of six reference points around the guide. For each coordinate, the adapter takes the value closest to zero within the middle interval of those predictions. It then fits a proper rigid transform to the six results. This reproduces a common rotation and translation, leaves a stationary majority stationary, and preserves independent orthogonal translations of two supports. For mixed motions the choice of common motion is a consensus policy. CPU and CUDA continue to run the same numerical frame pairs and weighted reductions. Single-frame legacy definitions keep their existing evaluation rule.

## Enclosure after a nested source moves

The first candidate always comes from ordinary attachment transport. If containment fails, the adapter checks the source bounds recorded at capture, including mirror instances. Earlier weighted projects can supply source geometry and world frames from their last accepted guide payload. A correction requires each source box to belong unambiguously to one connected guide component and at least one originally nested family to have changed relative extent.

For each affected component, a monotone piecewise-linear map along each axis carries the original families' extents to their current extents. The fit keeps the canonical vertices and faces. If surface corners still cross, the adapter tries clearances of one eighth, one quarter and one half of the local edge length along the fitted vertices' normals. Every attempt is checked against both raw bones and minimum-thickness obstacles, including shell closure, degeneracy and self-intersection. If the candidates fail or the bounds are ambiguous, the last accepted guide remains visible and the failed job reports the reason. This fit addresses the nested-source case. The guide can still reject edits elsewhere in the anatomy.

## Validation entry points

- `tests/test_attachment_refactor_regressions.py` covers material axes on CPU and CUDA, a reflected anisotropic parent, damaged branches, subtree duplication after save/reopen and the nested guide's canonical topology and audits.
- `tests/test_shortcut_retained_bindings.py` and `tests/test_shortcut_attachment_edits.py` exercise gestures, direct edits, driver changes, update modes, undo/redo and save/reopen through the application.
- `tests/test_guide_shared_motion.py` applies a common rotation and translation to newly captured and previously saved weighted definitions on both backends. `tools/check_multiple_attachments_portable.py` checks independent weighted movements and history in the standalone executable.

The final focused source run passed **131 of 131 tests**, including all 11 original retained-shortcut tests and all six shortcut-policy tests. A previous run hit a five-second fixture timeout while constructing a third SCP. The timed test passed in isolation and in the full focused run with its original deadline.

On the 58-SCP inventory, CPU and CUDA both transported all 12,199 guide points under a common 0.1-unit translation with maximum coordinate error below 3 × 10⁻¹³. Separate +10% Sternum and Little_Toe edits reproduced their archived candidate coordinates within 1.8 × 10⁻¹⁵ on both backends. Their containment checks still correctly declined publication. The strict checks found 56 outside vertices for the Sternum edit and three for the Little_Toe edit.

On the original Humerus inventory, increasing length 5% via direct scale moved the origin by less than 2 × 10⁻¹⁵ model units and changed the attachment gap from 0.04043 to 0.04734. The shortcut moved the origin by 0.14826 and retained the gap of 0.04043. The inventory's older guide separately reported that it needed an explicit build to capture guide bindings.

Direct SCP transforms continue to establish the edited child pose. Shortcut retention and backsolve continue to follow their configured policies. The separate legacy-guide tree-edit routing issue was excluded from this change.
