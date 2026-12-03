# Layer-0 SCP batches and mirrored extrusions

Study on the 0.4.5 **Layered obliques** project. The saved guide uses Follow Geometry for all 58 physical SCP inputs. The replay used its geometry, order, normalization and numerical settings. Two isolated six-SCP subtrees from the same project were also run as Fill Region to exercise the two proposed meanings of a fork. The saved project and desktop package were read-only.

## One batch for a whole connected subtree

Batch membership follows the authored tree. Start at the root of an unassigned subtree, include each connected descendant with the same effective Follow or Fill mode, and start a new batch at each mode change. The number of physical inputs imposes no cap. The earlier pair and four-input experiments partitioned these components further and measure a different strategy.

On the 0.4.5 **Layered obliques** project, all 32 authored SCPs belong to the Spine-rooted Follow component. Its 26 mirrored instances bring the batch to 58 physical inputs. The cold-start experiment constructed one bounded hull per physical input with the project's native root and child padding routines, performed one Boolean union, remeshed its whole exterior with one CGAL alpha wrap, and called the packaged AVBD solver once. Four CPU workers prepared the hulls for the same batch. The exact union and its wrap each had one connected component. A disconnected union fails this prototype's admission. [CGAL alpha wrapping](https://doc.cgal.org/latest/Alpha_wrap_3/)

| 58-input Follow experiment | Time through validation | AVBD calls | Accepted triangles | Enclosed volume |
| --- | ---: | ---: | ---: | ---: |
| Sequential reference | 249.8 s | 58 | 26,014 | 267.77 |
| Authored pairs | 131.1–143.7 s | 33 | 24,394 | 267.92 |
| Whole subtree, local hulls, comparable density | 62.2 s, 62.4 s, 63.8 s | 1 | 26,276 | 262.01 |
| Whole subtree, local hulls, coarser wrap | 42.6 s | 1 | 11,100 | 253.24 |
| Whole subtree, single global convex hull at comparable density | 7.5 s | 1 | 27,616 | 2,120.81 |

![Front view of the two accepted 58-SCP guides at the same scale](evidence/layer-n-045/scp-subtree-vs-global-front.png)

The local hulls leave gaps under the arms and between the legs. The global hull spans both spaces. Each image uses the accepted post-AVBD vertex and face buffers verified against the benchmark hashes. [Three-quarter view](evidence/layer-n-045/scp-subtree-vs-global-quarter.png)

At comparable density, all three local-hull runs reproduced mesh positions and triangle indices byte for byte, including a fresh project capture. Preparation took 3.35–3.36 seconds. The native AVBD calls each accepted four frames on the first attempt. The final audit checked the enclosure against all 58 original SCP meshes as separate inputs and found a closed shell with zero outside SCP vertices, crossings, self-intersections or degenerate triangles. Compared with the saved sequential surface, the volume was 2.15% smaller. Bidirectional vertex-to-triangle distance was 0.058 project units at the median, 0.387 at the 95th percentile and 1.267 at the maximum. Timing covers the numerical stages through validation, excluding app startup, project I/O and checkpoint publication.

The packaged solver expects a parent checkpoint when it sees multiple collision objects. For this cold-root experiment the solver received every original triangle in one collider with separate vertex index ranges for each SCP. The native final audit received all 58 separate colliders. An attached subtree with an existing guide, per-SCP face provenance, and a mixed Follow/Fill project need their own qualification. This experiment does not install a scheduler in the app.

Two alternatives retained the sequential local extrusion geometry while deferring all tightening. Feeding raw joins forward failed at physical input 5. Keeping the usual local remesh at each input failed at input 16. On the union of all bounded hulls, direct Geogram remeshing produced open or nonmanifold edges. The enclosing alpha wrap passed the same native checks. A literal single whole-body convex hull at the project's initial 402-site budget failed remesh admission. At comparable final density it passed and enclosed 7.92 times the reference volume.

[Full-subtree measurements, hashes and native audits](evidence/layer-n-045/scp-whole-subtree.json) · [Capture](../../tools/experiments/scp_guide_batches/subtree_capture.py) · [Performance replay](../../tools/experiments/scp_guide_batches/subtree_replay.py) · [Whole-subtree wrap](../../tools/experiments/scp_guide_batches/subtree_wrap.cpp)

To reproduce, compile the standalone wrap executable in a Visual Studio LLVM development environment with the repository's CGAL 6.1.1 and Boost 1.89 include directories. Place the resulting executable next to the fresh stage directories under `$trial`. Run the capture with the source environment and the replay from the packaged AVBD runtime directory.

```powershell
$study = (Resolve-Path tools/experiments/scp_guide_batches).Path
$runtime = Join-Path $dist 'anthroforge/_runtime/avbd'
clang-cl /nologo /EHsc /bigobj /O2 /std:c++20 /DNDEBUG /DCGAL_DISABLE_GMP=1 /DCGAL_NO_GMP=1 "/I$cgal/include" "/I$boost" "$study/subtree_wrap.cpp" "/Fo$trial/subtree_wrap.obj" "/Fe:$trial/subtree_wrap.exe"
python -m tools.experiments.scp_guide_batches.subtree_capture $project $dist "$trial/capture"
Push-Location $runtime
& "$runtime/python/python.exe" -I -B "$study/subtree_replay.py" $runtime "$trial/capture" "$trial/whole" wrap0.85 13009
Pop-Location
```

## Fill Region at a fork

| Accepted regional guide | Parent–child cells | Whole-subtree hull | Additional volume |
| --- | ---: | ---: | ---: |
| Hand | 4.1889 | 5.3442 | 27.6% |
| Forefoot | 2.9780 | 3.0852 | 3.6% |

Volumes are in cubic project units after AVBD. Each candidate includes the same six original inputs. The edge policy makes one convex cell per physical parent–child edge, unions the cells, then pads, remeshes and relaxes the union once. The whole-subtree policy builds one convex core over all members and runs the same remaining stages. Both trials used 0.085 regional padding and 400 target sites. Empty organizational nodes pass through to the nearest physical parent. A separately declared region or limb starts a new component.

![Geometry inputs and accepted Fill surfaces at identical poses](evidence/layer-n-045/fill-branches.png)

The hand retains notches under the edge policy. Whole-subtree Fill bridges the finger gaps. Both hand surfaces are single closed genus-zero shells. On the forefoot the edge policy leaves one through-hole and whole-subtree Fill closes it. Each result passed the native enclosure, crossing, self-intersection and degeneracy checks against its SCPs and regional core. Reflecting each accepted surface and reversing its triangles also passed against the six **actual mirrored SCP meshes** on the opposite side. These were isolated regions. A regional interface on an existing body still requires a compatible boundary and bilateral obstacle checks.

The authored choice is which gaps to fill. Parent–child Fill suits an author asking to connect each branch to its parent. Whole-subtree Fill suits an author asking for one compartment across the fork. Larger regions can use the second policy on a specifically declared subregion. Neither option was installed as a default. The existing staged regional worker uses explicit joint/family information. Treating consecutive siblings as an authored sequence would add an unsupported connection.

## Follow Geometry and batch membership

One global convex hull over the project's 52,412 indexed SCP vertices measured 1,992.84 cubic units. The saved Follow guide measured 267.77. Direct Qhull and incremental insertion into a single Qhull produced the same volume and the direct hull had 397 extreme points. Direct construction took a median 7.33 ms over five calls. Insertion across 58 sources took 651 ms over three calls. Hulling the union of per-source extreme points also produced 1,992.84. Those are hull-only measurements. A synthetic fork independently confirmed that the global hull occupied the entire between-branch probe while the local union left it empty. Equivalence here applies to a fixed point set. A workflow that relaxes the guide and re-hulls that changing mesh has different inputs at each step. [Qhull manual](https://www.qhull.org/html/qhull.htm) · [SciPy incremental hull API](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.ConvexHull.add_points.html)

The tree can identify a maximal connected component by effective Follow/Fill policy. In the prototype a limb boundary or distinct explicitly authored Fill owner also starts a component. Within Follow, the existing recipe order and ancestor dependencies are retained. The first source seeds the guide. A candidate group prepares local extrusions against one immutable accepted guide, checks retained vertex positions and face IDs/winding, joins disjoint replacements, and submits one warm AVBD solve against all accepted SCPs. Shared fixed boundary vertices are legal. Competing replacements of a parent face trigger ordered serial retry. The publication step preserves per-triangle source attribution. The driver records every retry reason.

| Full Follow replay | Solve count | Stage time | Accepted triangles | Volume |
| --- | ---: | ---: | ---: | ---: |
| Sequential control | 58 | 196.5 s | 26,014 | 267.7717 |
| Same authored SCP and its mirror | 33 | 133.5 s | 24,394 | 267.9153 |
| Up to four independent inputs | 49 | 195.0 s | 25,402 | 267.7366 |

The retained driver only retries recognized patch incompatibilities sequentially. Infrastructure and native solver errors surface to the caller. The original prototype allowed a Windows access error to change the grouping. [Full-run receipts and accepted mesh hashes](evidence/layer-n-045/scp-batches.json)

The sequential control reproduced every saved vertex and triangle exactly. The paired replay joined 25 of 26 mirror pairs, ran six singleton solves, and retried one overlapping pair sequentially. All 24,394 output triangles had source attribution. The four-input replay retried ten groups for overlapping face replacements. All three meshes were closed and passed the native intersection and enclosure checks. Stage times include local preparation, solve and native validation. They exclude application launch and product checkpoint persistence. The four-input run briefly shared the GPU with a separate replay. These single full-project timings are indicative. Three alternating comparisons on one frozen parent gave median 4.325 s sequential and 2.340 s joint for the first source pair. The two edits replaced 262 and 269 disjoint faces and shared 11 fixed boundary vertices.

An earlier full prototype run took 131.0 s with 34 solves, including a sequential retry after a transient Windows access error. Its different retry path produced 23,980 triangles. Accepted-wave boundaries affect the downstream guide. Geometry audits alone do not establish landmark compatibility. In the retained paired driver the median bidirectional vertex-to-triangle difference from the saved guide was 0.00473 units, the 95th percentile 0.02829 and the maximum 0.11768. After projecting the 426 original oblique samples onto the candidate, the reflected samples missed layer 0 by median 0.01538 units and maximum 0.06284. None met the project's 0.000004113 tolerance. This was a surface-distance probe. No VCP or GUI edit was performed.

For an edit-reuse test, a local SCP and its mirrored instance were enlarged by 2.5%. The first three recipe fingerprints stayed unchanged. Replaying the two edited inputs from that accepted prefix produced byte-identical vertex, triangle and contributor files to rebuilding the same five-input sequence from scratch. Both runs detected an overlap and took the serial retry path. This verifies prefix recovery for that case. Production cancellation, persisted wave checkpoints and publication during live edits still require integration.

### Where the batching time goes

The December 2 profiling series replayed the same 58 Follow Geometry inputs on an RTX 4080 and Ryzen 9 7900X3D. Each run started from the ordinary project root and kept the same physical input order, local hull/remesh settings, warm-start behavior and enclosure checks. The batch workers ran one after another. Times sum the wall time of the update waves, including failed preparations and retries. App launch, archive I/O and cleanup between waves are outside the timings. The 0.4.5 application still iterates over individual SCP steps. These measurements use its packaged numerical worker with an experimental scheduler.

| Schedule | Stage time | AVBD solves | Native frames | Discarded preparations | Time in discarded preparation |
| --- | ---: | ---: | ---: | ---: | ---: |
| One SCP | 249.8 s | 58 | 120 | 0 | 0.0 s |
| Each authored SCP and its mirror | 143.7 s | 33 | 69 | 1 | 1.6 s |
| Repeat of the same pair schedule | 131.1 s | 33 | 69 | 1 | 1.5 s |
| Up to four inputs, retry individually | 213.8 s | 49 | 103 | 10 | 33.6 s |
| Up to four inputs, retry in authored groups | 180.6 s | 32 | 67 | 10 | 35.9 s |

The four-input scheduler prepares each local extrusion against the incoming guide, with two CPU preparation workers. If two extrusions replace the same parent face the group cannot be joined. Of the nine four-input attempts, eight conflicted. The three-input group and one two-input group also conflicted. The ordinary fallback discarded the prepared patches and ran each input individually. Pair scheduling joined 25 of 26 authored pairs. The remaining pair retried individually and the six unpaired SCPs each ran once. An independent repeat of the pair schedule reproduced the accepted coordinates, triangles and source attribution byte for byte. The two pair runs reduced stage time by 42.5% and 47.5% against the 249.8-second control.

Changing only the retry policy recovered 33.2 seconds. On a conflict the diagnostic replay retried consecutive members belonging to the same authored SCP together, in original order. Each retry prepared from the current accepted guide. It retained the ordinary overlap checks and warm starts. It needed one fewer solve than pairing directly, but spent 83.1 seconds in joint patch preparation versus 46.4 seconds for direct pairs. The 35.9 seconds spent on preparations that were subsequently discarded accounts for most of that difference. All completed runs produced a closed envelope with zero detected self-intersections, outside SCP vertices, crossings or degenerate triangles. Accepted-wave grouping changes the output triangulation.

Device memory was sampled every 250 ms with NVIDIA SMI. Windows adapter dedicated/shared use was sampled every second. All four schedules peaked below 6 GiB of 16 GiB device memory. The native solver's peak owned allocation was approximately 1.72 GiB. The serial, paired and ordinary four-wide runs had 3, 5 and 2 contact-buffer spills respectively. The fastest of these three had the most spills. The measured conflict, retry and preparation costs explain the timing difference. The sampling does not resolve individual short-lived memory events. [NVIDIA SMI metrics](https://docs.nvidia.com/deploy/nvidia-smi/)

The initial four-wide replay was interrupted by a Windows access error while publishing a remesh. It was excluded and rerun from the root. The completed run retained exact per-wave reasons. [Timings, memory samples, schedules and mesh hashes](evidence/layer-n-045/scp-batch-pressure.json) · [Profiler](../../tools/experiments/scp_guide_batches/pressure.py) · [Subgroup retry experiment](../../tools/experiments/scp_guide_batches/subgroup_retry.py)

To reproduce the profiling series, capture the project using the preparation command below. Copy the three zero-based schedule arrays from the evidence file to that capture. Run each case separately with the packaged Python interpreter from the AVBD runtime directory.

```powershell
$probe = (Resolve-Path tools/experiments/scp_guide_batches/pressure.py).Path
$receipt = Get-Content docs/tasks/evidence/layer-n-045/scp-batch-pressure.json -Raw | ConvertFrom-Json
foreach ($mode in 'one', 'pair', 'four') {
    $schedule = ConvertTo-Json -InputObject $receipt.schedules.$mode -Depth 5 -Compress
    [IO.File]::WriteAllText("$trial/capture/$mode.json", $schedule)
}
Push-Location $runtime
foreach ($mode in 'one', 'pair', 'four') {
    & "$runtime/python/python.exe" -I -B $probe $runtime "$trial/capture" "$trial/profile-$mode" $mode
}
& "$runtime/python/python.exe" -I -B $probe $runtime "$trial/capture" "$trial/profile-subgroups" four --subgroups
Pop-Location
```

## Symmetric remeshing and AVBD

For an SCP passing a mirror rule, test the plane supplied by that SCP. For a receiving SCP, resolve the actual source/rule instance and use its ancestor's plane. A declared relationship identifies the pair. Each local copy also needs a corresponding parent boundary, matching supports in its domain of influence and the same material configuration. Leave unrelated parts of the incoming guide untouched. The first bilateral extrusion tested on the shipped parent had zero exact reflected matches among 52 boundary vertices at the project tolerance. A proximity weld there would silently move the incoming surface.

| Root remesh of the same padded geometry | Median native time, 7 runs | Paired triangles | Result |
| --- | ---: | ---: | --- |
| Full isotropic remesh | 24.76 ms | 0 / 916 | Closed |
| Canonical half and reflected copy | 11.60 ms | 874 / 874 | Closed |

Both used the same target edge length, five isotropic iterations and one relaxation step. Clip and indexed weld cost a further 1.58 ms and 0.92 ms in a separate observation. The center seam was allowed to resample in the plane. Protecting every short cut edge of the densely sampled initial seam failed the closed-edge check in this fixture. The join to an existing patch has a different requirement and retains its boundary IDs. In a second test one canonical hull and remesh produced 250 triangles, which were reflected and welded onto the opposite 28-vertex border of a synthetic sleeve. The surface closed with consistent orientation. All 84 original vertices and 112 sleeve triangles were preserved exactly, including an asymmetric region. The experimental join accepts explicit vertex correspondence and rejects mismatched seams. [CGAL remeshing](https://doc.cgal.org/latest/PMP_Remeshing/) · [Triangular reflection and weld](../../tools/experiments/scp_guide_batches/reflection.py)

The production CUDA AVBD stage preserved face indices but moved the paired root away from symmetry. With the project's root obstacle the 439 pair-position errors had median 0.00543 and maximum 0.02495. With an exactly mirrored inset obstacle they had median 0.00352 and maximum 0.03569. No vertex remained within project tolerance in either solve. Averaging reflected positions or copying one side on the accepted root produced exact coordinates and passed the native audits in these two small controls. Such an edit leaves velocities, contact history and material state unverified. A separate whole-body copy control put 16 enclosed SCP vertices outside. [Whole-body and root evidence](../mirroring_045.md)

The experimental solver assigns one position vector to each qualified vertex pair and reconstructs the partner displacement by reflection. Plane vertices move within the plane. Bilateral assembly includes cross-side coupling when an element spans the seam. The production CUDA worker continues to use the ordinary solver. The root and 58-input qualification below measures where the pair solver preserves symmetry and where the pipeline loses it.

### What published work supports

In this study, the StVK membrane reference is the set of three target edge lengths stored for each triangle. Inherited faces keep their parent lengths. New faces initialize them from the seed edges times the configured material length ratio, which defaults to 0.40. A reflection preserves lengths, so corresponding edges on mirrored triangles can share these values after accounting for the reversed winding. The current envelope solver requires no separate 3D rest surface. [Intrinsic material qualification](draft-skin-builder-boundary.md)

Giles, Diaz and Yuksel's AVBD performs an ordered, colored primal sweep followed by updates to constraint multipliers and stiffness. It retains contact information across frames. The paper provides hard constraints and contact handling. I found no tested mirror-patch mode in the AVBD paper or the Newton VBD documentation reviewed. Processing a reflected vertex in a later color can give it a different neighborhood state. The native envelope source assigns colors greedily in vertex-index order. This is a candidate cause of the observed drift. The existing replay measures the end of a solve and does not identify the first divergent operation. [AVBD, §4 and Algorithm 1](https://graphics.cs.utah.edu/research/projects/avbd/Augmented_VBD-SIGGRAPH25.pdf#page=6) · [Newton VBD solver](https://newton-physics.github.io/newton/1.8.0/solvers/vbd.html)

Wu et al. construct reduced deformation coordinates that preserve partial and nested mesh symmetries exactly and retain independent motion in other regions. Their results concern surface editing. Applying their representation to our AVBD shell and unilateral contacts is an engineering proposal. For an authored mirror pair, use one three-component position and reconstruct the partner in the SCP's resolved plane. A vertex welded to that plane has two independent tangential components. Unpaired vertices retain their ordinary three. Schedule the coupled pair as one block. [Real-Time Symmetry-Preserving Deformation](https://graphics.tudelft.nl/~klaus/papers/SymDef.pdf) · [Shell symmetry boundary conditions](https://doc.comsol.com/6.4/doc/com.comsol.help.sme/sme_ug_layered_shell.10.45.html)

For a plane through point `o` with unit normal `n`, let `R = I − 2nnᵀ`. Write `xL = q` and `xR = o + R(q − o)`. For the pair, `J = [I; R]` stacked vertically gives reduced gradient `Jᵀg` and reduced curvature `JᵀHJ`. Assemble each incident term once, including its cross blocks when both members participate. For instance a bending hinge spanning the centerline still needs both incident faces. The half-domain optimization can later evaluate a representative of two proven equivalent terms with the correct multiplicity. Plane and self-reflected terms must be counted once. The same equivalence check applies to rest metrics, loads, contacts and warm state before skipping opposite-side work. [VBD local energy minimization](https://graphics.cs.utah.edu/research/projects/vbd/vbd-siggraph2024.pdf#page=3) · [Conditions for physical symmetry](https://doc.comsol.com/6.3/doc/com.comsol.help.sme/sme_ug_modeling.05.084.html)

The contact limiter is a second point where paired motion can diverge. Chen et al. describe limiting displacement after an optimizer proposes a step. For the envelope's scalar step limiter, test both physical trajectories, take their smaller admissible fraction and apply that fraction to both displacements. Keep all physical contact rows during initial qualification, including self-contact across the plane. Reconstruct partner velocities by reflection and retain contact multipliers, stiffnesses and feature IDs for continued solves. The existing CUDA containment trial already reduces the allowed fraction across a group. Its scalar-weighted displacement cannot encode a three-dimensional reflection. Its grouped assembly and commit are a useful starting point for the pair implementation. [Divide and Truncate](https://ankachan.github.io/Projects/DAT/) · [AVBD warm starting](https://graphics.cs.utah.edu/research/projects/avbd/Augmented_VBD-SIGGRAPH25.pdf#page=6)

The numerical trials use the previously paired 439-vertex root and its symmetric inset obstacle, then the actual project SCP. The published methods supply the reduction and limiter principles. The measurements below come from the AnthroForge worker.

### Paired CUDA solver qualification, 2 December 2026

The root had 189 off-plane pairs, 61 center-plane vertices and 874 triangles. The experimental linear-bending skeletal worker colors complete bending stencils and assigns a GPU warp to each block. The two-sided variant accumulates each physical side's contributions. The one-sided variant doubles the representative's elastic and contact contributions and reflects its motion. Both keep cross-pair terms, run physical contact detection and history updates on both sides and apply the smaller admissible step of a pair. Full physical geometry remains available for enclosure checks. The experiment uses the saved project's Y mirror plane. The independent control reproduced the packaged worker's root coordinates byte for byte on both obstacles.

| Root obstacle | Two-sided cold | One-sided cold | Largest difference between variants, cold | Largest difference after one frame from the same warm checkpoint |
| --- | ---: | ---: | ---: | ---: |
| Exactly symmetric inset | 249 ms | 233 ms | 0.032885 | 0.001811 |
| Actual root SCP | 406 ms | 383 ms | 0.000530 | 0.000511 |

Cold times are medians of three interleaved runs per variant. All six paired cold runs per obstacle converged in four frames. Within each solve, mirrored coordinates agreed to within 3 × 10⁻¹⁶ project units. Across the two obstacles the ordinary independent solver produced maximum gaps of 0.03569 and 0.02495 respectively. The shared warm start retained all 439 vertices and all contacts (12,578 on the inset and 12,240 on the project obstacle). Every warm run passed native enclosure and intersection checks. Across ten fresh worker launches, vertices, triangle indices, material edge lengths, velocities and contact checkpoints matched the resident continuation byte for byte within each variant.

Before the first primal update on the exact inset, 13 of 189 pairs already had a reflected contact-gradient discrepancy above 10⁻⁸. The largest contact-gradient discrepancy was 1.25 × 10⁻⁵. The other gradient discrepancies stayed below 6.6 × 10⁻¹⁵. On the real root, the first contact gradients matched but the local contact curvature differed by up to 4.61. Keeping bilateral contact assembly and one-sided elasticity gave a cold maximum vertex difference from fully bilateral of 0.02404 on the inset and 0.0000797 on the actual obstacle. The trace locates an early difference. It does not establish the cause of every subsequent deviation.

| Complete Follow replay | Stage time | Reflected oblique samples within tolerance | Median gap | Maximum gap |
| --- | ---: | ---: | ---: | ---: |
| Ordinary independent solver | 116.0 s | 1 / 426 | 0.00913 | 0.05583 |
| Two-sided pair solve on eligible vertices | 126.0 s | 0 / 426 | 0.01278 | 0.04333 |
| One-sided solve and reflection on eligible vertices | 130.5 s | 1 / 426 | 0.01952 | 0.05731 |
| Two-sided with inherited root-owned patches | 128.7 s (one run) | 0 / 426 | 0.01433 | 0.04360 |

The first three rows are medians of two runs, with matching final vertex, face and source attribution files per variant. Each replay processed the same 58 physical SCP inputs in 33 solves using the same paired seed, local hull/remesh stages and mirror-pair batching. Times include preparation, solves and native validations and exclude app launch and persisted product checkpoints. The final meshes had different vertex counts (11,765, 11,900, 11,855 and 12,057 respectively), which also changes downstream work. The two main experimental paths took 8.7% and 12.6% longer than the matched control.

The main eligibility policy kept all root pairs. After the ribs extrusion only 47 geometrically paired one-rings were available. The conservative support filter released them all before that solve. All 47 were close to the spine, 41 had nonmatching closest-point support there, and none was within the measured 0.03 × frame-scale radius of the ribs. A second policy retained exclusively inherited root-owned faces, used both physical contact fields and excluded other unpaired SCPs using conservative per-triangle bounds. It retained 30, 19, 11, 5 and 1 off-plane pairs at input counts 2, 3, 5, 7 and 9 respectively. At input 11 there were zero geometrically eligible pairs. The two-sided solver can carry an intact patch across several additions. The current extrusion/remesh path supplies no matching neighborhoods for the later oblique region.

All four final shells were closed. The native audits found zero exterior SCP vertices, crossings, self-intersections or degenerate faces. Individual checks also passed for the six unpaired authored SCPs (spine, ribs, sternum, sacrum, pubis and coccyx). In the two-sided run the reflected rib- and sacrum-owned face center gaps reached 0.0655 and 0.0740 units respectively. For the oblique, the original samples were first projected onto each candidate guide, reflected in the actual project plane and checked with the production support gate. Every variant failed the approximately 0.00000412-unit tolerance needed to build the upper layer. The colored points below show the measured reflected gap on the actual guide patch. No higher-layer geometry was published.

![Oblique samples colored by measured distance to the guide](evidence/layer-n-045/paired-avbd-oblique.png)

The paired solver and symmetry-specific remeshing remain experiments. The selected design copies a resolved SCP counterpart in the same preparation batch and uses ordinary AVBD. Muscle counterparts use intrinsic placement on their own supporting layer. The failed oblique measurements above establish a failure of the old world-space placement. They do not measure the proposed surface mapping. The native experiment also sizes the contact-radius trace using the actual reduced color count. A partial patch required ten colors and exposed an overflow in the original diagnostic allocation when it used the full-mesh coloring. [Required SCP mirror rules](../mirroring_045.md#required-scp-mirror-rules-on-the-continuous-guide)

The study requires the configured native release build, its matching source checkout and an installed 0.4.5 distribution. Run preparation and the project audit from the 0.4.5 source environment. Run the project replay with the packaged Python and AVBD runtime as working directory. Each run takes a fresh output directory. Mode 0 is the matched control, 1 is the one-sided solve, 2 is bilateral and 4 also qualifies inherited root-owned patches.

```powershell
$study = (Resolve-Path tools/experiments/scp_guide_batches/paired_avbd).Path
$runtime = Join-Path $dist 'anthroforge/_runtime/avbd'
$auditor = Join-Path $runtime 'build/avbd-envelope/cuda-native/af_vcp_clearance_geometry.exe'
python -m tools.experiments.scp_guide_batches.paired_avbd.prepare $project $dist $trial
python "$study/build.py" $nativeSource $nativeBuild "$trial/native"
$exe = Join-Path $trial 'native/af_instant_solver_resident.exe'
python "$study/root_study.py" "$trial/root" $exe $auditor "$trial/solve-symmetric" "$trial/solve-real"
python "$study/restart_probe.py" "$trial/root" $exe $auditor "$trial/restarts"
Push-Location $runtime
& "$runtime/python/python.exe" -I -B "$study/project_study.py" $runtime "$trial/capture" "$trial/bilateral" $exe "$trial/solve-real" 2
Pop-Location
python -m tools.experiments.scp_guide_batches.paired_avbd.project_audit $project $dist "$trial/bilateral"
```

[Measured distances, timings, coverage, hashes and audits](evidence/layer-n-045/paired-avbd.json) · [CUDA experiment](../../tools/experiments/scp_guide_batches/paired_avbd/pair_kernels.cuh) · [Fixture and schedule tests](../../tests/test_paired_avbd_study.py)

### Reserving a destination before a source-only solve

Two independent prefix replays of **Layered obliques** started at the accepted parent of the clavicle and scapula pairs respectively. Each candidate reused the source's prepared, padded SCP hull, reflected it across the authored Y = 0 plane, reversed winding and used the native destination cut on the incoming parent. It recorded the replaced parent face IDs and the ordered boundary. This operation needed neither a counterpart Qhull nor a counterpart remesh. A separate, ordinarily prepared destination on the same frozen parent served as a control. The released AVBD worker ran on the source addition alone, with the previously accepted SCP inputs. Both source solves ran two frames. The seed's parent vertex/face ancestry and unchanged post-solve triangle ordering gave the reserved faces and boundary vertices on the solved mesh.

| Pair | Reserved faces retained | Reserved boundary vertices retained | Source → destination rim vertices | Post-copy result |
| --- | ---: | ---: | ---: | --- |
| Clavicle | 288 / 288 | 52 / 52 | 52 → 52 | Closed, valid against all five SCP inputs |
| Scapula | 328 / 328 | 58 / 58 | 60 → 58 | Closed, valid against all seven SCP inputs |

The candidate included all 269 ordinary clavicle cut faces and 19 additional faces. Its scapula selection matched the 328-face control exactly. A cheaper control reflected parent triangle centers and looked up whether the nearest opposite parent triangle belonged to the source cut. This missed 13 clavicle faces and 6 scapula faces. It also incorrectly included five faces replaced by the clavicle source. The native hull-based reservation took about 0.22 seconds per pair in the final observations, including the native join and admission. These timings cover selection only.

After AVBD the test excised the reserved faces and copied the reflected **solved** source faces. It preserved patch-interior coordinates under reflection and fit the source boundary to the actual destination vertex positions. The order-preserving circular match minimized total squared vertex displacement over cyclic shifts, permitting adjacent donor vertices to share a destination only as required by the shorter destination loop. This removed two collapsed donor boundary triangles on the scapula. The maximum adjustment to a copied rim vertex was 0.3250 project units for the clavicle and 0.3703 for the scapula. The minimum triangle angle on the copied scapula patch fell from 22.7° to 6.3°. The native auditor found zero outside SCP vertices, crossings, self-intersections or degenerate faces on both final meshes. An alternative single triangle strip crossed physical geometry twice on the clavicle and failed to produce a single inner boundary on the scapula.

The two tested regions had disjoint removed faces and one closed destination loop each. The scapula prefix was built independently with the ordinary previous clavicle steps. No post-copy checkpoint, later warm start, full-project timing or upper-layer oblique result was qualified. [Measurements and native audit results](evidence/layer-n-045/post-solve-boundaries.json)

### Full-project post-solve copy qualification

The **Layered obliques** project supplied 26 reflected pairs and six unpaired physical inputs. Every replay used the ordinary 0.4.5 root, the packaged AVBD worker on an RTX 4080, the same inputs in the same order and the existing joint Follow schedule. A copy selected the destination cut before the source solve. It then grafted the reflected source interior to the live destination rim. Unequal rims permitted adjacent donor vertices to merge or a donor boundary edge to split. Every accepted graft passed closed-manifold, triangle quality and whole-shell physical checks. Failed attempts used an ordinary joint or sequential update.

| Full replay | Pairs copied | SCP stage time |
| --- | ---: | ---: |
| Ordinary joint batch | 0 attempted | 130.5 s, 159.7 s, 163.6 s |
| Try a single rim, restart the pair on rejection | 3 / 26 | 243.0 s |
| Try a single rim, reuse the solved source on rejection | 6 / 26 | 252.8 s |
| Check rims first, match multiple loops, reuse work | 5 / 26 | 217.5 s, 281.6 s |
| Attempt only the five successful pairs from the previous run | 2 / 5 attempted | 181.1 s |

The times sum all 32 waves including their geometry, solves, audits and retries. They exclude app startup, reading the authored project, archive serialization and the separate oblique audit. All three control runs produced identical vertex, face and contributor files. The two all-pair runs with early rim checks also reproduced their geometry and contributor files byte for byte. The five accepted copies were clavicle, scapula, humerus, radius and rear tarsal. Changing how a failed pair continues can change the later accepted shell and which subsequent pairs qualify.

The five-pair shortlist gave copying the benefit of knowing the previous run's successes. Clavicle and scapula still passed. Once an earlier pair used the ordinary joint update, the humerus rims had different loop counts, the radius graft crossed bone four times, and the rear tarsal graft had a self-intersection and six bone crossings. The same authored inputs can need different treatments on different incoming shells. The shortlist took 10.7% longer than the immediately following 163.6-second joint control.

**Overlap and fit.** The source ischium removed 130 of 630 reserved destination faces. The remaining 500 had a branching or open boundary, and the joint preparation also detected intersecting edits. Serial updates completed the pair. Nine of the 26 reservations failed before the solve, including this one. Eleven further candidates had physical intersections or exposed bone after fitting. For example, the carpal weld needed only 0.0172 units of maximum rim adjustment and still crossed bone twice. Matching both loops on the middle finger produced 267 crossings. A two-loop toe weld created a nonmanifold edge. An explicit edge and vertex-fan check caught it before the native audit. Each of the five accepted copies had zero triangles below one degree.

**Warm state and archive.** The next scapula solve retained 27,558 of 37,504 contact records and 1,798 of 2,154 vertices from the copied clavicle checkpoint. Coordinates, face indices, intrinsic edge lengths, velocities and contacts all matched byte for byte in a fresh worker. An independent pass wrote five enclosure checkpoints to a temporary copy of the actual project in extended archive format, reopened it through authoring storage, validated the copied checkpoint's twelve files and repeated that comparison. Resetting only contact history and velocities changed the scapula by up to 0.04427 project units. In the first probe its first native frame had 204,719 contacts and spilled a contact batch. Clearing the history gave similar run time on that input.

**Accepted guide and obliques.** All eight completed runs produced one connected closed shell with zero unused vertices. The early-rim-check guide was closed with zero self-intersections, exposed SCP vertices, crossings or degenerate faces. The six unpaired inputs passed their individual enclosure checks and every final face had source attribution. The final minimum triangle angle was 5.55°, compared with 9.61° on the joint control. The median bidirectional vertex-to-surface distance to the control was 0.0050 units, with a 95th percentile of 0.0282 and maximum of 0.1019. The current world-space oblique reflection passed 0 of 426 support samples on either guide. Intrinsic muscle mirroring, an attached Fill Region, another mirror plane and the GUI were outside this Follow replay.

[Per-pair measurements and project checks](evidence/layer-n-045/post-solve-qualification.json) · [Release-worker replay](../../tools/experiments/scp_guide_batches/post_solve/replay.py) · [Extended archive probe](../../tools/experiments/scp_guide_batches/post_solve/assets_probe.py)

With the captured project from the preparation command above, run the numerical replays sequentially. The host environment requires the source package on its Python path. Use a fresh study directory on the same volume as the capture for the checkpoint probe.

```powershell
$copy = (Resolve-Path tools/experiments/scp_guide_batches/post_solve).Path
$python = Join-Path $runtime 'python/python.exe'
Push-Location $runtime
foreach ($mode in 'joint', 'candidate', 'reuse', 'multi') {
    & $python -I -B "$copy/replay.py" $runtime "$trial/capture" "$trial/$mode" $mode
}
& $python -I -B "$copy/replay.py" $runtime "$trial/capture" "$trial/shortlist" select "$trial/multi/detail.jsonl"
& $python -I -B "$copy/restart.py" $runtime "$trial/capture" "$trial/restart"
Pop-Location
python "$copy/assets_probe.py" $runtime "$trial/capture" "$trial/restart" "$trial/archive" $project
Push-Location $runtime
& $python -I -B "$copy/restart.py" $runtime "$trial/capture" "$trial/restart" "$trial/archive"
Pop-Location
```

## Reproducing the numerical trials

Use the 0.4.5 source Python environment and pass the installed Windows distribution. Each invocation requires a new output directory. Follow saves the final validated mesh, its face contributions, a source table and the decision for each wave. Fill saves both validated meshes and a comparison receipt. The source worker calls the packaged Qhull/remesh/AVBD tools. The app scheduler and Authoring UI were outside this experiment.

```powershell
python -m tools.experiments.scp_guide_batches.study "$project" "$newDirectory" --dist "$dist"
python -m tools.experiments.scp_guide_batches.study "$project" "$serialDirectory" --dist "$dist" --serial
python -m tools.experiments.scp_guide_batches.study "$project" "$wideDirectory" --dist "$dist" --width 4
python -m tools.experiments.scp_guide_batches.study "$project" "$handDirectory" --dist "$dist" --fill 9966a487-7464-458c-8655-5ca1c228720c
python -m tools.experiments.scp_guide_batches.study "$project" "$forefootDirectory" --dist "$dist" --fill 164b2736-a899-4c04-9b25-eeaa80def4eb
```

The isolated Fill comparison uses the physical descendants of the authored root on the original side. The full Follow driver rejects a mixed-route recipe. The tests exercise inherited and explicit region boundaries, empty organizational nodes, dependency ordering, divergent seams, center-plane welding and retained asymmetric geometry. [Study entry point](../../tools/experiments/scp_guide_batches/study.py) · [Tests](../../tests/test_scp_batch_study.py)
