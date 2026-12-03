// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "guided_query.hpp"
#include <map>

namespace af::guided {
std::map<int64_t,double> footprint_location(const Query& patch,const V3& point);
Vertices sample_field(const Mesh& base,const Vertices& values,uint64_t cancel);
}
