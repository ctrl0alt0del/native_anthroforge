// Benchmark executable for a single enclosing remesh of one connected SCP subtree.
#include <CGAL/Exact_predicates_inexact_constructions_kernel.h>
#include <CGAL/Surface_mesh.h>
#include <CGAL/alpha_wrap_3.h>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>

using Kernel = CGAL::Exact_predicates_inexact_constructions_kernel;
using Mesh = CGAL::Surface_mesh<Kernel::Point_3>;

void wrap(const char* source, const char* dest, double alpha, double offset) {
    std::ifstream in(source);
    Mesh mesh, result;
    if (!(in >> mesh) || mesh.is_empty()) throw std::runtime_error("Invalid OFF input");
    CGAL::alpha_wrap_3(mesh, alpha, offset, result);
    std::ofstream out(dest);
    out << std::setprecision(17) << result;
    if (!out || result.is_empty()) throw std::runtime_error("Empty or unwritable wrap");
}

int main(int argc, char** argv) {
    if (argc != 5) return 2;
    try {
        wrap(argv[1], argv[2], std::stod(argv[3]), std::stod(argv[4]));
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
    return 0;
}
