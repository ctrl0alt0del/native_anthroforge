// Assisted repair of a bone mesh: weld, drop degenerate, duplicate and unreferenced elements, orient
// each piece consistently and outward, fill small holes with a centroid fan, and orient again. Every step
// counts what it changed; what it cannot fix (non-manifold elements, zero-area slivers, large or
// branching holes) is left for the check to report.
#include "bone_mesh.hpp"
#include "skeleton_math.hpp"
#include <algorithm>
#include <cmath>

namespace af::bone_mesh {
using skeleton::add;
using skeleton::mul;
using skeleton::sub;

namespace {
using Cell=std::array<int64_t,3>;
using Successors=std::map<int,std::vector<int>>;

Cell cell(const Point& p,double size) {
    return {int64_t(std::floor(p[0]/size)),int64_t(std::floor(p[1]/size)),int64_t(std::floor(p[2]/size))};
}

Triangle flipped(const Triangle& t) { return {t[0],t[2],t[1]}; }

Triangle canonical(Triangle t) { // Same corners in the same cyclic order give the same value.
    std::rotate(t.begin(),std::min_element(t.begin(),t.end()),t.end());
    return t;
}

const EdgeUse& use_of(const std::map<Edge,EdgeUse>& uses,int a,int b) { return uses.at({std::min(a,b),std::max(a,b)}); }

// One of a group of triangles on the same corners is kept; two facing opposite ways cancel.
void keep_one(const Soup& soup,const std::vector<int>& group,std::vector<char>& keep) {
    const bool opposite=group.size()==2&&canonical(soup.triangles[size_t(group[0])])!=canonical(soup.triangles[size_t(group[1])]);
    if(!opposite) keep[size_t(group[0])]=1;
}

Successors boundary_successors(const Soup& soup) { // Boundary edges in their face's direction.
    const auto uses=edge_uses(soup);
    Successors next;
    for(const Triangle& t:soup.triangles)
        for(size_t k=0;k<3;++k)
            if(use_of(uses,t[k],t[(k+1)%3]).faces==1) next[t[k]].push_back(t[(k+1)%3]);
    return next;
}

// The boundary loop through start, or empty where the boundary branches or stays open.
std::vector<int> walk(const Successors& next,std::map<int,bool>& used,int start) {
    std::vector<int> loop;
    int v=start;
    do {
        used[v]=true;
        loop.push_back(v);
        const auto found=next.find(v);
        if(found==next.end()||found->second.size()!=1) return {};
        v=found->second[0];
    } while(v!=start&&!used[v]);
    return v==start?loop:std::vector<int>{};
}

std::vector<std::vector<int>> boundary_loops(const Soup& soup,int64_t& left) {
    const Successors next=boundary_successors(soup);
    std::map<int,bool> used;
    std::vector<std::vector<int>> loops;
    for(const auto& entry:next) {
        if(used[entry.first]) continue;
        std::vector<int> loop=walk(next,used,entry.first);
        if(loop.empty()) ++left; else loops.push_back(std::move(loop));
    }
    return loops;
}

double perimeter(const Soup& soup,const std::vector<int>& loop) {
    double total=0;
    for(size_t i=0;i<loop.size();++i)
        total+=skeleton::length(sub(soup.vertices[size_t(loop[(i+1)%loop.size()])],soup.vertices[size_t(loop[i])]));
    return total;
}

void fan(Soup& soup,const std::vector<int>& loop) { // Centroid fan, facing like the hole's rim.
    Point centre{0,0,0};
    for(int v:loop) centre=add(centre,soup.vertices[size_t(v)]);
    soup.vertices.push_back(mul(centre,1.0/double(loop.size())));
    const int c=int(soup.vertices.size())-1;
    for(size_t i=0;i<loop.size();++i) soup.triangles.push_back({loop[(i+1)%loop.size()],loop[i],c});
}

bool runs(const Triangle& t,int a,int b) { // t uses the directed edge a to b.
    for(size_t k=0;k<3;++k) if(t[k]==a&&t[(k+1)%3]==b) return true;
    return false;
}

// Visits the neighbour of f across its edge a to b, turned to run that edge b to a.
void visit(Soup& soup,const EdgeUse& use,int f,int a,int b,std::vector<char>& seen,std::vector<int>& found) {
    if(use.faces!=2) return;
    const int g=use.triangles[0]==f?use.triangles[1]:use.triangles[0];
    if(seen[size_t(g)]) return;
    if(runs(soup.triangles[size_t(g)],a,b)) soup.triangles[size_t(g)]=flipped(soup.triangles[size_t(g)]);
    seen[size_t(g)]=1;
    found.push_back(g);
}

std::vector<int> spread(Soup& soup,const std::map<Edge,EdgeUse>& uses,int start,std::vector<char>& seen) {
    std::vector<int> piece{start};
    seen[size_t(start)]=1;
    for(size_t i=0;i<piece.size();++i) {
        const Triangle t=soup.triangles[size_t(piece[i])];
        for(size_t k=0;k<3;++k) visit(soup,use_of(uses,t[k],t[(k+1)%3]),piece[i],t[k],t[(k+1)%3],seen,piece);
    }
    return piece;
}
}

Soup weld(const Soup& soup,double distance,Changes& changes) {
    std::map<Cell,int> index;
    Soup out;
    std::vector<int> remap;
    for(const Point& p:soup.vertices) {
        const auto [found,inserted]=index.try_emplace(cell(p,distance),int(out.vertices.size()));
        if(inserted) out.vertices.push_back(p);
        remap.push_back(found->second);
    }
    for(const Triangle& t:soup.triangles) out.triangles.push_back({remap[size_t(t[0])],remap[size_t(t[1])],remap[size_t(t[2])]});
    changes.welded+=int64_t(soup.vertices.size()-out.vertices.size());
    return out;
}

Soup drop_faces(const Soup& soup,Changes& changes) {
    std::map<Triangle,std::vector<int>> same; // Sorted corners: triangles on them.
    int64_t degenerate=0;
    for(size_t f=0;f<soup.triangles.size();++f) {
        Triangle key=soup.triangles[f];
        std::sort(key.begin(),key.end());
        if(key[0]==key[1]||key[1]==key[2]) ++degenerate; else same[key].push_back(int(f));
    }
    std::vector<char> keep(soup.triangles.size(),0);
    for(const auto& entry:same) keep_one(soup,entry.second,keep);
    Soup out{soup.vertices,{}};
    for(size_t f=0;f<keep.size();++f) if(keep[f]) out.triangles.push_back(soup.triangles[f]);
    changes.degenerate+=degenerate;
    changes.duplicates+=int64_t(soup.triangles.size()-out.triangles.size())-degenerate;
    return out;
}

Soup drop_unreferenced(const Soup& soup,Changes& changes) {
    std::vector<int> remap(soup.vertices.size(),-1);
    for(const Triangle& t:soup.triangles) for(int v:t) remap[size_t(v)]=0;
    Soup out;
    for(size_t v=0;v<remap.size();++v) if(remap[v]==0) { remap[v]=int(out.vertices.size()); out.vertices.push_back(soup.vertices[v]); }
    for(const Triangle& t:soup.triangles) out.triangles.push_back({remap[size_t(t[0])],remap[size_t(t[1])],remap[size_t(t[2])]});
    changes.unreferenced+=int64_t(soup.vertices.size()-out.vertices.size());
    return out;
}

void fill_holes(Soup& soup,double limit,Changes& changes) {
    for(const std::vector<int>& loop:boundary_loops(soup,changes.holes_left)) {
        if(perimeter(soup,loop)>limit) { ++changes.holes_left; continue; }
        fan(soup,loop);
        ++changes.holes_filled;
        changes.largest_hole=std::max(changes.largest_hole,int64_t(loop.size()));
    }
}

void orient(Soup& soup,Changes& changes) {
    const std::vector<Triangle> before=soup.triangles;
    const auto uses=edge_uses(soup);
    std::vector<char> seen(soup.triangles.size(),0);
    for(size_t f=0;f<soup.triangles.size();++f) {
        if(seen[f]) continue;
        const std::vector<int> piece=spread(soup,uses,int(f),seen);
        if(signed_volume(soup,piece)<0) for(int g:piece) soup.triangles[size_t(g)]=flipped(soup.triangles[size_t(g)]);
    }
    for(size_t f=0;f<before.size();++f) changes.flipped+=canonical(before[f])!=canonical(soup.triangles[f]);
}

Soup repair(const Soup& soup,const RepairSettings& settings,Changes& changes) {
    const double size=diagonal(soup);
    Soup out=drop_unreferenced(drop_faces(weld(soup,settings.weld*size,changes),changes),changes);
    orient(out,changes); // Hole rims are directed loops only once neighbours agree.
    fill_holes(out,settings.hole*size,changes);
    Changes again; // The outward side of an open piece is settled once its holes are filled.
    orient(out,again);
    changes.flipped+=again.flipped;
    return out;
}
}
