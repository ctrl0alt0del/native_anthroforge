#include "guided_query.hpp"
#include "anthroforge/guided_displacement.h"
#include <igl/per_vertex_normals.h>
#include <queue>

namespace af::guided {
struct Motion {
    const Mesh& guide;
    const Mesh& tissue;
    Eigen::Map<const Vertices> base;
    Eigen::Map<Vertices> field;
    unsigned char* mask;
    double gap, movement;
    Vertices normals;
    std::vector<double> scores;
    std::vector<std::vector<int>> neighbors;
};

static Mesh chart(const Motion& m,const int* faces,int count) {
    Mesh patch;
    patch.vertices=m.guide.vertices;
    patch.triangles.resize(count,3);
    for(int i=0;i<count;++i) {
        if(faces[i]<0||faces[i]>=m.guide.triangles.rows()) throw std::runtime_error("Invalid material support face.");
        patch.triangles.row(i)=m.guide.triangles.row(faces[i]);
    }
    return patch;
}

static void deposit(Motion& m,const Query& basis,int i) {
    const V3 source=m.base.row(i),target=m.tissue.vertices.row(i);
    const auto hit=basis.closest(source);
    if(hit.distance>m.movement*m.movement*1.e-6) throw std::runtime_error("Tissue material leaves its SCP guide footprint.");
    const auto tri=basis.triangles.row(hit.triangle);
    for(int j=0;j<3;++j) {
        const int id=tri[j];
        const V3 n=m.normals.row(id),delta=target-source;
        const double advance=delta.dot(n)+m.gap;
        if(advance<=m.scores[id]) continue;
        m.scores[id]=advance;
        m.field.row(id)=delta+m.gap*n;
    }
}

static void adjacency(Motion& m) {
    m.neighbors.resize(m.guide.vertices.rows());
    for(const auto& f:m.guide.triangles.rowwise())
        for(int j=0;j<3;++j) m.neighbors[f[j]].push_back(f[(j+1)%3]);
    for(auto& row:m.neighbors) {
        std::sort(row.begin(),row.end());
        row.erase(std::unique(row.begin(),row.end()),row.end());
    }
}

using Step=std::tuple<double,int,int>;
using Queue=std::priority_queue<Step,std::vector<Step>,std::greater<Step>>;
static void spread(Motion& m,int id,int seed,double distance,double band) {
    const double t=std::clamp(1.-distance/band,0.,1.);
    const V3 source=m.normals.row(seed), target=m.normals.row(id), delta=m.field.row(seed);
    const double height=source.dot(delta);
    const V3 tangent=delta-height*source;
    const double alignment=std::clamp(source.dot(target),0.,1.);
    m.field.row(id)=(height*target+t*(tangent-target.dot(tangent)*target))*(alignment*t*t*(3.-2.*t));
    m.mask[id]=1;
}

static void transition(Motion& m,double band,uint64_t cancel) {
    Queue q;
    std::vector<double> best(m.scores.size(),INFINITY);
    for(int i=0;i<int(best.size());++i) if(m.scores[i]>0) { q.emplace(0.,i,i); best[i]=0.; }
    while(!q.empty()) {
        check_cancel(cancel);
        auto [dist,i,seed]=q.top(); q.pop();
        if(dist!=best[i]) continue;
        spread(m,i,seed,dist,band);
        for(int j:m.neighbors[i]) {
            double next=dist+(m.guide.vertices.row(i)-m.guide.vertices.row(j)).norm();
            if(next<band&&next<best[j]) { best[j]=next; q.emplace(next,j,seed); }
        }
    }
}

static bool sample_face(const Motion& m,const Eigen::Vector3i& f) {
    const V3 a=m.base.row(f[1])-m.base.row(f[0]),b=m.base.row(f[2])-m.base.row(f[0]);
    if(a.cross(b).squaredNorm()<1e-30) return false;
    if(m.tissue.tissue.kind!=3) return true;
    const auto& sides=m.tissue.tissue.sides;
    return sides[f[0]]==1 && sides[f[1]]==1 && sides[f[2]]==1;
}

static Mesh material_surface(const Motion& m) {
    Mesh result;
    result.vertices=m.base;
    result.triangles.resize(m.tissue.triangles.rows(),3);
    int size=0;
    for(const auto& f:m.tissue.triangles.rowwise())
        if(sample_face(m,f)) result.triangles.row(size++)=f;
    result.triangles.conservativeResize(size,3);
    return result;
}

static void interpolate(Motion& m,const Query& mapped,int id) {
    const auto hit=mapped.closest(m.guide.vertices.row(id));
    const auto f=mapped.triangles.row(hit.triangle);
    const V3 w=barycentric(hit.point,m.base.row(f[0]),m.base.row(f[1]),m.base.row(f[2]));
    V3 delta=m.gap*m.normals.row(id).transpose();
    for(int j=0;j<3;++j) delta+=w[j]*(m.tissue.vertices.row(f[j])-m.base.row(f[j])).transpose();
    const double t=std::clamp(1.-std::sqrt(hit.distance)/(12.*m.movement),0.,1.);
    const double scale=delta.dot(m.normals.row(id))>0.?t*t*(3.-2.*t):0.;
    m.field.row(id)=scale*delta;
}

static void smooth(Motion& m) {
    Vertices next=m.field;
    for(int i=0;i<m.field.rows();++i) {
        if(!m.mask[i]||m.field.row(i).squaredNorm()==0) continue;
        V3 mean=V3::Zero(); double sum=0.;
        for(int j:m.neighbors[i]) {
            const double w=1./std::max(.95*m.movement,(m.guide.vertices.row(i)-m.guide.vertices.row(j)).norm());
            mean+=w*m.field.row(j).transpose(); sum+=w;
        }
        if(sum>0) next.row(i)=.6*m.field.row(i)+.4*mean.transpose()/sum;
    }
    m.field=next;
}

static void surface_field(Motion& m,const Mesh& base,uint64_t cancel) {
    const Query mapped(base);
    for(int i=0;i<m.field.rows();++i) if(m.mask[i]) { check_cancel(cancel); interpolate(m,mapped,i); }
    smooth(m);
    smooth(m);
}

static void motion(Motion& m,const int* faces,int count,uint64_t cancel) {
    igl::per_vertex_normals(m.guide.vertices,m.guide.triangles,m.normals);
    const auto region=chart(m,faces,count);
    const Query basis(region);
    for(int i=0;i<m.base.rows();++i) { check_cancel(cancel); deposit(m,basis,i); }
    adjacency(m);
    const auto base=material_surface(m);
    const bool volumetric=!base.triangles.rows()||m.tissue.tissue.kind==1||m.tissue.tissue.kind==2;
    if(volumetric) for(int i=0;i<m.field.rows();++i) m.field.row(i)=m.scores[i]*m.normals.row(i);
    const double band=std::max((volumetric?3.:22.)*m.movement,2.*m.field.rowwise().norm().maxCoeff());
    transition(m,band,cancel);
    if(!volumetric) surface_field(m,base,cancel);
}
}

int af_guide_material_motion_scaled(uint64_t guide,uint64_t tissue,const double* base,const int* faces,int count,
                             double gap,double movement,double* output,unsigned char* support,uint64_t cancel) {
    try {
        if(!base||!faces||count<1||!output||!support||!(gap>0)||!(movement>0)) throw std::runtime_error("Invalid guide material inputs.");
        const auto g=af::mesh(guide),t=af::mesh(tissue);
        const auto n=g->vertices.rows();
        af::guided::Motion m{*g,*t,{base,t->vertices.rows(),3},{output,n,3},support,gap,movement,{},std::vector<double>(n),{}};
        m.field.setZero();
        std::fill(support,support+n,0);
        af::guided::motion(m,faces,count,cancel);
        return 0;
    } catch(const std::exception& e) { af::set_error(e.what()); return 1; }
}

int af_guide_material_motion(uint64_t guide,uint64_t tissue,const double* base,const int* faces,int count,
                                    double clearance,double* motion,unsigned char* support,uint64_t cancel) {
    return af_guide_material_motion_scaled(guide,tissue,base,faces,count,clearance,clearance,motion,support,cancel);
}
