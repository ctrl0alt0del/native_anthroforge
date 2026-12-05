# Layer-0 guide capture and Kinetic Facade

Each guide vertex captures one unit-weight frame at the closest point on the triangle surfaces of its construction contributors. The candidates are the physical SCP instances recorded by its incident guide faces. Distance is measured in world coordinates. Equal distances resolve in stable instance-key order. The shared attachment executor continues to resolve source-affine guide offsets and the existing SCP frame rules.

## Publication after an SCP edit

1. Resolve the captured frame pairs to produce the absolute guide target. Capture definition schema 4 retains the original guide and indexed raw and minimum-thickness SCP surfaces.
2. Run five private linear milestones from capture to the requested geometry, with common rigid motion removed. Bones take their prescribed positions. Swept vertex–face and edge–edge contacts can move guide vertices, including stationary ones. Guide self-contact can correct both sides. Each correction batch refreshes the candidate bounds. The CUDA backend gathers simultaneous corrections per guide vertex in a fixed order. The explicit CPU backend uses the same geometric predicates.
3. Propose rounding the final relative guide displacement on a power-of-two grid using 36 bits across the captured span and a maximum grid step of 1e-9 model units. Certify the movement from the full-precision guide to the rounded guide with bones fixed. Keep the full-precision positions if rounding could cross a surface.
4. Audit the whole shell against the edited bones and physical obstacles. Certify a continuous path from the previous accepted guide and its colliders to the exact audited endpoint. Publish the complete guide and its binding data in the existing guide job. Failed projection, failed validation and cancellation retain the previous accepted result.

The publication check first tries a straight line. If it crosses, the checker tries the four intermediate guide positions from the private replay. It tapers the difference between the last accepted and captured guide positions to zero over the edit. Bones always follow their prescribed interpolation between accepted and edited positions. Each interval uses the existing continuous collision check, including guide self-contact.

For consecutive edits the two accepted poses can both be far from capture. If the replay positions do not give a certificate, the checker can temporarily move the guide along its vertex normals with the bones held at each endpoint. The four proposed clearance distances are 1/40, 1/20, 1/10 and 1/5 of each vertex's travel. The contact solver corrects those two private guide positions. A certificate requires all three intervals to pass, including the return to the exact audited destination. This is a bounded search. It can reject an edit even when a different safe path exists.

Each destination is evaluated from the immutable capture. Only the transition check reads the previous guide and its colliders. Restoring the capture pose therefore restores the guide. Undo, redo and downstream invalidation use the standard publication transaction.

The agreed Fiber contract uses every vertex of its accepted geodesic path. A Fiber on the skeletal guide gathers from the corrected mesh published here. A Fiber on a higher layer waits for that layer’s own accepted output. The guide publisher owns all private replay steps and bone contacts. [Guide-only VCP sources and construction attachments](fiber-guide-attachments.md)

An older guide definition upgrades at its last accepted guide and source pose on its first successful transport. Its saved per-face contributor masks supply the candidates. Legacy definitions missing the source snapshot or contributor masks use the regular construction path. A changed indexed attachment domain requires recapture or rebuild.

## Evidence and limits

The 58-SCP reference guide contains 12,199 vertices. Closest-contributor propagation alone crossed five and nine sternum faces for +1% and +10% local X scale. Both toe edits passed. Adding the five-step facade cleared the four endpoints and all replay intervals in the reference study. This evidence covers two bones, their affected instances and two scale magnitudes. Main's earlier multi-frame capture used 14,824 frame pairs. The measured +10% sternum result required larger contact corrections with single-frame capture, while fewer final edge lengths differed by over 10% from the captured guide.

The broad phase searches swept feature bounds in host spatial indexes. The selected attachment backend evaluates the corrections. The continuous transition check uses separating planes and bounded subdivision for ambiguous intervals. An uncertified interval reports an error.

The reported 58-bone Ribs Arc Radius edit reproduced on the 0.4.7 calculation. At radius 3 → 4 the endpoint passed the enclosure audit, but the straight-line transition carried guide vertex 1959 through the triangle formed by vertices 1960, 362 and 1961 at 43.7% of the edit. The five replay intervals certified. After saving at 4 and reopening, rounding the 3.5 endpoint moved a rib vertex from 2.9e-11 units inside to 1.6e-10 outside one guide triangle. Keeping the full-precision endpoint and certifying private clearance resolved that edit.

On the submitted project, nine CUDA shortcut evaluations through 3, 4, 3.5 and 3.25 published with zero outside vertices and zero crossings in both strict audits. Returning to 3 restored the same guide coordinates exactly. Repeated visits to 4 produced up to 0.002 model units of per-coordinate guide variation despite differences below 4e-14 in the corresponding bone coordinates. Publication-path certification establishes collision safety for the chosen path. Exact repeated-pose identity on this rib edit remains unresolved.

In the production session test, each bone went through 0%, +1%, +10%, +1%, 0% with a save and reopen at +10%. Both revisits to +1% were byte-identical, and both returns to 0% restored the captured guide exactly. All eight publications passed the strict raw and physical audits. The maximum per-coordinate differences from the independent CUDA reference were 3.06e-9 model units for the sternum and 5.94e-10 for the toes. These are numerical measurements on one inventory.
