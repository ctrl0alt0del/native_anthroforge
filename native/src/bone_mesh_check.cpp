// Closed-manifold check and connected pieces of a bone mesh.
#include "bone_mesh.hpp"
#include "skeleton_math.hpp"
#include <algorithm>
#include <numeric>

namespace af::bone_mesh {
using skeleton::cross;
using skeleton::dot;
using skeleton::sub;

namespace {
int root(std::vector<int>& parent,int v) {
    while(parent[size_t(v)]!=v) v=parent[size_t(v)]=parent[size_t(parent[size_t(v)])];
    return v;
}

double area(const Soup& soup,const Triangle& t) {
    const Point& a=soup.vertices[size_t(t[0])];
    return skeleton::length(cross(sub(soup.vertices[size_t(t[1])],a),sub(soup.vertices[size_t(t[2])],a)))/2;
}

std::vector<int> components(const Soup& soup) { // Union-find root per triangle, through vertices.
    std::vector<int> parent(soup.vertices.size());
    std::iota(parent.begin(),parent.end(),0);
    for(const Triangle& t:soup.triangles)
        for(int k=1;k<3;++k) parent[size_t(root(parent,t[k]))]=root(parent,t[0]);
    std::vector<int> result;
    for(const Triangle& t:soup.triangles) result.push_back(root(parent,t[0]));
    return result;
}

// Fans of triangles around a vertex: more than one means the vertex is not manifold.
int fans(const Soup& soup,int v,const std::vector<int>& around) {
    std::vector<int> parent(around.size());
    std::iota(parent.begin(),parent.end(),0);
    for(size_t i=0;i<around.size();++i)
        for(size_t j=i+1;j<around.size();++j) {
            int shared=0;
            for(int a:soup.triangles[size_t(around[i])]) for(int b:soup.triangles[size_t(around[j])]) shared+=a==b&&a!=v;
            if(shared) parent[size_t(root(parent,int(j)))]=root(parent,int(i));
        }
    int count=0;
    for(size_t i=0;i<around.size();++i) count+=root(parent,int(i))==int(i);
    return count;
}

int64_t nonmanifold_vertices(const Soup& soup) {
    std::vector<std::vector<int>> around(soup.vertices.size());
    for(size_t f=0;f<soup.triangles.size();++f) for(int v:soup.triangles[f]) around[size_t(v)].push_back(int(f));
    int64_t count=0;
    for(size_t v=0;v<around.size();++v) count+=around[v].size()>1&&fans(soup,int(v),around[v])>1;
    return count;
}

void count_edges(const Soup& soup,Check& c) {
    for(const auto& [edge,use]:edge_uses(soup)) {
        c.boundary_edges+=use.faces==1;
        c.nonmanifold_edges+=use.faces>2;
        c.orientation_conflicts+=use.faces==2&&(use.forward==0||use.forward==2);
    }
}

std::map<int,int> largest_first(const Soup& soup,const std::vector<int>& roots) { // Root: label.
    std::map<int,std::pair<double,int>> size; // Root: area, first triangle.
    for(size_t f=0;f<roots.size();++f) {
        auto [entry,inserted]=size.try_emplace(roots[f],0.0,int(f));
        entry->second.first+=area(soup,soup.triangles[f]);
    }
    std::vector<std::pair<int,std::pair<double,int>>> order(size.begin(),size.end());
    std::sort(order.begin(),order.end(),[](const auto& a,const auto& b) {
        return a.second.first!=b.second.first?a.second.first>b.second.first:a.second.second<b.second.second;
    });
    std::map<int,int> label;
    for(size_t i=0;i<order.size();++i) label[order[i].first]=int(i);
    return label;
}

bool degenerate(const Triangle& t) { return t[0]==t[1]||t[1]==t[2]||t[0]==t[2]; }
}

std::map<Edge,EdgeUse> edge_uses(const Soup& soup) {
    std::map<Edge,EdgeUse> uses;
    for(size_t f=0;f<soup.triangles.size();++f)
        for(int k=0;k<3;++k) {
            const int a=soup.triangles[f][size_t(k)],b=soup.triangles[f][size_t((k+1)%3)];
            EdgeUse& use=uses[{std::min(a,b),std::max(a,b)}];
            ++use.faces;
            use.forward+=a<b;
            use.triangles.push_back(int(f));
        }
    return uses;
}

double signed_volume(const Soup& soup,const std::vector<int>& triangles) {
    double volume=0;
    for(int f:triangles) {
        const Triangle& t=soup.triangles[size_t(f)];
        volume+=dot(soup.vertices[size_t(t[0])],cross(soup.vertices[size_t(t[1])],soup.vertices[size_t(t[2])]))/6;
    }
    return volume;
}

double diagonal(const Soup& soup) {
    if(soup.vertices.empty()) return 0;
    Point lo=soup.vertices[0],hi=lo;
    for(const Point& p:soup.vertices)
        for(size_t k=0;k<3;++k) { lo[k]=std::min(lo[k],p[k]); hi[k]=std::max(hi[k],p[k]); }
    return skeleton::length(sub(hi,lo));
}

std::vector<int> pieces(const Soup& soup,int& count) {
    const std::vector<int> roots=components(soup);
    std::map<int,int> label=largest_first(soup,roots);
    count=int(label.size());
    std::vector<int> result;
    for(const int r:roots) result.push_back(label[r]);
    return result;
}

Soup select(const Soup& soup,const std::vector<int>& labels,int piece) {
    Soup kept{soup.vertices,{}};
    for(size_t f=0;f<soup.triangles.size();++f) if(labels[f]==piece) kept.triangles.push_back(soup.triangles[f]);
    Changes ignored;
    return drop_unreferenced(kept,ignored);
}

Check check(const Soup& soup) {
    Check c;
    int count=0;
    pieces(soup,count);
    c.pieces=count;
    count_edges(soup,c);
    c.nonmanifold_vertices=nonmanifold_vertices(soup);
    for(const Triangle& t:soup.triangles) { c.degenerate+=degenerate(t)||area(soup,t)==0; c.area+=area(soup,t); }
    std::vector<int> all(soup.triangles.size());
    std::iota(all.begin(),all.end(),0);
    c.volume=signed_volume(soup,all);
    c.diagonal=diagonal(soup);
    c.closed_manifold=c.pieces==1&&!c.boundary_edges&&!c.nonmanifold_edges&&!c.nonmanifold_vertices
        &&!c.orientation_conflicts&&!c.degenerate&&c.volume>0;
    return c;
}
}
