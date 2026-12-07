#pragma once
// Mean curvature flow with medial attraction and the connectivity surgery of the 2012 paper.
#include "skeleton_math.hpp"

namespace af::skeleton {
// Insertion-ordered set: iteration order decides surgery order, as in the prototype.
class FaceSet {
public:
    void add(int face) { if(!has(face)) items.push_back(face); }
    void erase(int face) {
        const auto found=std::find(items.begin(),items.end(),face);
        if(found!=items.end()) items.erase(found);
    }
    bool has(int face) const { return std::find(items.begin(),items.end(),face)!=items.end(); }
    size_t size() const { return items.size(); }
    void clear() { items.clear(); }
    std::vector<int>::const_iterator begin() const { return items.begin(); }
    std::vector<int>::const_iterator end() const { return items.end(); }
private:
    std::vector<int> items;
};

using Face=std::array<int,3>; // A removed face has a negative first index.
using Edge=std::array<int,2>;

class Flow {
public:
    Flow(const Mesh& mesh,std::vector<double> poles,const Settings& settings);
    void step();
    bool live(int vertex) const { return alive[vertex]&&vertex_faces[vertex].size(); }
    Point position(int vertex) const { return at(positions,vertex); }
    bool removed(int face) const { return faces[face][0]<0; }

    Settings settings;
    std::vector<double> positions,poles;
    std::vector<char> fixed,alive;
    std::vector<std::vector<int>> correspondence;
    std::vector<FaceSet> vertex_faces;
    std::vector<Face> faces;
    int iteration=0;
    double area_ratio=1;
    bool done=false;

private:
    double area() const;
    std::vector<int> neighbors(int vertex) const;
    std::vector<int> shared_faces(int a,int b) const;
    bool collapsible(int a,int b) const;
    void collapse(int a,int b,const Point& target);
    std::vector<Edge> edges() const;
    int collapse_short();
    std::vector<Edge> short_edges() const;
    int collapse_pass();
    int split_obtuse();
    int obtuse_opposite(int a,int b,const std::vector<int>& shared) const;
    int add_vertex(int a,int b,double t);
    void split_face(int f,int a,int b,int m);
    void split_edge(int a,int b,const std::vector<int>& shared,double t);
    int fix_degeneracies();
    void contract();

    double min_edge=0,cos_max=0,area_initial=0,area_previous=0;
};
}
