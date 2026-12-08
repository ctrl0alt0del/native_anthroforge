// FK rotation of graph controls. Controls are joined by the branch segments between consecutive
// controls; a control's downstream part is what the FK root cannot reach without passing it. An FK
// edit moves downstream controls rigidly about the deformed control and sets every turned
// control's rotation so that its frame (rotation times bend) turns by the same rotation.
#include "bone_skin.hpp"
#include "bone_skin_rotation.hpp"
#include <algorithm>
#include <limits>
#include <queue>
#include <stdexcept>
#include <unordered_map>

namespace af::bone_skin {
using bone_graph::Branch;
using bone_graph::Skeleton;
using skeleton::add;
using skeleton::sub;

namespace {
struct Segment { int a=0,b=0; double length=0; };

class ControlGraph {
public:
    explicit ControlGraph(const Skeleton& s):adjacency(s.controls.size()) {
        for(const Branch& b:s.branches)
            for(size_t i=0;i+1<b.controls.size();++i) join(b.controls[i],b.controls[i+1]);
    }

    std::vector<char> reach(int from,int blocked_node=-1,int blocked_segment=-1) const {
        std::vector<char> seen(adjacency.size(),0);
        std::vector<int> stack;
        const auto push=[&](int v) {
            if(v==blocked_node||seen[size_t(v)]) return;
            seen[size_t(v)]=1;
            stack.push_back(v);
        };
        push(from);
        while(!stack.empty()) {
            const int v=stack.back();
            stack.pop_back();
            for(const int e:adjacency[size_t(v)]) if(e!=blocked_segment) push(other(e,v));
        }
        return seen;
    }

    double eccentricity(int from) const { // Farthest reachable control along the graph.
        const std::vector<double> d=distances(from);
        double farthest=0;
        for(const double x:d) if(std::isfinite(x)) farthest=std::max(farthest,x);
        return farthest;
    }

    std::vector<char> on_cycle() const { // Ends of every segment that is not a bridge.
        std::vector<char> result(adjacency.size(),0);
        for(size_t e=0;e<segments.size();++e) {
            const Segment& g=segments[e];
            if(reach(g.a,-1,int(e))[size_t(g.b)]) result[size_t(g.a)]=result[size_t(g.b)]=1;
        }
        return result;
    }

private:
    using Entry=std::pair<double,int>;
    using Queue=std::priority_queue<Entry,std::vector<Entry>,std::greater<>>;

    void join(const std::pair<double,int>& a,const std::pair<double,int>& b) {
        adjacency[size_t(a.second)].push_back(int(segments.size()));
        if(a.second!=b.second) adjacency[size_t(b.second)].push_back(int(segments.size()));
        segments.push_back({a.second,b.second,b.first-a.first});
    }

    int other(int e,int v) const { return segments[size_t(e)].a==v?segments[size_t(e)].b:segments[size_t(e)].a; }

    std::vector<double> distances(int from) const { // Dijkstra.
        std::vector<double> d(adjacency.size(),std::numeric_limits<double>::infinity());
        Queue queue;
        d[size_t(from)]=0;
        queue.push({0,from});
        while(!queue.empty()) {
            const auto [dv,v]=queue.top();
            queue.pop();
            if(dv<=d[size_t(v)]) relax(v,dv,d,queue);
        }
        return d;
    }

    void relax(int v,double dv,std::vector<double>& d,Queue& queue) const {
        for(const int e:adjacency[size_t(v)]) {
            const int w=other(e,v);
            const double dw=dv+segments[size_t(e)].length;
            if(dw<d[size_t(w)]) { d[size_t(w)]=dw; queue.push({dw,w}); }
        }
    }

