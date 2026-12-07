// One implicit contraction step: least squares of the cotangent Laplacian, velocity and medial
// terms, solved per coordinate by Jacobi-preconditioned conjugate gradients on the normal equations.
#include "skeleton_flow.hpp"

namespace af::skeleton {
namespace {
using Row=std::vector<std::pair<int,double>>; // Insertion-ordered, as summation order matters.

void add_weight(Row& row,int column,double weight) {
    for(auto& entry:row) if(entry.first==column) { entry.second+=weight; return; }
    row.push_back({column,weight});
}

struct Laplacian {
    std::vector<int> offsets,columns;
    std::vector<double> values,row_sums,row_squares;
    void apply(const std::vector<double>& x,std::vector<double>& y) const {
        for(size_t i=0;i+1<offsets.size();++i) {
            double sum=0;
            for(int k=offsets[i];k<offsets[i+1];++k) sum+=values[k]*(x[columns[k]]-x[i]);
            y[i]=sum;
        }
    }
};

Laplacian compress(const std::vector<Row>& rows) {
    Laplacian l;
    l.offsets.push_back(0);
    l.row_sums.assign(rows.size(),0); l.row_squares.assign(rows.size(),0);
    for(size_t i=0;i<rows.size();++i) {
        for(const auto& [column,weight]:rows[i]) {
            l.columns.push_back(column); l.values.push_back(weight);
            l.row_sums[i]+=weight; l.row_squares[i]+=weight*weight;
        }
        l.offsets.push_back(int(l.columns.size()));
    }
    return l;
}

Laplacian cotangent_laplacian(const Flow& flow,const std::vector<int>& id,size_t count) {
    std::vector<Row> rows(count);
    for(size_t f=0;f<flow.faces.size();++f) {
        if(flow.removed(int(f))) continue;
        for(int k=0;k<3;++k) {
            const int c=flow.faces[f][k],a=flow.faces[f][(k+1)%3],b=flow.faces[f][(k+2)%3];
            const Point u=sub(flow.position(a),flow.position(c)),v=sub(flow.position(b),flow.position(c));
            const double cotangent=dot(u,v)/std::max(length(cross(u,v)),1e-12);
            const double weight=std::min(std::max(cotangent,0.0),flow.settings.cotangent_limit)*0.5;
            add_weight(rows[id[a]],id[b],weight);
            add_weight(rows[id[b]],id[a],weight);
        }
    }
    return compress(rows);
}

struct System {
    Laplacian laplacian;
    std::vector<double> diagonal,inverse;
    double laplacian_squared=0;
    mutable std::vector<double> scratch;
    void apply(const std::vector<double>& x,std::vector<double>& y) const {
        laplacian.apply(x,scratch);
        laplacian.apply(scratch,y);
        for(size_t i=0;i<x.size();++i) y[i]=laplacian_squared*y[i]+diagonal[i]*x[i];
    }
};

double residual(const System& system,const std::vector<double>& b,const std::vector<double>& x,std::vector<double>& r) {
    system.apply(x,r);
    double norm=0;
    for(size_t i=0;i<x.size();++i) { r[i]=b[i]-r[i]; norm+=b[i]*b[i]; }
    norm=std::sqrt(norm);
    return norm==0?1:norm;
}

double precondition(const System& system,const std::vector<double>& r,std::vector<double>& z) {
    double rz=0;
    for(size_t i=0;i<r.size();++i) { z[i]=system.inverse[i]*r[i]; rz+=r[i]*z[i]; }
    return rz;
}

struct Krylov {
    std::vector<double> r,z,p,ap;
    double rz=0;
};

double advance(const System& system,Krylov& k,std::vector<double>& x) {
    system.apply(k.p,k.ap);
    double pap=0,rn=0;
    for(size_t i=0;i<x.size();++i) pap+=k.p[i]*k.ap[i];
    const double alpha=k.rz/pap;
    for(size_t i=0;i<x.size();++i) { x[i]+=alpha*k.p[i]; k.r[i]-=alpha*k.ap[i]; rn+=k.r[i]*k.r[i]; }
    return std::sqrt(rn);
}

void conjugate_gradients(const System& system,const std::vector<double>& b,std::vector<double>& x) {
    const size_t n=x.size();
    Krylov k{std::vector<double>(n),std::vector<double>(n),{},std::vector<double>(n)};
    const double bound=1e-8*residual(system,b,x,k.r);
    k.rz=precondition(system,k.r,k.z);
    k.p=k.z;
    for(int iteration=0;iteration<600;++iteration) {
        if(advance(system,k,x)<bound) return;
        const double next=precondition(system,k.r,k.z),beta=next/k.rz;
        k.rz=next;
        for(size_t i=0;i<n;++i) k.p[i]=k.z[i]+beta*k.p[i];
    }
}

struct Contraction {
    std::vector<int> vertices; // Live vertices in index order.
    System system;
    std::vector<std::vector<double>> rhs;
};

void fill_row(const Flow& flow,Contraction& c,size_t i) {
    const int v=c.vertices[i];
    const double wh=flow.fixed[v]?flow.settings.fixed_weight:flow.settings.velocity_weight;
    const double wm=flow.fixed[v]?0:flow.settings.medial_weight;
    System& s=c.system;
    s.diagonal[i]=wh*wh+wm*wm;
    for(int k=0;k<3;++k) c.rhs[k][i]=wh*wh*flow.positions[3*v+k]+wm*wm*flow.poles[3*v+k];
    const double sum=s.laplacian.row_sums[i];
    s.inverse[i]=1/(s.laplacian_squared*(sum*sum+s.laplacian.row_squares[i])+s.diagonal[i]);
}

Contraction prepare(const Flow& flow) {
    Contraction c;
    std::vector<int> id(flow.alive.size(),-1);
    for(int v=0;v<int(flow.alive.size());++v) if(flow.live(v)) { id[v]=int(c.vertices.size()); c.vertices.push_back(v); }
    const size_t n=c.vertices.size();
    const double wl=flow.settings.laplacian_weight;
    c.system=System{cotangent_laplacian(flow,id,n),std::vector<double>(n),std::vector<double>(n),wl*wl,std::vector<double>(n)};
    c.rhs.assign(3,std::vector<double>(n));
    for(size_t i=0;i<n;++i) fill_row(flow,c,i);
    return c;
}
}

void Flow::contract() {
    const Contraction c=prepare(*this);
    for(int k=0;k<3;++k) {
        std::vector<double> x(c.vertices.size());
        for(size_t i=0;i<x.size();++i) x[i]=positions[3*c.vertices[i]+k];
        conjugate_gradients(c.system,c.rhs[k],x);
        for(size_t i=0;i<x.size();++i) positions[3*c.vertices[i]+k]=x[i];
    }
}
}
