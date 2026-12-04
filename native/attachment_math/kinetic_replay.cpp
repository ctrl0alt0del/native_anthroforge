#include "kinetic_contact.hpp"
#include <algorithm>
#include <limits>
#include <numeric>
#include <stdexcept>

namespace kinetic {
Incidence::Incidence(const std::vector<Pair>& pairs, int guides) : offsets(guides+1) {
    if (pairs.size() > size_t(std::numeric_limits<int>::max()/4))
        throw std::length_error("Kinetic contact batch exceeds the index range");
    for (auto& p : pairs) for (int id : p.id) if (id < guides) ++offsets[id+1];
    std::partial_sum(offsets.begin(),offsets.end(),offsets.begin());
    corners.resize(offsets.back());
    auto cursor = offsets;
    for (int i = 0; i < int(pairs.size()); ++i)
        for (int k = 0; k < 4; ++k)
            if (pairs[i].id[k] < guides) corners[cursor[pairs[i].id[k]]++] = 4*i+k;
}

// A shared separating plane at both ends separates the entire linear interval.
// Subdivide ambiguous intervals before rejecting a transition between accepted poses.
bool certified(const Patch& p, int kind, int depth) {
    if (clear(p,closest(p.start,kind),kind,true)) return true;
    if (!depth) return false;
    Patch left=p, right=p;
    for (int i=0; i<4; ++i) left.end[i] = right.start[i] = 0.5*(p.start[i]+p.end[i]);
    return certified(left,kind,depth-1) && certified(right,kind,depth-1);
}

void run(Scene scene, bool verify) {
    for (int pass=0; pass<16; ++pass) {
        auto pairs = candidates(scene);
        if (pairs.empty()) return;
        if (verify) {
            for (const auto& p : pairs)
                if (!certified(patch(p,scene.start,scene.end),p.kind,20))
                    throw std::runtime_error("Kinetic Facade could not certify the guide transition");
            return;
        }
        if (!constrain(scene,pairs)) return;
    }
    throw std::runtime_error("Kinetic Facade broad-phase rechecks did not converge");
}
}

#ifdef _WIN32
#define KF_EXPORT extern "C" __declspec(dllexport)
#else
#define KF_EXPORT extern "C" __attribute__((visibility("default")))
#endif
KF_EXPORT const char* af_kinetic_step(int vertices, int guides, int faces, int edges,
    const int* triangles, const int* segments, const afcuda::Vec* start, afcuda::Vec* end, int verify) {
    thread_local std::string error;
    try {
        kinetic::run({vertices,guides,faces,edges,triangles,segments,start,end},verify != 0);
        return nullptr;
    } catch (const std::exception& ex) {
        error = ex.what();
        return error.c_str();
    }
}
