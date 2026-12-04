#include "kinetic_contact.hpp"
#include <stdexcept>

namespace kinetic {
bool iteration(Scene scene, const std::vector<Pair>& pairs) {
    std::vector<Delta> sums(scene.guides);
    bool active = false;
    for (const auto& pair : pairs) {
        auto r = project(pair,scene.start,scene.end,scene.guides);
        if (r.status == 2) throw std::runtime_error("Kinetic contact has no initial separating plane");
        active |= r.status == 1;
        for (int i=0; i<4; ++i)
            if (r.corners[i].count) add(sums[pair.id[i]], r.corners[i].offset,r.corners[i].count);
    }
    for (int i=0; i<scene.guides; ++i)
        if (sums[i].count) scene.end[i] = scene.end[i] + sums[i].offset / sums[i].count;
    return active;
}

bool constrain(Scene scene, const std::vector<Pair>& pairs) {
    for (int step=0; step<128; ++step)
        if (!iteration(scene,pairs)) return step != 0;
    throw std::runtime_error("Kinetic contact projection did not converge");
}
}
