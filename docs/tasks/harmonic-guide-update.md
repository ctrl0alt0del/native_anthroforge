# Harmonic skeletal guide updates in 0.4.9

Choose **Preferences → Computation → Skeletal guide updates**. Kinetic Facade is the default. Harmonic tracing is experimental. A selection takes effect when the next skeletal guide job starts. Selecting a method leaves the current accepted guide and undo history intact.

## Capture and evaluation

The Kinetic Facade path captures a closest frame on a contributing SCP for each guide vertex. After shared attachment evaluation it corrects the proposed guide against endpoint geometry. Harmonic mode uses the same frame-pair and point-reduction executor with different capture data.

1. Capture solves a volumetric harmonic field per SCP. For each guide vertex, influences of at least 0.01 are retained and normalized. Each selected influence follows the field gradient to its SCP. A trace that misses its designated SCP uses that SCP's closest point. Each record stores the triangle, barycentric coordinates and an offset measured in an interpolated-normal frame.
2. At an edit, the attachment executor reconstructs each frame on the edited SCP and combines the weighted displacements at the original guide vertex. The kernel receives numerical surfaces, frames and weights. A common pose is factored out before this operation.
3. The guide publisher applies the experiment's CUDA face-prism bump-out and local patch correction. It redistributes severely stretched edges and audits the final straight guide triangles against raw and minimum-thickness SCP geometry, including guide self-intersections. A failed audit reports the failed edit and retains the last accepted guide. The endpoint calculation uses the captured reference and the requested final geometry.
4. An existing compatible guide acquires harmonic bindings on its first harmonic update. A successful update saves them in the project's guide attachment asset alongside the Kinetic Facade bindings. Both sets survive save/reopen. Tree and capture-topology changes continue to use the existing rebuild rules. Upper guide layers and fibers consume the published guide through their existing dependencies.

## Verification and limits

On the saved 58-SCP skeleton, doubling Humerus Length from 2.96515 to 5.93030 captured 33,755 bindings. The first harmonic update took 36 seconds including capture. The published mesh passed the strict endpoint audit, and its largest vertex distance from the saved experiment was 0.000083 model units. After saving and reopening, switching back to Kinetic Facade and restoring the original length also published successfully.

On the same skeleton, doubling Ribs Arc Radius from 3 to 6 at the saved Ribs Top Radius still produced bone crossings. Harmonic mode rejected that candidate and preserved the previous guide. Selecting harmonic tracing does not guarantee acceptance or subsecond updates. The Windows portable application includes the numerical worker and its dependencies. Capture and whole-guide correction require a CUDA-capable runtime.
