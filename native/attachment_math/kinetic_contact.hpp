#pragma once
#include "cuda_math.cuh"
#include <array>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace kinetic {
using afcuda::Vec;
using afcuda::Plane;
struct Pair { int kind, id[4]; };
struct Patch { Vec start[4], end[4]; int split; };
struct Delta { Vec offset; int count = 0; };
struct Response { Delta corners[4]; int status = 0; };
using Cancel = int (*)();
struct Scene {
    int vertices, guides, face_count, edge_count;
    const int *faces, *edges;
    const Vec* start;
    Vec* end;
    Cancel cancelled = nullptr;

    void check() const {
        if (cancelled && cancelled()) throw std::runtime_error("Guide contact replay cancelled.");
    }
};

AF_HD inline Patch patch(const Pair& pair, const Vec* start, const Vec* end) {
    Patch result;
    result.split = pair.kind + 1;
    for (int i = 0; i < 4; ++i) {
        result.start[i] = start[pair.id[i]];
        result.end[i] = end[pair.id[i]];
    }
    return result;
}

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

AF_HD inline bool separated(const Patch& p, Vec axis, bool check_only) {
    auto plane = afcuda::oriented(p.start, p.split, axis);
    double threshold = check_only ? 0.0 : clearance_fraction * clearance(plane.gap);
    return plane.gap > 1e-14 && afcuda::certify(p.end, p.split, plane.normal).gap > threshold;
}

AF_HD inline Vec axis(const Vec* xyz, int kind, int index) {
    return kind ? afcuda::edge_axis(xyz, index, xyz[0]-xyz[2]) : afcuda::face_axis(xyz,index);
}

AF_HD inline bool clear(const Patch& p, Plane plane, int kind, bool check_only) {
    if (separated(p, plane.normal, check_only)) return true;
    auto end = closest(p.end, kind);
    if (end.gap > 0 && separated(p, end.normal, check_only)) return true;
    for (int i = 1; i < (kind ? 8 : 5); ++i) {
        if (separated(p, axis(p.start,kind,i), check_only)) return true;
        if (separated(p, axis(p.end,kind,i), check_only)) return true;
    }
    return false;
}

AF_HD inline void add(Delta& sum, Vec offset, int count = 1) {
    sum.offset = sum.offset + offset;
    sum.count += count;
}

AF_HD inline void enforce(Response& out, const Patch& p, const Pair& pair,
                          Plane plane, int guides, int i, int j) {
    double gap = afcuda::dot(plane.normal, p.end[i] - p.end[j]);
    double missing = clearance(plane.gap) - gap;
    if (missing <= 0) return;
    bool a = pair.id[i] < guides, b = pair.id[j] < guides;
    Vec move = (missing / (int(a) + int(b))) * plane.normal;
    if (a) add(out.corners[i], move);
    if (b) add(out.corners[j], -move);
}

AF_HD inline Response project(const Pair& pair, const Vec* start, const Vec* end, int guides) {
    Patch p = patch(pair,start,end);
    Plane plane = closest(p.start,pair.kind);
    Response out{};
    if (clear(p,plane,pair.kind,false)) return out;
    out.status = plane.gap <= 1e-14 ? 2 : 1;
    if (out.status == 1)
        for (int i = 0; i < p.split; ++i)
            for (int j = p.split; j < 4; ++j)
                enforce(out,p,pair,plane,guides,i,j);
    return out;
}

struct Incidence {
    std::vector<int> offsets, corners;
    Incidence(const std::vector<Pair>& pairs, int guides);
};
// Each guide vertex owns one maximum over the entire projection, including failed iterations.
struct Correction {
    const Vec* original;
    double* peak;

    AF_HD void observe(int i, Vec point) const {
        Vec d = point - original[i];
        double distance = afcuda::maximum(fabs(d.x), afcuda::maximum(fabs(d.y), fabs(d.z)));
        peak[i] = afcuda::maximum(peak[i], distance);
    }
};

enum class Result { Stable, Corrected, NoPlane, Exhausted };
constexpr size_t max_workspace = size_t(2) << 30;
constexpr size_t pair_bytes = sizeof(Pair) + sizeof(Response) + 4 * sizeof(int);
size_t pair_limit(Scene scene);
Result constrain(Scene scene, const std::vector<Pair>& pairs, Correction correction);
std::vector<Pair> candidates(Scene scene, const double* allowance, size_t limit);
}
