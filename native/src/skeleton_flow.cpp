// Connectivity surgery of the skeleton flow: edge collapse, obtuse splits and degeneracy fixing.
#include "skeleton_flow.hpp"
#include <map>
#include <unordered_set>

namespace af::skeleton {
Flow::Flow(const Mesh& mesh,std::vector<double> poles_,const Settings& settings_)
    :settings(settings_),positions(mesh.vertices),poles(std::move(poles_)),fixed(mesh.vertices.size()/3,0),
     alive(fixed.size(),1),correspondence(fixed.size()),vertex_faces(fixed.size()) {
    for(size_t i=0;i<fixed.size();++i) correspondence[i].push_back(int(i));
    for(size_t t=0;t<mesh.triangles.size();t+=3) {
        faces.push_back({mesh.triangles[t],mesh.triangles[t+1],mesh.triangles[t+2]});
        for(int k=0;k<3;++k) vertex_faces[mesh.triangles[t+k]].add(int(faces.size()-1));
    }
    min_edge=settings.min_edge_fraction*diagonal(mesh.vertices);
    cos_max=std::cos(settings.max_angle_degrees*M_PI/180);
    area_initial=area_previous=area();
}

double Flow::area() const {
    double total=0;
    for(size_t f=0;f<faces.size();++f) {
        if(removed(int(f))) continue;
        const Point a=position(faces[f][0]);
        total+=0.5*length(cross(sub(position(faces[f][1]),a),sub(position(faces[f][2]),a)));
    }
    return total;
}

std::vector<int> Flow::neighbors(int vertex) const {
    std::vector<int> found;
    for(int f:vertex_faces[vertex]) for(int w:faces[f])
        if(w!=vertex&&std::find(found.begin(),found.end(),w)==found.end()) found.push_back(w);
    return found;
}

std::vector<int> Flow::shared_faces(int a,int b) const {
    std::vector<int> shared;
    for(int f:vertex_faces[a]) if(vertex_faces[b].has(f)) shared.push_back(f);
    return shared;
}

bool Flow::collapsible(int a,int b) const {
    const std::vector<int> shared=shared_faces(a,b);
    if(shared.size()!=2) return false;
    const std::vector<int> around_a=neighbors(a),around_b=neighbors(b);
    int common=0;
    for(int w:around_a) common+=std::find(around_b.begin(),around_b.end(),w)!=around_b.end();
    if(common!=2) return false;
    for(int f:shared) for(int w:faces[f])
        if(w!=a&&w!=b&&neighbors(w).size()<=3) return false;
    return around_a.size()+around_b.size()-2>4; // Never collapse a tetrahedron.
}

void Flow::collapse(int a,int b,const Point& target) {
    for(int f:shared_faces(a,b)) {
        for(int w:faces[f]) vertex_faces[w].erase(f);
        faces[f]={-1,-1,-1};
    }
    for(int f:vertex_faces[b]) {
        for(int& w:faces[f]) if(w==b) w=a;
        vertex_faces[a].add(f);
    }
    vertex_faces[b].clear();
    alive[b]=0;
    correspondence[a].insert(correspondence[a].end(),correspondence[b].begin(),correspondence[b].end());
    correspondence[b].clear();
    put(positions,a,target);
    if(fixed[b]) fixed[a]=1;
}

std::vector<Edge> Flow::edges() const {
    std::vector<Edge> ordered;
    std::unordered_set<uint64_t> seen;
    for(size_t f=0;f<faces.size();++f) {
        if(removed(int(f))) continue;
        for(int k=0;k<3;++k) {
            const int a=std::min(faces[f][k],faces[f][(k+1)%3]),b=std::max(faces[f][k],faces[f][(k+1)%3]);
            if(seen.insert((uint64_t(a)<<32)|uint32_t(b)).second) ordered.push_back({a,b});
        }
    }
    return ordered;
}

std::vector<Edge> Flow::short_edges() const {
    std::vector<std::pair<Edge,double>> found;
    for(const Edge& e:edges()) {
        const double l=length(sub(position(e[0]),position(e[1])));
        if(l<min_edge) found.push_back({e,l});
    }
    std::stable_sort(found.begin(),found.end(),[](const auto& x,const auto& y) { return x.second<y.second; });
    std::vector<Edge> ordered;
    for(const auto& entry:found) ordered.push_back(entry.first);
    return ordered;
}

int Flow::collapse_pass() {
    int count=0;
    for(const Edge& e:short_edges()) {
        const int a=e[0],b=e[1];
        if(!alive[a]||!alive[b]||length(sub(position(a),position(b)))>=min_edge) continue;
        if((fixed[a]&&fixed[b])||!collapsible(a,b)) continue;
        collapse(a,b,fixed[a]?position(a):fixed[b]?position(b):mul(add(position(a),position(b)),0.5));
        ++count;
    }
    return count;
}

int Flow::collapse_short() {
    int total=0;
    for(int pass=0;pass<10;++pass) {
        const int count=collapse_pass();
        total+=count;
        if(!count) break;
    }
    return total;
}

int Flow::obtuse_opposite(int a,int b,const std::vector<int>& shared) const {
    const Point pa=position(a),pb=position(b);
    int best=-1;
    double best_cos=cos_max;
    for(int f:shared) {
        const int opposite=*std::find_if(faces[f].begin(),faces[f].end(),[&](int w) { return w!=a&&w!=b; });
        const Point pc=position(opposite),u=sub(pa,pc),v=sub(pb,pc);
        const double c=dot(u,v)/(length(u)*length(v)+1e-30);
        if(c<best_cos) { best_cos=c; best=opposite; }
    }
    return best;
}

int Flow::split_obtuse() {
    int count=0;
    for(const Edge& e:edges()) {
        const int a=e[0],b=e[1];
        if(fixed[a]&&fixed[b]) continue;
        const std::vector<int> shared=shared_faces(a,b);
        if(shared.size()!=2) continue;
        const Point pa=position(a),ab=sub(position(b),pa);
        const double l=length(ab);
        const int opposite=l<2*min_edge?-1:obtuse_opposite(a,b,shared);
        if(opposite<0) continue;
        split_edge(a,b,shared,std::min(0.9,std::max(0.1,dot(sub(position(opposite),pa),ab)/(l*l))));
        ++count;
    }
    return count;
}

int Flow::add_vertex(int a,int b,double t) {
    const int m=int(alive.size());
    const Point pa=position(a);
    positions.resize(positions.size()+3);
    put(positions,m,add(pa,mul(sub(position(b),pa),t)));
    for(int k=0;k<3;++k) poles.push_back(poles[3*a+k]*(1-t)+poles[3*b+k]*t);
    fixed.push_back(0);
    alive.push_back(1);
    correspondence.emplace_back();
    vertex_faces.emplace_back();
    return m;
}

void Flow::split_face(int f,int a,int b,int m) {
    const Face face=faces[f];
    const int ia=int(std::find(face.begin(),face.end(),a)-face.begin());
    const int ib=int(std::find(face.begin(),face.end(),b)-face.begin());
    const int opposite=face[3-ia-ib],x=(ia+1)%3==ib?a:b,y=x==a?b:a; // Keep the winding.
    faces[f]={x,m,opposite};
    vertex_faces[y].erase(f);
    vertex_faces[m].add(f);
    faces.push_back({m,y,opposite});
    for(int w:{m,y,opposite}) vertex_faces[w].add(int(faces.size()-1));
}

void Flow::split_edge(int a,int b,const std::vector<int>& shared,double t) {
    const int m=add_vertex(a,b,t);
    for(int f:shared) split_face(f,a,b,m);
}

int Flow::fix_degeneracies() {
    int count=0;
    for(int v=0;v<int(alive.size());++v) {
        if(!alive[v]||fixed[v]||!vertex_faces[v].size()) continue;
        for(int w:neighbors(v)) {
            if(length(sub(position(v),position(w)))<min_edge&&!collapsible(v,w)) { fixed[v]=1; ++count; break; }
        }
    }
    return count;
}

void Flow::step() {
    if(done) return;
    contract();
    collapse_short();
    split_obtuse();
    fix_degeneracies();
    const double current=area();
    ++iteration;
    area_ratio=current/area_initial;
    if(std::fabs(area_previous-current)/area_initial<settings.area_tolerance||iteration>=settings.max_iterations) done=true;
    area_previous=current;
}
}
