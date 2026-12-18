#pragma once
#include "kinetic_sweep.hpp"
#include <array>
#include <cstdint>
#include <stdexcept>
#include <vector>

namespace kinetic {
struct Pair { int kind, id[4]; };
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
    if (swept_clear(p,plane,pair.kind,false)) return out;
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
using Flags = std::vector<unsigned char>;
inline bool different(Vec a, Vec b) {
    return a.x != b.x || a.y != b.y || a.z != b.z;
}
inline bool touches(const int* ids, int width, const Flags& flags) {
    for (int k = 0; k < width; ++k) if (flags[ids[k]]) return true;
    return false;
}
std::vector<Pair> changed_pairs(Scene scene, const double* allowance, size_t limit, const Flags& flags);
}
