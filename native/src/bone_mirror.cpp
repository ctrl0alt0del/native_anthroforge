// Mirror plane fit by reflection and alignment, after Combès et al., "Automatic symmetry plane
// estimation of bilateral objects in point clouds" (CVPR 2008): reflect the vertices, match each
// to the nearest surface point, and improve the plane for those matches; repeat. Each step is a
// Gauss-Newton step on point-to-plane distances, which settles in far fewer steps than the
// paper's closed-form point-to-point solution.
#include "bone_mirror.hpp"
#include <Eigen/Eigenvalues>
#include <algorithm>
#include <array>
#include <limits>

namespace af::bone_mirror {
namespace {
struct Hit {
    V3 point, normal; // The nearest surface point and its triangle's normal.
};

struct Matches {
    std::vector<Hit> hits; // For each vertex's reflection.
    std::vector<double> weight;
    double rms=0; // Of all matches before trimming: the residual of the matched plane.
};

struct Scored {
    Plane plane;
    double rms=std::numeric_limits<double>::infinity();
};

using Tilts=Eigen::Matrix<double,3,2>;

double rms(double squared,double weight) { return weight>0?std::sqrt(squared/weight):0.0; }

V3 vertex(const Mesh& mesh,Eigen::Index v) { return mesh.vertices.row(v).transpose(); }

void require_surface(const Mesh& mesh) {
    if(mesh.triangles.rows()==0) throw std::runtime_error("The bone mesh has no triangles.");
}

Eigen::VectorXd vertex_areas(const Mesh& mesh) {
    Eigen::VectorXd area=Eigen::VectorXd::Zero(mesh.vertices.rows());
    for(Eigen::Index t=0;t<mesh.triangles.rows();++t) {
        const V3 a=vertex(mesh,mesh.triangles(t,0));
        const V3 b=vertex(mesh,mesh.triangles(t,1));
        const V3 c=vertex(mesh,mesh.triangles(t,2));
        const double third=(b-a).cross(c-a).norm()/6;
        for(int k=0;k<3;++k) area[mesh.triangles(t,k)]+=third;
    }
    return area;
}

Hit nearest(const Mesh& mesh,const V3& point) {
    int triangle=-1;
    Eigen::RowVector3d hit;
    mesh.tree.squared_distance(mesh.vertices,mesh.triangles,point.transpose(),triangle,hit);
    const V3 a=vertex(mesh,mesh.triangles(triangle,0));
    const V3 b=vertex(mesh,mesh.triangles(triangle,1));
    const V3 c=vertex(mesh,mesh.triangles(triangle,2));
    return {hit.transpose(),(b-a).cross(c-a).normalized()};
}

// The surface point nearest each vertex's reflection; the mesh must have triangles.
std::vector<Hit> mirrored_hits(const Mesh& mesh,const Plane& plane) {
    std::vector<Hit> hits(size_t(mesh.vertices.rows()));
    for(Eigen::Index v=0;v<mesh.vertices.rows();++v) hits[size_t(v)]=nearest(mesh,reflect(plane,vertex(mesh,v)));
    return hits;
}

double cutoff(std::vector<double> distances,double trim) {
    const size_t keep=std::min(distances.size()-1,size_t(double(distances.size())*(1-trim)));
    std::nth_element(distances.begin(),distances.begin()+std::ptrdiff_t(keep),distances.end());
    return distances[keep];
}

// The matches of a plane, weighted by vertex area; the worst share (trim) gets no weight.
Matches match(const Mesh& mesh,const Eigen::VectorXd& area,const Plane& plane,double trim) {
    Matches all{mirrored_hits(mesh,plane),{area.data(),area.data()+area.size()},0};
    std::vector<double> distances;
    double squared=0;
    for(Eigen::Index v=0;v<mesh.vertices.rows();++v) {
        distances.push_back((all.hits[size_t(v)].point-reflect(plane,vertex(mesh,v))).norm());
        squared+=area[v]*distances.back()*distances.back();
    }
    all.rms=rms(squared,area.sum());
    const double limit=cutoff(distances,trim);
    for(size_t i=0;i<distances.size();++i) if(distances[i]>limit) all.weight[i]=0;
    return all;
}

// Derivatives of a reflected point's distance to the tangent plane at its match: two tilts of
// the normal about the plane point, then a shift along the normal.
V3 gradient(const Plane& plane,const Tilts& tilts,const V3& x,const V3& facing) {
    const V3 offset=x-plane.point;
    const double height=plane.normal.dot(offset);
    V3 result;
    for(int k=0;k<2;++k) result[k]=-2*facing.dot(height*tilts.col(k)+tilts.col(k).dot(offset)*plane.normal);
    result[2]=2*facing.dot(plane.normal);
    return result;
}

Tilts tilts(const V3& normal) {
    Tilts result;
    result.col(0)=normal.unitOrthogonal();
    result.col(1)=normal.cross(result.col(0));
    return result;
}

// One Gauss-Newton step on the point-to-plane distances of the reflected vertices.
Plane step(const Mesh& mesh,const Matches& m,const Plane& plane) {
    const Tilts axes=tilts(plane.normal);
    Eigen::Matrix3d normal=Eigen::Matrix3d::Zero();
    V3 rhs=V3::Zero();
    for(Eigen::Index v=0;v<mesh.vertices.rows();++v) {
        const Hit& hit=m.hits[size_t(v)];
        const V3 g=gradient(plane,axes,vertex(mesh,v),hit.normal);
        normal+=m.weight[size_t(v)]*g*g.transpose();
        rhs+=m.weight[size_t(v)]*g*hit.normal.dot(reflect(plane,vertex(mesh,v))-hit.point);
    }
    normal.diagonal().array()+=1e-12*normal.trace(); // Symmetric shapes leave directions free.
    const V3 delta=-normal.ldlt().solve(rhs);
    return {plane.point+delta[2]*plane.normal,(plane.normal+axes*delta.head<2>()).normalized()};
}

// Steps until the residual has not improved for settings.patience steps; returns the best plane.
Scored refine(const Mesh& mesh,const Eigen::VectorXd& area,Plane plane,const FitSettings& settings) {
    Scored best;
    int stale=0;
    for(int i=0;i<settings.iterations&&stale<settings.patience;++i) {
        const Matches matches=match(mesh,area,plane,settings.trim);
        stale=matches.rms<best.rms*(1-1e-6)?0:stale+1;
        if(matches.rms<best.rms) best={plane,matches.rms};
        plane=step(mesh,matches,plane);
    }
    return best;
}

V3 centroid(const Mesh& mesh,const Eigen::VectorXd& area) {
    V3 centre=V3::Zero();
    for(Eigen::Index v=0;v<mesh.vertices.rows();++v) centre+=area[v]*vertex(mesh,v);
    return centre/area.sum();
}

std::array<Plane,3> principal_planes(const Mesh& mesh,const Eigen::VectorXd& area,const V3& centre) {
    Eigen::Matrix3d spread=Eigen::Matrix3d::Zero();
    for(Eigen::Index v=0;v<mesh.vertices.rows();++v) {
        const V3 offset=vertex(mesh,v)-centre;
        spread+=area[v]*offset*offset.transpose();
    }
    const Eigen::Matrix3d axes=Eigen::SelfAdjointEigenSolver<Eigen::Matrix3d>(spread).eigenvectors();
    return {Plane{centre,axes.col(0)},Plane{centre,axes.col(1)},Plane{centre,axes.col(2)}};
}

// The normal's largest component is positive and the point is the centroid's projection.
Plane canonical(const Plane& plane,const V3& centre) {
    Eigen::Index axis=0;
    plane.normal.cwiseAbs().maxCoeff(&axis);
    const V3 normal=plane.normal.normalized()*(plane.normal[axis]<0?-1.0:1.0);
    return {centre-normal*normal.dot(centre-plane.point),normal};
}
}

V3 reflect(const Plane& plane,const V3& point) {
    return point-2*plane.normal.dot(point-plane.point)*plane.normal;
}

Plane fit(const Mesh& mesh,const FitSettings& settings) {
    require_surface(mesh);
    if(settings.iterations<1||settings.patience<1||!(settings.trim>=0&&settings.trim<1)) throw std::runtime_error("Invalid mirror fit settings.");
    const Eigen::VectorXd area=vertex_areas(mesh);
    const V3 centre=centroid(mesh,area);
    Scored best;
    for(const Plane& start:principal_planes(mesh,area,centre)) {
        const Scored refined=refine(mesh,area,start,settings);
        if(refined.rms<best.rms) best=refined;
    }
    return canonical(best.plane,centre);
}

Residual residual(const Mesh& mesh,const Plane& plane) {
    require_surface(mesh);
    const Eigen::VectorXd area=vertex_areas(mesh);
    const std::vector<Hit> hits=mirrored_hits(mesh,plane);
    std::array<double,2> squared{0,0}, weight{0,0};
    for(Eigen::Index v=0;v<mesh.vertices.rows();++v) {
        const V3 x=vertex(mesh,v);
        const size_t side=plane.normal.dot(x-plane.point)>=0?0:1;
        squared[side]+=area[v]*(hits[size_t(v)].point-reflect(plane,x)).squaredNorm();
        weight[side]+=area[v];
    }
    return {rms(squared[0]+squared[1],weight[0]+weight[1]),rms(squared[0],weight[0]),rms(squared[1],weight[1])};
}
}
