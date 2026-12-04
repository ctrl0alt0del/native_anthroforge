#pragma once
#include "vcp_batch_validation.hpp"
#include <array>
#include <limits>
#include <optional>

namespace skeletal_audit {
using experiment::Mesh;
using namespace experiment::construction;
using namespace experiment::construction::vcp;
using Point = K::Point_3;
using Triangle = K::Triangle_3;
constexpr double margin = 0.01; // Distances are in world/model units.

struct Penetration {
    double sampled_depth = 0;
    bool exceeded = false, unresolved = false;
    bool valid() const { return !exceeded && !unresolved; }
};

inline bool intersects(const Query& shell, const Triangle& t) {
    if (!t.is_degenerate()) return shell.tree.do_intersect(t);
    const auto lo = (std::min)({t[0], t[1], t[2]});
    const auto hi = (std::max)({t[0], t[1], t[2]});
    return lo == hi ? shell.tree.do_intersect(lo) : shell.tree.do_intersect(K::Segment_3(lo, hi));
}

inline bool inside(const Query& shell, const Triangle& t) {
    return !intersects(shell, t) && shell.side(t[0]) == CGAL::ON_BOUNDED_SIDE;
}

inline Triangle face_triangle(const Surface& surface, Face face) {
    const auto edge = surface.halfedge(face);
    return {surface.point(surface.source(edge)), surface.point(surface.target(edge)),
            surface.point(surface.target(surface.next(edge)))};
}

inline bool near_face(const Triangle& t, const Triangle& face, double limit) {
    for (int i = 0; i < 3; ++i)
        if (CGAL::squared_distance(t[i], face) > limit * limit) return false;
    return true; // A triangle expanded by a Euclidean ball is convex.
}

inline bool shifted_inside(const Query& shell, const Triangle& t, K::Vector_3 direction, double limit) {
    const double length = std::sqrt(direction.squared_length());
    if (length == 0) return false;
    const auto step = direction * (limit / length);
    return inside(shell, Triangle(t[0] + step, t[1] + step, t[2] + step));
}

using Pieces = std::array<Triangle, 3>;

inline Pieces partition(const Triangle& t, const std::array<double, 3>& height, int i) {
    const int j = (i + 1) % 3, k = (i + 2) % 3;
    const Point a = t[i] + (t[j] - t[i]) * (height[i] / (height[i] - height[j]));
    const Point b = t[i] + (t[k] - t[i]) * (height[i] / (height[i] - height[k]));
    return {Triangle(t[i], a, b), Triangle(a, t[j], t[k]), Triangle(a, t[k], b)};
}

inline std::optional<Pieces> split_at_margin(const Triangle& t, const Triangle& face,
                                            const Point& center, double depth) {
    auto n = CGAL::cross_product(face[1] - face[0], face[2] - face[0]);
    n = n / std::sqrt(n.squared_length());
    if (((center - face[0]) * n < 0) != (depth < 0)) n = -n;
    std::array<double, 3> h;
    for (int i = 0; i < 3; ++i) h[i] = (t[i] - face[0]) * n - margin;
    const auto ends = std::minmax_element(h.begin(), h.end());
    if (*ends.first >= -1e-12 || *ends.second <= 1e-12) return {};
    for (int i = 0; i < 3; ++i)
        if ((h[i] > 0) != (h[(i+1)%3] > 0) && (h[i] > 0) != (h[(i+2)%3] > 0))
            return partition(t, h, i);
    return {};
}

struct Coverage {
    const Query& shell;
    double limit;
    Penetration result;
    int remaining = 100000;

    double observe(const Point& p) {
        const double gap = std::sqrt(shell.tree.squared_distance(p));
        const bool outside = shell.side(p) == CGAL::ON_UNBOUNDED_SIDE;
        if (outside) result.sampled_depth = std::max(result.sampled_depth, gap);
        result.exceeded |= outside && gap > limit;
        return outside ? gap : -gap;
    }

    bool covered(const Triangle& t, const Point& center, double depth, const Triangle& face,
                 const Point& closest) const {
        double radius2 = 0;
        for (int i = 0; i < 3; ++i) radius2 = std::max(radius2, CGAL::squared_distance(center, t[i]));
        if (depth + std::sqrt(radius2) <= limit) return true; // Signed distance is 1-Lipschitz.
        if (near_face(t, face, limit)) return true;
        auto inward = closest - center;
        if (depth < 0) inward = -inward;
        return shifted_inside(shell, t, inward, limit);
    }

    void inspect(const Triangle& t, int level = 0) {
        if (!result.valid() || inside(shell, t)) return;
        const auto center = CGAL::centroid(t[0], t[1], t[2]);
        const auto depth = observe(center);
        if (result.exceeded) return;
        const auto hit = shell.tree.closest_point_and_primitive(center);
        const auto face = face_triangle(shell.mesh, hit.second);
        if (covered(t, center, depth, face, hit.first)) return;
        if (level >= 48 || --remaining <= 0) { result.unresolved = true; return; }
        if (const auto parts = split_at_margin(t, face, center, depth))
            for (const auto& part : *parts) inspect(part, level + 1);
        else subdivide(t, level + 1);
    }

    void subdivide(const Triangle& t, int next_level) {
        const auto a = CGAL::midpoint(t[0], t[1]), b = CGAL::midpoint(t[1], t[2]);
        const auto c = CGAL::midpoint(t[2], t[0]);
        inspect(Triangle(t[0], a, c), next_level);
        inspect(Triangle(a, t[1], b), next_level);
        inspect(Triangle(b, t[2], c), next_level);
        inspect(Triangle(a, b, c), next_level);
    }
};

inline Penetration assess(const Query& shell, const Mesh& mesh) {
    // A few coordinate ULPs accommodate the inclusive boundary after world transforms.
    const double scale = std::max(1., mesh.vertices.cwiseAbs().maxCoeff());
    const double epsilon = std::min(1e-12, 16 * std::numeric_limits<double>::epsilon() * scale);
    Coverage coverage{shell, margin + epsilon, {}};
    for (int i = 0; i < mesh.vertices.rows(); ++i) coverage.observe(cp(mesh.vertices.row(i)));
    for (int i = 0; i < mesh.faces.rows() && coverage.result.valid(); ++i) {
        const auto f = mesh.faces.row(i);
        coverage.inspect(Triangle(cp(mesh.vertices.row(f[0])), cp(mesh.vertices.row(f[1])),
                                  cp(mesh.vertices.row(f[2]))));
    }
    return coverage.result;
}
}
