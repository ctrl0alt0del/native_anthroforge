// Remesh a new guide contour in physical coordinates before the cumulative join.
#include <CGAL/Exact_predicates_inexact_constructions_kernel.h>
#include <CGAL/Polygon_mesh_processing/remesh.h>
#include <CGAL/Surface_mesh.h>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>

using Kernel = CGAL::Exact_predicates_inexact_constructions_kernel;
using Mesh = CGAL::Surface_mesh<Kernel::Point_3>;

void remesh(const char* input, const char* output, double spacing, int steps) {
    if (!std::isfinite(spacing) || spacing <= 0 || steps < 1 || steps > 3)
        throw std::runtime_error("Invalid guide remeshing parameters");
    Mesh mesh;
    std::ifstream stream(input);
    if (!(stream >> mesh) || mesh.is_empty()) throw std::runtime_error("Invalid input");
    CGAL::Polygon_mesh_processing::isotropic_remeshing(
        faces(mesh), spacing, mesh, CGAL::parameters::number_of_iterations(steps));
    mesh.collect_garbage();
    std::ofstream out(output);
    out << std::setprecision(17) << mesh;
    if (!out) throw std::runtime_error("Output failed");
}

int main(int argc, char** argv) {
    try {
        if (argc != 5) throw std::runtime_error("Expected input, output, spacing and iterations");
        remesh(argv[1], argv[2], std::stod(argv[3]), std::stoi(argv[4]));
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
