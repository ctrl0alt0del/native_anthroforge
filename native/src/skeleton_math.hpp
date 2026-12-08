#pragma once
// Vector helpers with the prototype's exact evaluation order. length() reproduces the
// ECMAScript engine's Math.hypot (max-normalized Kahan sum) so thresholds match bit for bit.
#include "skeleton.hpp"
#include <algorithm>
#include <cmath>

namespace af::skeleton {
inline Point sub(const Point& a,const Point& b) { return {a[0]-b[0],a[1]-b[1],a[2]-b[2]}; }
inline Point add(const Point& a,const Point& b) { return {a[0]+b[0],a[1]+b[1],a[2]+b[2]}; }
inline Point mul(const Point& a,double s) { return {a[0]*s,a[1]*s,a[2]*s}; }
inline double dot(const Point& a,const Point& b) { return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
inline Point cross(const Point& a,const Point& b) {
    return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};
}
inline double length(const Point& a) {
    const double max=std::max({std::fabs(a[0]),std::fabs(a[1]),std::fabs(a[2])});
    if(max==0) return 0;
    double sum=0,compensation=0;
    for(double value:a) {
        const double n=std::fabs(value)/max;
        const double summand=n*n-compensation;
        const double preliminary=sum+summand;
        compensation=(preliminary-sum)-summand;
        sum=preliminary;
    }
    return std::sqrt(sum)*max;
}
inline Point at(const std::vector<double>& packed,int index) {
    return {packed[3*index],packed[3*index+1],packed[3*index+2]};
}
inline void put(std::vector<double>& packed,int index,const Point& value) {
    std::copy(value.begin(),value.end(),packed.begin()+3*index);
}
inline double diagonal(const std::vector<double>& packed) {
    Point low{INFINITY,INFINITY,INFINITY},high{-INFINITY,-INFINITY,-INFINITY};
    for(size_t i=0;i<packed.size();++i) {
        low[i%3]=std::min(low[i%3],packed[i]);
        high[i%3]=std::max(high[i%3],packed[i]);
    }
    return length(sub(high,low));
}
}
