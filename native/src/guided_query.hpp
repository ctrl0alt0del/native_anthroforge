#pragma once
#include "construction_internal.hpp"

namespace af::guided {
struct Query {
    const Vertices& vertices;
    const Triangles& triangles;
    igl::AABB<Vertices,3> tree;
    explicit Query(const Mesh& source):vertices(source.vertices),triangles(source.triangles) {
        if(!triangles.rows()) throw std::runtime_error("Empty guide query region.");
        tree.init(vertices,triangles);
    }
    Hit closest(const V3& position) const {
        Hit hit;
        Eigen::RowVector3d p;
        hit.distance=tree.squared_distance(vertices,triangles,position.transpose(),hit.triangle,p);
        if(hit.triangle<0) throw std::runtime_error("Missing guide query face.");
        hit.point=p.transpose();
        return hit;
    }
};
}
