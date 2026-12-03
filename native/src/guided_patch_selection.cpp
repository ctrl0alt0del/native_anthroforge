#include "guided_patch.hpp"
#include <deque>

namespace af::guided {
using Incidence=std::map<Edge,std::vector<int>>;

static Incidence adjacency(const Patch& patch) {
    Incidence result;
    for(int i=0;i<int(patch.cells.size());++i) {
        const auto& tri=patch.cells[i];
        for(int j=0;j<3;++j) result[edge(tri[j],tri[(j+1)%3])].push_back(i);
    }
    return result;
}

static int seed(const Patch& patch,int face,const V3& witness) {
    for(int i=0;i<int(patch.cells.size());++i) {
        if(patch.parents[i]!=face) continue;
        const auto& t=patch.cells[i];
        const auto w=barycentric(witness,patch.points[t[0]],patch.points[t[1]],patch.points[t[2]]);
        if(!w.allFinite()||w.minCoeff() < -1.e-9) continue;
        for(int j=0;j<3;++j) if(w[j]<1.e-9 && patch.barrier.count(edge(t[(j+1)%3],t[(j+2)%3])))
            throw std::runtime_error("Choose a patch interior away from its boundary.");
        return i;
    }
    throw std::runtime_error("Patch interior is outside its recorded guide face.");
}

static std::set<int> region(const Patch& patch,const Incidence& edges,int start,uint64_t cancel) {
    std::deque<int> queue{start};
    std::set<int> found{start};
    while(!queue.empty()) {
        check_cancel(cancel);
        const auto& tri=patch.cells[queue.front()];
        queue.pop_front();
        for(int j=0;j<3;++j) {
            const auto e=edge(tri[j],tri[(j+1)%3]);
            if(patch.barrier.count(e)) continue;
            for(int cell:edges.at(e)) if(found.insert(cell).second) queue.push_back(cell);
        }
    }
    return found;
}

static void check_boundary(const Patch& patch,const Incidence& edges,const std::set<int>& selected) {
    for(auto cut:patch.barrier) {
        auto it=edges.find(cut);
        if(it==edges.end()) throw std::runtime_error("Boundary does not preserve a traced edge.");
        int count=0;
        for(int cell:it->second) count+=int(selected.count(cell));
        if(count!=1) throw std::runtime_error("Boundary does not enclose the chosen connected interior.");
    }
}

struct Output {
    Points points;
    Faces faces;
    std::map<int,int> ids;
    TriangleMaterial material;
};

static void append(const Patch& patch,Output& out,int cell) {
    std::vector<int64_t> face;
    const int parent=patch.parents[cell];
    out.material.origins.push_back(parent);
    for(int id:patch.cells[cell]) {
        auto [it,inserted]=out.ids.emplace(id,int(out.points.size()));
        if(inserted) out.points.push_back(patch.points[id]);
        face.push_back(it->second);
        const auto w=patch.weights(parent,patch.points[id]);
        out.material.coordinates.insert(out.material.coordinates.end(),w.data(),w.data()+3);
    }
    out.faces.push_back(std::move(face));
}

std::shared_ptr<Mesh> Patch::selected(int face,const V3& witness,uint64_t cancel) const {
    const auto edges=adjacency(*this);
    const auto found=region(*this,edges,seed(*this,face,witness),cancel);
    check_boundary(*this,edges,found);
    Output out;
    out.material.source_count=guide.triangles.rows();
    for(int cell:found) append(*this,out,cell);
    auto result=make_mesh(out.points,out.faces,cancel);
    validate_triangle_material(out.material,result->triangles.rows());
    result->triangle_material=std::move(out.material);
    return result;
}
}