    std::vector<std::vector<int>> adjacency; // Segment ids per control.
    std::vector<Segment> segments;
};

std::unordered_map<int,double> interior_arcs(const Skeleton& s) { // Raw node to its arc length.
    std::unordered_map<int,double> arcs;
    for(const Branch& b:s.branches) for(const auto& [node,arc]:b.interior) arcs[node]=arc;
    return arcs;
}

void share(std::vector<double>& surface,const Branch& b,double arc,double area) {
    const Span w=span(b,arc);
    surface[size_t(b.controls[w.lo].second)]+=area*(1-w.u);
    surface[size_t(b.controls[w.hi].second)]+=area*w.u;
}

std::vector<double> control_surface(const Skeleton& s) { // Mesh area each control carries.
    std::vector<double> surface(s.controls.size(),0);
    if(!s.vertex_area) return surface;
    const std::unordered_map<int,double> arcs=interior_arcs(s);
    for(size_t v=0;v<s.vertex_node.size();++v) {
        const auto home=s.node_home.find(s.vertex_node[v]);
        if(home==s.node_home.end()) continue;
        const double area=(*s.vertex_area)[v];
        const auto [on_key,id]=home->second;
        if(on_key) surface[size_t(id)]+=area; // Key controls share their key's id.
        else share(surface,s.branches[size_t(id)],arcs.at(s.vertex_node[v]),area);
    }
    return surface;
}

std::vector<char> turned(const ControlGraph& g,int control,int root) { // The control and its downstream part.
    const std::vector<char> upstream=g.reach(root,control);
    std::vector<char> result=g.reach(control);
    for(size_t i=0;i<result.size();++i) if(upstream[i]) result[i]=0;
    return result;
}

size_t nearest_sample(const Branch& b,double arc) {
    const size_t k=size_t(std::lower_bound(b.arc.begin(),b.arc.end(),arc)-b.arc.begin());
    if(k==b.arc.size()) return k-1;
    return k>0&&arc-b.arc[k-1]<b.arc[k]-arc?k-1:k;
}

// Per control, the change of bend a frame's rotation must absorb: old bend after the inverse new
// bend, averaged over the control's branches (several at a junction).
std::vector<Quaternion> rebend(const Skeleton& s,const std::vector<Frame>& before,const std::vector<Frame>& after) {
    std::vector<Quaternion> sum(s.controls.size(),Quaternion{0,0,0,0});
    for(size_t b=0,first=0;b<s.branches.size();first+=s.branches[b++].samples.size()) {
        const Branch& br=s.branches[b];
        for(const auto& [arc,id]:br.controls) {
            const size_t k=nearest_sample(br,arc),n=br.samples.size();
            const Quaternion old_bend=between(br.tangents[k],deformed_tangent(&before[first],n,k));
            const Quaternion q=compose(old_bend,inverse(between(br.tangents[k],deformed_tangent(&after[first],n,k))));
            const double sign=q[0]<0?-1:1; // Same hemisphere as the identity.
            for(size_t i=0;i<4;++i) sum[size_t(id)][i]+=sign*q[i];
        }
    }
    for(Quaternion& q:sum) q=q==Quaternion{0,0,0,0}?identity:normalized(q);
    return sum;
}

// Moves the turned controls rigidly about the deformed control.
std::vector<ControlValue> swing(const Skeleton& s,const std::vector<ControlValue>& values,const std::vector<char>& moved,int control,const Quaternion& q) {
    const Point pivot=add(s.controls[size_t(control)].p,values[size_t(control)].displacement);
    std::vector<ControlValue> result=values;
    for(size_t c=0;c<result.size();++c) {
        const Point p=s.controls[c].p;
        if(moved[c]) result[c].displacement=sub(add(pivot,turn(q,sub(add(p,values[c].displacement),pivot))),p);
    }
    return result;
}

void check(const Skeleton& s,int control,int root) {
    const int count=int(s.controls.size());
    if(control<0||control>=count||root<0||root>=count) throw std::runtime_error("FK control or root out of range.");
}
}

int fk_root(const Skeleton& s) {
    const ControlGraph g(s);
    const std::vector<double> surface=control_surface(s);
    const double tie=1e-6*s.diagonal;
    int best=-1;
    double nearest=std::numeric_limits<double>::infinity();
    for(int c=0;c<int(s.controls.size());++c) {
        const double e=g.eccentricity(c);
        const bool nearer=e<nearest-tie,tied=e<=nearest+tie&&best>=0&&surface[size_t(c)]>surface[size_t(best)];
        if(!nearer&&!tied) continue;
        best=c;
        nearest=e;
    }
    return best;
}

std::vector<char> in_loop(const Skeleton& s) { return ControlGraph(s).on_cycle(); }

std::vector<ControlValue> fk_rotate(const Skeleton& s,const std::vector<ControlValue>& values,int control,int root,const Point& rotation) {
    check(s,control,root);
    const std::vector<Frame> before=frames(s,values);
    const ControlGraph g(s);
    if(g.on_cycle()[size_t(control)]) throw std::runtime_error("FK rotation is unavailable inside a loop.");
    const std::vector<char> moved=turned(g,control,root);
    const Quaternion q=quaternion(rotation);
    std::vector<ControlValue> result=swing(s,values,moved,control,q);
    const std::vector<Quaternion> change=rebend(s,before,frames(s,result)); // Positions ignore rotations.
    for(size_t c=0;c<result.size();++c)
        if(moved[c]) result[c].rotation=rotation_vector(compose(compose(q,quaternion(values[c].rotation)),change[c]));
    return result;
}
}
