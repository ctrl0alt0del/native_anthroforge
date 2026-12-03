#include "anthroforge/guided_displacement.h"
#include "construction_internal.hpp"
#include <igl/point_simplex_squared_distance.h>
#include <igl/facet_components.h>

namespace af::guided {
struct RecoveryHit {
    int face;
    double distance;
    Eigen::RowVector3d barycentric;
};

static void consider(const Mesh& mesh,int face,const V3& witness,const V3& normal,
                     double radius,std::vector<RecoveryHit>& candidates) {
    const auto ids=mesh.triangles.row(face);
    const V3 a=mesh.vertices.row(ids[0]), b=mesh.vertices.row(ids[1]), c=mesh.vertices.row(ids[2]);
    const V3 n=(b-a).cross(c-a);
    if(n.dot(normal)<=0.5*n.norm()) return;
    const V3 lower=a.cwiseMin(b).cwiseMin(c), upper=a.cwiseMax(b).cwiseMax(c);
    if((witness.cwiseMax(lower).cwiseMin(upper)-witness).squaredNorm()>radius*radius) return;
    RecoveryHit hit{face,0,{}};
    Eigen::RowVector3d closest;
    igl::point_simplex_squared_distance<3>(witness.transpose(),mesh.vertices,mesh.triangles,face,
                                            hit.distance,closest,hit.barycentric);
    if(hit.distance<=radius*radius) candidates.push_back(hit);
}

static RecoveryHit select(const Mesh& mesh,const std::vector<RecoveryHit>& hits,double tolerance) {
    if(hits.empty()) throw std::runtime_error("No compatible nearby guide sheet. Repair landmark.");
    const auto best=*std::min_element(hits.begin(),hits.end(),[](auto& a,auto& b){return a.distance<b.distance;});
    const double limit=std::pow(std::sqrt(best.distance)+tolerance,2);
    Triangles faces(hits.size(),3);
    int count=0;
    for(const auto& hit:hits) if(hit.distance<=limit) faces.row(count++)=mesh.triangles.row(hit.face);
    faces.conservativeResize(count,3);
    Eigen::VectorXi components;
    igl::facet_components(faces,components);
    if(components.maxCoeff()>0) throw std::runtime_error("Multiple nearby guide sheets. Repair landmark.");
    return best;
}
}

int af_guide_recover(uint64_t handle,const unsigned char* allowed,const double* probe,
                     double radius,double tolerance,double* weights,uint64_t cancel) {
    try {
        if(!allowed||!probe||!weights||!(radius>0)||!(tolerance>0)) throw std::runtime_error("Invalid landmark query.");
        const auto mesh=af::mesh(handle);
        std::vector<af::guided::RecoveryHit> hits;
        for(int f=0;f<mesh->triangles.rows();++f) {
            if((f%1024)==0) af::check_cancel(cancel);
            if(allowed[f]) af::guided::consider(*mesh,f,af::V3(probe),af::V3(probe+3),radius,hits);
        }
        const auto hit=af::guided::select(*mesh,hits,tolerance);
        std::copy_n(hit.barycentric.data(),3,weights);
        return hit.face;
    } catch(const std::exception& error) { af::set_error(error.what()); return -1; }
}
