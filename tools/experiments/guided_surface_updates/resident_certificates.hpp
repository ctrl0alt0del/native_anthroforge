#pragma once
#include "resident_inputs.hpp"

namespace guided_study {
struct Change {
    bool compatible = false;
    std::vector<CGAL::Bbox_3> swept;
};

inline Change changed_region(const Scene* before, const Scene& after) {
    Change result;
    if (!before || before->epoch != after.epoch || before->frame != after.frame) return result;
    if (bytes(before->shell.faces) != bytes(after.shell.faces)) return result;
    if (before->shell.vertices.rows() != after.shell.vertices.rows()) return result;
    result.compatible = true;
    for (int i = 0; i < after.shell.faces.rows(); ++i) {
        bool moved = false;
        for (int k = 0; k < 3; ++k)
            moved |= before->shell.vertices.row(after.shell.faces(i, k)) != after.shell.vertices.row(after.shell.faces(i, k));
        if (moved) result.swept.push_back(tri(before->shell, i).bbox() + tri(after.shell, i).bbox());
    }
    return result;
}

inline bool separated(const Change& change, const Prepared& source, double distance) {
    if (!change.compatible) return false;
    auto bounds = expanded(source.bounds, distance + 1e-8);
    for (const auto& box : change.swept)
        if (CGAL::do_overlap(box, bounds)) return false;
    return true;
}

inline bool passing(const Audit& result) {
    return !result.outside && !result.crossings && !result.within && !result.self && !result.degenerate;
}

struct Receipts {
    std::map<const Prepared*, SurfaceCounts> bones;
    std::map<const Prepared*, Audit> tissues;
    size_t reused_bones = 0, reused_tissues = 0;
};

inline SurfaceCounts bone_check(Context& context, const Prepared& source, const Change& change,
                                const Receipts& previous, Receipts& next) {
    auto found = previous.bones.find(&source);
    if (found != previous.bones.end() && !found->second.outside && !found->second.crossed && separated(change, source, 0)) {
        ++next.reused_bones;
        return found->second;
    }
    return classify_prepared(context.query, source);
}

inline Audit tissue_check(Context& context, const Prepared& source, const ShellFacts& facts,
                          const Change& change, const Receipts& previous, Receipts& next) {
    auto found = previous.tissues.find(&source);
    if (found != previous.tissues.end() && passing(found->second) && separated(change, source, std::max(found->second.d, context.c))) {
        ++next.reused_tissues;
        auto result = found->second;
        result.self = !facts.pairs.empty();
        return result;
    }
    Audit result;
    result.self = !facts.pairs.empty();
    vertices(context, result);
    for (int i = 0; i < source.mesh.faces.rows(); ++i) triangles(context, result, i, false);
    return result;
}
}
