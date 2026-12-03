// SPDX-License-Identifier: GPL-3.0-or-later
#include "guided_face_contacts.hpp"
#include "routing_kernel.hpp"

namespace af::guided {
namespace geometry=af::routing::kernel;
using Triangle=std::array<geometry::Vec,3>;
using Box=Eigen::AlignedBox<double,3>;
using Tree=igl::AABB<Vertices,3>;

static Triangle corners(const Query& query,int face) {
    Triangle result;
    for(int i=0;i<3;++i) {
        const auto xyz=query.vertices.row(query.triangles(face,i));
        result[i]={xyz.x(),xyz.y(),xyz.z()};
    }
    return result;
}

static void nearby(const Tree& node,const Box& box,std::vector<int>& selected) {
    if(!box.intersects(node.m_box)) return;
    if(node.m_primitive>=0) selected.push_back(node.m_primitive);
    else {
        nearby(*node.m_left,box,selected);
        nearby(*node.m_right,box,selected);
    }
}

static V3 vector(const geometry::Vec& v) { return {v.x,v.y,v.z}; }

using Polygon=std::vector<V3>;
static Polygon clip(const Polygon& input,const V3& edge,const V3& origin) {
    Polygon result;
    if(input.empty()) return result;
    V3 previous=input.back();
    double a=edge.dot(previous-origin);
    for(const V3& point:input) {
        const double b=edge.dot(point-origin);
        if((a<0)!=(b<0)) result.push_back(previous+(a/(a-b))*(point-previous));
        if(b>=0) result.push_back(point);
        previous=point;
        a=b;
    }
    return result;
}

static double penetration(const Triangle& shell,const Triangle& tissue,const V3& normal) {
    Polygon overlap{vector(tissue[0]),vector(tissue[1]),vector(tissue[2])};
    for(int i=0;i<3;++i) {
        const V3 a=vector(shell[i]), edge=vector(shell[(i+1)%3])-a;
        overlap=clip(overlap,normal.cross(edge),a);
    }
    double depth=0.;
    for(const V3& point:overlap) depth=std::max(depth,normal.dot(point-vector(shell[0])));
    return depth;
}

static geometry::AfSegmentPair nearest(const Triangle& shell,const Triangle& tissue,double gap) {
    geometry::AfSegmentPair best{};
    best.distance=gap;
    for(int i=0;i<3;++i) {
        auto forward=geometry::af_closest_segment_face(shell[i],shell[(i+1)%3],tissue.data(),0);
        if(forward.distance<best.distance) best=forward;
        auto reverse=geometry::af_closest_segment_face(tissue[i],tissue[(i+1)%3],shell.data(),0);
        if(reverse.distance<best.distance) { best=reverse; std::swap(best.line,best.surface); }
    }
    return best;
}

static void closest(const Triangle& shell,const Triangle& tissue,int face,double gap,const Witness& accept) {
    auto best=nearest(shell,tissue,gap);
    if(best.distance>=gap) return;
    Hit hit;
    hit.triangle=face;
    hit.point=vector(best.line);
    V3 probe=vector(best.surface);
    const V3 normal=(vector(shell[1])-vector(shell[0])).cross(vector(shell[2])-vector(shell[0])).normalized();
    const double depth=penetration(shell,tissue,normal);
    if(depth>0) probe=hit.point+depth*normal;
    hit.distance=(hit.point-probe).squaredNorm();
    accept(hit,probe);
}

void face_contacts(const Query& shell,const Query& tissue,const unsigned char* active,double gap,const Witness& accept,uint64_t cancel) {
    std::vector<int> candidates;
    for(int i=0;i<shell.triangles.rows();++i) {
        check_cancel(cancel);
        const auto ids=shell.triangles.row(i);
        if(!active[ids[0]]&&!active[ids[1]]&&!active[ids[2]]) continue;
        Box box;
        for(int k:ids) box.extend(shell.vertices.row(k).transpose());
        box.min().array()-=gap; box.max().array()+=gap;
        candidates.clear();
        nearby(tissue.tree,box,candidates);
        const auto shell_face=corners(shell,i);
        for(int j:candidates) closest(shell_face,corners(tissue,j),i,gap,accept);
    }
}
}
