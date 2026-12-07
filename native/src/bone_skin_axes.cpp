// Node frames of graph controls. Each bound point is shared by the two controls around its anchor
// on its home branch, with the skinning smoothstep weights, so a control's own points are those its
// value moves. Their offsets from the anchor are projected on the control's cross-section plane
// (normal to the rest tangent there); the major principal axis of the weighted offsets is the width
// axis and thickness is normal to it. Round or empty sections take the axis of the nearest control
// on the branch. Per-sample axes blend the two surrounding controls with the same smoothstep.
#include "bone_skin.hpp"
#include "skeleton_math.hpp"
#include <cmath>

namespace af::bone_skin {
using bone_graph::Branch;
using bone_graph::Skeleton;
using skeleton::add;
using skeleton::cross;
using skeleton::dot;
using skeleton::mul;
using skeleton::sub;

namespace {
constexpr double round_section=0.02; // Eigenvalue gap over their sum below which a section is round.
using Moments=std::array<double,6>; // xx, xy, xz, yy, yz, zz of projected offsets.
struct Station { Point p,t; };

Station station(const Branch& b,double s) { // Interpolated rest point and unit tangent.
    if(b.samples.size()<2) return {b.samples[0],b.tangents[0]};
    size_t k=0;
    while(k+2<b.samples.size()&&b.arc[k+1]<s) ++k;
    const double gap=b.arc[k+1]-b.arc[k];
    const double u=gap>0?std::min(1.0,std::max(0.0,(s-b.arc[k])/gap)):0;
    return {add(b.samples[k],mul(sub(b.samples[k+1],b.samples[k]),u)),
        unit(add(mul(b.tangents[k],1-u),mul(b.tangents[k+1],u)))};
}

Point perpendicular(const Point& n) {
    const Point reference=std::fabs(n[0])<0.9?Point{1,0,0}:Point{0,1,0};
    return unit(sub(reference,mul(n,dot(reference,n))));
}

Point onto_plane(const Point& axis,const Point& n) { // Unit projection; any normal if degenerate.
    const Point projected=sub(axis,mul(n,dot(axis,n)));
    return skeleton::length(projected)>1e-9?unit(projected):perpendicular(n);
}

Point apply(const Moments& m,const Point& v) {
    return {m[0]*v[0]+m[1]*v[1]+m[2]*v[2],m[1]*v[0]+m[3]*v[1]+m[4]*v[2],m[2]*v[0]+m[4]*v[1]+m[5]*v[2]};
}

bool principal(const Moments& m,const Point& n,Point& axis) { // Major axis in the plane normal to n.
    const Point e1=perpendicular(n),e2=cross(n,e1);
    const double a=dot(e1,apply(m,e1)),b=dot(e1,apply(m,e2)),c=dot(e2,apply(m,e2));
    if(!(std::hypot(a-c,2*b)>round_section*(a+c))) return false;
    const double theta=0.5*std::atan2(2*b,a-c);
    axis=add(mul(e1,std::cos(theta)),mul(e2,std::sin(theta)));
    return true;
}

class Sections { // Per branch-control entry: plane normal, offset moments, point count, axis.
public:
    explicit Sections(const Skeleton& s):s(s) {
        for(const Branch& b:s.branches) {
            first.push_back(normals.size());
            for(const auto& entry:b.controls) normals.push_back(station(b,entry.first).t);
        }
        moments.assign(normals.size(),Moments{});
        counts.assign(normals.size(),0.0);
        axes.assign(normals.size(),Point{});
    }
    void add_point(int branch,double arc,const Point& x) { // Shared by the two surrounding controls.
        const Branch& b=s.branches[size_t(branch)];
        const Span w=span(b,arc);
        const Point offset=sub(x,station(b,arc).p);
        accumulate(first[size_t(branch)]+w.lo,offset,1-w.u);
        accumulate(first[size_t(branch)]+w.hi,offset,w.u);
    }
    void solve() {
        for(size_t b=0;b<s.branches.size();++b) solve_branch(b);
    }
    Point sample_axis(size_t branch,double arc,const Point& tangent) const {
        const Span w=span(s.branches[branch],arc);
        const Point a0=axes[first[branch]+w.lo];
        Point a1=axes[first[branch]+w.hi];
        if(dot(a0,a1)<0) a1=mul(a1,-1); // Axes are lines.
        return onto_plane(add(mul(a0,1-w.u),mul(a1,w.u)),tangent);
    }
    Matrix control_axes(int control) const;
private:
    void accumulate(size_t e,const Point& offset,double weight) {
        const Point& n=normals[e];
        const Point r=sub(offset,mul(n,dot(offset,n)));
        const double values[]={r[0]*r[0],r[0]*r[1],r[0]*r[2],r[1]*r[1],r[1]*r[2],r[2]*r[2]};
        for(size_t i=0;i<6;++i) moments[e][i]+=weight*values[i];
        counts[e]+=weight;
    }
    void solve_branch(size_t branch) {
        const size_t lo=first[branch],hi=lo+s.branches[branch].controls.size();
        std::vector<bool> found(hi-lo);
        for(size_t e=lo;e<hi;++e) found[e-lo]=principal(moments[e],normals[e],axes[e]);
        size_t seed=0;
        while(seed<found.size()&&!found[seed]) ++seed;
        if(seed==found.size()) { seed=0; axes[lo]=perpendicular(normals[lo]); }
        for(size_t e=lo+seed;e-->lo;) axes[e]=onto_plane(axes[e+1],normals[e]);
        for(size_t e=lo+seed+1;e<hi;++e) if(!found[e-lo]) axes[e]=onto_plane(axes[e-1],normals[e]);
    }
    const Skeleton& s;
    std::vector<size_t> first;
    std::vector<Point> normals,axes;
    std::vector<Moments> moments;
    std::vector<double> counts; // Point weights.
};

Matrix Sections::control_axes(int control) const { // The entry with the most points (keys).
    size_t best=normals.size();
    for(size_t b=0;b<s.branches.size();++b)
        for(size_t j=0;j<s.branches[b].controls.size();++j) {
            const size_t e=first[b]+j;
            if(s.branches[b].controls[j].second==control&&(best==normals.size()||counts[e]>counts[best])) best=e;
        }
    if(best==normals.size()) return {};
    return {normals[best],axes[best],cross(normals[best],axes[best])};
}
}

void cross_sections(const Skeleton& s,const std::vector<double>& points,Binding& binding) {
    Sections sections(s);
    for(size_t i=0;i<binding.anchor_branch.size();++i)
        sections.add_point(binding.anchor_branch[i],binding.anchor_arc[i],skeleton::at(points,int(i)));
    sections.solve();
    for(size_t b=0;b<s.branches.size();++b)
        for(size_t k=0;k<s.branches[b].samples.size();++k)
            binding.width_axis.push_back(sections.sample_axis(b,s.branches[b].arc[k],s.branches[b].tangents[k]));
    for(int c=0;c<int(s.controls.size());++c) binding.control_axes.push_back(sections.control_axes(c));
}
}
