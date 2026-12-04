// SPDX-License-Identifier: GPL-3.0-or-later
#include "mesh_internal.hpp"
#include "anthroforge/segment_queries.h"

namespace af {
struct PickRay { V3 origin,direction,shear; int x,y,z; };
static PickRay pick_ray(const V3& origin,const V3& direction) {
    Eigen::Index axis; direction.cwiseAbs().maxCoeff(&axis);
    const int z=int(axis),x=(z+1)%3,y=(x+1)%3;
    return {origin,direction,{-direction[x]/direction[z],-direction[y]/direction[z],1/direction[z]},x,y,z};
}
static V3 projected(const V3& vertex,const PickRay& ray) {
    const V3 p=vertex-ray.origin;
    return {p[ray.x]+ray.shear.x()*p[ray.z],p[ray.y]+ray.shear.y()*p[ray.z],p[ray.z]*ray.shear.z()};
}
static bool ray_box(const Eigen::AlignedBox3d& box,const V3& origin,const V3& ray,double limit) {
    double near=0,far=limit;
    for(int axis=0;axis<3;++axis) {
        if(ray[axis]==0) {
            if(origin[axis]<box.min()[axis]||origin[axis]>box.max()[axis]) return false;
            continue; // A boundary-parallel ray must not evaluate 0 * infinity.
        }
        double a=(box.min()[axis]-origin[axis])/ray[axis];
        double b=(box.max()[axis]-origin[axis])/ray[axis];
        if(a>b) std::swap(a,b);
        near=std::max(near,a); far=std::min(far,b);
        if(near>far) return false;
    }
    return far>0;
}
static bool triangle_hit(const V3& a,const V3& b,const V3& c,int face,RayHit& best) {
    // Ray-space edge functions share identical endpoint arithmetic across adjacent faces.
    // Woop/Benthin/Wald (2013), https://jcgt.org/published/0002/01/05/.
    const V3 edge(b.x()*c.y()-b.y()*c.x(),c.x()*a.y()-c.y()*a.x(),a.x()*b.y()-a.y()*b.x());
    if(edge.minCoeff()<0&&edge.maxCoeff()>0) return false;
    const double det=edge.sum();
    if(det==0) return false;
    const double t=edge.dot(V3(a.z(),b.z(),c.z()))/det;
    if(t<=0||t>=best.t) return false;
    best={face,edge.y()/det,edge.z()/det,t};
    return true;
}
static bool leaf_hit(const Mesh& mesh,int face,const PickRay& ray,RayHit& best) {
    const auto triangle=mesh.triangles.row(face);
    const V3 a=projected(mesh.vertices.row(triangle[0]),ray);
    const V3 b=projected(mesh.vertices.row(triangle[1]),ray);
    const V3 c=projected(mesh.vertices.row(triangle[2]),ray);
    return triangle_hit(a,b,c,face,best);
}
static bool accepted_leaf(const Mesh& mesh,int face,const PickRay& ray,RayHit& best,const Eigen::Vector4d* plane) {
    RayHit candidate=best;
    if(!leaf_hit(mesh,face,ray,candidate)) return false;
    const V3 location=ray.origin+ray.direction*candidate.t;
    if(plane&&plane->head<3>().dot(location)+(*plane)[3]<0) return false;
    best=candidate; return true;
}
static bool ray_tree(const Mesh& mesh,const igl::AABB<Vertices,3>& tree,
                     const PickRay& ray,RayHit& best,const Eigen::Vector4d* plane=nullptr) {
    if(!ray_box(tree.m_box,ray.origin,ray.direction,best.t)) return false;
    if(tree.is_leaf()) return accepted_leaf(mesh,tree.m_primitive,ray,best,plane);
    const bool left=ray_tree(mesh,*tree.m_left,ray,best,plane);
    const bool right=ray_tree(mesh,*tree.m_right,ray,best,plane);
    return left||right;
}
bool intersect_ray(const Mesh& mesh,const V3& origin,const V3& ray,RayHit& hit) {
    if(!origin.allFinite()||!ray.allFinite()||ray.squaredNorm()==0)
        throw std::runtime_error("Picking requires a finite nonzero ray.");
    hit.t=std::numeric_limits<double>::infinity();
    if(!mesh.triangles.rows()) return false;
    return ray_tree(mesh,mesh.tree,pick_ray(origin,ray),hit);
}
bool intersect_ray_clipped(const Mesh& mesh,const V3& origin,const V3& ray,const Eigen::Vector4d& plane,RayHit& hit) {
    if(!origin.allFinite()||!ray.allFinite()||ray.squaredNorm()==0||!plane.allFinite())
        throw std::runtime_error("Clipped picking requires finite input.");
    hit.t=std::numeric_limits<double>::infinity();
    return mesh.triangles.rows()&&ray_tree(mesh,mesh.tree,pick_ray(origin,ray),hit,&plane);
}
static void ray_span(const Mesh& mesh,const igl::AABB<Vertices,3>& tree,const PickRay& ray,RayHit& first,RayHit& last) {
    if(!ray_box(tree.m_box,ray.origin,ray.direction,INFINITY)) return;
    if(!tree.is_leaf()) {
        ray_span(mesh,*tree.m_left,ray,first,last); ray_span(mesh,*tree.m_right,ray,first,last); return;
    }
    RayHit hit; hit.t=INFINITY;
    if(!leaf_hit(mesh,tree.m_primitive,ray,hit)) return;
    if(hit.t<first.t) first=hit;
    if(hit.t>last.t) last=hit;
}
bool intersect_ray_span(const Mesh& mesh,const V3& origin,const V3& ray,RayHit& first,RayHit& last) {
    if(!origin.allFinite()||!ray.allFinite()||ray.squaredNorm()==0)
        throw std::runtime_error("Support query requires a finite nonzero ray.");
    first.t=INFINITY; last.t=-INFINITY;
    if(mesh.triangles.rows()) ray_span(mesh,mesh.tree,pick_ray(origin,ray),first,last);
    return first.id>=0;
}

// Fractions of the segment length, independent of model units and the obstacle's frame.
static constexpr double segment_endpoint_tolerance=1e-8;
static bool clip_edge(double start,double end,double& first,double& last) {
    if(start<0 && end<0) return false;
    if(start<0) first=std::max(first,start/(start-end));
    if(end<0) last=std::min(last,start/(start-end));
    return first<=last;
}
static bool coplanar_overlap(const Mesh& mesh,int face,const PickRay& ray) {
    const auto ids=mesh.triangles.row(face);
    const V3 a=mesh.vertices.row(ids[0]),b=mesh.vertices.row(ids[1]),c=mesh.vertices.row(ids[2]);
    const V3 normal=(b-a).cross(c-a),origin=ray.origin-a;
    if(normal.squaredNorm()==0 || normal.dot(ray.direction)!=0 || normal.dot(origin)!=0)
        return false;
    const V3 edges[]={b-a,c-b,a-c},starts[]={origin,ray.origin-b,ray.origin-c};
    double first=0,last=1;
    for(int i=0;i<3;++i) {
        const V3 inward=normal.cross(edges[i]);
        if(!clip_edge(inward.dot(starts[i]),inward.dot(starts[i]+ray.direction),first,last))
            return false;
    }
    return last>segment_endpoint_tolerance && first<1-segment_endpoint_tolerance;
}
static bool obstructed(const Mesh& mesh,const igl::AABB<Vertices,3>& node,
                       const PickRay& ray,int excluded_vertex) {
    RayHit hit;
    hit.t=1-segment_endpoint_tolerance;
    if(!ray_box(node.m_box,ray.origin,ray.direction,hit.t)) return false;
    if(!node.is_leaf())
        return obstructed(mesh,*node.m_left,ray,excluded_vertex)
            || obstructed(mesh,*node.m_right,ray,excluded_vertex);
    const int face=node.m_primitive;
    if((mesh.triangles.row(face).array()==excluded_vertex).any()) return false;
    if(leaf_hit(mesh,face,ray,hit)) return hit.t>segment_endpoint_tolerance;
    return coplanar_overlap(mesh,face,ray);
}
static bool segment_blocked(const Mesh& mesh,const V3& start,const V3& end,int excluded) {
    if(!start.allFinite()||!end.allFinite()||excluded < -1||excluded>=mesh.vertices.rows())
        throw std::runtime_error("Invalid segment or excluded vertex.");
    const V3 direction=end-start;
    return mesh.triangles.rows() && direction.squaredNorm()>0
        && obstructed(mesh,mesh.tree,pick_ray(start,direction),excluded);
}
}

int af_mesh_segment_obstructions(uint64_t handle,int count,const double* starts,
    const double* ends,const int* excluded,int* blocked,uint64_t cancel) {
    try {
        auto mesh=af::mesh(handle);
        if(!mesh->prepared||count<0||!starts||!ends||!blocked)
            throw std::runtime_error("Segment queries require a prepared mesh and segment buffers.");
        for(int i=0;i<count;++i) {
            af::check_cancel(cancel);
            blocked[i]=af::segment_blocked(*mesh,af::V3(starts+3*i),af::V3(ends+3*i),
                                           excluded?excluded[i]:-1);
        }
        return 0;
    } catch(const std::exception& e) { af::set_error(e.what()); return 1; }
}
