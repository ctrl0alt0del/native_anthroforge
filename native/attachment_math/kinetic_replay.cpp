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

struct Statistics {
    uint64_t peak_pairs = 0;
    uint64_t retries = 0;
};

void verify_step(Scene scene, const std::vector<Pair>& pairs) {
    for (size_t i=0; i<pairs.size(); ++i) {
        if ((i & 4095) == 0) scene.check();
        const auto& p = pairs[i];
        auto x = patch(p,scene.start,scene.end);
        if (!swept_clear(x,closest(x.start,p.kind),p.kind,true))
            throw std::runtime_error("Kinetic Facade could not certify the guide transition");
    }
}

constexpr double initial_allowance = 0.0005; // metres per coordinate
constexpr int max_retries = 8;

bool expand(std::vector<double>& allowance, const std::vector<double>& peak) {
    bool escaped = false;
    for (size_t i=0; i<peak.size(); ++i) {
        if (!std::isfinite(peak[i])) throw std::runtime_error("Invalid kinetic guide correction");
        if (peak[i] <= allowance[i]) continue;
        escaped = true;
        allowance[i] = 2 * peak[i] + initial_allowance;
    }
    return escaped;
}

struct Pass {
    Scene scene;
    Statistics& stats;
    size_t capacity;
    bool verification;
    std::vector<Vec> target;
    std::vector<double> allowance, peak;

    Pass(Scene s, Statistics& counters, size_t limit, bool verify)
        : scene(s), stats(counters), capacity(limit), verification(verify), target(s.end,s.end+s.guides),
          allowance(s.guides,verify ? 0 : initial_allowance), peak(s.guides) {}

    Flags changed_vertices() const {
        Flags flags(scene.vertices);
        for (int i = 0; i < scene.guides; ++i) {
            if (!(peak[i] <= allowance[i])) return {};
            flags[i] = different(scene.end[i],target[i]) || allowance[i] != initial_allowance;
        }
        return flags;
    }

    bool stable(const std::vector<Pair>& local) const {
        if (local.empty()) return true;
        std::vector<Vec> points(scene.end,scene.end+scene.vertices);
        std::vector<double> maxima(scene.guides);
        Scene trial = scene;
        trial.end = points.data();
        return constrain(trial,local,{scene.end,maxima.data()}) == Result::Stable;
    }

    // At convergence every retained pair has zero response. Only changed
    // endpoints or allowances can affect membership in the next full pass.
    bool recheck(const std::vector<Pair>& prior) {
        if (prior.size() > capacity/2) return false;
        auto flags = changed_vertices();
        if (flags.empty()) return false;
        std::vector<double> radii(scene.guides,initial_allowance);
        auto local = changed_pairs(scene,radii.data(),capacity-prior.size(),flags);
        if (!stable(local)) return false;
        size_t count = local.size();
        for (const auto& p : prior) if (!touches(p.id,4,flags)) ++count;
        stats.peak_pairs = std::max<uint64_t>(stats.peak_pairs,count);
        return true;
    }

    Result attempt(bool allow_recheck) {
        scene.check();
        std::copy(target.begin(),target.end(),scene.end);
        std::fill(peak.begin(),peak.end(),0.);
        auto pairs = candidates(scene,allowance.data(),capacity);
        stats.peak_pairs = std::max<uint64_t>(stats.peak_pairs,pairs.size());
        if (verification) verify_step(scene,pairs);
        if (verification || pairs.empty()) return Result::Stable;
        auto result = constrain(scene,pairs,{target.data(),peak.data()});
        if (!allow_recheck || result != Result::Corrected) return result;
        try { return recheck(pairs) ? Result::Stable : result; }
        catch (const std::length_error&) { return result; } // Full pass gets the entire pair budget.
    }

    bool solve(bool allow_recheck) {
        for (int retry=0; ; ++retry) {
            // Last attempt keeps all swept pairs, still subject to the same memory limit.
            if (retry == max_retries)
                std::fill(allowance.begin(),allowance.end(),std::numeric_limits<double>::infinity());
            Result result = attempt(allow_recheck);
            if (!expand(allowance,peak)) return corrected(result);
            ++stats.retries;
        }
    }

    static bool corrected(Result result) {
        if (result == Result::NoPlane)
            throw std::runtime_error("Kinetic contact has no initial separating plane");
        if (result == Result::Exhausted)
            throw std::runtime_error("Kinetic contact projection did not converge");
        return result == Result::Corrected;
    }
};

// Keep rejected, cancelled and over-budget steps out of the caller's target.
void run(Scene scene, bool verify, Statistics& stats) {
    Vec* destination = scene.end;
    std::vector<Vec> trial(destination,destination+scene.vertices);
    scene.end = trial.data();
    size_t limit = verify ? max_workspace / pair_bytes : pair_limit(scene);
    for (int pass=0; pass<16; ++pass) {
        if (Pass(scene,stats,limit,verify).solve(pass < 15)) continue;
        scene.check();
        if (!verify) std::copy_n(scene.end,scene.guides,destination);
        return;
    }
    throw std::runtime_error("Kinetic Facade broad-phase rechecks did not converge");
}
}

#ifdef _WIN32
#define KF_EXPORT extern "C" __declspec(dllexport)
#else
#define KF_EXPORT extern "C" __attribute__((visibility("default")))
#endif
KF_EXPORT const char* af_kinetic_step_checked(int vertices, int guides, int faces, int edges,
    const int* triangles, const int* segments, const afcuda::Vec* start, afcuda::Vec* end, int verify,
    kinetic::Cancel cancelled, kinetic::Statistics* stats) {
    thread_local std::string error;
    try {
        if (!stats) throw std::invalid_argument("Missing kinetic step statistics");
        *stats = {};
        kinetic::run({vertices,guides,faces,edges,triangles,segments,start,end,cancelled},verify != 0,*stats);
        return nullptr;
    } catch (const std::exception& ex) {
        error = ex.what();
        return error.c_str();
    }
}

KF_EXPORT const char* af_kinetic_step(int vertices, int guides, int faces, int edges,
    const int* triangles, const int* segments, const afcuda::Vec* start, afcuda::Vec* end, int verify) {
    kinetic::Statistics stats;
    return af_kinetic_step_checked(vertices,guides,faces,edges,triangles,segments,start,end,verify,nullptr,&stats);
}
