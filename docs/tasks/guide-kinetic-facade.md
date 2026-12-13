# Layer-0 guide capture and Kinetic Facade

Each guide vertex captures one unit-weight frame at the closest point on the triangle surfaces of its construction contributors. The candidates are the physical SCP instances recorded by its incident guide faces. Distance is measured in world coordinates. Equal distances resolve in stable instance-key order. The shared attachment executor continues to resolve source-affine guide offsets and the existing SCP frame rules.

## Publication after an SCP edit

1. Resolve the captured frame pairs to produce the absolute guide target. Capture definition schema 4 retains the original guide and indexed raw and minimum-thickness SCP surfaces.
2. Run five private linear milestones from capture to the requested geometry, with common rigid motion removed. Bones take their prescribed positions. Swept vertex–face and edge–edge contacts can move guide vertices, including stationary ones. Guide self-contact can correct both sides. Each correction batch refreshes the candidate bounds. The CUDA backend gathers simultaneous corrections per guide vertex in a fixed order. The explicit CPU backend uses the same geometric predicates.
3. Propose rounding the final relative guide displacement on a power-of-two grid using 36 bits across the captured span and a maximum grid step of 1e-9 model units. Certify the movement from the full-precision guide to the rounded guide with bones fixed. Keep the full-precision positions if rounding could cross a surface.
4. Audit the complete candidate at the edited SCP pose, including raw bones, minimum-thickness obstacles and guide self-intersections. Publish the audited mesh and binding data together. A failed endpoint audit or cancellation retains the previously accepted guide.

Each edit computes its destination from the immutable capture. The desktop swaps directly to the accepted guide. Undo, redo and downstream invalidation use the standard publication transaction.

The agreed Fiber contract uses every vertex of its accepted geodesic path. A Fiber on the skeletal guide gathers from the corrected mesh published here. A Fiber on a higher layer waits for that layer’s own accepted output. The guide publisher owns all private replay steps and bone contacts. [Guide-only VCP sources and construction attachments](fiber-guide-attachments.md)

An older guide definition upgrades at its last accepted guide and source pose on its first successful transport. Its saved per-face contributor masks supply the candidates. Legacy definitions missing the source snapshot or contributor masks use the regular construction path. A changed indexed attachment domain requires recapture or rebuild.

## Contact freshness

The immutable capture supplies the starting surfaces. Every evaluation samples both raw and minimum-thickness geometry from the requested SCPs, including unbound mirror instances. Equal raw and physical surfaces share a contact query only when they coincide at both ends. A solver owns the triangles and the edges derived from them for one topology. The accepted snapshot stores the latest surfaces, their frame and the thickness used together. During legacy upgrade the saved thickness applies to the starting pose when available.

Projection checks the current trial after every correction. If one fixed plane cannot separate an entire step, the solver tests the changing face normal or edge perpendicular throughout the motion, then subdivides uncertain intervals. A failed proof leaves the pair in contact response. A correction can also bring a previously stationary or distant pair into range. The broad phase runs again after a corrected pass before any guide is accepted.

Failed skeletal guide diagnostics belong to the accepted baseline and the input revisions of the rejected edit. Changing those inputs or restoring different history retires that diagnostic. An obsolete worker cannot publish contacts or replace the current failure. Job history remains available.

## Evidence and limits

The 58-SCP reference guide contains 12,199 vertices. Closest-contributor propagation alone crossed five and nine sternum faces for +1% and +10% local X scale. Both toe edits passed. Adding the five-step facade cleared the four endpoints and all replay intervals in the reference study. This evidence covers two bones, their affected instances and two scale magnitudes. Main's earlier multi-frame capture used 14,824 frame pairs. The measured +10% sternum result required larger contact corrections with single-frame capture, while fewer final edge lengths differed by over 10% from the captured guide.

The broad phase searches swept feature bounds in host spatial indexes. The selected attachment backend evaluates the corrections. The optional numerical rounding step uses a fixed-obstacle contact check. A rejected rounding proposal keeps the full-precision candidate for the final audit.

The reported 58-bone Ribs Arc Radius edit reproduced on the 0.4.7 calculation. At radius 3 → 4 the endpoint passed the enclosure audit, but the straight-line transition carried guide vertex 1959 through the triangle formed by vertices 1960, 362 and 1961 at 43.7% of the edit. The five replay intervals certified. After saving at 4 and reopening, rounding the 3.5 endpoint moved a rib vertex from 2.9e-11 units inside to 1.6e-10 outside one guide triangle. Keeping the full-precision endpoint and certifying private clearance resolved that edit.

On the submitted project, nine CUDA shortcut evaluations through 3, 4, 3.5 and 3.25 published with zero outside vertices and zero crossings in both strict audits. Returning to 3 restored the same guide coordinates exactly. Repeated visits to 4 produced up to 0.002 model units of per-coordinate guide variation despite differences below 4e-14 in the corresponding bone coordinates. Exact repeated-pose identity on this rib edit remains unresolved.

In the 58-bone Ribs Top Radius report, Arc Radius was already 4. Raising Top Radius from 0.9829999208450317 to 1.5 produced a valid endpoint. The former publication check found shoulder crossings along a straight route and a rib crossing on its clearance route. Those private paths had no consumer. Version 0.4.8 bases publication on the actual final geometry. Twelve consecutive Top Radius and Arc Radius edits, including a save at 1.5 and reopen before 1.4, passed both strict audits with zero outside vertices, bone crossings or self-intersections.

In the production session test, each bone went through 0%, +1%, +10%, +1%, 0% with a save and reopen at +10%. Both revisits to +1% were byte-identical, and both returns to 0% restored the captured guide exactly. All eight publications passed the strict raw and physical audits. The maximum per-coordinate differences from the independent CUDA reference were 3.06e-9 model units for the sternum and 5.94e-10 for the toes. These are numerical measurements on one inventory.
