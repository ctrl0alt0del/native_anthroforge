// C interface for bone mesh preparation on af_mesh handles.
#include "anthroforge/bone_mesh.h"
#include "blender_mesh.hpp"
#include "bone_mesh_handles.hpp"

namespace af::bone_mesh {
Soup soup(const Mesh& mesh) {
    Soup out;
    for(Eigen::Index v=0;v<mesh.vertices.rows();++v) out.vertices.push_back({mesh.vertices(v,0),mesh.vertices(v,1),mesh.vertices(v,2)});
    for(Eigen::Index t=0;t<mesh.triangles.rows();++t) out.triangles.push_back({mesh.triangles(t,0),mesh.triangles(t,1),mesh.triangles(t,2)});
    return out;
}

std::shared_ptr<Mesh> mesh_of(const Soup& soup) {
    if(soup.triangles.empty()) throw std::runtime_error("The bone mesh has no triangles left.");
    auto mesh=std::make_shared<Mesh>();
    mesh->vertices.resize(Eigen::Index(soup.vertices.size()),3);
    for(size_t v=0;v<soup.vertices.size();++v) for(int k=0;k<3;++k) mesh->vertices(Eigen::Index(v),k)=soup.vertices[v][size_t(k)];
    Faces faces;
    for(const Triangle& t:soup.triangles) faces.push_back({t[0],t[1],t[2]});
    prepare_mesh(*mesh,faces);
    return mesh;
}

uint64_t create(const Soup& soup) { return retain(mesh_of(soup)); }

void write(const Check& c,const Changes& d,AfBoneMeshReport* report) {
    if(!report) return;
    *report={c.pieces,c.boundary_edges,c.nonmanifold_edges,c.nonmanifold_vertices,c.orientation_conflicts,c.degenerate,
        c.volume,c.area,c.diagonal,c.closed_manifold?1:0,
        d.welded,d.degenerate,d.duplicates,d.unreferenced,d.flipped,d.holes_filled,d.holes_left,d.largest_hole};
}

namespace {
// The corner nearest point of the surface triangle nearest point.
int64_t nearest_vertex(const Mesh& mesh,const V3& point) {
    int triangle=-1;
    Eigen::RowVector3d hit;
    mesh.tree.squared_distance(mesh.vertices,mesh.triangles,point.transpose(),triangle,hit);
    int64_t best=mesh.triangles(triangle,0);
    for(int k=1;k<3;++k) {
        const int v=mesh.triangles(triangle,k);
        if((mesh.vertices.row(v).transpose()-point).squaredNorm()<(mesh.vertices.row(best).transpose()-point).squaredNorm()) best=v;
    }
    return best;
}

Soup soup(uint64_t handle) { return bone_mesh::soup(*af::mesh(handle)); }

uint64_t finish(const Soup& result,const Changes& changes,AfBoneMeshReport* report) {
    write(check(result),changes,report);
    return create(result);
}

std::vector<int> triangle_labels(const Mesh& mesh,const int64_t* labels,int64_t faces) {
    if(!labels||faces!=int64_t(mesh.offsets.size())-1) throw std::runtime_error("One label per mesh face is required.");
    std::vector<int> result;
    result.reserve(mesh.polygons.size());
    for(const int64_t face:mesh.polygons) result.push_back(int(labels[face]));
    return result;
}

RepairSettings settings(const AfBoneMeshRepair* input) {
    if(!input) return {};
    if(!(input->weld>0)||!(input->hole>=0)) throw std::runtime_error("Invalid mesh repair settings.");
    return {input->weld,input->hole};
}
}
}

using namespace af::bone_mesh;

void af_bone_mesh_default_repair(AfBoneMeshRepair* output) {
    if(!output) return;
    const RepairSettings defaults;
    *output={defaults.weld,defaults.hole};
}

int af_bone_mesh_check(uint64_t mesh,AfBoneMeshReport* report) {
    try {
        if(!report) throw std::runtime_error("Missing mesh report.");
        write(check(soup(mesh)),{},report);
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}

uint64_t af_bone_mesh_weld(uint64_t mesh,double distance,AfBoneMeshReport* report) {
    try {
        if(!(distance>0)) throw std::runtime_error("The weld distance must be positive.");
        const Soup input=soup(mesh);
        Changes changes;
        return finish(weld(input,distance*diagonal(input),changes),changes,report);
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

int64_t af_bone_mesh_pieces(uint64_t mesh,int64_t* labels) {
    try {
        int count=0;
        const std::vector<int> result=pieces(soup(mesh),count);
        if(labels) std::copy(result.begin(),result.end(),labels);
        return count;
    } catch(const std::exception& error) { af::set_error(error.what()); return -1; }
}

uint64_t af_bone_mesh_piece(uint64_t mesh,int64_t piece) {
    try {
        const Soup input=soup(mesh);
        int count=0;
        const std::vector<int> labels=pieces(input,count);
        if(piece<0||piece>=count) throw std::runtime_error("Mesh piece out of range.");
        return create(select(input,labels,int(piece)));
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

uint64_t af_bone_mesh_faces(uint64_t handle,const int64_t* labels,int64_t faces,int64_t label) {
    try {
        const auto mesh=af::mesh(handle);
        const Soup result=select(soup(*mesh),triangle_labels(*mesh,labels,faces),int(label));
        return create(result);
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

uint64_t af_bone_mesh_repair(uint64_t mesh,const AfBoneMeshRepair* input,AfBoneMeshReport* report) {
    try {
        Changes changes;
        const Soup result=repair(soup(mesh),settings(input),changes);
        return finish(result,changes,report);
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

uint64_t af_bone_mesh_reduce(uint64_t handle,int64_t target,AfBoneMeshReport* report,uint64_t cancel) {
    try {
        if(target<4) throw std::runtime_error("The face target must be at least 4.");
        const auto mesh=af::mesh(handle);
        const auto reduced=target>=mesh->triangles.rows()?mesh:af::blender_mesh::decimate(*mesh,int(target),cancel);
        write(check(soup(*reduced)),{},report);
        return af::retain(reduced);
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

uint64_t af_bone_mesh_surface(uint64_t handle,int64_t faces,int smooth,AfBoneMeshReport* report,uint64_t cancel) {
    try {
        if(faces<4||smooth<0) throw std::runtime_error("The surface needs at least 4 faces and no negative smoothing.");
        const auto smoothed=mesh_of(taubin(soup(handle),smooth));
        const auto reduced=faces>=smoothed->triangles.rows()?smoothed:af::blender_mesh::decimate(*smoothed,int(faces),cancel);
        write(check(af::bone_mesh::soup(*reduced)),{},report);
        return af::retain(reduced);
    } catch(const std::exception& error) { af::set_error(error.what()); return 0; }
}

int af_bone_mesh_nearest_vertices(uint64_t handle,const double* points,int64_t count,int64_t* output) {
    try {
        const auto mesh=af::mesh(handle);
        if(count<0||(count&&(!points||!output))||mesh->triangles.rows()==0) throw std::runtime_error("Invalid nearest vertex query.");
        for(int64_t i=0;i<count;++i) output[i]=nearest_vertex(*mesh,af::V3(points[3*i],points[3*i+1],points[3*i+2]));
        return 0;
    } catch(const std::exception& error) { af::set_error(error.what()); return 1; }
}
