// Per-sample frames from control values, and the blended deformation of bound points.
#include "bone_skin.hpp"
#include "bone_skin_rotation.hpp"
#include <cmath>
#include <stdexcept>

namespace af::bone_skin {
using bone_graph::Branch;
using skeleton::add;
using skeleton::cross;
using skeleton::dot;
using skeleton::mul;
using skeleton::sub;

namespace {
// A half turn about a unit axis perpendicular to unit a: 2 n n^T - I.
Matrix half_turn(const Point& a) {
    const size_t least=std::fabs(a[0])<=std::fabs(a[1])&&std::fabs(a[0])<=std::fabs(a[2])?0
        :(std::fabs(a[1])<=std::fabs(a[2])?1:2);
    Point e{0,0,0};
    e[least]=1;
    const Point w=cross(a,e);
    const Point n=mul(w,1/skeleton::length(w));
    Matrix out{};
    for(size_t i=0;i<3;++i)
        for(size_t j=0;j<3;++j) out[i][j]=2*n[i]*n[j]-(i==j?1.0:0.0);
    return out;
}

// Takes unit a to unit b. The closed form is accurate (error about eps/sqrt(1+c)) until b is
// within about 1e-6 rad of -a; only there, where any perpendicular axis is equally minimal, it
// takes a half turn instead (it used to snap to no turn from 177 degrees on).
Matrix minimal_rotation(const Point& a,const Point& b) {
    if(a==Point{} || b==Point{}) return matrix(identity); // Coincident samples define no bend.
    const Point v=cross(a,b);
    const double c=dot(a,b);
    if(1+c<1e-12) return half_turn(a);
    const double k=1/(1+c);
    return {Point{v[0]*v[0]*k+c,v[0]*v[1]*k-v[2],v[0]*v[2]*k+v[1]},
        Point{v[1]*v[0]*k+v[2],v[1]*v[1]*k+c,v[1]*v[2]*k-v[0]},
        Point{v[2]*v[0]*k-v[1],v[2]*v[1]*k+v[0],v[2]*v[2]*k+c}};
}

double smoothstep(double u) { return u*u*(3-2*u); }

Quaternion slerp(const Quaternion& a,Quaternion b,double u) { // Shortest arc.
    double c=a[0]*b[0]+a[1]*b[1]+a[2]*b[2]+a[3]*b[3];
    if(c<0) { for(double& x:b) x=-x; c=-c; }
    if(a==b) return a;
    const double angle=std::acos(std::min(1.0,c)),s=std::sin(angle);
    const double w0=s>1e-12?std::sin((1-u)*angle)/s:1-u,w1=s>1e-12?std::sin(u*angle)/s:u;
    Quaternion q{};
    for(size_t i=0;i<4;++i) q[i]=a[i]*w0+b[i]*w1;
    const double l=std::sqrt(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]+q[3]*q[3]);
    for(double& x:q) x/=l;
    return q;
}

Matrix product(const Matrix& a,const Matrix& b) {
    Matrix out{};
    for(size_t i=0;i<3;++i)
        for(size_t j=0;j<3;++j) out[i][j]=a[i][0]*b[0][j]+a[i][1]*b[1][j]+a[i][2]*b[2][j];
    return out;
}

double mix(double a,double b,double u) { return a==b?a:a*(1-u)+b*u; } // Exact for equal ends.

// Zero when either secant is zero or they oppose; equal secants give themselves.
Point harmonic(const Point& a,const Point& b) {
    const double la=skeleton::length(a),lb=skeleton::length(b);
    if(la+lb==0) return {0,0,0};
    return mul(add(mul(a,lb),mul(b,la)),1/(la+lb));
}

struct Blended { Point displacement; Quaternion spin; double width,thickness; };

// Cubic Hermite displacement: the prototype's smoothstep blend plus the control slope terms, so
// equal slopes reproduce the prototype bit for bit and linear motion stays linear.
Point hermite(const Point& d0,const Point& d1,const Point& m0,const Point& m1,const Span& w) {
    const double t=w.t,h0=w.h*t*(1-t)*(1-t),h1=-w.h*t*t*(1-t);
    return add(add(mul(d0,1-w.u),mul(d1,w.u)),add(mul(m0,h0),mul(m1,h1)));
}

class Controls { // Control values with their rotations as quaternions.
public:
    explicit Controls(const std::vector<ControlValue>& values):values(values) {
        for(const ControlValue& v:values) spins.push_back(quaternion(v.rotation));
    }
    // Displacement slope at each of a branch's controls: the weighted harmonic mean of the two
    // secants (the ends take their one secant), so linear motion stays linear and a lone moved
    // control causes no ripple.
    std::vector<Point> slopes(const Branch& b) const {
        const auto& cs=b.controls;
        std::vector<Point> secant(cs.size()-1,Point{0,0,0});
        for(size_t j=0;j+1<cs.size();++j) {
            const double ds=cs[j+1].first-cs[j].first;
            const Point change=sub(values[size_t(cs[j+1].second)].displacement,values[size_t(cs[j].second)].displacement);
            if(ds>1e-12) secant[j]=mul(change,1/ds);
        }
        std::vector<Point> m{secant.front()};
        for(size_t j=1;j<secant.size();++j) m.push_back(harmonic(secant[j-1],secant[j]));
        m.push_back(secant.back());
        return m;
    }
    Blended at(const Branch& b,const std::vector<Point>& slopes,double s) const {
        const Span w=span(b,s);
        const size_t c0=size_t(b.controls[w.lo].second),c1=size_t(b.controls[w.hi].second);
        const ControlValue& v0=values[c0];
        const ControlValue& v1=values[c1];
        const double scale=v0.scale*(1-w.u)+v1.scale*w.u; // The prototype's order.
        return {displacement(b,slopes,w),slerp(spins[c0],spins[c1],w.u),
            scale*mix(v0.width,v1.width,w.u),scale*mix(v0.thickness,v1.thickness,w.u)};
    }
    Point displacement(const Branch& b,const std::vector<Point>& slopes,const Span& w) const {
        const ControlValue& v0=values[size_t(b.controls[w.lo].second)];
        const ControlValue& v1=values[size_t(b.controls[w.hi].second)];
        return hermite(v0.displacement,v1.displacement,slopes[w.lo],slopes[w.hi],w);
    }
private:
    const std::vector<ControlValue>& values;
    std::vector<Quaternion> spins;
};

void branch_frames(const Branch& b,const Controls& controls,std::vector<Frame>& out) {
    const size_t n=b.samples.size(),first=out.size();
    const std::vector<Point> slopes=controls.slopes(b);
    std::vector<Quaternion> spins;
    for(size_t k=0;k<n;++k) {
        const Blended v=controls.at(b,slopes,b.arc[k]);
        out.push_back({b.samples[k],add(b.samples[k],v.displacement),b.tangents[k],{},v.width,v.thickness});
        spins.push_back(v.spin);
    }
    for(size_t k=0;k<n;++k) {
        const Matrix bend=minimal_rotation(b.tangents[k],deformed_tangent(&out[first],n,k));
        out[first+k].rotation=spins[k]==identity?bend:product(matrix(spins[k]),bend);
    }
}

// The offset v of a point from its anchor, scaled in a sample's rest frame and turned by its rotation.
Point carry(const Frame& f,const Point& axis,const Point& v) {
    const double along=dot(v,f.tangent);
    const Point radial=sub(v,mul(f.tangent,along));
    const Point section=add(mul(radial,f.thickness),mul(axis,dot(radial,axis)*(f.width-f.thickness)));
    const Point scaled=add(section,mul(f.tangent,along));
    return {dot(f.rotation[0],scaled),dot(f.rotation[1],scaled),dot(f.rotation[2],scaled)};
}

void check(const ControlValue& v) {
    const double values[]={v.displacement[0],v.displacement[1],v.displacement[2],v.rotation[0],v.rotation[1],v.rotation[2]};
    for(double x:values) if(!std::isfinite(x)) throw std::runtime_error("Control values must be finite.");
    if(!(v.scale>0&&v.width>0&&v.thickness>0&&std::isfinite(v.scale*v.width*v.thickness)))
        throw std::runtime_error("Control scales must be positive and finite.");
}
}

