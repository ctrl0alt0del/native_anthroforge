// Meso-skeleton to curve graph: collapse the shortest face edge until no triangle remains,
// keeping each node's correspondence (as CGAL's Curve_skeleton), then the extraction entry point.
// Faces and edges keep stable positions and change only around the contracted vertex; the order
// is that of rebuilding both lists after every contraction (a duplicate keeps the first position,
// and a face the later value), so the graph and its edge order match the prototype exactly.
#include "skeleton_flow.hpp"
#include <stdexcept>
#include <unordered_map>

namespace af {
void check_cancel(uint64_t token);
}

namespace af::skeleton {
namespace {
using Positions=std::vector<std::vector<size_t>>; // Per vertex: list positions that held it.

uint64_t edge_key(int x,int y) { return (uint64_t(uint32_t(std::min(x,y)))<<32)|uint32_t(std::max(x,y)); }

uint64_t face_key(Face f) {
    std::sort(f.begin(),f.end());
    return (uint64_t(f[0])<<42)|(uint64_t(f[1])<<21)|uint64_t(f[2]);
}

bool holds(const Face& f,int v) { return f[0]==v||f[1]==v||f[2]==v; }

class EdgeList { // Unordered pairs in first-insertion order.
public:
    void add(int x,int y) {
        if(!index.emplace(edge_key(x,y),items.size()).second) return;
        items.push_back({std::min(x,y),std::max(x,y)});
        alive.push_back(1);
        for(int v:{x,y}) at(v).push_back(items.size()-1);
    }
    void rename(int gone,int keep) { // Drops the loop and keeps the first of two equal edges.
        for(size_t q:at(gone)) if(alive[q]&&(items[q][0]==gone||items[q][1]==gone)) move(q,gone,keep);
        incident[size_t(gone)].clear();
    }
    std::vector<Edge> edges() const {
        std::vector<Edge> live;
        for(size_t q=0;q<items.size();++q) if(alive[q]) live.push_back(items[q]);
        return live;
    }
private:
    void move(size_t q,int gone,int keep) {
        const int other=items[q][0]==gone?items[q][1]:items[q][0];
        index.erase(edge_key(gone,other));
        if(other==keep) { alive[q]=0; return; }
        const auto [found,inserted]=index.emplace(edge_key(keep,other),q);
        items[q]={std::min(keep,other),std::max(keep,other)};
        at(keep).push_back(q);
        if(inserted) return;
        alive[std::max(found->second,q)]=0;
        found->second=std::min(found->second,q);
    }
    std::vector<size_t>& at(int v) {
        if(size_t(v)>=incident.size()) incident.resize(size_t(v)+1);
        return incident[size_t(v)];
    }
    std::vector<Edge> items;
    std::vector<char> alive;
    std::unordered_map<uint64_t,size_t> index;
    Positions incident;
};

class FaceList { // Triangles in a stable order; equal triangles keep the first position, later value.
public:
    explicit FaceList(size_t vertices):incident(vertices) {
        if(vertices>=(size_t(1)<<21)) throw std::runtime_error("Too many meso-skeleton vertices.");
    }
    void add(const Face& f) {
        items.push_back(f);
        alive.push_back(1);
        merge(items.size()-1);
    }
    void rename(int gone,int keep) {
        for(size_t q:incident[size_t(gone)]) if(alive[q]&&holds(items[q],gone)) move(q,gone,keep);
        incident[size_t(gone)].clear();
    }
    bool empty() const { return count==0; }
    template<class Visit> void each(Visit visit) const {
        for(size_t q=0;q<items.size();++q) if(alive[q]) visit(items[q]);
    }
private:
    void move(size_t q,int gone,int keep) {
        index.erase(face_key(items[q]));
        --count;
        for(int& v:items[q]) if(v==gone) v=keep;
        const Face& f=items[q];
        if(f[0]==f[1]||f[1]==f[2]||f[0]==f[2]) { alive[q]=0; return; }
        merge(q);
    }
    void merge(size_t q) { // Index face q; an equal earlier or later face folds into one entry.
        ++count;
        const auto [found,inserted]=index.emplace(face_key(items[q]),q);
        size_t kept=q;
        if(!inserted) {
            const size_t first=std::min(found->second,q),later=std::max(found->second,q);
            items[first]=items[later];
            alive[later]=0;
            --count;
            kept=found->second=first;
        }
        for(int v:items[kept]) incident[size_t(v)].push_back(kept);
    }
    std::vector<Face> items;
    std::vector<char> alive;
    std::unordered_map<uint64_t,size_t> index;
    Positions incident;
    size_t count=0;
};

struct Meso {
    std::vector<Point> positions;
    std::vector<std::vector<int>> correspondence;
    std::vector<char> alive;
    FaceList faces;
    EdgeList edges;
};

Meso meso(const Flow& flow) {
    std::vector<int> id(flow.alive.size(),-1);
    size_t live=0;
    for(int v=0;v<int(flow.alive.size());++v) if(flow.live(v)) id[size_t(v)]=int(live++);
    Meso m{{},{},std::vector<char>(live,1),FaceList(live),{}};
    for(int v=0;v<int(flow.alive.size());++v) if(flow.live(v)) {
        m.positions.push_back(flow.position(v));
        m.correspondence.push_back(flow.correspondence[size_t(v)]);
    }
    for(size_t f=0;f<flow.faces.size();++f) if(!flow.removed(int(f))) {
        const Face& g=flow.faces[f];
        m.faces.add({id[size_t(g[0])],id[size_t(g[1])],id[size_t(g[2])]});
    }
    m.faces.each([&](const Face& f) { for(int k=0;k<3;++k) m.edges.add(f[k],f[(k+1)%3]); });
    return m;
}

// The first shortest edge in face order, as listing the face edges by first appearance gives it.
Edge shortest_face_edge(const Meso& m) {
    Edge best{-1,-1};
    double best_length=INFINITY;
    m.faces.each([&](const Face& f) {
        for(int k=0;k<3;++k) {
            const int a=f[k],b=f[(k+1)%3];
            const double l=length(sub(m.positions[size_t(a)],m.positions[size_t(b)]));
            if(l<best_length) { best_length=l; best={std::min(a,b),std::max(a,b)}; }
        }
    });
    return best;
}

void contract_edge(Meso& m,const Edge& e) {
    const int keep=e[0],gone=e[1];
    m.positions[size_t(keep)]=mul(add(m.positions[size_t(keep)],m.positions[size_t(gone)]),0.5);
    auto& kept=m.correspondence[size_t(keep)];
    kept.insert(kept.end(),m.correspondence[size_t(gone)].begin(),m.correspondence[size_t(gone)].end());
    m.correspondence[size_t(gone)].clear();
    m.alive[size_t(gone)]=0;
    m.faces.rename(gone,keep);
    m.edges.rename(gone,keep);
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
