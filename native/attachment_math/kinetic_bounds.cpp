#include "kinetic_contact.hpp"
#include <boost/geometry.hpp>
#include <boost/geometry/index/rtree.hpp>
#include <algorithm>

namespace kinetic {
namespace bg = boost::geometry;
namespace index = boost::geometry::index;
using Point = bg::model::point<double,3,bg::cs::cartesian>;
using Box = bg::model::box<Point>;
using Entry = std::pair<Box,int>;
struct Feature { Box box; std::array<int,3> ids; bool moves; };
using Features = std::vector<Feature>;
using Tree = index::rtree<Entry,index::quadratic<16>>;

Box empty_box() {
    Box box;
    bg::assign_inverse(box);
    return box;
}

Feature feature(Scene scene, const int* ids, int count) {
    Feature f{empty_box(), {-1,-1,-1}, false};
    for (int i = 0; i < count; ++i) {
        int id = ids[i];
        Vec a = scene.start[id], b = scene.end[id];
        f.ids[i] = id;
        bg::expand(f.box, Point(a.x,a.y,a.z));
        bg::expand(f.box, Point(b.x,b.y,b.z));
        f.moves |= a.x != b.x || a.y != b.y || a.z != b.z;
    }
    return f;
}

struct Partition { Features guide, obstacle; };
Partition features(Scene scene, const int* ids, int count, int width) {
    Partition parts;
    for (int i = 0; i < count; ++i) {
        const int* row = ids ? ids + width*i : &i;
        auto& list = row[0] < scene.guides ? parts.guide : parts.obstacle;
        list.push_back(feature(scene,row,width));
    }
    return parts;
}

bool incident(const Feature& a, const Feature& b) {
    for (int i : a.ids) for (int j : b.ids) if (i >= 0 && i == j) return true;
    return false;
}

void emit(std::vector<Pair>& pairs, const Feature& a, const Feature& b, bool reverse) {
    if (incident(a,b)) return;
    const auto& left = reverse ? b.ids : a.ids;
    const auto& right = reverse ? a.ids : b.ids;
    if (left[1] == -1) pairs.push_back({0,{left[0],right[0],right[1],right[2]}});
    else if (left < right) pairs.push_back({1,{left[0],left[1],right[0],right[1]}});
    else pairs.push_back({1,{right[0],right[1],left[0],left[1]}});
}

Tree search_tree(const Features& items, Box range, bool only_static) {
    std::vector<Entry> entries;
    for (int i = 0; i < int(items.size()); ++i) {
        if (only_static && items[i].moves) continue;
        if (bg::intersects(items[i].box,range)) entries.emplace_back(items[i].box,i);
    }
    return Tree(entries.begin(),entries.end());
}

void query(std::vector<Pair>& out, const Features& moving, const Features& pool, bool reverse) {
    Box range = empty_box();
    for (auto& f : moving) if (f.moves) bg::expand(range,f.box);
    if (range.min_corner().get<0>() > range.max_corner().get<0>()) return;
    Tree tree = search_tree(pool,range,reverse && &moving != &pool);
    for (int i = 0; i < int(moving.size()); ++i) {
        if (!moving[i].moves) continue;
        auto end = tree.qend();
        for (auto it = tree.qbegin(index::intersects(moving[i].box)); it != end; ++it) {
            int j = it->second;
            if (&moving == &pool && pool[j].moves && j <= i) continue;
            emit(out,moving[i],pool[j],reverse);
        }
    }
}

void join(std::vector<Pair>& out, const Features& a, const Features& b) {
    query(out,a,b,false);
    if (&a != &b) query(out,b,a,true);
}

std::vector<Pair> candidates(Scene scene) {
    auto points = features(scene,nullptr,scene.vertices,1);
    auto faces = features(scene,scene.faces,scene.face_count,3);
    auto edges = features(scene,scene.edges,scene.edge_count,2);
    std::vector<Pair> out;
    join(out,points.guide,faces.guide);
    join(out,points.guide,faces.obstacle);
    join(out,points.obstacle,faces.guide);
    join(out,edges.guide,edges.guide);
    join(out,edges.guide,edges.obstacle);
    return out;
}
}
