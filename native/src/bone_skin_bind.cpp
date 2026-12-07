// Binding surface points to the built skeleton: anchor projection and graph-geodesic weights.
#include "bone_skin.hpp"
#include "skeleton_math.hpp"
#include <cmath>
#include <stdexcept>

namespace af::bone_skin {
using bone_graph::Branch;
using bone_graph::Skeleton;
using skeleton::add;
using skeleton::dot;
using skeleton::mul;
using skeleton::sub;

namespace {
struct Projection { int branch=-1; double arc=0,distance=INFINITY; };

Projection project(const Branch& b,int id,const Point& x) {
    Projection best{id,0,INFINITY};
    for(size_t k=0;k+1<b.samples.size();++k) {
        const Point a=b.samples[k],e=sub(b.samples[k+1],a);
        const double ll=dot(e,e);
        const double u=ll>0?std::min(1.0,std::max(0.0,dot(sub(x,a),e)/ll)):0;
        const double d=skeleton::length(sub(x,add(a,mul(e,u))));
        if(d<best.distance) best={id,b.arc[k]+u*(b.arc[k+1]-b.arc[k]),d};
    }
    return best;
}

std::vector<int> candidates(const Skeleton& s,int node) {
    const auto home=s.node_home.find(node);
    std::vector<int> ids;
    if(home!=s.node_home.end()&&home->second[0]==0) ids.push_back(home->second[1]);
    else if(home!=s.node_home.end()) for(const auto& entry:s.keys[home->second[1]].incident) ids.push_back(entry[0]);
    else for(int b=0;b<int(s.branches.size());++b) ids.push_back(b);
    return ids;
}

Projection anchor(const Skeleton& s,const Point& x,int node) {
    Projection best;
    for(int id:candidates(s,node)) {
        const Projection p=project(s.branches[id],id,x);
        if(best.branch<0||p.distance<best.distance) best=p;
    }
    return best;
}

class Spread { // Gaussian weights of graph distance from the anchor, insertion-ordered.
public:
    Spread(const Skeleton& s,const std::vector<int>& first,double sigma):s(s),first(first),sigma(sigma),cut(3*sigma) {}
    void visit(int id,double from,double distance,int from_end) {
        const Branch& b=s.branches[id];
        for(size_t k=0;k<b.samples.size();++k) {
            const double d=distance+std::fabs(b.arc[k]-from);
            if(d<cut) keep(first[id]+int(k),std::exp(-d*d/(2*sigma*sigma)));
        }
        for(int end=0;end<2;++end) {
            if(end==from_end) continue;
            const double reach=distance+(end==0?from:b.length-from);
            if(reach<cut) cross(id,end,reach);
        }
    }
    std::vector<std::pair<int,double>> weights;
private:
    void keep(int sample,double weight) {
        const auto [found,inserted]=index.emplace(sample,weights.size());
        if(inserted) weights.push_back({sample,weight});
        else weights[found->second].second=std::max(weights[found->second].second,weight);
    }
    void cross(int id,int end,double reach) {
        const int key=end==0?s.branches[id].a:s.branches[id].z;
        for(const auto& entry:s.keys[key].incident) {
            if(entry[0]==id&&entry[1]==end) continue;
            visit(entry[0],entry[1]==0?0:s.branches[entry[0]].length,reach,entry[1]);
        }
    }
    const Skeleton& s;
    const std::vector<int>& first;
    double sigma,cut;
    std::unordered_map<int,size_t> index;
};

std::vector<int> first_samples(const Skeleton& s) {
    std::vector<int> first;
    int total=0;
    for(const Branch& b:s.branches) { first.push_back(total); total+=int(b.samples.size()); }
    return first;
}

void append(Binding& binding,const Projection& p,const std::vector<std::pair<int,double>>& weights) {
    binding.anchor_branch.push_back(p.branch);
    binding.anchor_arc.push_back(p.arc);
    double sum=0;
    for(const auto& entry:weights) sum+=entry.second;
    for(const auto& entry:weights) { binding.samples.push_back(entry.first); binding.weights.push_back(entry.second/sum); }
    binding.offsets.push_back(int(binding.samples.size()));
}

Binding weights(const Skeleton& s,const std::vector<double>& points,const std::vector<int>& source,double blend) {
    const std::vector<int> first=first_samples(s);
    Binding binding;
    binding.offsets.push_back(0);
    for(size_t i=0;i<source.size();++i) {
        const Point x=skeleton::at(points,int(i));
        const int node=source[i]>=0&&source[i]<int(s.vertex_node.size())?s.vertex_node[source[i]]:-1;
        const Projection p=anchor(s,x,node);
        Spread spread(s,first,blend*s.diagonal);
        spread.visit(p.branch,p.arc,0,-1);
        append(binding,p,spread.weights);
    }
    return binding;
}
}

Binding bind(const Skeleton& s,const std::vector<double>& points,const std::vector<int>& source,double blend) {
    if(s.branches.empty()) throw std::runtime_error("The graph has no branch to bind to.");
    if(points.size()!=3*source.size()||!(blend>0)) throw std::runtime_error("Invalid skinning input.");
    Binding binding=weights(s,points,source,blend);
    cross_sections(s,points,binding);
    return binding;
}
}
