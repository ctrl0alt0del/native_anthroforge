#pragma once
// The study fixture's resolved plane has a Y normal in world and solver coordinates.
struct MirrorRow { int original, partner; };

__device__ inline double axis_sign(int k) { return k == 1 ? -1.0 : 1.0; }
__device__ inline Vec reflect_delta(Vec delta) { return {delta.x, -delta.y, delta.z}; }

__device__ inline Local elastic_system(Device d, int id) {
    Terms value = material(d, id);
    bend_terms(d, id, value);
    return convert(value);
}

__device__ inline Local contact_system(Device d, int id, int lane) {
    Local result;
    for (auto i = d.offsets[id]+lane; i < d.offsets[id+1]; i+=32)
        add(result, force_term(d, d.contacts[int(d.incident[i])], id));
    return result;
}

__device__ inline void reflect_system(Local& result, const Local& other) {
    for (int i=0; i<3; ++i) {
        result.g[i] += axis_sign(i)*other.g[i];
        for (int j=0; j<3; ++j) result.h[3*i+j] += axis_sign(i)*axis_sign(j)*other.h[3*i+j];
    }
}

__device__ inline void hinge_cross_terms(Device d, MirrorRow row, Local& value) {
    for (int i=d.bend_offsets[row.original]; i<d.bend_offsets[row.original+1]; ++i) {
        auto hinge=d.bends[d.bend_ids[i]];
        double a=0, b=0;
        for (int k=0; k<4; ++k) {
            if (hinge.id[k]==row.original) a=hinge.weights[k];
            if (hinge.id[k]==row.partner) b=hinge.weights[k];
        }
        double cross=2*.0001*d.sack.bend_multiplier*hinge.scale*a*b;
        for (int k=0; k<3; ++k) value.h[4*k] += axis_sign(k)*cross;
    }
}

__device__ inline void contact_cross(const Force& contact, MirrorRow row, Local& value) {
    double a=0,b=0;
    for (int k=0;k<4;++k) {
        if (contact.id[k]==row.original) a=contact.weights[k];
        if (contact.id[k]==row.partner) b=contact.weights[k];
    }
    double normal[3]{contact.normal.x,contact.normal.y,contact.normal.z};
    if (!a || !b || !solver_contact(contact)) return;
    for (int i=0;i<3;++i) for (int j=0;j<3;++j)
        value.h[i*3+j]+=contact.penalty*a*b*normal[i]*normal[j]*(axis_sign(i)+axis_sign(j));
}

__device__ inline void tangent_plane(Local& value) {
    value.g[1]=0;
    for (int k=0;k<3;++k) value.h[3+k]=value.h[3*k+1]=0;
    value.h[4]=1;
}

__device__ inline Local reduced_contacts(Device d, MirrorRow row, int mode, int lane) {
    auto value=contact_system(d,row.original,lane);
    if (row.partner>=0 && row.original!=row.partner) {
        if (mode==1) { auto copy=value; add(value,copy); }
        else reflect_system(value,contact_system(d,row.partner,lane));
        for (auto k=d.offsets[row.original]+lane;k<d.offsets[row.original+1];k+=32)
            contact_cross(d.contacts[int(d.incident[k])],row,value);
    }
    reduce(value);
    return value;
}

__device__ inline Vec block_step(Device d, MirrorRow row, int mode, Local value) {
    auto elastic=elastic_system(d,row.original);
    add(value,elastic);
    if (row.original==row.partner) tangent_plane(value);
    else if (row.partner>=0) {
        if(mode==2) reflect_system(value,elastic_system(d,row.partner));
        else add(value,elastic);
        hinge_cross_terms(d,row,value);
    }
    return solve_local(value);
}

__global__ void propose_mirrors(Data f, const MirrorRow* rows, int count, int mode) {
    int i=(blockIdx.x*blockDim.x+threadIdx.x)/32, lane=threadIdx.x%32;
    if (i>=count || *f.d.error) return;
    auto d=proposal_device(f); auto row=rows[i];
    if(d.curvature) { atomicExch(d.error,4); return; }
    auto value=reduced_contacts(d,row,mode,lane);
    if(lane) return;
    auto delta=block_step(d,row,mode,value);
    if (!isfinite(delta.x)||!isfinite(delta.y)||!isfinite(delta.z)) { atomicExch(d.error,4); return; }
    f.proposals[row.original]=d.positions[row.original]+delta;
    if (row.partner>=0 && row.partner!=row.original)
        f.proposals[row.partner]=d.positions[row.partner]+reflect_delta(delta);
}

__global__ void commit_mirrors(Data f, const MirrorRow* rows, int count) {
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if (i>=count || *f.d.error) return;
    auto row=rows[i]; f.d.positions[row.original]=f.proposals[row.original];
    if (row.partner>=0 && row.partner!=row.original) f.d.positions[row.partner]=f.proposals[row.partner];
}

__global__ void mirror_limits(Device d, const MirrorRow* rows, int count) {
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if (i>=count) return;
    auto row=rows[i];
    if (row.partner<0 || row.original==row.partner) return;
    auto fraction=minimum(d.limits[row.original],d.limits[row.partner]);
    d.limits[row.original]=d.limits[row.partner]=fraction;
}
#include "pair_trace.cuh"
