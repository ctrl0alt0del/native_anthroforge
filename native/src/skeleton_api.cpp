// C interface for raw skeleton graphs, owned through handles.
#include "anthroforge/skeleton.h"
#include "skeleton.hpp"
#include "mesh_internal.hpp"
#include <mutex>
#include <unordered_map>

namespace af::skeleton {
namespace {
std::mutex registry_mutex;
std::unordered_map<uint64_t,std::shared_ptr<const RawGraph>> registry;
uint64_t next_handle=1;

uint64_t retain(RawGraph graph) {
    std::lock_guard<std::mutex> lock(registry_mutex);
    registry[next_handle]=std::make_shared<const RawGraph>(std::move(graph));
    return next_handle++;
}

std::shared_ptr<const RawGraph> find(uint64_t handle) {
    std::lock_guard<std::mutex> lock(registry_mutex);
    const auto found=registry.find(handle);
    if(found==registry.end()) throw std::runtime_error("Unknown skeleton handle.");
    return found->second;
}

Settings settings(const AfSkeletonSettings* input) {
    if(!input) return {};
    return {input->laplacian_weight,input->velocity_weight,input->medial_weight,input->fixed_weight,
        input->min_edge_fraction,input->max_angle_degrees,input->area_tolerance,input->max_iterations,
        input->cotangent_limit};
}

Mesh mesh(const double* vertices,int64_t vertex_count,const int64_t* triangles,int64_t triangle_count) {
    if(!vertices||!triangles||vertex_count<=0||triangle_count<=0||vertex_count>INT32_MAX/2)
        throw std::runtime_error("Invalid skeleton mesh arrays.");
    Mesh result{std::vector<double>(vertices,vertices+3*vertex_count),{}};
    result.triangles.reserve(size_t(3*triangle_count));
    for(int64_t i=0;i<3*triangle_count;++i) {
        if(triangles[i]<0||triangles[i]>=vertex_count) throw std::runtime_error("Triangle index outside the vertex range.");
        result.triangles.push_back(int(triangles[i]));
    }
    return result;
}

void copy_correspondence(const RawGraph& graph,int64_t* offsets,int64_t* correspondence) {
    int64_t total=0;
    for(size_t i=0;i<graph.correspondence.size();++i) {
        if(offsets) offsets[i]=total;
        for(int v:graph.correspondence[i]) {
            if(correspondence) correspondence[total]=v;
            ++total;
        }
    }
    if(offsets) offsets[graph.correspondence.size()]=total;
}
}
}

uint32_t af_skeleton_version() { return af::skeleton::version; }

void af_skeleton_default_settings(AfSkeletonSettings* output) {
    if(!output) return;
    const af::skeleton::Settings s;
    *output={s.laplacian_weight,s.velocity_weight,s.medial_weight,s.fixed_weight,s.min_edge_fraction,
        s.max_angle_degrees,s.area_tolerance,s.max_iterations,s.cotangent_limit};
}

uint64_t af_skeleton_extract(const double* vertices,int64_t vertex_count,const int64_t* triangles,
    int64_t triangle_count,const AfSkeletonSettings* settings,uint64_t cancel) {
    try {
        const auto input=af::skeleton::mesh(vertices,vertex_count,triangles,triangle_count);
        return af::skeleton::retain(af::skeleton::extract(input,af::skeleton::settings(settings),cancel));
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

int af_skeleton_sizes(uint64_t handle,int64_t* sizes) {
    try {
        const auto graph=af::skeleton::find(handle);
        int64_t entries=0;
        for(const auto& c:graph->correspondence) entries+=int64_t(c.size());
        sizes[0]=int64_t(graph->nodes.size()); sizes[1]=int64_t(graph->edges.size());
        sizes[2]=entries; sizes[3]=graph->iterations;
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_skeleton_copy(uint64_t handle,double* nodes,int64_t* edges,int64_t* offsets,int64_t* correspondence,double* statistics) {
    try {
        const auto graph=af::skeleton::find(handle);
        for(size_t i=0;i<graph->nodes.size()&&nodes;++i) std::copy(graph->nodes[i].begin(),graph->nodes[i].end(),nodes+3*i);
        for(size_t i=0;i<graph->edges.size()&&edges;++i) { edges[2*i]=graph->edges[i][0]; edges[2*i+1]=graph->edges[i][1]; }
        af::skeleton::copy_correspondence(*graph,offsets,correspondence);
        if(statistics) statistics[0]=graph->area_ratio;
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

void af_skeleton_release(uint64_t handle) {
    std::lock_guard<std::mutex> lock(af::skeleton::registry_mutex);
    af::skeleton::registry.erase(handle);
}
