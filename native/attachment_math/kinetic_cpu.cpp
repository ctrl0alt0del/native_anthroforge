#include "kinetic_contact.hpp"
#include <stdexcept>

namespace kinetic {
size_t pair_limit(Scene) {
    return max_workspace / pair_bytes;
}

void move(Scene scene, const std::vector<Delta>& sums, Correction correction) {
    for (int i=0; i<scene.guides; ++i) {
        if (!sums[i].count) continue;
        scene.end[i] = scene.end[i] + sums[i].offset / sums[i].count;
        correction.observe(i,scene.end[i]);
    }
}

Result iteration(Scene scene, const std::vector<Pair>& pairs, Correction correction) {
    std::vector<Delta> sums(scene.guides);
    bool active = false;
    for (const auto& pair : pairs) {
        auto r = project(pair,scene.start,scene.end,scene.guides);
        if (r.status == 2) return Result::NoPlane;
        active |= r.status == 1;
        for (int i=0; i<4; ++i)
            if (r.corners[i].count) add(sums[pair.id[i]], r.corners[i].offset,r.corners[i].count);
    }
    move(scene,sums,correction);
    return active ? Result::Corrected : Result::Stable;
}

Result constrain(Scene scene, const std::vector<Pair>& pairs, Correction correction) {
    for (int step=0; step<128; ++step) {
        scene.check();
        auto result = iteration(scene,pairs,correction);
        if (result == Result::Stable && step) return Result::Corrected;
        if (result != Result::Corrected) return result;
    }
    return Result::Exhausted;
}
}
