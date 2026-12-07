// Mirror plane of a bone (specification §4.2): an automatic fit and the mirror residual.
#pragma once
#include "bone_mesh.hpp"
#include "mesh_internal.hpp"

namespace af::bone_mirror {
struct Plane {
    V3 point=V3::Zero();
    V3 normal=V3::UnitX(); // Unit length.
};

// Area-weighted RMS distance from reflected vertices to the surface, overall and for the
// vertices on each side of the plane (positive: along the normal, the plane included).
struct Residual {
    double rms=0;
    double positive=0;
    double negative=0;
};

struct FitSettings {
    int iterations=50;
    int patience=3; // Steps without a lower residual before a refinement stops.
    double trim=0.1; // Share of the worst matches each iteration ignores.
};

V3 reflect(const Plane& plane,const V3& point);
// Starts from the three principal planes through the centroid, refines each by matching
// reflected vertices to the surface, and keeps the plane with the lowest residual seen.
Plane fit(const Mesh& mesh,const FitSettings& settings={});
Residual residual(const Mesh& mesh,const Plane& plane);
// Mirror half (§4.3): the source side, cut at the plane, joined to its reflection with flipped
// winding along the plane. Side +1 keeps the side the normal points to, -1 the other side.
// Changes count the welded seam vertices and the faces dropped on the plane.
bone_mesh::Soup mirror_half(const Mesh& mesh,const Plane& plane,int side,bone_mesh::Changes& changes,uint64_t cancel);
}
