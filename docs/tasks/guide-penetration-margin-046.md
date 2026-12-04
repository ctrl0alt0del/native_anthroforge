# Bone penetration during guide edits in 0.4.6

An edit can publish a guide when the exterior portion of every bone surface lies within **0.01 world-space model units** of that guide. Contact at the boundary passes. The skeletal layer checks raw SCP triangles and the physical volumes used for minimum bone thickness. Displaced outer guide layers use the same margin for their bone check. Existing tissue clearance, guide closure, degeneracy and self-intersection checks still apply.

## How the audit decides

The skeletal auditor first runs its existing strict intersection and component-containment predicates. Fully enclosed geometry passes directly. For intersecting or outside geometry, it measures exterior distance to the nearest guide triangle. This matters for large bone triangles that leave the guide between vertices.

A triangle passes when the auditor can establish that every point lies inside the guide or within the margin. It can establish this from the signed distance at the center and the radius of the triangle, from the convex neighborhood of a single guide triangle, or by translating the whole triangle by at most the allowance into the solid. Where these tests are inconclusive, it partitions the triangle and checks the pieces. The inclusive boundary uses a floating-point allowance of at most 10⁻¹² model units. A depth over the limit rejects the candidate. Exhausting the subdivision budget also rejects the candidate and records a separate uncertainty flag.

Both raw and physical audit records retain the strict crossing count, outside-vertex count, deepest sampled exterior point and the new publication decision. The deepest sample is a lower bound on the maximum. An accepted mesh can have a positive crossing count. If transport and any eligible same-index correction fail, the application retains the previously accepted guide.

## Inventory measurements

The raw-bone and physical-obstacle decisions agreed on all ten archived candidates.

| X scale increase | Sternum | Little_Toe |
| --- | --- | --- |
| 0% | Pass | Pass |
| +0.1% | Pass | Pass |
| +1% | Pass | Pass |
| +5% | Reject | Pass |
| +10% | Reject | Pass |

At +5% Sternum scale the furthest outside bone vertex measured 0.00807 units, below the margin. Testing triangle interiors found a point over 0.01. At +10% Sternum scale a bone vertex reached 0.02785. The +10% Little_Toe candidate passed whole-triangle coverage with a deepest sampled point at 0.000679.

### Packaged edit timings

The warm application ran on a Ryzen 9 7900X3D with an RTX 4080, driver 621.01. Each CUDA row gives the median of three forward edits or three reversals and includes the first change after project open. The first time is command-to-observed layer-0 decision. The second includes all scheduled work. For successful edits, each of the three guide layers was current and the new jobs succeeded.

| Edit | Outcome | Layer 0 | Entire edit | Entire-edit range |
| --- | --- | ---: | ---: | ---: |
| Little_Toe X scale +10% | Published | 1.487 s | 35.232 s | 35.153–35.902 s |
| Restore Little_Toe scale | Published | 1.422 s | 35.530 s | 35.194–35.621 s |
| Sternum X scale +1% | Published | 1.517 s | 34.950 s | 34.856–35.156 s |
| Restore Sternum after +1% | Published | 1.495 s | 35.919 s | 35.416–36.080 s |
| Sternum X scale +10% | Rejected, previous guide retained | 0.892 s | 0.893 s | 0.892–0.924 s |
| Restore Sternum after rejection | Previous guide current again | 0.036 s | 34.631 s | 34.574–34.815 s |

For example, the first Little_Toe forward edit scheduled 194 jobs. Layer 0 was current after 1.683 s. The two outer guide jobs took approximately 1.27 s and 0.73 s of worker time. The application also evaluated muscle boundaries and tissue geometry and ran issue checks. Worker durations can overlap. The wall-clock numbers include the full dependency chain.

A separate direct edit translated the Spine root by +0.01 along world X. At the 90 s deadline all three layers were waiting. Layer 0 reported “Waiting for Femur.” Of the newly observed jobs, 36 were queued, 16 had succeeded and four were obsolete. There was no layer-0 publication or penetration decision to time.

One additional run selected the CPU attachment backend on the same machine. Little_Toe +10% published layer 0 in 1.449 s and settled in 35.190 s. Its reversal took 1.391 s and 37.257 s respectively. This switch selects the attachment executor. It does not change the backend of every downstream operation.

### Fixture and measurement

The archived weighted project contains 58 physical SCPs, 12,199 layer-0 vertices, 16 synthetic muscles and three guide layers. `tools/experiments/guided_surface_updates/benchmark_guide_edits.py` opens a copy of a project in a persistent standalone process using the normal authoring commands. Each case starts in a new process and alternates the edit with its reversal. The clock starts immediately before the property change. It records the first observed layer-0 publication or failure, polls at 25 ms intervals, then waits for the scheduler. It records final layer states and individual job outcomes outside the timed interval. Project opening, saving and rendering are excluded.

The boundary fixtures in `tests/test_guide_penetration_margin.py` include a face at exactly 0.01, one above the limit, faces crossing between disconnected shell components with every bone vertex inside, a separate physical-obstacle failure, intersecting shell components and the outer layer's independent tissue-clearance check.

To repeat the packaged measurements, provide the executable, the weighted project and a new output directory. The benchmark records one JSON line per forward edit or reversal with per-layer states and job results.

```powershell
$fixture = 'build/qualification-046/crossing-visualization/weighted-integration/weighted.anthroforge'
$app = 'E:/development/anthroforge/dist/0.4.6/AnthroForge.dist/AnthroForge.exe'
$bench = 'tools/experiments/guided_surface_updates/benchmark_guide_edits.py'
python $bench $app $fixture timing-local --case Little_Toe:10 --case Sternum:1 --case Sternum:10 --repeats 2 --timeout 110
python $bench $app $fixture timing-root --root --repeats 0 --timeout 90
```
