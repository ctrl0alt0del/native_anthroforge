#pragma once
// Graph stage of a graph SCP: the raw MCS graph is prepared once, ranked by importance-ordered
// pruning of end branches, and built at a detail threshold under the designer's rules. The port
// follows the 0.5.0 prototype operation by operation, including container iteration order.
#include "ordered_set.hpp"
#include "skeleton.hpp"
#include <memory>
#include <optional>
#include <unordered_map>
#include <unordered_set>

struct AfBoneGraphArrays;

namespace af::bone_graph {
using skeleton::Point;
using Path=std::vector<int>; // Raw node ids.
struct Edge { int a=-1,b=-1; double t=0; }; // A point on a raw graph edge, t from node a toward b.
// A handle slid along its branch: the edge it sits on, and the edge of the even position it left.
struct Slide { Edge at,home; };

enum class Rank { Thickness=0, Surface=1 }; // Branch length over base thickness, or share of surface.

struct Rules {
    Rank rank=Rank::Thickness;
    double tidy=2; // Merge junctions joined by a chain shorter than tidy x their thickness.
    double step=0.012; // Sample spacing, fraction of the diagonal.
    int smooth=6; // Polyline smoothing passes before resampling.
    double control_spacing=0.09; // Mid-branch handle spacing, fraction of the diagonal.
    std::unordered_set<int> protect,suppress,collapse; // Pinned, removed and merged raw nodes.
    std::vector<Slide> slides; // Handles slid along their branches.
};

struct Node {
    Point p{};
    std::vector<int> corr; // Mesh vertices absorbed by this node.
    bool alive=true;
    double r=0; // Thickness: mean distance to the absorbed vertices.
};

struct Mirror { // A mirror plane: a point on it and its unit normal.
    Point point{},normal{};
};

struct Graph {
    std::vector<Node> nodes;
    std::vector<OrderedSet> adjacency;
    double diagonal=0;
    std::shared_ptr<const std::vector<double>> vertex_area; // Shared by every copy.
    double total_area=0;
    int vertex_count=0;
    std::vector<int> vertex_node; // Raw node owning each mesh vertex after preparation.
    std::optional<Mirror> mirror; // Set on a mirrored graph (§5.3).
    std::vector<int> twin; // Mirrored graphs: each node's twin, itself on the midline, -1 if gone.

    void merge(int keep,int gone);
    double length(int a,int b) const;
    double length(const Path& path) const;
    size_t degree(int v) const { return adjacency[v].size(); }
    std::vector<Path> chains() const;
};

struct Step { double score; int branches; };

struct Order {
    int start=0,forced=0,max=0,min=0;
    std::vector<Step> steps;
};

enum class Kind { Leaf=0, Internal=1, Loop=2 };
enum class ControlKind { End=0, Junction=1, Mid=2 };

struct Branch {
    int a=0,z=0; // Key ids at s = 0 and s = length.
    std::vector<Point> samples,tangents;
    std::vector<double> arc;
    double length=0;
    Path path;
    std::vector<std::pair<int,double>> interior; // Interior raw node and its arc length.
    Kind kind=Kind::Internal;
    double thickness_ratio=0,surface_share=0; // Leaves only.
    std::vector<std::pair<double,int>> controls; // Arc length and control id, ends included.
};

struct Key {
    int node=0;
    Point p{};
    std::vector<std::array<int,2>> incident; // Branch id and end (0 start, 1 end).
};

struct Control {
    Point p{};
    ControlKind kind=ControlKind::End;
    int key=-1,branch=-1;
};

struct Skeleton {
    std::vector<Branch> branches;
    std::vector<Key> keys;
    std::vector<Control> controls;
    std::vector<int> vertex_node; // Raw node owning each mesh vertex, -1 if none.
    std::shared_ptr<const std::vector<double>> vertex_area; // Per mesh vertex; may be empty.
    std::unordered_map<int,std::array<int,2>> node_home; // Raw node: {0, branch} or {1, key}.
    double diagonal=0;
    std::vector<int> control_twin; // Mirrored graphs: each control's twin, itself on the midline.
};

struct SlideResult { int replaced=-1; Slide slide; }; // The slide it replaces in the rules, or -1.

Graph prepare(const skeleton::RawGraph& raw,const skeleton::Mesh& mesh);
std::shared_ptr<const std::vector<double>> vertex_area(const skeleton::Mesh& mesh); // A third of each face.
void set_homes(Skeleton& s); // Node homes: interior nodes on their branch, key nodes on their key.
double leaf_score(const Graph& g,const Path& path,Rank rank);
Order prune_order(const Graph& prepared,const Rules& rules);
Skeleton build(const Graph& prepared,double threshold,const Rules& rules);
Skeleton branches(const Graph& g,const Rules& rules);
std::vector<double> cumulative(const std::vector<Point>& points); // Arc length at each point.
std::vector<Point> sample_tangents(const std::vector<Point>& samples);
Point sample_at(const Branch& b,double at); // Point at an arc length, between samples.
// Slid handles (§5.2): each slide pins the handle whose even position is nearest its home edge at
// its at edge, kept strictly between the neighbouring controls (margin apart); other handles keep
// their even spacing. Slides whose edges are not on one branch at this detail level do nothing.
void slide_handles(Skeleton& s,const std::vector<Slide>& slides,double margin);
double slide_margin(const Graph& g,const Rules& rules); // A quarter of the sample spacing.
// The slide that puts mid-branch handle control at the point of its branch nearest target, kept
// between its neighbours; it replaces the slide already pinning that handle. Junctions and ends
// do not slide.
SlideResult slide(const Graph& prepared,double threshold,const Rules& rules,int control,const Point& target);
// Graph mirroring (§5.3): the source side (side +1: along the normal) and the midline, with a
// reflected twin for every source node. Far-side vertices go to the nearest remaining node.
Graph mirrored(const Graph& prepared,const Mirror& mirror,int side);
Point reflected(const Mirror& mirror,const Point& p);
Point projected(const Mirror& mirror,const Point& p); // Onto the plane.
Path twin_path(const Graph& g,const Path& path); // Empty when a node has no twin.
std::vector<int> control_twins(const Skeleton& s,const Mirror& mirror);
// A built graph from saved arrays (af_bone_graph_restore), checked against the sizes.
Skeleton restore(const ::AfBoneGraphArrays& arrays,const int64_t* sizes,const int64_t* twins,const skeleton::Mesh& mesh);
std::shared_ptr<const Skeleton> built_graph(uint64_t handle); // From the C API registry.
}
