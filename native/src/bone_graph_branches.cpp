// Built skeleton: smoothed, resampled branches between key nodes, and the editing controls.
#include "bone_graph.hpp"
#include "skeleton_math.hpp"
#include <cmath>

namespace af::bone_graph {
using skeleton::add;
using skeleton::mul;
using skeleton::sub;

namespace {
std::vector<Point> smoothed(const Graph& g,const Path& path,int passes) {
    std::vector<Point> points;
    for(int v:path) points.push_back(g.nodes[v].p);
    for(int pass=0;pass<passes;++pass) {
        std::vector<Point> next=points;
        for(size_t i=1;i+1<points.size();++i) next[i]=mul(add(add(points[i-1],points[i+1]),mul(points[i],2)),0.25);
        points=std::move(next);
    }
    return points;
}

void resample(Branch& b,const std::vector<Point>& points,const std::vector<double>& arc,double spacing) {
    const double total=arc.back();
    const int count=std::max(2,int(std::round(total/spacing))+1);
    for(int k=0;k<count;++k) {
        const double t=total*k/(count-1);
        size_t i=1;
        while(i<arc.size()-1&&arc[i]<t) ++i;
        const double u=(t-arc[i-1])/std::max(arc[i]-arc[i-1],1e-12);
        b.samples.push_back(add(points[i-1],mul(sub(points[i],points[i-1]),u)));
        b.arc.push_back(t);
    }
}

class Builder {
public:
    Builder(const Graph& g,const Rules& rules):g(g),rules(rules) { s.diagonal=g.diagonal; }
    Skeleton run() {
        for(const Path& path:g.chains()) add_branch(path);
        for(Branch& b:s.branches) classify(b);
        homes();
        add_controls();
        return std::move(s);
    }
private:
    int key_of(int v) {
        const auto [found,inserted]=key_ids.emplace(v,int(s.keys.size()));
        if(inserted) s.keys.push_back({v,g.nodes[v].p,{}});
        return found->second;
    }
    void add_branch(const Path& path) {
        const std::vector<Point> points=smoothed(g,path,rules.smooth);
        const std::vector<double> arc=cumulative(points);
        if(arc.back()<1e-9) return;
        Branch b;
        resample(b,points,arc,rules.step*g.diagonal);
        b.length=arc.back();
        b.path=path;
        b.a=key_of(path.front());
        b.z=key_of(path.back());
        for(size_t i=1;i+1<path.size();++i) b.interior.push_back({path[i],arc[i]});
        const int id=int(s.branches.size());
        s.keys[b.a].incident.push_back({id,0});
        s.keys[b.z].incident.push_back({id,1});
        s.branches.push_back(std::move(b));
    }
    void classify(Branch& b) const {
        b.tangents=sample_tangents(b.samples);
        const bool ea=s.keys[b.a].incident.size()==1,ez=s.keys[b.z].incident.size()==1;
        b.kind=b.a==b.z?Kind::Loop:ea!=ez?Kind::Leaf:Kind::Internal;
        if(b.kind!=Kind::Leaf) return;
        const Path path=ea?b.path:Path(b.path.rbegin(),b.path.rend());
        b.thickness_ratio=leaf_score(g,path,Rank::Thickness);
        b.surface_share=leaf_score(g,path,Rank::Surface);
    }
    void homes() {
        set_homes(s);
        s.vertex_node.assign(g.vertex_count,-1);
        s.vertex_area=g.vertex_area;
        for(int v=0;v<int(g.nodes.size());++v) if(g.nodes[v].alive) for(int c:g.nodes[v].corr) s.vertex_node[c]=v;
    }
    void add_controls() {
        for(size_t k=0;k<s.keys.size();++k) {
            const ControlKind kind=s.keys[k].incident.size()==1?ControlKind::End:ControlKind::Junction;
            s.controls.push_back({s.keys[k].p,kind,int(k),-1});
        }
        for(size_t b=0;b<s.branches.size();++b) branch_controls(s.branches[b],int(b));
    }
    void branch_controls(Branch& b,int id) {
        b.controls.push_back({0,b.a});
        const int n=std::max(0,int(std::round(b.length/(rules.control_spacing*g.diagonal)))-1);
        for(int i=1;i<=n;++i) {
            const double at=b.length*i/(n+1);
            b.controls.push_back({at,int(s.controls.size())});
            s.controls.push_back({sample_at(b,at),ControlKind::Mid,-1,id});
        }
        b.controls.push_back({b.length,b.z});
    }
    const Graph& g;
    const Rules& rules;
    Skeleton s;
    std::unordered_map<int,int> key_ids;
};
}

std::vector<double> cumulative(const std::vector<Point>& points) {
    std::vector<double> arc{0};
    for(size_t i=1;i<points.size();++i) arc.push_back(arc[i-1]+skeleton::length(sub(points[i],points[i-1])));
    return arc;
}

std::vector<Point> sample_tangents(const std::vector<Point>& samples) {
    const size_t n=samples.size();
    std::vector<Point> tangents;
    for(size_t k=0;k<n;++k) {
        const Point v=sub(samples[std::min(k+1,n-1)],samples[k?k-1:0]);
        double l=skeleton::length(v);
        if(l==0) l=1;
        tangents.push_back({v[0]/l,v[1]/l,v[2]/l});
    }
    return tangents;
}

Point sample_at(const Branch& b,double at) {
    size_t k=1;
    while(k<b.arc.size()-1&&b.arc[k]<at) ++k;
    const double u=(at-b.arc[k-1])/std::max(b.arc[k]-b.arc[k-1],1e-12);
    return add(b.samples[k-1],mul(sub(b.samples[k],b.samples[k-1]),u));
}

void set_homes(Skeleton& s) {
    for(size_t b=0;b<s.branches.size();++b) for(const auto& entry:s.branches[b].interior) s.node_home[entry.first]={0,int(b)};
    for(size_t k=0;k<s.keys.size();++k) s.node_home[s.keys[k].node]={1,int(k)};
}

Skeleton branches(const Graph& g,const Rules& rules) { return Builder(g,rules).run(); }
}
