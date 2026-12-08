// Contract checks for af_skeleton_*: a capsule reduces to an axial chain, every input vertex
// belongs to exactly one node, results are deterministic and invalid meshes are rejected.
// The graph stage builds the capsule into one branch whose skinning carries the surface, and its
// mirrored graph is all midline, and its copied arrays restore to the same graph; FK has a root inside the graph, no loops and leaves values
// unchanged for a zero rotation. Preparation
// finds the capsule closed and manifold, and reduction keeps it so; its mirror fit is exact and
// its mirror half closed.
#include "anthroforge/bone_graph.h"
#include "anthroforge/bone_mesh.h"
#include "anthroforge/bone_mirror.h"
#include "anthroforge/bone_skin.h"
#include "anthroforge/mesh.h"
#include "anthroforge/skeleton.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <iostream>
#include <numeric>
#include <utility>
#include <vector>

namespace {
struct Mesh {
    std::vector<double> vertices;
    std::vector<int64_t> triangles;
    int64_t count() const { return int64_t(vertices.size()/3); }
};

struct Graph {
    std::vector<double> nodes;
    std::vector<int64_t> edges,offsets,correspondence;
};

void ring(Mesh& m,double z,double radius,int sides) {
    for(int j=0;j<sides;++j) {
        const double a=2*M_PI*j/sides;
        m.vertices.insert(m.vertices.end(),{radius*std::cos(a),radius*std::sin(a),z});
    }
}

void band(Mesh& m,int64_t lower,int64_t upper,int sides) {
    for(int j=0;j<sides;++j) {
        const int64_t a=lower+j,b=lower+(j+1)%sides,c=upper+j,d=upper+(j+1)%sides;
        m.triangles.insert(m.triangles.end(),{a,b,d,a,d,c});
    }
}

void cap(Mesh& m,int64_t first,int sides,double z,bool top) {
    m.vertices.insert(m.vertices.end(),{0.,0.,z});
    const int64_t pole=m.count()-1;
    for(int j=0;j<sides;++j) {
        const int64_t a=first+j,b=first+(j+1)%sides;
        if(top) m.triangles.insert(m.triangles.end(),{a,b,pole}); else m.triangles.insert(m.triangles.end(),{b,a,pole});
    }
}

Mesh capsule(int rings,int sides,double height,double radius) { // Closed, outward, along +Z.
    Mesh m;
    for(int i=0;i<rings;++i) {
        const double t=double(i)/(rings-1),bulge=std::sin(M_PI*(0.15+0.7*t));
        ring(m,height*t,radius*bulge,sides);
    }
    for(int i=0;i+1<rings;++i) band(m,int64_t(i)*sides,int64_t(i+1)*sides,sides);
    cap(m,0,sides,-0.2*radius,false);
    cap(m,int64_t(rings-1)*sides,sides,height+0.2*radius,true);
    return m;
}

bool read(uint64_t handle,Graph& g) {
    int64_t sizes[4]{};
    if(!handle||af_skeleton_sizes(handle,sizes)) return false;
    g.nodes.resize(size_t(3*sizes[0])); g.edges.resize(size_t(2*sizes[1]));
    g.offsets.resize(size_t(sizes[0]+1)); g.correspondence.resize(size_t(sizes[2]));
    double stats[1]{};
    const bool ok=!af_skeleton_copy(handle,g.nodes.data(),g.edges.data(),g.offsets.data(),g.correspondence.data(),stats);
    af_skeleton_release(handle);
    return ok&&sizes[3]>0&&stats[0]>0&&stats[0]<0.1;
}

bool extract(const Mesh& m,Graph& g) {
    return read(af_skeleton_extract(m.vertices.data(),m.count(),m.triangles.data(),int64_t(m.triangles.size()/3),nullptr,0),g);
}

bool partitions_vertices(const Graph& g,int64_t count) {
    std::vector<int> uses(size_t(count),0);
    for(int64_t v:g.correspondence) if(v<0||v>=count||uses[size_t(v)]++) return false;
    for(int64_t v=0;v<count;++v) if(!uses[size_t(v)]) return false;
    return true;
}

bool axial_tree(const Graph& g,double radius) {
    const size_t nodes=g.nodes.size()/3;
    if(nodes<3||g.edges.size()/2!=nodes-1) return false; // Connected and acyclic.
    for(size_t i=0;i<nodes;++i) if(std::hypot(g.nodes[3*i],g.nodes[3*i+1])>0.1*radius) return false;
    return true;
}

bool same(const Graph& a,const Graph& b) {
    return a.nodes.size()==b.nodes.size()&&!std::memcmp(a.nodes.data(),b.nodes.data(),a.nodes.size()*sizeof(double))
        &&a.edges==b.edges&&a.offsets==b.offsets&&a.correspondence==b.correspondence;
}

bool rejects(Mesh m,const char* expected) {
    const uint64_t handle=af_skeleton_extract(m.vertices.data(),m.count(),m.triangles.data(),int64_t(m.triangles.size()/3),nullptr,0);
    if(handle) { af_skeleton_release(handle); return false; }
    return std::strstr(af_last_error(),expected)!=nullptr;
}

bool invalid_inputs(const Mesh& m) {
    Mesh open=m, flipped=m;
    open.triangles.resize(open.triangles.size()-3);
    for(size_t t=0;t<flipped.triangles.size();t+=3) std::swap(flipped.triangles[t+1],flipped.triangles[t+2]);
    return rejects(open,"not closed")&&rejects(flipped,"face outward")
        &&af_skeleton_extract(nullptr,0,nullptr,0,nullptr,0)==0&&af_skeleton_sizes(987654,nullptr)==1;
}

uint64_t prepare(const Mesh& m,const Graph& g) {
    const AfBoneGraphInput input{g.nodes.data(),int64_t(g.nodes.size()/3),g.edges.data(),int64_t(g.edges.size()/2),
        g.offsets.data(),g.correspondence.data(),m.vertices.data(),m.count(),m.triangles.data(),int64_t(m.triangles.size()/3)};
    return af_bone_graph_prepare(&input);
}

bool one_branch(uint64_t built,int64_t& controls) { // Sizes: B, K, C, S, P, E, V.
    int64_t sizes[7]{};
    if(!built||af_bone_graph_sizes(built,sizes)) return false;
    controls=sizes[2];
    return sizes[0]==1&&sizes[1]==2&&sizes[2]>=2&&sizes[3]>2;
}

using Value=std::array<double,9>; // dx dy dz, rotation vector, scale, width, thickness.

std::vector<double> deform(uint64_t binding,int64_t controls,const Value& value,size_t count) {
    std::vector<double> values,output(count);
    for(int64_t c=0;c<controls;++c) values.insert(values.end(),value.begin(),value.end());
    if(af_bone_skin_deform(binding,values.data(),controls,output.data())) output.clear();
    return output;
}

bool carried(const Mesh& m,const std::vector<double>& rest,const std::vector<double>& moved,const double* shift) {
    bool ok=rest.size()==m.vertices.size()&&moved.size()==m.vertices.size();
    for(size_t i=0;ok&&i<rest.size();++i)
        ok=std::fabs(rest[i]-m.vertices[i])<1e-9&&std::fabs(moved[i]-m.vertices[i]-shift[i%3])<1e-9;
    return ok;
}

bool frames_are_orthonormal(uint64_t binding,int64_t controls) {
    std::vector<double> axes(size_t(9*controls));
    if(af_bone_skin_axes(binding,axes.data())) return false;
    bool ok=true;
    for(size_t c=0;ok&&c<size_t(controls);++c)
        for(size_t i=0;i<3;++i)
            for(size_t j=0;j<3;++j) {
                const double* a=&axes[9*c+3*i];
                const double* b=&axes[9*c+3*j];
                ok=ok&&std::fabs(a[0]*b[0]+a[1]*b[1]+a[2]*b[2]-(i==j?1:0))<1e-9;
            }
    return ok;
}

// Rest keeps the surface, a uniform shift translates it, node frames are orthonormal and a zero
// width is rejected.
bool carries(const Mesh& m,uint64_t built,int64_t controls) {
    std::vector<int64_t> source(size_t(m.count()));
    std::iota(source.begin(),source.end(),int64_t(0));
    const uint64_t binding=af_bone_skin_bind(built,m.vertices.data(),m.count(),source.data(),0.035);
    const Value rest{0,0,0,0,0,0,1,1,1},moved{1,-2,0.5,0,0,0,1,1,1};
    const bool ok=binding&&carried(m,deform(binding,controls,rest,m.vertices.size()),deform(binding,controls,moved,m.vertices.size()),moved.data())
        &&deform(binding,controls-1,rest,m.vertices.size()).empty()&&frames_are_orthonormal(binding,controls)
        &&deform(binding,controls,Value{0,0,0,0,0,0,1,0,1},m.vertices.size()).empty();
    af_bone_skin_release(binding);
    return ok;
}

bool fk_contract(uint64_t built,int64_t controls) {
    int64_t root=-1;
    std::vector<uint8_t> loop(size_t(controls),1);
    std::vector<double> values,output(size_t(9*controls));
    for(int64_t c=0;c<controls;++c) values.insert(values.end(),{0.5,0,0,0,0,0.2,1,1,1});
    const double none[3]{0,0,0};
    bool ok=!af_bone_skin_fk_root(built,&root)&&root>=0&&root<controls&&!af_bone_skin_in_loop(built,loop.data())
        &&std::all_of(loop.begin(),loop.end(),[](uint8_t x) { return x==0; })
        &&!af_bone_skin_fk_rotate(built,values.data(),controls,root,root,none,output.data());
    for(size_t i=0;ok&&i<values.size();++i) ok=std::fabs(output[i]-values[i])<1e-12;
    return ok&&af_bone_skin_fk_rotate(built,values.data(),controls,controls,root,none,output.data())!=0;
}

std::vector<double> control_points(uint64_t prepared,const AfBoneGraphRules& rules) {
    const uint64_t built=af_bone_graph_build(prepared,3.0,&rules);
    std::vector<double> points(3*64);
    AfBoneGraphArrays arrays{};
    arrays.control_points=points.data();
    if(!built||af_bone_graph_copy(built,&arrays)) points.clear();
    af_bone_graph_release(built);
    return points;
}

// A handle slides along the capsule's axis to the point nearest its target; every other control
// stays exactly; ends and invalid slides are rejected.
bool slides(uint64_t prepared) {
    AfBoneGraphRules rules{};
    af_bone_graph_default_rules(&rules);
    const std::vector<double> before=control_points(prepared,rules);
    const double target[3]{before[6]+0.5,before[7],before[8]+0.3};
    int64_t replaced=0,nodes[4]{};
    double t[2]{};
    const bool end_refused=af_bone_graph_slide(prepared,3.0,&rules,0,target,&replaced,nodes,t)!=0;
    bool ok=end_refused&&!af_bone_graph_slide(prepared,3.0,&rules,2,target,&replaced,nodes,t)&&replaced==-1;
    rules.slide_nodes=nodes;
    rules.slide_t=t;
    rules.slide_count=1;
    const std::vector<double> after=control_points(prepared,rules);
    ok=ok&&!after.empty()&&std::fabs(after[8]-before[8]-0.3)<0.03&&std::fabs(after[6]-before[6])<0.05;
    for(size_t i=0;ok&&i<after.size();++i) ok=i/3==2||after[i]==before[i];
    const int64_t bad[4]{-1,0,0,1};
    rules.slide_nodes=bad;
    return ok&&af_bone_graph_build(prepared,3.0,&rules)==0;
}

// The capsule's axis lies on the plane x = 0, so its mirrored graph is all midline: every node and
// control is its own twin. A plain graph has no control twins.
bool mirrored_graph(uint64_t prepared,uint64_t plain) {
    const double plane[6]{0,0,0,1,0,0};
    const uint64_t mirrored=af_bone_graph_mirror(prepared,plane,1);
    const uint64_t built=mirrored?af_bone_graph_build(mirrored,3.0,nullptr):0;
    int64_t sizes[7]{};
    std::vector<int64_t> twins;
    if(built&&!af_bone_graph_sizes(built,sizes)) twins.resize(size_t(sizes[2]));
    bool ok=!twins.empty()&&!af_bone_graph_control_twins(built,twins.data())&&af_bone_graph_control_twins(plain,twins.data())!=0;
    for(size_t c=0;ok&&c<twins.size();++c) ok=twins[c]==int64_t(c);
    ok=ok&&af_bone_graph_mirror(mirrored,plane,1)==0&&af_bone_graph_mirror(prepared,plane,0)==0;
    af_bone_graph_release(built);
    af_bone_graph_release(mirrored);
    return ok;
}

struct Saved { // Every array of a built graph, as af_bone_graph_copy writes them.
    int64_t sizes[7]{};
    std::vector<int64_t> keys,kinds,sample_at,path_at,paths,key_nodes,control_kind,owners,control_at,ids,vertex_nodes;
    std::vector<double> lengths,importance,samples,arc,tangents,path_arc,key_points,points,control_arc;
    AfBoneGraphArrays arrays{};
};

bool save(uint64_t built,Saved& s) { // Sizes: B, K, C, S, P, E, V.
    if(af_bone_graph_sizes(built,s.sizes)) return false;
    const auto n=[&s](int i,int64_t by=1,int64_t plus=0) { return size_t(s.sizes[i]*by+plus); };
    s.keys.resize(n(0,2)); s.kinds.resize(n(0)); s.lengths.resize(n(0)); s.importance.resize(n(0,2));
    s.sample_at.resize(n(0,1,1)); s.samples.resize(n(3,3)); s.arc.resize(n(3)); s.tangents.resize(n(3,3));
    s.path_at.resize(n(0,1,1)); s.paths.resize(n(4)); s.path_arc.resize(n(4)); s.key_nodes.resize(n(1));
    s.key_points.resize(n(1,3)); s.points.resize(n(2,3)); s.control_kind.resize(n(2)); s.owners.resize(n(2));
    s.control_at.resize(n(0,1,1)); s.control_arc.resize(n(5)); s.ids.resize(n(5)); s.vertex_nodes.resize(n(6));
    s.arrays={s.keys.data(),s.kinds.data(),s.lengths.data(),s.importance.data(),s.sample_at.data(),s.samples.data(),
        s.arc.data(),s.tangents.data(),s.path_at.data(),s.paths.data(),s.path_arc.data(),s.key_nodes.data(),
        s.key_points.data(),nullptr,s.points.data(),s.control_kind.data(),s.owners.data(),s.control_at.data(),
        s.control_arc.data(),s.ids.data(),s.vertex_nodes.data()};
    return !af_bone_graph_copy(built,&s.arrays);
}

// A copied graph restores to the same graph; a damaged key index and a wrong mesh are refused.
bool restores(const Mesh& m,uint64_t built) {
    Saved first,second;
    const AfBoneGraphInput mesh{nullptr,0,nullptr,0,nullptr,nullptr,m.vertices.data(),m.count(),m.triangles.data(),int64_t(m.triangles.size()/3)};
    const uint64_t restored=save(built,first)?af_bone_graph_restore(&first.arrays,first.sizes,nullptr,&mesh):0;
    bool ok=restored&&save(restored,second)&&second.points==first.points&&second.path_arc==first.path_arc&&second.samples==first.samples;
    first.keys[0]=99;
    const AfBoneGraphInput fewer{nullptr,0,nullptr,0,nullptr,nullptr,m.vertices.data(),m.count()-1,m.triangles.data(),1};
    ok=ok&&af_bone_graph_restore(&first.arrays,first.sizes,nullptr,&mesh)==0&&af_bone_graph_restore(&second.arrays,second.sizes,nullptr,&fewer)==0;
    af_bone_graph_release(restored);
    return ok;
}

bool graph_stage(const Mesh& m,const Graph& g) {
    const uint64_t prepared=prepare(m,g);
    const uint64_t built=prepared?af_bone_graph_build(prepared,3.0,nullptr):0;
    int64_t controls=0;
    const bool ok=one_branch(built,controls)&&carries(m,built,controls)&&fk_contract(built,controls)
        &&af_bone_graph_build(987654,3.0,nullptr)==0&&slides(prepared)&&mirrored_graph(prepared,built)&&restores(m,built);
    af_bone_graph_release(built);
    af_bone_graph_release(prepared);
    return ok;
}

uint64_t create(const Mesh& m) {
    std::vector<int64_t> offsets;
    for(size_t i=0;i<=m.triangles.size()/3;++i) offsets.push_back(int64_t(3*i));
    return af_mesh_create(m.vertices.data(),m.count(),m.triangles.data(),offsets.data(),int64_t(m.triangles.size()/3));
}

bool prepares(const Mesh& m) {
    const uint64_t mesh=create(m);
    AfBoneMeshReport report{},reduced_report{};
    const uint64_t reduced=mesh?af_bone_mesh_reduce(mesh,300,&reduced_report,0):0;
    const bool ok=mesh&&!af_bone_mesh_check(mesh,&report)&&report.closed_manifold&&report.pieces==1
        &&reduced&&reduced_report.closed_manifold&&af_bone_mesh_reduce(mesh,2,&reduced_report,0)==0;
    af_mesh_release(reduced);
    af_mesh_release(mesh);
    return ok;
}

// The capsule is mirror-symmetric, so the fitted plane and the plane x = 0 reflect it onto itself,
// and its mirror half is closed again.
bool mirrors(const Mesh& m) {
    const uint64_t mesh=create(m);
    double plane[6]{};
    const double across_x[6]{0,0,0,1,0,0},flat[6]{0,0,0,0,0,0};
    AfBoneMirrorResidual fitted{},given{};
    const bool ok=mesh&&!af_bone_mirror_fit(mesh,plane,&fitted)&&fitted.rms<1e-9
        &&std::abs(std::hypot(plane[3],plane[4],plane[5])-1)<1e-12
        &&!af_bone_mirror_residual(mesh,across_x,&given)&&given.rms<1e-9&&af_bone_mirror_residual(mesh,flat,&given)!=0;
    AfBoneMeshReport report{};
    const uint64_t half=mesh?af_bone_mirror_half(mesh,across_x,-1,&report,0):0;
    const bool rebuilt=half&&report.closed_manifold&&report.welded>0&&af_bone_mirror_half(mesh,across_x,0,&report,0)==0;
    af_mesh_release(half);
    af_mesh_release(mesh);
    return ok&&rebuilt;
}
}

int main() {
    const Mesh m=capsule(24,20,10.0,1.5);
    Graph first,second;
    AfSkeletonSettings defaults{};
    af_skeleton_default_settings(&defaults);
    const bool ok=af_skeleton_version()==1&&defaults.max_iterations==300&&extract(m,first)&&extract(m,second)
        &&partitions_vertices(first,m.count())&&axial_tree(first,1.5)&&same(first,second)&&invalid_inputs(m)&&graph_stage(m,first)
        &&prepares(m)&&mirrors(m);
    if(!ok) { std::cerr<<"Native skeleton contract failed: "<<af_last_error()<<"\n"; return 1; }
    std::cout<<"Native skeleton contract passed ("<<first.nodes.size()/3<<" nodes)\n";
    return 0;
}
