// Raw graph preparation, node merging and chain decomposition for the graph stage.
#include "bone_graph.hpp"
#include "skeleton_math.hpp"
#include <stdexcept>

namespace af::bone_graph {
using skeleton::add;
using skeleton::at;
using skeleton::cross;
using skeleton::mul;
using skeleton::sub;

void Graph::merge(int keep,int gone) {
    nodes[keep].corr.insert(nodes[keep].corr.end(),nodes[gone].corr.begin(),nodes[gone].corr.end());
    nodes[gone].corr.clear();
    nodes[gone].alive=false;
    for(int w:adjacency[gone]) {
        adjacency[w].erase(gone);
        if(w!=keep) { adjacency[w].add(keep); adjacency[keep].add(w); }
    }
    adjacency[gone].clear();
}

double Graph::length(int a,int b) const { return skeleton::length(sub(nodes[a].p,nodes[b].p)); }

double Graph::length(const Path& path) const {
    double total=0;
    for(size_t i=1;i<path.size();++i) total+=length(path[i-1],path[i]);
    return total;
}

namespace {
class ChainWalk { // Chains between key nodes (degree other than two), then pure cycles.
public:
    explicit ChainWalk(const Graph& g):g(g) {}
    std::vector<Path> run() {
        std::vector<int> keys=key_nodes();
        key_set.insert(keys.begin(),keys.end());
        for(int s:keys) for(int w:g.adjacency[s]) if(!seen.count(key(s,w))) out.push_back(walk(s,w));
        for(int v=0;v<int(g.nodes.size());++v) if(unvisited_cycle(v)) {
            const int start=cycle_start(v);
            key_set.insert(start);
            out.push_back(walk(start,g.adjacency[start].front()));
        }
        std::vector<Path> result;
        for(Path& c:out) if(c.size()>=2) result.push_back(std::move(c));
        return result;
    }
private:
    static uint64_t key(int a,int b) {
        return (uint64_t(uint32_t(std::min(a,b)))<<32)|uint32_t(std::max(a,b));
    }
    std::vector<int> key_nodes() const {
        std::vector<int> keys;
        for(int v=0;v<int(g.nodes.size());++v) if(g.nodes[v].alive&&g.degree(v)!=2) keys.push_back(v);
        for(int v=0;keys.empty()&&v<int(g.nodes.size());++v) if(g.nodes[v].alive) keys.push_back(cycle_start(v));
        return keys;
    }
    // A pure cycle starts at v, or on a mirrored graph at its first midline node, so that its key
    // is its own twin.
    int cycle_start(int v) const {
        if(g.twin.empty()) return v;
        int prev=-1,cur=v;
        do {
            if(g.twin[size_t(cur)]==cur) return cur;
            const int next=g.adjacency[size_t(cur)].front()!=prev?g.adjacency[size_t(cur)].front():*std::next(g.adjacency[size_t(cur)].begin());
            prev=cur;
            cur=next;
        } while(cur!=v&&g.degree(cur)==2);
        return v;
    }
    bool unvisited_cycle(int v) const {
        if(!g.nodes[v].alive||g.degree(v)!=2) return false;
        for(int w:g.adjacency[v]) if(seen.count(key(v,w))) return false;
        return true;
    }
    int next(int cur,int prev) const {
        for(int w:g.adjacency[cur]) if(w!=prev&&!seen.count(key(cur,w))) return w;
        for(int w:g.adjacency[cur]) if(w!=prev) return w;
        return -1;
    }
    Path walk(int s,int first) {
        Path path{s};
        int prev=s,cur=first;
        seen.insert(key(s,first));
        while(!key_set.count(cur)) {
            path.push_back(cur);
            const int n=next(cur,prev);
            if(n<0) break;
            seen.insert(key(cur,n));
            prev=cur;
            cur=n;
        }
        path.push_back(cur);
        return path;
    }
    const Graph& g;
    std::unordered_set<uint64_t> seen;
    std::unordered_set<int> key_set;
    std::vector<Path> out;
};

Graph raw_graph(const skeleton::RawGraph& raw,const skeleton::Mesh& mesh) {
    Graph g;
    g.diagonal=skeleton::diagonal(mesh.vertices);
    g.vertex_count=int(mesh.vertices.size()/3);
    for(size_t i=0;i<raw.nodes.size();++i) g.nodes.push_back({raw.nodes[i],raw.correspondence[i],true,0});
    g.adjacency.resize(raw.nodes.size());
    for(const auto& e:raw.edges) {
        if(e[0]<0||e[1]<0||e[0]>=int(raw.nodes.size())||e[1]>=int(raw.nodes.size())) throw std::runtime_error("Graph edge outside the node range.");
        if(e[0]!=e[1]) { g.adjacency[e[0]].add(e[1]); g.adjacency[e[1]].add(e[0]); }
    }
    return g;
}

bool merge_tiny(Graph& g,double tiny) { // Contract edges and triangles left by the collapse.
    bool merged=false;
    for(int a=0;a<int(g.nodes.size());++a) {
        if(!g.nodes[a].alive) continue;
        for(int b:g.adjacency[a]) if(g.length(a,b)<tiny) {
            g.nodes[a].p=mul(add(g.nodes[a].p,g.nodes[b].p),0.5);
            g.merge(a,b);
            merged=true;
            break;
        }
    }
    return merged;
}

void vertex_areas(Graph& g,const skeleton::Mesh& mesh) {
    g.vertex_area=vertex_area(mesh);
    for(double value:*g.vertex_area) g.total_area+=value;
}

void thickness(Graph& g,const skeleton::Mesh& mesh) {
    g.vertex_node.assign(g.vertex_count,-1);
    for(int i=0;i<int(g.nodes.size());++i) {
        Node& n=g.nodes[i];
        if(!n.alive) continue;
        double total=0;
        for(int c:n.corr) {
            if(c<0||c>=g.vertex_count) throw std::runtime_error("Graph correspondence outside the vertex range.");
            total+=skeleton::length(sub(at(mesh.vertices,c),n.p));
            g.vertex_node[c]=i;
        }
        n.r=n.corr.empty()?0:total/double(n.corr.size());
    }
    for(Node& n:g.nodes) if(n.alive&&n.r==0) n.r=g.diagonal*0.02;
}
}

std::vector<Path> Graph::chains() const { return ChainWalk(*this).run(); }

std::shared_ptr<const std::vector<double>> vertex_area(const skeleton::Mesh& mesh) {
    auto area=std::make_shared<std::vector<double>>(mesh.vertices.size()/3,0.0);
    for(size_t t=0;t<mesh.triangles.size();t+=3) {
        const int* f=&mesh.triangles[t];
        const skeleton::Point a=at(mesh.vertices,f[0]);
        const double ar=skeleton::length(cross(sub(at(mesh.vertices,f[1]),a),sub(at(mesh.vertices,f[2]),a)))/6;
        for(int k=0;k<3;++k) (*area)[size_t(f[k])]+=ar;
    }
    return area;
}

Graph prepare(const skeleton::RawGraph& raw,const skeleton::Mesh& mesh) {
    if(raw.correspondence.size()!=raw.nodes.size()) throw std::runtime_error("Every graph node needs a correspondence list.");
    Graph g=raw_graph(raw,mesh);
    const double tiny=g.diagonal*0.012*0.5;
    while(merge_tiny(g,tiny)) {}
    vertex_areas(g,mesh);
    thickness(g,mesh);
    return g;
}
}
