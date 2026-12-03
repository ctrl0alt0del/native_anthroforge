# Parked experiment: whole-subtree SCP batching

**Decision, 2 December 2026.** Keep the app's SCP guide builder incremental. It checkpoints the accepted guide, material state and contact history after each singleton or authored Follow Geometry mirror pair. [Production pair qualification](../../../docs/tasks/evidence/layer-n-045/mirrored-pair-release.md) covers the incremental path. A later edit can resume at a matching prefix. Revisit whole-subtree batching when a proposed edit path can be compared with that behavior on a real project.

## What the prototype preserves

The proposed unit of work is a maximal connected subtree whose SCPs share the same effective Follow Geometry or Fill Region mode. A change of mode starts another batch. Mirrored physical instances participate in their owner's batch. Batch size has no numerical cap.

The tested case was one cold Follow subtree rooted at Spine, containing 32 authored SCPs and 26 mirrored instances. The worker builds a bounded hull for each physical input, unions all hulls, checks that the union is connected, wraps its exterior once, then runs AVBD once. The final audit uses the 58 original SCP meshes separately. The cold solver receives their triangles together as one collision object. The 13,009-site benchmark setting was chosen to match the incremental guide's density. [Capture](subtree_capture.py) В· [Hull construction and union](subtree_cells.py) В· [Replay](subtree_replay.py) В· [Enclosing remesher](subtree_wrap.cpp)

On the RTX 4080, the cold batch took 62.2вЂ“63.8 seconds against 249.8 seconds for the incremental numerical control. All three batch runs produced identical coordinates and triangles. In the profiled 63.71-second replay, preparing and padding every hull took 0.55 seconds, remeshing took 2.85 seconds, and AVBD took 59.83 seconds. Caching hulls alone leaves the main cost of an edit in the solver. [Run receipts and mesh hashes](../../../docs/tasks/evidence/layer-n-045/scp-whole-subtree.json) В· [Stage timings](../../../docs/tasks/evidence/layer-n-045/scp-whole-subtree-timing.json) В· [Front comparison](../../../docs/tasks/evidence/layer-n-045/scp-subtree-vs-global-front.png)

The single global convex hull was a comparison. After AVBD it enclosed 7.92 times the incremental reference volume. Small fixed-width batches measured the cost of overlapping edits and serial retries. Separate six-input Fill trials compared connecting each parentвЂ“child pair with filling across a whole fork. The whole-subtree runner currently accepts a single Follow component with uniform settings. [Batch controls](../../../docs/tasks/evidence/layer-n-045/scp-batch-pressure.json) В· [Fill trials](fill.py)

## Where to resume

Compare a single-SCP edit in the 58-input project with the existing incremental checkpoint path. Record time from edit to accepted guide, the work repeated, and the geometric difference from rebuilding the edited project. Include an edit within a batch and an edit at a Follow/Fill boundary before proposing integration. Attached subtrees, preserving the surrounding guide and its warm state, and resuming subsequent batches on the correct incoming guide remain open.

A guide point can have multiple physical SCP contributors. The discussed design keeps source identities on the inputs, assigns contributor sets to points after remeshing, and carries them through AVBD. This prototype has no per-point contributor transfer. Batch-boundary checkpoints and reusable per-SCP hulls were also design options; the timing evidence above is for cold builds.

## Restore and replay

The local Git tag `research/scp-subtree-batching-0.4.5` preserves the experiment files, tests and evidence. The runnable application baseline is the matching 0.4.5 source distribution and packaged numerical runtime. To restore outside the original worktree, extract `dist/AnthroForge-0.4.5-source.zip` into a scratch directory, then overlay the tagged experiment paths at its extracted `anthroforge` root. From a checkout of this repository:

```powershell
git archive --format=tar -o "$trial/batching.tar" research/scp-subtree-batching-0.4.5 -- tools/experiments/scp_guide_batches docs/tasks/evidence/layer-n-045 tests/test_scp_batch_study.py
tar -xf "$trial/batching.tar" -C "$trial/anthroforge"
```

Use the 0.4.5 Python environment. Set `$project` to `dist/0.4.5/Layered obliques.anthroforge` and `$dist` to `dist/0.4.5/AnthroForge.dist`, both absolute. From the restored source root in an LLVM Visual Studio development shell, set `$cgal` and `$boost` to the CGAL 6.1.1 and Boost 1.89 include roots used below. Each capture and replay take a new output directory.

```powershell
$study = (Resolve-Path tools/experiments/scp_guide_batches).Path
$env:PYTHONPATH = (Resolve-Path src).Path
$runtime = Join-Path $dist 'anthroforge/_runtime/avbd'
clang-cl /nologo /EHsc /bigobj /O2 /std:c++20 /DNDEBUG /DCGAL_DISABLE_GMP=1 /DCGAL_NO_GMP=1 "/I$cgal/include" "/I$boost" "$study/subtree_wrap.cpp" "/Fo$trial/subtree_wrap.obj" "/Fe:$trial/subtree_wrap.exe"
python -m tools.experiments.scp_guide_batches.subtree_capture $project $dist "$trial/capture"
Push-Location $runtime
& "$runtime/python/python.exe" -I -B "$study/subtree_replay.py" $runtime "$trial/capture" "$trial/whole" wrap0.85 13009
Pop-Location
```

The expected SHA-256 for the captured `bones.bin` is `c3fbe156a2acd61e132aafb915c7f75b3bedac54b6c09b2523e724d16deafb7a`. The accepted result contains 26,276 triangles. The `qualified` case in the run receipts has the expected hashes for both output buffers.