Point unit(const Point& v) {
    double l=skeleton::length(v);
    if(l==0) l=1;
    return {v[0]/l,v[1]/l,v[2]/l};
}

Point deformed_tangent(const Frame* branch,size_t n,size_t k) {
    return unit(sub(branch[std::min(k+1,n-1)].current,branch[k?k-1:0].current));
}

Span span(const Branch& b,double s) {
    const auto& cs=b.controls;
    size_t j=1;
    while(j<cs.size()-1&&cs[j].first<s) ++j;
    const double s0=cs[j-1].first,h=cs[j].first-s0;
    const double t=std::min(1.0,std::max(0.0,(s-s0)/std::max(h,1e-12)));
    return {j-1,j,smoothstep(t),t,h};
}

std::vector<Frame> frames(const bone_graph::Skeleton& s,const std::vector<ControlValue>& values) {
    if(values.size()!=s.controls.size()) throw std::runtime_error("One value per graph control is required.");
    for(const ControlValue& v:values) check(v);
    const Controls controls(values);
    std::vector<Frame> out;
    for(const Branch& b:s.branches) branch_frames(b,controls,out);
    return out;
}

std::vector<Anchor> anchors(const bone_graph::Skeleton& s,const std::vector<ControlValue>& values,const Binding& binding) {
    const Controls controls(values);
    std::vector<std::vector<Point>> slopes;
    for(const Branch& b:s.branches) slopes.push_back(controls.slopes(b));
    std::vector<Anchor> out;
    for(size_t i=0;i<binding.anchor_branch.size();++i) {
        const int b=binding.anchor_branch[i];
        if(b<0||b>=int(s.branches.size())) throw std::runtime_error("A bound point has no anchor branch.");
        const Branch& branch=s.branches[size_t(b)];
        const double at=binding.anchor_arc[i];
        const Point rest=bone_graph::sample_at(branch,at);
        out.push_back({rest,add(rest,controls.displacement(branch,slopes[size_t(b)],span(branch,at)))});
    }
    return out;
}

void deform(const std::vector<Frame>& f,const Binding& binding,const std::vector<double>& points,
    const std::vector<Anchor>& anchors,double* output) {
    for(size_t i=0;i+1<binding.offsets.size();++i) {
        const Point v=sub(skeleton::at(points,int(i)),anchors[i].rest);
        Point r=anchors[i].current;
        for(int e=binding.offsets[i];e<binding.offsets[i+1];++e) {
            const size_t k=size_t(binding.samples[size_t(e)]);
            r=add(r,mul(carry(f[k],binding.width_axis[k],v),binding.weights[size_t(e)]));
        }
        std::copy(r.begin(),r.end(),output+3*i);
    }
}
}
