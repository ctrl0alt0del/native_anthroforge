// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "material_domain.hpp"

namespace af::guided {
Vertices rectangle_coordinates(const Mesh& patch,const Mesh& chart,const MaterialGrid& grid,uint64_t cancel);
Vertices grid_coordinates(const Mesh& chart,const MaterialGrid& grid);
}
