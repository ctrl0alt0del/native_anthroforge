// C interface for prepared and built bone graphs, owned through handles.
#include "anthroforge/bone_graph.h"
#include "bone_graph.hpp"
#include "mesh_internal.hpp"
#include <cmath>
#include <mutex>

namespace af::bone_graph {
namespace {
struct Entry {
    std::shared_ptr<const Graph> graph;
    std::shared_ptr<const Skeleton> skeleton;
};
std::mutex registry_mutex;
std::unordered_map<uint64_t,Entry> registry;
uint64_t next_handle=1;

uint64_t retain(Entry entry) {
    std::lock_guard<std::mutex> lock(registry_mutex);
    registry[next_handle]=std::move(entry);
    return next_handle++;
}

Entry find(uint64_t handle) {
    std::lock_guard<std::mutex> lock(registry_mutex);
    const auto found=registry.find(handle);
    if(found==registry.end()) throw std::runtime_error("Unknown bone graph handle.");
    return found->second;
}

std::shared_ptr<const Graph> prepared(uint64_t handle) {
    auto graph=find(handle).graph;
    if(!graph) throw std::runtime_error("Expected a prepared bone graph.");
    return graph;
}

std::unordered_set<int> ids(const int64_t* values,int64_t count) {
    if(count<0||(count&&!values)) throw std::runtime_error("Invalid graph rule node list.");
    return std::unordered_set<int>(values,values+count);
}

Edge edge(const int64_t* nodes,double t) {
    if(nodes[0]<0||nodes[1]<0||nodes[0]==nodes[1]||!(t>=0&&t<=1)) throw std::runtime_error("Invalid slid handle.");
    return {int(nodes[0]),int(nodes[1]),t};
}

std::vector<Slide> slides(const AfBoneGraphRules& input) {
    if(input.slide_count<0||(input.slide_count&&(!input.slide_nodes||!input.slide_t))) throw std::runtime_error("Invalid slid handles.");
    std::vector<Slide> result;
    for(int64_t i=0;i<input.slide_count;++i)
        result.push_back({edge(input.slide_nodes+4*i,input.slide_t[2*i]),edge(input.slide_nodes+4*i+2,input.slide_t[2*i+1])});
    return result;
}

Rules rules(const AfBoneGraphRules* input) {
    if(!input) return {};
    if(input->rank<0||input->rank>1||input->step<=0||input->smooth<0||input->control_spacing<=0)
        throw std::runtime_error("Invalid graph rules.");
    return {Rank(input->rank),input->tidy,input->step,input->smooth,input->control_spacing,
        ids(input->protect,input->protect_count),ids(input->suppress,input->suppress_count),
        ids(input->collapse,input->collapse_count),slides(*input)};
}

skeleton::RawGraph raw(const AfBoneGraphInput& in) {
    if(!in.nodes||!in.offsets||in.node_count<=0||in.edge_count<0||(in.edge_count&&!in.edges)) throw std::runtime_error("Invalid raw graph arrays.");
    skeleton::RawGraph graph;
    for(int64_t i=0;i<in.node_count;++i) {
        graph.nodes.push_back({in.nodes[3*i],in.nodes[3*i+1],in.nodes[3*i+2]});
        if(in.offsets[i]<0||in.offsets[i+1]<in.offsets[i]||(in.offsets[i+1]>in.offsets[i]&&!in.correspondence)) throw std::runtime_error("Invalid correspondence offsets.");
        graph.correspondence.emplace_back(in.correspondence+in.offsets[i],in.correspondence+in.offsets[i+1]);
    }
    for(int64_t i=0;i<in.edge_count;++i) graph.edges.push_back({int(in.edges[2*i]),int(in.edges[2*i+1])});
    return graph;
}

skeleton::Mesh mesh(const AfBoneGraphInput& in) {
    if(!in.vertices||!in.triangles||in.vertex_count<=0||in.triangle_count<=0) throw std::runtime_error("Invalid graph mesh arrays.");
    skeleton::Mesh m{std::vector<double>(in.vertices,in.vertices+3*in.vertex_count),{}};
    for(int64_t i=0;i<3*in.triangle_count;++i) {
        if(in.triangles[i]<0||in.triangles[i]>=in.vertex_count) throw std::runtime_error("Triangle index outside the vertex range.");
        m.triangles.push_back(int(in.triangles[i]));
    }
    return m;
}

void copy_point(const Point& p,double* out) { std::copy(p.begin(),p.end(),out); }

void copy_branches(const Skeleton& s,const AfBoneGraphArrays& out) {
    for(size_t b=0;b<s.branches.size();++b) {
        const Branch& br=s.branches[b];
        if(out.branch_keys) { out.branch_keys[2*b]=br.a; out.branch_keys[2*b+1]=br.z; }
        if(out.branch_kind) out.branch_kind[b]=int64_t(br.kind);
        if(out.branch_length) out.branch_length[b]=br.length;
        if(out.branch_importance) { out.branch_importance[2*b]=br.thickness_ratio; out.branch_importance[2*b+1]=br.surface_share; }
    }
}

void copy_samples(const Skeleton& s,const AfBoneGraphArrays& out) {
    int64_t at=0;
    for(size_t b=0;b<s.branches.size();++b) {
        if(out.sample_offsets) out.sample_offsets[b]=at;
        for(size_t k=0;k<s.branches[b].samples.size();++k,++at) {
            if(out.samples) copy_point(s.branches[b].samples[k],out.samples+3*at);
            if(out.tangents) copy_point(s.branches[b].tangents[k],out.tangents+3*at);
            if(out.arc) out.arc[at]=s.branches[b].arc[k];
        }
    }
    if(out.sample_offsets) out.sample_offsets[s.branches.size()]=at;
}

// Arc length of each path node: 0, the interior nodes' arcs, then the branch length.
void copy_path_arcs(const Branch& b,double* out) {
    out[0]=0;
    for(size_t i=0;i<b.interior.size();++i) out[i+1]=b.interior[i].second;
    out[b.path.size()-1]=b.length;
}

void copy_paths(const Skeleton& s,const AfBoneGraphArrays& out) {
    int64_t at=0;
    for(size_t b=0;b<s.branches.size();++b) {
        if(out.path_offsets) out.path_offsets[b]=at;
        if(out.path_arc) copy_path_arcs(s.branches[b],out.path_arc+at);
        for(int v:s.branches[b].path) { if(out.paths) out.paths[at]=v; ++at; }
    }
    if(out.path_offsets) out.path_offsets[s.branches.size()]=at;
}

void copy_keys(const Skeleton& s,const AfBoneGraphArrays& out) {
    for(size_t k=0;k<s.keys.size();++k) {
        if(out.key_nodes) out.key_nodes[k]=s.keys[k].node;
        if(out.key_points) copy_point(s.keys[k].p,out.key_points+3*k);
        if(out.key_degree) out.key_degree[k]=int64_t(s.keys[k].incident.size());
    }
}

void copy_controls(const Skeleton& s,const AfBoneGraphArrays& out) {
    for(size_t c=0;c<s.controls.size();++c) {
        const Control& control=s.controls[c];
        if(out.control_points) copy_point(control.p,out.control_points+3*c);
        if(out.control_kind) out.control_kind[c]=int64_t(control.kind);
        if(out.control_owner) out.control_owner[c]=control.kind==ControlKind::Mid?control.branch:control.key;
    }
}

void copy_branch_controls(const Skeleton& s,const AfBoneGraphArrays& out) {
    int64_t at=0;
    for(size_t b=0;b<s.branches.size();++b) {
        if(out.control_offsets) out.control_offsets[b]=at;
        for(const auto& [arc,id]:s.branches[b].controls) {
            if(out.control_arc) out.control_arc[at]=arc;
            if(out.control_ids) out.control_ids[at]=id;
            ++at;
        }
    }
    if(out.control_offsets) out.control_offsets[s.branches.size()]=at;
}
}

std::shared_ptr<const Skeleton> built_graph(uint64_t handle) {
    auto skeleton=find(handle).skeleton;
    if(!skeleton) throw std::runtime_error("Expected a built bone graph.");
    return skeleton;
}
}

