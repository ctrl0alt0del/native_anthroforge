#pragma once
#include "cuda_math.cuh"
#include <cfloat>

namespace kinetic {
using afcuda::Vec;
using afcuda::Plane;
struct Patch { Vec start[4], end[4]; int split; };

AF_HD inline Plane closest(const Vec* points, int kind) {
    afcuda::Force feature{};
    feature.kind = kind;
    for (int i = 0; i < 4; ++i) feature.id[i] = i;
    if (kind) afcuda::edges(feature, points);
    else afcuda::triangle(feature, points);
    return afcuda::separate(points, feature);
}

constexpr double max_clearance = 1e-5;
constexpr double clearance_fraction = 0.2;
AF_HD inline double clearance(double gap) { return afcuda::minimum(max_clearance, gap * 0.5); }

// A single common axis may use its own initial gap. Subintervals keep the
// original clearance floor even as the closest feature changes.
constexpr double per_axis_clearance = -1.0;

AF_HD inline bool separated(const Patch& p, Vec axis, double minimum) {
    auto plane = afcuda::oriented(p.start, p.split, axis);
    double threshold = minimum == per_axis_clearance ? clearance_fraction * clearance(plane.gap) : minimum;
    if (!(plane.gap > afcuda::maximum(1e-14, minimum))) return false;
    return afcuda::certify(p.end, p.split, plane.normal).gap > threshold;
}

AF_HD inline Vec axis(const Vec* xyz, int kind, int index) {
    return kind ? afcuda::edge_axis(xyz, index, xyz[0]-xyz[2]) : afcuda::face_axis(xyz,index);
}

AF_HD inline bool fixed_axis(const Patch& p, Plane plane, int kind, double minimum) {
    if (separated(p, plane.normal, minimum)) return true;
    auto end = closest(p.end, kind);
    if (end.gap > 0 && separated(p, end.normal, minimum)) return true;
    for (int i = 1; i < (kind ? 8 : 5); ++i) {
        if (separated(p, axis(p.start,kind,i), minimum)) return true;
        if (separated(p, axis(p.end,kind,i), minimum)) return true;
    }
    return false;
}

// For a point and triangle use the face normal. For two edges use their
// common perpendicular. All cross-feature differences project to the same gap.
struct Basis {
    Vec a, b, offset;
    AF_HD Basis(const Vec* x, int split)
        : a(split == 1 ? x[2]-x[1] : x[1]-x[0]),
          b(split == 1 ? x[3]-x[1] : x[3]-x[2]), offset(x[0]-x[split]) {}
};

// The normal is quadratic in time. Its three Bernstein control vectors bound
// its length. Test the cubic signed volume against this bound, without division.
struct MovingNormal {
    Vec first, twice_middle, last;
    AF_HD MovingNormal(const Basis& s, const Basis& t)
        : first(cross(s.a,s.b)), twice_middle(cross(s.a,t.b)+cross(t.a,s.b)),
          last(cross(t.a,t.b)) {}

    AF_HD double bound() const {
        return afcuda::maximum(afcuda::maximum(norm(first),norm(last)), 0.5*norm(twice_middle));
    }

    AF_HD bool positive(Vec s, Vec t, double margin) const {
        double sign = dot(first,s) > 0 ? 1 : -1;
        if (!(sign*dot(first,s) > margin && sign*dot(last,t) > margin)) return false;
        double u = dot(first,t) + dot(twice_middle,s);
        double v = dot(last,s) + dot(twice_middle,t);
        return sign*u > 3*margin && sign*v > 3*margin;
    }
};

AF_HD inline bool rotating_axis(const Patch& p, double minimum) {
    Basis s(p.start,p.split), t(p.end,p.split);
    MovingNormal axis(s,t);
    double area = afcuda::maximum(norm(s.a),norm(t.a)) * afcuda::maximum(norm(s.b),norm(t.b));
    double scale = area * afcuda::maximum(norm(s.offset),norm(t.offset));
    double margin = minimum * axis.bound() + 512 * DBL_EPSILON * scale;
    return axis.positive(s.offset,t.offset,margin);
}

AF_HD inline double motion_tolerance(const Patch& p) {
    double scale = 1;
    for (int i=0; i<4; ++i) {
        scale = afcuda::maximum(scale,norm(p.start[i]));
        scale = afcuda::maximum(scale,norm(p.end[i]));
    }
    return 128 * DBL_EPSILON * scale;
}

AF_HD inline Patch interval(const Patch& p, double start, double end) {
    Patch sub = p;
    for (int i=0; i<4; ++i) {
        Vec motion = p.end[i] - p.start[i];
        if (start > 0) sub.start[i] = p.start[i] + start * motion;
        if (end < 1) sub.end[i] = p.start[i] + end * motion;
    }
    return sub;
}

AF_HD inline bool interval_clear(const Patch& p, int kind, double minimum) {
    return fixed_axis(p,closest(p.start,kind),kind,minimum) || rotating_axis(p,minimum);
}

// Walk dyadic intervals without device recursion. Only advance over certified
// intervals. At the depth limit, keep the contact for response or reject verification.
AF_HD inline bool subdivide(const Patch& p, int kind, int count, double minimum) {
    int width = count / 2;
    for (int i=0; i<count;) {
        auto sub = interval(p,double(i)/count,double(i+width)/count);
        if (interval_clear(sub,kind,minimum)) {
            i += width;
            if (i % (2*width) == 0) width *= 2;
        } else {
            if (width == 1) return false;
            width /= 2;
        }
    }
    return true;
}

AF_HD inline bool swept_clear(const Patch& p, Plane start, int kind, bool verify) {
    if (fixed_axis(p,start,kind,verify ? 0.0 : per_axis_clearance)) return true;
    double minimum = motion_tolerance(p);
    if (!verify) minimum += clearance_fraction * clearance(start.gap);
    if (!(start.gap > minimum)) return false;
    if (rotating_axis(p,minimum)) return true;
    return subdivide(p,kind,verify ? 1<<20 : 1<<10,minimum);
}
}
