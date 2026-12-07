// Meso-skeleton to curve graph: collapse the shortest face edge until no triangle remains,
// keeping each node's correspondence (as CGAL's Curve_skeleton), then the extraction entry point.
#include "skeleton_flow.hpp"
#include <map>
#include <unordered_map>

namespace af {
void check_cancel(uint64_t token);
}

namespace af::skeleton {
namespace {
class EdgeList { // Unordered pairs in first-insertion order.
public:
    void add(int x,int y) {
        const Edge e{std::min(x,y),std::max(x,y)};
        if(index.emplace((uint64_t(e[0])<<32)|uint32_t(e[1]),items.size()).second) items.push_back(e);
    }
    const std::vector<Edge>& edges() const { return items; }
private:
    std::vector<Edge> items;
    std::unordered_map<uint64_t,size_t> index;
};

struct Meso {
    std::vector<Point> positions;
    std::vector<std::vector<int>> correspondence;
    std::vector<char> alive;
    std::vector<Face> faces;
    EdgeList edges;
};

Meso meso(const Flow& flow) {
    Meso m;
    std::vector<int> id(flow.alive.size(),-1);
    for(int v=0;v<int(flow.alive.size());++v) {
        if(!flow.live(v)) continue;
        id[v]=int(m.positions.size());
        m.positions.push_back(flow.position(v));
        m.correspondence.push_back(flow.correspondence[v]);
    }
    m.alive.assign(m.positions.size(),1);
    for(size_t f=0;f<flow.faces.size();++f)
        if(!flow.removed(int(f))) m.faces.push_back({id[flow.faces[f][0]],id[flow.faces[f][1]],id[flow.faces[f][2]]});
    for(const Face& f:m.faces) for(int k=0;k<3;++k) m.edges.add(f[k],f[(k+1)%3]);
    return m;
}

Edge shortest_face_edge(const Meso& m) {
    EdgeList in_face;
    for(const Face& f:m.faces) for(int k=0;k<3;++k) in_face.add(f[k],f[(k+1)%3]);
    Edge best{-1,-1};
    double best_length=INFINITY;
    for(const Edge& e:in_face.edges()) {
        const double l=length(sub(m.positions[e[0]],m.positions[e[1]]));
        if(l<best_length) { best_length=l; best=e; }
    }
    return best;
}

void remap_faces(Meso& m,int keep,int gone) {
    std::vector<Face> result;
    std::map<Face,size_t> seen; // Later duplicates replace the value but keep the first position.
    for(Face g:m.faces) {
        for(int& v:g) if(v==gone) v=keep;
        if(g[0]==g[1]||g[1]==g[2]||g[0]==g[2]) continue;
        Face key=g;
        std::sort(key.begin(),key.end());
        const auto [found,inserted]=seen.emplace(key,result.size());
        if(inserted) result.push_back(g); else result[found->second]=g;
    }
    m.faces=std::move(result);
}

void contract_edge(Meso& m,const Edge& e) {
    const int keep=e[0],gone=e[1];
    m.positions[keep]=mul(add(m.positions[keep],m.positions[gone]),0.5);
    m.correspondence[keep].insert(m.correspondence[keep].end(),m.correspondence[gone].begin(),m.correspondence[gone].end());
    m.correspondence[gone].clear();
    m.alive[gone]=0;
    remap_faces(m,keep,gone);
    EdgeList next;
    for(Edge old:m.edges.edges()) {
        for(int& v:old) if(v==gone) v=keep;
        if(old[0]!=old[1]) next.add(old[0],old[1]);
    }
    m.edges=std::move(next);
}

RawGraph curve_graph(Meso& m) {
    RawGraph graph;
    std::vector<int> id(m.positions.size(),-1);
    for(size_t i=0;i<m.positions.size();++i) {
        if(!m.alive[i]) continue;
        id[i]=int(graph.nodes.size());
        graph.nodes.push_back(m.positions[i]);
        graph.correspondence.push_back(std::move(m.correspondence[i]));
    }
    for(const Edge& e:m.edges.edges()) graph.edges.push_back({id[e[0]],id[e[1]]});
    return graph;
}
}

RawGraph extract(const Mesh& mesh,const Settings& settings,uint64_t cancel) {
    validate(mesh);
    Flow flow(mesh,medial_poles(mesh),settings);
    while(!flow.done) { check_cancel(cancel); flow.step(); }
    Meso m=meso(flow);
    while(!m.faces.empty()) { check_cancel(cancel); contract_edge(m,shortest_face_edge(m)); }
    RawGraph graph=curve_graph(m);
    graph.iterations=flow.iteration;
    graph.area_ratio=flow.area_ratio;
    return graph;
}
}
