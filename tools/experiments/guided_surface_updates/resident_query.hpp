#pragma once
#include "resident_inputs.hpp"

namespace guided_study {
inline bool same_topology(const Context& context, const Scene& scene) {
    return bytes(context.shell.faces) == bytes(scene.shell.faces)
        && context.shell.vertices.rows() == scene.shell.vertices.rows();
}

inline void refresh_query(Context& context, const Scene& scene) {
    context.shell = scene.shell;
    auto& query = context.query;
    for (auto vertex : query.mesh.vertices())
        query.mesh.point(vertex) = cp(scene.shell.vertices.row(vertex.idx()));
    query.tree.rebuild(query.mesh.faces().begin(), query.mesh.faces().end(), query.mesh);
    query.tree.accelerate_distance_queries();
    query.side = decltype(query.side)(query.tree);
    context.frame = scene.frame;
}

inline Context& prepare_query(std::unique_ptr<Context>& context, const Scene& scene,
                              const std::string& output, bool retain) {
    if (retain && context && same_topology(*context, scene)) refresh_query(*context, scene);
    else context = std::make_unique<Context>(scene.shell, Mesh{}, Mesh{}, scene.frame, output);
    context->dir = output;
    context->c = scene.frame.at(3) * 0.005;
    batch_clearance(*context);
    return *context;
}
}
