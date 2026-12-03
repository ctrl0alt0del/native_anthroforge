# AnthroForge 0.4.5

The Windows portable build is in `dist/0.4.5/AnthroForge.dist`. Its corresponding source archive is `dist/AnthroForge-0.4.5-source.zip`. The application writes project schema 12 and checks the VCP format before adopting a project.

## Guiding surfaces

Layer 0 encloses the skeleton. Each muscle is drawn on one explicit support layer and contributes to the next. Final Skin uses the highest layer. Mirrored muscles can snap reflected landmarks back onto the guide. Compatible mirrored skeletal patches share a solve. The Guide tab provides both a project-wide patch remesh density and an override for a selected SCP and its mirrored instances. The initial root vertex count is independent.

The delivered Windows app rebuilt the 58-SCP sternum-edit project with project density 1.25× and clavicle density 2×. Layer 0 finished current with no warnings. The Guide panel was exercised by changing selection and clearing an override. The 49 focused application tests passed, including persistence, undo and checkpoint handling. The portable AVBD manifest verified 8,557 files and its private interpreter loaded 1,168 modules from the bundle. See the [Guide workflow](../skin_workflow.md) and [layer qualification](layer-n-guides-045-implementation.md).

At release close, 48 tests covering layer lifecycle, boundaries, VCP batching, patch density, SCP policy, checkpoints and skeletal enclosure passed. The repository-wide static checks remain open. Ruff reported 375 lint findings and 165 files that needed formatting. Strict mypy reported 614 errors.

## Fiber assembly and editing

An imported standalone fiber keeps its captured support geometry when the project is saved and reopened, so its path can be edited again. Several source supports can map to one destination SCP. Matching references merge, while distinct roles and mirrored instances remain separate. A support that becomes both included and excluded is rejected. A source fiber can bind to a mirrored SCP, and the mirrored fiber remains read-only.

## Exact guide curve performance correction (2026-12-03)

MMP curve evaluation now stops at the existing destination bound instead of propagating
over the whole guide. The version remains 0.4.5. On the supplied 13,009-vertex layer-0
surface, 48 pairs repeated five times improved from a 267.36 ms median to 41.38 ms (6.46x).
Short paths improved from 265.06 ms to 0.625 ms. All 240 coordinate arrays match the
original exact paths, and all 30,240 supporting spans pass containment checks.

The native suite passes 4/4. The relevant Python selection passes 18 tests; nine broader
guide failures also reproduce with the original DLL. The full development gate stops at
374 unrelated lint findings. The relocated complete package passes native loading,
four-curve creation/save/reopen and normal desktop smoke with no warnings. Its unchanged
executable uses the rebuilt native library; the independent AVBD runtime is retained.
See [the correction record](mmp-target-stop-045.md) for evidence and delivery status.

## Numerical source recovery

The complete AVBD source snapshot is inside the release source archive at `anthroforge/avbd-runtime/avbd-sources.zip`. Its SHA-256 is `5a4e031df8b6f1e144971324931c0d9e227155dd6bacada3c6c8efeb709a96ec`.

The [runtime patch](avbd-runtime-045.patch) also recovers the changes from the 0.4.3 AVBD snapshot with SHA-256 `32c3c7881a85e008b205fc300c2013d2204e1932cf2922d67e1f17c5c7a18392`. Apply it from the extracted `avbd/` directory with `git apply --binary <path-to-patch>`. Applying the patch and comparing the results to 0.4.5 reproduced every changed source file byte for byte. The package includes the numerical binaries and their runtime manifest.
