// Contract checks for af_skeleton_*: a capsule reduces to an axial chain, every input vertex
// belongs to exactly one node, results are deterministic and invalid meshes are rejected.
#include "anthroforge/mesh.h"
#include "anthroforge/skeleton.h"
#include <cmath>
#include <cstring>
#include <iostream>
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
}

int main() {
    const Mesh m=capsule(24,20,10.0,1.5);
    Graph first,second;
    AfSkeletonSettings defaults{};
    af_skeleton_default_settings(&defaults);
    const bool ok=af_skeleton_version()==1&&defaults.max_iterations==300&&extract(m,first)&&extract(m,second)
        &&partitions_vertices(first,m.count())&&axial_tree(first,1.5)&&same(first,second)&&invalid_inputs(m);
    if(!ok) { std::cerr<<"Native skeleton contract failed: "<<af_last_error()<<"\n"; return 1; }
    std::cout<<"Native skeleton contract passed ("<<first.nodes.size()/3<<" nodes)\n";
    return 0;
}
