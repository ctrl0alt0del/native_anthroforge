#pragma once
// Unit quaternions for control rotations: rotation vectors, composition and rotation matrices.
#include "bone_skin.hpp"
#include "skeleton_math.hpp"
#include <cmath>

namespace af::bone_skin {
using Quaternion=std::array<double,4>; // w, x, y, z.
constexpr Quaternion identity{1,0,0,0};

inline Quaternion quaternion(const Point& r) { // From a rotation vector.
    const double angle=skeleton::length(r);
    if(angle==0) return identity;
    const double s=std::sin(angle/2)/angle;
    return {std::cos(angle/2),r[0]*s,r[1]*s,r[2]*s};
}

inline Point rotation_vector(const Quaternion& q) { // Angle in [0, pi].
    const double sign=q[0]<0?-1:1,s=std::sqrt(q[1]*q[1]+q[2]*q[2]+q[3]*q[3]);
    if(s==0) return {0,0,0};
    const double k=sign*2*std::atan2(s,sign*q[0])/s;
    return {q[1]*k,q[2]*k,q[3]*k};
}

inline Quaternion compose(const Quaternion& a,const Quaternion& b) { // a after b.
    return {a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3],
        a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],
        a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1],
        a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]};
}

inline Quaternion inverse(const Quaternion& q) { return {q[0],-q[1],-q[2],-q[3]}; }

inline Quaternion normalized(Quaternion q) {
    const double l=std::sqrt(q[0]*q[0]+q[1]*q[1]+q[2]*q[2]+q[3]*q[3]);
    for(double& x:q) x/=l;
    return q;
}

inline Quaternion between(const Point& a,const Point& b) { // Minimal rotation of unit a onto unit b.
    const double c=skeleton::dot(a,b);
    if(c<-0.999) return identity; // As the frame bend: no defined minimal rotation.
    const Point v=skeleton::cross(a,b);
    return normalized({1+c,v[0],v[1],v[2]});
}

inline Matrix matrix(const Quaternion& q) {
    const double w=q[0],x=q[1],y=q[2],z=q[3];
    return {Point{1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)},
        Point{2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)},
        Point{2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)}};
}

inline Point turn(const Quaternion& q,const Point& v) {
    const Matrix m=matrix(q);
    return {skeleton::dot(m[0],v),skeleton::dot(m[1],v),skeleton::dot(m[2],v)};
}
}
