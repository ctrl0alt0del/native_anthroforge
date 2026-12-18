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
struct Bounds { Box box, first, last; };
struct Feature : Bounds {
    std::array<int,3> ids;
    bool moves;
};

struct Search {
    Scene scene;
    const double* allowance;
    size_t limit;
    std::vector<Pair> pairs;
};
using Features = std::vector<Feature>;
using Tree = index::rtree<Entry,index::quadratic<16>>;

Box empty_box() {
    Box box;
    bg::assign_inverse(box);
    return box;
}

void include_correction(Box& box, Vec p, double radius) {
    bg::expand(box,Point(p.x-radius,p.y-radius,p.z-radius));
    bg::expand(box,Point(p.x+radius,p.y+radius,p.z+radius));
}

Feature feature(const Search& search, const int* ids, int count) {
    Feature f{{empty_box(),empty_box(),empty_box()},{-1,-1,-1},false};
    for (int i = 0; i < count; ++i) {
        int id = ids[i];
        f.ids[i] = id;
        Vec a = search.scene.start[id], b = search.scene.end[id];
        double r = id < search.scene.guides ? search.allowance[id] : 0;
        bg::expand(f.first, Point(a.x,a.y,a.z));
        include_correction(f.last,b,r);
        bg::expand(f.box, Point(b.x,b.y,b.z));
        f.moves |= a.x != b.x || a.y != b.y || a.z != b.z;
    }
    bg::expand(f.box,f.first);
    return f;
}

struct Partition { Features guide, obstacle; };

Box swept(Scene s, const int* ids, int width) {
    Box box = empty_box();
    for (int k = 0; k < width; ++k) {
        Vec a = s.start[ids[k]], b = s.end[ids[k]];
        bg::expand(box,Point(a.x,a.y,a.z));
        bg::expand(box,Point(b.x,b.y,b.z));
    }
    return box;
}

// A moving triangle or edge includes all its stationary corners, too.
struct Region {
    const Search& search;
    const Flags& flags;
    Box range = empty_box();

    void include(const int* ids, int count, int width) {
        for (int i = 0; i < count; ++i) {
            if ((i & 32767) == 0) search.scene.check();
            const int* row = ids ? ids + width*i : &i;
            if (touches(row,width,flags)) bg::expand(range,swept(search.scene,row,width));
        }
    }

    Partition features(const int* ids, int count, int width) const {
        Partition parts;
        for (int i = 0; i < count; ++i) {
            if ((i & 32767) == 0) search.scene.check();
            const int* row = ids ? ids + width*i : &i;
            if (!bg::intersects(range,swept(search.scene,row,width))) continue;
            auto& list = row[0] < search.scene.guides ? parts.guide : parts.obstacle;
            list.push_back(feature(search,row,width));
            list.back().moves = touches(row,width,flags);
        }
        return parts;
    }
};

bool incident(const Feature& a, const Feature& b) {
    for (int i : a.ids) for (int j : b.ids) if (i >= 0 && i == j) return true;
    return false;
}

// The same strict ordering on one axis at both ends holds throughout a linear step.
// The end boxes include each guide point's correction allowance for this attempt.
template<int axis> bool before(const Bounds& a, const Bounds& b) {
    constexpr double tolerance = 1e-12;
    double start = bg::get<bg::min_corner,axis>(b.first) - bg::get<bg::max_corner,axis>(a.first);
    if (!(start > tolerance)) return false;
    double end = bg::get<bg::min_corner,axis>(b.last) - bg::get<bg::max_corner,axis>(a.last);
    return end > clearance_fraction * max_clearance + tolerance;
}

template<int axis> bool apart(const Bounds& a, const Bounds& b) {
    return before<axis>(a,b) || before<axis>(b,a);
}

bool separated_boxes(const Bounds& a, const Bounds& b) {
    return !bg::intersects(a.box,b.box) || apart<0>(a,b) || apart<1>(a,b) || apart<2>(a,b);
}

