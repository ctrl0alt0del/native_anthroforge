#pragma once
#include "bone_skin.hpp"
#include "bone_mesh.hpp"
#include <functional>

namespace af::bone_skin {
using Points=std::vector<Point>;
using Triangle=bone_mesh::Triangle;
using Neighbors=std::vector<std::vector<std::pair<int,double>>>;
using Predict=std::function<void(const std::vector<ControlValue>&,double*)>;

// Immutable after binding. Every evaluation starts from the same rest data.
struct Surface {
    Points rest,controls;
    std::vector<Triangle> faces;
    Neighbors neighbors;
    std::vector<int> interior;
    double diagonal,radius,epsilon;

    Surface(const bone_graph::Skeleton& graph,const std::vector<double>& points,
        const int64_t* triangles,int64_t count);
    void update(const std::vector<ControlValue>& values,double* output,const Predict& predict) const;
    bool inside(const Points& vertices,const Point& p) const;
};

// A single parallel displacement preserves projected barycentric coordinates.
// Only the listed controls must be protected. The mover starts at origin.
struct Translation {
    int mover;
    Point origin,axis;
    double distance;
};
Points directional(const Surface& surface,const Points& base,const Points& prediction,
    const Points& targets,const std::vector<int>& protect,const Translation& move);
}
