#pragma once
#include "guided_query.hpp"
#include <functional>

namespace af::guided {
using Witness=std::function<void(const Hit&,const V3&)>;
void face_contacts(const Query& shell,const Query& tissue,const unsigned char* active,double gap,const Witness& accept,uint64_t cancel);
}
