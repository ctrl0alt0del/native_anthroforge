// Input validation and shrinking-ball medial poles (Ma, Bae, Choi, 2012) for the skeleton flow.
#include "skeleton_math.hpp"
#include <stdexcept>
#include <unordered_map>
#include <utility>

namespace af::skeleton {
namespace {
class PointTree {
public:
    explicit PointTree(const std::vector<double>& points):points(points),index(points.size()/3),axis(index.size()) {
        for(size_t i=0;i<index.size();++i) index[i]=int(i);
        build(0,int(index.size()));
    }
    std::pair<int,double> nearest(const Point& query,int exclude) const {
        Search found{query,exclude};
        search(found,0,int(index.size()));
        return {found.best,std::sqrt(found.distance)};
    }
private:
    struct Search { Point query; int exclude; int best=-1; double distance=INFINITY; };
    int widest(int low,int high) const {
        Point min{INFINITY,INFINITY,INFINITY},max{-INFINITY,-INFINITY,-INFINITY};
        for(int i=low;i<high;++i) for(int k=0;k<3;++k) {
            const double value=points[3*index[i]+k];
            if(value<min[k]) min[k]=value;
            if(value>max[k]) max[k]=value;
        }
        int chosen=0;
        for(int k=1;k<3;++k) if(max[k]-min[k]>max[chosen]-min[chosen]) chosen=k;
        return chosen;
    }
    void build(int low,int high) {
        if(high-low<=1) return;
        const int chosen=widest(low,high);
        std::stable_sort(index.begin()+low,index.begin()+high,[&](int a,int b) {
            return points[3*a+chosen]<points[3*b+chosen];
        });
        const int middle=(low+high)>>1;
        axis[middle]=int8_t(chosen);
        build(low,middle);
        build(middle+1,high);
    }
    void visit(Search& found,int middle) const {
        const int i=index[middle];
        const double dx=found.query[0]-points[3*i],dy=found.query[1]-points[3*i+1],dz=found.query[2]-points[3*i+2];
        const double distance=dx*dx+dy*dy+dz*dz;
        if(i!=found.exclude&&distance<found.distance) { found.distance=distance; found.best=i; }
    }
    void search(Search& found,int low,int high) const {
        if(low>=high) return;
        const int middle=(low+high)>>1;
        visit(found,middle);
        if(high-low==1) return;
        const int k=axis[middle];
        const double offset=found.query[k]-points[3*index[middle]+k];
        const bool left=offset<0;
        search(found,left?low:middle+1,left?middle:high);
        if(offset*offset<found.distance) search(found,left?middle+1:low,left?high:middle);
    }
    const std::vector<double>& points;
    std::vector<int> index;
    std::vector<int8_t> axis;
};

std::vector<double> vertex_normals(const Mesh& mesh) {
    std::vector<double> normals(mesh.vertices.size(),0.0);
    for(size_t t=0;t<mesh.triangles.size();t+=3) {
        const Point a=at(mesh.vertices,mesh.triangles[t]),b=at(mesh.vertices,mesh.triangles[t+1]);
        const Point n=cross(sub(b,a),sub(at(mesh.vertices,mesh.triangles[t+2]),a));
        for(int k=0;k<3;++k) for(int j=0;j<3;++j) normals[3*mesh.triangles[t+k]+j]+=n[j];
    }
    for(size_t i=0;i<normals.size();i+=3) {
        double l=length({normals[i],normals[i+1],normals[i+2]});
        if(l==0) l=1;
        for(int j=0;j<3;++j) normals[i+j]/=l;
    }
    return normals;
}

double shrink_ball(const Mesh& mesh,const PointTree& tree,int vertex,const Point& inward,double diagonal) {
    const Point p=at(mesh.vertices,vertex);
    double radius=diagonal*0.5;
    for(int iteration=0;iteration<40;++iteration) {
        const auto [nearest,distance]=tree.nearest(add(p,mul(inward,radius)),vertex);
        if(nearest<0||distance>=radius-1e-9*diagonal) break;
        const Point d=sub(at(mesh.vertices,nearest),p);
        const double denominator=2*dot(inward,d);
        if(denominator<=1e-12) break;
        const double candidate=dot(d,d)/denominator;
        if(candidate>=radius) break;
        radius=candidate;
    }
    return radius;
}

uint64_t edge_key(int a,int b) { return (uint64_t(uint32_t(a))<<32)|uint32_t(b); }

void check_closed(const Mesh& mesh,int count) {
    std::unordered_map<uint64_t,int> directed;
    for(size_t t=0;t<mesh.triangles.size();t+=3) for(int k=0;k<3;++k) {
        const int a=mesh.triangles[t+k],b=mesh.triangles[t+(k+1)%3];
        if(a<0||a>=count||b<0||b>=count) throw std::runtime_error("Triangle index outside the vertex range.");
        if(a==b) throw std::runtime_error("Degenerate triangle with a repeated vertex.");
        if(++directed[edge_key(a,b)]>1) throw std::runtime_error("The mesh is not manifold or not consistently oriented.");
    }
    for(const auto& entry:directed)
        if(!directed.count((entry.first<<32)|(entry.first>>32))) throw std::runtime_error("The mesh is not closed: it has a boundary edge.");
}

double signed_volume(const Mesh& mesh) {
    double volume=0;
    for(size_t t=0;t<mesh.triangles.size();t+=3) {
        const Point a=at(mesh.vertices,mesh.triangles[t]),b=at(mesh.vertices,mesh.triangles[t+1]);
        volume+=dot(a,cross(b,at(mesh.vertices,mesh.triangles[t+2])));
    }
    return volume;
}
}

void validate(const Mesh& mesh) {
    if(mesh.vertices.size()%3||mesh.triangles.size()%3||mesh.triangles.size()<12)
        throw std::runtime_error("A skeleton needs a closed triangle mesh with at least four triangles.");
    for(double value:mesh.vertices) if(!std::isfinite(value)) throw std::runtime_error("Vertex coordinates must be finite.");
    check_closed(mesh,int(mesh.vertices.size()/3));
    if(!(signed_volume(mesh)>0)) throw std::runtime_error("Triangles must face outward.");
}

std::vector<double> medial_poles(const Mesh& mesh) {
    const std::vector<double> normals=vertex_normals(mesh);
    const PointTree tree(mesh.vertices);
    const double size=diagonal(mesh.vertices);
    std::vector<double> poles(mesh.vertices.size());
    for(int i=0;i<int(mesh.vertices.size()/3);++i) {
        const Point inward{-normals[3*i],-normals[3*i+1],-normals[3*i+2]};
        put(poles,i,add(at(mesh.vertices,i),mul(inward,shrink_ball(mesh,tree,i,inward,size))));
    }
    return poles;
}
}
