#include "guided_path.hpp"

namespace af::guided {
static CurveSample sample(const V3& position,const double* a,const double* b,double t) {
    return {position,V3::Zero(),V3::Zero(),a[9]+(b[9]-a[9])*t,a[10]+(b[10]-a[10])*t};
}

static void append(EvaluatedPath& path,const Segment& seg,int index,const double* knots,
                   int count,const M4& inverse) {
    const auto& pts=seg.positions;
    std::vector<double> lengths(pts.size(),0);
    for(size_t j=1;j<pts.size();++j) lengths[j]=lengths[j-1]+(pts[j]-pts[j-1]).norm();
    if(lengths.back()<=0) throw std::runtime_error("Guided segment has zero length.");
    for(size_t j=size_t(index!=0);j<pts.size();++j) {
        const double t=lengths[j]/lengths.back();
        path.samples.push_back(sample(point(inverse,pts[j]),knots+13*index,knots+13*((index+1)%count),t));
        path.parameters.push_back(index+t);
    }
}

static void orient(Samples& samples,bool closed,uint64_t cancel) {
    for(size_t i=0;i<samples.size();++i) {
        const bool last=i+1==samples.size();
        const V3 delta=last ? samples[i].position-samples[i-1].position : samples[i+1].position-samples[i].position;
        if(delta.squaredNorm()==0) throw std::runtime_error("Coincident samples on a guide segment.");
        samples[i].tangent=delta.normalized();
    }
    curve_frames(samples,closed,cancel);
}

static std::shared_ptr<Path> build(const GuideTrace& trace,const double* knots,int count,
                                   const M4& frame,bool closed,uint64_t cancel) {
    EvaluatedPath evaluated;
    const M4 inverse=frame.inverse();
    for(size_t i=0;i<trace.segments.size();++i)
        append(evaluated,trace.segments[i],int(i),knots,count,inverse);
    if(closed) {
        evaluated.samples.pop_back();
        evaluated.parameters.pop_back();
    }
    orient(evaluated.samples,closed,cancel);
    auto result=make_path(evaluated,closed,cancel);
    for(const auto& segment:trace.segments) result->guide_faces.insert(result->guide_faces.end(),segment.faces.begin(),segment.faces.end());
    return result;
}
}

uint64_t af_guided_path(uint64_t guide,const double* matrix,const double* knots,int count,int closed,uint64_t cancel) {
    return af_guided_path_previous(guide,matrix,knots,count,closed,0,cancel);
}

uint64_t af_guided_path_previous(uint64_t guide,const double* matrix,const double* knots,int count,int closed,uint64_t previous,uint64_t cancel) {
    try {
        if(!matrix||!knots||count<(closed?3:2)) throw std::runtime_error("Insufficient guided curve landmarks.");
        const af::M4 frame(matrix);
        if(!frame.allFinite()||!frame.fullPivLu().isInvertible()) throw std::runtime_error("Invalid guide placement.");
        const auto mesh=af::mesh(guide);
        const auto history=previous?af::path(previous):nullptr;
        const auto traced=af::guided::trace(mesh,frame,knots,count,closed!=0,history.get(),cancel);
        return af::retain_path(af::guided::build(traced,knots,count,frame,closed!=0,cancel));
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

int af_guided_faces(uint64_t handle,int* output,int capacity) {
    try {
        const auto value=af::path(handle);
        const auto& faces=value->guide_faces;
        if(!output) return int(faces.size());
        if(capacity<int(faces.size())) throw std::runtime_error("Insufficient guide face buffer.");
        std::copy(faces.begin(),faces.end(),output);
        return int(faces.size());
    } catch(const std::exception& error) { af::set_error(error.what()); return -1; }
}
