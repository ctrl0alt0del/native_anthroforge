#include "resident_certificates.hpp"
#include "resident_query.hpp"

// This experiment uses the shipped default (no grid); it does not emulate CUDA.
namespace experiment::vcp_perf {
void* upload_grid(const Box*, int, Domain) { throw std::runtime_error("CUDA grid not part of this experiment"); }
void grid_candidates(void*, const Box*, int, unsigned char*) { throw std::runtime_error("CUDA grid not part of this experiment"); }
void release_grid(void*) {}
}

namespace guided_study {
struct Worker {
    InputCache cache;
    std::unique_ptr<Scene> accepted;
    Receipts previous;
    std::unique_ptr<Context> context;
    bool incremental = false;
    bool retain_query = false;
};

inline SurfaceCounts group_counts(Context& context, const Sources& sources, const Change& change,
                                  const Receipts& previous, Receipts& next) {
    SurfaceCounts total;
    for (const auto& source : sources) {
        auto [it, inserted] = next.bones.try_emplace(source.get());
        if (inserted) it->second = bone_check(context, *source, change, previous, next);
        total.outside += it->second.outside;
        total.crossed += it->second.crossed;
    }
    return total;
}

inline bool groups(Context& context, const Scene& scene, const ShellFacts& facts,
                   const Change& change, const Receipts& previous, Receipts& next) {
    bool valid = facts.pairs.empty() && !facts.flat;
    for (int i = 0; i < 2; ++i) {
        auto total = group_counts(context, *scene.groups[i], change, previous, next);
        surface_files(context.dir + (i ? "/obstacles" : "/bones"), facts, total, 0);
        valid &= !total.outside && !total.crossed;
    }
    return valid;
}

inline void tissue_receipt(Context& context, const std::string& root, size_t index, const Audit& result) {
    context.dir = index ? root + "/check-" + std::to_string(index) : root;
    std::filesystem::create_directories(context.dir);
    save_audit(context, result);
}

inline bool tissues(Context& context, const Scene& scene, const ShellFacts& facts,
                    const Change& change, const Receipts& previous, Receipts& next) {
    bool valid = true;
    auto root = context.dir;
    for (size_t i = 0; i < scene.tissues.size(); ++i) {
        const auto& source = *scene.tissues[i]->at(0);
        context.target = source.mesh;
        auto result = tissue_check(context, source, facts, change, previous, next);
        next.tissues.emplace(&source, result);
        tissue_receipt(context, root, i, result);
        valid &= passing(result);
    }
    context.dir = root;
    return valid;
}

inline void telemetry(const std::string& dir, const Times& times, const Receipts& next,
                      const Change& change, bool valid) {
    std::ofstream output(dir + "/resident.json");
    output << std::setprecision(12) << "{\"accepted\":" << valid
           << ",\"reused_bones\":" << next.reused_bones << ",\"reused_tissues\":" << next.reused_tissues
           << ",\"changed_faces\":" << change.swept.size() << ",\"compatible\":" << change.compatible;
    for (const auto& [key, value] : times) output << ",\"" << key << "\":" << value;
    output << "}";
}

inline void finish(Worker& worker, Scene scene, Receipts next, bool valid) {
    if (valid) {
        worker.accepted = std::make_unique<Scene>(std::move(scene));
        worker.previous = std::move(next);
    }
    worker.cache.prune();
}

template<class Function> auto timed(Times& times, const std::string& label, Function function) {
    auto stamp = Clock::now();
    auto result = function();
    times[label] = seconds(stamp);
    return result;
}

inline void run_checks(Worker& worker, Scene scene, Context& context, Times times, Clock::time_point start) {
    auto change = timed(times, "invalidation", [&] { return changed_region(worker.incremental ? worker.accepted.get() : nullptr, scene); });
    auto facts = timed(times, "shell_checks", [&] { return inspect_shell(context.query); });
    Receipts next;
    bool valid = timed(times, "bone_checks", [&] { return groups(context, scene, facts, change, worker.previous, next); });
    valid &= timed(times, "tissue_checks", [&] { return tissues(context, scene, facts, change, worker.previous, next); });
    times["total"] = seconds(start);
    telemetry(context.dir, times, next, change, valid);
    finish(worker, std::move(scene), std::move(next), valid);
}

inline void run(Worker& worker, const std::string& source, const std::string& out) {
    auto start = Clock::now();
    auto scene = read_scene(worker.cache, source);
    Times times{{"input", seconds(start)}};
    auto stamp = Clock::now();
    auto& context = prepare_query(worker.context, scene, out, worker.retain_query);
    times["query"] = seconds(stamp);
    std::filesystem::create_directories(out + "/bones");
    std::filesystem::create_directories(out + "/obstacles");
    run_checks(worker, std::move(scene), context, times, start);
}

inline void jobs(const std::string& mode, const std::string& path) {
    Worker worker;
    worker.incremental = mode == "incremental";
    worker.retain_query = mode != "full";
    std::ifstream input(path);
    if (!input) throw std::runtime_error("Missing job list");
    std::string source, output;
    while (std::getline(input, source)) {
        if (!std::getline(input, output)) throw std::runtime_error("Missing output path");
        run(worker, source, output);
    }
}
}

int main(int argc, char** argv) {
    try {
        if (argc != 3) throw std::runtime_error("full|incremental jobs.txt");
        guided_study::jobs(argv[1], argv[2]);
    } catch (const std::exception& error) {
        std::cerr << error.what();
        return 1;
    }
    return 0;
}
