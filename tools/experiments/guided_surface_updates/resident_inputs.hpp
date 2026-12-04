#pragma once
#include "vcp_batch_validation.hpp"

namespace guided_study {
using experiment::Mesh;
using experiment::Clock;
using experiment::read_inputs;
using namespace experiment::construction;
using namespace experiment::construction::vcp;

struct Prepared {
    Mesh mesh;
    std::vector<std::pair<int, int>> components;
    CGAL::Bbox_3 bounds;
};

inline Prepared prepare(Mesh mesh) {
    Prepared result{std::move(mesh), {}, {}};
    Components graph(result.mesh.vertices.rows());
    for (int i = 0; i < result.mesh.faces.rows(); ++i) {
        auto face = result.mesh.faces.row(i);
        graph.join(face[0], face[1]);
        graph.join(face[0], face[2]);
    }
    for (size_t i = 0; i < graph.roots.size(); ++i)
        if (graph.roots[i] == i) result.components.emplace_back(int(i), graph.counts[i]);
    for (int i = 0; i < result.mesh.vertices.rows(); ++i)
        result.bounds = i ? result.bounds + cp(result.mesh.vertices.row(i)).bbox() : cp(result.mesh.vertices.row(i)).bbox();
    return result;
}

using Sources = std::vector<std::shared_ptr<const Prepared>>;
struct InputCache {
    std::map<std::string, std::weak_ptr<const Sources>> entries;
    std::shared_ptr<const Sources> read(const std::string& path) {
        if (auto found = entries[path].lock()) return found;
        auto values = std::make_shared<Sources>();
        for (auto& mesh : read_inputs(path)) values->push_back(std::make_shared<Prepared>(prepare(std::move(mesh))));
        entries[path] = values;
        return values;
    }
    void prune() {
        for (auto it = entries.begin(); it != entries.end();)
            if (it->second.expired()) it = entries.erase(it); else ++it;
    }
};

struct Scene {
    Mesh shell;
    std::vector<double> frame;
    std::string epoch;
    std::vector<std::shared_ptr<const Sources>> groups, tissues;
};

inline Scene read_scene(InputCache& cache, const std::string& folder) {
    Scene result;
    result.shell = load(folder);
    result.frame = buffer<double>(folder + "/frame.bin");
    std::ifstream input(folder + "/resident-list.txt");
    if (!std::getline(input, result.epoch)) throw std::runtime_error("Missing scene epoch");
    std::string path;
    for (int i = 0; i < 2; ++i) {
        if (!std::getline(input, path)) throw std::runtime_error("Missing source group");
        result.groups.push_back(cache.read(path));
    }
    while (std::getline(input, path)) result.tissues.push_back(cache.read(path));
    return result;
}

inline SurfaceCounts classify_prepared(const Query& query, const Prepared& source) {
    SurfaceCounts result;
    result.crossed = surface_crossings(query.tree, source.mesh);
    if (result.crossed) {
        for (int i = 0; i < source.mesh.vertices.rows(); ++i)
            result.outside += query.side(cp(source.mesh.vertices.row(i))) != CGAL::ON_BOUNDED_SIDE;
    } else {
        for (auto [vertex, count] : source.components)
            if (query.side(cp(source.mesh.vertices.row(vertex))) != CGAL::ON_BOUNDED_SIDE) result.outside += count;
    }
    return result;
}
}
