// Surface-only skinning policy. Keep point bindings, pose evaluation and mesh indices intact.
#include "bone_skin_surface.hpp"
#include "skeleton_math.hpp"
#include <Eigen/Geometry>
#include <igl/point_simplex_squared_distance.h>
#include <igl/solid_angle.h>
#include <stdexcept>

namespace af::bone_skin {
namespace {
using namespace skeleton;
using Row=Eigen::Map<const Eigen::RowVector3d>;

Points unpack(const double* data,size_t count) {
    Points result(count);
    for(size_t i=0;i<count;++i) std::copy_n(data+3*i,3,result[i].begin());
    return result;
}

Triangle checked_face(const int64_t* indices,size_t count) {
    Triangle face{};
    for(int k=0;k<3;++k) {
        if(indices[k]<0 || size_t(indices[k])>=count) throw std::runtime_error("Invalid SCP surface index.");
        face[k]=int(indices[k]);
    }
    return face;
}

void connect(Neighbors& neighbors,const Points& vertices,const Triangle& f) {
    for(int k=0;k<3;++k) {
        const int i=f[k],j=f[(k+1)%3];
        const double d=length(sub(vertices[i],vertices[j]));
        neighbors[i].emplace_back(j,d); // The other incident face gives the reverse edge.
    }
}

bool outside(double p,double a,double b,double c,double eps) {
    return p+eps<std::min({a,b,c}) || p-eps>std::max({a,b,c});
}

bool touches(const Point& a,const Point& b,const Point& c,const Point& p,double eps) {
    Eigen::Matrix3d triangle;
    triangle<<Row(a.data()),Row(b.data()),Row(c.data());
    Eigen::RowVector3d closest;
    double squared=0;
    igl::point_simplex_squared_distance<3>(Row(p.data()),triangle,Eigen::RowVector3i(0,1,2),0,squared,closest);
    return !(squared>eps*eps);
}

double winding(const Points& v,const std::vector<Triangle>& faces,const Point& p) {
    double sum=0;
    for(const auto& f:faces)
        sum+=igl::solid_angle(Row(v[f[0]].data()),Row(v[f[1]].data()),Row(v[f[2]].data()),Row(p.data()));
    return sum;
}

// Signed crossing of the +X ray. Use solid angles for rays through edges or near tangencies.
int crossing(const Point& a,const Point& b,const Point& c,const Point& p,bool& ambiguous) {
    const Point u=sub(b,a),v=sub(c,a),q=sub(p,a);
    const Point n=cross(u,v);
    if(std::abs(n[0])<=1e-13*std::max(std::abs(n[1]),std::abs(n[2]))) {
        ambiguous=true;
        return 0;
    }
    const double r=(q[1]*v[2]-q[2]*v[1])/n[0],s=(u[1]*q[2]-u[2]*q[1])/n[0];
    const double weight=std::min({r,s,1-r-s});
    if(weight< -1e-12) return 0;
    if(weight<=1e-12) ambiguous=true;
    if(dot(q,n)/n[0]>=0) return 0;
    return n[0]>0?1:-1;
}

bool finite(const Points& vertices) {
    for(const auto& p:vertices)
        for(double x:p) if(!std::isfinite(x)) return false;
    return true;
}

struct Motion {
    int index=-1;
    double longest=0,second=0,shape=0;
    double weight(double diagonal) const {
        const double t=std::max(second,shape*diagonal)/longest;
        return t>=1?0:(1-t)*(1-t)*(1+2*t);
    }
};

Motion motion(const std::vector<ControlValue>& values) {
    Motion result;
    for(size_t i=0;i<values.size();++i) {
        const auto& v=values[i];
        const double d=length(v.displacement);
        if(d>result.longest) {
            result.second=result.longest;
            result.longest=d;
            result.index=int(i);
        } else result.second=std::max(result.second,d);
        result.shape=std::max({result.shape,length(v.rotation),std::abs(v.scale-1),
            std::abs(v.width-1),std::abs(v.thickness-1)});
    }
    return result;
}

Translation translation(int i,const Point& origin,const Point& target) {
    const Point delta=sub(target,origin);
    return {i,origin,unit(delta),length(delta)};
}

bool enclosed(const Surface& s,const Points& v,const Points& targets,const std::vector<int>& protect) {
    if(!finite(v)) return false;
    for(int i:protect) if(!s.inside(v,targets[i])) return false;
    return true;
}

Point witness(const Surface& s,const Points& v,const Points& targets,const std::vector<int>& valid,int i) {
    if(s.inside(v,s.controls[i])) return s.controls[i];
    if(valid.empty()) return targets[i];
    const auto distance=[&](int j){ return length(sub(targets[i],targets[j])); };
    int nearest=valid.front();
    for(int j:valid) if(distance(j)<distance(nearest)) nearest=j;
    return targets[nearest];
}

// Extend only where a target escaped. Visit each original escape at most once,
// protecting already enclosed targets together.
bool protect_pose(const Surface& s,Points& v,const Points& targets) {
    if(!finite(v)) return false;
    std::vector<int> valid,escaped;
    for(int i:s.interior) (s.inside(v,targets[i])?valid:escaped).push_back(i);
    for(int i:escaped) {
        if(!s.inside(v,targets[i])) {
            const Point from=witness(s,v,targets,valid,i);
            if(from==targets[i]) return false;
            valid.push_back(i);
            v=directional(s,v,v,targets,valid,translation(i,from,targets[i]));
            if(!enclosed(s,v,targets,valid)) return false;
        } else valid.push_back(i);
    }
    return true;
}

Points isolated(const Surface& s,const Motion& m,const std::vector<ControlValue>& values,const Predict& predict) {
    std::vector<ControlValue> pose(values.size());
    pose[m.index].displacement=values[m.index].displacement;
    std::vector<double> result(3*s.rest.size());
    predict(pose,result.data());
    return unpack(result.data(),s.rest.size());
}

// Apply only the difference made by the dominant control's directional correction.
// Other controls retain their native frame motion. The difference fades to zero at ties.
void correct(const Surface& s,Points& v,const Motion& m,const std::vector<ControlValue>& values,const Predict& predict) {
    const double weight=m.weight(s.diagonal);
    if(weight==0 || !std::binary_search(s.interior.begin(),s.interior.end(),m.index)) return;
    Points targets=s.controls;
    targets[m.index]=add(targets[m.index],values[m.index].displacement);
    const auto move=translation(m.index,s.controls[m.index],targets[m.index]);
    if(m.second==0 && m.shape==0) {
        v=directional(s,s.rest,v,targets,s.interior,move);
        return;
    }
    const Points single=isolated(s,m,values,predict);
    const auto result=directional(s,s.rest,single,targets,s.interior,move);
    for(size_t i=0;i<v.size();++i) v[i]=add(v[i],mul(sub(result[i],single[i]),weight));
}

// When simultaneous extensions conflict, construct each pure translation from the
// previously verified mesh in stable control order. Never discard turns or scales.
bool compose(const Surface& s,Points& v,const Points& targets) {
    Points current=s.controls;
    v=s.rest;
    for(size_t i=0;i<current.size();++i) {
        if(targets[i]==current[i]) continue;
        if(!std::binary_search(s.interior.begin(),s.interior.end(),int(i))) return false;
        const auto move=translation(int(i),current[i],targets[i]);
        current[i]=targets[i];
        v=directional(s,v,v,current,s.interior,move);
        if(!enclosed(s,v,current,s.interior)) return false;
    }
    return true;
}
}

Surface::Surface(const bone_graph::Skeleton& graph,const std::vector<double>& points,
    const int64_t* triangles,int64_t count)
    :rest(unpack(points.data(),points.size()/3)),neighbors(rest.size()),
     diagonal(graph.diagonal),radius(diagonal*0.1),epsilon(skeleton::diagonal(points)*1e-10) {
    if(!triangles || count<=0) throw std::runtime_error("An SCP surface needs triangles.");
    for(int64_t i=0;i<count;++i) {
        faces.push_back(checked_face(triangles+3*i,rest.size()));
        connect(neighbors,rest,faces.back());
    }
    for(const auto& control:graph.controls) {
        if(inside(rest,control.p)) interior.push_back(int(controls.size()));
        controls.push_back(control.p);
    }
}

bool Surface::inside(const Points& vertices,const Point& p) const {
    bool ambiguous=false;
    int signed_count=0;
    for(const Triangle& f:faces) {
        const Point& a=vertices[f[0]],&b=vertices[f[1]],&c=vertices[f[2]];
        if(outside(p[1],a[1],b[1],c[1],epsilon) || outside(p[2],a[2],b[2],c[2],epsilon)) continue;
        if(!outside(p[0],a[0],b[0],c[0],epsilon) && touches(a,b,c,p,epsilon)) return false;
        if(!ambiguous) signed_count+=crossing(a,b,c,p,ambiguous);
    }
    return ambiguous?winding(vertices,faces,p)>0.5:signed_count>0;
}

void Surface::update(const std::vector<ControlValue>& values,double* output,const Predict& predict) const {
    const Motion m=motion(values);
    if(interior.empty() || m.index<0) return;
    Points targets=controls,predicted=unpack(output,rest.size());
    for(size_t i=0;i<values.size();++i) targets[i]=skeleton::add(targets[i],values[i].displacement);
    if(!finite(predicted) || !finite(targets)) throw std::runtime_error("Nonfinite SCP translation.");
    correct(*this,predicted,m,values,predict);
    if(!protect_pose(*this,predicted,targets) && (m.shape>0 || !compose(*this,predicted,targets)))
        throw std::runtime_error("SCP translation could not keep the graph controls inside the surface.");
    for(size_t k=0;k<predicted.size();++k) std::copy_n(predicted[k].data(),3,output+3*k);
}
}
