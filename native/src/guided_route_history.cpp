// SPDX-License-Identifier: GPL-3.0-or-later
#include "guided_path.hpp"

namespace af::guided {
static double length(const Points& points) {
    double result=0.;
    for(size_t i=1;i<points.size();++i) result+=(points[i]-points[i-1]).norm();
    return result;
}

static Points historical(const Path& path,int index,const M4& frame) {
    const auto& params=path.parameters;
    const auto start=std::lower_bound(params.begin(),params.end(),double(index));
    const auto end=std::upper_bound(start,params.end(),double(index+1));
    Points points;
    for(auto it=start;it!=end;++it)
        points.push_back(point(frame,V3(&path.samples[11*(it-params.begin())])));
    if(path.closed && end==params.end() && params.back()<index+1. && !points.empty())
        points.push_back(point(frame,V3(path.samples.data())));
    return points;
}

static bool same_route(const Points& old,const Points& current,double tolerance) {
    size_t span=1;
    double dist=0.,start=0.;
    for(size_t i=1;i<old.size();++i) {
        dist+=(old[i]-old[i-1]).norm();
        while(span+1<current.size() && start+(current[span]-current[span-1]).norm()<dist)
            start+=(current[span]-current[span-1]).norm(), ++span;
        const V3 edge=current[span]-current[span-1];
        const V3 probe=current[span-1]+edge*std::clamp((dist-start)/edge.norm(),0.,1.);
        if((probe-old[i]).norm()>tolerance) return false;
    }
    return true;
}

static Segment retrace(const Points& old,const Join& join,double limit,uint64_t cancel) {
    Segment result;
    double used=0.;
    for(size_t i=1;i<old.size();++i) {
        check_cancel(cancel);
        const auto part=join(old[i-1],old[i]);
        if(part.positions.size()<2 || (used+=length(part.positions))>limit) return {};
        if(result.positions.empty()) result.positions.push_back(part.positions.front());
        result.positions.insert(result.positions.end(),part.positions.begin()+1,part.positions.end());
        result.faces.insert(result.faces.end(),part.faces.begin(),part.faces.end());
    }
    return result;
}

Segment prefer_history(Segment exact,const Path* path,int index,const M4& frame,const Join& join,uint64_t cancel) {
    if(!path||exact.positions.size()<2) return exact;
    const auto old=historical(*path,index,frame);
    const double distance=length(exact.positions),tol=1e-9*distance+1e-13;
    if(old.size()<2||(old.front()-exact.positions.front()).norm()>tol||
       (old.back()-exact.positions.back()).norm()>tol||std::abs(length(old)-distance)>tol) return exact;
    if(same_route(old,exact.positions,tol)) return exact;
    auto result=retrace(old,join,distance+tol,cancel);
    return !result.faces.empty() && std::abs(length(result.positions)-distance)<=tol ? result : exact;
}
}
