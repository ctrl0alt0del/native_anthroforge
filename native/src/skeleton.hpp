#pragma once
// Mean Curvature Skeletons (Tagliasacchi, Alhashim, Olson, Zhang, SGP 2012) for graph SCPs.
// The port follows the 0.5.0 browser prototype operation by operation, including container
// iteration order, so that a given input yields the prototype's raw graph.
#include <array>
#include <cstdint>
#include <vector>

namespace af::skeleton {
using Point = std::array<double,3>;

struct Settings {
    double laplacian_weight=1;
    double velocity_weight=0.1;
    double medial_weight=0.2;
    double fixed_weight=1e3;
    double min_edge_fraction=0.004;
    double max_angle_degrees=110;
    double area_tolerance=1e-4;
    int max_iterations=300;
    double cotangent_limit=20;
};

struct Mesh {
    std::vector<double> vertices; // Packed XYZ.
    std::vector<int> triangles; // Packed, outward (counter-clockwise) winding.
};

struct RawGraph {
    std::vector<Point> nodes;
    std::vector<std::array<int,2>> edges;
    std::vector<std::vector<int>> correspondence; // Input vertices absorbed by each node.
    int iterations=0;
    double area_ratio=0;
};

constexpr uint32_t version=1; // Persisted with every raw graph; bump when results change.

void validate(const Mesh& mesh);
std::vector<double> medial_poles(const Mesh& mesh);
RawGraph extract(const Mesh& mesh,const Settings& settings,uint64_t cancel);
}