using namespace af::bone_graph;

void af_bone_graph_default_rules(AfBoneGraphRules* output) {
    if(!output) return;
    const Rules r;
    *output={int(r.rank),r.tidy,r.step,r.smooth,r.control_spacing,nullptr,0,nullptr,0,nullptr,0,nullptr,nullptr,0};
}

int af_bone_graph_slide(uint64_t handle,double threshold,const AfBoneGraphRules* input,int64_t control,const double* target,int64_t* replaced,int64_t* nodes,double* t) {
    try {
        if(!target||!replaced||!nodes||!t) throw std::runtime_error("Missing slide arguments.");
        if(control!=int64_t(int(control))) throw std::runtime_error("Graph control out of range.");
        const SlideResult r=slide(*prepared(handle),threshold,rules(input),int(control),{target[0],target[1],target[2]});
        const Slide& s=r.slide;
        *replaced=r.replaced;
        nodes[0]=s.at.a; nodes[1]=s.at.b; nodes[2]=s.home.a; nodes[3]=s.home.b;
        t[0]=s.at.t; t[1]=s.home.t;
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

uint64_t af_bone_graph_prepare(const AfBoneGraphInput* input) {
    try {
        if(!input) throw std::runtime_error("Missing raw graph input.");
        return retain({std::make_shared<const Graph>(prepare(raw(*input),mesh(*input))),nullptr});
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

uint64_t af_bone_graph_mirror(uint64_t handle,const double* plane,int side) {
    try {
        if(!plane) throw std::runtime_error("Missing mirror plane.");
        const Mirror mirror{{plane[0],plane[1],plane[2]},{plane[3],plane[4],plane[5]}};
        return retain({std::make_shared<const Graph>(mirrored(*prepared(handle),mirror,side)),nullptr});
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

int64_t af_bone_graph_twins(uint64_t handle,int64_t* twins) {
    try {
        const auto graph=prepared(handle);
        for(size_t i=0;twins&&i<graph->nodes.size();++i) twins[i]=graph->twin.empty()||!graph->nodes[i].alive?-1:graph->twin[i];
        return int64_t(graph->nodes.size());
    } catch(const std::exception& error) { af::set_error(error.what()); return -1; }
}

int af_bone_graph_control_twins(uint64_t handle,int64_t* twins) {
    try {
        const auto s=built_graph(handle);
        if(!twins) throw std::runtime_error("Missing control twin output.");
        if(s->control_twin.size()!=s->controls.size()) throw std::runtime_error("The graph is not mirrored.");
        std::copy(s->control_twin.begin(),s->control_twin.end(),twins);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_graph_vertex_nodes(uint64_t handle,int64_t* output) {
    try {
        const auto graph=prepared(handle);
        if(!output) throw std::runtime_error("Missing vertex node output.");
        std::copy(graph->vertex_node.begin(),graph->vertex_node.end(),output);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_graph_order(uint64_t handle,const AfBoneGraphRules* input,int64_t* summary,double* scores,int64_t* branches,int64_t capacity) {
    try {
        const Order order=prune_order(*prepared(handle),rules(input));
        const int64_t values[5]{order.start,order.forced,order.max,order.min,int64_t(order.steps.size())};
        if(summary) std::copy(values,values+5,summary);
        for(int64_t i=0;i<std::min<int64_t>(capacity,int64_t(order.steps.size()));++i) {
            if(scores) scores[i]=order.steps[i].score;
            if(branches) branches[i]=order.steps[i].branches;
        }
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

uint64_t af_bone_graph_build(uint64_t handle,double threshold,const AfBoneGraphRules* input) {
    try { return retain({nullptr,std::make_shared<const Skeleton>(build(*prepared(handle),threshold,rules(input)))}); }
    catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

int af_bone_graph_sizes(uint64_t handle,int64_t* sizes) {
    try {
        const auto s=built_graph(handle);
        int64_t samples=0,paths=0,controls=0;
        for(const Branch& b:s->branches) { samples+=int64_t(b.samples.size()); paths+=int64_t(b.path.size()); controls+=int64_t(b.controls.size()); }
        const int64_t values[7]{int64_t(s->branches.size()),int64_t(s->keys.size()),int64_t(s->controls.size()),samples,paths,controls,int64_t(s->vertex_node.size())};
        std::copy(values,values+7,sizes);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

int af_bone_graph_copy(uint64_t handle,const AfBoneGraphArrays* output) {
    try {
        const auto s=built_graph(handle);
        if(!output) throw std::runtime_error("Missing bone graph output.");
        copy_branches(*s,*output); copy_samples(*s,*output); copy_paths(*s,*output);
        copy_keys(*s,*output); copy_controls(*s,*output); copy_branch_controls(*s,*output);
        if(output->vertex_nodes) std::copy(s->vertex_node.begin(),s->vertex_node.end(),output->vertex_nodes);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

uint64_t af_bone_graph_restore(const AfBoneGraphArrays* arrays,const int64_t* sizes,const int64_t* twins,const AfBoneGraphInput* input) {
    try {
        if(!arrays||!input) throw std::runtime_error("Missing saved graph arrays or mesh.");
        return retain({nullptr,std::make_shared<const Skeleton>(restore(*arrays,sizes,twins,mesh(*input)))});
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

void af_bone_graph_release(uint64_t handle) {
    std::lock_guard<std::mutex> lock(registry_mutex);
    registry.erase(handle);
}
