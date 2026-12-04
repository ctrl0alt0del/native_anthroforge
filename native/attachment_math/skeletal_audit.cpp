// Reuse the shipped AVBD whole-shell predicates, without constructing a tissue context.
#include "penetration_margin.hpp"
#include <iomanip>
namespace experiment::vcp_perf {
void* upload_grid(const Box*, int, Domain) { throw std::runtime_error("GPU grid is not enabled for skeletal audits"); }
void grid_candidates(void*, const Box*, int, unsigned char*) { throw std::runtime_error("GPU grid is not enabled for skeletal audits"); }
void release_grid(void*) {}
}
namespace skeletal_audit {
using namespace experiment;
using namespace experiment::construction;
using namespace experiment::construction::vcp;
struct Group {
    SurfaceCounts counts;
    Penetration depth;
    void add(const SurfaceCounts& part, const Penetration& value) {
        counts.outside += part.outside;
        counts.crossed += part.crossed;
        depth.sampled_depth = std::max(depth.sampled_depth, value.sampled_depth);
        depth.exceeded |= value.exceeded;
        depth.unresolved |= value.unresolved;
    }
};
void margin_file(const std::string& output, const Group& group, const ShellFacts& facts) {
    const bool valid = !facts.flat && facts.pairs.empty() && group.depth.valid();
    std::ofstream file(output + "/margin.json");
    file << std::setprecision(17) << "{\"valid\":" << valid << ",\"penetration_margin\":" << margin
         << ",\"max_sampled_depth\":" << group.depth.sampled_depth
         << ",\"depth_exceeded\":" << group.depth.exceeded
         << ",\"depth_unresolved\":" << group.depth.unresolved << "}";
    if (!file) throw std::runtime_error("Cannot write guide penetration audit");
}
void group(const std::string& folder, const char* name, SurfaceCache& cache,
           const ShellFacts& facts, bool tolerant) {
    Group total;
    for (const auto& mesh : read_inputs(folder + "/" + name + ".bin")) {
        const auto part = cache.counts(mesh);
        const bool measure = tolerant && !facts.flat && facts.pairs.empty() && (part.outside || part.crossed);
        total.add(part, measure ? assess(cache.shell, mesh) : Penetration{});
    }
    const auto output = folder + "/" + name;
    std::filesystem::create_directories(output);
    surface_files(output, facts, total.counts, 0);
    if (tolerant) margin_file(output, total, facts);
}
void run(const std::string& folder, bool tolerant) {
    const auto shell = load(folder);
    const Query query(shell);
    GridFilter filter(shell);
    SurfaceCache cache{query, filter, {}, false};
    const auto facts = inspect_shell(query);
    group(folder, "bones", cache, facts, tolerant);
    group(folder, "obstacles", cache, facts, tolerant);
}
}
int main(int argc, char** argv) {
    try {
        const bool tolerant = argc == 3 && std::string_view(argv[2]) == "--guide-margin";
        if (argc != 2 && !tolerant) throw std::runtime_error("Expected an audit directory and optional --guide-margin");
        skeletal_audit::run(argv[1], tolerant);
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what();
        return 1;
    }
}
