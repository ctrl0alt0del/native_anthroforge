#pragma once

namespace af::section {
namespace geo = igl::geodesic;
struct Minimum { double distance; V3 point; };

inline V3 xyz(geo::Point3D& p) { return V3(p.x(), p.y(), p.z()); }

inline std::vector<geo::edge_pointer> edges(geo::Mesh& mesh, int axis, double shift) {
    std::vector<geo::edge_pointer> result;
    for (auto& e : mesh.edges())
        if (xyz(*e.v0())[axis] == shift && xyz(*e.v1())[axis] == shift) result.push_back(&e);
    if (result.empty()) throw std::runtime_error("No symmetry curve on this guide component.");
    return result;
}

inline std::vector<geo::SurfacePoint> bound(const std::vector<geo::edge_pointer>& seam, geo::SurfacePoint& p) {
    auto* nearest = seam.front()->v0();
    for (auto* edge : seam)
        for (auto* v : {edge->v0(), edge->v1()})
            if (p.distance(v) < p.distance(nearest)) nearest = v;
    return {geo::SurfacePoint(nearest)};
}

inline Minimum minimum(geo::edge_pointer e, geo::interval_pointer i) {
    const double x = std::clamp(i->pseudo_x(), i->start(), i->stop());
    geo::SurfacePoint q(e, x / e->length());
    return {i->signal(x), xyz(q)};
}

inline Minimum closest(geo::GeodesicAlgorithmExact& solver, const std::vector<geo::edge_pointer>& seam, double tol) {
    std::vector<Minimum> values;
    for (auto* e : seam)
        for (auto* i = solver.edge_windows(e); i; i = i->next())
            if (i->d() < geo::GEODESIC_INF) values.push_back(minimum(e, i));
    if (values.empty()) throw std::runtime_error("The symmetry curve is unreachable.");
    const auto best = *std::min_element(values.begin(), values.end(), [](auto& a, auto& b){return a.distance < b.distance;});
    for (const auto& value : values)
        if (value.distance <= best.distance + tol*1e-5 && (value.point-best.point).norm() > tol)
            throw std::runtime_error("More than one closest symmetry-curve footpoint.");
    return best;
}

inline Minimum coordinate(geo::Mesh& mesh, geo::SurfacePoint p, int axis, double shift, double tol) {
    const auto seam = edges(mesh, axis, shift);
    std::vector<geo::SurfacePoint> sources{p}, stops = bound(seam, p);
    geo::GeodesicAlgorithmExact solver(&mesh);
    solver.propagate(sources, geo::GEODESIC_INF, &stops);
    return closest(solver, seam, tol);
}

struct Samples {
    geo::GeodesicAlgorithmExact solver;
    std::vector<geo::SurfacePoint> sources;
    int axis;
    double shift, spacing;
    Samples(geo::Mesh& mesh, int a, double s, double h) : solver(&mesh), axis(a), shift(s), spacing(h) {
        for (auto* edge : edges(mesh, axis, shift)) {
            const int count = std::max(1, int(std::ceil(edge->length()/spacing)));
            for(int j=0;j<count;++j) sources.emplace_back(edge,(j+0.5)/count);
        }
        solver.propagate(sources);
    }
};
}
