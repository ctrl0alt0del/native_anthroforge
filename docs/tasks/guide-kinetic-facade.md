# Layer-0 guide capture and Kinetic Facade

Each guide vertex captures one unit-weight frame at the closest point on the triangle surfaces of its construction contributors. The candidates are the physical SCP instances recorded by its incident guide faces. Distance is measured in world coordinates. Equal distances resolve in stable instance-key order. The shared attachment executor continues to resolve source-affine guide offsets and the existing SCP frame rules.

## Publication after an SCP edit

1. Resolve the captured frame pairs to produce the absolute guide target. Capture definition schema 4 retains the original guide and indexed raw and minimum-thickness SCP surfaces.
2. Run five private linear milestones from capture to the requested geometry, with common rigid motion removed. Bones take their prescribed positions. Swept vertex–face and edge–edge contacts can move guide vertices, including stationary ones. Guide self-contact can correct both sides. Each correction batch refreshes the candidate bounds. The CUDA backend gathers simultaneous corrections per guide vertex in a fixed order. The explicit CPU backend uses the same geometric predicates.
3. Stabilize the final relative guide displacement on a power-of-two grid using 36 bits across the captured span and a maximum grid step of 1e-9 model units. The maximum rounding per coordinate is half a grid step. This addresses measured sub-nanounit differences in regenerated inputs after saving and reopening. Bone positions retain full precision.
4. Audit the whole shell against the edited bones and physical obstacles using the existing enclosure checks. Certify the previous accepted guide's transition to the final candidate in the common-motion frame. Publish the complete guide and its binding data in the existing guide job. Failed projection, failed validation and cancellation retain the previous accepted result.

Each destination is evaluated from the immutable capture. Only the transition check reads the previous guide and its colliders. Restoring the capture pose therefore restores the guide. Undo, redo and downstream invalidation use the standard publication transaction.

The proposed Fiber pin contract supports any guide layer. Pins bound to the skeletal guide read the corrected mesh published here. Pins bound to a higher layer read that layer’s own accepted output after its prerequisites resolve. Bone meshes used in this private correction are ineligible as Fiber routing obstacles. [Fiber pin attachment specification](fiber-guide-attachments.md)

An older guide definition upgrades at its last accepted guide and source pose on its first successful transport. Its saved per-face contributor masks supply the candidates. Legacy definitions missing the source snapshot or contributor masks use the regular construction path. A changed indexed attachment domain requires recapture or rebuild.

## Evidence and limits

The 58-SCP reference guide contains 12,199 vertices. Closest-contributor propagation alone crossed five and nine sternum faces for +1% and +10% local X scale. Both toe edits passed. Adding the five-step facade cleared the four endpoints and all replay intervals in the reference study. This evidence covers two bones, their affected instances and two scale magnitudes. Main's earlier multi-frame capture used 14,824 frame pairs. The measured +10% sternum result required larger contact corrections with single-frame capture, while fewer final edge lengths differed by over 10% from the captured guide.

The broad phase searches swept feature bounds in host spatial indexes. The selected attachment backend evaluates the corrections. The continuous transition check uses separating planes and bounded subdivision for ambiguous intervals. An uncertified interval reports an error.

In the production session test, each bone went through 0%, +1%, +10%, +1%, 0% with a save and reopen at +10%. Both revisits to +1% were byte-identical, and both returns to 0% restored the captured guide exactly. All eight publications passed the strict raw and physical audits. The maximum per-coordinate differences from the independent CUDA reference were 3.06e-9 model units for the sternum and 5.94e-10 for the toes. These are numerical measurements on one inventory.
