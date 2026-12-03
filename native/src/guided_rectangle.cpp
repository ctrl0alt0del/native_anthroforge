// SPDX-License-Identifier: GPL-3.0-or-later
#include "guided_rectangle.hpp"
#include <igl/boundary_loop.h>
#include <Eigen/SparseLU>

namespace af::guided {
using Sparse=Eigen::SparseMatrix<double>;
using Entry=Eigen::Triplet<double>;
using Corners=std::array<int,4>;

static std::vector<int> perimeter(const Mesh& patch) {
    std::vector<std::vector<int>> rings;
    igl::boundary_loop(patch.triangles,rings);
    if(rings.size()!=1) throw std::runtime_error("An open rectangular chart requires one connected outer boundary.");
    return rings.front();
}

static int nearest_corner(const Mesh& patch,const std::vector<int>& ring,const V3& corner) {
    auto distance=[&](int id){return (patch.vertices.row(id).transpose()-corner).squaredNorm();};
    return int(std::min_element(ring.begin(),ring.end(),[&](int a,int b){return distance(a)<distance(b);})-ring.begin());
}

static Corners corner_indices(const Mesh& patch,const Mesh& chart,const MaterialGrid& grid,const std::vector<int>& ring) {
    const int last=(grid.rows-1)*grid.columns;
    Corners corners{0,last,last+grid.columns-1,grid.columns-1};
    for(int& id:corners) id=nearest_corner(patch,ring,chart.vertices.row(grid.indices.at(id)));
    return corners;
}

static Corners order(std::vector<int>& ring,Corners corners) {
    const int n=int(ring.size()),first=corners[0];
    std::rotate(ring.begin(),ring.begin()+first,ring.end());
    for(int& i:corners) i=(i+n-first)%n;
    if(corners[1]>corners[3]) {
        std::reverse(ring.begin()+1,ring.end());
        for(int& i:corners) i=(n-i)%n;
    }
    if(!(corners[0]<corners[1]&&corners[1]<corners[2]&&corners[2]<corners[3]))
        throw std::runtime_error("Chart corners are coincident or out of order on the selected footprint.");
    return corners;
}

static double side_length(const Mesh& patch,const std::vector<int>& ring,int index) {
    return (patch.vertices.row(ring[index])-patch.vertices.row(ring[(index+1)%ring.size()])).norm();
}

static void boundary_values(const Mesh& patch,const std::vector<int>& ring,const Corners& corners,Vertices& uv) {
    const std::array<V3,4> square{V3(0,0,0),V3(1,0,0),V3(1,1,0),V3(0,1,0)};
    for(int side=0;side<4;++side) {
        const int start=corners[side],next=(side+1)%4,end=next?corners[next]:int(ring.size());
        double length=0.,travel=0.;
        for(int i=start;i<end;++i) length+=side_length(patch,ring,i);
        if(!(length>0)) throw std::runtime_error("Collapsed guided chart edge.");
        for(int i=start;i<end;++i) {
            uv.row(ring[i])=square[side]+(travel/length)*(square[next]-square[side]);
            travel+=side_length(patch,ring,i);
        }
    }
}

static void angle_weights(const Mesh& patch,int a,int b,int c,std::vector<Entry>& entries,Eigen::VectorXd& totals) {
    const V3 u=patch.vertices.row(b)-patch.vertices.row(a),v=patch.vertices.row(c)-patch.vertices.row(a);
    const double sine=u.cross(v).norm(),angle=std::atan2(sine,u.dot(v));
    if(!(sine>0.)) throw std::runtime_error("Degenerate face in guide chart.");
    const double h=std::tan(.5*angle),wb=h/u.norm(),wc=h/v.norm();
    entries.emplace_back(a,b,-wb);
    entries.emplace_back(a,c,-wc);
    totals[a]+=wb+wc;
}

static Sparse system(const Mesh& patch,const std::vector<bool>& fixed,uint64_t cancel) {
    const int n=int(patch.vertices.rows());
    std::vector<Entry> entries; entries.reserve(6*patch.triangles.rows()+n);
    Eigen::VectorXd totals=Eigen::VectorXd::Zero(n);
    for(const auto& face:patch.triangles.rowwise()) {
        check_cancel(cancel);
        for(int i=0;i<3;++i) if(!fixed[face[i]]) angle_weights(patch,face[i],face[(i+1)%3],face[(i+2)%3],entries,totals);
    }
    for(auto& e:entries) e=Entry(e.row(),e.col(),e.value()/totals[e.row()]);
    for(int i=0;i<n;++i) entries.emplace_back(i,i,1.);
    Sparse matrix(n,n);
    matrix.setFromTriplets(entries.begin(),entries.end());
    return matrix;
}

static Vertices solve(const Sparse& matrix,const Vertices& prescribed,uint64_t cancel) {
    Eigen::SparseLU<Sparse> solver;
    solver.compute(matrix);
    if(solver.info()!=Eigen::Success) throw std::runtime_error("The guided chart has a singular interior.");
    check_cancel(cancel);
    const Eigen::MatrixXd uv=solver.solve(Eigen::MatrixXd(prescribed));
    if(solver.info()!=Eigen::Success||!uv.allFinite()) throw std::runtime_error("Guided chart coordinates did not converge.");
    return uv;
}

Vertices rectangle_coordinates(const Mesh& patch,const Mesh& chart,const MaterialGrid& grid,uint64_t cancel) {
    auto ring=perimeter(patch);
    const Corners corners=order(ring,corner_indices(patch,chart,grid,ring));
    Vertices uv=Vertices::Zero(patch.vertices.rows(),3);
    boundary_values(patch,ring,corners,uv);
    std::vector<bool> fixed(size_t(uv.rows()),false);
    for(auto i:ring) fixed[i]=true;
    auto result=solve(system(patch,fixed,cancel),uv,cancel);
    for(auto i:ring) result.row(i)=uv.row(i);
    return result;
}

Vertices grid_coordinates(const Mesh& chart,const MaterialGrid& grid) {
    Vertices uv=Vertices::Zero(chart.vertices.rows(),3);
    for(int i=0;i<grid.rows;++i) for(int j=0;j<grid.columns;++j)
        uv.row(grid.indices.at(i*grid.columns+j))=V3(grid.across.at(i),grid.along.at(j),0);
    return uv;
}
}
