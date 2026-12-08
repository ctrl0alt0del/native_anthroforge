// Moved rest points of a built graph. A move is a rest offset on a raw node, so it survives rebuilds
// at any detail level and is inactive where its node is pruned or merged away. A junction move
// moves its key and spreads into every incident branch; an interior move is a bump on its branch.
// A bump is 1 - smoothstep of the arc distance, reaching on each side exactly to the next control
// (for an interior node, the controls around its nearest handle), so every other control, every
// end and every unmoved junction stays put. Controls take the offset at their own arc.
#include "bone_graph.hpp"
#include "skeleton_math.hpp"
#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace af::bone_graph {
using skeleton::add;
using skeleton::mul;
using skeleton::sub;

namespace {
struct Bump { double at,left,right; Point offset; }; // Reach before and after the arc at.

double falloff(double x) { return x<1?1-x*x*(3-2*x):0; }

double weight(const Bump& m,double at) {
    const double d=at-m.at;
    if(d==0) return 1;
    return d<0?falloff(-d/m.left):falloff(d/m.right);
}

bool movable(const Key& k) { return k.incident.size()>1; } // Junctions; ends never move.

Bump interior_bump(const Branch& b,double at,const Point& offset) {
    const auto& cs=b.controls;
    if(cs.size()<3) return {at,at,b.length-at,offset};
    size_t owner=1;
    for(size_t j=2;j+1<cs.size();++j) if(std::abs(cs[j].first-at)<std::abs(cs[owner].first-at)) owner=j;
    return {at,std::max(0.0,at-cs[owner-1].first),std::max(0.0,cs[owner+1].first-at),offset};
}

std::vector<Bump> bumps(const Skeleton& s,const Branch& b,const std::unordered_map<int,Point>& moves) {
    std::vector<Bump> out;
    const auto key_move=[&](int key) {
        const auto found=moves.find(s.keys[size_t(key)].node);
        return found!=moves.end()&&movable(s.keys[size_t(key)])?&found->second:nullptr;
    };
    if(const Point* m=key_move(b.a)) out.push_back({0,0,b.controls[1].first,*m});
    if(const Point* m=key_move(b.z)) out.push_back({b.length,b.length-b.controls[b.controls.size()-2].first,0,*m});
    for(const auto& [node,arc]:b.interior) {
        const auto found=moves.find(node);
        if(found!=moves.end()) out.push_back(interior_bump(b,arc,found->second));
    }
    return out;
}

Point field(const std::vector<Bump>& bumps,double at) {
    Point sum{0,0,0};
    for(const Bump& m:bumps) sum=add(sum,mul(m.offset,weight(m,at)));
    return sum;
}

double remap(const std::vector<double>& from,const std::vector<double>& to,double at) { // Piecewise linear.
    size_t k=1;
    while(k<from.size()-1&&from[k]<at) ++k;
    const double u=(at-from[k-1])/std::max(from[k]-from[k-1],1e-12);
    return to[k-1]+(to[k]-to[k-1])*u;
}

void bend(Branch& b,const std::vector<Bump>& moves) {
    const std::vector<double> before=b.arc;
    for(size_t k=0;k<b.samples.size();++k) b.samples[k]=add(b.samples[k],field(moves,before[k]));
    b.arc=cumulative(b.samples);
    b.length=b.arc.back();
    b.tangents=sample_tangents(b.samples);
    for(auto& entry:b.interior) entry.second=remap(before,b.arc,entry.second);
    for(auto& entry:b.controls) entry.first=remap(before,b.arc,entry.first);
}

void shift_handles(Skeleton& s,const Branch& b,const std::vector<Bump>& moves) {
    for(const auto& [arc,id]:b.controls) {
        Control& c=s.controls[size_t(id)];
        if(c.kind==ControlKind::Mid) c.p=add(c.p,field(moves,arc));
    }
}

int nearest_interior(const Branch& b,int control) {
    double at=0;
    for(const auto& [arc,id]:b.controls) if(id==control) at=arc;
    int node=-1;
    double best=INFINITY;
    for(const auto& [n,arc]:b.interior) if(std::abs(arc-at)<best) { best=std::abs(arc-at); node=n; }
    if(node<0) throw std::runtime_error("This handle has no graph node to move.");
    return node;
}

int anchor(const Skeleton& s,int control) {
    if(control<0||control>=int(s.controls.size())) throw std::runtime_error("Graph control out of range.");
    const Control& c=s.controls[size_t(control)];
    if(c.kind==ControlKind::End) throw std::runtime_error("Graph ends cannot be moved.");
    if(c.kind==ControlKind::Junction) return s.keys[size_t(c.key)].node;
    return nearest_interior(s.branches[size_t(c.branch)],control);
}

Point moved_point(Skeleton s,const std::unordered_map<int,Point>& moves,int control) {
    move_rest(s,moves);
    return s.controls[size_t(control)].p;
}
}

void move_rest(Skeleton& s,const std::unordered_map<int,Point>& moves) {
    if(moves.empty()) return;
    for(Branch& b:s.branches) {
        const std::vector<Bump> list=bumps(s,b,moves);
        if(list.empty()) continue;
        shift_handles(s,b,list);
        bend(b,list);
    }
    for(Key& k:s.keys) {
        const auto found=moves.find(k.node);
        if(found!=moves.end()&&movable(k)) k.p=add(k.p,found->second);
    }
    for(Control& c:s.controls) if(c.kind!=ControlKind::Mid) c.p=s.keys[size_t(c.key)].p;
}

// The control's rest point is linear in its anchor's offset (it moves by the offset times its
// bump weight), so one unit probe gives the exact offset.
RestMove rest_move(const Graph& prepared,double threshold,const Rules& rules,int control,const Point& target) {
    Rules bare=rules;
    bare.moves.clear();
    const Skeleton base=build(prepared,threshold,bare);
    const int node=anchor(base,control);
    std::unordered_map<int,Point> others=rules.moves;
    others.erase(node);
    const Point without=moved_point(base,others,control);
    others[node]={1,0,0};
    const double response=moved_point(base,others,control)[0]-without[0];
    if(!(response>1e-6)) throw std::runtime_error("This handle has no graph node to move.");
    return {node,mul(sub(target,without),1/response)};
}
}
