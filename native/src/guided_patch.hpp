#pragma once
#include "construction_internal.hpp"
#include <map>
#include <set>

namespace af::guided {
using Edge=std::pair<int,int>;
using Triangle=std::array<int,3>;
inline Edge edge(int a,int b) { return std::minmax(a,b); }
struct CutFace {
    std::set<int> extra;
    std::vector<Edge> cuts;
};
struct Patch {
    const Mesh& guide;
    Points points;
    std::map<Edge,std::vector<int>> borders;
    std::map<int,CutFace> cuts;
    std::set<Edge> barrier;
    std::vector<Triangle> cells;
    std::vector<int> parents;
    explicit Patch(const Mesh& source);
    void split(uint64_t cancel);
    void add_cell(Triangle triangle,int parent);
    V3 weights(int face,const V3& p) const;
    void boundary(const double* xyz,const int* faces,int count);
    std::shared_ptr<Mesh> selected(int face,const V3& witness,uint64_t cancel) const;
};
void triangulate(Patch& patch,int face,const CutFace& cuts);
}
