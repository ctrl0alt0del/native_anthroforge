// C interface for the bone mirror plane on af_mesh handles.
#include "anthroforge/bone_mirror.h"
#include "bone_mesh_handles.hpp"
#include "bone_mirror.hpp"

namespace af::bone_mirror {
namespace {
Plane read(const double* values) {
    if(!values) throw std::runtime_error("Missing mirror plane.");
    const V3 point(values[0],values[1],values[2]);
    const V3 normal(values[3],values[4],values[5]);
    if(!point.allFinite()||!normal.allFinite()||!(normal.norm()>0)) throw std::runtime_error("Invalid mirror plane.");
    return {point,normal.normalized()};
}

void write(const Plane& plane,double* values) {
    for(int k=0;k<3;++k) values[k]=plane.point[k];
    for(int k=0;k<3;++k) values[3+k]=plane.normal[k];
}

void write(const Residual& residual,AfBoneMirrorResidual* output) {
    if(output) *output={residual.rms,residual.positive,residual.negative};
}
}
}

using namespace af::bone_mirror;

int af_bone_mirror_fit(uint64_t handle,double* plane,AfBoneMirrorResidual* residual) {
    try {
        if(!plane) throw std::runtime_error("Missing mirror plane output.");
        const auto mesh=af::mesh(handle);
        const Plane fitted=fit(*mesh);
        write(fitted,plane);
        write(af::bone_mirror::residual(*mesh,fitted),residual);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_mirror_residual(uint64_t handle,const double* plane,AfBoneMirrorResidual* residual) {
    try {
        if(!residual) throw std::runtime_error("Missing mirror residual output.");
        write(af::bone_mirror::residual(*af::mesh(handle),read(plane)),residual);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

uint64_t af_bone_mirror_half(uint64_t handle,const double* plane,int side,AfBoneMeshReport* report,uint64_t cancel) {
    try {
        af::bone_mesh::Changes changes;
        const auto result=mirror_half(*af::mesh(handle),read(plane),side,changes,cancel);
        af::bone_mesh::write(af::bone_mesh::check(result),changes,report);
        return af::bone_mesh::create(result);
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}