void emit(Search& search, const Feature& a, const Feature& b, bool reverse) {
    if (separated_boxes(a,b) || incident(a,b)) return;
    auto& pairs = search.pairs;
    if (pairs.size() >= search.limit)
        throw std::length_error("Kinetic contact memory budget exceeded. Accepted guide retained.");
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

Box moving_bounds(const Features& moving) {
    Box range = empty_box();
    for (auto& f : moving) if (f.moves) bg::expand(range,f.box);
    return range;
}

// Use the packed tree's visit order for deterministic response sums. Enclosing
// consecutive ranges lets one common-axis certificate skip a whole subtree.
struct Block {
    Bounds bounds{empty_box(),empty_box(),empty_box()};
    int begin, end, next;

    void include(const Bounds& b) {
        bg::expand(bounds.box,b.box);
        bg::expand(bounds.first,b.first);
        bg::expand(bounds.last,b.last);
    }
};

struct MotionIndex {
    const Features& pool;
    std::vector<int> order;
    std::vector<Block> blocks;

    MotionIndex(const Features& items, const Tree& tree) : pool(items) {
        order.reserve(tree.size());
        for (auto& entry : tree) order.push_back(entry.second);
        if (!order.empty()) build(0,int(order.size()));
    }

    int build(int begin, int end) {
        int node = int(blocks.size());
        blocks.emplace_back();
        Block block;
        block.begin = begin;
        block.end = end;
        if (end-begin <= 8) {
            for (int i=begin; i<end; ++i) block.include(pool[order[i]]);
        } else split(block);
        block.next = int(blocks.size());
        blocks[node] = block;
        return node;
    }

    void split(Block& block) {
        int mid = block.begin + (block.end-block.begin)/2;
        int left = build(block.begin,mid);
        int right = build(mid,block.end);
        block.include(blocks[left].bounds);
        block.include(blocks[right].bounds);
    }

    void visit(Search& out, const Feature& source, int self, bool reverse) const {
        for (int i=0; i<int(blocks.size());) {
            const auto& block = blocks[i];
            if (separated_boxes(source,block.bounds)) {
                i = block.next;
                continue;
            }
            ++i;
            if (i != block.next) continue;
            for (int k=block.begin; k<block.end; ++k) {
                int j = order[k];
                if (j > self || !pool[j].moves) emit(out,source,pool[j],reverse);
            }
        }
    }
};

void query(Search& out, const Features& moving, const Features& pool, bool reverse) {
    Box range = moving_bounds(moving);
    if (range.min_corner().get<0>() > range.max_corner().get<0>()) return;
    const bool same = &moving == &pool;
    MotionIndex index(pool,search_tree(pool,range,reverse && !same));
    for (int i=0; i<int(moving.size()); ++i) {
        if ((i & 511) == 0) out.scene.check();
        if (moving[i].moves) index.visit(out,moving[i],same ? i : -1,reverse);
    }
}

void join(Search& out, const Features& a, const Features& b) {
    query(out,a,b,false);
    if (&a != &b) query(out,b,a,true);
}

void assemble(Search& out, const Partition& points, const Partition& faces, const Partition& edges) {
    join(out,points.guide,faces.guide);
    join(out,points.guide,faces.obstacle);
    join(out,points.obstacle,faces.guide);
    join(out,edges.guide,edges.guide);
    join(out,edges.guide,edges.obstacle);
}

std::vector<Pair> regional(Scene scene, const double* allowance, size_t limit, const Flags& flags) {
    Search out{scene,allowance,limit,{}};
    Region region{out,flags};
    region.include(nullptr,scene.vertices,1);
    region.include(scene.faces,scene.face_count,3);
    region.include(scene.edges,scene.edge_count,2);
    if (bg::get<bg::min_corner,0>(region.range) > bg::get<bg::max_corner,0>(region.range)) return {};
    auto points = region.features(nullptr,scene.vertices,1);
    auto faces = region.features(scene.faces,scene.face_count,3);
    auto edges = region.features(scene.edges,scene.edge_count,2);
    assemble(out,points,faces,edges);
    return std::move(out.pairs);
}

std::vector<Pair> candidates(Scene scene, const double* allowance, size_t limit) {
    Flags moving(scene.vertices);
    for (int i = 0; i < scene.vertices; ++i) moving[i] = different(scene.start[i],scene.end[i]);
    return regional(scene,allowance,limit,moving);
}

std::vector<Pair> changed_pairs(Scene scene, const double* allowance, size_t limit, const Flags& flags) {
    auto local = regional(scene,allowance,limit,flags);
    // A correction can return a formerly moving feature to its starting position.
    auto stationary = [scene](const Pair& pair) {
        for (int i : pair.id) if (different(scene.start[i],scene.end[i])) return false;
        return true;
    };
    local.erase(std::remove_if(local.begin(),local.end(),stationary),local.end());
    return local;
}
}
