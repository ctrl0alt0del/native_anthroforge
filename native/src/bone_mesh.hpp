#pragma once
// Preparation of a bone mesh for a graph SCP: weld, connected pieces, the closed-manifold check
// MCS needs, and assisted repair with a report of what changed. Reduction to the working
// resolution uses the quadric collapse of af::blender_mesh (bone_mesh_api.cpp).
#include <array>
#include <cstdint>
#include <map>
#include <vector>

namespace af::bone_mesh {
using Point=std::array<double,3>;
using Triangle=std::array<int,3>;

struct Soup {
    std::vector<Point> vertices;
    std::vector<Triangle> triangles;
};

struct Check {
    int64_t pieces=0,boundary_edges=0,nonmanifold_edges=0,nonmanifold_vertices=0;
    int64_t orientation_conflicts=0,degenerate=0;
    double volume=0,area=0,diagonal=0; // Signed volume: positive when facing outward.
    bool closed_manifold=false; // One closed, edge- and vertex-manifold, consistent, outward piece.
};

struct Changes {
    int64_t welded=0,degenerate=0,duplicates=0,unreferenced=0,flipped=0;
    int64_t holes_filled=0,holes_left=0,largest_hole=0; // Hole sizes in boundary edges.
};

struct RepairSettings {
    double weld=1e-6; // Weld distance, fraction of the bounding-box diagonal.
    double hole=0.25; // Largest filled hole perimeter, fraction of the diagonal.
};

using Edge=std::pair<int,int>; // Low vertex, high vertex.
struct EdgeUse { int faces=0,forward=0; std::vector<int> triangles; }; // forward: used low to high.
std::map<Edge,EdgeUse> edge_uses(const Soup& soup);
double signed_volume(const Soup& soup,const std::vector<int>& triangles);

double diagonal(const Soup& soup);
Soup weld(const Soup& soup,double distance,Changes& changes);
std::vector<int> pieces(const Soup& soup,int& count); // Per triangle; largest area first.
Soup select(const Soup& soup,const std::vector<int>& labels,int piece);
Check check(const Soup& soup);
Soup repair(const Soup& soup,const RepairSettings& settings,Changes& changes);
// Repair steps: weld, drop_faces, drop_unreferenced, orient, fill_holes, orient.
Soup drop_faces(const Soup& soup,Changes& changes); // Degenerate and duplicate triangles.
Soup drop_unreferenced(const Soup& soup,Changes& changes);
void fill_holes(Soup& soup,double perimeter,Changes& changes);
void orient(Soup& soup,Changes& changes); // Consistent per piece, then outward.
Soup taubin(const Soup& soup,int passes); // Shape-stage smoothing: lambda 0.5, mu -0.53 per pass.
}
