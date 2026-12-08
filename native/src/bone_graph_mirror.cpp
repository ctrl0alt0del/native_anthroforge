// Graph mirroring (specification §5.3): a prepared graph rebuilt from its source side and the
// midline, so that every later step can keep it exactly mirror-symmetric in twin pairs. Where the
// source side reached the rest of the graph only through the far side, the plane points that far
// region touched are linked on the plane, so mirroring keeps the graph connected.
#include "bone_graph.hpp"
#include "skeleton_math.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <map>
#include <numeric>
#include <stdexcept>
#include <tuple>

namespace af::bone_graph {
using skeleton::add;
using skeleton::dot;
using skeleton::mul;
using skeleton::sub;

namespace {
enum class Side { Source, Midline, Far };

double height(const Mirror& m,const Point& p) { return dot(m.normal,sub(p,m.point)); }

class Components {
public:
    explicit Components(size_t count):parent(count) { std::iota(parent.begin(),parent.end(),0); }
    int find(int v) {
        while(parent[size_t(v)]!=v) v=parent[size_t(v)]=parent[size_t(parent[size_t(v)])];
        return v;
    }
    bool unite(int a,int b) {
        a=find(a);
        b=find(b);
        if(a!=b) parent[size_t(std::max(a,b))]=std::min(a,b);
        return a!=b;
    }
    void grow(size_t count) { while(parent.size()<count) parent.push_back(int(parent.size())); }
private:
    std::vector<int> parent;
};

// Far-side regions (connected through far-side edges) and the plane points each touched: its
// midline neighbours and the crossings of its edges from source nodes.
struct Regions {
    std::vector<int> of; // Region of each original node, -1 off the far side.
    std::map<int,std::vector<int>> plane_points;
};

// A node within half its thickness of the plane is on the midline.
Regions far_regions(const Graph& g,const std::vector<Side>& sides) {
    Components components(g.nodes.size());
    for(int a=0;a<int(g.nodes.size());++a) {
        if(!g.nodes[a].alive||sides[size_t(a)]!=Side::Far) continue;
        for(int b:g.adjacency[a]) if(sides[size_t(b)]==Side::Far) components.unite(a,b);
    }
    Regions regions;
    for(int v=0;v<int(g.nodes.size());++v) regions.of.push_back(sides[size_t(v)]==Side::Far?components.find(v):-1);
    return regions;
}

std::vector<Side> classify(const Graph& g,const Mirror& m,int side) {
    std::vector<Side> sides(g.nodes.size(),Side::Far);
    for(size_t i=0;i<g.nodes.size();++i) {
        const double h=side*height(m,g.nodes[i].p);
        sides[i]=std::abs(h)<=0.5*g.nodes[i].r?Side::Midline:h>0?Side::Source:Side::Far;
    }
    return sides;
}

int add_node(Graph& g,const Point& p,double r) {
    g.nodes.push_back({p,{},true,r});
    g.adjacency.emplace_back();
    g.twin.push_back(-1);
    return int(g.nodes.size())-1;
}

void connect(Graph& g,int a,int b) {
    if(a==b) return;
    g.adjacency[a].add(b);
    g.adjacency[b].add(a);
}

void add_twins(Graph& out,const std::vector<Side>& sides) {
    for(size_t i=0;i<sides.size();++i) {
        if(!out.nodes[i].alive||sides[i]==Side::Far) continue;
        if(sides[i]==Side::Midline) {
            out.nodes[i].p=projected(*out.mirror,out.nodes[i].p);
            out.twin[i]=int(i);
            continue;
        }
        const int t=add_node(out,reflected(*out.mirror,out.nodes[i].p),out.nodes[i].r);
        out.twin[i]=t;
        out.twin[size_t(t)]=int(i);
    }
}

// A midline node where the edge from source node a to far node b crosses the plane.
int crossing(Graph& out,int a,int b) {
    const double ha=height(*out.mirror,out.nodes[a].p),hb=height(*out.mirror,out.nodes[b].p);
    const double t=ha/(ha-hb);
    const Point p=add(out.nodes[a].p,mul(sub(out.nodes[b].p,out.nodes[a].p),t));
    const double r=out.nodes[a].r+(out.nodes[b].r-out.nodes[a].r)*t;
    const int c=add_node(out,projected(*out.mirror,p),r);
    out.twin[size_t(c)]=c;
    return c;
}

void add_edge(Graph& out,const std::vector<Side>& sides,Regions& regions,int a,int b) {
    if(sides[size_t(a)]==Side::Far) std::swap(a,b);
    if(sides[size_t(a)]==Side::Far) return;
    const bool crosses=sides[size_t(b)]==Side::Far;
    if(crosses&&sides[size_t(a)]==Side::Midline) return regions.plane_points[regions.of[size_t(b)]].push_back(a);
    const int region=crosses?regions.of[size_t(b)]:-1;
    if(crosses) b=crossing(out,a,b);
    if(crosses) regions.plane_points[region].push_back(b);
    connect(out,a,b);
    connect(out,out.twin[size_t(a)],out.twin[size_t(b)]);
}

void add_edges(Graph& out,const Graph& g,const std::vector<Side>& sides,Regions& regions) {
    for(auto& neighbours:out.adjacency) neighbours.clear();
    for(int a=0;a<int(g.nodes.size());++a) {
        if(!g.nodes[a].alive) continue;
        for(int b:g.adjacency[a]) if(a<b) add_edge(out,sides,regions,a,b);
    }
    for(size_t i=0;i<sides.size();++i) if(sides[i]==Side::Far) out.nodes[i].alive=false;
}

Components kept_components(const Graph& g) {
    Components components(g.nodes.size());
    for(int a=0;a<int(g.nodes.size());++a) if(g.nodes[a].alive) for(int b:g.adjacency[a]) components.unite(a,b);
    return components;
}

// The plane points a far region connected, linked on the plane by the shortest edges that join
// parts not already connected, as in a minimum spanning tree.
void link(Graph& out,Components& components,const std::vector<int>& points) {
    std::vector<std::tuple<double,int,int>> edges;
    for(size_t i=0;i<points.size();++i) for(size_t j=i+1;j<points.size();++j) edges.emplace_back(out.length(points[i],points[j]),points[i],points[j]);
    std::sort(edges.begin(),edges.end());
    for(const auto& [length,a,b]:edges) if(components.unite(a,b)) connect(out,a,b);
}

void bridge(Graph& out,const Regions& regions) {
    Components components=kept_components(out);
    for(const auto& [region,points]:regions.plane_points) link(out,components,points);
}

int nearest_node(const Graph& g,const Point& p) {
    int best=-1;
    double distance=std::numeric_limits<double>::infinity();
    for(int i=0;i<int(g.nodes.size());++i) {
        const double d=skeleton::length(sub(g.nodes[i].p,p));
        if(g.nodes[i].alive&&d<distance) { best=i; distance=d; }
    }
    if(best<0) throw std::runtime_error("The mirrored graph has no nodes.");
    return best;
}

// Vertices of far-side nodes go to the remaining node nearest that far node.
void reassign(Graph& out,const Graph& g,const std::vector<Side>& sides) {
    std::vector<int> target(g.nodes.size(),-1);
    for(size_t i=0;i<g.nodes.size();++i) if(g.nodes[i].alive) target[i]=sides[i]==Side::Far?nearest_node(out,g.nodes[i].p):int(i);
    for(Node& n:out.nodes) n.corr.clear();
    for(int v=0;v<out.vertex_count;++v) {
        const int owner=g.vertex_node[size_t(v)];
        if(owner<0) continue;
        out.vertex_node[size_t(v)]=target[size_t(owner)];
        out.nodes[size_t(target[size_t(owner)])].corr.push_back(v);
    }
}

Mirror unit(const Mirror& m) {
    const double l=skeleton::length(m.normal);
    if(!(l>0)||!std::isfinite(l+m.point[0]+m.point[1]+m.point[2])) throw std::runtime_error("Invalid mirror plane.");
    return {m.point,mul(m.normal,1/l)};
}
}

Point reflected(const Mirror& m,const Point& p) { return sub(p,mul(m.normal,2*height(m,p))); }

Point projected(const Mirror& m,const Point& p) { return sub(p,mul(m.normal,height(m,p))); }

Graph mirrored(const Graph& prepared,const Mirror& mirror,int side) {
    if(side!=1&&side!=-1) throw std::runtime_error("The mirror source side must be +1 or -1.");
    if(prepared.mirror) throw std::runtime_error("The graph is already mirrored.");
    Graph out=prepared;
    out.mirror=unit(mirror);
    out.twin.assign(out.nodes.size(),-1);
    const std::vector<Side> sides=classify(prepared,*out.mirror,side);
    add_twins(out,sides);
    Regions regions=far_regions(prepared,sides);
    add_edges(out,prepared,sides,regions);
    bridge(out,regions);
    reassign(out,prepared,sides);
    return out;
}

Path twin_path(const Graph& g,const Path& path) {
    Path result;
    for(int v:path) {
        if(g.twin.empty()||g.twin[size_t(v)]<0) return {};
        result.push_back(g.twin[size_t(v)]);
    }
    return result;
}

// Each control's twin is the control nearest its reflection; -1 when none lies within 1e-6 x
// the diagonal, which a symmetric build never leaves.
std::vector<int> control_twins(const Skeleton& s,const Mirror& mirror) {
    std::vector<int> twins(s.controls.size(),-1);
    for(size_t c=0;c<s.controls.size();++c) {
        const Point target=reflected(mirror,s.controls[c].p);
        double best=1e-6*s.diagonal;
        for(size_t d=0;d<s.controls.size();++d) {
            const double distance=skeleton::length(sub(s.controls[d].p,target));
            if(distance<=best) { best=distance; twins[c]=int(d); }
        }
    }
    return twins;
}
}
