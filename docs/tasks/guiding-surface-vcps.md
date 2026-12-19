# Guiding Surface and guided VCP authoring

Proposed requirements for the next VCP model. The names **Guiding Surface** and **Guided** are provisional.

The later attachment specification revises the creation rule in item 3 below and the update behavior for geodesic Fibers. It establishes Anchor, Fiber and Membrane as the eligible VCP sources and defines when a captured Fiber moves with its guide. [Agreed attachment specification](fiber-guide-attachments.md)

The [architecture design](guided-vcp-architecture.md) maps the agreed behavior to document ownership, geometry workers, authoring commands, persistence and release checks.

Use the [guide support criteria](guide-support-criteria.md) to compare the authoring effort and computational cost of representing underlying structures across species.

## Project model

1. Give each document one Guiding Surface with a stable identity, alongside SCPs, VCPs and constructions. It owns two separately inspectable surfaces. The SCP-based surface supports VCP authoring, and the VCP-based surface supplies Final Skin. A new document owns this entity before it has enough geometry to evaluate either surface.
2. GEODESIC and ROUTED implement the same curve-engine contract. ROUTED remains selectable for ordinary curves. VCP curves use GEODESIC. Authors place ordered landmarks on the SCP-based guide, and each segment takes the shortest surface path between successive landmarks. Extra landmarks let the author choose which side of a structure the path follows.
3. A VCP references its guided construction directly. Creating tissue no longer requires converting Point to Anchor, Curve to Fiber, or Surface to Membrane, or selecting an SCP parent. Ordinary construction tools remain available for their other uses.
4. The three authored VCP bases are point, curve and surface. A generated triangle mesh can still represent the evaluated result. Importing a mesh as an independent VCP base falls outside this model. Converting a mesh into a guided surface base is proposed in [Turning a mesh into a VCP base](mesh-to-vcp-base.md).
5. Opening a project that contains a legacy VCP raises an unsupported-format error. Bones-only import can extract SCPs from a mixed archive.

## Geometry contract

A point VCP lies on the SCP-based guide. A curve VCP follows its geodesic path on that guide. For a surface VCP the author selects and previews the interior patch, which follows the guide’s curvature. The author can preview disconnected paint strokes and must paint the connection before creating the VCP.

The skin builder receives the footprint along with the evaluated tissue shape. On the pelvis this identifies which skin material belongs to the oblique before inflation starts. If another tissue has already displaced that skin, its correspondence to the guide must survive.

SCP edits rebuild the guide. Guided constructions and their VCPs then re-evaluate against the newly accepted geometry. VCP edits affect the tissue and outer skin downstream. They must not change the guide that defines their own base. A face index alone cannot identify an authored landmark across a remesh. An ambiguous reattachment must be visible to the author.

## Accepted decision 31 — building the VCP-based guide

Use direct displacement for the first implementation. VCPs are authored on the accepted SCP-based guide. The VCP-based guide uses each tissue’s footprint and evaluated shape, including authored stacking, to displace the corresponding surface material. Final Skin consumes the accepted VCP-based guide.

Keep the displacement calculation behind the guide builder’s interface so it can be replaced after implementation. The single-oblique test supports this choice. Stacked tissues and whole-body performance still need validation. [Matched oblique experiment](evidence/guided-vcp-31/README.md)

## Accepted decision 33 — which skin an edit can change

On a VCP edit, update the union of its previous and current footprints, including the surrounding material affected by smoothing and clearance. Creation has only a new footprint. Removal has only the previous one. Recompute the affected region from the accepted SCP-based guide and the currently evaluated tissues that contribute there, including overlaps. Removing an oblique removes its own bulge and preserves the contribution of a muscle underneath it.

The transition can extend along connected guide material as needed for smoothing and clearance. Outside that region preserve vertex positions and triangle connectivity exactly so existing warm starts remain usable. Transition width is a tuning value.

## Accepted decision 36 — recovering landmarks and painted interiors

Keep each landmark’s authored guide-local 3D position separate from its evaluated position. During an SCP-guide rebuild, carry the evaluated point through any known correspondence between old and new triangles. For example, if its triangle splits, the point’s location within that triangle determines its location in a resulting triangle.

If a hull rebuild replaces the patch and loses that correspondence, use the existing 3D closest-point snap from the saved authored position. Consider only guide patches consistent with its recorded SCP contributors and intended side. If there is no suitable match or more than one sheet remains plausible, flag the landmark for repair. Automatic recovery changes only its evaluated location. A deliberate landmark edit updates its authored position.

Recompute shortest paths between recovered landmarks. For a painted surface, also verify that the boundary still encloses the selected interior. If that interior is ambiguous, retain the last accepted footprint for inspection and mark it for repair.

## First acceptance case

Use the external oblique over the ilium. Move it over a second tissue, then remove it. Verify that its old bulge clears, that the other tissue retains its contribution and that vertices and faces outside the affected region match the accepted mesh exactly. Split a triangle under a landmark, then rebuild the hull with the two sides of the ilium close together. Verify that recovery preserves the intended side and painted interior or explicitly requests repair. Repeat the rebuild and check that the authored coordinates have not drifted. Compare the contour, clearance, fold count and build time with the recorded single-oblique case.

The current tissue creation workflow documents the conversions this proposal would replace. CGAL supports geodesic endpoints inside triangle faces. Geometry Central also documents straightening a supplied surface path when the author's intended route matters. [Current tissue authoring](../tissues_022.md) · [CGAL surface shortest paths](https://doc.cgal.org/latest/Surface_mesh_shortest_path/index.html) · [Geometry Central geodesic paths](https://geometry-central.net/surface/algorithms/flip_geodesics/)

