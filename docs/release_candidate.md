# Windows portable builds

Open [Branch Builds.cmd](<../Branch Builds.cmd>). **Main** builds the tip of `origin/main`. Its Commits tab shows commits main lacks across local and remote branches active in the last 21 days. **Current branch** builds the committed tip of the worktree containing the launcher. Its Commits tab shows commits on `origin/main` that the current branch lacks, including older commits. A detached worktree offers Main only. The window fetches on launch, on Refresh and once per minute while idle. Comparison uses Git ancestry, so squash merges and cherry-picks can leave the original commits visible.

Both sources use the nearest published release tag on main’s first-parent history. Tags may be named `0.4.6` or `v0.4.6`. Later main commits inherit that version until the next release tag. The window displays the version and commit. Build actions use a private checkout of that commit. Quick and Full replace the primary project’s `dist/<version>/AnthroForge.dist` and `dist/AnthroForge-<version>-source.zip`. Building the other source for the same version updates that same installation. The progress bar reports build stages and the Build log contains compiler output.

| Action | Work performed |
| --- | --- |
| **Quick build** | Reuse the selected branch's dependency environment, CMake and compiler outputs. Package the portable app and source archive. Run no tests, acceptance launches or RC qualification. The first build of a branch populates its cache. Selecting an already installed, recorded commit returns immediately when its executable and source archive are present. |
| **Full build** | Create a fresh checkout, rebuild, run native CTest, the complete default pytest suite and relocated desktop acceptance, verify the artifacts and install only after qualification passes. The qualification receipt and raw results identify the branch and commit. |
| **Rebuild dev binaries** | Compile the selected source with the Windows development CMake preset in a fresh build directory. Replace the primary project’s `build/dev/bin` after successful compilation and retain the previous directory at the path printed in the log. This action runs independently of portable packaging and qualification. |

Quick and Full use an explicit `AF_AVBD_BUNDLE` or `AF_AVBD_SOURCE` when provided. Otherwise Branch Builds looks for the solver in the selected version’s installed portable. On the first build of a version, it searches earlier published releases on main’s first-parent history, starting with the nearest. Packaging checks the previous bundle’s manifest and file hashes before reuse. A machine with no installed solver needs one of the two explicit inputs.

Install CUDA 12.8.1 with its top-level `LICENSE` in the primary checkout’s `.tools/cuda-12.8.1/toolkit`, or point `AF_CUDA_ROOT` at that SDK for fresh builds. Quick can reuse a CMake cache configured with a different toolkit location. Both modes now use the CUDA compiler path recorded by the attachment build to locate the matching notice. The previous lookup always used the requested SDK directory, which could disagree with the cache. A missing notice stops the build before portable app compilation and reports the expected path.

`tools/package.ps1` runs Quick from published main. For a formal main-only RC with qualification and promotion as separate commands, use the procedure below.

## Cut and qualify a candidate

1. Integrate the intended fixes and their regression tests into the project's `origin/main` through the normal review workflow. Check out that commit. Pending tracked or untracked work prevents qualification. A feature worktree can still produce development packages under `build/portable/`.
2. On the Windows release machine, use Python 3.12, Git, uv, the project's Visual Studio/LLVM and Qt SDK, the CUDA 12.8.1 toolkit, and an interactive desktop. Set `AF_AVBD_BUNDLE` to the qualified private runtime, or `AF_AVBD_SOURCE` to the qualified solver checkout with its build products. When using both, the packaged bundle supplies the attachment build headers and the checkout supplies source-run worker tests. Set `AF_QT_SDK` and `AF_CUDA_ROOT` if the matching SDKs are outside the checkout's standard locations.
3. Pick a new, short directory on a volume with room for the clone, native builds, standalone app, relocated test copy and source archive. The release directory needs additional space for the incoming and previous deliveries. The following commands use an example RC directory.

```powershell
python tools/release_candidate.py check
python tools/release_candidate.py qualify E:/rc/046-01
```

