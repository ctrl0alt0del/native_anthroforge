#include "guided_patch.hpp"
#include "anthroforge/path.h"
#include <cdt/CDT.h>

namespace af::guided {
Patch::Patch(const Mesh& source):guide(source) {
    for(const auto& row:guide.vertices.rowwise()) points.emplace_back(row);
    for(int f=0;f<guide.triangles.rows();++f)
        for(int i=0;i<3;++i) borders[edge(guide.triangles(f,i),guide.triangles(f,(i+1)%3))].push_back(f);
}

V3 Patch::weights(int face,const V3& p) const {
    if(face<0||face>=guide.triangles.rows()) throw std::runtime_error("Invalid guide trace face.");
    const auto f=guide.triangles.row(face);
    return barycentric(p,points[f[0]],points[f[1]],points[f[2]]);
}

static int add_point(Patch& patch,int face,const V3& p) {
    const V3 w=patch.weights(face,p);
    if(!w.allFinite()||w.minCoeff() < -1e-8) throw std::runtime_error("Boundary lies outside its guide face.");
    const auto tri=patch.guide.triangles.row(face);
    for(int j=0;j<3;++j) if(w[j]>1.-1e-10) return tri[j];
    const int id=int(patch.points.size());
    patch.points.push_back(p);
    patch.cuts[face].extra.insert(id);
    for(int j=0;j<3;++j) if(std::abs(w[j])<1e-10)
        for(int f:patch.borders.at(edge(tri[(j+1)%3],tri[(j+2)%3]))) patch.cuts[f].extra.insert(id);
    return id;
}

void Patch::boundary(const double* xyz,const int* faces,int count) {
    std::vector<int> ids;
    for(int i=0;i<count;++i) ids.push_back(add_point(*this,faces[i],V3(xyz+3*i)));
    if(std::set<int>(ids.begin(),ids.end()).size()!=ids.size()) throw std::runtime_error("Boundary revisits a guide vertex.");
    for(int i=0;i<count;++i) {
        const auto segment=edge(ids[i],ids[(i+1)%count]);
        if(!barrier.insert(segment).second) throw std::runtime_error("Boundary repeats a segment.");
        auto& cell=cuts[faces[i]];
        cell.extra.insert(segment.first);
        cell.extra.insert(segment.second);
        cell.cuts.push_back(segment);
    }
}

void Patch::add_cell(Triangle tri,int parent) {
    cells.push_back(tri);
    parents.push_back(parent);
}

static CDT::V2d<double> local_point(const Patch& patch,int face,int id) {
    auto w=patch.weights(face,patch.points[id]);
    for(int i=0;i<3;++i) if(std::abs(w[i])<1e-10) w[i]=0;
    w/=w.sum();
    if(w[0]==0) {
        // An exactly representable complementary pair keeps the parent border collinear in CDT predicates.
        const auto x=std::ldexp(std::round(std::ldexp(w[1],44)),-44);
        return CDT::V2d<double>(x,1-x);
    }
    return CDT::V2d<double>(w[1],w[2]);
}

static std::vector<int> local_ids(const Patch& patch,int face,const CutFace& cuts) {
    std::vector<int> ids(cuts.extra.begin(),cuts.extra.end());
    for(int i=0;i<3;++i) ids.push_back(patch.guide.triangles(face,i));
    std::sort(ids.begin(),ids.end());
    ids.erase(std::unique(ids.begin(),ids.end()),ids.end());
    return ids;
}

static std::vector<CDT::Edge> local_edges(const std::vector<int>& ids,const CutFace& cuts) {
    std::map<int,CDT::VertInd> index;
    for(size_t i=0;i<ids.size();++i) index.emplace(ids[i],CDT::VertInd(i));
    std::vector<CDT::Edge> edges;
    for(auto [a,b]:cuts.cuts) edges.emplace_back(index.at(a),index.at(b));
    return edges;
}

void triangulate(Patch& patch,int face,const CutFace& cuts) {
    const auto ids=local_ids(patch,face,cuts);
    std::vector<CDT::V2d<double>> vertices;
    for(int id:ids) vertices.push_back(local_point(patch,face,id));
    CDT::Triangulation<double> solver;
    solver.insertVertices(vertices);
    const auto edges=local_edges(ids,cuts);
    try { solver.insertEdges(edges); }
    catch(const CDT::IntersectingConstraintsError&) {
        throw std::runtime_error("Guided boundary crosses itself or another boundary on SCP face "+std::to_string(face)+". Edit the crossing landmarks.");
    }
    solver.eraseSuperTriangle();
    for(const auto& t:solver.triangles) patch.add_cell({ids[t.vertices[0]],ids[t.vertices[1]],ids[t.vertices[2]]},face);
}

void Patch::split(uint64_t cancel) {
    for(int f=0;f<guide.triangles.rows();++f) {
        check_cancel(cancel);
        auto it=cuts.find(f);
        if(it!=cuts.end()) triangulate(*this,f,it->second);
        else add_cell({guide.triangles(f,0),guide.triangles(f,1),guide.triangles(f,2)},f);
    }
}
}

uint64_t af_guided_patch(uint64_t handle,const double* xyz,const int* faces,const int* offsets,int loops,
                         int witness_face,const double* witness,uint64_t cancel) {
    try {
        if(!xyz||!faces||!offsets||!witness||loops<1||offsets[0]!=0) throw std::runtime_error("Missing guided patch boundary.");
        const auto guide=af::mesh(handle);
        af::guided::Patch patch(*guide);
        for(int i=0;i<loops;++i) {
            const int n=offsets[i+1]-offsets[i];
            if(n<3) throw std::runtime_error("Guided patch boundary needs a closed loop.");
            patch.boundary(xyz+3*offsets[i],faces+offsets[i],n);
        }
        patch.split(cancel);
        return af::retain(patch.selected(witness_face,af::V3(witness),cancel));
    } catch(const std::exception& e) { af::set_error(e.what()); return 0; }
}
