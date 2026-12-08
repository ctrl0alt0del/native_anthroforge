// Slid handles of a built graph (specification §5.2). In the Graph stage a mid-branch handle moves
// only along its branch, so the branch keeps its shape; junctions and ends stay. A slide is stored
// on raw graph edges, so it survives rebuilds at any detail level: the edge the handle sits on and
// the edge of the even position it left, which picks the handle it pins. Other handles keep their
// even spacing, and a slide whose edges are not on one branch at this detail level has no effect.
#include "bone_graph.hpp"
#include "skeleton_math.hpp"
#include <algorithm>
#include <cmath>
#include <optional>
#include <stdexcept>

namespace af::bone_graph {
using skeleton::add;
using skeleton::dot;
using skeleton::mul;
using skeleton::sub;

namespace {
struct Pin { size_t slot; double at; int slide; };

std::vector<double> path_arcs(const Branch& b) { // Arc length of each path node.
    std::vector<double> arcs{0};
    for(const auto& entry:b.interior) arcs.push_back(entry.second);
    arcs.push_back(b.length);
    return arcs;
}

std::optional<double> arc_of(const Branch& b,const std::vector<double>& arcs,const Edge& e) {
    for(size_t i=0;i+1<b.path.size();++i) {
        if(b.path[i]==e.a&&b.path[i+1]==e.b) return arcs[i]+e.t*(arcs[i+1]-arcs[i]);
        if(b.path[i]==e.b&&b.path[i+1]==e.a) return arcs[i+1]+e.t*(arcs[i]-arcs[i+1]);
    }
    return std::nullopt;
}

Edge edge_at(const Branch& b,const std::vector<double>& arcs,double at) { // Lower node id first.
    size_t i=1;
    while(i+1<arcs.size()&&arcs[i]<at) ++i;
    const double span=arcs[i]-arcs[i-1];
    Edge e{b.path[i-1],b.path[i],span>0?std::clamp((at-arcs[i-1])/span,0.0,1.0):0.0};
    if(e.a>e.b) { std::swap(e.a,e.b); e.t=1-e.t; }
    return e;
}

size_t nearest_slot(const Branch& b,double at) { // Among the mid-branch entries of b.controls.
    size_t best=1;
    for(size_t j=2;j+1<b.controls.size();++j) if(std::abs(b.controls[j].first-at)<std::abs(b.controls[best].first-at)) best=j;
    return best;
}

// The handles slides pin on b (built with even spacing), by slot; a later slide on a slot wins.
std::vector<Pin> pins(const Branch& b,const std::vector<Slide>& slides) {
    std::vector<Pin> out;
    if(b.controls.size()<3) return out;
    const std::vector<double> arcs=path_arcs(b);
    for(size_t i=0;i<slides.size();++i) {
        const auto home=arc_of(b,arcs,slides[i].home),at=arc_of(b,arcs,slides[i].at);
        if(!home||!at) continue;
        const size_t slot=nearest_slot(b,*home);
        out.erase(std::remove_if(out.begin(),out.end(),[&](const Pin& p) { return p.slot==slot; }),out.end());
        out.push_back({slot,*at,int(i)});
    }
    return out;
}

// Pinned handles stay strictly between their neighbouring controls, margin apart.
void keep_order(Branch& b,const std::vector<Pin>& pinned,double margin) {
    for(const Pin& p:pinned) {
        const double lo=b.controls[p.slot-1].first+margin,hi=b.controls[p.slot+1].first-margin;
        b.controls[p.slot].first=lo<hi?std::clamp(p.at,lo,hi):(b.controls[p.slot-1].first+b.controls[p.slot+1].first)/2;
    }
}

double nearest_arc(const Branch& b,const Point& x) { // Of the branch polyline's point nearest x.
    double best=INFINITY,at=0;
    for(size_t k=0;k+1<b.samples.size();++k) {
        const Point a=b.samples[k],e=sub(b.samples[k+1],a);
        const double ll=dot(e,e),u=ll>0?std::clamp(dot(sub(x,a),e)/ll,0.0,1.0):0;
        const double d=skeleton::length(sub(x,add(a,mul(e,u))));
        if(d<best) { best=d; at=b.arc[k]+u*(b.arc[k+1]-b.arc[k]); }
    }
    return at;
}

size_t slot_of(const Branch& b,int control) {
    for(size_t j=1;j+1<b.controls.size();++j) if(b.controls[j].second==control) return j;
    throw std::runtime_error("This handle is not on its branch.");
}

const Control& handle(const Skeleton& s,int control) {
    if(control<0||control>=int(s.controls.size())) throw std::runtime_error("Graph control out of range.");
    const Control& c=s.controls[size_t(control)];
    if(c.kind!=ControlKind::Mid) throw std::runtime_error("Only handles slide along their branch; junctions and ends stay in the Graph stage.");
    return c;
}
}

double slide_margin(const Graph& g,const Rules& rules) { return 0.25*rules.step*g.diagonal; }

void slide_handles(Skeleton& s,const std::vector<Slide>& slides,double margin) {
    if(slides.empty()) return;
    for(Branch& b:s.branches) {
        std::vector<Pin> pinned=pins(b,slides);
        std::sort(pinned.begin(),pinned.end(),[](const Pin& x,const Pin& y) { return x.slot<y.slot; });
        keep_order(b,pinned,margin);
        for(const Pin& p:pinned) s.controls[size_t(b.controls[p.slot].second)].p=sample_at(b,b.controls[p.slot].first);
    }
}

// The new slide takes over the home of the slide already pinning this handle, if any.
SlideResult slide(const Graph& prepared,double threshold,const Rules& rules,int control,const Point& target) {
    Rules bare=rules;
    bare.slides.clear();
    const Skeleton even=build(prepared,threshold,bare),now=build(prepared,threshold,rules);
    const int branch=handle(now,control).branch;
    const Branch& b=now.branches[size_t(branch)];
    const size_t slot=slot_of(b,control);
    const double margin=slide_margin(prepared,rules);
    const double at=std::clamp(nearest_arc(b,target),b.controls[slot-1].first+margin,b.controls[slot+1].first-margin);
    const Branch& base=even.branches[size_t(branch)];
    SlideResult result{-1,{edge_at(b,path_arcs(b),at),edge_at(base,path_arcs(base),base.controls[slot].first)}};
    for(const Pin& p:pins(base,rules.slides)) if(p.slot==slot) { result.replaced=p.slide; result.slide.home=rules.slides[size_t(p.slide)].home; }
    return result;
}
}
