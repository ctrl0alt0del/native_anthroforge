#pragma once
// Conversion between af_mesh handles and bone mesh soups, shared by the bone C interfaces.
#include "anthroforge/bone_mesh.h"
#include "bone_mesh.hpp"
#include "mesh_internal.hpp"

namespace af::bone_mesh {
Soup soup(const Mesh& mesh);
std::shared_ptr<Mesh> mesh_of(const Soup& soup); // A prepared mesh; throws when no triangles.
uint64_t create(const Soup& soup); // A new prepared af_mesh handle; throws when no triangles.
void write(const Check& check,const Changes& changes,AfBoneMeshReport* report);
}
