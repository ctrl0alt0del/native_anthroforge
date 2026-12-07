// Mirror half of a bone mesh: cut with the Blender bisect, snap the cut rim exactly onto the
// plane, append the reflection with flipped winding and weld the two rims together.
#include "blender_mesh.hpp"
#include "bone_mesh_handles.hpp"
#include "bone_mirror.hpp"
#include <set>

namespace af::bone_mirror {
namespace {
using bone_mesh::Soup;

// The source side only; the bisect keeps the side opposite its normal.
Soup cut(const Mesh& mesh,const Plane& plane,int side,uint64_t cancel) {
    if(side!=1&&side!=-1) throw std::runtime_error("The mirror source side must be +1 or -1.");
    const V3 away=side>0?V3(-plane.normal):plane.normal;
    return bone_mesh::soup(*blender_mesh::half(mesh,plane.point,away,cancel));
}

std::set<int> rim(const Soup& soup) {
    std::set<int> result;
    for(const auto& [edge,use]:bone_mesh::edge_uses(soup)) {
        if(use.faces!=1) continue;
        result.insert(edge.first);
        result.insert(edge.second);
    }
    return result;
}

// Rim vertices near the plane move exactly onto it, so they meet their reflections.
void snap_rim(Soup& soup,const Plane& plane,double tolerance) {
    for(const int v:rim(soup)) {
        V3 point(soup.vertices[size_t(v)][0],soup.vertices[size_t(v)][1],soup.vertices[size_t(v)][2]);
        const double height=plane.normal.dot(point-plane.point);
        if(std::abs(height)>tolerance) continue;
        point-=height*plane.normal;
        soup.vertices[size_t(v)]={point[0],point[1],point[2]};
    }
}

void append_reflection(Soup& soup,const Plane& plane) {
    const int offset=int(soup.vertices.size());
    const size_t triangles=soup.triangles.size();
    for(size_t v=0;v<size_t(offset);++v) {
        const V3 point=reflect(plane,V3(soup.vertices[v][0],soup.vertices[v][1],soup.vertices[v][2]));
        soup.vertices.push_back({point[0],point[1],point[2]});
    }
    for(size_t t=0;t<triangles;++t) {
        const auto& f=soup.triangles[t];
        soup.triangles.push_back({f[0]+offset,f[2]+offset,f[1]+offset});
    }
}
}

Soup mirror_half(const Mesh& mesh,const Plane& plane,int side,bone_mesh::Changes& changes,uint64_t cancel) {
    Soup half=cut(mesh,plane,side,cancel);
    const double extent=bone_mesh::diagonal(half);
    snap_rim(half,plane,1e-6*extent);
    append_reflection(half,plane);
    const Soup welded=bone_mesh::weld(half,1e-9*extent,changes);
    return bone_mesh::drop_unreferenced(bone_mesh::drop_faces(welded,changes),changes);
}
}
