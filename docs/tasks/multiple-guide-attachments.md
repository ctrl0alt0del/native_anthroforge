# Multiple guide attachment frames

## Confirmed calculation

The user requested the shared-origin parallelogram diagonal: vector addition of frame displacements. For original guide point `p0`, a frame predicts `pi(t)` from its captured offset. The resulting point is `p0 + sum(wi * (pi(t) - pi(0)))`. Candidate-bone frames have weight 1. This is not a normalized average: two identical translations add twice. No prior accepted update is used as the reference, so updates and reversal do not accumulate drift.

## Implementation ownership

* Guide construction captures all incident-face contributor SCPs for each vertex, retaining physical instance identities. Schema 2 records a variable number of frames, their output point indices, references and weights.
* Existing schema 1 guides remain readable and retain their original single frame. Explicit guide construction initializes the new multiple-bone definition; value edits never silently recapture.
* Actor-independent `PointSum` nodes combine already-resolved mathematical point slots. They participate in the same dependency waves, unique-writer checks and failure propagation as existing attachment consumers.
* Native CPU/CUDA ABI 2 stores segmented contribution buffers. Each output has one writer, with stable per-output summation order. CUDA retains bindings and contributions in its execution plan.
* Strict whole-guide validation and accepted-result publication remain unchanged. Multiple parents do not itself establish containment.

## Nearby bone-vertex investigation

Experimental only: retain the primary frame for each guide-vertex/bone pair, then add frames anchored to indexed bone vertices inside a world-space radius around the original guide vertex. Choose one deterministic incident bone triangle per indexed vertex and use its existing edge frame, with one-hot barycentric weights. Capture the offset to the same original guide point. Keep this definition fixed during edits.

Compare radii relative to local guide spacing and linear/squared distance falloffs. Use the same shared CPU/CUDA calculation and the existing saved Sternum/Toe +1% edits. Measure raw and physical containment, guide self-intersection, new versus removed defects, frame counts, zero/reversal, CPU/CUDA parity and shared-translation amplification. Additional frames remain out of default application capture until their geometry results justify adoption.

## Measured geometry results

The saved accepted 58-physical-SCP, 16-synthetic-muscle fixture contains 12,199 guide vertices. Default multiple-bone capture produces 17,310 frames. Captured world geometry matches the earlier diagnostic geometry exactly. Replay uses the production point adapter and CPU/CUDA executor, followed by the unchanged packaged raw-SCP and physical-obstacle audits. Source and guide topology remain fixed.

At +1% X scale:

| Calculation | Sternum deepest outside vertex | Original Toe crossed bone faces | Mirrored Toe crossed bone faces | Other crossed bone faces during Toe edit |
| --- | ---: | ---: | ---: | ---: |
| Original one bone/frame | 0.00895191746 | 14 | 27 | 0 |
| Every candidate bone, summed frames | 0.000286472282 | 14 | 27 | 13 |
| One bone plus nearby vertex frames | Not changed in this experiment | 0 | 0 | 0 |
| Every candidate bone plus nearby vertex frames | Not changed in this experiment | 0 | 0 | 13 |

The Sternum depth improves 96.8%, but its two outside vertices and seven crossed bone faces remain. The multiple-bone Toe edit introduces five crossings against mirrored Tarsal_Front and eight against mirrored Ring_Toe, with three outside vertices on those neighboring bones. These arise before adding nearby vertex frames. Moving shared guide regions toward one contributor can violate enclosure of another; literal vector addition does not remove that constraint conflict.

The smallest successful nearby-frame setting uses `radius = 0.5 * h`, with `h` the median incident guide edge length around that bone's originally owned guide vertices, and weight `max(0, 1 - distance/radius)`. Original and mirrored Toe radii are approximately 0.08863 and 0.08901 model units. There is no normalization. One-bone controls add 467 frames; all-candidate controls add 474. Duplicate primary anchor locations are excluded. Existing guide positions and topology are unchanged at capture.

With one bone per guide vertex plus those nearby frames, **both whole-shell audits pass at zero, +0.1%, +1%, +5%, and +10% Toe X-scale edits**: no outside bone vertices, crossed bone faces, guide self-intersections or degenerate faces. This is a geometry-replay result, not an end-to-end accepted app update or timing claim. It establishes the additional-frame mechanism on these samples, not arbitrary edits or anatomy.

With all candidate bones plus the same additional frames, both Toes remain fully enclosed at every tested scale, but neighboring-bone crossings grow: 11 at +0.1%, 13 at +1%, 29 at +5%, and 37 at +10%. Those candidates are rejected. No rejected result replaces the accepted guide.

The radius/falloff investigation compared 12 settings: radii 0.5/1/2/4 times `h`, linear or squared falloff, and additional gain 0.25 at radii 1/2. Five settings clear both Toes at +1%; larger radii or weights can introduce substantially deeper new Toe protrusions. The experiments therefore do not justify enabling nearby frames by default. Repeated common translation also adds repeatedly by the requested rule: base multiple-bone weights sum to as much as 8 at a vertex; broad nearby-frame settings can amplify it much more.

All tested CPU/CUDA replay coordinates agree bitwise. Each edited evaluation was followed by a return to original geometry, checked against original guide coordinates within 1e-10. Zero-edit candidates pass the production audits. Full raw data and per-candidate geometry are in local ignored output `build/qualification-046/crossing-visualization/multiple-attachments`, especially `controls.json`, `nearby-results.json`, and `scale-confirmation.json`.

## Validation and delivery checkpoint

83 focused tests pass, covering actual multiple-source guide transport on CPU and CUDA, persistence of every frame/weight/reference, legacy schema-1 compatibility, reversal, shared-origin addition, overflow rejection, dependency cycles, failed-input propagation, resident plan identity, SCP frame parity, attachment provenance and shortcut behavior. Earlier test setup failures were corrected: the synthetic SCP fixture must be a connected tree and its stored matrices are world poses; an overflow test also had a misplaced cache assertion. These were test errors, not hidden application fallbacks.

The packaged executable passes the two-source edit, undo/redo and save/reopen sequence on both CPU and CUDA with developer runtime paths removed. Every retained frame, weight and reference is checked after reopening, and accepted guide motion matches the sum of the actual source translations. The portable checker owns copies of native coordinate views and its fixture includes the normal imported-primitive descriptor; omitting that descriptor correctly triggers the existing domain-change guard after storage migration.

Type checking passes for all seven affected application/core/native Python modules; scoped lint and the 15-line function checks pass. Native CPU/CUDA libraries compile with ABI 2. Offscreen desktop startup passes with zero QML warnings; the inspected early screenshot shows the application UI but does not establish anatomical rendering, so no visual geometry-acceptance claim is made. The packaged runtime doctor passes.

No additional-frame policy was enabled in normal app capture. The release remains 0.4.6. Delivery targets are `E:/development/anthroforge/dist/0.4.6/AnthroForge.dist` and `E:/development/anthroforge/dist/AnthroForge-0.4.6-source.zip`; their final verification is recorded in the matching `qualification.json`. Work remains uncommitted and unpushed.

## Follow-up capture-policy experiments

The [weighted multi-bone and bone-independent comparison](weighted-guide-attachment-experiments.md)
tests distance weighting of primary contributor frames separately from globally
closest-surface capture plus vertices of any bone inside a radius. The 66 replay
cases show a successful Toe result through +10% for radius 0.09 with linear falloff,
but neither policy solves the Sternum. These additional policies remain experimental.
