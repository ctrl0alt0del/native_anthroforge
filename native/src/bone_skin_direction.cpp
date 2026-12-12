// Direct axial depth bounds for graph SCPs. Folds are allowed.
#include "bone_skin_surface.hpp"
#include "skeleton_math.hpp"
#include <functional>
#include <queue>

namespace af::bone_skin {
namespace {
using namespace skeleton;
using Scalars=std::vector<double>;

struct Bound {
    Triangle face;
    Point weights;
    double limit;
    int sign; // +1 lower (outward crossing ahead), -1 upper (inward crossing behind).
};

struct Projection {
    Point a,b,c;
    double det;
};

double area(const Point& b,const Point& c) {
    return b[0]*c[1]-b[1]*c[0];
}

Points project(const Points& points,const Point& axis) {
    const Point other=std::abs(axis[0])<0.8?Point{1,0,0}:Point{0,1,0};
    const Point u=unit(cross(axis,other)),v=cross(axis,u);
    Points result;
    result.reserve(points.size());
    for(const auto& p:points) result.push_back({dot(u,p),dot(v,p),dot(axis,p)});
    return result;
}

void crossing(std::vector<Bound>& hits,const Triangle& f,const Projection& tri,const Point& p,double travel) {
    const Point d=sub(p,tri.a);
    const double u=area(d,tri.c)/tri.det,v=area(tri.b,d)/tri.det;
    if(u<0 || v<0 || u+v>1) return;
    const double gap=u*tri.b[2]+v*tri.c[2]-d[2];
    // Only crossings whose loss could lower the signed winding need a bound.
    if(gap*tri.det<=0) return;
    hits.push_back({f,{1-u-v,u,v},travel-0.8*gap,gap>0?1:-1});
}

std::vector<Bound> bounds(const Surface& surface,const Points& base,Points targets,
    const std::vector<int>& protect,const Translation& move) {
    targets[move.mover]=move.origin;
    const Points v=project(base,move.axis),p=project(targets,move.axis);
    std::vector<Bound> hits;
    for(const Triangle& f:surface.faces) {
        const Point a=v[f[0]],b=sub(v[f[1]],a),c=sub(v[f[2]],a);
        const Projection tri{a,b,c,area(b,c)};
        if(tri.det==0) continue;
        for(int i:protect) crossing(hits,f,tri,p[i],i==move.mover?move.distance:0);
    }
    return hits;
}

struct Limits {
    Scalars low,high;
    explicit Limits(size_t size): low(size,-INFINITY),high(size,INFINITY) {}
    void include(const Bound& bound) {
        for(int i:bound.face) {
            if(bound.sign>0) low[i]=std::max(low[i],bound.limit);
            else high[i]=std::min(high[i],bound.limit);
        }
    }
};

void distribute(const Bound& b,const Scalars& shifts,const Scalars& opposing,Scalars& extra) {
    double missing=b.limit;
    Point free{};
    for(int k=0;k<3;++k) {
        const int i=b.face[k];
        missing-=b.weights[k]*shifts[i];
        if(!std::isfinite(opposing[i])) free[k]=b.weights[k];
    }
    const double amount=b.sign*missing/std::max(1e-12,dot(free,free));
    for(int k=0;k<3;++k) extra[b.face[k]]=std::max(extra[b.face[k]],free[k]*amount);
}

void clamp_shifts(Scalars& shifts,const std::vector<Bound>& hits) {
    Limits limits(shifts.size());
    for(const Bound& b:hits) limits.include(b);
    bool conflict=false;
    for(size_t i=0;i<shifts.size();++i) {
        const double lo=limits.low[i],hi=limits.high[i];
        if(lo>hi) conflict=true;
        shifts[i]=lo>hi?0.5*(lo+hi):std::clamp(shifts[i],lo,hi);
    }
    if(!conflict) return;
    Scalars up(shifts.size()),down(shifts.size());
    for(const Bound& b:hits) distribute(b,shifts,b.sign>0?limits.high:limits.low,b.sign>0?up:down);
    for(size_t i=0;i<shifts.size();++i) shifts[i]+=up[i]-down[i];
}

using Step=std::pair<double,int>;
using Queue=std::priority_queue<Step,std::vector<Step>,std::greater<Step>>;

void visit(Queue& queue,Scalars& distance,int vertex,double d) {
    if(d>=distance[vertex]) return;
    distance[vertex]=d;
    queue.emplace(d,vertex);
}

void spread(Scalars& shifts,const Surface& surface,const Bound& seed) {
    Scalars distance(shifts.size(),surface.radius);
    Queue queue;
    for(int i:seed.face) visit(queue,distance,i,0);
    while(!queue.empty()) {
        const auto [d,i]=queue.top();
        queue.pop();
        if(d>distance[i]) continue;
        const double t=1-d/surface.radius;
        shifts[i]=std::max(shifts[i],seed.limit*t*t*(3-2*t));
        for(const auto& [j,length]:surface.neighbors[i]) visit(queue,distance,j,d+length);
    }
}
}

Points directional(const Surface& surface,const Points& base,const Points& prediction,
    const Points& targets,const std::vector<int>& protect,const Translation& move) {
    const auto hits=bounds(surface,base,targets,protect,move);
    Scalars shifts(base.size());
    for(size_t i=0;i<base.size();++i)
        shifts[i]=std::clamp(skeleton::dot(skeleton::sub(prediction[i],base[i]),move.axis),0.0,move.distance);
    const Bound* seed=nullptr;
    for(const Bound& b:hits) if(b.sign>0 && b.limit>(seed?seed->limit:0)) seed=&b;
    if(seed) spread(shifts,surface,*seed);
    clamp_shifts(shifts,hits);
    Points result(base.size());
    for(size_t i=0;i<base.size();++i) result[i]=skeleton::add(base[i],skeleton::mul(move.axis,shifts[i]));
    return result;
}
}
