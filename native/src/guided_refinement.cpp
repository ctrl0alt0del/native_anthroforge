// SPDX-License-Identifier: GPL-3.0-or-later
#include "anthroforge/guided_displacement.h"
#include "construction_internal.hpp"
#include <unordered_map>

namespace af::guided {
struct Refinement {
    Points points;
    Faces faces;
    std::vector<int> parents;
    std::unordered_map<uint64_t,int> midpoints;
    double limit;
};

static int midpoint(Refinement& work,int a,int b) {
    if((work.points[a]-work.points[b]).squaredNorm()<=work.limit) return -1;
    const auto key=(uint64_t(std::min(a,b))<<32)|uint32_t(std::max(a,b));
    const auto [where,inserted]=work.midpoints.emplace(key,int(work.points.size()));
    if(inserted) {
        const V3 middle=.5*(work.points[a]+work.points[b]);
        work.points.push_back(middle);
    }
    return where->second;
}

static void split_one(Faces& faces,const Eigen::Vector3i& tri,const Eigen::Vector3i& m,int i) {
    const int a=tri[i],b=tri[(i+1)%3],c=tri[(i+2)%3];
    faces.push_back({a,m[i],c});
    faces.push_back({m[i],b,c});
}

static void split_two(Refinement& work,const Eigen::Vector3i& tri,const Eigen::Vector3i& m,int clean) {
    const int a=tri[clean],b=tri[(clean+1)%3],c=tri[(clean+2)%3];
    const int bc=m[(clean+1)%3],ca=m[(clean+2)%3];
    work.faces.push_back({bc,c,ca});
    if((work.points[a]-work.points[bc]).squaredNorm()<(work.points[b]-work.points[ca]).squaredNorm()) {
        work.faces.push_back({a,b,bc});
        work.faces.push_back({a,bc,ca});
    } else {
        work.faces.push_back({a,b,ca});
        work.faces.push_back({b,bc,ca});
    }
}

static void triangulate(Refinement& work,const Eigen::Vector3i& tri) {
    Eigen::Vector3i m;
    for(int i=0;i<3;++i) m[i]=midpoint(work,tri[i],tri[(i+1)%3]);
    const int count=(m.array()>=0).count();
    if(count==0) work.faces.push_back({tri[0],tri[1],tri[2]});
    if(count==1) for(int i=0;i<3;++i) if(m[i]>=0) split_one(work.faces,tri,m,i);
    if(count==2) for(int i=0;i<3;++i) if(m[i]<0) split_two(work,tri,m,i);
    if(count==3) {
        for(int i=0;i<3;++i) work.faces.push_back({tri[i],m[i],m[(i+2)%3]});
        work.faces.push_back({m[0],m[1],m[2]});
    }
}

static std::shared_ptr<Mesh> refine(const std::shared_ptr<Mesh>& base,double limit,uint64_t cancel) {
    Refinement work{{},{},{},{},limit};
    for(const auto& v:base->vertices.rowwise()) work.points.emplace_back(v);
    for(int i=0;i<base->triangles.rows();++i) {
        check_cancel(cancel);
        triangulate(work,base->triangles.row(i));
        if(work.faces.size()>262144) throw std::runtime_error("Guided chart exceeds the material budget.");
        work.parents.resize(work.faces.size(),i);
    }
    if(work.midpoints.empty()) return base;
    auto result=make_mesh(work.points,work.faces,cancel,false);
    refine_triangle_material(*base,*result,work.parents,cancel);
    return result;
}
}

uint64_t af_guided_chart_refine(uint64_t handle,int resolution,uint64_t cancel) {
    try {
        if(resolution<3||resolution>256) throw std::runtime_error("Invalid guided chart resolution.");
        auto current=af::mesh(handle);
        const auto extent=current->vertices.colwise().maxCoeff()-current->vertices.colwise().minCoeff();
        const double limit=extent.squaredNorm()/(resolution*resolution);
        for(int i=0;i<16;++i) {
            auto next=af::guided::refine(current,limit,cancel);
            if(next==current) return af::retain(current);
            current=std::move(next);
        }
        throw std::runtime_error("Guided chart refinement did not reach its requested edge length.");
    } catch(const std::exception& error) {af::set_error(error.what());return 0;}
}
