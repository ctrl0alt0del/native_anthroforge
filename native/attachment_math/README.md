# Shared attachment numerical runtime

ABI 7 adds the graph frame rule (6) for graph-to-graph joints. A graph source's vertex block
holds four points per control: its origin and the tips of its three scaled axes. The record names
the control in double 0 and holds the joint point in those axes in doubles 15–17; the support is
that point through the source's pose, reflection and geometry offset, with the orthonormalized
axes. The anchor and the follow rows are the ordinary pair fields. ABI 6 added interpolated
surface normals to the smooth-edge frame rule. The compiler packs indexed tables for surfaces, frame pairs,
pins, reductions and dependency waves. Each pair carries a source, seed pose or
identity, destination slot, frame rule and orientation-follow flag. Each reduction
has a destination, a rest point and a range of input slots with fixed references
and weights. A wave holds separate ranges in the three operation tables. The host
owns the binding arrays and the output-slot map.

For a retained material chart the host supplies a local origin and basis points.
The edge-flow rule projects an optional secondary direction onto the transformed
surface plane and uses the chart tangent when that direction is degenerate.
The pair flags independently select whether to follow the axes and how to transport
the captured offset. A rigid offset uses the current orthonormal frame. A source-affine
offset first resolves the material triangle and its offset in capture coordinates,
then applies the relative source transform to the resulting point. The source buffers
carry the captured coordinate frame and its current relative transform. Both kernels
use the same tables and math. The guide adapter removes common rigid movement before
dispatch and reapplies it once to the reduced points.

CPU and CUDA share one double-precision frame-pair calculation. Direct children
use that result. A guide point reduction adds each input frame's weighted motion
to its captured rest position. Actor IDs stay outside both calculations.

CUDA launches each wave in one nonblocking stream. Downstream waves read device
outputs directly. The worker returns only after transfers, stream completion and
error checks. Its buffers remain alive through completion, including errors and
cancellation. Failure is reported without a CPU retry. `ANTHROFORGE_ATTACHMENT_BACKEND=cpu`
selects the reference backend explicitly for development and tests.

Four retained plans cache numerical layout and immutable binding buffers. Their
CUDA streams and device buffers are owned by leases held through completion;
concurrent evaluations of one plan serialize. Unchanged coordinates and instance
transforms stay resident, while changed poses and failure states refresh each run.
Eviction or session cache clearing drops the cache lease, without destroying a
plan still held by a worker. An execution error drains and discards the resident
plan. This is ordinary wave execution, not CUDA Graph capture or AVBD sharing.

Build with `tools/build-attachments.ps1 -AvbdSource <extracted-avbd-source>`.
The release toolchain is NVIDIA CUDA 12.8.1 (`nvcc` 12.8.93), VS 2019 x64 MSVC
19.29, static cudart, architecture 89, and `--fmad=false`. The existing clang-cl
compiler builds the CPU library and skeletal auditor. CUDA components come from
the checksum-verified [NVIDIA 12.8.1 redistribution manifest](https://developer.download.nvidia.com/compute/cuda/redist/redistrib_12.8.1.json).
Supply `-CudaRoot` to use another location containing the same pinned toolkit.

The skeletal auditor includes the exact AVBD `vcp_batch_validation.hpp` predicates
from the qualified runtime's `avbd-sources.zip`. It checks shell closure,
degeneracy, self-intersections, enclosed vertices and surface crossings against
both raw SCPs and prepared minimum-thickness obstacles. Raw SCPs may be open
sheets; the guide itself must be closed. This entry point creates no tissue
context and does not change the existing tissue auditor or introduce correction.
With `--guide-margin` it also certifies bone-surface penetration up to an
inclusive 0.01 model units. `audit.json` and `validation.json` retain the strict
counts for comparison. Each group's `margin.json` records the publication
decision and the deepest sampled exterior point. The latter is a lower bound
on maximum penetration. Passing requires coverage of the complete triangle.
Package the same AVBD source archive with the application and corresponding source
archive. The auditor inherits its AVBD/CGAL source and license requirements.

Release runtime artifacts: `af_attachment_cpu.dll`, `af_attachment_cuda.dll`,
`af_skeletal_audit.exe`, and `attachment-build.json`. Keep NVIDIA's runtime license
with the distributed static CUDA runtime. Build directories and downloaded SDKs
are excluded from version control.
