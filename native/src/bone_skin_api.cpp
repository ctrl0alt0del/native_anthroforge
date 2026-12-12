// C interface for graph skinning bindings, owned through handles.
#include "anthroforge/bone_skin.h"
#include "bone_skin.hpp"
#include "bone_skin_surface.hpp"
#include "mesh_internal.hpp"
#include <mutex>

namespace af::bone_skin {
namespace {
struct Bound {
    std::shared_ptr<const bone_graph::Skeleton> skeleton;
    std::vector<double> points;
    Binding binding;
    std::optional<Surface> surface;

    void predict(const std::vector<ControlValue>& values,double* output) const {
        const auto f=frames(*skeleton,values);
        deform(f,binding,points,anchors(*skeleton,values,binding),output);
    }
};
std::mutex registry_mutex;
std::unordered_map<uint64_t,std::shared_ptr<const Bound>> registry;
uint64_t next_handle=1;

uint64_t retain(std::shared_ptr<const Bound> bound) {
    std::lock_guard<std::mutex> lock(registry_mutex);
    registry[next_handle]=std::move(bound);
    return next_handle++;
}

std::shared_ptr<const Bound> find(uint64_t handle) {
    std::lock_guard<std::mutex> lock(registry_mutex);
    const auto found=registry.find(handle);
    if(found==registry.end()) throw std::runtime_error("Unknown skinning handle.");
    return found->second;
}

std::shared_ptr<Bound> create(uint64_t built,const double* points,int64_t count,const int64_t* source,double blend) {
    if(!points||!source||count<=0) throw std::runtime_error("Invalid skinning arrays.");
    auto bound=std::make_shared<Bound>();
    bound->skeleton=bone_graph::built_graph(built);
    bound->points.assign(points,points+3*count);
    const std::vector<int> owners(source,source+count);
    bound->binding=af::bone_skin::bind(*bound->skeleton,bound->points,owners,blend);
    return bound;
}

std::vector<ControlValue> values(const double* controls,int64_t count) {
    if(count<0||(count&&!controls)) throw std::runtime_error("Invalid control values.");
    std::vector<ControlValue> result(static_cast<size_t>(count));
    for(int64_t i=0;i<count;++i) {
        const double* v=controls+9*i;
        result[size_t(i)]={{v[0],v[1],v[2]},{v[3],v[4],v[5]},v[6],v[7],v[8]};
    }
    return result;
}

void write(const std::vector<ControlValue>& values,double* output) {
    for(const ControlValue& v:values) {
        const double row[9]={v.displacement[0],v.displacement[1],v.displacement[2],v.rotation[0],v.rotation[1],v.rotation[2],v.scale,v.width,v.thickness};
        output=std::copy(std::begin(row),std::end(row),output);
    }
}

void copy_rows(const Binding& b,int64_t* offsets,int64_t* samples,double* weights) {
    for(size_t i=0;i<b.offsets.size()&&offsets;++i) offsets[i]=b.offsets[i];
    for(size_t e=0;e<b.samples.size();++e) {
        if(samples) samples[e]=b.samples[e];
        if(weights) weights[e]=b.weights[e];
    }
}
}
}

using namespace af::bone_skin;

uint64_t af_bone_skin_bind(uint64_t built,const double* points,int64_t count,const int64_t* source,double blend) {
    try { return retain(create(built,points,count,source,blend)); }
    catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

uint64_t af_bone_skin_bind_surface(uint64_t built,const double* points,int64_t count,
    const int64_t* source,double blend,const int64_t* triangles,int64_t face_count) {
    try {
        auto bound=create(built,points,count,source,blend);
        bound->surface.emplace(*bound->skeleton,bound->points,triangles,face_count);
        return retain(std::move(bound));
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

int af_bone_skin_sizes(uint64_t handle,int64_t* sizes) {
    try {
        const auto bound=find(handle);
        sizes[0]=int64_t(bound->binding.anchor_branch.size());
        sizes[1]=int64_t(bound->binding.samples.size());
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_skin_copy(uint64_t handle,int64_t* anchor_branch,double* anchor_arc,int64_t* offsets,int64_t* samples,double* weights) {
    try {
        const auto bound=find(handle);
        const Binding& b=bound->binding;
        for(size_t i=0;i<b.anchor_branch.size();++i) {
            if(anchor_branch) anchor_branch[i]=b.anchor_branch[i];
            if(anchor_arc) anchor_arc[i]=b.anchor_arc[i];
        }
        copy_rows(b,offsets,samples,weights);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_skin_deform(uint64_t handle,const double* controls,int64_t count,double* output) {
    try {
        const auto bound=find(handle);
        if(!output) throw std::runtime_error("Missing deformation output.");
        const std::vector<ControlValue> given=values(controls,count);
        bound->predict(given,output);
        if(bound->surface) bound->surface->update(given,output,[&](const auto& pose,double* result) {
            bound->predict(pose,result);
        });
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_skin_axes(uint64_t handle,double* output) {
    try {
        const auto bound=find(handle);
        if(!output) throw std::runtime_error("Missing control axes output.");
        for(const Matrix& axes:bound->binding.control_axes)
            for(const Point& axis:axes) output=std::copy(axis.begin(),axis.end(),output);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_skin_frames(uint64_t built,const double* controls,int64_t count,double* output) {
    try {
        if(!output) throw std::runtime_error("Missing graph frames output.");
        for(const Frame& f:frames(*af::bone_graph::built_graph(built),values(controls,count))) {
            output=std::copy(f.rest.begin(),f.rest.end(),output);
            output=std::copy(f.current.begin(),f.current.end(),output);
            for(const Point& row:f.rotation) output=std::copy(row.begin(),row.end(),output);
            *output++=f.width;
            *output++=f.thickness;
        }
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_skin_fk_root(uint64_t built,int64_t* root) {
    try {
        if(!root) throw std::runtime_error("Missing FK root output.");
        *root=fk_root(*af::bone_graph::built_graph(built));
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_skin_in_loop(uint64_t built,uint8_t* output) {
    try {
        if(!output) throw std::runtime_error("Missing loop output.");
        for(const char flag:in_loop(*af::bone_graph::built_graph(built))) *output++=uint8_t(flag);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_skin_fk_rotate(uint64_t built,const double* controls,int64_t count,int64_t control,int64_t root,const double* rotation,double* output) {
    try {
        if(!rotation||!output) throw std::runtime_error("Missing FK rotation or output.");
        if(control!=int64_t(int(control))||root!=int64_t(int(root))) throw std::runtime_error("FK control or root out of range.");
        const auto skeleton=af::bone_graph::built_graph(built);
        const Point turn{rotation[0],rotation[1],rotation[2]};
        write(fk_rotate(*skeleton,values(controls,count),int(control),int(root),turn),output);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

void af_bone_skin_release(uint64_t handle) {
    std::lock_guard<std::mutex> lock(registry_mutex);
    registry.erase(handle);
}
