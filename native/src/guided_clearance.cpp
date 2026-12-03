#include "guided_face_contacts.hpp"
#include "anthroforge/guided_displacement.h"
#include <igl/per_vertex_normals.h>
#include <unordered_set>

namespace af::guided {
struct Clearance {
    const Mesh& guide;
    const unsigned char* mask;
    double gap, movement;
    Vertices normals;
    Eigen::Map<Vertices> xyz;
    Eigen::VectorXd corrections;
};

static void correction(Clearance& c,const Query& shell,const Hit& hit,const V3& probe) {
    const auto tri=shell.triangles.row(hit.triangle);
    const V3 a=shell.vertices.row(tri[0]),b=shell.vertices.row(tri[1]),d=shell.vertices.row(tri[2]);
    const V3 normal=(b-a).cross(d-a).normalized();
    const V3 separation=hit.point-probe;
    const double distance=std::sqrt(hit.distance);
    const bool exterior=separation.dot(normal)<0.;
    if(!exterior && distance>=c.gap*1.08) return;
    const double depth=c.gap*1.12+(exterior ? distance : -distance);
    for(int id:tri) {
        if(!c.mask[id]) continue;
        const V3 direction=exterior||distance<1e-10 ? normal : V3(separation/distance);
        const double step=depth/std::max(.25,c.normals.row(id).dot(direction));
        c.corrections[id]=std::max(c.corrections[id],step);
    }
}

static void contact(Clearance& c,const Query& shell,const V3& probe) {
    correction(c,shell,shell.closest(probe),probe);
}

static uint64_t undirected_edge(int a,int b) {
    return (uint64_t(std::min(a,b))<<32)|uint32_t(std::max(a,b));
}

struct Tissue {
    Query surface;
    std::vector<V3> samples;
    explicit Tissue(const Mesh& mesh,uint64_t cancel):surface(mesh) {
        std::unordered_set<uint64_t> edges;
        for(const auto& v:mesh.vertices.rowwise()) samples.push_back(v);
        for(const auto& f:mesh.triangles.rowwise()) {
            check_cancel(cancel);
            samples.push_back((mesh.vertices.row(f[0])+mesh.vertices.row(f[1])+mesh.vertices.row(f[2]))/3.);
            for(int i=0;i<3;++i) {
                const int a=f[i],b=f[(i+1)%3];
                if(edges.insert(undirected_edge(a,b)).second) samples.push_back((mesh.vertices.row(a)+mesh.vertices.row(b))/2.);
            }
        }
    }
};
using TissueQueries=std::vector<std::unique_ptr<Tissue>>;

static void probes(Clearance& c,const Query& shell,const Tissue& tissue,uint64_t cancel) {
    for(const auto& point:tissue.samples) {
        check_cancel(cancel);
        contact(c,shell,point);
    }
}

using Adjacency=std::vector<std::vector<std::pair<int,double>>>;
static Adjacency weights(const Clearance& c) {
    Adjacency edges(c.xyz.rows());
    for(const auto& f:c.guide.triangles.rowwise()) for(int i=0;i<3;++i) {
        const int a=f[i],b=f[(i+1)%3];
        const double distance=(c.guide.vertices.row(a)-c.guide.vertices.row(b)).norm();
        edges[a].emplace_back(b,1./std::max(.95*c.movement,distance));
    }
    return edges;
}

static void smooth(Vertices& field,const Eigen::VectorXd& active,const Adjacency& rows) {
    Vertices next=field;
    for(int i=0;i<field.rows();++i) {
        if(active[i]<=0) continue;
        V3 mean=V3::Zero(); double sum=0.;
        for(auto [j,w]:rows[i]) { mean+=w*field.row(j).transpose(); sum+=w; }
        if(sum>0) next.row(i)=.6*field.row(i)+.4*mean.transpose()/sum;
    }
    field.swap(next);
}

static void advance(Clearance& c,const Adjacency& rows) {
    Vertices field=c.normals.array().colwise()*c.corrections.cwiseMin(c.movement*.35).array();
    smooth(field,c.corrections,rows);
    smooth(field,c.corrections,rows);
    for(int i=0;i<c.xyz.rows();++i) if(c.corrections[i]>0) c.xyz.row(i)+=field.row(i);
}

static void narrow(Clearance& c,const Query& shell,const TissueQueries& tissues,uint64_t cancel) {
    const auto accept=[&](const Hit& hit,const V3& probe){ correction(c,shell,hit,probe); };
    for(const auto& tissue:tissues) face_contacts(shell,tissue->surface,c.mask,c.gap*1.02,accept,cancel);
}

enum class ContactSet { clear, sampled, faces };

static ContactSet clearance_step(Clearance& c,const Query& shell,const TissueQueries& tissues,uint64_t cancel) {
    c.corrections.setZero(c.xyz.rows());
    for(const auto& tissue:tissues) probes(c,shell,*tissue,cancel);
    if(c.corrections.maxCoeff()>0) return ContactSet::sampled;
    narrow(c,shell,tissues,cancel);
    return c.corrections.maxCoeff()>0 ? ContactSet::faces : ContactSet::clear;
}

static TissueQueries tissue_queries(const uint64_t* handles,int count,uint64_t cancel) {
    TissueQueries result;
    for(int i=0;i<count;++i) result.push_back(std::make_unique<Tissue>(*mesh(handles[i]),cancel));
    return result;
}

struct Progress {
    double best=INFINITY;
    int stalled=0;
    void check(double residual,double tolerance) {
        if(residual<best-tolerance) {
            best=residual;
            stalled=0;
        } else if(++stalled>=32) throw std::runtime_error("Local guide clearance stalled on an unresolved contact.");
    }
};

using Node=igl::AABB<Vertices,3>;
struct LocalBounds {
    std::vector<Node*> order;
    bool collect(Node& node,const Triangles& triangles,const unsigned char* mask) {
        if(node.m_primitive>=0) {
            const auto ids=triangles.row(node.m_primitive);
            if(!mask[ids[0]]&&!mask[ids[1]]&&!mask[ids[2]]) return false;
        } else {
            const bool left=collect(*node.m_left,triangles,mask);
            const bool right=collect(*node.m_right,triangles,mask);
            if(!left&&!right) return false;
        }
        order.push_back(&node);
        return true;
    }
    void refit(const Mesh& shell) const {
        for(auto* node:order) {
            if(node->m_primitive<0) node->m_box=node->m_left->m_box.merged(node->m_right->m_box);
            else {
                node->m_box.setEmpty();
                for(int id:shell.triangles.row(node->m_primitive)) node->m_box.extend(shell.vertices.row(id).transpose());
            }
        }
    }
};

struct MovingShell {
    Mesh mesh;
    Query query;
    LocalBounds bounds;
    explicit MovingShell(const Clearance& c):mesh(candidate(c)),query(mesh) {
        bounds.collect(query.tree,mesh.triangles,c.mask);
    }
    static Mesh candidate(const Clearance& c) {
        Mesh result;
        result.vertices=c.xyz;
        result.triangles=c.guide.triangles;
        return result;
    }
    void update(const Clearance& c) {
        mesh.vertices=c.xyz;
        bounds.refit(mesh);
    }
};

static void solve(Clearance& c,const TissueQueries& tissues,const Adjacency& rows,uint64_t cancel) {
    MovingShell shell(c);
    Progress sampled,faces;
    for(;;) {
        const auto contacts=clearance_step(c,shell.query,tissues,cancel);
        if(contacts==ContactSet::clear) return;
        auto& progress=contacts==ContactSet::sampled ? sampled : faces;
        progress.check(c.corrections.maxCoeff(),c.gap*1e-5);
        advance(c,rows);
        shell.update(c);
    }
}

static void correct(Clearance& c,const uint64_t* handles,int count,uint64_t cancel) {
    igl::per_vertex_normals(c.guide.vertices,c.guide.triangles,c.normals);
    solve(c,tissue_queries(handles,count,cancel),weights(c),cancel);
}
}

int af_guide_correct_scaled(uint64_t guide,const uint64_t* tissues,int count,const unsigned char* mask,
                     double gap,double movement,double* xyz,uint64_t cancel) {
    try {
        if(!xyz||!mask||!tissues||count<1||!(gap>0)||!(movement>0)) throw std::runtime_error("Missing guide clearance inputs.");
        const auto g=af::mesh(guide);
        af::guided::Clearance c{*g,mask,gap,movement,{}, {xyz,g->vertices.rows(),3}, {}};
        af::guided::correct(c,tissues,count,cancel);
        return 0;
    } catch(const std::exception& e) { af::set_error(e.what()); return 1; }
}

int af_guide_correct(uint64_t guide,const uint64_t* tissues,int count,const unsigned char* mask,
                            double clearance,double* xyz,uint64_t cancel) {
    return af_guide_correct_scaled(guide,tissues,count,mask,clearance,clearance,xyz,cancel);
}