The preflight queries `refs/heads/main` on the configured project origin. A stale checkout lists missing upstream commits. A checkout ahead of upstream must land first. An unavailable remote blocks the cut. The check uses Git ancestry and exact commit equality. [Git remote references](https://git-scm.com/docs/git-ls-remote) · [Git ancestry checks](https://git-scm.com/docs/git-merge-base)

The qualifier creates a detached clone, installs locked dependencies, and rebuilds the application native, viewport, profiler, and CPU/CUDA attachment code into fresh directories. It packages the app and archives tracked candidate files alongside the build's dependency headers and AVBD source bundle. A byte-verified copy in a path containing a space supplies the acceptance binaries.

| Required evidence | What must pass |
| --- | --- |
| `native.xml` | CTest from the fresh Windows native build, with tests actually executed. |
| `pytest.xml` | The project's complete default pytest selection against the relocated native and attachment binaries. The MMP near/far test, retained support persistence, support alias mapping, and mirrored support assignment must each execute and pass. An absent, skipped or failed required case blocks the RC. The project's opt-in ROUTED suite remains a separate workflow. |
| `portable/portable-check.json` | The relocated executable passes the existing minimal-environment CLI, native-load, rendering and Windows desktop checks. Doctor must report the requested application version and the native DLL inside that same copy. |
| `test-inputs.json` and `qualification.json` | SHA-256 fingerprints cover every application file and the companion ZIP. The packaged identity names the clean commit. Packaged first-party DLLs and the skeletal audit executable match the fresh build outputs. The source ZIP passes its CRC check. |

Retain task-specific performance or GUI evidence when a change requires it. For a regression that should block future releases, commit its test with the fix. Add a release-critical test to `CANARIES` in `tools/release_evidence.py` when its disappearance or deselection must itself fail qualification. The MMP test measures near versus far propagation on the same machine.

## Promote the qualified files

```powershell
python tools/release_candidate.py promote E:/rc/046-01
```

Run from the same clean revision. Promotion verifies the receipt and evidence, copies the qualified payload to the destination volume, then queries upstream again immediately before replacing files. If `main` moved, qualify its new tip in a fresh RC directory. If an artifact differs, start a new RC. Editing the receipt invalidates its role as the qualification record.

Promotion installs and rehashes `dist/<version>/AnthroForge.dist` and `dist/AnthroForge-<version>-source.zip` in the primary Git checkout. Its installed record is `dist/<version>/qualification.json`. Sibling user projects and other versions are preserved. Keep the RC directory for the build transcript, raw reports and acceptance captures. A release report identifies the version, commit, automated and desktop outcomes and installed location.

## Failed or interrupted delivery

A failed build or test produces no qualification receipt. Inspect the failed stage and its log, fix the cause and cut a fresh candidate. Development packaging and archive commands refuse direct writes into a checkout's release directory.

Promotion serializes writers and keeps the previous package, archive and receipt under `dist/.rc-history/`. A verification or replacement failure restores the previous delivery. If a running app holds a file open, close it normally and retry the qualified promotion. A process termination or failed rollback can leave `dist/.rc-promotion.lock`. Its contents identify the transaction directory. Stop other publishers, inspect its `next/` and `previous/` alongside the installed receipt, reconcile the app and archive as a pair, then clear the lock and retry. Preserve all three locations until recovery is verified.

The gate runs on the trusted local release machine. Repository hosting permissions and access to the installation drive are administered separately.

## Building the 0.5.4 guide runtime

The original 0.5.3 bundle lacks the expanded solver and contour remesher.
From an x64 MSVC developer prompt with CMake, Ninja, CUDA 13.0 (CUDA_PATH)
and Python 3.12 with libigl 2.6.3, run the following from the repository.
Use an unused work folder outside the tracked tree. The third argument holds
CGAL-6.1.1/include and boost_1_89_0. The tested solver target is CUDA SM 89.

    python tools/guide_runtime.py <0.5.3-runtime-avbd> <fresh-work-folder> <boolean-headers>

Set AF_AVBD_BUNDLE to the resulting bundle directory for Branch Builds.
Source runs can select the same directory with ANTHROFORGE_AVBD_RUNTIME.
The builder verifies the base archive, applies the tracked CUDA patch,
compiles the two executables, archives the actual sources and hashes all staged
files. The manifest retains the upstream revision and records the patch digest.
Keep the bundle and build inputs outside Git.

## Resident guide collision search

Quick and Full packaging use [guide_candidates.py](../tools/guide_candidates.py)
to upgrade an existing batched guide bundle in a staging directory. The first
build verifies the bundle, applies the tracked [solver patch](../tools/avbd_candidates/solver.patch)
and [page implementation](../tools/avbd_candidates/candidate_page.cuh), and
compiles the resident solver with the release CUDA toolkit. The replacement
archive contains the actual solver inputs. The manifest records their patch
digest in `candidate_patch`. Subsequent builds reuse a verified matching bundle.
For a different patch revision supply the original batched runtime through
`AF_AVBD_BUNDLE`. Packaging leaves the input runtime unchanged.

To run the CUDA regression test from an x64 MSVC developer prompt, set
`AVBD_HEADERS` to the updated archive's extracted
`avbd/tools/experiments/avbd_envelope` directory. Run these commands from
the repository root with the CUDA toolkit and compiler on the path.

    nvcc -arch=sm_89 -std=c++17 -DAF_DYNAMIC_RADIUS -DAF_QUERY_TWO_PASS=1 -DAF_CUDA_MIXED=0 -DNOMINMAX "-I%AVBD_HEADERS%" tools/avbd_candidates/test_candidate_page.cu -o build/page_test.exe
    build\page_test.exe
