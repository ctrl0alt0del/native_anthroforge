#pragma once
#include "path_internal.hpp"
#include <functional>

namespace af::guided {
struct Segment {
    Points positions;
    std::vector<int> faces;
};
struct GuideTrace {
    std::vector<Segment> segments;
};
using Join=std::function<Segment(const V3&,const V3&)>;
Segment prefer_history(Segment exact,const Path* path,int index,const M4& frame,const Join& join,uint64_t cancel);
GuideTrace trace(const std::shared_ptr<Mesh>& mesh,const M4& frame,const double* knots,int count,bool closed,const Path* previous,uint64_t cancel);
}
