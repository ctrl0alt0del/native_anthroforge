// A built graph restored from the arrays af_bone_graph_copy writes (specification §8: opening a
// graph SCP never rebuilds structure). Key incidence follows branch order, as the builder adds it;
// vertex areas and the diagonal come from the working mesh. Every index is checked, so a damaged
// file is refused instead of being read out of range.
#include "anthroforge/bone_graph.h"
#include "bone_graph.hpp"
#include "skeleton_math.hpp"
#include <limits>
#include <stdexcept>

namespace af::bone_graph {
namespace {
struct Sizes { int64_t branches,keys,controls,samples,paths,entries,vertices; };
constexpr int64_t any_node=std::numeric_limits<int>::max();

void require(bool ok,const char* what) { if(!ok) throw std::runtime_error(what); }

int index(int64_t value,int64_t count,const char* what) {
    require(value>=0&&value<count,what);
    return int(value);
}

Point point(const double* values,int64_t i) { return {values[3*i],values[3*i+1],values[3*i+2]}; }

Sizes sizes_of(const int64_t* v) {
    require(v!=nullptr,"Missing saved graph sizes.");
    for(int i=0;i<7;++i) require(v[i]>=0&&v[i]<any_node,"Invalid saved graph sizes.");
    return {v[0],v[1],v[2],v[3],v[4],v[5],v[6]};
}

void check_offsets(const int64_t* offsets,int64_t count,int64_t total,const char* what) {
    require(offsets!=nullptr&&offsets[0]==0&&offsets[count]==total,what);
    for(int64_t i=0;i<count;++i) require(offsets[i]<=offsets[i+1],what);
}

void check_arrays(const AfBoneGraphArrays& a,const Sizes& n) {
    const void* needed[]{a.branch_keys,a.branch_kind,a.branch_length,a.branch_importance,a.samples,a.arc,
        a.tangents,a.paths,a.path_arc,a.key_nodes,a.key_points,a.control_points,a.control_kind,a.control_owner,
        a.control_arc,a.control_ids,a.vertex_nodes};
    for(const void* p:needed) require(p!=nullptr,"Missing saved graph array.");
    check_offsets(a.sample_offsets,n.branches,n.samples,"Invalid saved sample offsets.");
    check_offsets(a.path_offsets,n.branches,n.paths,"Invalid saved path offsets.");
    check_offsets(a.control_offsets,n.branches,n.entries,"Invalid saved branch control offsets.");
}

void restore_samples(Branch& b,const AfBoneGraphArrays& a,int64_t from,int64_t to) {
    require(to-from>=2,"A saved branch needs two samples.");
    for(int64_t k=from;k<to;++k) {
        b.samples.push_back(point(a.samples,k));
        b.tangents.push_back(point(a.tangents,k));
        b.arc.push_back(a.arc[k]);
    }
}

void restore_path(Branch& b,const AfBoneGraphArrays& a,int64_t from,int64_t to) {
    require(to-from>=2,"A saved branch path needs two nodes.");
    for(int64_t k=from;k<to;++k) b.path.push_back(index(a.paths[k],any_node,"Invalid saved path node."));
    for(int64_t k=from+1;k+1<to;++k) b.interior.push_back({int(a.paths[k]),a.path_arc[k]});
}

void restore_controls(Branch& b,const AfBoneGraphArrays& a,const Sizes& n,int64_t from,int64_t to) {
    require(to-from>=2,"A saved branch needs its end controls.");
    for(int64_t k=from;k<to;++k) b.controls.push_back({a.control_arc[k],index(a.control_ids[k],n.controls,"Invalid saved control id.")});
}

Branch restore_branch(const AfBoneGraphArrays& a,const Sizes& n,int64_t i) {
    Branch b;
    b.a=index(a.branch_keys[2*i],n.keys,"Invalid saved branch key.");
    b.z=index(a.branch_keys[2*i+1],n.keys,"Invalid saved branch key.");
    b.kind=Kind(index(a.branch_kind[i],3,"Invalid saved branch kind."));
    b.length=a.branch_length[i];
    b.thickness_ratio=a.branch_importance[2*i];
    b.surface_share=a.branch_importance[2*i+1];
    restore_samples(b,a,a.sample_offsets[i],a.sample_offsets[i+1]);
    restore_path(b,a,a.path_offsets[i],a.path_offsets[i+1]);
    restore_controls(b,a,n,a.control_offsets[i],a.control_offsets[i+1]);
    return b;
}

void restore_keys(Skeleton& s,const AfBoneGraphArrays& a,const Sizes& n) {
    for(int64_t k=0;k<n.keys;++k) s.keys.push_back({index(a.key_nodes[k],any_node,"Invalid saved key node."),point(a.key_points,k),{}});
    for(size_t b=0;b<s.branches.size();++b) {
        s.keys[size_t(s.branches[b].a)].incident.push_back({int(b),0});
        s.keys[size_t(s.branches[b].z)].incident.push_back({int(b),1});
    }
    for(int64_t k=0;a.key_degree&&k<n.keys;++k)
        require(a.key_degree[k]==int64_t(s.keys[size_t(k)].incident.size()),"Saved key degrees do not match the branches.");
}

Control restore_control(const AfBoneGraphArrays& a,const Sizes& n,int64_t c) {
    const auto kind=ControlKind(index(a.control_kind[c],3,"Invalid saved control kind."));
    const bool mid=kind==ControlKind::Mid;
    const int owner=index(a.control_owner[c],mid?n.branches:n.keys,"Invalid saved control owner.");
    return {point(a.control_points,c),kind,mid?-1:owner,mid?owner:-1};
}

void restore_vertices(Skeleton& s,const AfBoneGraphArrays& a,const Sizes& n,const skeleton::Mesh& mesh) {
    require(int64_t(mesh.vertices.size()/3)==n.vertices,"The saved graph does not match the working mesh.");
    for(int64_t v=0;v<n.vertices;++v) s.vertex_node.push_back(index(a.vertex_nodes[v]+1,any_node,"Invalid saved vertex node.")-1);
    s.vertex_area=vertex_area(mesh);
    s.diagonal=skeleton::diagonal(mesh.vertices);
}

void restore_twins(Skeleton& s,const int64_t* twins) {
    for(size_t c=0;twins&&c<s.controls.size();++c)
        s.control_twin.push_back(index(twins[c],int64_t(s.controls.size()),"Invalid saved control twin."));
}
}

Skeleton restore(const AfBoneGraphArrays& arrays,const int64_t* sizes,const int64_t* twins,const skeleton::Mesh& mesh) {
    const Sizes n=sizes_of(sizes);
    check_arrays(arrays,n);
    Skeleton s;
    for(int64_t b=0;b<n.branches;++b) s.branches.push_back(restore_branch(arrays,n,b));
    restore_keys(s,arrays,n);
    for(int64_t c=0;c<n.controls;++c) s.controls.push_back(restore_control(arrays,n,c));
    restore_vertices(s,arrays,n,mesh);
    set_homes(s);
    restore_twins(s,twins);
    return s;
}
}
